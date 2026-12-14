"""Audit development opening identities. Does not read results or run a forecast."""
import argparse
from hashlib import file_digest
from pathlib import Path

import pandas as pd

from healthy import TEAMS, normalize


HERE = Path(__file__).resolve().parent
DATA = (HERE.parent if HERE.name == 'src' else HERE) / 'data'
YEARS = (2022, 2023, 2024)
KEY = ['season', 'team', 'game', 'date']
TIMES = ['report_at_utc', 'scheduled_tipoff_utc']
FIELDS = KEY + ['pid', 'name', 'prior_date'] + TIMES + ['review']
ARCHIVE = '40445236386ac855d3f47d8692bfdaaaef4211550c2d059fc7983e5af834a648'
# Charlotte waived Edmond Sumner the day before its opener. See docs/opening_audit.md.
CONFLICT = (2023, 'CHA', 3136485)


def require(ok, issue):
    if not ok:
        raise ValueError(issue)


def panels(path):
    ids = pd.read_parquet(path, columns=KEY + ['pid', 'name'], filters=[('season', 'in', YEARS)])
    first = ids.loc[ids.date == ids.groupby(['season', 'team']).date.transform('min')].copy()
    first['game'] = first.game.astype(str)
    games = first[KEY].drop_duplicates()
    require(games.groupby('season').team.nunique().to_dict() == dict.fromkeys(YEARS, 30)
            and len(games) == 90, 'Need exactly one opening game for each team and year')
    require(not first.duplicated(['season', 'pid']).any(), 'Conflicting opening IDs')

    prior = []
    for year in YEARS:
        earlier = pd.read_parquet(path, columns=['date', 'pid', 'name'], filters=[
            ('season', '<', year), ('date', '<', f'{year}-10-01'), ('minutes', '>', 0.)])
        latest = earlier.sort_values('date').drop_duplicates('pid', keep='last')
        prior.append(latest.rename(columns={'date': 'prior_date'}).assign(season=year))
    past = pd.concat(prior, ignore_index=True)
    identities = pd.concat([a[['season', 'pid', 'name']] for a in [past, first]]).drop_duplicates()
    identities['key'] = identities.name.map(normalize)
    require(identities.groupby(['season', 'key']).pid.nunique().max() == 1,
            'Ambiguous normalized ESPN name')
    return first, past, identities


def check_times(rows):
    tip = pd.to_datetime(rows.scheduled_tipoff_utc, utc=True)
    report = pd.to_datetime(rows.report_at_utc, utc=True)
    require(tip.dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d').eq(rows.date).all(),
            'Scheduled tip differs from game date in Eastern time')
    require((tip-report).between(pd.Timedelta(hours=2), pd.Timedelta(hours=26)).all(),
            'Report outside the 24 hours ending two hours before tip')
    require(rows.groupby(KEY)[TIMES].nunique().eq(1).all().all(), 'Inconsistent team times')


def reviews(rows):
    return ['conflict' if key == CONFLICT else 'candidate'
            for key in zip(rows.season, rows.team, rows.pid)]


