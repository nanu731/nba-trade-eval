"""Exploratory prior-game production study. See box_prior.md for fixed choices."""
from hashlib import sha256
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
from scipy import sparse
import sklearn
from sklearn.linear_model import Ridge

import model
from evaluate import measure

SCALES = dict(pts=6, fga=5, fg3a=3, fta=3, ast=2, tov=1, oreb=1, dreb=2, stl=.5, blk=1)
PROTOCOL = '770e1d82f70711605e524afc31700c1b928703b92286232838c718ef71003ba1'
DEADLINE = '2024-02-07'
YEARS = (2022, 2023, 2024)


def profiles(past, cut):
    """Return pregame features in input row order and cutoff profiles by ID."""
    age = (pd.Timestamp(cut) - pd.to_datetime(past.date)).dt.days
    if past.empty or age.min() <= 0:
        raise ValueError('Expected only games before cutoff')
    cols = ['minutes', *SCALES]
    # Cumulate at a common reference date. Discount the 400-minute prior
    # to that same date when calculating each pregame profile.
    weights = 2. ** (-age / 365.25)
    weighted = past[cols].mul(weights, axis=0)
    daily = weighted.groupby([past.date, past.pid], sort=True).sum()
    league = daily.groupby(level='date').sum()

    def rates(player, total, prior):
        mu = total[:, 1:] / np.maximum(total[:, :1], 1e-12)
        above = player[:, 1:] - player[:, :1] * mu
        return 36 * above / (player[:, :1] + prior) / list(SCALES.values()) / np.sqrt(len(SCALES))

    # Shift by whole dates so even multiple games on one date share the same history.
    prev = daily.groupby(level='pid').cumsum().groupby(level='pid').shift(fill_value=0)
    prev_league = league.cumsum().shift(fill_value=0)
    game = rates(prev.loc[pd.MultiIndex.from_frame(past[['date','pid']])].to_numpy(),
                 prev_league.loc[past.date].to_numpy(), 400 * weights.to_numpy()[:, None])
    cumulative = daily.groupby(level='pid').sum()
    latest = rates(cumulative.to_numpy(), league.sum().to_numpy()[None, :], 400)
    return game, pd.DataFrame(latest, index=cumulative.index, columns=list(SCALES))


def fit(past, cut):
    game, latest = profiles(past, cut)
    home, ids, a, b = model.matrix(past)
    row = pd.Index(home.game).get_indexer(past.game)
    exposure = np.where(past.home, 1, -1) * past.minutes.to_numpy() / 48
    shared = np.zeros((len(home), len(SCALES)))
    np.add.at(shared, row, game * exposure[:, None])
    x = sparse.hstack([a-b, shared], format='csr')
    target = 100 * (home.score - home.against) / home.poss
    days = (pd.Timestamp(cut) - pd.to_datetime(home.date)).dt.days
    reg = Ridge(alpha=12, solver='lsqr', tol=1e-7)
    reg.fit(x, target, sample_weight=2. ** (-days / 182.625))
    weights = reg.coef_[len(ids):]
    estimates = latest.loc[ids].mul(weights, axis=1)
    estimates['shared'] = estimates.sum(axis=1)
    estimates['residual'] = reg.coef_[:len(ids)]
    estimates['alternative'] = estimates.residual + estimates.shared
    return estimates, dict(zip(SCALES, weights.tolist()))


def rosters(past, cut, listing):
    estimates, coefficients = fit(past, cut)
    teams = model.build(past, cut, listing, (.5,))
    for players in teams.values():
        for p in players:
            p['alternative'] = estimates.alternative.get(p['id'], 0.)
    return teams, estimates, coefficients


def opening(year):
    if year not in YEARS:
        raise ValueError("Development openings only")
    cut = f'{year}-10-01'
    past = pd.read_parquet('data/boxes.parquet', filters=[('season', '<', year)])
    listed = pd.read_parquet('data/boxes.parquet', filters=[('season', '==', year)],
                             columns=['date', 'team', 'pid', 'name', 'pos'])
    listing = listed[listed.date == listed.groupby('team').date.transform('min')]
    if not listing.pid.is_unique or listing.team.nunique() != 30:
        raise ValueError('Invalid opening roster')
    teams, _, coefficients = rosters(past, cut, listing)
    result = pd.DataFrame({
        'regressed': .65 * model.net(past[past.season == year-1]),
        'direct': model.center(model.strength(teams, '0.5')),
        'alternative': model.center(model.strength(teams, 'alternative')),
        'year': year,
    })
    return result, coefficients


