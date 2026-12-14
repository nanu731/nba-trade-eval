"""Offline, synthetic rehearsal only. The historical study files are never opened."""
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pandas as pd

import prospective as p


def schedule(year):
    clubs = sorted(p.TEAMS)
    rows = []
    for i in range(82):
        day = (pd.Timestamp(year,10,10)+pd.Timedelta(days=i*2)).date().isoformat()
        for j in range(15):
            a,b = clubs[j],clubs[29-j]
            game = str(year*10000+i*15+j)
            rows.append([year,day,game,a,b,True,101,99,100.])
            rows.append([year,day,game,b,a,False,99,101,100.])
        clubs = clubs[:1]+clubs[2:]+clubs[1:2]
    return pd.DataFrame(rows, columns=p.GAME)


def fixtures(directory):
    players = pd.DataFrame([
        [team,i*10+j,f'Test {i}-{j}','?', '2027-09-30T12:00:00Z','https://example.invalid/roster']
        for i,team in enumerate(sorted(p.TEAMS)) for j in range(1,6)],
        columns=['team','pid','name','pos','captured_at','source_url'])
    players.to_csv(directory/'players.csv',index=False)
    for year,name in [(2024,'base'),(2026,'extension')]:
        df = schedule(year).merge(players[['team','pid']],on='team')
        df['minutes'] = 48.
        df[p.PLAYER[2:]] = 1
        df.to_parquet(directory/name,index=False)
    schedule(2027).to_parquet(directory/'outcomes',index=False)


class Prospective(unittest.TestCase):
    def test_write_once_seal_and_separate_scores(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            fixtures(d)
            with patch.object(p,'HISTORY',p.digest((d/'base').read_bytes())),patch.object(p,'now') as clock:
                clock.return_value = p.CUTOFF
                inputs = [d/'base',d/'extension',d/'players.csv',d/'forecast']
                pin = p.seal(*inputs)
                frozen = (d/'forecast').read_bytes()
                self.assertEqual(pin,p.digest(frozen))
                self.assertEqual(len(json.loads(frozen)['forecasts']),30)
                with self.assertRaises(FileExistsError):
                    p.publish_once(d/'forecast',{})
                clock.return_value = p.SCORE_FROM
                p.score(d/'forecast',pin,d/'outcomes',d/'report')
                self.assertEqual(frozen,(d/'forecast').read_bytes())
                rows = json.loads((d/'report').read_text())
                self.assertEqual(rows['forecast_sha256'],pin)
                expected = schedule(2027).groupby('team').score.mean()
                for team,record in rows['teams'].items():
                    self.assertAlmostEqual(record['actual'],2*(expected[team]-100))
                    self.assertAlmostEqual(record['regressed'],.65*record['actual'])
                self.assertEqual(len(rows['teams']),30)
                with self.assertRaises(FileExistsError):
                    p.score(d/'forecast',pin,d/'outcomes',d/'report')
                with self.assertRaisesRegex(ValueError,'digest'):
                    p.score(d/'forecast','0'*64,d/'missing',d/'no_report')
                self.assertFalse((d/'no_report').exists())

    def test_guards_before_input_access(self):
        with patch.object(p,'now') as clock:
            for clock.return_value in (p.CUTOFF-timedelta(seconds=1),p.END):
                with self.assertRaisesRegex(ValueError,'window'):
                    p.seal(None,None,None,None)
            clock.return_value = p.SCORE_FROM-timedelta(seconds=1)
            with self.assertRaisesRegex(ValueError,'sealed'):
                p.score(None,None,None,None)

    def test_manifest_window_and_id_collisions(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            fixtures(d)
            r = pd.read_csv(d/'players.csv')
            for column,value in [('pos','  '),('pid',r.pid.iloc[1]),('captured_at','2027-10-01T00:00:00Z'),
                                 ('captured_at','2027-09-29T23:59:59Z'),('team','OTHER')]:
                copy = r.copy()
                copy.loc[0,column] = value
                with self.assertRaises(ValueError):
                    p.roster(copy.to_csv(index=False).encode())

    def test_malformed_extension(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            fixtures(d)
            df = pd.read_parquet(d/'extension')
            for column,value in [('minutes',47.), ('pid',df.pid.iloc[1]), ('season',2027)]:
                bad = df.copy()
                bad.loc[0,column] = value
                with self.assertRaises(ValueError):
                    p.panel(bad.to_parquet(index=False),2026,training=True)

    def test_malformed_schedule(self):
        original = schedule(2027)
        for column,value in [('season',2028),('date','2028-11-01'),('score',95),('poss',0),
                             ('home',False),('opp','BAD')]:
            df = original.copy()
            df.loc[0,column] = value
            with self.assertRaises(ValueError):
                p.panel(df.to_parquet(index=False),2027,training=False)
        with self.assertRaises(ValueError):
            p.panel(original.iloc[1:].to_parquet(index=False),2027,training=False)

    def test_reject_changed_panel_before_other_files(self):
        with patch.object(p,'now',return_value=p.CUTOFF):
            with self.assertRaisesRegex(ValueError,'Historical panel changed'):
                p.seal(Path(__file__),None,None,None)


    def test_duplicate_day_spelling(self):
        rows = schedule(2027)
        rows.loc[:29,'date'] = '2027-10-02'
        rows.loc[30:59,'date'] = '2027-10-2'
        with self.assertRaisesRegex(ValueError,'YYYY-MM-DD'):
            p.panel(rows.to_parquet(index=False),2027,training=False)

    def test_deadline_and_unknown_players(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            fixtures(d)
            players = pd.read_csv(d/'players.csv')
            players.pid += 1000
            players.to_csv(d/'players.csv',index=False)
            args = [d/'base',d/'extension',d/'players.csv',d/'forecast']
            with patch.object(p,'HISTORY',p.digest((d/'base').read_bytes())),patch.object(p,'now') as clock:
                clock.side_effect = [p.CUTOFF, p.END]
                with self.assertRaisesRegex(ValueError,'missed'):
                    p.seal(*args)
                self.assertFalse((d/'forecast').exists())
                clock.side_effect = [p.CUTOFF,p.END-timedelta(microseconds=1),p.SCORE_FROM]
                pin = p.seal(*args)
                forecasts = json.loads((d/'forecast').read_text())['forecasts']
                self.assertTrue(all(r['ridge_0.5']==0 for r in forecasts.values()))
                rows = schedule(2027)
                rows.loc[:29,'date'] = '2027-10-01'
                rows.to_parquet(d/'outcomes',index=False)
                with self.assertRaisesRegex(ValueError,'preceded'):
                    p.score(d/'forecast',pin,d/'outcomes',d/'score')
                self.assertFalse((d/'score').exists())
