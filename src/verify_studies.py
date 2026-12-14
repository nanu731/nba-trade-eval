"""Independent arithmetic audit of development and February 2024 diagnostic ledgers.

No project modules imported. Only development, sham and deadline outputs may be read.
"""
from pathlib import Path
from hashlib import sha256
import json
import sys
import numpy as np
import pandas as pd

ROOT = Path('results')
YEARS = (2022, 2023, 2024)
FINAL = '2024-02-07'
READ = {}


def load(name):
    path = ROOT / name
    READ[name] = sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text()) if name.endswith('.json') else pd.read_csv(path)


def near(a, b):
    np.testing.assert_allclose(a, b, rtol=0., atol=1e-8, equal_nan=False)


def measure(e):
    x = np.asarray(e)
    return (np.linalg.norm(x)/np.sqrt(len(x)), np.mean(abs(x)), x.mean())


def changes(before, after):
    a, b, _ = measure(before)
    c, d, bias = measure(after)
    return c-a, d-b, c*c-a*a, bias


def calibration(points):
    values = load('calibration_teams.csv').set_index(['year','team','model'],verify_integrity=True)
    summary = load('calibration_summary.json')
    assert summary['target']==.8 and len(values)==180 and len(summary['rows'])==6
    reports = {(row['season'], row['model']): row for row in summary['rows']}
    records = {}
    for model, column in [('regressed','regressed'), ('ridge_0.5','direct')]:
        previous = []
        for year in YEARS:
            scores = []
            half = sorted(previous)[{2023:24,2024:48}[year]] if previous else None
            annual = points[points.season==year]
            for x in annual.itertuples():
                entry = values.loc[year,x.team,model]
                pred = getattr(x,column)
                error = pred-x.actual
                near([entry.prediction,entry.actual,entry.error,entry.n_prior],
                     [pred,x.actual,error,30*(year-2022)])
                previous.append(abs(error))
                if half is None:
                    assert entry[['low','high','covered','score']].isna().all()
                    continue
                hit = int(abs(error)<=half)
                loss = 2*half + 10*max(abs(error)-half,0)
                near([entry.low,entry.high,entry.covered,entry.score],
                     [pred-half,pred+half,hit,loss])
                scores.append([hit,2*half,loss,error**2])
            if scores:
                records[(f'{year}–{str(year+1)[2:]}',model)] = np.array(scores)
        records['Pooled',model] = np.vstack([records[s,model] for s in ('2023–24','2024–25')])
    for (season,model), data in records.items():
        row = reports[season,model]
        hits,width,score,mse = data.mean(axis=0)
        delta = (data-records[season,'regressed']).mean(axis=0)
        near([row[k] for k in ('n','covered','coverage','width','score','rmse','delta_score','delta_mse')],
             [len(data),data[:,0].sum(),hits,width,score,np.sqrt(mse),delta[2],delta[3]])
    print('Calibration hits, baseline and player',*[int(records['Pooled',m][:,0].sum()) for m in ('regressed','ridge_0.5')])


def fit(points):
    log = load('fit_run.json')
    assert log['alpha']==100
    folds = {r['season']:r for r in log['fits']}
    features = points[['passing','shooting','cross']].to_numpy()
    for y in YEARS:
        train, test = points.season<y, points.season==y
        held = points.loc[test]
        if y==2022:
            near(held.direct,held.main)
            near(held.direct,held.interaction)
            continue
        prior = features[train]
        centered = features - prior.mean(axis=0)
        # Remove the lower-order projection using centered normal equations.
        A = centered[train,:2]
        centered[:,2] -= centered[:,:2] @ np.linalg.solve(A.T@A,A.T@centered[train,2])
        sd = np.sqrt(np.mean(centered[train]**2,axis=0))
        X = centered/sd
        # Joint three-column ridge via an augmented least squares problem.
        z = points.loc[train,'actual']-points.loc[train,'direct']
        lhs = np.vstack([X[train],10*np.eye(3)])
        w = np.linalg.lstsq(lhs,np.r_[z-z.mean(),0,0,0],rcond=None)[0]
        effect = (X[test]-X[test].mean(axis=0))*w
        near(held.main-held.direct,effect[:,:2].sum(axis=1))
        near(held.interaction-held.direct,effect.sum(axis=1))
        near([folds[y][k] for k in ('slope','training_n','train_residual_sd','mean_abs_correction')],
             [w[-1],sum(train),sd[-1],np.mean(abs(effect[:,-1]))])
    metrics = load('fit_metrics.csv').set_index(['sample','model'],verify_integrity=True)
    pairs = load('fit_paired.csv').set_index(['sample','reference'],verify_integrity=True)
    assert len(metrics)==20 and len(pairs)==15
    for sample,g in [('all',points),('evaluable',points[points.season>2022]),
                     *((str(y),points[points.season==y]) for y in YEARS)]:
        for model in ('direct','regressed','main','interaction'):
            err = g[model]-g.actual
            near(metrics.loc[sample,model],[len(g),*measure(err)])
            if model!='interaction':
                d = changes(err,g.interaction-g.actual)
                near(pairs.loc[sample,model],[len(g),d[0],d[2]])
    gate = (pairs.loc['evaluable'].delta_rmse.le(-.1).all() and
            all(pairs.loc[str(y)].delta_rmse.lt(0).all() and folds[y]['slope']>0 for y in YEARS[1:]))
    assert bool(gate)==log['passed']
    print('Fit interaction RMSE shift from main terms',pairs.loc[('evaluable','main'),'delta_rmse'],'gate',gate)