def additions():
    past = pd.read_parquet('data/boxes.parquet', filters=[('date', '<', DEADLINE)])
    adjusted = json.loads(Path('results/adjusted.json').read_text())
    if adjusted['cutoff'] != DEADLINE:
        raise ValueError('Wrong roster date')
    clubs = {pid: team for team, rows in adjusted['teams'].items() for pid in rows['ids']}
    latest = past.sort_values(['date','game']).drop_duplicates('pid', keep='last')
    # Include players dropped from the original listings for UI comparisons.
    listing = latest[(latest.season == 2023) | latest.pid.isin(clubs)].copy()
    listing['team'] = listing.pid.map(clubs).fillna(listing.team)
    if len(clubs) != 525 or not clubs.keys() <= set(listing.pid):
        raise ValueError('Incomplete adjusted membership')
    teams, estimates, coefficients = rosters(past, DEADLINE, listing)
    ratings = {key: {str(p['id']): p[field] if p['minutes'] > 0 else 0.
                     for v in teams.values() for p in v}
               for key, field in [('impact', 'alternative'), ('direct', '0.5')]}
    ny = [p for p in teams['NY'] if p['id'] in clubs]
    players = {}
    for pid in (4432166, 6429):
        player = next(p for p in teams['DET'] if p['id'] == pid and pid in clubs)
        new = ny + [player]
        minutes = model.rotation(new)[-1]
        case = {'minutes': minutes, 'shared': estimates.at[pid, 'shared'],
                'residual': estimates.at[pid, 'residual'],
                'contributions': estimates.loc[pid, list(SCALES)].to_dict()}
        for key, label in [('impact', 'original'), ('0.5', 'direct'), ('alternative', 'alternative')]:
            gain = model.raw(new, key) - model.raw(ny, key)
            case[label] = dict(rating=player[key], displaced=player[key] - 48 * gain / minutes,
                               gain=gain)
        players[player['name']] = case
    return players, coefficients, ratings


def main():
    protocol = Path('box_prior.md').read_text().split('## Results')[0].rstrip() + '\n'
    if sha256(protocol.encode()).hexdigest() != PROTOCOL:
        raise ValueError('Protocol changed')
    cases, deadline_coef, ratings = additions()
    coefs = {DEADLINE: deadline_coef}
    frames = []
    for year in YEARS:
        forecasts, coefs[f'{year}-10-01'] = opening(year)
        frames.append(forecasts)
    for year, forecasts in zip(YEARS, frames):
        actual = pd.read_parquet('data/boxes.parquet', filters=[('season', '==', year)],
                                 columns=['game','team','score','against','poss'])
        forecasts['actual'] = model.net(actual)
    pooled = pd.concat(frames)
    if len(pooled) != 90 or pooled.isna().any().any():
        raise ValueError('Incomplete development panel')
    scores = {str(key): measure(frame, ['regressed','direct','alternative']).to_dict('index')
              for key, frame in [*zip(YEARS, frames), ('pooled', pooled)]}
    hashes = {p: sha256(Path(p).read_bytes()).hexdigest() for p in
              ['data/boxes.parquet', 'results/adjusted.json', 'model.py', 'box_prior.py', 'evaluate.py']}
    report = dict(protocol_sha256=PROTOCOL, sha256=hashes, python=platform.python_version(),
                  numpy=np.__version__, pandas=pd.__version__, sklearn=sklearn.__version__,
                  scores=scores, additions=cases, coefficients=coefs, **ratings,
                  forecasts=pooled.rename_axis('team').reset_index().to_dict('records'))
    Path('results/box_prior.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps([scores, cases], indent=2))


if __name__ == '__main__':
    main()
