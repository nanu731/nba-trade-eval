"""Seal the 2027–28 opening forecast and score it separately. See prospective.md."""
import argparse
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import sklearn

import model

CUTOFF = datetime(2027, 10, 1, tzinfo=UTC)
END = CUTOFF + timedelta(days=1)
SCORE_FROM = datetime(2028, 7, 1, tzinfo=UTC)
HISTORY = '7b340d92d3ee619050d5b8c19f700d6519f607bf527b88647f6db85764f1199a'
MODEL = '35d8f87ad27b8f063741e57ef57004a9d75af6453397a23fc5cb6acf347c60e5'
PROTOCOL = 'afd65c34f966a6fcc33815aa8d1d4e50d73f6885bc9a4c6a3d13fa4b0d890b29'
TEAMS = set('ATL BKN BOS CHA CHI CLE DAL DEN DET GS HOU IND LAC LAL MEM MIA MIL MIN '
            'NO NY OKC ORL PHI PHX POR SA SAC TOR UTAH WSH'.split())
GAME = 'season date game team opp home score against poss'.split()
PLAYER = 'pid minutes fg3a ast oreb dreb tov fta stl blk fga'.split()
RULES = ['regressed', 'ridge_0.5']


def now():
    return datetime.now(UTC)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def registration():
    folder = Path(__file__).resolve().parent
    path = folder / 'prospective.md'
    if not path.is_file():
        path = folder.parent / 'docs/prospective.md'
    protocol = path.read_bytes().split(b'## Operating instructions')[0]
    require(digest(protocol) == PROTOCOL, 'Registered protocol changed')
    require(digest(Path(model.__file__).read_bytes()) == MODEL, 'Frozen estimator changed')
    return dict(protocol=PROTOCOL, model=MODEL, harness=digest(Path(__file__).read_bytes()),
                history=HISTORY, cutoff=CUTOFF.isoformat(), season=2027)


def publish_once(path, payload):
    data = (json.dumps(payload, sort_keys=True, allow_nan=False, indent=2)+'\n').encode()
    # A single writer creates the file exclusively and cannot overwrite an old seal.
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444), 'wb') as f:
        f.write(data)
    return digest(data)


def roster(data):
    r = pd.read_csv(BytesIO(data), keep_default_na=False)
    require(set(r) == {'team','pid','name','pos','captured_at','source_url'}, 'Roster schema')
    require(set(r.team) == TEAMS and r.groupby('team').size().min() >= 5, 'Roster coverage')
    require(pd.api.types.is_integer_dtype(r.pid) and r.pid.gt(0).all() and r.pid.is_unique,
            'Duplicate or invalid player ID')
    require(r.pos.astype(str).str.strip().ne('').all(), 'Missing position, use ? for unknown')
    require(r.name.str.strip().ne('').all() and r.source_url.str.fullmatch(r'https://[^/\s]+/\S*').all(),
            'Missing player name or source')
    captured = pd.to_datetime(r.captured_at, format='%Y-%m-%dT%H:%M:%SZ', utc=True)
    require((captured >= CUTOFF-timedelta(days=1)).all() and (captured < CUTOFF).all(),
            'Roster outside capture window')
    return r.sort_values(['team','pid'])


def panel(data, year, *, training):
    """Check the new extension or a separate observation file, never a mixed panel."""
    df = pd.read_parquet(BytesIO(data), columns=GAME+(PLAYER if training else []))
    require(not df.isna().any().any() and df.season.eq(year).all(), 'Mixed seasons or nulls')
    dates = pd.to_datetime(df.date, format='%Y-%m-%d')
    require(df.date.eq(dates.dt.strftime('%Y-%m-%d')).all(), 'Use YYYY-MM-DD dates')
    require(dates.between(f'{year}-10-01', f'{year+1}-06-30').all(), 'Invalid season dates')
    require(df.game.str.fullmatch(r'[0-9]+').all() and df.home.dtype == bool, 'Game ID or side')
    require(np.isfinite(df[['score','against','poss']]).all().all()
            and df.score.mod(1).eq(0).all() and df.poss.gt(0).all()
            and df.score.ge(0).all() and df.score.ne(df.against).all(),
            'Scores or possession counts')
    if training:
        require(not df.duplicated(['game','pid']).any() and pd.api.types.is_integer_dtype(df.pid)
                and df.pid.gt(0).all(), 'Duplicate or invalid player game')
        require(np.isfinite(df[PLAYER]).all().all() and df[PLAYER].ge(0).all().all()
                and df.minutes.le(48).all()
                and np.allclose(df.groupby(['game','team']).minutes.sum(),240,rtol=0,atol=1e-6),
                'Invalid player statistics or minutes')
    sides = df[GAME].drop_duplicates() if training else df
    require(set(sides.team) == TEAMS and sides.groupby('team').size().eq(82).all()
            and not sides.duplicated(['game','team']).any()
            and not sides.duplicated(['date','team']).any(), 'Invalid team schedule')
    a = sides[sides.home].set_index('game').sort_index()
    b = sides[~sides.home].set_index('game').sort_index()
    require(len(a) == 1230 and a.index.is_unique and a.index.equals(b.index)
            and a.date.equals(b.date) and a.team.equals(b.opp) and b.team.equals(a.opp)
            and a.score.equals(b.against) and b.score.equals(a.against)
            and a.poss.equals(b.poss), 'Unpaired or inconsistent game')
    return df


