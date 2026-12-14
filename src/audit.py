"""Read-only historical replication. No parameter search or new final scoring.

Run with the project Python. Copy only the inputs needed by the development
and replay scripts to a temporary directory. Independently solve the locked
ridge and deadline projections using sparse augmented least squares.
"""
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.linalg import lsmr

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT / 'data', ROOT / 'results'
FREEZE = '2024-02-07'
SCRIPTS = ('model.py', 'evaluate.py', 'replay.py', 'uncertainty.py')


def same(x, y, tol=1e-8):
    np.testing.assert_allclose(x, y, atol=tol, rtol=0, equal_nan=False)


def check_inputs():
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    qa = json.loads((DATA / 'boxes_qa.json').read_text())
    for name in ['boxes.parquet', 'boxes_manifest.csv']:
        actual = digest(DATA / name)
        if actual != qa[name + '_sha256']:
            raise ValueError('Stale provenance for ' + name)
        print(name, actual)
    print('trades.csv', digest(DATA / 'trades.csv'))
    print('code', sha256(b''.join((ROOT / name).read_bytes() for name in (*SCRIPTS, 'season_lab.py'))).hexdigest())
    print('python', platform.python_version(), 'numpy', np.__version__, 'pandas', pd.__version__)


def isolated(frame):
    """Use no 2025–26 game rows and no pre-existing output files."""
    with tempfile.TemporaryDirectory(prefix='trade-audit-') as folder:
        scratch = Path(folder)
        for script in SCRIPTS:
            shutil.copyfile(ROOT / script, scratch / script)
        (scratch / 'data').mkdir()
        generated = scratch / 'results'
        generated.mkdir()
        shutil.copyfile(DATA / 'trades.csv', scratch / 'data/trades.csv')
        frame.to_parquet(scratch / 'data/boxes.parquet', index=False)
        for script in SCRIPTS[1:]:
            command = [sys.executable, script]
            if script == 'uncertainty.py':
                # Retain full precision in scratch to test solver error and
                # on-disk rounding separately, without editing production.
                command = [sys.executable, '-c',
                           "import runpy; runpy.run_path('uncertainty.py', run_name='__main__')"
                           "['sample'].to_csv('full.csv')"]
            subprocess.run(command, cwd=scratch, check=True, stdout=subprocess.DEVNULL)
        for name in ['seasons', 'opening', 'metrics', 'paired_vs_regressed',
                     'deadline', 'rosters', 'destinations', 'sensitivity']:
            file = name + '.csv'
            original, fresh = (pd.read_csv(base / file) for base in [OUT, generated])
            if 'season' in original:
                original = original.loc[original.season.astype(str) != '2025'].reset_index(drop=True)
            pd.testing.assert_frame_equal(original, fresh, atol=1e-8, rtol=0)
        if json.loads((OUT / 'replay.json').read_text()) != json.loads((generated / 'replay.json').read_text()):
            raise ValueError('Replay export differs')
        # A 2025 opening roster is needed for the last snapshot. Its archived
        # predictions will be checked against prior-season-only equations.
        shutil.copyfile(OUT / 'opening.csv', generated / 'opening.csv')
        shutil.copyfile(ROOT / 'season_lab.py', scratch / 'season_lab.py')
        subprocess.run([sys.executable, 'season_lab.py'], cwd=scratch, check=True)
        if json.loads((OUT / 'season_lab.json').read_text()) != json.loads((generated / 'season_lab.json').read_text()):
            raise ValueError('Season export differs')
        print('Isolated development, season export and deadline rebuild passed')
        return pd.read_csv(scratch / 'full.csv', index_col=0)


def equations(past, cutoff):
    """One signed minutes row per game. Build from the player panel directly."""
    if not past.date.lt(cutoff).all():
        raise ValueError('Future evidence')
    home = past[past.home].groupby('game', sort=True).first()
    game = home.index.get_indexer(past.game)
    ids = pd.Index(sorted(past.pid.unique()))
    col = ids.get_indexer(past.pid)
    if (game < 0).any() or (col < 0).any():
        raise ValueError('Unmatched player or game')
    signed = np.where(past.home, 1., -1.) * past.minutes.to_numpy() / 48
    design = sparse.csr_matrix((signed, (game, col)), shape=(len(home), len(ids)))
    same(np.asarray(design.sum(axis=1)), 0)
    days = (pd.Timestamp(cutoff) - pd.to_datetime(home.date)).dt.days.to_numpy()
    y = (100 * (home.score - home.against) / home.poss).to_numpy()
    return ids, design, days, y


