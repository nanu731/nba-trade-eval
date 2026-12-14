# Do passers and perimeter shooters complement one another?

## Protocol fixed before fitting

This exploratory extension tests one directional hypothesis. Teams pairing above-average passers with *different* high-volume three-point shooters will outperform the six-month direct ridge forecast, even after accounting for their separate passing and shooting volumes. Prior outcomes have been studied in development. The frozen model in protocol.md stays unchanged. Exclude seasons beginning after 2024 at the Parquet read. Never use a later fold to pick a feature, sign, penalty or sample.

For each October 1 cutoff in 2022–24, use only earlier seasons for basketball evidence. Reconstruct first-game team and player IDs, including listed nonparticipants. Use model.py's unchanged player effects, proportional workloads and skills. Each player's assist and three-point attempt rates per 36 are already relative to the league with a one-year half-life and 400-minute shrinkage. Keep only the positive part of each rate to represent excess volume. Unknown histories contribute zero excess. Set the player's weight to projected minutes divided by 240.

The two main effects are weighted means of excess assists and excess three-point attempts. The interaction averages the product of a passer's excess assists and a different player's excess attempts over ordered pairs, weighted by the product of their minute shares. Divide by the total weight of distinct pairs. This measures roster composition. It cannot observe shared floor time, shot quality, defensive attention or who assisted a make.

Fit standardized main effects to actual net rating minus the frozen player forecast with ridge penalty 100, the existing role study convention. To isolate the incremental interaction, regress its raw values on an intercept and both main effects by least squares in the training sample. Standardize this residual on that same sample. Use one additional ridge coefficient with penalty 100 on the residual, with unrestricted sign, so the test can contradict the hypothesis. Center corrections across the 30 teams within each projected season. Only earlier team-seasons can train these steps. The 2022–23 observations initialize training and have zero corrections by construction. Report these ties separately.

Primary comparison covers the 60 team-seasons in 2023–24 and 2024–25 where both challengers can be fitted. Compare the interaction forecast to each of (a) main effects only, (b) unchanged six-month ridge and (c) 65% of prior net. Show each season, pooled errors, paired mean squared error changes, MAE, signed bias, sign of the interaction coefficient and leave-one-season-out sensitivity. Include 90-team-season totals for context. Each team-season has equal weight. Smaller RMSE is better. To justify further testing, require at least 0.10 pooled RMSE reduction versus each comparator, wins in both evaluable seasons and a positive interaction slope in each. No promotion, probability, causal claim or held-out retest follows. Two forward seasons cannot establish generality.

## Results

**Retain the six-month player model for the interactive comparison.** Pairing excess passing with three-point volume increased RMSE by 0.0022 compared with using those two skills separately. It increased error in both eligible seasons. A simple team baseline remains the project reference for overall forecasting.

| Forecast | 2023–24 RMSE | 2024–25 RMSE | Combined RMSE | Combined MAE | Combined bias |
|---|---:|---:|---:|---:|---:|
| 65% of prior net | 4.475 | 4.675 | 4.576 | 3.510 | −0.001 |
| Six-month player model | 4.479 | 4.227 | 4.355 | 3.348 | −0.017 |
| Player model plus separate passing and shooting volumes | 4.470 | 4.237 | 4.355 | 3.344 | −0.017 |
| Separate volumes and their interaction | 4.472 | 4.240 | 4.357 | 3.341 | −0.017 |

All four forecasts use the same 60 team-season outcomes, in points per 100 estimated possessions. MAE improved slightly, but the primary measure was RMSE. The interaction's mean paired squared error rose by 0.0194 relative to the separate volumes and 0.0235 relative to the six-month model. Omitting either season leaves one eligible year. Relative to the separate volumes, the two remaining RMSE differences were +0.0020 and +0.0025. Relative to the unmodified player model, they were −0.0066 and +0.0126. Including the 30 initialization rows gives RMSE of 3.979 for the player model and 3.981 after adding both volumes and their interaction.

The model assigned a one-standard-deviation increase in the residualized interaction −0.0245 points per 100 in the first fold and −0.0218 in the second. The coefficient direction contradicted the hypothesis. Mean absolute forecast changes from the interaction were only 0.027 and 0.018. These tiny changes and two related historical training samples offer no basis for penalizing teams that have strong passers and shooters. The box-score measure does not identify whether those players actually shared possessions. Actual season results also include missed games and further roster changes.

## Reproduction

Run from the project root after ingestion. No random draws or tuning. The first six-month fit uses records beginning in 2021–22. Opening rosters condition on first-game IDs, so this is a historical reconstruction. Later outcomes are excluded at the Parquet read.

```sh
/opt/anaconda3/bin/python -m unittest fit_study
/opt/anaconda3/bin/python fit_study.py
```

The output files are results/fit_teams.csv for roster features, forecasts and outcomes, results/fit_metrics.csv for aggregate errors, results/fit_paired.csv for differences and results/fit_run.json for training counts, coefficients, software versions and hashes. The script checks the protocol prefix against its pre-run SHA-256. The input hash covers only the development slice, serialized with pandas to CSV without an index. Three unit tests cover self-pair exclusion, chronology and independent projection arithmetic.
