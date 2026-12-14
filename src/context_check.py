"""How much of each February coefficient survives removing club-season margins?"""
from hashlib import sha256
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import scipy
from scipy import sparse
from scipy.sparse.linalg import lsmr, spsolve

CUTOFF = '2024-02-07'


def decompose(past):
    """Independent weighted normal equations for the differenced deadline model."""
    games = past[past.home].drop_duplicates('game').set_index('game').sort_index()
    days = (pd.Timestamp(CUTOFF) - pd.to_datetime(games.date)).dt.days.to_numpy()
    if not past.date.lt(CUTOFF).all() or len(games) != past.game.nunique():
        raise ValueError('Expected paired pre-deadline games only')
    minutes = past.groupby(['game', 'home']).minutes.sum()
    if len(minutes) != 2 * len(games) or not np.allclose(minutes, 240):
        raise ValueError('Expected 240 normalized minutes on each side')
    w = 2. ** (-days / 365.25)
    margin = (100 * (games.score - games.against) / games.poss).to_numpy()
    labels = pd.Index(sorted(set(zip(games.season, games.team))), tupleize_cols=False)
    home = labels.get_indexer(list(zip(games.season, games.team)))
    away = labels.get_indexer(list(zip(games.season, games.opp)))
    n = len(games)
    team = sparse.csr_matrix((np.repeat([1., -1.], n),
                              (np.tile(np.arange(n), 2), np.r_[home, away])), shape=(n, len(labels)))
    clubs = sparse.hstack([team, np.ones((n, 1))], format='csr')
    fit = lsmr(sparse.diags(np.sqrt(w)) @ clubs, np.sqrt(w) * margin, atol=1e-13, btol=1e-13)[0]
    team_margin = team @ fit[:-1]
    residual = margin - team_margin - fit[-1]
    np.testing.assert_allclose(clubs.T @ (w * residual), 0, atol=1e-7)

    ids = pd.Index(sorted(past.pid.unique()))
    signed = np.where(past.home, 1., -1.) * past.minutes / 48
    player = sparse.csr_matrix((signed, (games.index.get_indexer(past.game),
                                         ids.get_indexer(past.pid))), shape=(n, len(ids)))
    # Differencing the two scoring equations gives penalty 6 on player effects
    # and 3 on home advantage. The sqrt(2) feature implements this with one penalty.
    x = sparse.hstack([player, np.full((n, 1), np.sqrt(2.))], format='csr')
    targets = np.column_stack([margin, team_margin, np.full(n, fit[-1]), residual])
    a = x.T @ sparse.diags(w)
    beta = spsolve((a @ x + 6 * sparse.eye(x.shape[1])).tocsc(), a @ targets)[:-1]
    np.testing.assert_allclose(beta[:, 1:].sum(axis=1), beta[:, 0], atol=1e-10, rtol=0)
    return pd.DataFrame(beta, index=ids, columns=['reconstructed', 'team', 'home', 'residual'])


def additions(frame, ny_ids):
    """Apply the same adjusted Knicks minutes in both comparisons."""
    roster = frame.loc[ny_ids]
    weights = roster.mpg.clip(lower=.1)
    if frame.mpg.max() * 240 / weights.sum() > 48:
        raise ValueError('Closed-form check requires nonbinding minutes cap')
    incoming = frame.drop(index=ny_ids)
    m = incoming.mpg.clip(lower=.1)
    out = pd.DataFrame({'minutes': 240 * m / (weights.sum() + m)})
    means = {}
    for col in ['original', 'residual']:
        means[col] = np.average(roster[col], weights=weights)
        out[col] = out.minutes * (incoming[col] - means[col]) / 48
    return dict(displaced=means, add_only=out.to_dict('index'))


def main():
    paths = ['results/adjusted.json', 'results/rosters.csv', 'context_check.py']
    adjusted = json.loads(Path(paths[0]).read_text())
    past = pd.read_parquet('data/boxes.parquet', filters=[('date', '<', CUTOFF)])
    digest = sha256(past.to_csv(index=False).encode()).hexdigest()
    if adjusted['cutoff'] != CUTOFF or digest != adjusted['training_sha256']:
        raise ValueError('Adjusted roster and training snapshot do not match')
    baseline = pd.read_csv(paths[1])
    restored = pd.DataFrame([row['player'] for row in adjusted['additions']])
    roster = pd.concat([baseline, restored]).set_index('id', verify_integrity=True)
    assigned = [pid for club in adjusted['teams'].values() for pid in club['ids']]
    if len(set(assigned)) != len(assigned) or not set(assigned) <= set(roster.index):
        raise ValueError('Invalid adjusted roster')
    estimates = decompose(past).loc[roster.index]
    diff = (estimates.reconstructed - roster.impact).abs().max()
    np.testing.assert_allclose(estimates.reconstructed, roster.impact, rtol=0, atol=1e-4)
    estimates['original'] = roster.impact
    ny = additions(estimates.assign(mpg=roster.mpg).loc[assigned], adjusted['teams']['NY']['ids'])
    report = dict(cutoff=CUTOFF, through=past.date.max(), games=past.game.nunique(),
                  listed=len(baseline), adjusted=len(assigned), covered=len(roster),
                  positive_minutes=int((roster.minutes > 0).sum()), max_error=diff,
                  ny=ny, training_sha256=digest, python=platform.python_version(),
                  numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__,
                  input_sha256={p: sha256(Path(p).read_bytes()).hexdigest() for p in paths},
                  **estimates.to_dict())
    Path('results/context_check.json').write_text(json.dumps(report, allow_nan=False) + '\n')
    print(f'Checked {len(roster)} deadline coefficients, maximum difference {diff:.8f}')


if __name__ == '__main__':
    main()
