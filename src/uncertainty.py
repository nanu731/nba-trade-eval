"""Paired sensitivity to historical game weights, fixed roster and rotation inputs."""
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from model import matrix
from pathlib import Path

def resample(df,n=200):
    h,ids,a,b=matrix(df)
    days=(pd.Timestamp('2024-02-07')-pd.to_datetime(h.date)).dt.days.to_numpy()
    assert days.min()>0
    blocks,keys=pd.factorize(days//7)
    x=a-b
    y=(100*(h.score-h.against)/h.poss).to_numpy()
    rand=np.random.default_rng(20240207)
    res=[]
    for i in range(n):
        weight=2.**(-days/365.25)*rand.exponential(size=len(keys))[blocks]
        weight*=np.sum(2.**(-days/365.25))/weight.sum()
        # For complete paired home/away rows, differencing the joint objective
        # gives direct net ridge with alpha=6 and an unpenalized home intercept
        # to very close approximation. Use explicit penalized intercept instead.
        from scipy.sparse import hstack
        # Net home shift = 2 * home coefficient. Penalty = 6 / 2 on shift.
        design=hstack([x,np.full((len(y),1),np.sqrt(2))])
        reg=Ridge(alpha=6,fit_intercept=False,solver='lsqr',tol=1e-7)
        res.append(reg.fit(design,y,sample_weight=weight).coef_[:-1])
    return pd.DataFrame(np.array(res).T,index=ids)
if __name__=='__main__':
    past=pd.read_parquet('data/boxes.parquet',filters=[('date','<','2024-02-07')])
    sample=resample(past)
    ids=pd.read_csv('results/rosters.csv').id
    sample.loc[ids].round(4).to_csv('results/sensitivity.csv',index_label='id')
