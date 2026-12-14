"""Export the February 2024 ledger and isolated basketball scenarios."""
import csv
import hashlib
import json
from math import isclose
from pathlib import Path
from urllib.parse import urlsplit

from model import changes, raw

TRADES = Path('data/trades.csv')
REPLAY = Path('results/replay.json')
OUTPUT = Path('results/packages.json')

# More useful than the first player in a ledger when a package has many sides.
LABELS = {
    'dallas-swap': 'First-round pick swap',
    'kamagate': 'Ismael Kamagate rights',
    'oneale': "Royce O'Neale and David Roddy",
    'schroder': 'Dennis Schroder and Spencer Dinwiddie',
    'washington': 'P.J. Washington',
    'bogdanovic': 'Bojan Bogdanovic and Alec Burks',
}
PICK_ID = '2024-R1-second-worst-LAC-OKC-HOU-UTAH'
PICK_PATH = [('dallas-swap', 'OKC', 'DAL'), ('gafford', 'DAL', 'WSH')]


def ledger(rows, rosters):
    """Check player ownership and retain each directed asset bundle as written."""
    owners = {}
    for club, players in rosters.items():
        for player in players:
            if player['id'] in owners:
                raise ValueError(f"Duplicate roster ID {player['id']}")
            owners[player['id']] = (club, player['name'])

    groups, moved, path = {}, set(), []
    for row in rows:
        key, date = row['deal'], row['date']
        src, dst, url = row['src'], row['dst'], row['url']
        if not key or date not in ('2024-02-07', '2024-02-08'):
            raise ValueError(f'Out of scope: {key} {date}')
        if src == dst or src not in rosters or dst not in rosters:
            raise ValueError(f'Invalid transfer: {src} to {dst}')
        source = urlsplit(url)
        if source.scheme != 'https' or not source.hostname:
            raise ValueError(f'Missing or invalid source: {key}')
        group = groups.setdefault(key, dict(id=key, date=date, legality='unknown',
                                            players=[], assets=[], sources=[], linked=[]))
        if group['date'] != date:
            raise ValueError(f'Inconsistent dates: {key}')
        if url not in group['sources']:
            group['sources'].append(url)

        transfer = dict(src=src, dst=dst, url=url)
        if row['pid'] and row['name'] and not row['assets']:
            pid = int(row['pid'])
            if pid in moved or owners.get(pid) != (src, row['name']):
                raise ValueError(f'Duplicate player or ownership mismatch: {pid}')
            moved.add(pid)
            group['players'].append(dict(transfer, pid=pid, name=row['name']))
        elif row['assets'] and not row['pid'] and not row['name']:
            asset = dict(transfer, assets=row['assets'])
            if row['assets'].startswith('2024 R1 second worst of conveying'):
                path.append((key, src, dst))
                asset['assetId'] = PICK_ID
                asset['finalHolder'] = 'WSH'
            if asset in group['assets']:
                raise ValueError(f'Duplicate asset row: {key}')
            group['assets'].append(asset)
        else:
            raise ValueError(f'Expected one player or asset bundle: {key}')

    if path != PICK_PATH:
        raise ValueError('Check the OKC to DAL to WSH 2024 pick path')
    first, second = [a['assets'] for key, _, _ in path for a in groups[key]['assets']
                     if a.get('assetId') == PICK_ID]
    if second != first + ' via OKC':
        raise ValueError('Inconsistent pick terms across the two transactions')
    for key, _, _ in path:
        groups[key]['linked'] = [other for other, _, _ in path if other != key]
    bundles = sum(len(g['assets']) for g in groups.values())
    if (len(groups), len(moved), bundles) != (19, 46, 28):
        raise ValueError('Incomplete February 7–8 ledger')
    return list(groups.values())


def build(rows, replay):
    clubs = replay['teams']
    rosters = {code: club['players'] for code, club in clubs.items()}
    groups = ledger(rows, rosters)
    before = {c: raw(ps) for c, ps in rosters.items()}

    def deltas(transfers):
        moves = [(p['src'], p['dst'], p['pid']) for p in transfers]
        after = changes(rosters, moves)
        return {c: float(raw(after[c]) - before[c]) for c in rosters}

    full = deltas(p for group in groups for p in group['players'])
    # Check the frozen projections only. Neither observed outcomes nor later
    # roster revisions enter the scenarios.
    scores = {r.get('team', r.get('index')): r for r in replay['results']}
    if len(clubs) != 30 or set(scores) != set(clubs) or len(replay['results']) != 30:
        raise ValueError('Replay must identify all 30 clubs exactly once')
    for code, delta in full.items():
        expected = scores[code]
        for key, value in [('keep', clubs[code]['net']), ('delta', delta),
                           ('forecast', clubs[code]['net'] + delta)]:
            if not isclose(expected[key], value, abs_tol=1e-9, rel_tol=0):
                raise ValueError(f'Replay mismatch for {code} {key}')

    for group in groups:
        players = group['players']
        isolated = deltas(players)
        codes = sorted({r[k] for r in players + group['assets'] for k in ['src', 'dst']})
        title = LABELS.get(group['id']) or players[0]['name']
        group['title'] = f"{' / '.join(codes)} · {title}"
        group['teams'] = []
        for code in codes:
            keep = clubs[code]['net']
            group['teams'].append(dict(
                team=code, keep=keep, after=keep + isolated[code], delta=isolated[code],
                full=keep + full[code], fullDelta=full[code],
                incoming=[p['name'] for p in players if p['dst'] == code],
                outgoing=[p['name'] for p in players if p['src'] == code],
            ))
    return groups


def run():
    with TRADES.open(newline='', encoding='utf-8') as stream:
        groups = build(csv.DictReader(stream), json.loads(REPLAY.read_text()))
    OUTPUT.write_text(json.dumps(groups, ensure_ascii=False, allow_nan=False, indent=2) + '\n',
                      encoding='utf-8')
    for path in (TRADES, REPLAY, OUTPUT):
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path)


if __name__ == '__main__':
    run()
