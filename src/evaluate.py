"""Rolling opening-roster evaluation and diagnostics."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from model import build,center,features,forecasts,games,net

HALVES=(.5,1,2,np.inf)
def measure(frame,keys):
    e=frame[keys].subtract(frame.actual,axis=0)
    return pd.DataFrame(dict(rmse=np.sqrt((e**2).mean()),mae=e.abs().mean(),bias=e.mean()))

def snapshot(df,year):
    # Opening game IDs and listed names only. No outcome or minutes from forecast season.
    current=df[df.season==year]
    listing=current.loc[current.date==current.groupby('team').date.transform('min'),
                        ['team','pid','name','pos']]
    past=df[df.season<year]
    assert len(listing.team.unique())==30 and not listing.pid.duplicated().any()
    teams=build(past,f'{year}-10-01',listing,HALVES)
    pred=forecasts(teams,net(past[past.season==year-1]),HALVES)
    x=pd.DataFrame({k:features(v) for k,v in teams.items()}).T.loc[pred.index]
    return teams,pred,x

def run(end):
    df=pd.read_parquet('data/boxes.parquet',filters=[('season','<=',end)])
    records=[]
    train=[]
    roster=[]
    for year in range(2022,end+1):
        teams,pred,x=snapshot(df,year)
        # Residual role correction from earlier seasons only. First fold has no prior residuals.
        pred['roles']=pred.blend
        if train:
            xx,yy=zip(*train)
            m=make_pipeline(StandardScaler(),Ridge(alpha=100))
            m.fit(pd.concat(xx),pd.concat(yy))
            pred['roles']+=center(pd.Series(m.predict(x),index=pred.index))
        actual=df[df.season==year]
        pred['actual']=net(actual)
        train.append((x,pred.actual-pred.blend))
        # Oracle diagnostic uses actual minutes and zero impact for players missing at opening.
        impacts={p['id']:p['impact'] for v in teams.values() for p in v}
        weighted=actual.minutes*actual.pid.map(impacts).fillna(0)/48
        pred['oracle_minutes']=center(weighted.groupby(actual.team).sum()/games(actual).groupby('team').size())
        pred['season']=year
        records.append(pred.rename_axis('team').reset_index())
        for k,v in teams.items():
            roster.extend(dict(team=k,season=year,**p) for p in v)
    all_rows=pd.concat(records,ignore_index=True)
    assert all_rows.notna().all().all()
    all_rows.to_csv('results/seasons.csv',index=False)
    pd.DataFrame(roster).to_csv('results/opening.csv',index=False)
    keys=pred.columns.drop(['actual','season'])
    squared=all_rows[keys].subtract(all_rows.actual,axis=0)**2
    paired=squared.subtract(squared.regressed,axis=0)
    paired[['season','team']]=all_rows[['season','team']]
    paired.to_csv('results/paired_vs_regressed.csv',index=False)
    summary={}
    for key,group in list(all_rows.groupby('season'))+[('development',all_rows[all_rows.season<2025])]:
        summary[key]=measure(group,keys)
    scores=pd.concat(summary,names=['season','model'])
    scores.to_csv('results/metrics.csv')
    print(scores.rmse.unstack(0).round(3))
if __name__=='__main__':
    run(2025 if '--final' in sys.argv else 2024)
