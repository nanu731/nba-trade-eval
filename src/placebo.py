"""Reproduce 2024 deadline and pre-period controls. See placebo.md for locked design."""
from collections import defaultdict
from hashlib import sha256
import importlib.metadata
import json
from pathlib import Path
import platform
import unittest

import numpy as np
import pandas as pd

from model import build, changes, forecasts, games, net, rotation, strength

REAL = '2024-02-07'
WINDOWS = {'2023-12-06': '2024-01-02', '2024-01-03': '2024-01-30', REAL: '2024-04-14'}
DESIGN = '9168bd775a365248d4af8420d6a40bc13931fe0777bde7e27060c8d9f7edd3ba'
N = 2000


def evidence(panel, cut):
    past = panel[panel.date < cut]
    current = past[past.season == 2023]
    listing = current.sort_values(['date','game']).drop_duplicates('pid', keep='last')
    teams = build(past, cut, listing)
    assert len(teams) == 30
    keep = forecasts(teams, net(current), [1]).blend.sort_index()
    return teams, keep


def target(panel, cut):
    start = (pd.Timestamp(cut) + pd.Timedelta(days=2)).date().isoformat()
    test = panel[(panel.season == 2023) & panel.date.between(start, WINDOWS[cut])]
    assert len(test.team.unique()) == 30
    return net(test).sort_index(), dict(first_day=start, last_day=WINDOWS[cut],
                                        games=int(games(test).game.nunique()))


def tiers(teams):
    pools = {}
    tier = {}
    for club, roster in sorted(teams.items()):
        ids = sorted(zip(rotation(roster), [p['id'] for p in roster]), key=lambda t:(-t[0],t[1]))
        for k, group in enumerate(np.array_split([pid for _, pid in ids], 3)):
            pools[club,k] = group
            tier.update({pid:k for pid in group})
    return pools, tier


def routes(teams, real, rng):
    pools, tier = tiers(teams)
    slots = defaultdict(list)
    for src, dst, pid in real:
        slots[src, tier[pid]].append(dst)
    while True:
        moves = []
        for key, destinations in slots.items():
            selected = rng.choice(pools[key], len(destinations), replace=False)
            moves.extend((key[0], dst, int(pid)) for dst, pid in zip(destinations, selected))
        yield moves


def destinations(real, rng):
    src, dst, pid = map(np.asarray, zip(*real))
    while True:
        labels = rng.permutation(dst)
        if np.all(src != labels):
            yield list(zip(src.tolist(), labels.tolist(), pid.tolist()))


def random_pairs(teams, rng):
    codes = sorted(teams)
    while True:
        selected = rng.permutation(codes)[:20].tolist()
        # Each adjacent pair swaps one player. Selection is independent of later moves.
        yield [(c, selected[i ^ 1], teams[c][rng.integers(len(teams[c]))]['id'])
               for i, c in enumerate(selected)]


class Reallocate:
    """Batch teams as weighted sums. Reject any draw that would require capped minutes."""
    def __init__(self, teams):
        self.codes = sorted(teams)
        self.teams = teams
        self.index = {c:i for i,c in enumerate(self.codes)}
        self.stats = {}
        self.totals = np.zeros((len(self.codes), 3))
        for c in self.codes:
            for p in teams[c]:
                w = max(.1, p['mpg'])
                line = np.array([1., w, w*p['impact']])
                if p['id'] in self.stats:
                    raise ValueError('duplicate roster ID')
                self.stats[p['id']] = c, line
                self.totals[self.index[c]] += line
        self.max_weight = max(s[1] for _,s in self.stats.values())
        self.reference = strength(teams).loc[self.codes].to_numpy()

    def __call__(self, moves):
        out = self.totals.copy()
        sent = set()
        for src, dst, pid in moves:
            owner, line = self.stats[pid]
            if src != owner or src == dst or pid in sent:
                raise ValueError('invalid movement')
            sent.add(pid)
            out[self.index[src]] -= line
            out[self.index[dst]] += line
        if np.any(out[:,0] < 5):
            raise ValueError('invalid roster size')
        # 240 * max_weight / total_weight <= 48 guarantees no cap ever binds.
        if out[:,1].min() < self.max_weight * 5:
            return strength(changes(self.teams, moves)).loc[self.codes].to_numpy() - self.reference
        return 5 * out[:,2] / out[:,1] - self.reference


