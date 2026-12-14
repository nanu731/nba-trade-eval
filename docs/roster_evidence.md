# February 7, 2024 roster evidence

The box-score proxy gave **251.17 of 7,200 projected minutes** across the league to 32 players on clubs they had already left. To test the effect of those assignments, remove 29 players and move three to their documented club before applying February 7–8 transactions. The result contains 518 player IDs. The original 547-player replay remains the frozen reference.

This is a retrospective sensitivity check. We inspected named players and transaction records, including recent zero-minute listings, without examining later game results. It is not a complete census of every contract. All 46 players moved at the deadline still belong to their expected source clubs. The scenario changes whose minutes get projected. It does not change any player's historical evidence, assume a physical recovery date or establish a legal transaction.

## Why a recency cutoff fails

Of the 54 players last listed before January 10, 21 had a documented departure. Another 11 departures involved a listing on January 10 or later. Dropping everyone older than a fixed threshold would miss those 11 and discard 33 others without supporting evidence. No removal relies on age of listing, injury, playing time, or absence alone.

Nine players have 21 box listings after the recorded departure day. Every one shows zero normalized minutes and no shooting, free throw, rebound, assist, turnover, steal or block activity. None has the explicit ESPN DNP flag. These are conflicting listing records, not evidence of nine new contracts.

