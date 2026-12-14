# Limits and review gates

- The unobserved keep path cannot be scored directly. Selection into trades, coaching decisions and private information may bias estimates. Avoid causal certainty.
- Healthy projections are conditional. Even documented availability can hide limitations. Report sample attrition and availability sensitivity.
- Completed trades reveal selected accepted packages. Rejected offers, intentions and maximum bids are generally unavailable.
- Historic salaries, asset conditions, legality, coverage, redistribution and clean $0 execution remain unverified. Unknown legality blocks actionable recommendations.
- Metrics may overlap or contain later revisions. Reconstruct features as of the decision date. Reserve unseen tests and disclose prior exposure.
- Rare role changes and unfamiliar rotations weaken inference. Show extrapolation and uncertainty. Do not force recommendations.
- Future control can create salary burden. Do not assume re-signing, guaranteed improvement or a universal transition penalty.
- Reviewer scores for usefulness, targets, statistics, counterfactuals, validation and reproducibility were 19/20, 14/15, 14/20, 8/20, 14/15 and 3/10. Reassess after independent replication.

## Independent numerical replication, December 13, 2026 ET

The historical results reproduce from the saved panel. They do not establish that a trade caused a change. In particular, adding transactions reduced deadline error by **0.062** beyond the keep model. The larger 0.245 reduction against raw pre-deadline performance also includes regression and the original roster estimate.

| Historical comparison | Teams | Reference RMSE | Challenger RMSE | Change |
|---|---:|---:|---:|---:|
| Opening development, six-month ridge vs 65% of prior rating | 90 team-seasons | 4.213 | 3.979 | −0.234 |
| Opening 2025–26, same fixed comparison | 30 | 5.123 | 5.165 | +0.042 |
| Deadline, recorded moves vs raw pre-deadline net | 30 | 4.190 | 3.946 | −0.245 |
| Deadline, recorded moves vs unchanged rosters | 30 | 4.008 | 3.946 | −0.062 |

Errors are points per 100 estimated possessions, with changes calculated before rounding. The challenger lost the last one-season comparison. The simpler team baseline remains the reference. Only observed team outcomes can be scored. The no-trade roster estimate is one forecast assessed against that same observed season.

### Leakage and uncertainty review

- The independent opening fit uses games from earlier seasons only, dated before October 1 of the stated starting year. First-game IDs and clubs can be known later. They make this a reconstruction conditional on named players. The last season was previously inspected. No new candidate or prospective claim follows from checking its archived arithmetic.
- The deadline fit uses evidence through February 6, 2024 ET. February 7–8 transactions are interventions. Targets begin February 9. Among 547 players assigned to their last listed club, 54 were last listed before January 10 and 12 had zero minutes in that season before the cutoff. Listings include 16–22 players per club. Inactivity or absence does not establish a waiver or injury. A dated roster ledger is still needed.
- All 46 directed player transfers agree with the source assignments in this proxy. Both scenarios spread 240 minutes proportionally. Stale listings can dilute workloads, and the model does not estimate lineup chemistry. Unit tests and numerical agreement cannot certify a legal or realistic trade.
- Weekly game weights vary together for both paths. Player roles, workloads and availability stay fixed. All 234 of 1,693 opening player-season listings with no prior panel history have exactly zero impact in every refit. A narrow range can therefore reflect missing information. The ranges cannot measure all uncertainty or give a probability that the trade works.

### Reproduction

Run `/opt/anaconda3/bin/python audit.py` from the project root with the saved panel and archived outputs. The check took about 17 seconds under Python 3.13.9 with the versions in requirements.txt. A temporary directory isolates generated files. The development rebuild excludes 2025–26 game rows entirely. The last season uses only opening identifiers from the panel and existing forecast and score ledgers. No new final scoring command runs. This reproduces a saved panel with installed dependencies. A fresh acquisition and contemporaneous data vintages remain separate checks.

