# Who is missing from the opening rosters?

The first-game boxes omitted **93 plausible assignments across 46 team openers** in 2023 and 2024. These represent 86 distinct players. Each had prior NBA minutes in the panel and appeared by name on a pregame team report. One additional match conflicts with a dated waiver. Only 53 of 90 development openers have a usable team report. The 37 uncovered openers remain unknown.

| Season start | First-game IDs | Teams covered | Report names | Already listed | No unique prior minutes match | Conflict | Candidates | Teams with candidates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 424 | 0/30 | — | — | — | — | — | — |
| 2023 | 427 | 26/30 | 68 | 12 | 11 | 1 | 44 | 23 |
| 2024 | 427 | 27/30 | 73 | 14 | 10 | 0 | 49 | 23 |

The audit changes no archived forecasts, refits or scores. Reports came after the October 1 model cutoff. They can support a retrospective check conditional on each club’s opener. They cannot establish what an October 1 forecast would have known. A team report can retain a departed player, omit a signed player or include a player with no previous panel history. No roster counts imply legal capacity or availability.

## Match each team to its own opener

Use the first regular-season game per club, including the opponent's second game where applicable. Opening boxes supply only identities, clubs and scheduling fields. For each year, recover the last positive-minute row from earlier seasons before October 1. Exclude all players listed for any club in that year's first boxes, even with zero minutes. Do not inspect subsequent games to resolve an identity.

| Eastern game date | Teams opening | Reports with names | Candidates | Uncovered clubs |
|---|---:|---:|---:|---|
| October 18–20, 2022 | 4, 24, 2 | 0 | — | Entire season absent from the extract |
| October 24, 2023 | 4 | 4 | 6 | None |
| October 25, 2023 | 24 | 21 | 36 | BOS, NY, UTAH |
| October 26, 2023 | 2 | 1 | 2 | MIL |
| October 22, 2024 | 4 | 3 | 6 | MIN |
| October 23, 2024 | 20 | 18 | 33 | ORL, GS |
| October 24, 2024 | 6 | 6 | 10 | None |

Match ESPN game ID and team using the code mapping in [healthy.py](../src/healthy.py). Reconcile the forecast game date, reported game date and scheduled start in Eastern time against each opening date. Check that the Eastern report clock agrees with UTC. Require a single report instant per team-game within the 24 hours ending two hours before scheduled tip. The 94 retained records were timestamped 2 or 2½ hours before tip. Missing reports are never carried forward.

Use the shared full-name normalization for first and last name order, accents, punctuation, suffixes and the established Herb/Herbert Jones and Cam/Cameron Johnson aliases. No candidate required those two nickname aliases. Reject conflicting normalized identities, including matches to another club's opener. Keep Jaylin Williams distinct from Jalen Williams. No fuzzy matches or later playing records enter the joins. A missing archive person ID never supplies an ESPN ID.

## Investigate conflicting evidence

[Charlotte announced Edmond Sumner's waiver on October 24, 2023](https://www.nba.com/hornets/news/charlotte-hornets-sign-ish-smith-2). His name still appeared in the team's October 25 report. Preserve that row with `review=conflict` and exclude it from every candidate count.

Seven matches lacked an archive person ID, including Sumner. The [2023 NBA release](https://pr.nba.com/2023-24-nba-international-players/) independently lists Ricky Rubio with Cleveland, Christian Koloko with Toronto and Steven Adams with Memphis. The [2024 NBA release](https://pr.nba.com/nba-rosters-feature-record-tying-125-international-players-from-record-tying-43-countries-across-six-continents/) lists Bojan Bogdanović with Brooklyn. Atlanta announced [Cody Zeller's acquisition](https://www.nba.com/hawks/news/hawks-acquire-dyson-daniels-e-j-liddell-larry-nance-jr-cody-zeller-and-2-future-first-round-draft-picks) and [Seth Lundy's two-way deal](https://www.nba.com/hawks/news/hawks-sign-seth-lundy-to-two-way-contract) in July 2024. These checks support the six remaining name matches. The full set has no independent transaction census.

## Data and verification

[opening_audit.csv](../data/opening_audit.csv) has one row per omitted prior player and season, including the excluded conflict. `season` is the starting year. `team`, `game` and `date` identify the ESPN club, game ID and Eastern opener date. `pid`, `name` and `prior_date` identify the prior ESPN player and most recent positive-minute game. `report_at_utc` and `scheduled_tipoff_utc` document the timing check. Only `review=candidate` is eligible for a separate sensitivity exercise. The script selects no medical or status fields and never writes raw archive rows.

Run from the repository root. The first command checks identities, dates, timing, exclusions and counts against the portable panel. The second independently recreates the CSV from the checksum-locked local extract described in [SOURCES.md](SOURCES.md) and compares every field. Supply the extract path as the shell variable `HISTORY`. Add `--write-to` with a new path to generate a separate copy.

```sh
python src/opening_audit.py
python src/opening_audit.py --history "$HISTORY"
```

The optional archive check reads only the date-ordered prefix ending October 24, 2024 after verifying the file digest. SportsDataverse labels the [2023 opening archive](https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nba_stats_injury_report/injury_report_2024.rds) and [2024 opening archive](https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nba_stats_injury_report/injury_report_2025.rds) by ending year. Historical publication timing, later revisions and redistribution rights remain unverified. Keep the source archive private.

December 13, 2026 ET · Python 3.13.9, pandas 2.3.3. Deterministic, no seed. Portable checks passed in an isolated build directory. Archive reconstruction matched every row. Deliberate changes to ID, name, team, game, prior date, report time and conflict disposition each failed validation. The timing test accepted both endpoints and rejected timestamps one second beyond each limit.

| Input or output | SHA-256 |
|---|---|
| Box panel | `7b340d92d3ee619050d5b8c19f700d6519f607bf527b88647f6db85764f1199a` |
| Local report extract | `40445236386ac855d3f47d8692bfdaaaef4211550c2d059fc7983e5af834a648` |
| Derived opening CSV | `ef90fcb85ec1008b7014413536da4d9fcd3b764ac178cfc37b29091e18c825a7` |
