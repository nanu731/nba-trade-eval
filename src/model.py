"""Retrospective forecasts. All estimators accept past games only."""
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.linear_model import Ridge

def games(df):
    return df.drop_duplicates(['game','team'])

def net(df):
    summary=games(df).groupby('team')[['score','against','poss']].sum()
    return 100*(summary.score-summary.against)/summary.poss

def rotation(players):
    if len(players)<5:
        raise ValueError('Fewer than five players')
    # Preserve relative workloads until the 48-minute limit binds.
    w=np.array([max(p['mpg'],.1) for p in players], dtype=float)
    assigned=np.zeros_like(w)
    for _ in range(len(w)):
        free=assigned==0
        proposed=(240-assigned.sum())*w[free]/w[free].sum()
        assigned[free]=np.where(proposed>=48,48,0) if proposed.max()>48 else proposed
        if assigned.min()>0:
            break
    assert abs(assigned.sum()-240)<1e-6 and max(assigned)<=48.00001
    return assigned

def raw(players,key='impact'):
    return rotation(players) @ [p[key] for p in players]/48

def changes(teams, moves):
    """Atomically transfer players. A blank destination removes a player."""
    r={k:list(v) for k,v in teams.items()}
    sent=set()
    for src,dst,pid in moves:
        if pid in sent or src==dst:
            raise ValueError('Duplicate transfer')
        player=next(p for p in teams[src] if p['id']==pid)
        r[src].remove(player)
        if dst:
            r[dst].append(player)
        sent.add(pid)
    return r

def matrix(df):
    h=games(df)
    h=h[h.home].sort_values('game').reset_index(drop=True)
    i=pd.Index(h.game).get_indexer(df.game)
    j,pids=pd.factorize(df.pid,sort=True)
    assert i.min()>=0
    side=[]
    for mask in [df.home,~df.home]:
        side.append(sparse.csr_matrix((df.minutes[mask].to_numpy()/48,(i[mask],j[mask])),
                                      shape=(len(h),len(pids))))
    return h,pids,*side

def fit(df,cut,halves):
    h,pids,a,b=matrix(df)
    days=(pd.Timestamp(cut)-pd.to_datetime(h.date)).dt.days.to_numpy()
    assert days.min()>0
    y=(100*(h.score-h.against)/h.poss).to_numpy()
    out={}
    for hl in halves:
        weights=2.**(-days/(365.25*hl))
        reg=Ridge(alpha=12,solver='lsqr',tol=1e-7).fit(a-b,y,sample_weight=weights)
        out[str(hl)]=reg.coef_
    design=sparse.bmat([[a,b],[b,a]],format='csr')
    design=sparse.hstack([design,np.r_[np.ones(len(h)),-np.ones(len(h))][:,None]])
    target=np.r_[100*h.score/h.poss,100*h.against/h.poss]
    w=2.**(-days/365.25)
    coef=Ridge(alpha=6,solver='lsqr',tol=1e-7).fit(design,target,sample_weight=np.tile(w,2)).coef_
    out['off'],out['defense']=coef[:len(pids)],-coef[len(pids):-1]
    out['impact']=out['off']+out['defense']
    return pd.DataFrame(out,index=pids)

def skills(df,cut):
    # Exposure-adjusted per-36 profile, relative to league. Use only earlier records.
    stats=['fg3a','ast','oreb','dreb','tov','fta','stl','blk','fga']
    days=(pd.Timestamp(cut)-pd.to_datetime(df.date)).dt.days
    w=2.**(-days/365.25)
    total=df[['minutes',*stats]].multiply(w,axis=0).groupby(df.pid).sum()
    mu=total[stats].sum()/total.minutes.sum()
    rates=(total[stats]-np.outer(total.minutes,mu)).div(total.minutes+400,axis=0)*36
    rates.columns=['s_'+s for s in stats]
    recent=2.**(-days/120)
    rates['mpg']=((df.minutes*recent).groupby(df.pid).sum()+24)/(
        (recent*(df.minutes>0)).groupby(df.pid).sum()+2)
    rates['minutes']=total.minutes
    return rates

def build(df,cut,listing,halves=(1,)):
    p=fit(df,cut,halves).join(skills(df,cut))
    players=listing[['team','pid','name','pos']].drop_duplicates('pid',keep='last').join(p,on='pid')
    players['mpg']=players.mpg.fillna(12)
    players['pos']=players.pos.fillna('?')
    players=players.fillna(0).rename(columns={'pid':'id'})
    return {k:g.sort_values('mpg',ascending=False).drop(columns='team').to_dict('records')
            for k,g in players.groupby('team')}

def strength(teams,key='impact'):
    return pd.Series({k:raw(players,key) for k,players in teams.items()})

def center(series):
    return series-series.mean()

def forecasts(teams,base,halves):
    joint=center(strength(teams))
    prediction=pd.DataFrame({'zero':0.,'prior':base,'regressed':.65*base,
                             'joint':joint,'blend':.65*base+.35*joint})
    for hl in halves:
        prediction['ridge_'+str(hl)]=center(strength(teams,str(hl)))
    return prediction

def features(players):
    # Role balance: average spacing, passing and rim pressure, their products,
    # defensive events, rebounding and concentration of creation.
    keys='fg3a ast oreb dreb tov fta stl blk fga'.split()
    x=np.array([[p['s_'+k] for k in keys] for p in players])
    weights=rotation(players)/240
    mean=weights@x
    spacing,passing,orb,drb,to,ft,stl,blk,fga=mean
    return np.r_[mean,spacing*passing,spacing*ft,spacing*orb,drb*blk,passing*to,
                 weights@((x[:,1]-passing)**2),weights@((x[:,-1]-fga)**2)]
