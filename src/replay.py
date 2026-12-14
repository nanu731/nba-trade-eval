"""February 2024 replay and 30-team basketball-only scenarios."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
from model import build, changes, forecasts, net, raw, rotation, strength, games
from evaluate import measure

def case_list(trades):
    cases=[]
    for deal,group in trades.groupby('deal'):
        codes=sorted(set(group.src)|set(group.dst))
        if len(codes)!=2: continue
        a,b=codes if deal!='bogdanovic' else ['NY','DET']
        cases.append(dict(a=a,b=b,title=f'{a} / {b} · {group.name.iloc[0]}',
                          send=group.pid[group.src==a].tolist(),receive=group.pid[group.src==b].tolist()))
    return sorted(cases,key=lambda x:x['a']!='NY')

def cross(teams):
    """Value relative to minutes freed on departure or displaced on arrival."""
    base=strength(teams)
    rows=[]
    for src,v in teams.items():
        for p in v:
            loss=base[src]-raw([q for q in v if q!=p])
            for dst,w in teams.items():
                if src==dst: continue
                added=w+[p]
                rows.append([src,p['id'],p['name'],loss,dst,raw(added)-base[dst],
                             rotation(added)[-1]])
    pd.DataFrame(rows,columns='team id name loss destination gain minutes'.split()).to_csv(
        'results/destinations.csv',index=False)

def run():
    df=pd.read_parquet('data/boxes.parquet',filters=[('season','<=',2023)])
    past=df[df.date<'2024-02-07']
    curr=past[past.season==2023]
    trades=pd.read_csv('data/trades.csv').dropna(subset=['pid']).astype({'pid':int})
    listing=curr.sort_values(['date','game']).drop_duplicates('pid',keep='last').copy()
    # Condition on known transaction participants, including anyone missing a prior listing.
    for t in trades.itertuples():
        if t.pid not in listing.pid.values:
            raise ValueError(t)
        assert listing.loc[listing.pid==t.pid,'team'].item()==t.src
    teams=build(past,'2024-02-07',listing)
    assert len(teams)==30
    roster=pd.DataFrame([dict(team=k,mp=m,**p) for k,v in teams.items()
                         for p,m in zip(v,rotation(v))])
    roster.to_csv('results/rosters.csv',index=False)
    moves=list(trades[['src','dst','pid']].itertuples(index=False,name=None))
    after=changes(teams,moves)
    base=net(curr)
    keep=forecasts(teams,base,[1]).blend
    delta=strength(after)-strength(teams)
    test=df[(df.date>'2024-02-08')&(df.season==2023)]
    results=pd.DataFrame(dict(baseline=base,regressed=.65*base,keep=keep,delta=delta,
          forecast=keep+delta,actual=net(test),games=games(test).groupby('team').size()))
    assert len(results)==30 and not results.isna().any().any()
    results.to_csv('results/deadline.csv')
    print(measure(results,['baseline','regressed','keep','forecast']))
    print(results.loc[['NY','DET']].round(2))
    data={'teams':{k:dict(net=keep[k],players=v) for k,v in teams.items()},
          'cases':case_list(trades),'results':results.rename_axis('team').reset_index().to_dict('records')}
    Path('results/replay.json').write_text(json.dumps(data,allow_nan=False))
    cross(teams)
if __name__=='__main__':
    run()
