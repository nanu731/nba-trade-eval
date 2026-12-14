"""Build a self-contained Trade Lab with an explicit data contract."""
import json
from pathlib import Path

import pandas as pd


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def attach_profiles(snapshots):
    """Observed scoring and passing for display only. Never use future box rows."""
    fields = ['season','date','pid','pts','ast','minutes']
    boxes = pd.read_parquet('data/boxes.parquet', columns=fields, filters=[('season','<',2025)])
    for key, snap in snapshots.items():
        prior = boxes[(boxes.season==2023) & (boxes.date<'2024-02-07')] if key=='deadline' else boxes[boxes.season==int(key)-1]
        totals = prior.groupby('pid')[['minutes','pts','ast']].sum().to_dict('index')
        last = prior.groupby('pid').date.max().to_dict()
        for club in snap['teams'].values():
            for p in club['players']:
                t = totals.get(p['id'])
                p['line'] = [round(t['minutes'],1), t['pts'], t['ast']] if t and t['minutes']>0 else None
                if key=='deadline':
                    p['last'] = last[p['id']]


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
    attach_profiles(snapshots)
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
    return dict(additions=adjusted['additions'],departures=departures.to_dict('records'),gafford=load('data/gafford.json'),
                calibration=load('results/calibration_summary.json'),fit=fit,placebo=checks,
                playoffs=pd.read_csv('results/playoffs_metrics.csv').query("unit=='game'").to_dict('records'), snapshots=snapshots, scores=scores, metrics=metrics.to_dict('index'),
                packages=packages, finance=load('data/finance.json'),
                draft=pd.read_csv('results/draft.csv').to_dict('records'))


def export():
    data = json.dumps(payload(), allow_nan=False, separators=(',',':')).replace('<',r'\u003c')
    text = Path('template.html').read_text(encoding='utf-8')
    for key, filename in [('STYLE','lab.css'),('EXTRAS','extras.html'),('ENGINE','engine.js'),
                          ('APP','app.js'),('COMPARISON','comparison.js'),('PANELS','extras.js'),('DATA',None)]:
        token = '__'+key+'__'
        assert text.count(token)==1, token
        text = text.replace(token, Path(filename).read_text(encoding='utf-8') if filename else data)
    Path('TradeLab.html').write_text(text, encoding='utf-8', newline='\n')


if __name__=='__main__':
    export()
