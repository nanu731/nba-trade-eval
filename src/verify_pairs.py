"""Audit one-for-two deadline searches from fitted inputs, without the app or outcomes."""
from hashlib import sha256
from itertools import combinations
import json
from math import comb, isfinite
from pathlib import Path
import platform

from verify_returns import read_csv


def check():
    inputs = ['results/rosters.csv', 'results/sensitivity.csv', 'results/adjusted.json',
              'verify_returns.py', 'verify_pairs.py']
    players = {int(r['id']): r for r in read_csv(inputs[0])}
    draws = {int(r['id']): [round(float(r[str(j)]) * 100) for j in range(200)]
             for r in read_csv(inputs[1])}
    adjusted = json.loads(Path(inputs[2]).read_text())
    assert adjusted['cutoff'] == '2024-02-07' and adjusted['seed'] == 20240207
    for row in adjusted['additions']:
        players[row['pid']] = row['player']
        draws[row['pid']] = row['draws']
    clubs = {c: sorted(t['ids']) for c, t in sorted(adjusted['teams'].items())}
    roster = [i for ids in clubs.values() for i in ids]
    assert len(clubs) == 30 and len(roster) == len(set(roster)) == 525

    # First column is the unrounded estimate. Other columns share refit indices.
    impact = {i: [float(players[i]['impact'])] + [v / 100 for v in draws[i]] for i in roster}
    assert all(len(v) == 201 and all(map(isfinite, v)) for v in impact.values())
    weight = {i: max(0.1, float(players[i]['mpg'])) for i in roster}
    weighted = {i: [weight[i] * v for v in impact[i]] for i in roster}
    known = {i for i in roster if float(players[i]['minutes']) > 0}

    def project(ids, fixed=None, mp=None):
        free = [i for i in ids if i != fixed]
        scale = (240 - (mp or 0)) / sum(weight[i] for i in free)
        # This closed form applies only while nobody hits the 48-minute cap.
        assert max(weight[i] for i in free) * scale <= 48
        totals = map(sum, zip(*(weighted[i] for i in free)))
        if fixed is None:
            return [v * scale / 48 for v in totals]
        assert ids.count(fixed) == 1 and mp == 32
        return [(v * scale + mp * f) / 48 for v, f in zip(totals, impact[fixed])]

    keep = {c: project(ids) for c, ids in clubs.items()}

    def delta(c, after):
        change = [v - k for v, k in zip(after, keep[c])]
        ordered = sorted(change[1:])
        return [change[0], ordered[20], ordered[179]]

    records = []
    for source, pid, mp in [('NY', 3062679, None), ('GS', 6589, None), ('CLE', 4065733, 32)]:
        assert pid in known and pid in clubs[source]
        retained = [i for i in clubs[source] if i != pid]
        total = eligible = 0
        passing, samples = [], []
        for team, squad in clubs.items():
            if team == source:
                continue
            total += comb(len(squad), 2)
            available = sorted(known.intersection(squad))
            count = comb(len(available), 2)
            sample_positions = {0, count // 2, count - 1}
            for index, pair in enumerate(combinations(available, 2)):
                eligible += 1
                buyer = [i for i in squad if i not in pair] + [pid]
                home = delta(source, project(retained + list(pair)))
                away = delta(team, project(buyer, pid if mp else None, mp))
                row = dict(team=team, ids=pair, home=home, away=away)
                if index in sample_positions:
                    samples.append(row)
                if min(home[0], away[0]) >= 0:
                    passing.append(row)
        assert len(samples) == 29 * 3
        passing.sort(key=lambda r: (-r['home'][0], -r['away'][0], r['ids']))
        strict = sum(min(r['home'][1], r['away'][1]) >= 0 for r in passing)
        print(players[pid]['name'], mp or 'auto', total, eligible, len(passing), strict)
        records.append(dict(source=source, pid=pid, mp=mp, total=total, eligible=eligible,
                            passing=len(passing), strict=strict, top=passing[:5], samples=samples))

    out = dict(cutoff='2024-02-07 ET exclusive', refit_seed=adjusted['seed'],
               python=platform.python_version(), records=records,
               inputs={p: sha256(Path(p).read_bytes()).hexdigest() for p in inputs})
    Path('results/pairs.json').write_text(json.dumps(out, allow_nan=False) + '\n')


if __name__ == '__main__':
    check()
