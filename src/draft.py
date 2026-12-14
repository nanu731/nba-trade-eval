"""Re-estimate the NSL draft curve using cohorts mature before Feb 2024 only."""
import os
from pathlib import Path
import pandas as pd
import numpy as np
from hashlib import sha256

def fit_windows(df):
    d=df[(df.draft_year+4<=2023)&(df.horizon==4)&df.complete&df.eligible].dropna(subset=['war'])
    assert d.draft_year.max()==2019 and not d.duplicated(['draft_year','pick']).any()
    picks=np.arange(1,61)
    fit=lambda v:np.polyval(np.polyfit(np.log(v.pick),v.war,1),np.log(picks))
    # Draw whole draft classes to preserve dependence among selections.
    rng=np.random.default_rng(20261214)
    groups=list(dict(tuple(d.groupby('draft_year'))).values())
    curves=np.array([fit(pd.concat([groups[i] for i in rng.integers(0,len(groups),len(groups))])) for _ in range(500)])
    table=pd.DataFrame({'pick':picks,'war':fit(d),'low':np.quantile(curves,.05,axis=0),
                        'high':np.quantile(curves,.95,axis=0)})
    return table,len(d)

if __name__=='__main__':
    path=Path(os.environ.get('DRAFT_WINDOWS','~/Documents/GitHub/nba-draft-success/data/private/.source-player-windows.csv')).expanduser()
    table,n=fit_windows(pd.read_csv(path))
    table.to_csv('results/draft.csv',index=False)
    print(n,sha256(path.read_bytes()).hexdigest())
    print(table.iloc[[0,29,30,44,59]])
