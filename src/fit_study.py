"""Development-only interaction test. See fit_study.md for the locked hypothesis."""
from hashlib import sha256
from pathlib import Path
import json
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

YEARS = (2022, 2023, 2024)
MAIN = ['passing', 'shooting']
MODELS = ['regressed', 'direct', 'main', 'interaction']
ALPHA = 100.
PROTOCOL = '6a0430e89db7e48d6376a611c6520a3a75ab338df99d40f96896a82e8b30c058'


def profile(players):
    w = rotation(players) / 240.
    a, b = np.maximum(0., [[p['s_ast'], p['s_fg3a']] for p in players]).T
    pair = np.outer(w, w)
    np.fill_diagonal(pair, 0.)
    return dict(passing=w @ a, shooting=w @ b, cross=a @ pair @ b / pair.sum())


def snapshot(past, listing, year):
    cutoff = f'{year}-10-01'
    if (year not in YEARS or past.season.max() >= year or past.date.max() >= cutoff
            or set(listing) != {'pid', 'team'} or listing.pid.duplicated().any()
            or listing.team.nunique() != 30):
        raise ValueError('Invalid forecast inputs')
    teams = build(past, cutoff, listing.assign(name='', pos=''), halves=(.5,))
    frame = pd.DataFrame({team: profile(v) for team, v in teams.items()}).T
    frame.index.name = 'team'
    frame['season'] = year
    frame['direct'] = center(strength(teams, '0.5'))
    frame['regressed'] = .65 * net(past[past.season == year - 1])
    return frame


def correct(frame, history):
    year = int(frame.season.iloc[0])
    if year not in YEARS or not frame.season.eq(year).all() or 'actual' in frame:
        raise ValueError('Invalid forecast fold')
    if not history:
        if year != YEARS[0]:
            raise ValueError('Missing training data')
        return frame.assign(main=frame.direct, interaction=frame.direct), None
    train = pd.concat(history)
    if set(train.season) != {y for y in YEARS if y < year}:
        raise ValueError('Training folds must precede the forecast')
    y = train.actual - train.direct
    scaler = StandardScaler().fit(train[MAIN])
    x, test = scaler.transform(train[MAIN]), scaler.transform(frame[MAIN])
    main = Ridge(alpha=ALPHA).fit(x, y)
    design = np.column_stack([np.ones(len(x)), x])
    z = train.cross.to_numpy()
    projection = np.linalg.lstsq(design, z, rcond=None)[0]
    residual = z - design @ projection
    z_test = frame.cross.to_numpy() - np.column_stack([np.ones(len(test)), test]) @ projection
    # An orthogonalized interaction leaves the fitted lower-order slopes unchanged.
    if np.std(residual) <= 1e-12:
        extra, slope = np.zeros(len(test)), 0.
    else:
        standardize = StandardScaler().fit(residual[:, None])
        u = standardize.transform(residual[:, None])
        interaction = Ridge(alpha=ALPHA).fit(u, y - main.predict(x))
        slope = float(interaction.coef_[0])
        extra = interaction.predict(standardize.transform(z_test[:, None]))
    adjusted = frame.direct + center(main.predict(test))
    return frame.assign(main=adjusted, interaction=adjusted + center(extra)), dict(
        season=year, training_n=len(y), slope=slope, train_residual_sd=float(np.std(residual)),
        mean_abs_correction=float(np.abs(center(extra)).mean()))


def evaluate(df):
    if set(df.season) != {2021, *YEARS}:
        raise ValueError('Expected only development seasons')
    history, fits = [], []
    for year in YEARS:
        current = df.loc[df.season == year]
        opening = current.date == current.groupby('team').date.transform('min')
        inputs = snapshot(df[df.season < year], current.loc[opening, ['team','pid']], year)
        prediction, fit = correct(inputs, history)
        if fit:
            fits.append(fit)
        targets = net(current)
        if (set(targets.index) != set(prediction.index)
                or not games(current).groupby('team').size().eq(82).all()):
            raise ValueError('Incomplete season')
        prediction['actual'] = targets
        if not np.isfinite(prediction.to_numpy()).all():
            raise ValueError('Missing or invalid values')
        history.append(prediction.reset_index())
    return pd.concat(history, ignore_index=True), fits


