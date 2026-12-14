"""Rebuild the frozen historical app offline in a new directory. See docs/SOURCES.md."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import file_digest
import importlib.metadata as metadata
import json
from math import isclose, sqrt
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
NBA = Path.home() / 'Documents/GitHub/nba-match-predictor/data'
WINDOWS = Path.home() / 'Documents/GitHub/nba-draft-success/data/private/.source-player-windows.csv'
DIGESTS = {
    'data/charges.csv':'0caefe321a1ac07b3243843ca001d74c14e9ad7eb4f62f45a299b518bd63b1e1',
    'data/opening_audit.csv':'ef90fcb85ec1008b7014413536da4d9fcd3b764ac178cfc37b29091e18c825a7',
    'results/draft.csv':'baf50bcb5c338247170db386efed69db3d2f895fda90622a890a25295c3557f5',
    'results/playoffs_metrics.csv':'fc9979f6f168998f167af3094426acb3244e7dbaf213756f6e862460a2884361',
    'data/roster_evidence.csv':'fe10b3a6ddb8c38908314605d12bdcce41522c0474181c117ac15a8003a2039a',
    'data/roster_additions.csv':'28bfb5223785682684aa33d1912f8443226ab820cd02a335526f2d0e507cafed',
    'data/trades.csv': '810f60d941c3ff188792749c1f2124c9a6872ab30ad25ac7524d5c1a98b630ae',
    'data/boxes_manifest.csv': 'f2bf6050d380f85ca047297fcd66193ffbc950dcc5ea03a91b830116251ec255',
    'data/boxes.parquet': '7b340d92d3ee619050d5b8c19f700d6519f607bf527b88647f6db85764f1199a',
    'data/events.parquet': '4e9553017b9dc3b8d2eef0e9d301e8877bf90bb46f75469c1a876b92d489466f',
    'draft_windows': '16cf4c18fbd8dc3a5cb74e1a9b90c24a23888ce5abb725e0cd5f502099c29cfc',
    'availability_history': '40445236386ac855d3f47d8692bfdaaaef4211550c2d059fc7983e5af834a648',
    'espn_202404.json': '99ee83ac276265a3dd4488538a49f93c77f40ae19d2cfeda16aae0e07d2f3cf1',
    'espn_202504.json': '722d33f81c48a6a4bc6fbbc11f4115cad59ca6b40b629ab30213c42d7e2fae49',
}


def digest(path):
    with path.open('rb') as handle:
        return file_digest(handle, 'sha256').hexdigest()


def verify(key, path):
    actual = digest(path)
    if actual != DIGESTS[key]:
        raise ValueError(f'Changed {key}, SHA-256 {actual}. Keep revised data in a separate study.')
    return actual


def environment():
    pins = {}
    for line in (ROOT / 'requirements.txt').read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            name, version = line.strip().split('==')
            pins[name] = version
    installed = {name: metadata.version(name) for name in pins}
    if installed != pins or sys.version_info[:2] != (3, 13):
        raise RuntimeError(f'Use Python 3.13 and requirements.txt. Found {sys.version}, {installed}')
    return dict(python=platform.python_version(), system=platform.platform(), packages=installed)


def regression(folder):
    """Post-run checks only. No scores or thresholds are sent to the model."""
    with (folder / 'results/metrics.csv').open() as f:
        scores = {(r['season'], r['model']): float(r['rmse']) for r in csv.DictReader(f)}
    rmse = {f'{p}_{m}': scores[p, m] for p in ('development', '2025')
            for m in ('regressed', 'ridge_0.5')}
    with (folder / 'results/deadline.csv').open() as f:
        deadline = list(csv.DictReader(f))
    if len(deadline) != 30 or sum(int(r['games']) for r in deadline) != 922:
        raise ValueError('Unexpected deadline sample')
    for m in ('baseline', 'regressed', 'keep', 'forecast'):
        rmse['deadline_' + m] = sqrt(sum((float(r[m]) - float(r['actual']))**2 for r in deadline) / 30)
    expected = {'development_regressed': 4.2132087848, 'development_ridge_0.5': 3.9792936437,
                '2025_regressed': 5.1230937892, '2025_ridge_0.5': 5.1653952954,
                'deadline_baseline': 4.1903205583, 'deadline_regressed': 4.3828623001,
                'deadline_keep': 4.0077343139, 'deadline_forecast': 3.9455340911}
    for key, target in expected.items():
        if not isclose(rmse[key], target, rel_tol=0, abs_tol=1e-7):
            raise ValueError(f'{key} changed from {target} to {rmse[key]}')
    return rmse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='New output directory, defaults to a temporary directory')
    parser.add_argument('--cache', type=Path, default=NBA / 'cache', help='Archival ESPN summaries and scoreboards')
    parser.add_argument('--panel', type=Path, help='Use the checksum-locked boxes.parquet instead of raw ingestion')
    parser.add_argument('--draft', type=Path, default=Path(os.environ.get('DRAFT_WINDOWS', WINDOWS)))
    parser.add_argument('--history', type=Path, default=NBA / 'availability_history.csv')
    parser.add_argument('--diagnostics', action='store_true', help='Include event, availability, rotation and replication checks')
    parser.add_argument('--portable', action='store_true',
                        help='Use bundled boxes and frozen draft and playoff tables. No sibling archives needed.')
    args = parser.parse_args()
    if args.portable and (args.diagnostics or args.panel):
        parser.error('--portable uses the included panel and excludes raw archive diagnostics')
    if args.portable:
        args.panel = ROOT / 'data/boxes.parquet'
    start = time.monotonic()
    log = dict(started_utc=datetime.now(timezone.utc).isoformat(),
               environment=environment(), commands=[], inputs={},
               freeze='2024-02-07 ET pregame, trades Feb 7–8, test Feb 9 to regular season end',
               opening='Oct 1 in 2022–25, conditional on first listed roster. Previously scored protocol.',
               seeds=dict(deadline=20240207, draft=20261214, opening=[20221001, 20231001, 20241001, 20251001]))
    log['seeds']['placebo']=[20231206,20240103,20240207,20240208,20240209]
    if args.out:
        folder = args.out.expanduser().resolve()
        folder.mkdir(parents=True, exist_ok=False)
    else:
        folder = Path(tempfile.mkdtemp(prefix='trade-lab-'))
    print('Output', folder, flush=True)
    (folder / 'results').mkdir()
    (folder / 'data').mkdir()
    # The original studies share a flat, isolated working directory.
    # Stage just the specified source files. No prior forecasts are copied.
    patterns = ('src/*.py', 'tests/*.py', 'tests/*.cjs', 'web/*.js', 'web/*.css', 'web/*.html',
                'requirements*.txt', 'docs/METHODOLOGY.md', 'docs/protocol.md', 'docs/fit_study.md',
                'docs/placebo.md', 'data/roster_additions.csv', 'data/roster_evidence.csv',
                'docs/box_prior.md', 'docs/continuity.md', 'docs/prospective.md', 'docs/opening_sensitivity.md',
                'data/opening_audit.csv', 'data/charges.csv', 'data/trades.csv', 'data/boxes_manifest.csv')
    for pattern in patterns:
        for src in sorted(ROOT.glob(pattern)):
            name = src.relative_to(ROOT).as_posix() if pattern.startswith('data/') else src.name
            dest = folder / name
            if dest.exists():
                raise ValueError(f'Duplicate build input {name}')
            shutil.copyfile(src, dest)
            log['inputs'][name] = verify(name, dest) if name in DIGESTS else digest(dest)
    if args.portable:
        log['mode'] = 'Portable. Draft and playoff summaries supplied, box panel verified.'
        for name in ('results/draft.csv','results/playoffs_metrics.csv'):
            shutil.copyfile(ROOT / 'data' / Path(name).name, folder / name)
            log['inputs'][name] = verify(name, folder / name)
    else:
        draft = args.draft.expanduser().resolve()
        log['inputs']['draft_windows'] = verify('draft_windows', draft)
        cache = args.cache.expanduser().resolve()
        for name in ('espn_202404.json', 'espn_202504.json'):
            log['inputs'][name] = verify(name, cache / name)
    if args.diagnostics:
        history = args.history.expanduser().resolve()
        log['inputs']['availability_history'] = verify('availability_history', history)
        log['seeds']['availability'] = 20240207
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1', PYTHONUTF8='1',
               PYTHONHASHSEED='0', DRAFT_WINDOWS='' if args.portable else str(draft), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    env.pop('PYTHONPATH', None)
    env.pop('PYTHONOPTIMIZE', None)

    # Check the same isolated import path the model will use.
    subprocess.run([sys.executable, '-c',
                    'import numpy, pandas, pyarrow, scipy, sklearn, joblib, threadpoolctl, dateutil, pytz, tzdata, six'],
                   check=True, cwd=folder, env=env)

    def run(*command):
        print('+ python', *command, flush=True)
        begin = time.monotonic()
        subprocess.run([sys.executable, *command], cwd=folder, check=True, env=env)
        log['commands'].append(dict(argv=['python', *command], seconds=round(time.monotonic()-begin, 3)))

    panel = folder / 'data/boxes.parquet'
    if args.panel:
        shutil.copyfile(args.panel.expanduser(), panel)
        log['inputs']['data/boxes.parquet'] = verify('data/boxes.parquet', panel)
        qa = {Path(k).name + '_sha256': DIGESTS[k] for k in ('data/boxes_manifest.csv', 'data/boxes.parquet')}
        (folder / 'data/boxes_qa.json').write_text(json.dumps(dict(qa, mode='Verified panel only'), indent=2))
    else:
        run('ingest.py', '--frozen', '--cache', str(cache))
        verify('data/boxes.parquet', panel)
    if not args.portable:
        run('playoffs.py', '--cache', str(cache))
    run('replay.py')
    run('uncertainty.py')
    run('evaluate.py', '--final')  # Replicate the previously opened check without model selection.
    log['rmse'] = regression(folder)
    run('packages.py')
    run('finance.py')
    if not args.portable:
        run('draft.py')
    run('season_lab.py')
    run('gafford.py')
    run('calibration.py')
    run('fit_study.py')
    run('placebo.py')
    run('verify_studies.py')
    run('roster_evidence.py')
    run('adjusted.py')
    run('context_check.py')
    run('box_prior.py')
    run('-m', 'unittest', 'test_box_prior')
    run('verify_returns.py')
    run('verify_pairs.py')
    run('opening_audit.py', *(['--history', str(history)] if args.diagnostics else []))
    run('opening_sensitivity.py')
    run('continuity.py')
    run('-m', 'unittest', 'continuity', 'test_prospective')
    run('-m','unittest','gafford','fit_study','placebo','test_calibration','test_roster_evidence','test_adjusted')
    run('-m', 'unittest', 'finance', 'healthy', 'test_packages')
    if args.diagnostics:
        run('healthy.py', '--history', str(history))
    if args.diagnostics or args.portable:
        run('-m', 'unittest', 'rotation_study')
        run('rotation_study.py')
        run('audit.py')
    if args.diagnostics:
        # events.py has its own source glob. Bind it to the selected cache explicitly.
        run('-c', 'import events,sys; events.ROOT=events.Path(sys.argv[1]); events.main()', str(cache))
        verify('data/events.parquet', folder / 'data/events.parquet')
    run('export.py')
    if not args.portable:
        for name in ('results/draft.csv','results/playoffs_metrics.csv'):
            verify(name, folder / name)
    if not (folder / 'TradeLab.html').is_file():
        raise FileNotFoundError('Missing offline app')
    log['outputs'] = {p.relative_to(folder).as_posix(): digest(p) for p in sorted(folder.rglob('*'))
                      if p.is_file() and p.relative_to(folder).as_posix() not in log['inputs']}
    log['seconds'] = round(time.monotonic() - start, 3)
    (folder / 'build.json').write_text(json.dumps(log, indent=2, sort_keys=True) + '\n')
    print('PASS', folder / 'build.json', flush=True)


if __name__ == '__main__':
    main()
