"""Check the February 2024 roster sensitivity without touching later outcomes.

No forecasts or archived results are replaced. All joins use ESPN IDs.
"""
from collections import Counter
from datetime import date
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
import json
import platform

import pandas as pd

ROOT = Path(__file__).resolve().parent
CUTOFF = '2024-02-07'
EVIDENCE = ROOT / 'data/roster_evidence.csv'
PANEL = ROOT / 'data/boxes.parquet'
TRADES = ROOT / 'data/trades.csv'
ROSTERS = ROOT / 'results/rosters.csv'


def load_inputs():
    fields = ['season', 'date', 'game', 'team', 'pid', 'name', 'minutes', 'did_not_play',
              'pts', 'fga', 'fta', 'oreb', 'dreb', 'ast', 'tov', 'stl', 'blk']
    history = pd.read_parquet(PANEL, columns=fields, filters=[
        ('season', '=', 2023), ('date', '<', CUTOFF)])
    rows = pd.read_csv(EVIDENCE, keep_default_na=False)
    moves = pd.read_csv(TRADES, usecols=['pid', 'src']).dropna().astype({'pid':int})
    return history, rows, moves


def validate(history, rows, moves):
    if history.empty or history.date.max() >= CUTOFF or set(history.season) != {2023}:
        raise ValueError('Roster history must precede the cutoff and be in the 2023 season')
    latest = history.sort_values(['date','game']).drop_duplicates('pid',keep='last').set_index('pid')
    if rows.empty or not rows.pid.is_unique:
        raise ValueError('Exactly one final disposition per affected player is required')
    assignments = latest.team.to_dict()
    codes = set(assignments.values())
    for row in rows.itertuples(index=False):
        if row.pid not in assignments or (row.team,row.name,row.last) != tuple(
                latest.loc[row.pid, ['team','name','date']]):
            raise ValueError(f'Listing mismatch for {row.name}')
        if not date(2023,10,24) <= date.fromisoformat(row.date) < date.fromisoformat(CUTOFF):
            raise ValueError(f'Outside transaction window for {row.name}')
        if row.event not in ('waived','expired','claimed','traded'):
            raise ValueError(f'Unknown event for {row.name}')
        if row.event in ('claimed','traded'):
            if row.dst not in codes or row.dst == row.team:
                raise ValueError(f'Invalid transfer for {row.name}')
            assignments[row.pid] = row.dst
        else:
            if row.dst:
                raise ValueError(f'Unexpected destination for {row.name}')
            del assignments[row.pid]
        url = urlsplit(row.url)
        if url.scheme != 'https' or not url.hostname or not row.note.strip():
            raise ValueError(f'Missing evidence for {row.name}')
    if not all(assignments.get(x.pid) == x.src for x in moves.itertuples()):
        raise ValueError('February 7–8 intervention conflicts with prior roster evidence')
    if set(assignments.values()) != codes or min(Counter(assignments.values()).values()) < 5:
        raise ValueError('Insufficient players')
    # Do not trust the DNP flag alone. A positive line after an asserted
    # departure is contradictory evidence, even at zero recorded minutes.
    check = history.merge(rows[['pid','date']].rename(columns={'date':'event_date'}), on='pid')
    later = check.loc[check.date > check.event_date]
    if later[['minutes','pts','fga','fta','oreb','dreb','ast','tov','stl','blk']].ne(0).any().any():
        raise ValueError('Positive statistics after departure require manual review')
    return assignments, later


def check():
    history, rows, moves = load_inputs()
    assignments, later = validate(history,rows,moves)
    roster = pd.read_csv(ROSTERS)
    last = history.sort_values(['date','game']).drop_duplicates('pid',keep='last')
    if dict(zip(roster.id,roster.team)) != dict(zip(last.pid,last.team)) or not roster.id.is_unique:
        raise ValueError('Frozen roster does not match pre-cutoff listings')
    old = set(last.loc[last.date < '2024-01-10', 'pid'])
    report = dict(cutoff=CUTOFF, python=platform.python_version(), pandas=pd.__version__, seed=None,
                  sha256={f.name:sha256(f.read_bytes()).hexdigest()
                          for f in [Path(__file__), PANEL, EVIDENCE, TRADES, ROSTERS]},
                  original=len(last), corrected=len(assignments), corrections=len(rows),
                  events=dict(Counter(rows.event)), unassigned=(rows.dst=='').sum().item(),
                  transfers=(rows.dst!='').sum().item(), team_counts=dict(Counter(assignments.values())),
                  stale=len(old), corrections_among_stale=len(old & set(rows.pid)),
                  additional_zero_listings=len(later), later_players=later.pid.nunique(),
                  listed_as_dnp=later.did_not_play.sum().item(), movers=len(moves),
                  original_minutes_affected=round(roster.loc[roster.id.isin(rows.pid),'mp'].sum(),3))
    return report


if __name__ == '__main__':
    print(json.dumps(check(),indent=2,sort_keys=True))
