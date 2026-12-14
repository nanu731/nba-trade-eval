"""Development-only opening membership sensitivity. See opening_sensitivity.md."""
from hashlib import sha256
from pathlib import Path
import json
import platform

import numpy as np
import pandas as pd

import model
from opening_audit import panels, validate
from season_lab import snapshot


def augment(past, first, candidates, year):
    if year not in (2023, 2024) or past.date.max() >= f'{year}-10-01':
        raise ValueError('Unexpected forecast window')
    if not candidates.review.eq('candidate').all() or not candidates.season.eq(year).all():
        raise ValueError('Unresolved membership')
    ids = pd.concat([first, candidates])[['team', 'pid', 'name']]
    if ids.pid.duplicated().any() or ids.team.nunique() != 30:
        raise ValueError('Roster collision')
    ids['pos'] = ids.pid.map(past.sort_values('date').drop_duplicates('pid',keep='last').set_index('pid').pos)
    fitted = model.build(past, f'{year}-10-01', ids, (.5,))
    rows = pd.DataFrame([dict(team=k,season=year,**p) for k,players in fitted.items() for p in players])
    return snapshot(rows.drop(columns='impact'), year)


def metrics(records):
    gap = records.expanded - records.original
    def rmse(v):
        return float(np.sqrt(np.mean((v-records.actual)**2)))
    return dict(n=len(records), original=rmse(records.original), expanded=rmse(records.expanded),
                mean_change=float(gap.abs().mean()), max_change=float(gap.abs().max()))


def run():
    path = Path('data/boxes.parquet')
    first, past_ids, _ = panels(path)
    edits = pd.read_csv('data/opening_audit.csv', dtype={'game':str})
    validate(edits, first, past_ids)
    rows, changes = [], {}
    for year in (2023, 2024):
        members = first[first.season.eq(year)]
        add = edits[edits.season.eq(year) & edits.review.eq('candidate')]
        past = pd.read_parquet(path, filters=[('season','<',year)])
        alt = augment(past, members, add, year)
        # Use only the earlier opening folds for the reference. No later outcomes.
        original = model.build(past, f'{year}-10-01', members.assign(pos='?'), (.5,))
        pred = model.center(model.strength(original, '0.5'))
        new = {c:t['net'] for c,t in alt['teams'].items()}
        added_ids = set(add.pid)
        extra = {p['id']: dict(team=c, player=p, draws=alt['draws'][str(p['id'])])
                 for c,t in alt['teams'].items() for p in t['players'] if p['id'] in added_ids}
        assert set(extra) == set(add.pid) and all(r['player']['minutes'] > 0 for r in extra.values())
        overlap = {k:v for k,v in alt['draws'].items() if int(k) not in added_ids}
        changes[str(year)] = dict(additions=list(extra.values()), net=new, original=pred.to_dict(),
                                  overlap_sha256=sha256(json.dumps(overlap,sort_keys=True).encode()).hexdigest())
        current = pd.read_parquet(path, filters=[('season','==',year)])
        actual = model.net(current)
        rows.extend(dict(season=year,team=c,original=pred[c],expanded=new[c],actual=actual[c],
                         added=int(add.team.eq(c).sum())) for c in pred.index)
    scores = pd.DataFrame(rows)
    assert len(scores) == 60 and scores.added.sum()==93
    summary = {str(y):metrics(g) for y,g in scores.groupby('season')}
    summary['pooled'] = metrics(scores)
    sources = ['data/boxes.parquet','data/opening_audit.csv','opening_sensitivity.py','opening_audit.py',
               'model.py','season_lab.py','opening_sensitivity.md']
    output = dict(summary=summary, changes=changes, seeds=[20231001,20241001], python=platform.python_version(),
                  hashes={p:sha256(Path(p).read_bytes()).hexdigest() for p in sources})
    Path('results/opening_sensitivity.json').write_text(json.dumps(output,allow_nan=False)+'\n')
    scores.to_csv('results/opening_sensitivity.csv',index=False)
    print(summary)


if __name__=='__main__':
    run()
