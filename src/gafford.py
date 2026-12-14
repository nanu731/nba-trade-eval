"""February 8, 2024 Dallas–Washington cap scenarios. No outcome data required."""
import csv
import hashlib
import json
from pathlib import Path
import unittest

DATA = Path(__file__).resolve().parent / 'data'
DATE = '2024-02-08'
SOURCES = {
    'nba': 'https://www.nba.com/news/2023-24-nba-trade-tracker',
    'wizards': 'https://www.nba.com/wizards/news/wizards-acquire-holmes-2024-first-round-pick',
    'thunder': 'https://www.nba.com/thunder/news/pick-swap-240208',
    'picks': 'https://www.salaryswish.com/trades/mavericks',
    'gafford': 'https://www.salaryswish.com/players/daniel-gafford',
    'holmes': 'https://www.salaryswish.com/players/richaun-holmes',
    'extension': 'https://www.nba.com/news/wizards-give-daniel-gafford-3-year-40-2m-extension-through-2026',
    'option': 'https://www.nba.com/news/nba-offseason-2021-august-2-roundup',
    'prior_bonus': 'https://hoopswire.com/mavs-can-utilize-mle-after-blazers-match-offer-for-matisse-thybulle/',
}
# Only the contracts signed in 2021 enter the reconstructed February terms.
GAFFORD = (12_402_000, 13_394_160, 14_386_320)
HOLMES = (12_046_020, 12_876_780)
FIRST = '2024 R1 second worst of conveying LAC/OKC/HOU (protected 1-4)/UTAH (protected 1-10)'
SWAP = '2028 R1 swap option for OKC with DAL'
PICK_ID = '2024-R1-second-worst-LAC-OKC-HOU-UTAH'


def verify_ledger(rows):
    expected = [
        ('dallas-swap','OKC','DAL','','',FIRST),
        ('dallas-swap','DAL','OKC','','',SWAP),
        ('gafford','WSH','DAL','4278049','Daniel Gafford',''),
        ('gafford','DAL','WSH','2993370','Richaun Holmes',''),
        ('gafford','DAL','WSH','','',FIRST+' via OKC'),
    ]
    keys = ('deal','src','dst','pid','name','assets')
    actual = [tuple(r[k] for k in keys) for r in rows if r['date']==DATE]
    if len(actual) != len(rows) or sorted(actual) != sorted(expected):
        raise ValueError('Recheck the linked trade ledger before applying this contract case')


def charges(keep, trade):
    return dict(keep_usd=keep, trade_usd=trade, change_usd=trade-keep)


def year(season, holmes, gafford_usd, holmes_usd):
    return dict(season=season, holmes=holmes, gafford_usd=gafford_usd, holmes_usd=holmes_usd,
                DAL=charges(holmes_usd, gafford_usd), WSH=charges(gafford_usd, holmes_usd))


def ledger():
    with (DATA/'trades.csv').open(encoding='utf-8', newline='') as f:
        return [row for row in csv.DictReader(f) if row['deal'] in ('dallas-swap','gafford')]


def build():
    rows = ledger()
    verify_ledger(rows)
    inputs = dict(sources=SOURCES, gafford=GAFFORD, holmes=HOLMES, ledger=rows)
    raw = json.dumps(inputs, sort_keys=True, separators=(',',':')).encode()
    years = [year('2023–24','guaranteed',GAFFORD[0],HOLMES[0]),
             year('2024–25','exercise',GAFFORD[1],HOLMES[1]),
             year('2024–25','decline',GAFFORD[1],0),
             year('2025–26','expired',GAFFORD[2],0)]
    picks = [
        dict(src='DAL',dst='OKC',terms=SWAP,asset_id='2028-DAL-OKC-swap',via=None),
        dict(src='OKC',dst='WSH',terms=FIRST,asset_id=PICK_ID,via='DAL'),
    ]
    future = {}
    for row in years[1:3]:
        future[row['holmes']] = {
            club:charges(row[club]['keep_usd'] + years[-1][club]['keep_usd'],
                         row[club]['trade_usd'] + years[-1][club]['trade_usd'])
            for club in ('DAL','WSH')}
    return dict(deal='gafford', date=DATE, legality='unknown', years=years, picks=picks,
                future=future, sources=SOURCES, inputs_sha256=hashlib.sha256(raw).hexdigest(),
                reviewed_utc='2026-12-14T01:09:30Z', historical_vintage=None,
                redistribution='unverified', pick_value_usd=None, team_payroll_usd=None,
                note='Gafford was guaranteed through 2025–26. Holmes held the 2024–25 player option. '
                     'Read one option row at a time. Only these contracts count, with no new deals, cap holds, tax or pick costs.')


class Tests(unittest.TestCase):
    def test_contracts(self):
        rows = build()['years']
        self.assertEqual([r['DAL']['change_usd'] for r in rows],
                         [355980,517380,13394160,14386320])
        self.assertEqual(sum(r['gafford_usd'] for r in rows if r['holmes'] != 'decline'),40182480)
        for r in rows:
            self.assertEqual(r['DAL']['change_usd'], -r['WSH']['change_usd'])
            self.assertEqual(r['WSH']['trade_usd'], r['DAL']['keep_usd'])
            self.assertEqual(r['WSH']['keep_usd'], r['DAL']['trade_usd'])

    def test_option_is_exclusive(self):
        cases = build()['future']
        self.assertEqual(cases['exercise']['DAL']['change_usd'], 14903700)
        self.assertEqual(cases['decline']['DAL']['change_usd'], 27780480)
        self.assertEqual(cases['decline']['WSH']['change_usd'], -27780480)
        self.assertEqual(cases['exercise']['WSH']['trade_usd'], 12876780)

    def test_asset_path(self):
        case = build()
        self.assertEqual(case['legality'],'unknown')
        self.assertIsNone(case['pick_value_usd'])
        self.assertEqual(len(set(row['asset_id'] for row in case['picks'])),2)
        pick, = [p for p in case['picks'] if p['asset_id']==PICK_ID]
        self.assertEqual((pick['src'],pick['via'],pick['dst']),('OKC','DAL','WSH'))

    def test_stale_terms_fail(self):
        rows = ledger()
        for altered in (rows[:-1], rows+rows[:1], [dict(r,date='2024-02-09') for r in rows],
                        [dict(r,assets='') for r in rows]):
            with self.assertRaises(ValueError):
                verify_ledger(altered)


if __name__ == '__main__':
    case = build()
    (DATA/'gafford.json').write_text(json.dumps(case, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    print('Verified linked ledger and exported cap scenarios',case['inputs_sha256'])
