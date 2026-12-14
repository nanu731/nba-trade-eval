# How often did earlier errors bracket the next regular season?

## Protocol fixed before this diagnostic

The existing experiment register and protocol identify the six-month direct player ridge as the opening challenger and 65% of prior team net as the reference. Both point forecasts are fixed. All development outcomes have already been inspected during model selection. This diagnostic replays the timing of calibration and does not create an independent holdout.

1. Read the box panel with a season filter for starting years 2021 through 2024 only. Use the existing opening reconstruction. October 1 is the cutoff for basketball evidence. The first game's listed identities are a later roster proxy. Compute each season’s predictions and interval radii before calculating its observed outcomes. Score all 30 teams against realized whole-season point differential per 100 estimated possessions, with equal weight. Actual availability and later transactions are part of the observed outcome.
2. For each model separately, use the absolute errors of its prior completed development forecasts. The 2022–23 season provides the first 30 calibration errors. In 2023–24 use these 30 only. In 2024–25 use both prior sets, 60 errors. Require all 30 teams in each year. Do not impute missing outcomes. Do not read any 2025–26 observations for this study.
3. Target 80% coverage. Use the sorted absolute error at one-based rank ceil(0.8 × (n + 1)), ranks 25 and 49. Subtract and add that value to the point forecast. Count observations on an endpoint as covered. This is a symmetric empirical interval with a finite-sample rank adjustment. It assumes comparable historical errors for every team within each forecast year. There is no exchangeability guarantee in this setting.
4. For each season and pooled over both evaluation years, report hit count, coverage, mean full width and mean interval score. Score equals full width plus ten times the distance of a miss to the closest endpoint. Smaller scores favor narrow intervals with fewer or smaller misses. Also report RMSE and paired changes from the reference. Keep the two years visible because opponents play one another, clubs repeat, and errors can differ by season. Do not treat the 60 test rows as independent draws.
5. Decline to claim reliable calibration or change the forecast specification based on this diagnostic. It has only two forward comparisons. Neither the trade effect nor the fully healthy counterfactual is observed. The app's paired weekly sensitivity estimates answer a different question.

## Findings

The 80% target corresponds to 48 hits across 60 team-seasons. The player model covered 46, two short of that benchmark. The simple reference covered 42. Both missed the target in the first evaluation year. Neither provides enough evidence for a dependable probability claim. Historical limits on roster listings and the shared schedule also apply to these results.

| Season | Model | Covered | Coverage | Mean width | Interval score | Net RMSE |
|---|---|---:|---:|---:|---:|---:|
| 2023–24 | 65% of prior net | 19/30 | 63.3% | 8.070 | 17.514 | 4.475 |
| 2023–24 | Six-month player ridge | 22/30 | 73.3% | 9.854 | 16.994 | 4.479 |
| 2024–25 | 65% of prior net | 23/30 | 76.7% | 12.187 | 17.548 | 4.675 |
| 2024–25 | Six-month player ridge | 24/30 | 80.0% | 10.440 | 15.099 | 4.227 |
| Both | 65% of prior net | 42/60 | 70.0% | 10.128 | 17.531 | 4.576 |
| Both | Six-month player ridge | 46/60 | 76.7% | 10.147 | 16.047 | 4.355 |

Widths and RMSE use points per 100 estimated possessions. The player intervals were wider in the first year and narrower in the second, with similar pooled width. Paired mean score differences were −0.520 and −2.448 for the two years, −1.484 pooled. Pooled RMSE changed by −0.221. The pooled figures exclude the first calibration year, so their denominators differ from the three-year development comparison. Do not add these widths to a trade estimate or interpret the coverage as the chance a move succeeds.

## Reproduction and audit

Run the following after ingestion in the pinned environment. No random seed is used.

```sh
/opt/anaconda3/bin/python calibration.py
/opt/anaconda3/bin/python -m unittest test_calibration
```

The first eleven lines of this file record the protocol fixed before this diagnostic. The original text through step 5, including its trailing newline, has SHA-256 `48a0e45949af8522e0ef60da82759cd14021aa83bd1aba933512f3f8519f9409`. The point models and the development outcomes had been reviewed earlier. This is an exploratory timing check.

- `results/calibration_teams.csv` stores point estimates and observed outcomes for all three years. Bounds, coverage and scores are empty for 2022–23. Errors are prediction minus observation.
- `results/calibration_summary.json` reports two evaluation years and pooled results. Coverage is a fraction. Delta score and delta MSE use the same teams with the simple reference subtracted.
- `results/calibration_run.json` records cutoffs, dependency versions, code and output hashes. The filtered development panel fingerprint was `69c9c1b2194e2656f772dff0dc18a39832fc95190575cbd80cedeb697622db3d` as CSV without the index.
- Five unit tests cover rank selection, threshold ties and miss penalties, refusal of out-of-window or unexpected inputs, a later-outcome perturbation, and reconstruction from prior residuals. Both sets of point estimates and all outcomes matched the separate development rotation study across 90 team-seasons within 0.000000001.
