# How informative were the 2024 player moves?

## Design recorded before running the controls

The original result is already known. At the 2024 deadline, using recorded transfers lowered forecast RMSE by about 0.062 relative to keeping the pre-deadline roster. This exploratory diagnostic asks whether alternative transfers also reduce error against the **same observed outcomes**. There is no new model selection. The only seasons permitted here start in 2021, 2022 or 2023.

Fit the original deadline model using only games before each cutoff. Assign players to their most recent listed club in that regular season. Retain the original 65% prior net and 35% centered roster projection. Each simulated move adds the full change in rotation strength. Require identity swaps of the same profile to have no effect in unit tests. Preserve every player, 240 minutes per team and the 48-minute individual cap. Compare the forecast with the unchanged-roster estimate against each team's observed net per 100 estimated possessions. The primary comparison is RMSE across 30 teams, with MAE, bias and paired mean squared error changes as diagnostics. A negative change favors adding the moves.

1. **Recorded routes, similar workloads.** Treat the February 7–8 interventions as given. Rank each original roster by projected minutes and then player ID. Split this order into three tiers of roughly equal size. For each origin and tier, draw outgoing players without replacement from that tier, keeping the actual number and direction of all 46 transfer slots. A draw can retain a real transfer. The controls condition on participating teams, package structure and coarse workloads. Within each tier the players can still differ in quality, role, contract and availability.
2. **Recorded movers, different destinations.** Keep all 46 identities and exactly the same outgoing and incoming counts for each team. Shuffle destination labels until nobody returns to his original club. This can change counterparties, split deals and leave some real destinations intact. The control measures sensitivity to the assignment of incoming players, conditional on who left. It cannot preserve the trade negotiations.
3. **Sham dates.** On December 6, 2023 and January 3, 2024, make ten random one-for-one swaps by pairing the first 20 teams in a random permutation of the league and choosing one random listed player from each team. Use no later trade, roster or outcome information for these simulations. Skip the cutoff and following day. Score the next 26 calendar days, ending January 2 and January 30 respectively. These windows do not overlap. Repeat this simple control at the real cutoff, February 7, 2024, scoring February 9 through April 14 like the original replay. The number of teams, roster turnover, opponents and forecast horizons can affect the distribution. Do not pool these dates.
4. **Influence.** At the real deadline omit all teams involved in one player deal at a time from the error calculation. Keep every original forecast, outcome and remaining team fixed. Also report the result separately for the 20 clubs that exchanged signed players. Omission groups overlap, so the range is a sensitivity check only.

For each control draw 2,000 full-league scenarios using NumPy PCG64. Assign seeds 20231206, 20240103 and 20240207 to random pairs, 20240208 to workload tiers and 20240209 to destinations. Report the middle 90% of RMSE changes, the proportion improving on unchanged rosters, and for February the proportion matching or beating the known recorded result. These proportions describe the chosen simulations. They are neither probabilities of a trade working nor significance tests. Real transactions are selected using substantial private information. The intervention groups are not exchangeable with randomly generated groups. No sham deal is a proposal or an assertion of legal feasibility.

## Findings

**The measured improvement depends on which teams count.** The 30-team forecast with recorded player moves had RMSE 3.946 versus 4.008 for keeping the rosters unchanged, a reduction of 0.062 per 100 possessions. Mean absolute error fell by 0.012 and mean squared error by 0.495. For the 20 teams involved, RMSE fell by 0.096. The comparison cannot isolate other factors such as injuries or changes in team strategy.

Excluding each deal’s participants in turn produced changes from −0.110 to +0.048. Two of the 17 exclusions reversed the sign. Leaving out Detroit and Utah produced +0.048. Leaving out Toronto and Utah produced +0.043. Both groups contain Utah. These exclusions change who contributes to the error calculation. They do not undo any transaction or identify the value of a particular player.

| Cutoff and control | Games | Median RMSE change | Middle 90% of changes | Improved on keep | Matched or beat recorded |
|---|---:|---:|---:|---:|---:|
| Dec 6 · ten random swaps | 186 | +0.082 | −0.111 to +0.319 | 495 | — |
| Jan 3 · ten random swaps | 193 | +0.004 | −0.211 to +0.222 | 966 | — |
| Feb 7 · ten random swaps | 461 | +0.081 | −0.129 to +0.325 | 537 | 264 |
| Feb 7 · recorded routes, similar workloads | 461 | +0.259 | +0.020 to +0.516 | 77 | 23 |
| Feb 7 · recorded movers, shuffled destinations | 461 | +0.118 | −0.078 to +0.328 | 326 | 137 |

Each row includes 2,000 draws. A scenario that never happened sometimes tracks observed results better. Almost half the arbitrary January swaps did so relative to unchanged rosters. In February the recorded moves beat most simulations, with the strongest distinction against the workload-tier control. That control can replace a traded player with a franchise centerpiece who plays similar minutes. This makes it an imperfect comparison. Real general managers choose which players to trade, what to ask for and whether to compete immediately. The results do not support a causal claim or promoting any model. Keep the original forecasts unchanged. A stronger evaluation needs multiple independent deadlines with reliable, dated rosters and comparable predictive baselines.

## Reproduction

From the project root after replay.py, run the following.

```sh
/opt/anaconda3/bin/python -m unittest placebo
/opt/anaconda3/bin/python placebo.py
```

The input panel is filtered to starting years 2021–2023 at read time. The checksum of those rows serialized as CSV with no index is `ee010af6965a97a4bcb8c863d07580eed3e9cfdd2f82d6f219981bc967f080ef`. The original protocol above, up to the blank line preceding Findings, has SHA-256 `9168bd775a365248d4af8420d6a40bc13931fe0777bde7e27060c8d9f7edd3ba`. The procedure fits the original model in each window and computes all draws before constructing that window’s target. It then checks every recorded team forecast and rating against results/deadline.csv. It does not read the opening-season results.

The output in results/placebo_summary.json includes seeds, cutoffs, training end dates, input and code SHA-256 values, dependencies and output checksums. The study used Python 3.13.9 and the versions in requirements.txt. Each row of results/placebo_draws.csv is a whole-league draw. The bias column is the signed error of the changed forecast. All change columns subtract the same teams’ unchanged-roster score. A draw is paired by cutoff and draw number only within its own control type. The exclusions are in results/placebo_omit.csv. They are sensitivity checks, with overlapping membership and correlated outcome errors.

The three unit tests cover conservation, matched tiers and destinations, identical profiles, minutes caps, invalid transactions, window boundaries and error calculations. The fast formula uses the identity between minutes-weighted contributions and five times the workload-weighted mean when no cap binds. It falls back to the full rotation solver whenever the largest possible weight could breach the cap. Every hundredth draw in every control is checked against direct player transfers and the full rotation solver.
