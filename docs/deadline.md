# February 7–8, 2024 transaction replay

The [NBA season tracker](https://www.nba.com/news/2023-24-nba-trade-tracker) dates the Monte Morris and Tillman deals to February 7 and the Fontecchio trade to February 8. We follow its US calendar dates. These are day-level interventions following a February 7 pregame freeze. No intraday execution times were inferred. The page was revised March 13, 2024. This is a retrospective reconstruction, with no assumption that all terms were publicly known by tipoff.

## Reading data/trades.csv

The 19 deals comprise 17 deals moving 46 unique players across 20 teams, the OKC–DAL swap, and the [DEN–LAC Kamagate rights transaction](https://basketball.realgm.com/player/Ismael-Kamagate/Summary/132958) omitted from the season tracker. The [league history summary](https://www.nba.com/news/trade-deadline-deals-all-time-history) reports 42 players on February 8. The itemized tracker yields 41 signed players on February 8 plus five on February 7. We use the enumerated moves. Unsigned rights are separate assets.

* Each of 46 signed-player rows has a numeric ESPN ID. The remaining 28 rows group consideration sent in one direction within a deal. Filter for a nonblank pid before projecting minutes. A blank assets field on player rows means related compensation is reported separately.
* R1 and R2 denote rounds. Better means earlier selection. A protected range excludes those slots. Pick terms use the circumstances at the deadline. No eventual slot, draftee or exercise outcome enters the file. The 2024 R1 from Oklahoma City passes through Dallas to Washington. Process dallas-swap before gafford and count that asset once at the final destination.
* Net player movements run directly from the pre-deal team to the final receiving team. The [league history](https://www.nba.com/news/trade-deadline-deals-all-time-history) identifies Philadelphia as sending Marcus Morris Sr. and cash to San Antonio. The [Spurs release](https://www.nba.com/spurs/news/spurs-complete-three-team-deal-with-pacers-and-76ers) confirms the return. The [Nets release](https://www.nba.com/nets/news/brooklyn-nets-complete-three-team-trade-with-phoenix-and-memphis) identifies Memphis as the original source of two Phoenix picks. The [Hornets recap](https://www.nba.com/hornets/news/hornets-restructure-roster-with-mann-pair-of-europeans-and-charlotteans) resolves the Houston second and the Dallas protections.
* Row URLs give the principal source. The [transaction ledger](https://prosportstransactions.com/basketball/Search/SearchResults.php?BeginDate=&EndDate=&Player=&PlayerMovementChkBx=yes&Team=&start=41925&start=62550&submit=Search) supplements the Joseph pick pool and first-round protections. The [Dallas pick register](https://www.prosportstransactions.com/basketball/DraftTrades/Future/Mavericks.htm) reports the 2028 second-round fallback. [Detroit records](https://basketball.realgm.com/nba/teams/Detroit-Pistons/8/Transaction-History/2024) also list cash to Utah for Fontecchio, omitted pending corroboration from the [league report](https://www.nba.com/news/pistons-jazz-trade-fontecchio-knox). Cash amounts, exceptions, complete fallback conditions, salaries and legal feasibility remain unverified. This file cannot certify a transaction.

## Waivers after acquisition

These are separate events and should stay outside the initial trade simulation. Dates refer to reported waiver placement, not clearance. The list covers players moved in these deals through March 11. It excludes other roster cuts, signings and unrelated moves.

| 2024 date | Receiving team and player | Evidence |
|---|---|---|
| Feb 8 | SAC Robin Lopez, BKN Thaddeus Young, IND Cory Joseph, DET Danuel House Jr., TOR Spencer Dinwiddie | [Transaction log](https://www.prosportstransactions.com/basketball/Search/SearchResults.php?BeginDate=&Discipli=&EndDate=&ILChkBx=yes&InjuriesChkBx=yes&NBADLChkBx=yes&PersonalChkBx=yes&Player=&PlayerMovementChkBx=yes&Team=&start=144775) |
| Feb 9 | MEM Chimezie Metu, UTAH Kevin Knox II, BKN Jordan Goodwin, IND Furkan Korkmaz | [Transaction log](https://prosportstransactions.com/basketball/Search/SearchResults.php?BeginDate=&EndDate=&Player=&PlayerMovementChkBx=yes&Team=&start=41925&start=54425&start=62600&submit=Search) |
| Feb 10 | DET Ryan Arcidiacono | [Detroit ledger](https://basketball.realgm.com/nba/teams/Detroit-Pistons/8/Transaction-History/2024), [Feb 9 reporting](https://www.nba.com/knicks/player/1627853/ryan-arcidiacono) |
| Feb 29 | SA Marcus Morris Sr. | [Spurs](https://www.nba.com/spurs/news/spurs-waive-marcus-morris-sr) |
| Mar 1 | DET Shake Milton | [RealGM](https://basketball.realgm.com/player/Shake-Milton/Summary/73155), [Mar 2 in transaction log](https://www.prosportstransactions.com/basketball/Search/SearchResults.php?BeginDay=29&BeginMonth=1&BeginYear=2004&EndDay=19&EndMonth=2&EndYear=2004&Player=&PlayerMovementChkBx=yes&Team=&start=18350&start=33975&start=62675&submit=Search) |
| Mar 11 | UTAH Otto Porter Jr. | [Jazz player updates](https://www.nba.com/jazz/player/203490/otto-porter-jr) |

## Identity checks

Consulted December 14, 2026 UTC. Local ESPN crosswalk from ~/Documents/GitHub/nba-match-predictor/data/basketball_player_boxes.csv, SHA-256 96218058839dfd2fc02ad96af4045b97e406b89c4788a9c7b240cd74c7911be2. Public web records are mutable and were not archived. Redistribution rights are unverified. Python 3.9.6, deterministic checks, no seed or model fitting. Recheck from project root.

```sh
python3 - <<'PY'
import csv, os
p=os.path.expanduser('~/Documents/GitHub/nba-match-predictor/data/basketball_player_boxes.csv')
latest={r['player_id']:(r['name'],r['team_abbreviation'])
        for r in csv.DictReader(open(p)) if r['game_date']<'2024-02-07'}
rows=list(csv.DictReader(open('data/trades.csv')))
moves=[r for r in rows if r['pid']]
assert len(rows)==74 and len({r['deal'] for r in rows})==19
assert len(moves)==len({r['pid'] for r in moves})==46
assert all(latest[r['pid']]==(r['name'],r['src']) for r in moves)
assert all(r['src']!=r['dst'] and bool(r['pid'])!=bool(r['assets']) for r in rows)
assert sum(r['date']=='2024-02-07' for r in moves)==5
assert sum(r['date']=='2024-02-08' for r in moves)==41
PY
shasum -a 256 data/trades.csv
```

Verified CSV SHA-256 810f60d941c3ff188792749c1f2124c9a6872ab30ad25ac7524d5c1a98b630ae.
