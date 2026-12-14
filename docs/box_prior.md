# Can earlier individual production improve a team projection?

## Protocol fixed before fitting

Test one alternative on the already studied 2022–23 through 2024–25 opening seasons. Exclude all later seasons at the Parquet read. The question arose after inspecting Cunningham and Burks in a historical scenario. Neither player determines the feature scale, coefficients or evaluation rule. Keep the existing app estimates and future evaluation frozen.

Fit the six-month direct ridge to past regular-season home margins per 100 possessions with intercept and penalty 12, adding ten shared columns to the existing player indicators. Each signed exposure is normalized player minutes divided by 48, positive at home. Multiply those exposures by the player's profile before that game and sum over players for each shared column. The only same-game inputs to the design are participants, side and minutes. Final scores and estimated possessions supply the response. A player's prediction at the cutoff equals the shared coefficients applied to his updated profile plus the fitted player coefficient. Unseen players get zero.

For each profile, count only games on **strictly earlier dates**. Weight counts and minutes with a one-year half-life. Subtract the contemporaneous historical league rate times the player's weighted minutes from each weighted count. Divide by weighted minutes plus 400 and multiply by 36. Set the profile to zero with no history. Scale points, field goal attempts, three-point attempts, free throw attempts, assists, turnovers, offensive rebounds, defensive rebounds, steals and blocks by 6, 5, 3, 3, 2, 1, 1, 2, 0.5 and 1 respectively, then divide by √10. These fixed round units make a profile one unit above average on every dimension as long as a single unit player indicator, allowing both terms to share one ridge penalty.

For October 1 of each opening year, use the same first-game membership only, original workload estimates, proportional 240-minute allocation and 30-team centering as the reference. Compare against the original six-month direct ridge and 65% of prior team net rating. Measure pooled and annual RMSE, MAE and signed error. Require a pooled improvement of at least 0.10 points per 100 possessions over each reference and lower RMSE in at least two seasons against each for further investigation. Three seasons cannot justify promotion to the primary model.

Separately, on adjusted February 7, 2024 rosters, add each player alone to New York with no return and full availability. Hold projected minutes common across models. Report the original one-year offense and defense model, six-month direct ridge and the alternative. The direct comparison separates the effect of the added profiles from changing the baseline. Report the incoming rating, the rotation rating displaced per 48 minutes and the team change. The player comparisons are descriptive only. No post-deadline outcomes enter this exercise.

## Results

The alternative reduced development RMSE by **0.193** against the six-month model and **0.427** against the simple team reference. It led by RMSE in each season and met the threshold for further testing. Its mean absolute error was slightly worse than the direct model's in 2024–25. The same 90 team-seasons were used for other research decisions. No unseen season has tested this alternative.

| Opening sample | 65% of prior team rating | Direct | Direct with prior production |
|---|---:|---:|---:|
| 2022–23 | 3.373 | 3.095 | 2.786 |
| 2023–24 | 4.475 | 4.479 | 4.303 |
| 2024–25 | 4.675 | 4.227 | 4.090 |
| Pooled RMSE | 4.213 | 3.979 | 3.786 |
| Pooled MAE | 3.218 | 3.030 | 2.947 |
| Pooled signed error | −0.003 | −0.017 | −0.017 |

### What happens if the Knicks add one player?

All three projections use the same adjusted roster and redistribute minutes proportionally. Each number below is New York's change in points per 100 possessions for the remaining regular season, with no player sent out.

| Incoming player | Projected minutes | Original | Direct | Direct with prior production |
|---|---:|---:|---:|---:|
| Cade Cunningham | 20.78 | −1.238 | −1.461 | −1.090 |
| Alec Burks | 13.76 | +0.547 | −0.012 | +0.311 |

The production model puts the Knicks' displaced minutes at **+1.112** on the player rating scale. For Cunningham it estimates −0.111 from the shared profile and −1.295 from the individual residual. His assist and scoring terms add 1.236 and 0.867. Turnovers and field goal attempts subtract 1.788 and 0.457. Six other terms net to about +0.032. These are correlated contributions within this fit. They cannot price a turnover or predict how his shot selection would change next to another ball handler. Burks gets +0.498 from his profile and +1.700 from the residual. His apparent benefit nearly vanishes in the direct model.

Most of the separation comes from the player residuals. Those still rely on game margins and which players logged minutes together, without knowing who shared the floor. A different system, a smaller creation burden, or specific bench players losing minutes could give a different result. Better team forecasts do not validate these player rankings or the unobserved trade.

### Reproduction

Run the [portable build](../README.md), then run these commands inside the staged build directory.

```sh
python -m unittest test_box_prior
python box_prior.py
```

The study is deterministic. It used Python 3.13.9, NumPy 2.3.5, pandas 2.3.3 and scikit-learn 1.7.2. The SHA-256 of the protocol through the last paragraph before Results is `770e1d82f70711605e524afc31700c1b928703b92286232838c718ef71003ba1`. The box panel digest is `7b340d92d3ee619050d5b8c19f700d6519f607bf527b88647f6db85764f1199a`.

The output `results/box_prior.json` records input and script hashes, cutoffs, all 90 forecast rows, scores, shared coefficients and the two worked scenarios. The deadline maps `direct` and `impact` hold direct and production-adjusted estimates for the union of the original and adjusted rosters, keyed by ESPN player ID. Missing history gets zero. There are no weekly refit ranges for the two alternative fits.
