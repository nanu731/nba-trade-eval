"""Expose the frozen six-month challenger and paired refits without any outcome data."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from model import matrix, center, strength


def snapshot(roster, year, n=200):
    cut = f'{year}-10-01'
    past = pd.read_parquet('data/boxes.parquet', filters=[('season', '<', year)])
    h, ids, home, away = matrix(past)
    days = (pd.Timestamp(cut) - pd.to_datetime(h.date)).dt.days.to_numpy()
    assert days.min() > 0
    blocks, weeks = pd.factorize(days // 7)
    weights = 2. ** (-days / (365.25 * .5))
    x, y = home - away, (100 * (h.score - h.against) / h.poss).to_numpy()
    def fit(w):
        return Ridge(alpha=12, solver='lsqr', tol=1e-7).fit(x, y, sample_weight=w).coef_
    listed = roster.loc[roster.season == year].rename(columns={'0.5':'impact'})
    assert len(listed.team.unique()) == 30 and listed.id.is_unique
    positions = pd.Index(ids).get_indexer(listed.id)
    # A rookie or previously unseen player retains the zero prior in every draw.
    def aligned(values):
        return np.where(positions < 0, 0., values[positions])
    np.testing.assert_allclose(aligned(fit(weights)), listed.impact, atol=1e-7)
    rng = np.random.default_rng(year * 10000 + 1001)
    draws = []
    for _ in range(n):
        w = weights * rng.exponential(size=len(weeks))[blocks]
        draws.append(aligned(fit(w * weights.sum() / w.sum())))
    cols = ['id','name','pos','mpg','minutes','impact']
    teams = {k:g[cols].to_dict('records') for k,g in listed.groupby('team')}
    scores = center(strength(teams))
    return {'cut':cut, 'teams':{k:{'net':scores[k], 'players':v} for k,v in teams.items()},
            'draws':dict(zip(map(str, listed.id), np.rint(np.array(draws).T * 100).astype(int).tolist()))}


if __name__ == '__main__':
    roster = pd.read_csv('results/opening.csv', usecols=['season','team','id','name','pos','mpg','minutes','0.5'])
    snapshots = {str(year):snapshot(roster,year) for year in sorted(roster.season.unique().tolist())}
    Path('results/season_lab.json').write_text(json.dumps(snapshots, allow_nan=False, separators=(',',':')))
    print('Reproduced opening impacts and refits', list(snapshots))