The independent calculation builds a signed minutes matrix, fits SciPy LSMR with explicit penalty rows, and checks prior ratings, player workloads, roster membership and forecast totals. Subtracting the two paired scoring equations gives a net objective with penalty 6 on player impacts and 3 on the net home shift. The direct seasonal model uses penalty 12 and a free intercept. The fitted team forecasts matched within 0.0001. The workflow also regenerated the development CSVs, replay, destinations, deadline sensitivity and four season exports in isolation.

Every snapshot uses 200 paired weekly refits. The deadline seed is 20240207 and each season seed is its October 1 date as YYYYMMDD. Comparing to four-decimal deadline CSV values initially exceeded a 0.0001 solver check. Splitting the errors showed a maximum difference of 0.00006821 against unrounded LSQR output and at most 0.00005 for storage rounding. The combined maximum was 0.00010895 or less. For 800 seasonal refits, the largest difference from the packed hundredth-point values was under 0.005004. No model specification changed.

The audit prints input and code SHA-256 values. These identify the audited run.

| Input or output | SHA-256 |
|---|---|
| boxes.parquet | `7b340d92d3ee619050d5b8c19f700d6519f607bf527b88647f6db85764f1199a` |
| boxes_manifest.csv | `f2bf6050d380f85ca047297fcd66193ffbc950dcc5ea03a91b830116251ec255` |
| trades.csv | `810f60d941c3ff188792749c1f2124c9a6872ab30ad25ac7524d5c1a98b630ae` |
| model.py, evaluate.py, replay.py, uncertainty.py and season_lab.py concatenated in order | `f62f3ac3fb7045fbba884cf24b4a3ee2d7ae6a197787468d53e154089448a9a2` |
| replay.json | `d950985cf4b872cd50bd63d024072189d2d45c74a2a25754568c1ed0d7025ebc` |
| season_lab.json | `63d28f81ff11c12d5d56ff8e9903202be61d19e0b49fb83c4a9e37d82ecd8c25` |

## Interpretation of v2

The 39 documented changes address known membership errors in one snapshot. The 525-player scenario can still miss signings, two-way players and names that failed to match. A team affiliation says nothing about health or eligibility. Players restored from earlier seasons can receive minutes even when they could not actually play. Use the availability control to test that assumption. The original and corrected results must stay labeled separately.

The search examines hundreds of alternatives. The best-looking one can reflect noise. For example, only one of 505 eligible single-player returns for Josh Hart cleared both zero minimums on February 7 under the adjusted assumptions. The Knicks and Lakers changes for Rui Hachimura were +0.03 and +0.07. Both refit ranges spanned zero. None passed the lower-bound screen. Neither the single result nor the empty stricter list establishes an acceptable offer. Unknown salaries, picks, competition and alternative deals matter.

See verification.md. Earlier errors did not reliably deliver 80% season coverage. The Utah-related omissions overlap, so two sign changes are not independent evidence. The 4,000 pre-period control scores were checked from their ledgers. Their assignments were not independently regenerated. Future claims require newly observed outcomes and precommitted input vintages.

## Interpreting the return search

Screening thousands of packages can select fragile gains. The refit ranges do not adjust for searching across offers. No pair in the [three worked cases](pairs.md) cleared zero at both lower endpoints. Only 86 of 525 adjusted players have [annual charges](charges.md). A cost limit changes which offers can be considered. The estimate excludes remaining cash, transaction adjustments and team payroll rules.

[Pregame reports](opening_audit.md) cover 53 of 90 development openers and postdate the October 1 basketball cutoff. [Shared game workload](continuity.md) cannot establish who played together on the floor. Neither study supplies an unseen forecast. The [next evaluation](prospective.md) needs contemporaneous roster captures and independent timestamp evidence.

## Player interpretation

A negative player rating and a negative trade projection answer different questions. Ratings depend on shared game minutes, game states and team results. Even the production adjustment cannot isolate on-court lineups or forecast how creation duties would change next to a new ball handler. The default roster also assigns minutes to fringe players. Bench and named substitutions are user hypotheses. See [the Cunningham and Burks comparison](context_check.md).
