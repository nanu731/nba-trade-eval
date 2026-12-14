# Dallas and Washington · February 8, 2024

Dallas added **$355,980** to its 2023–24 annual charges for the two exchanged contracts. The larger commitment came in later seasons. At the deadline Daniel Gafford had $27,780,480 guaranteed for the following two years. Richaun Holmes controlled a $12,876,780 option for the first of those years. Washington exchanged a longer obligation for a shorter one and a draft asset.

## What each club exchanged

The [Thunder release](https://www.nba.com/thunder/news/pick-swap-240208) at 2:07 p.m. Central on February 8 confirms Oklahoma City sent Dallas a 2024 first-rounder in exchange for a 2028 swap right. The [Wizards release](https://www.nba.com/wizards/news/wizards-acquire-holmes-2024-first-round-pick) at 8 p.m. Eastern that day confirms Washington received Holmes and a 2024 first for Gafford. The [NBA transaction tracker](https://www.nba.com/news/2023-24-nba-trade-tracker) connects the two legs. Those times describe announcements. Actual execution times remain unknown.

- Dallas obtained Gafford and sent Holmes to Washington. Oklahoma City gained the right to swap first-rounders with Dallas in 2028.
- The 2024 pick passed through Dallas to Washington. The [Dallas trade ledger](https://www.salaryswish.com/trades/mavericks) identifies the second-latest of the firsts that could convey from the Clippers, Oklahoma City, Houston and Utah. Houston retained its pick at slots 1–4 and Utah at 1–10 under the reported terms. Those ranges describe the conditions. No lottery results enter this analysis.
- The ledger records three pick transfers but only two distinct rights. Absent the first leg, Dallas would need another asset to deliver this package. After only the first leg, Dallas would hold the 2024 right and owe the swap, with neither player moved. No player salary changes in that intermediate state.

## Contract comparison

These figures use the contracts in place at the deadline. The [NBA's October 19, 2021 report](https://www.nba.com/news/wizards-give-daniel-gafford-3-year-40-2m-extension-through-2026) places Gafford under contract through 2025–26. The [2021 extension schedule](https://www.salaryswish.com/players/daniel-gafford) lists $40,182,480 fully guaranteed. The [NBA's 2021 free-agency roundup, updated September 21, 2022](https://www.nba.com/news/nba-offseason-2021-august-2-roundup) identifies Holmes' player option. Use the [August 6, 2021 Sacramento contract](https://www.salaryswish.com/players/richaun-holmes) for the original annual amounts. The [July 7, 2023 report on Holmes' previous move](https://hoopswire.com/mavs-can-utilize-mle-after-blazers-match-offer-for-matisse-thybulle/) describes a bonus waiver on the Kings–Mavericks trade. We use the February ledger's stated cap charges without adding a separate bonus estimate.

| Season | Holmes status | Dallas keeps Holmes | Dallas gets Gafford | Dallas change | Washington change |
|---|---|---:|---:|---:|---:|
| 2023–24 | Guaranteed | $12,046,020 | $12,402,000 | +$355,980 | −$355,980 |
| 2024–25 | Exercises | $12,876,780 | $13,394,160 | +$517,380 | −$517,380 |
| 2024–25 | Declines | $0 | $13,394,160 | +$13,394,160 | −$13,394,160 |
| 2025–26 | Expired | $0 | $14,386,320 | +$14,386,320 | −$14,386,320 |

Read one 2024–25 row per scenario. Washington's keep charge equals Gafford's figure, and its trade charge equals Holmes' figure. Each branch assumes Holmes makes the same decision on either team. Across the two future seasons, Dallas adds **$14,903,700** if he exercises or **$27,780,480** if he declines. Washington sheds the corresponding scheduled charges. These sums exclude 2023–24 and apply no discount or option probability. Both original schedules end by summer 2026. Later extensions and actual option outcomes remain excluded.

## Boundaries

Annual contract charges differ from remaining cash payments. Zero denotes no scheduled salary under the original contract after expiry or decline. The calculations omit cap holds, replacement contracts, rookie charges, taxes, other moves, subsequent agreements, pick valuations and future performance. This accepted package cannot reveal either club's maximum bid. Independent feasibility remains **unknown** without transaction-time team payrolls, matching and exception records, apron and roster checks, and outstanding pick constraints. No recommendation follows.

The transaction is a retrospective intervention after the February 7 pregame evidence cutoff. Its financial terms are for display only. Neither historical publication times for the evolving salary ledgers nor redistribution rights have been verified. URLs were checked December 13, 2026 Eastern. The JSON review timestamp is in UTC. The source pages were not archived.

## Reproduction

From the project root, run `python3 gafford.py` then `python3 -m unittest gafford`. The generator checks the five relevant ledger rows, exports both teams' annual keep and trade charges in integer dollars, and retains the single routed pick as one asset. Four tests cover arithmetic, option exclusivity, pick ownership and rejection of altered source rows. Python 3.9.6 and 3.13.9, standard library only. No seed, training or forecast error change.

| SHA-256 input or output | Digest |
|---|---|
| data/trades.csv | `810f60d941c3ff188792749c1f2124c9a6872ab30ad25ac7524d5c1a98b630ae` |
| Normalized contract amounts, source URLs and selected ledger rows | `3d97739d561494ab20b86543bd865cd69a404c603d9b447089fd8a647cc9b684` |
| gafford.py | `1df0a9a5a82291dccf1bf66b584da06431d875e5ebe9263424f2a61632d67f29` |
| data/gafford.json | `b45cd511285562d7f8d3261fc1613f907a5767e8d7380fec8c03481905707e3e` |
