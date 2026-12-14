"""Checks for historical package coverage and net-rating recomputation."""
import csv
import json
import unittest
from copy import deepcopy

from packages import REPLAY, TRADES, build


def uncapped_net(roster):
    """Independent proportional calculation for these full-size rosters."""
    total = sum(p['mpg'] for p in roster)
    if min(p['mpg'] for p in roster) < .1 or max(p['mpg'] for p in roster) * 240 > 48 * total:
        raise AssertionError('Analytical check requires slack minutes bounds')
    return 5 * sum(p['impact'] * p['mpg'] for p in roster) / total


class HistoricalPackages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TRADES.open(newline='', encoding='utf-8') as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.replay = json.loads(REPLAY.read_text())
        cls.groups = {g['id']: g for g in build(cls.rows, cls.replay)}

    def test_coverage(self):
        groups = list(self.groups.values())
        self.assertEqual(len(groups), 19)
        self.assertEqual({g['id'] for g in groups if len(g['teams']) == 3}, {'oneale', 'hield'})
        self.assertEqual(len({r['team'] for g in groups for r in g['teams']}), 22)
        self.assertEqual(len({p['pid'] for g in groups for p in g['players']}), 46)
        self.assertEqual(sum(len(g['assets']) for g in groups), 28)
        for group in groups:
            rows = [r for r in self.rows if r['deal'] == group['id']]
            self.assertEqual(group['legality'], 'unknown')
            self.assertEqual({r['date'] for r in rows}, {group['date']})
            self.assertEqual(set(group['sources']), {r['url'] for r in rows})
            self.assertCountEqual([(r['src'], r['dst'], r['assets'], r['url']) for r in rows if r['assets']],
                                  [(r['src'], r['dst'], r['assets'], r['url']) for r in group['assets']])
            for team in group['teams']:
                self.assertCountEqual(team['incoming'], [r['name'] for r in rows if r['pid'] and r['dst'] == team['team']])
                self.assertCountEqual(team['outgoing'], [r['name'] for r in rows if r['pid'] and r['src'] == team['team']])

    def test_analytical_net_from_ledger(self):
        clubs = self.replay['teams']
        players = {p['id']: p for club in clubs.values() for p in club['players']}
        owners = {p['id']: c for c, club in clubs.items() for p in club['players']}
        for key, group in self.groups.items():
            for scope, net_key, delta_key in [(key, 'after', 'delta'), (None, 'full', 'fullDelta')]:
                end = owners.copy()
                for row in self.rows:
                    if row['pid'] and scope in (None, row['deal']):
                        end[int(row['pid'])] = row['dst']
                for team in group['teams']:
                    code = team['team']
                    before = clubs[code]
                    final = [players[pid] for pid, dst in end.items() if dst == code]
                    diff = uncapped_net(final) - uncapped_net(before['players'])
                    self.assertAlmostEqual(team['keep'], before['net'])
                    self.assertAlmostEqual(team[net_key], before['net'] + diff)
                    self.assertAlmostEqual(team[delta_key], diff)

    def test_pick_path_and_no_phantom_players(self):
        for key in ['dallas-swap', 'kamagate']:
            self.assertFalse(self.groups[key]['players'])
            for team in self.groups[key]['teams']:
                self.assertEqual(team['delta'], 0)
                self.assertEqual(team['keep'], team['after'])
        swap, trade = self.groups['dallas-swap'], self.groups['gafford']
        self.assertEqual(swap['linked'], ['gafford'])
        self.assertEqual(trade['linked'], ['dallas-swap'])
        path = [a for g in [swap, trade] for a in g['assets'] if 'assetId' in a]
        self.assertEqual([(a['src'], a['dst']) for a in path], [('OKC', 'DAL'), ('DAL', 'WSH')])
        self.assertEqual(len({a['assetId'] for a in path}), 1)
        self.assertEqual({a['finalHolder'] for a in path}, {'WSH'})
        altered = [dict(r, assets=r['assets'].replace('via OKC', 'via BOS')) for r in self.rows]
        with self.assertRaisesRegex(ValueError, 'Inconsistent pick terms'):
            build(altered, self.replay)

    def test_no_observed_outcomes_required(self):
        sketch = deepcopy(self.replay)
        for record in sketch['results']:
            del record['actual'], record['games']
        self.assertEqual(build(self.rows, sketch), list(self.groups.values()))

    def test_invalid_inputs_rejected(self):
        for rows in [self.rows[:-1], self.rows + [self.rows[0]], self.rows[::-1],
                     [dict(self.rows[0], src='NY')] + self.rows[1:],
                     [dict(self.rows[0], url='')] + self.rows[1:]]:
            with self.assertRaises(ValueError):
                build(rows, self.replay)
        stale = deepcopy(self.replay)
        stale['results'][0]['forecast'] += 1
        with self.assertRaisesRegex(ValueError, 'Replay mismatch'):
            build(self.rows, stale)


if __name__ == '__main__':
    unittest.main()