def forecasts_for(teams, stream):
    simulate = Reallocate(teams)
    predictions = []
    for i in range(N):
        moves = next(stream)
        change = simulate(moves)
        if i % 100 == 0:
            slow = strength(changes(teams,moves))-strength(teams)
            np.testing.assert_allclose(change, slow.loc[simulate.codes], atol=1e-10)
        predictions.append(change)
    return np.array(predictions)


def metrics(errors):
    return dict(rmse=float(np.sqrt(np.mean(errors**2))), mae=float(np.mean(abs(errors))),
                bias=float(np.mean(errors)))


def compare(errors, shifts):
    changed = errors + shifts
    ref = metrics(errors)
    return pd.DataFrame(dict(
        rmse_change=np.sqrt(np.mean(changed**2, axis=1))-ref['rmse'],
        mae_change=np.mean(abs(changed), axis=1)-ref['mae'],
        mse_change=np.mean(changed**2-errors**2, axis=1),
        bias=np.mean(changed, axis=1)))


def influence(ledger, errors, delta, codes):
    def group(t):
        return sorted(set(t.src) | set(t.dst))
    affected = group(ledger)
    assert len(affected)==20
    rows = []
    for name, sub in ledger.groupby('deal'):
        excluded = group(sub)
        mask = ~codes.isin(excluded)
        r = compare(errors[mask], delta[None,mask]).iloc[0]
        rows.append(dict(deal=name,excluded=' '.join(excluded),remaining=int(mask.sum()),**r.to_dict()))
    assert len(rows)==17
    included = codes.isin(affected)
    return pd.DataFrame(rows), compare(errors[included],delta[None,included]).iloc[0].to_dict()


