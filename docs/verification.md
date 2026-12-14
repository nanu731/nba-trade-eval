# Independent audit of the development studies

**All numerical checks passed.** Retain the simpler forecasting reference. The tested interaction missed its improvement gate, observed team intervals fell short of their pooled target and the incremental deadline result was sensitive to team selection. These checks cannot establish the value of an unobserved trade.

## Timing and scope

The source review covered calibration.py, fit_study.py, placebo.py and their forecast inputs. No current-season scores entered the opening player fits or either year's calibration. Basketball evidence stops before October 1 in 2022, 2023 and 2024. Opening names still come from the first listed roster, which can omit players or reflect information unavailable on October 1. The outcome windows were already used for development. Neither post-selection performance nor the nominal 80% target has an independent prospective guarantee.

Deadline team and player estimates use listings and games dated before the intervention. The December 6, 2023 and January 3, 2024 controls do not use the later transfer list. The February 7, 2024 controls condition on recorded interventions when specified. The first scored day follows a two-day exclusion in each window. The controls and pre-deadline snapshots share a retrospective provider. Historical publication timing and eligibility of every player for a trade remain unresolved.

## Independent calculations

- **Calibration.** Matched the two studies’ forecasts and observed outcomes for all 90 team-seasons. Using only earlier absolute errors, selected the 25th of 30 and 49th of 60 for each model. Reconstructed 120 intervals, hits, miss penalties, widths and differences from the baseline. The player model covered 46 of 60 and the regressed prior covered 42. The target corresponds to 48. These intervals apply to observed season ratings, outside the separate 200-refit trade sensitivity display.
- **Roster fit.** Used saved roster summaries to remove the lower-order projection through centered normal equations. Refit the two main terms and orthogonal interaction together using augmented least squares. Both forward folds matched. Adding the interaction increased pooled RMSE by 0.00223 versus separate main effects. All yearly, pooled and paired summaries agreed. The fitted sign was negative in both years, with insufficient evidence to assign a fit penalty.
- **Deadline controls.** Reassigned ownership in the original February roster from the historical package list. Verified that no 48-minute cap binds under the recorded or 6,000 seeded simulated assignments. Recalculated every team's rating using its full reassigned roster. Compared each draw's RMSE, MAE, mean squared error changes and signed bias with the saved results. Out of 2,000 per design, 264 random pairings, 23 workload-tier replacements and 137 destination shuffles matched or beat the recorded RMSE change. The 4,000 earlier draws were checked at the score-ledger level, including quantiles, improvement counts and RMSE-to-MSE consistency. Pre-period roster assignments were not independently regenerated because those snapshots were not exported.
- **Influence.** Reproduced all 17 sets of omissions from transaction participants. Removing Detroit and Utah or Toronto and Utah from scoring reversed the sign of the overall −0.06220 RMSE change. The overlapping groups share Utah. This comparison changes the sample and cannot assign credit to a single transaction.

## Reproduction

Run `/opt/anaconda3/bin/python verify_studies.py` after replay.py, packages.py, calibration.py, fit_study.py and placebo.py have generated their results. The verifier imports no project modules and reads only the corresponding development and 2024 deadline results. It does not access opening outputs for 2025–26 or refit player ratings from raw box scores. The tolerance is 0.00000001 in absolute units. Decimal control ledgers are stored to ten places.

The check ran with Python 3.13.9, NumPy 2.3.5 and pandas 2.3.3. NumPy PCG64 seeds 20240207, 20240208 and 20240209 reproduced the February random-pair, workload-tier and destination controls respectively. The earlier score ledgers record seeds 20231206 and 20240103. Calibration and fit checks are deterministic.

Verifier SHA-256 was `411f4486a077a9b1b67dacf82e002b1a464ed3e425ef9cfa086c8e8b2752c688`. The SHA-256 of the sorted JSON mapping from input filenames to their SHA-256 digests was `5c9d7a3f4291da3b6af604c5d0f3b0574d220c287be921dab41d296e12b46e4d`. The script prints this digest after checking every table. See the individual study manifests for code versions, source panel fingerprints and the corresponding study designs.