def placebo():
    details = load('placebo_summary.json')
    summary = details['windows']
    real = summary[FINAL]
    draw = load('placebo_draws.csv')
    assert len(draw)==10000 and details['draws']==2000
    assert set(summary)=={'2023-12-06','2024-01-03',FINAL}
    teams = load('deadline.csv').set_index('Unnamed: 0',verify_integrity=True).sort_index()
    assert len(teams)==30
    near(teams.keep+teams.delta,teams.forecast)
    before,after = teams.keep-teams.actual,teams.forecast-teams.actual
    for label,e in [('keep',before),('recorded',after)]:
        near([real[label][k] for k in ('rmse','mae','bias')],measure(e))
    keys = ['rmse_change','mae_change','mse_change','bias']
    real_change = changes(before,after)
    near([real['change'][k] for k in keys],real_change)
    ledger = load('packages.json')
    groups = {d['id']:{r[k] for r in d['players'] for k in ('src','dst')} for d in ledger if d['players']}
    involved = teams.index.isin(set.union(*groups.values()))
    assert involved.sum()==20
    near([real['involved_change'][k] for k in keys],changes(before[involved],after[involved]))
    omitted = load('placebo_omit.csv').set_index('deal',verify_integrity=True)
    assert set(omitted.index)==set(groups) and len(omitted)==17
    for deal,clubs in groups.items():
        row = omitted.loc[deal]
        mask = ~teams.index.isin(clubs)
        assert set(row.excluded.split())==clubs and mask.sum()==row.remaining
        near(row[keys].to_numpy(float),changes(before[mask],after[mask]))
    near(real['omit_range'],[omitted.rmse_change.min(),omitted.rmse_change.max()])
    assert real['omissions_reversing_sign']==sum(omitted.rmse_change>0)
    print('Deadline shift',real_change[0],'sign reversals',omitted.index[omitted.rmse_change>0].tolist())
    for day,window in summary.items():
        assert window['train_through']<day<window['first_day']<=window['last_day']<='2024-04-14'
        seeds={'random_pairs':int(day.replace('-',''))}
        if day==FINAL:
            seeds.update(workload_tiers=20240208,destinations=20240209)
        for kind,seed in seeds.items():
            c = window['controls'][kind]
            group = draw[(draw.control==kind)&(draw.cutoff==day)].sort_values('draw')
            assert group.draw.tolist()==list(range(1,2001)) and c['seed']==seed
            delta = group.rmse_change.to_numpy()
            near(group.mse_change,delta*(2*window['keep']['rmse']+delta))
            near([c['q05'],c['median'],c['q95']],np.percentile(delta,[5,50,95]))
            assert c['better_keep']==sum(delta<0)
            if day==FINAL:
                assert c['as_good_recorded']==sum(delta<=real_change[0]+1e-12)
                print(kind,c['as_good_recorded'])
    replay(teams,ledger,draw[draw.cutoff==FINAL],keys)


def replay(teams,ledger,draw,keys):
    # Reassign player ownership using the three seeded designs, then reconstruct
    # every weighted rating from the entire roster rather than incremental updates.
    roster = load('rosters.csv')
    assert roster.id.is_unique
    source = teams.index.get_indexer(roster.team)
    ids = pd.Index(roster.id)
    by_team = [np.flatnonzero(source==i) for i in range(len(teams))]
    w = np.maximum(.1,roster.mpg.to_numpy())
    wx = w*roster.impact.to_numpy()
    def ratings(owner):
        total = np.bincount(owner,weights=w)
        assert len(total)==30 and np.all(w*5<=total[owner])  # no binding cap in this ledger
        return 5*np.bincount(owner,weights=wx)/total
    base = ratings(source)
    near(teams.keep,.65*teams.baseline+.35*(base-base.mean()))
    movers = [p for d in ledger for p in d['players']]
    idx = ids.get_indexer([p['pid'] for p in movers])
    to = teams.index.get_indexer([p['dst'] for p in movers])
    assert len(set(idx))==46 and idx.min()>=0 and to.min()>=0
    assert np.all(teams.index[source[idx]]==[p['src'] for p in movers])
    assigned = source.copy()
    assigned[idx]=to
    near(teams.delta,ratings(assigned)-base)
    strata = {}
    for positions in by_team:
        ranked = positions[np.lexsort((ids[positions],-w[positions]))]
        for tier in np.array_split(ranked,3):
            for i in tier:
                strata[i]=tuple(tier)
    targets = {}
    for i,j in zip(idx,to):
        targets.setdefault(strata[i],[]).append(j)
    before = (teams.keep-teams.actual).to_numpy()
    for kind,seed in [('random_pairs',20240207),('workload_tiers',20240208),('destinations',20240209)]:
        rng = np.random.Generator(np.random.PCG64(seed))
        scores = []
        for _ in range(2000):
            assigned = source.copy()
            if kind=='random_pairs':
                order = rng.permutation(30)[:20]
                chosen = [rng.choice(by_team[i]) for i in order]
                assigned[chosen] = order.reshape(-1,2)[:,::-1].ravel()
            elif kind=='workload_tiers':
                for pool,dst in targets.items():
                    assigned[rng.choice(pool,len(dst),replace=False)] = dst
            else:
                while True:
                    new = rng.permutation(to)
                    if (new!=source[idx]).all():
                        break
                assigned[idx] = new
            scores.append(changes(before,before+ratings(assigned)-base))
        near(draw[draw.control==kind].sort_values('draw')[keys],scores)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run verification without -O')
    panel = load('fit_teams.csv')
    assert set(panel.season)==set(YEARS) and len(panel)==90
    assert not panel.duplicated(['season','team']).any() and panel.groupby('season').team.nunique().eq(30).all()
    calibration(panel)
    fit(panel)
    placebo()
    print('PASS',sys.version.split()[0],np.__version__,pd.__version__)
    print('Input digest',sha256(json.dumps(READ,sort_keys=True).encode()).hexdigest())
