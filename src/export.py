"""Build a self-contained Trade Lab with an explicit data contract."""
import json
from hashlib import sha256
from pathlib import Path

import pandas as pd


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def attach_profiles(snapshots, openings):
    """Observed scoring and passing for display only. Never use future box rows."""
    fields = ['season','date','pid','pts','ast','minutes']
    boxes = pd.read_parquet('data/boxes.parquet', columns=fields, filters=[('season','<',2025)])
    for key, snap in snapshots.items():
        prior = boxes[(boxes.season==2023) & (boxes.date<'2024-02-07')] if key=='deadline' else boxes[boxes.season==int(key)-1]
        totals = prior.groupby('pid')[['minutes','pts','ast']].sum().to_dict('index')
        last = prior.groupby('pid').date.max().to_dict()
        players = [p for club in snap['teams'].values() for p in club['players']]
        if key in openings:
            players.extend(r['player'] for r in openings[key]['additions'])
        for p in players:
            t = totals.get(p['id'])
            p['line'] = [round(t['minutes'],1), t['pts'], t['ast']] if t and t['minutes']>0 else None
            if key=='deadline':
                p['last'] = last[p['id']]


def annual_charges(deadline, packages):
    """Validate identities and the 46-mover coverage before embedding money."""
    frame = pd.read_csv('data/charges.csv',keep_default_na=False)
    names = {p['id']:p['name'] for club in deadline['teams'].values() for p in club['players']}
    if not frame.pid.is_unique or not pd.api.types.is_integer_dtype(frame.usd) or (frame.usd <= 0).any():
        raise ValueError('Invalid annual charge')
    for r in frame.itertuples():
        if names.get(r.pid) != r.name or not r.url.startswith('https://') or not r.note.strip():
            raise ValueError(f'Invalid salary evidence for {r.pid} {r.name} {names.get(r.pid)}')
    movers = {p['pid'] for d in packages for p in d['players']}
    if not movers.issubset(frame.pid):
        raise ValueError('Missing charge for a recorded mover')
    return frame.set_index('pid').to_dict('index')


def deadline_checks(deadline, additions):
    context = load('results/context_check.json')
    box = load('results/box_prior.json')
    players = [p for t in deadline['teams'].values() for p in t['players']]
    players.extend(row['player'] for row in additions)
    ids = {str(p['id']) for p in players}
    fits = {'Six-month fit': box['direct'], 'With box stats': box['impact'],
            'Team margins removed': context['residual']}
    if any(set(fit) != ids for fit in fits.values()):
        raise ValueError('Incomplete deadline comparison')
    for player in players:
        if abs(context['original'][str(player['id'])] - player['impact']) > 1e-7:
            raise ValueError('Deadline fit mismatch')
    return dict(fits=fits, scores=box['scores']['pooled'])


def payload():
    deadline = load('results/replay.json')
    for club in deadline['teams'].values():
        club['players'] = [{k:p[k] for k in ('id','name','pos','mpg','impact','minutes')}
                           for p in club['players']]
    draws = pd.read_csv('results/sensitivity.csv',index_col=0)
    deadline['draws'] = {str(i):list(map(int,row)) for i,row in (draws*100).round().iterrows()}
    scores = deadline.pop('results')
    assert {r['team'] for r in scores} == set(deadline['teams']) and len(scores) == 30
    snapshots = {'deadline':deadline, **load('results/season_lab.json')}
    membership = load('results/opening_sensitivity.json')
    for key, change in membership['changes'].items():
        source = snapshots[key]
        overlap = sha256(json.dumps(source['draws'], sort_keys=True).encode()).hexdigest()
        if change.pop('overlap_sha256') != overlap:
            raise ValueError('Restored player draws do not match the original refit sequence')
        for c, expected in change.pop('original').items():
            if abs(source['teams'][c]['net'] - expected) > 1e-8:
                raise ValueError('Original opening estimate changed')
        for row in change['additions']:
            assert str(row['player']['id']) not in source['draws'] and len(row['draws']) == 200
            row['player']['candidate'] = True
    attach_profiles(snapshots, membership['changes'])
    for snap in snapshots.values():
        ids = [str(p['id']) for v in snap['teams'].values() for p in v['players']]
        assert len(ids) == len(set(ids)) and set(ids) == set(snap['draws'])
        assert all(len(row)==200 for row in snap['draws'].values())
        assert set(snap['teams']) == set(deadline['teams'])
    stats = pd.read_csv('results/metrics.csv',dtype={'season':str})
    metrics = stats[stats.model!='oracle_minutes'].pivot(index='model',columns='season',values='rmse')
    departures = pd.read_csv('data/roster_evidence.csv',keep_default_na=False)
    assert departures.pid.is_unique and (departures.date < '2024-02-07').all()
    assert departures.url.str.startswith('https://').all()
    assert set(departures.dst) <= set(deadline['teams'])|{''}
    for r in departures.itertuples():
        assert any(p['id']==r.pid and p['last']==r.last for p in deadline['teams'][r.team]['players'])
    packages=load('results/packages.json')
    assert not set(departures.pid).intersection(p['pid'] for d in packages for p in d['players'])
    summary=load('results/placebo_summary.json')
    window=summary['windows']['2024-02-07']
    checks=dict(n=summary['draws'],shuffled=window['controls']['destinations']['as_good_recorded'],
                reversals=window['omissions_reversing_sign'])
    fit=pd.read_csv('results/fit_metrics.csv').query("sample=='evaluable'").set_index('model').rmse.to_dict()
    adjusted=load('results/adjusted.json')
    assert all(len(a['draws'])==200 and a['date']<'2024-02-07' for a in adjusted['additions'])
    return dict(checks=deadline_checks(deadline, adjusted['additions']),
                openings=membership['changes'], openingSummary=membership['summary'],
                continuity=load('results/continuity.json')['metrics'], charges=annual_charges(deadline, packages), additions=adjusted['additions'],departures=departures.to_dict('records'),gafford=load('data/gafford.json'),
                calibration=load('results/calibration_summary.json'),fit=fit,placebo=checks,
                playoffs=pd.read_csv('results/playoffs_metrics.csv').query("unit=='game'").to_dict('records'), snapshots=snapshots, scores=scores, metrics=metrics.to_dict('index'),
                packages=packages, finance=load('data/finance.json'),
                draft=pd.read_csv('results/draft.csv').to_dict('records'))


def export():
    data = json.dumps(payload(), allow_nan=False, separators=(',',':')).replace('<',r'\u003c')
    text = Path('template.html').read_text(encoding='utf-8')
    for key, filename in [('STYLE','lab.css'),('EXTRAS','extras.html'),('ENGINE','engine.js'),
                          ('APP','app.js'),('COMPARISON','comparison.js'),('CHARGES','charges.js'),('PANELS','extras.js'),('DATA',None)]:
        token = '__'+key+'__'
        assert text.count(token)==1, token
        text = text.replace(token, Path(filename).read_text(encoding='utf-8') if filename else data)
    Path('TradeLab.html').write_text(text, encoding='utf-8', newline='\n')


if __name__=='__main__':
    export()