def solve(design, target, weights, joint):
    # Differencing the joint two-sided objective yields a net model.
    # Its home shift is twice the original coefficient, so penalty = 6/2.
    penalty = np.full(design.shape[1] + 1, 6. if joint else 12.)
    penalty[-1] = 3. if joint else 0.
    X = sparse.hstack([design, np.ones((len(target), 1))]).tocsr()
    root = np.sqrt(weights)
    A = sparse.vstack([X.multiply(root[:, None]), sparse.diags(np.sqrt(penalty))]).tocsr()
    y = np.r_[root * target, np.zeros(len(penalty))]
    beta, flag, *_ = lsmr(A, y, atol=1e-11, btol=1e-11)
    if flag not in (1, 2):
        raise ValueError('Independent solver did not converge')
    return beta[:-1]


def workloads(past, cutoff, ids):
    age = (pd.Timestamp(cutoff) - pd.to_datetime(past.date)).dt.days
    weights = np.exp2(-age / 120)
    den = weights.where(past.minutes > 0, 0).groupby(past.pid).sum()
    num = (weights * past.minutes).groupby(past.pid).sum()
    return ((num + 24) / (den + 2)).reindex(ids, fill_value=12.)


def roster_value(team, mpg, impact):
    # No 48-minute cap binds on the historical rosters in this audit.
    mins = 240 * mpg / mpg.groupby(team).transform('sum')
    if mins.max() > 48 or mins.min() <= 0:
        raise ValueError('Review independent rotation assumption')
    same(mins.groupby(team).sum(), 240.)
    return (mins * impact / 48).groupby(team).sum()


def rating(frame):
    totals = frame.groupby(['team', 'game'])[['score', 'against', 'poss']].first().groupby(level=0).sum()
    return (totals.score - totals.against) * 100 / totals.poss


def check_snapshot(snapshot, year, team, mpg, ids, X, days, y, beta, indexed):
    clubs = snapshot['teams']
    if (snapshot['cut'] != f'{year}-10-01' or set(clubs) != set(indexed.index)
            or set(snapshot['draws']) != set(map(str, team.index))):
        raise ValueError('Season export keys or cutoff differ')
    same([clubs[t]['net'] for t in indexed.index], indexed['ridge_0.5'])
    exported = pd.DataFrame([dict(p, team=t) for t, c in clubs.items() for p in c['players']])
    exported = exported.set_index('id', verify_integrity=True)
    pd.testing.assert_series_equal(team.sort_index(), exported.team.sort_index(), check_names=False)
    same(exported.loc[team.index].mpg, mpg)
    positions = ids.get_indexer(team.index)
    unknown = positions < 0
    same(exported.loc[team.index].impact, np.where(unknown, 0, beta[positions]), 1e-4)
    packed = np.array([snapshot['draws'][str(pid)] for pid in team.index])
    if packed.shape != (len(team), 200) or packed.dtype.kind != 'i':
        raise ValueError('Invalid snapshot refits')
    same(packed[unknown], 0)
    peak = 0.
    for i, weights in enumerate(weekly(days, 182.625, year * 10000 + 1001)):
        refit = solve(X, y, weights, False)
        difference = np.abs(np.where(unknown, 0, refit[positions]) - packed[:, i] / 100)
        peak = max(peak, difference.max())
    # Nearest hundredth storage plus the independent solver tolerance.
    if not np.isfinite(peak) or peak > .005 + 1e-4:
        raise ValueError('Season sensitivity drift')
    print(year, 'players', len(team), 'unseen', unknown.sum(), 'peak packed refit error', peak)


