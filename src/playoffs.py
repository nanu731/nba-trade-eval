"""Separate playoff benchmark. Run from the project root after ingest.py."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import re

import numpy as np
import pandas as pd
import pyarrow

CACHE = Path('~/Documents/GitHub/nba-match-predictor/data/cache').expanduser()
YEARS = (2024, 2025)  # April calendar years
MODELS = ('home_only', 'raw_margin', 'adjusted')
URL = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard'


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def regular(year):
    """One row per regular season game, including the final Sunday."""
    check(year in YEARS, 'Out of scope')
    cols = 'date game team opp home score against'.split()
    rows = pd.read_parquet('data/boxes.parquet', columns=cols,
                           filters=[('season', '==', year-1), ('home', '==', True)])
    games = rows.drop_duplicates().sort_values('game').reset_index(drop=True)
    check(len(games) == games.game.nunique() == 1230, 'Incomplete regular schedule')
    check(games.date.max() < f'{year}-04-16', 'Unexpected end of regular season')
    check((games.team != games.opp).all(), 'Bad opponents')
    counts = pd.concat([games.team, games.opp]).value_counts()
    check(len(counts) == 30 and (counts == 82).all(), 'Unexpected game counts')
    return games


def fit(games):
    clubs = sorted(set(games.team) | set(games.opp))
    difference = (games.score-games.against).to_numpy(dtype=float)
    index = pd.Index(clubs)
    eye = np.eye(len(clubs))
    x = eye[index.get_indexer(games.team)] - eye[index.get_indexer(games.opp)]
    design = np.column_stack([np.ones(len(games)), x])
    # Impose sum(team effects) = 0. This removes the additive constant.
    a = np.vstack([design, np.r_[0, np.ones(len(clubs))]])
    coef, _, rank, _ = np.linalg.lstsq(a, np.r_[difference, 0], rcond=None)
    check(rank == len(clubs)+1 and abs(coef[1:].sum()) < 1e-8, 'Unidentified')
    home = difference.mean()
    raw = x.T @ difference / (x*x).sum(axis=0)
    return {'home_only': (home, dict.fromkeys(clubs, 0.0)),
            'raw_margin': (home, dict(zip(clubs, raw))),
            'adjusted': (coef[0], dict(zip(clubs, coef[1:])))}


def scoreboards(cache, year, games):
    path = cache / f'espn_{year}04.json'
    raw = path.read_bytes()
    board = json.loads(raw)
    check(board['query'] == {'dates': f'{year}04', 'limit': 1000}, 'Wrong scoreboard')
    meta = {'scoreboard': f'{URL}?dates={year}04&limit=1000', 'sha256': digest(raw),
            'obtained_at': board['obtained_at'], 'last_regular_game_ET': games.date.max(),
            'regular_input_sha256': digest(games.to_csv(index=False).encode())}
    by_game = games.set_index('game')
    overlaps, rows = set(), []
    for event in board['events']:
        stage = event['season']['slug']
        if stage not in ('regular-season', 'post-season'):
            continue
        game = event['id']
        comp = event['competitions'][0]
        check(comp['id'] == game and comp['status']['type']['completed'], game)
        check(event['season']['year'] == year, game)
        sides = {t['homeAway']: t for t in comp['competitors']}
        home, away = sides['home'], sides['away']
        h, v = home['team']['abbreviation'], away['team']['abbreviation']
        if stage == 'regular-season':
            check(game not in overlaps, game)
            overlaps.add(game)
            r = by_game.loc[game]
            check((r.team, r.opp, r.score, r.against) ==
                  (h, v, int(home['score']), int(away['score'])), game)
            continue
        label = comp['notes'][0]['headline']
        match = re.fullmatch(r'(?:East|West) 1st Round - Game ([1-7])', label)
        check(match is not None, label)
        n = int(match[1])
        if n > 4:
            continue
        check(not comp['neutralSite'] and game not in by_game.index, game)
        date = pd.Timestamp(comp['date']).tz_convert('America/New_York').date().isoformat()
        check(games.date.max() < date < f'{year}-05-01', game)
        for side in [home, away]:
            check(sum(p['value'] for p in side['linescores']) == int(side['score']), game)
        rows.append(dict(year=year, game=game, date=date, number=n, home=h, away=v,
                         series=f'{year}-' + '-'.join(sorted([h, v])),
                         actual=int(home['score'])-int(away['score'])))
    check(overlaps == set(games.loc[games.date >= f'{year}-04-01', 'game']), 'April overlap')
    meta['crosschecked_regular_games'] = len(overlaps)
    test = pd.DataFrame(rows).sort_values(['series', 'number']).reset_index(drop=True)
    check(len(test) == test.game.nunique() == 32 and test.series.nunique() == 8, 'Coverage')
    check(test.home.value_counts().to_dict() == test.away.value_counts().to_dict()
          and len(test.home.unique()) == 16, 'Bracket')
    for key, group in test.groupby('series'):
        check(group.number.tolist() == [1, 2, 3, 4] and group.date.is_monotonic_increasing, key)
        check(sorted(Counter(group.home).values()) == [2, 2], key)
    return test, meta


def series_margins(rows):
    host = rows.groupby('series').home.first()
    signs = np.where(rows.home == rows.series.map(host), 1, -1)
    cols = ['actual', *MODELS]
    series = rows[cols].mul(signs, axis=0).groupby([rows.year, rows.series]).mean().reset_index()
    series.insert(2, 'game1_host', series.series.map(host))
    check(np.allclose(series.home_only, 0), 'Venue imbalance')
    return series


def metrics(frame, unit, year):
    errors = frame[list(MODELS)].subtract(frame.actual, axis=0)
    rmse = np.sqrt((errors**2).mean())
    for model in MODELS:
        yield dict(year=year, unit=unit, n=len(frame), model=model, rmse=rmse[model],
                   mae=errors[model].abs().mean(), bias=errors[model].mean(),
                   rmse_vs_home=rmse[model]-rmse.home_only,
                   rmse_vs_raw=rmse[model]-rmse.raw_margin,
                   mse_vs_raw=(errors[model]**2-errors.raw_margin**2).mean())


def main(cache, out):
    meta = {'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__,
            'pyarrow': pyarrow.__version__, 'code_sha256': digest(Path(__file__).read_bytes()),
            'seed': None, 'playoff_calendar_years': {}}
    all_rows = []
    for year in YEARS:
        games = regular(year)
        fitted = fit(games)
        test, details = scoreboards(cache, year, games)
        details['home_advantage'] = {}
        for model, (home, ratings) in fitted.items():
            details['home_advantage'][model] = home
            test[model] = home + test.home.map(ratings) - test.away.map(ratings)
        check(np.isfinite(test[list(MODELS)]).all().all(), 'Missing ratings')
        meta['playoff_calendar_years'][year] = details
        all_rows.append(test)
    frame = pd.concat(all_rows, ignore_index=True)
    check(frame.game.is_unique, 'Duplicate playoff game')
    series = series_margins(frame)
    scores = []
    for unit, data in [('game', frame), ('series_mean', series)]:
        for year, group in [*data.groupby('year'), ('pooled', data)]:
            scores.extend(metrics(group, unit, year))
    compare = pd.DataFrame(scores)
    sensitivity = []
    for key in sorted(frame.series.unique()):
        sensitivity.extend(metrics(frame.loc[frame.series != key], 'game', key))
    out.mkdir(exist_ok=True, parents=True)
    files = {'games': frame, 'series': series, 'metrics': compare,
             'omit': pd.DataFrame(sensitivity).rename(columns={'year': 'omitted_series'})}
    for key, data in files.items():
        target = out / f'playoffs_{key}.csv'
        data.to_csv(target, index=False, float_format='%.10f')
        meta[target.name] = digest(target.read_bytes())
    (out / 'playoffs_run.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(compare.round(3).to_string(index=False))
    print(files['omit'].groupby('model').rmse_vs_raw.agg(['min', 'max']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=CACHE)
    parser.add_argument('--out', type=Path, default=Path('results'))
    args = parser.parse_args()
    main(args.cache, args.out)