def seal(history, extension, rosters, out):
    require(CUTOFF <= now() < END, 'Outside the pregame seal window')
    registered = registration()
    base = history.read_bytes()
    require(digest(base) == HISTORY, 'Historical panel changed')
    past = pd.read_parquet(BytesIO(base), columns=GAME+PLAYER)
    extra, listing = extension.read_bytes(), rosters.read_bytes()
    recent = panel(extra,2026,training=True)
    require(not recent.game.isin(past.game).any(), 'Repeated historical game')
    teams = model.build(pd.concat([past,recent],ignore_index=True),'2027-10-01',roster(listing),(.5,))
    forecasts = model.forecasts(teams,model.net(recent),(.5,))[RULES].sort_index()
    require(set(forecasts.index) == TEAMS and np.isfinite(forecasts).all().all(), 'Incomplete forecasts')
    timestamp = now()
    require(CUTOFF <= timestamp < END, 'Forecast missed its seal window')
    return publish_once(out, dict(registration=registered, created=timestamp.isoformat(),
        inputs=dict(extension=digest(extra), rosters=digest(listing)),
        environment=dict(python=platform.python_version(), numpy=np.__version__,
                         pandas=pd.__version__, sklearn=sklearn.__version__, seed=None),
        forecasts=forecasts.to_dict('index')))


def score(forecast, expected, outcomes, out):
    require(now() >= SCORE_FROM, 'Outcome file remains sealed')
    raw = forecast.read_bytes()
    require(digest(raw) == expected, 'Forecast differs from the archived digest')
    frozen = json.loads(raw)
    require(frozen['registration'] == registration(), 'Registration mismatch')
    require(CUTOFF <= datetime.fromisoformat(frozen['created']) < END, 'Invalid seal date')
    pred = pd.DataFrame.from_dict(frozen['forecasts'],orient='index')
    require(set(pred.index) == TEAMS and set(pred) == set(RULES)
            and np.isfinite(pred).all().all(), 'Invalid sealed predictions')
    # Only open the independent observation file after all seal checks pass.
    data = outcomes.read_bytes()
    observed = panel(data,2027,training=False)
    require(pd.to_datetime(observed.date).min().date() > datetime.fromisoformat(frozen['created']).date(),
            'Cannot prove predictions preceded opening games')
    actual = model.net(observed)
    error = pred.sub(actual, axis=0)
    metrics = pd.DataFrame(dict(rmse=np.sqrt(error.pow(2).mean()), mae=error.abs().mean(),
                                bias=error.mean()))
    delta = metrics.loc['ridge_0.5','rmse']-metrics.loc['regressed','rmse']
    paired = error['ridge_0.5']**2-error['regressed']**2
    return publish_once(out, dict(forecast_sha256=expected, outcomes_sha256=digest(data),
        scored_at=now().isoformat(), metrics=metrics.to_dict('index'), delta_rmse=delta,
        delta_mse=paired.mean(), merits_replication=bool(delta <= -.10),
        teams=pred.assign(actual=actual, delta_squared_error=paired).to_dict('index')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for function, paths in [(seal, ['history','extension','rosters','out']),
                            (score, ['forecast','outcomes','out'])]:
        sub = commands.add_parser(function.__name__)
        sub.set_defaults(run=function)
        for arg in paths:
            sub.add_argument('--'+arg, required=True, type=Path)
        if function is score:
            sub.add_argument('--expected', required=True, help='Independently retained forecast SHA-256')
    args = vars(parser.parse_args())
    print(args.pop('run')(**args))