def weekly(days, half_life, seed):
    blocks = list(dict.fromkeys(days // 7))
    block_index = pd.Index(blocks).get_indexer(days // 7)
    rng = np.random.default_rng(seed)
    w = np.exp2(-days / half_life)
    for _ in range(200):
        weights = w * rng.exponential(size=len(blocks))[block_index]
        yield weights * w.sum() / weights.sum()


def season_predictions(frame):
    archive = pd.read_csv(OUT / 'seasons.csv')
    opening = pd.read_parquet(DATA / 'boxes.parquet', columns=['season', 'date', 'pid', 'team'])
    scores = pd.read_csv(OUT / 'metrics.csv', dtype={'season': str})
    snapshots = json.loads((OUT / 'season_lab.json').read_text())
    if set(snapshots) != set(map(str, archive.season.unique())):
        raise ValueError('Season set differs')
    for year, rows in archive.groupby('season'):
        cut = f'{year}-10-01'
        past = frame[frame.season < year]
        ids, X, days, y = equations(past, cut)
        current = opening[opening.season == year]
        first = current[current.date == current.groupby('team').date.transform('min')]
        team = first.set_index('pid', verify_integrity=True).team
        mpg = workloads(past, cut, team.index)
        beta = solve(X, y, np.exp2(-days / 182.625), False)
        strength = roster_value(team, mpg, pd.Series(beta, index=ids).reindex(team.index, fill_value=0))
        indexed = rows.set_index('team').sort_index()
        pd.testing.assert_index_equal(indexed.index, strength.index)
        same(indexed['ridge_0.5'], strength - strength.mean(), 1e-4)
        check_snapshot(snapshots[str(year)], year, team, mpg, ids, X, days, y, beta, indexed)
        same(indexed.regressed, .65 * rating(past[past.season == year - 1]))
        if year < 2025:
            same(indexed.actual, rating(frame[frame.season == year]))
        # Check aggregate arithmetic on the existing ledger only.
        for stat in scores[scores.season == str(year)].itertuples():
            error = rows[stat.model] - rows.actual
            same([stat.rmse, stat.mae, stat.bias],
                 [np.sqrt(np.mean(error ** 2)), error.abs().mean(), error.mean()])
    print('Locked season projections and archived metrics passed')


def deadline(frame, raw):
    past = frame[frame.date < FREEZE]
    ids, X, days, y = equations(past, FREEZE)
    w = np.exp2(-days / 365.25)
    impact = pd.Series(solve(X, y, w, True), index=ids)
    curr = past[past.season == 2023]
    last = curr.sort_values(['date', 'game']).groupby('pid').tail(1).set_index('pid')
    mpg = workloads(past, FREEZE, last.index)
    keep = roster_value(last.team, mpg, impact.loc[last.index])
    roster = pd.read_csv(OUT / 'rosters.csv').set_index('id').sort_index()
    same(roster.index, last.sort_index().index)
    same(roster.impact, impact.loc[roster.index], 1e-4)
    same(roster.mpg, mpg.loc[roster.index])
    moves = pd.read_csv(DATA / 'trades.csv').dropna(subset=['pid']).astype({'pid': int})
    moves = moves.set_index('pid', verify_integrity=True)
    if len(moves) != 46 or not moves.src.equals(last.team.loc[moves.index]):
        raise ValueError('Unreconciled assets')
    owners = last.team.copy()
    owners.loc[moves.index] = moves.dst
    after = roster_value(owners, mpg, impact.loc[last.index])
    replay = pd.read_csv(OUT / 'deadline.csv', index_col=0).sort_index()
    base = rating(curr)
    test = frame[(frame.season == 2023) & (frame.date >= '2024-02-09')]
    same(replay.actual, rating(test))
    same(replay.games, test.groupby('team').game.nunique())
    same(replay.baseline, base)
    same(replay.keep, .65 * base + .35 * (keep - keep.mean()), 1e-4)
    same(replay.delta, after - keep, 1e-4)
    same(replay.forecast, replay.keep + replay.delta)
    print('Last listed', len(last), 'before Jan 10', (last.date < '2024-01-10').sum(),
          'zero season minutes', (curr.groupby('pid').minutes.sum() == 0).sum())
    for col in ['baseline', 'regressed', 'keep', 'forecast']:
        print(col, round(np.sqrt(np.mean((replay[col] - replay.actual) ** 2)), 6))
    draws = pd.read_csv(OUT / 'sensitivity.csv', index_col=0)
    same(draws.index.sort_values(), roster.index)
    full = raw.loc[draws.index].to_numpy()
    same(full, draws, .000050000001)
    peak = disk = 0.
    for i, weights in enumerate(weekly(days, 365.25, 20240207)):
        beta = solve(X, y, weights, True)
        held = beta[ids.get_indexer(draws.index)]
        same(held, full[:, i], 1e-4)
        peak = max(peak, abs(held - full[:, i]).max())
        disk = max(disk, abs(held - draws[str(i)].to_numpy()).max())
    print('Maximum absolute difference vs full and 4-decimal weekly refits', peak, disk)


if __name__ == '__main__':
    check_inputs()
    panel = pd.read_parquet(DATA / 'boxes.parquet', filters=[('season', '<', 2025)])
    raw_refits = isolated(panel)
    season_predictions(panel)
    deadline(panel, raw_refits)
    print('PASS')
