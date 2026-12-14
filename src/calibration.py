"""Expanding calibration of opening estimates on development seasons only."""
from hashlib import sha256
import json
import math
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import pyarrow
import scipy
import sklearn

from model import build, forecasts, games, net

YEARS = (2022, 2023, 2024)
MODELS = ('regressed', 'ridge_0.5')
TARGET = .8
PANEL = Path('data/boxes.parquet')
OUT = Path('results')


def radius(residuals):
    values = np.abs(np.asarray(residuals, dtype=float))
    rank = math.ceil(TARGET * (len(values) + 1))
    if rank > len(values) or not np.isfinite(values).all():
        raise ValueError('Insufficient valid calibration data')
    return float(np.sort(values)[rank - 1])


def interval_metrics(actual, low, high):
    if not np.isfinite([actual, low, high]).all() or low > high:
        raise ValueError('Invalid observation or interval')
    miss = max(0., low - actual, actual - high)
    return int(miss == 0), high - low + 10 * miss


def opening(past, identities, year):
    cut = f'{year}-10-01'
    if year not in YEARS or past.season.max() >= year or past.date.max() >= cut:
        raise ValueError('Unexpected year or post-cutoff evidence')
    if set(identities) != {'team','pid','name','pos','date'}:
        raise ValueError('Opening rosters must contain identity fields and dates only')
    roster = identities[identities.date == identities.groupby('team').date.transform('min')]
    if roster.team.nunique() != 30 or roster.pid.duplicated().any():
        raise ValueError('Opening rosters incomplete or ambiguous')
    teams = build(past, cut, roster, (.5,))
    prior = net(past[past.season == year-1])
    points = forecasts(teams, prior, (.5,))[list(MODELS)]
    if len(points) != 30 or not np.isfinite(points.values).all():
        raise ValueError('Forecast not available for all teams')
    return points


def evaluate(panel):
    if set(panel.season.unique()) != set(range(2021, 2025)):
        raise ValueError('Only the development panel is allowed')
    prior_errors = {k: [] for k in MODELS}
    scores = []
    for year in YEARS:
        current = panel[panel.season == year]
        points = opening(panel[panel.season < year],
                         current[['team','pid','name','pos','date']], year)
        # Fix a common radius for every team BEFORE using this year's outcomes.
        widths = {m:radius(prior_errors[m]) for m in MODELS} if year > YEARS[0] else {}
        actual = net(current)
        if (set(actual.index) != set(points.index) or not np.isfinite(actual).all()
                or not games(current).groupby('team').size().eq(82).all()):
            raise ValueError('Incomplete team-season outcome')
        for m in MODELS:
            n = len(prior_errors[m])
            for team, pred in points[m].items():
                y = actual[team]
                row = dict(year=year, team=team, model=m, n_prior=n,
                           prediction=pred, actual=y, error=pred-y)
                if n:
                    low, high = pred-widths[m], pred+widths[m]
                    hit, score = interval_metrics(y,low,high)
                    row.update(low=low,high=high,covered=hit,score=score)
                scores.append(row)
            prior_errors[m].extend(points[m] - actual)
    return pd.DataFrame(scores)


def summarize(scores):
    rows = []
    scored = scores[scores.n_prior > 0]
    for year in (*YEARS[1:], None):
        test = scored[scored.year == year] if year is not None else scored
        by_model = {}
        for model in MODELS:
            g = test[test.model == model].set_index(['year','team']).sort_index()
            if g.index.duplicated().any() or g.isna().any().any() or len(g) != (30 if year else 60):
                raise ValueError('Unpaired or missing forecasts')
            by_model[model] = g
            base = by_model[MODELS[0]]
            if not g.actual.equals(base.actual):
                raise ValueError('Mismatched outcomes')
            rows.append(dict(season=f'{year}–{(year+1)%100:02d}' if year else 'Pooled',
                             model=model,n=len(g),covered=int(g.covered.sum()),
                             coverage=float(g.covered.mean()),width=float((g.high-g.low).mean()),
                             score=float(g.score.mean()),rmse=float(np.sqrt((g.error**2).mean())),
                             delta_score=float((g.score-base.score).mean()),
                             delta_mse=float((g.error**2-base.error**2).mean())))
    return {'target':TARGET,'rows':rows}


def run():
    panel = pd.read_parquet(PANEL,filters=[('season','>=',2021),('season','<=',2024)])
    scores = evaluate(panel)
    summary = summarize(scores)
    OUT.mkdir(exist_ok=True)
    team_path = OUT/'calibration_teams.csv'
    summary_path = OUT/'calibration_summary.json'
    scores.to_csv(team_path,index=False)
    summary_path.write_text(json.dumps(summary,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    log = dict(
        evidence_before=[f'{y}-10-01' for y in YEARS],
        calibration_years={'2023':[2022],'2024':[2022,2023]},
        seed=None, python=platform.python_version(),
        versions={m.__name__:m.__version__ for m in (np,pd,pyarrow,scipy,sklearn)},
        development_panel_csv_sha256=sha256(panel.to_csv(index=False).encode()).hexdigest(),
        sha256={str(f):sha256(f.read_bytes()).hexdigest() for f in (
            Path('model.py'), Path('calibration.py'), team_path,summary_path)})
    (OUT/'calibration_run.json').write_text(json.dumps(log,indent=2)+'\n')
    print(pd.DataFrame(summary['rows']).round(3).to_string(index=False))


if __name__ == '__main__':
    run()
