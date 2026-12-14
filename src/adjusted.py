"""Pre-deadline roster sensitivity. Does not read outcomes after the cutoff."""
from pathlib import Path
from hashlib import sha256
from datetime import date
from urllib.parse import urlsplit
import json
import platform
import pandas as pd
import numpy as np

import model
from roster_evidence import load_inputs, validate, CUTOFF
from uncertainty import resample


def restore(assignments, past, additions):
    if not additions.pid.is_unique or set(additions.pid).intersection(assignments):
        raise ValueError('Addition already listed')
    if past.date.max() >= CUTOFF:
        raise ValueError('Future evidence')
    result = dict(assignments)
    for r in additions.itertuples():
        if not (r.team in assignments.values() and urlsplit(r.url).scheme=='https'
                and urlsplit(r.url).hostname and str(r.note).strip()
                and date.fromisoformat(r.date)<date.fromisoformat(CUTOFF)):
            raise ValueError('Missing dated evidence')
        prior=past.loc[past.pid==r.pid]
        if prior.empty or prior.minutes.sum()<=0 or prior.season.max()>=2023 or r.name not in set(prior.name):
            raise ValueError('Unverified previous player record '+r.name)
        result[r.pid]=r.team
    return result


def generate():
    past=pd.read_parquet('data/boxes.parquet',filters=[('date','<',CUTOFF)])
    history, evidence, moves=load_inputs()
    changes,_=validate(history,evidence,moves)
    additions=pd.read_csv('data/roster_additions.csv',keep_default_na=False)
    assignments=restore(changes,past,additions)
    latest=past.sort_values(['date','game']).drop_duplicates('pid',keep='last').set_index('pid')
    listing=latest.loc[list(assignments)].copy()
    listing['team']=pd.Series(assignments)
    teams=model.build(past,CUTOFF,listing.reset_index())
    keep=model.forecasts(teams,model.net(past[past.season==2023]),[1]).blend
    raw=model.strength(teams)
    transfers=pd.read_csv('data/trades.csv').dropna(subset=['pid']).astype({'pid':int})
    after=model.changes(teams,list(transfers[['src','dst','pid']].itertuples(index=False,name=None)))
    delta=model.strength(after)-raw
    baseline=pd.read_csv('results/rosters.csv').set_index('id')
    players={p['id']:p for team in teams.values() for p in team}
    assert len(players)==len(assignments)
    for pid in set(players)&set(baseline.index):
        for col in ('mpg','impact'):
            assert abs(players[pid][col]-baseline.at[pid,col])<1e-8
    draws=resample(past)
    existing=pd.read_csv('results/sensitivity.csv',index_col=0)
    np.testing.assert_allclose(draws.loc[existing.index].round(4),existing,atol=1e-7)
    extra=[]
    for row in additions.to_dict('records'):
        pid=row['pid']
        p=players[pid]
        extra.append(dict(**row,player={**{k:p[k] for k in ('id','name','pos','mpg','impact','minutes')},
                           'line':None,'priorOnly':True},draws=np.rint(draws.loc[pid]*100).astype(int).tolist()))
    ref={k:dict(net=keep[k],delta=delta[k],ids=sorted(p['id'] for p in v)) for k,v in teams.items()}
    cases={}
    for deal,rows in transfers.groupby('deal'):
        dest=model.changes(teams,list(rows[['src','dst','pid']].itertuples(index=False,name=None)))
        cases[deal]=(model.strength(dest)-raw).to_dict()
    paths=['data/roster_additions.csv','data/roster_evidence.csv','data/trades.csv','model.py','adjusted.py','uncertainty.py']
    result=dict(additions=extra, teams=ref, cases=cases, cutoff=CUTOFF, seed=20240207,
                python=platform.python_version(), input_hashes={p:sha256(Path(p).read_bytes()).hexdigest() for p in paths},
                training_sha256=sha256(past.to_csv(index=False).encode()).hexdigest())
    Path('results/adjusted.json').write_text(json.dumps(result,allow_nan=False,indent=2)+'\n')
    print(len(players),'players',len(extra),'restored','Knicks and Pistons',cases['bogdanovic']['NY'],cases['bogdanovic']['DET'])


if __name__=='__main__':
    generate()