def checksum(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def run():
    protocol = Path('placebo.md').read_bytes().split(b'\n## Findings\n')[0]
    if sha256(protocol).hexdigest() != DESIGN:
        raise ValueError('The registered placebo design has changed.')
    panel = pd.read_parquet('data/boxes.parquet',filters=[('season','<=',2023)])
    assert set(panel.season)=={2021,2022,2023} and panel.date.max()=='2024-04-14'
    summary = dict(design_sha256=DESIGN, draws=N, generator='PCG64', python=platform.python_version(),
                   packages={m:importlib.metadata.version(m) for m in
                             ['numpy','pandas','pyarrow','scipy','scikit-learn']},
                   inputs={p:checksum(p) for p in ['model.py','placebo.py','data/trades.csv','results/deadline.csv']},
                   panel_2021_2023_csv_sha256=sha256(panel.to_csv(index=False).encode()).hexdigest(),
                   windows={})
    scores = []
    for cut in WINDOWS:
        teams, keep = evidence(panel, cut)
        pair_seed=int(cut.replace('-',''))
        streams = [('random_pairs',pair_seed,random_pairs(teams,np.random.default_rng(pair_seed)))]
        if cut==REAL:
            ledger=pd.read_csv('data/trades.csv').dropna(subset=['pid']).astype({'pid':int})
            moves=list(ledger[['src','dst','pid']].itertuples(index=False,name=None))
            assert len(moves)==46
            delta=Reallocate(teams)(moves)
            streams.extend([('workload_tiers',20240208,routes(teams,moves,np.random.default_rng(20240208))),
                            ('destinations',20240209,destinations(moves,np.random.default_rng(20240209)))])
        # Finish all draws before reading the evaluation targets for this window.
        runs = [(name,seed,forecasts_for(teams,stream)) for name,seed,stream in streams]
        actual, info = target(panel,cut)
        assert actual.index.equals(keep.index)
        err=(keep-actual).to_numpy()
        info.update(keep=metrics(err), train_through=panel.loc[panel.date<cut,'date'].max(), controls={})
        if cut==REAL:
            before=pd.read_csv('results/deadline.csv',index_col=0).sort_index()
            assert before.index.equals(keep.index)
            np.testing.assert_allclose(np.stack([keep,delta,actual,keep+delta],axis=1),
                                       before[['keep','delta','actual','forecast']],atol=1e-9,rtol=0)
            omitted, involved = influence(ledger,err,delta,keep.index)
            omitted.to_csv('results/placebo_omit.csv',index=False,float_format='%.10f')
            info.update(recorded=metrics(err+delta),change=compare(err,delta[None,:]).iloc[0].to_dict(),
                        involved_change=involved, omit_range=[omitted.rmse_change.min(),omitted.rmse_change.max()],
                        omissions_reversing_sign=int((omitted.rmse_change>0).sum()))
        for name,seed,shifts in runs:
            table=compare(err,shifts)
            draws=table.rmse_change
            control=dict(seed=seed, q05=float(draws.quantile(.05)), median=float(draws.median()),
                         q95=float(draws.quantile(.95)), better_keep=int((draws<0).sum()))
            if cut==REAL:
                control['as_good_recorded']=int((draws<=info['change']['rmse_change']+1e-12).sum())
            info['controls'][name]=control
            scores.append(table.assign(cutoff=cut,control=name,draw=np.arange(1,N+1)))
        summary['windows'][cut]=info
    pd.concat(scores).to_csv('results/placebo_draws.csv',index=False,float_format='%.10f')
    summary['outputs']={f:checksum(f) for f in ['results/placebo_omit.csv','results/placebo_draws.csv']}
    Path('results/placebo_summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print(json.dumps(summary['windows'],indent=2))


class Checks(unittest.TestCase):
    def setUp(self):
        self.teams={c:[dict(id=100*i+j, mpg=j+2.,impact=(j-6.)/3) for j in range(14)]
                    for i,c in enumerate('ABCDEFGHIJKLMNOPQRST')}
        self.moves=[('A','B',1),('B','C',102),('C','A',203),('A','B',2)]

    def test_preserved(self):
        rng=np.random.default_rng(9)
        stream=routes(self.teams,self.moves,rng)
        _,tier=tiers(self.teams)
        for _ in range(20):
            sampled=next(stream)
            self.assertEqual(len(set(p for s,t,p in sampled)),len(self.moves))
            self.assertEqual(sorted((s,t,tier[p]) for s,t,p in sampled),
                             sorted((s,t,tier[p]) for s,t,p in self.moves))
            assigned=next(destinations(self.moves,rng))
            self.assertEqual(sorted(t for _,t,_ in assigned),sorted(t for _,t,_ in self.moves))
            self.assertEqual([(s,p) for s,_,p in assigned],[(s,p) for s,_,p in self.moves])
            self.assertTrue(all(s!=t for s,t,_ in assigned))

    def test_neutral_and_cap(self):
        calc=Reallocate(self.teams)
        np.testing.assert_allclose(calc([('A','B',1),('B','A',101)]),0,atol=1e-10)
        for invalid in [[('A','B',1),('A','C',1)],[('B','A',1)],[('A','A',1)]]:
            self.assertRaises(ValueError,calc,invalid)
        self.teams['A'][0]['mpg']=2000
        np.testing.assert_allclose(Reallocate(self.teams)(self.moves),
                                   strength(changes(self.teams,self.moves))-strength(self.teams))

    def test_window(self):
        t=pd.DataFrame([dict(game=d,season=2023,date=d,team=i,score=100,against=99,poss=100)
                        for d in ['2023-12-07','2023-12-08','2024-01-02','2024-01-03']
                        for i in range(30)])
        _,meta=target(t,'2023-12-06')
        self.assertEqual(meta['games'],2)
        e=np.array([1.,-3.,4.])
        self.assertEqual(compare(e,-e[None,:]).rmse_change.iloc[0],-np.sqrt(26/3))


if __name__=='__main__':
    run()