def derive(history, first, past, identities):
    """Read only identifying, schedule and report provenance columns."""
    with history.open('rb') as stream:
        require(file_digest(stream, 'sha256').hexdigest() == ARCHIVE, 'Archive vintage changed')
    games = first[KEY].drop_duplicates()
    fields = TIMES + ['forecast_game_id', 'forecast_game_date', 'team_code', 'report_player_name',
                      'forecast_cutoff_utc', 'coverage_state', 'game_date', 'report_wall_time_et',
                      'ambiguous_eastern_clock', 'archive_season', 'archived_nba_person_id']
    # The locked extract is date ordered. The last 2024 opener ends at record 12,825.
    raw = pd.read_csv(history, dtype=str, usecols=fields, nrows=12825)
    require(raw.forecast_game_date.max() == games.date.max(), 'Unexpected archive date order')
    reports = raw[raw.forecast_game_id.isin(games.game)].rename(columns={'forecast_game_id': 'game'})
    reports['team'] = reports.team_code.replace(TEAMS)
    # A few teams opened against an opponent already playing its second game.
    joined = games.merge(reports, on=['team', 'game'], how='left', validate='1:m', indicator=True)
    require(joined._merge.eq('left_only').eq(joined.season.eq(2022)).all(),
            'Unexpected missing game in archive')
    seen = joined[joined._merge.eq('both')]
    check_times(seen)
    cutoff = pd.to_datetime(seen.forecast_cutoff_utc, utc=True)
    tip = pd.to_datetime(seen.scheduled_tipoff_utc, utc=True)
    wall = pd.to_datetime(seen.report_at_utc, utc=True).dt.tz_convert('America/New_York')
    require((tip-cutoff).eq(pd.Timedelta(hours=2)).all()
            and seen.ambiguous_eastern_clock.eq('FALSE').all()
            and wall.dt.strftime('%Y-%m-%d %H:%M:%S').eq(seen.report_wall_time_et).all()
            and seen.game_date.eq(seen.date).all() and seen.forecast_game_date.eq(seen.date).all()
            and seen.archive_season.astype(int).eq(seen.season+1).all(), 'Archive clock or date mismatch')
    require(seen.groupby(KEY).coverage_state.nunique().eq(1).all(), 'Mixed report coverage')
    named = seen[seen.coverage_state.eq('listed')].copy()
    named['key'] = named.report_player_name.fillna('').map(normalize)
    require(named.key.ne('').all() and not named.duplicated(['season', 'key']).any()
            and named.groupby('archived_nba_person_id').key.nunique().max() == 1
            and named.groupby('key').archived_nba_person_id.nunique().max() <= 1,
            'Missing or conflicting report identity')
    named = named.merge(identities[['season', 'key', 'pid']].drop_duplicates(),
                        on=['season', 'key'], how='left', validate='m:1')
    named = named.merge(first[['season', 'pid', 'team']].rename(columns={'team': 'opening'}),
                        on=['season', 'pid'], how='left', validate='m:1')
    require((named.opening.isna() | named.opening.eq(named.team)).all(),
            'Opening club differs from report club')
    matched = named[named.opening.isna()].merge(past, on=['season', 'pid'], validate='m:1')
    matched['pid'] = matched.pid.astype(int)
    matched['review'] = reviews(matched)
    print('Covered openers', named.groupby('season').team.nunique().to_dict(),
          'names', named.groupby('season').size().to_dict(),
          'already listed', named.groupby('season').opening.count().to_dict())
    return matched[FIELDS].sort_values(['season', 'team', 'pid']).reset_index(drop=True)


def validate(rows, first, past):
    require(list(rows) == FIELDS and not rows.isna().any().any(), 'Missing evidence')
    require(not rows.duplicated(['season', 'pid']).any(), 'Duplicate candidate')
    check_times(rows)
    require(rows.review.tolist() == reviews(rows), 'Conflict review mismatch')
    require(len(rows.merge(first[KEY].drop_duplicates(), on=KEY)) == len(rows),
            'Incorrect opening game')
    require(rows.merge(first, on=['season', 'pid']).empty, 'Already on an opening roster')
    require(len(rows.merge(past, on=['season', 'pid', 'name', 'prior_date'])) == len(rows),
            'Prior positive-minute identity or date mismatch')
    candidates = rows[rows.review.eq('candidate')]
    counts = candidates.groupby('season').agg({'pid': 'size', 'team': 'nunique'})
    require(counts.to_dict('index') == {2023: {'pid': 44, 'team': 23}, 2024: {'pid': 49, 'team': 23}}
            and len(rows) == 94, 'Opening audit counts changed')
    print('Candidate player-seasons', len(candidates), 'team openers', counts.team.sum(),
          'excluded conflicts', len(rows)-len(candidates))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', type=Path, help='Check against the local report archive')
    parser.add_argument('--write-to', type=Path, help='Create a new derived CSV using --history')
    args = parser.parse_args()
    if args.write_to and not args.history:
        parser.error('--write-to requires --history')
    first, past, identities = panels(DATA / 'boxes.parquet')
    derived = derive(args.history, first, past, identities) if args.history else None
    if args.write_to:
        validate(derived, first, past)
        derived.to_csv(args.write_to, index=False, mode='x')
    else:
        rows = pd.read_csv(DATA / 'opening_audit.csv', dtype={'game': str})
        validate(rows, first, past)
        if derived is not None:
            pd.testing.assert_frame_equal(rows, derived)


if __name__ == '__main__':
    main()