def summarize(rows):
    eval_rows = rows[rows.season > YEARS[0]]
    metrics, paired = [], []
    for sample, part in [*rows.groupby('season'), ('evaluable', eval_rows), ('all', rows)]:
        errors = part[MODELS].sub(part.actual, axis=0)
        squared = errors.pow(2)
        rmse = np.sqrt(squared.mean())
        for key in MODELS:
            metrics.append(dict(sample=sample, model=key, n=len(part), rmse=rmse[key],
                                mae=errors[key].abs().mean(), bias=errors[key].mean()))
        for key in MODELS[:-1]:
            paired.append(dict(sample=sample, reference=key, n=len(part),
                               delta_rmse=rmse.interaction - rmse[key],
                               delta_mse=(squared.interaction - squared[key]).mean()))
    return pd.DataFrame(metrics), pd.DataFrame(paired)


def run():
    protocol = Path('fit_study.md').read_bytes().split(b'\n## Results\n')[0]
    if sha256(protocol).hexdigest() != PROTOCOL:
        raise ValueError('Registered study protocol changed')
    data = pd.read_parquet('data/boxes.parquet', filters=[('season','<=',2024)])
    rows, fits = evaluate(data)
    metrics, paired = summarize(rows)
    eligible = paired[paired['sample'] == 'evaluable']
    by_year = paired[paired['sample'].isin(YEARS[1:])]
    passed = (eligible.delta_rmse.le(-.10).all() and by_year.delta_rmse.lt(0).all()
              and all(f['slope'] > 0 for f in fits))
    out = Path('results')
    out.mkdir(exist_ok=True)
    hashes = {name:sha256(Path(name).read_bytes()).hexdigest() for name in ('model.py', 'fit_study.py')}
    for key, frame in [('teams', rows), ('metrics', metrics), ('paired', paired)]:
        path = out / ('fit_' + key + '.csv')
        frame.to_csv(path, index=False)
        hashes[str(path)] = sha256(path.read_bytes()).hexdigest()
    manifest = dict(seed=None, alpha=ALPHA, cutoff=[f'{year}-10-01' for year in YEARS],
                    fits=fits, passed=bool(passed), protocol_sha256=PROTOCOL,
                    development_csv_sha256=sha256(data.to_csv(index=False).encode()).hexdigest(),
                    sha256=hashes, python=platform.python_version(),
                    packages={m.__name__:m.__version__ for m in (pd, np, scipy, sklearn, pyarrow)})
    (out/'fit_run.json').write_text(json.dumps(manifest, allow_nan=False, indent=2)+'\n')
    print(metrics.round(5).to_string(index=False))
    print(paired.round(5).to_string(index=False))
    print(fits, 'Gate passed:', passed)


class Checks(unittest.TestCase):
    def test_distinct_players_only(self):
        players = [dict(mpg=24., s_ast=0., s_fg3a=-1.) for _ in range(5)]
        players[0].update(s_ast=2., s_fg3a=3.)
        self.assertEqual(profile(players)['cross'], 0.)
        players[1].update(s_fg3a=4.)
        self.assertAlmostEqual(profile(players)['cross'], 8/20)
        self.assertAlmostEqual(profile(players[::-1])['cross'], 8/20)

    def test_history_boundary(self):
        with self.assertRaises(ValueError):
            correct(pd.DataFrame({'season':[2025]}), [])
        with self.assertRaises(ValueError):
            correct(pd.DataFrame({'season':[2023]}), [pd.DataFrame({'season':[2023]})])
        with self.assertRaises(ValueError):
            correct(pd.DataFrame({'season':[2023], 'actual':[1]}), [])

    def test_nested_fit(self):
        vals = np.arange(30.)
        history = pd.DataFrame(dict(season=2022, direct=vals, passing=vals%3,
                                    shooting=vals%7, cross=vals%5, actual=vals*1.5))
        frame = history.drop(columns='actual').assign(season=2023)
        pred, _ = correct(frame, [history])
        # Independently compare the interaction lift to orthogonal projection and scalar ridge.
        main = np.column_stack((np.ones(len(vals)), vals%3, vals%7))
        z = (np.eye(len(vals))-main @ np.linalg.pinv(main)) @ (vals%5)
        u = z/z.std()
        effect = u * (u @ (vals*.5)) / (u @ u + ALPHA)
        np.testing.assert_allclose(pred.interaction-pred.main, effect, atol=1e-12)
        self.assertAlmostEqual(pred.interaction.mean(), frame.direct.mean())


if __name__ == '__main__':
    run()
