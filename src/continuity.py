"""Development-only teammate workload study. See continuity.md."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import unittest

import numpy as np
import pandas as pd
import pyarrow
import scipy
import sklearn
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from model import build, center, games, net, rotation, strength

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent if SOURCE.name == 'src' else SOURCE
DOC = (ROOT / 'docs' if ROOT != SOURCE else ROOT) / 'continuity.md'
PROTOCOL = '7ceee5f72bb75d7b6b1026c0178d2a76f625b77bbb3754c02fc453410e86adb2'
YEARS = (2022, 2023, 2024)
CONTROLS = ['prior_net', 'returning', 'club_overlap']
REFERENCES = ['regressed', 'direct', 'controls']
ALPHA = 100.
PRIOR = 400.


def overlap(minutes, weights):
    """A column per player, a row per shared context. Count unordered pairs once."""
    i, j = np.triu_indices(len(weights), k=1)
    a, b = minutes[:, i], minutes[:, j]
    match = np.minimum(a, b).sum(axis=0) / (PRIOR + np.maximum(a, b).sum(axis=0))
    return np.average(match, weights=weights[i] * weights[j])


def profile(team, players, sides):
    weights = rotation(players) / 240
    data = sides.reindex(columns=[p['id'] for p in players], fill_value=0.)
    data = data.loc[data.any(axis=1)]
    clubs = data.groupby(level='team').sum()
    returning = clubs.reindex([team], fill_value=0.).iloc[0] / (PRIOR + clubs.sum())
    return dict(returning=weights @ returning.to_numpy(),
                club_overlap=overlap(clubs.to_numpy(), weights),
                game_overlap=overlap(data.to_numpy(), weights))


def snapshot(past, listing, year):
    cutoff = f'{year}-10-01'
    if (year not in YEARS or set(past.season) != set(range(2021, year))
            or not past.date.lt(cutoff).all() or set(listing) != {'pid', 'team'}
            or listing.pid.duplicated().any() or listing.team.nunique() != 30):
        raise ValueError('Expected past seasons and opening IDs only')
    teams = build(past, cutoff, listing.assign(name='', pos=''), halves=(.5,))
    previous = past[past.season == year - 1]
    sides = previous.pivot(index=['team', 'game'], columns='pid', values='minutes').fillna(0.)
    rows = pd.DataFrame({t: profile(t, players, sides) for t, players in teams.items()}).T
    rows.index.name = 'team'
    rows['season'] = year
    rows['direct'] = center(strength(teams, '0.5'))
    rows['prior_net'] = net(previous)
    rows['regressed'] = .65 * rows.prior_net
    return rows


def correct(frame, history):
    year = int(frame.season.iloc[0])
    if (year not in YEARS or 'actual' in frame or not frame.season.eq(year).all()
            or len(history) != YEARS.index(year)
            or any(not h.season.eq(y).all() for h, y in zip(history, YEARS))):
        raise ValueError('Expected only earlier training folds and a blinded forecast fold')
    if not history:
        return frame.assign(controls=frame.direct, continuity=frame.direct), None

    train = pd.concat(history)
    y = (train.actual - train.direct).to_numpy()
    scale = StandardScaler().fit(train[CONTROLS])
    x, test = scale.transform(train[CONTROLS]), scale.transform(frame[CONTROLS])
    base = Ridge(alpha=ALPHA).fit(x, y)
    controls = frame.direct + center(base.predict(test))

    design = np.column_stack([np.ones(len(x)), x])
    coef = np.linalg.lstsq(design, train.game_overlap.to_numpy(), rcond=None)[0]
    residual = train.game_overlap.to_numpy() - design @ coef
    unseen = frame.game_overlap.to_numpy() - np.column_stack([np.ones(len(test)), test]) @ coef
    sd = float(residual.std())
    if sd <= 1e-12:
        slope, change = 0., np.zeros(len(frame))
    else:
        # The centered, standardized residual has sum of squares equal to training n.
        u = (residual - residual.mean()) / sd
        slope = float(u @ (y - base.predict(x)) / (u @ u + ALPHA))
        change = center((unseen - residual.mean()) / sd * slope)
    return frame.assign(controls=controls, continuity=controls + change), dict(
        season=year, training_n=len(train), slope=slope, train_residual_sd=sd,
        mean_abs_correction=float(np.mean(np.abs(change))))


def evaluate(data):
    if set(data.season) != {2021, *YEARS}:
        raise ValueError('Expected development seasons only')
    history, fits = [], []
    for year in YEARS:
        current = data[data.season == year]
        opening = current.date == current.groupby('team').date.transform('min')
        frame = snapshot(data[data.season < year], current.loc[opening, ['team', 'pid']], year)
        prediction, fit = correct(frame, history)
        if fit:
            fits.append(fit)
        counts = games(current).groupby('team').size()
        if set(counts.index) != set(frame.index) or not counts.eq(82).all():
            raise ValueError('Incomplete season')
        prediction['actual'] = net(current)
        if not np.isfinite(prediction.to_numpy()).all():
            raise ValueError('Nonfinite value')
        history.append(prediction.reset_index())
    return pd.concat(history, ignore_index=True), fits


def summarize(rows):
    error = rows[[*REFERENCES, 'continuity']].sub(rows.actual, axis=0)
    sq = error ** 2
    rmse = np.sqrt(sq.mean())
    return dict(n=len(rows), metrics={
        m: dict(rmse=float(rmse[m]), mae=float(error[m].abs().mean()), bias=float(error[m].mean()))
        for m in error},
        delta_rmse={m: float(rmse.continuity - rmse[m]) for m in REFERENCES},
        delta_mse={m: float((sq.continuity - sq[m]).mean()) for m in REFERENCES})


def run():
    if sha256(DOC.read_bytes().split(b'\n## Results\n')[0]).hexdigest() != PROTOCOL:
        raise ValueError('Registered protocol changed')
    data = pd.read_parquet(ROOT / 'data/boxes.parquet', filters=[('season', '<=', 2024)])
    rows, fits = evaluate(data)
    pooled = summarize(rows[rows.season > YEARS[0]])
    seasons = {str(y): summarize(rows[rows.season == y]) for y in YEARS}
    passed = (max(pooled['delta_rmse'].values()) <= -.10
              and all(max(seasons[str(y)]['delta_rmse'].values()) < 0 for y in YEARS[1:])
              and all(fit['slope'] > 0 for fit in fits))
    out = ROOT / 'results'
    out.mkdir(exist_ok=True)
    csv = out / 'continuity_teams.csv'
    rows.to_csv(csv, index=False, lineterminator='\n')
    hashes = {p.name: sha256(p.read_bytes()).hexdigest()
              for p in (SOURCE / 'model.py', Path(__file__), csv)}
    report = dict(**pooled, seasons=seasons, passed=passed, fits=fits,
                  cutoff=[f'{year}-10-01' for year in YEARS], seed=None, alpha=ALPHA,
                  prior_minutes=PRIOR, protocol_sha256=PROTOCOL,
                  development_csv_sha256=sha256(data.to_csv(index=False, lineterminator='\n').encode()).hexdigest(),
                  sha256=hashes, python=platform.python_version(),
                  packages={m.__name__: m.__version__ for m in (pd, np, scipy, sklearn, pyarrow)})
    (out / 'continuity.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps(dict(**pooled, passed=passed, fits=fits), indent=2))


class ContinuityTests(unittest.TestCase):
    def test_distinct_pairs_and_unknown(self):
        # Only the first pair overlaps. Keep the third player in the weight denominator.
        x = np.array([[30, 20, 0], [10, 0, 0]])
        self.assertAlmostEqual(overlap(x, np.array([.5, .3, .2])), 20 / 440 * .15 / .31)

    def test_opponents_and_different_dates(self):
        players = [dict(id=i, mpg=12) for i in range(5)]
        index = pd.MultiIndex.from_tuples([('A', 1), ('B', 1), ('A', 2)], names=['team', 'game'])
        sides = pd.DataFrame([[20, 0, 0], [0, 20, 0], [0, 0, 20]], index=index)
        result = profile('A', players, sides)
        self.assertEqual(result['game_overlap'], 0)
        self.assertAlmostEqual(result['club_overlap'], 20 / 420 / 10)
        self.assertAlmostEqual(result['returning'], 2 * 20 / 420 / 5)
        sides.loc[('B', 1), 0] = 12
        self.assertAlmostEqual(profile('A', players, sides)['game_overlap'], 12 / 440 / 10)

    def test_no_future_or_outcome(self):
        row = pd.DataFrame(dict(season=[2023], actual=[1.]))
        with self.assertRaises(ValueError):
            correct(row.drop(columns='actual'), [row])
        with self.assertRaises(ValueError):
            correct(row, [row.assign(season=2022)])
        with self.assertRaises(ValueError):
            evaluate(pd.DataFrame(dict(season=[2021, *YEARS, 2025])))

    def test_increment_uses_only_training_scale(self):
        train = pd.DataFrame(dict(prior_net=0., direct=0., season=2022, returning=.5,
                                  club_overlap=.5, game_overlap=[0., 0., .2, .2],
                                  actual=[-1., -1., 1., 1.]))
        test = train.drop(columns='actual').assign(season=2023, game_overlap=[0., 0., .4, .4])
        prediction, fit = correct(test, [train])
        # Training standard deviation is .1, giving centered test values of ±2.
        self.assertAlmostEqual(fit['slope'], 4 / 104)
        np.testing.assert_allclose(prediction.continuity, np.array([-2, -2, 2, 2]) * 4 / 104)

    def test_no_increment_if_redundant(self):
        frame = pd.DataFrame(dict(prior_net=[1., 2., 3.], direct=0., season=2022,
                                  returning=0., club_overlap=[.1, .2, .3], game_overlap=[.1, .2, .3]))
        warm, fit = correct(frame, [])
        self.assertIsNone(fit)
        np.testing.assert_array_equal(warm.continuity, frame.direct)
        prediction, fit = correct(frame.assign(season=2023), [warm.assign(actual=[2., 3., 6.])])
        self.assertEqual(fit['slope'], 0.)
        np.testing.assert_array_equal(prediction.continuity, prediction.controls)


if __name__ == '__main__':
    run()