The Knicks illustrate this. February 3 boxes included DaQuan Jeffries, Dmytro Skapintsev and Jaylen Martin with no activity. The [Knicks transaction log](https://www.knicksonline.com/trades/all) agrees with their individual records.

| Player | Evidence available to reconstruct membership |
|---|---|
| DaQuan Jeffries | [December 30 waiver](https://basketball.realgm.com/player/DaQuan-Jeffries/Timeline/89155). His [next Knicks contract](https://gleague.nba.com/news/knicks-sign-daquan-jeffries-to-10-day-contract-2) was on February 22. |
| Dmytro Skapintsev | [Two-way deal ended January 1](https://basketball.realgm.com/player/Dmytro-Skapintsev/Timeline/75813). The [team log](https://basketball.realgm.com/nba/teams/New-York-Knicks/20/Transaction-History/2024) records the same change. |
| Jaylen Martin | [Two-way deal ended December 22](https://basketball.realgm.com/player/Jaylen-Martin/Summary/176091). His [February 21 call-up](https://gleague.nba.com/news/brookly-nets-sign-jaylen-martin-to-two-way-contract) from Westchester was to Brooklyn. |

In contrast, [Taj Gibson signed January 30](https://www.nba.com/knicks/news/knicks-sign-taj-gibson-to-10-day-contract) and remains in the February 7 roster despite a prior waiver. The same distinction protects other players who were still under contract but had long absences.

## Check the receiving club

| Player | Event before the cutoff | Retrospective ownership check |
|---|---|---|
| Theo Maledon | [Phoenix claimed him from Charlotte on December 17](https://www.nba.com/hornets/player/1630177/theo-maledon). | [Phoenix contract ended March 4](https://basketball.realgm.com/player/Theo-Maledon/Timeline/105847). |
| Kyle Lowry | [Miami traded him to Charlotte on January 23](https://www.nba.com/heat/news/heat-acquire-terry-rozier). | [Charlotte waived him February 11](https://basketball.realgm.com/player/Kyle-Lowry/Timeline/78). |
| Victor Oladipo | [Memphis acquired him from Houston on February 1](https://www.nba.com/grizzlies/news/memphis-grizzlies-complete-trade-with-houston-rockets). | [Memphis waived him February 8](https://www.nba.com/grizzlies/news/grizzlies-complete-three-team-trade-with-suns-and-nets). |

Only the pre-cutoff moves enter the CSV. The later records above cross-check the histories. They do not shorten projected minutes or create a waiver forecast. Membership is distinct from whether anyone actually dressed, played, or was likely to stay.

## Players missing from every current-season box

A second check adds seven players to the 518 remaining IDs. All seven recorded positive minutes in 2022–23, but none had even a zero-minute listing in 2023–24 before February 7. The combined roster has **525 IDs**, from 16 to 21 per club. Memphis has the most. These counts include two-way and temporary contracts and do not establish legal capacity. Use prior player histories to estimate these players and regenerate paired draws before comparing forecasts.

| Player | Club | Last prior game with minutes | Evidence for membership |
|---|---|---|---|
| Vlatko Cancar | DEN | 2023-04-09 | [February 4 league report](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2024-02-04_04PM.pdf#page=6) |
| Steven Adams | HOU | 2023-01-22 | [February 1 trade announcement](https://www.nba.com/rockets/news/rockets-complete-trade-with-memphis) |
| Brandon Clarke | MEM | 2023-03-03 | [February 5 league report for February 6](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2024-02-05_06PM.pdf#page=5) |
| Duane Washington Jr. | NY | 2023-01-26 | [January 3 two-way signing](https://www.nba.com/knicks/news/knicks-sign-duane-washington-jr-to-two-way-contract-2) and [contract history](https://basketball.realgm.com/player/Duane-Washington-Jr/Timeline/129708) |
| Damion Lee | PHX | 2023-04-09 | [February 6 league report](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2024-02-06_01PM.pdf#page=5) |
| David Duke Jr. | SA | 2023-04-09 | [December 15 two-way signing](https://gleague.nba.com/news/spurs-sign-david-duke-jr-to-two-way-contract) |
| Jason Preston | UTAH | 2023-04-08 | [January 10 two-way signing](https://gleague.nba.com/news/utah-jazz-sign-jason-preston-to-two-way-contract) |

To find candidates, select the 263 IDs with positive minutes in prior seasons and no 2023–24 box listing through February 6. Compare their names using `healthy.normalize` against the local report archive at `healthy.HISTORY`. Restrict game dates to October 24 through February 6 and publication timestamps to before 2024-02-07 05:00 UTC. Use only name, team, report time and game date. Eleven names matched. The latest team codes agreed with all seven additions after applying `healthy.TEAMS`. The other four matches (Edmond Sumner, Nathan Knight, Ricky Rubio and Christian Koloko) lacked support for continued membership at the cutoff. Lonzo Ball already had a November 22 Chicago listing under ID 4066421. He stays in the original pool.

`data/roster_additions.csv` records ESPN ID, prior box name, team code, evidence date, source URL and note. The date identifies the cited publication, which can be later than the transaction itself. The file SHA-256 is `28bfb5223785682684aa33d1912f8443226ab820cd02a335526f2d0e507cafed`. The seven IDs are unique, match prior names exactly and have no overlap with the 547 original IDs. The report screen can miss name variants and players with no prior NBA minutes. Club attribution says nothing about availability. In particular, Houston's announcement supports Adams's assigned club without predicting when he could play.

## Coverage limits

Dates are at day precision. A waiver denotes placement or team announcement, not clearance. An expiration uses the first recorded free-agent date following the temporary contract. Dallas lists December 27 in its [postseason guide](https://cdn.nba.com/teams/legacy/www.mavs.com/wp-content/uploads/2024/04/2024-Dallas-Mavericks-Postseason-Guide.pdf#page=8) for Dexter Dennis and [RealGM](https://basketball.realgm.com/nba/teams/Dallas-Mavericks/6/Transaction-History/2024) uses December 28. The latter is recorded. For John Butler Jr. and Josh Christopher, team announcements on December 8 and January 9 are one day after the corresponding [Washington](https://basketball.realgm.com/player/John-Butler/Summary/143344) and [Utah](https://basketball.realgm.com/nba/teams/Utah-Jazz/29/Transaction-History/2024) entries. The team announcement dates are used. None of those differences straddles the forecast cutoff.

## Data and checks

Each row of `data/roster_evidence.csv` has the integer ESPN pid, name, team and last listing date. The date field records the event. The event field distinguishes 22 waivers, seven expirations, one claim and two trades. A nonblank dst is a receiving team. A blank dst removes that assignment from this sensitivity only. Each row cites a source URL and a short note. The transaction evidence was reviewed December 13, 2026 ET using public web records and indexed extracts. URLs may change. No archived page hashes, guaranteed historical publication times or redistribution rights are claimed.

Run these commands from the project root after the frozen replay.

```sh
/opt/anaconda3/bin/python roster_evidence.py
/opt/anaconda3/bin/python -m unittest test_roster_evidence
```

Python 3.13.9 and pandas 2.3.3. The run is deterministic with no seed. The validator reads 2023–24 regular-season listings strictly before February 7 ET, the frozen roster and only the transfer IDs and source clubs for the deadline cross-check. It rejects contradictory later activity before the cutoff, late evidence, duplicate dispositions, identity mistakes, invalid transfers and missing sources. Five tests pass. No score comparison or model selection enters this roster validation. The script prints SHA-256 values for its inputs and code. The normalized evidence SHA-256 is `fe10b3a6ddb8c38908314605d12bdcce41522c0474181c117ac15a8003a2039a`.
