# Experiment register

Historical baselines have been fitted. The full model remains unvalidated. No trade accuracy established. Earlier exploratory five-season box-score work suggested recency benefits attempt rates more than shooting percentage. Reproduce before relying on it. Exclude previously inspected outcomes from claims of untouched testing.

1. Rebuild one historical deadline from clean inputs. Audit rosters, transactions, score totals, timestamps, legal checks, runtime, memory and cost.
2. Benchmark prior team rating plus turnover and minutes-weighted regularized impact. Compare direct net, joint offense/defense and possession models.
3. Compare equal history, latest year, latest two, smooth decay, adaptive skill changes, draft shrinkage, rates and totals. Fit transforms, priors and role groups inside each training fold.
4. Examine collinearity, grouped ablations and interactions. Test offensive rebounding separately. Compare hard, soft and continuous roles, adaptation, transition friction, workload and supplemental metrics.
5. Compare garbage definitions and regular-only vs playoff-inclusive training on identical regular targets. Score postseason separately.
6. Use expanding chronological folds, then sealed seasons. Before model comparison lock calendar, minimum practical RMSE improvement based on development-only decision sensitivity, and paired uncertainty rule. Favor simple ties. Primary team-season net RMSE, secondary MAE, bias, interval coverage, mover and stable-team errors. Cluster by transaction and season, disclose small samples.
7. Freeze projected minutes. Actual minutes are diagnostic only. For healthy forecasts separately score games with all projected rotation members documented available, report coverage and selection differences against all games. No inferred health from minutes alone.
8. Test identity swaps, placebo dates and synthetic donors on withheld preperiods. Vary donors and shared errors. Score realized outcomes separately from unseen keep estimates.

For each run log hypothesis, cutoff, inputs, command, seed, code revision, folds, metrics, uncertainty, failures and decision.

### Development rotation challenge · registered before execution

Hypothesis: proportional workloads spread minutes too evenly. A fixed power of 1.5 with a 38-minute ceiling will improve forward team net predictions relative to proportional minutes and a regressed team baseline. Use the separate development study in METHODOLOGY.md. Test that one alternative once, report all three seasons, movement groups and paired season sensitivity. Leave the locked historical model and its last season alone.

### Decision · retain proportional minutes

The challenger failed its development gate. It improved on proportional minutes by 0.009 RMSE, below the required 0.10, with wins in two seasons. Its average workload mismatch was 62.24 of 240 minutes, versus 62.23 for proportional minutes. Both figures include availability and subsequent roster changes. The test gives no evidence that the added complexity materially improves forecasts.

| Seasons or roster group | Team-seasons | 65% of prior net | Proportional | Concentrated |
|---|---:|---:|---:|---:|
| 2022–23 | 30 | 3.373 | 3.095 | 3.140 |
| 2023–24 | 30 | 4.475 | 4.479 | 4.437 |
| 2024–25 | 30 | 4.675 | 4.227 | 4.213 |
| Development pooled | 90 | 4.213 | 3.979 | 3.970 |
| Higher incoming share | 35 | 4.250 | 3.975 | 3.994 |
| Lower incoming share | 55 | 4.190 | 3.982 | 3.955 |

Cells show team net rating RMSE per 100 estimated possessions. Group rows partition the same 90 development team-seasons. Concentrating minutes worsened the higher-movement group by 0.020 using unrounded scores. A prior-year team change does not identify a trade. No causal or conditional-health claim follows.

The concentrated-minus-proportional mean paired squared error was −0.071. Omitting one season at a time gave RMSE changes between −0.029 and +0.011. Across all 27 ordered resamples of three full seasons, the range was −0.042 to +0.045. For comparison, proportional minus the regressed team baseline gave −0.234 pooled RMSE and a range of −0.448 to +0.004 across those resamples. These are historical sensitivity checks with just three independent calendar blocks at most. The one-season challenger and deadline forecasts remain unchanged.

Run from the project root after ingestion.

```sh
/opt/anaconda3/bin/python -m unittest rotation_study
/opt/anaconda3/bin/python rotation_study.py
```

The study uses no random seed. The October 1 evidence cutoffs, library versions, code and input hashes are in results/rotation_run.json. The input fingerprint covers the 2021–24 starting seasons as CSV with no index. No 2025–26 rows enter the study. The source snapshot is retrospective. Opening IDs may miss inactive players.

The team forecasts and movement shares are in results/rotation_teams.csv. The fraction without positive minutes the prior year is unknown_share. See results/rotation_metrics.csv for MAE, signed bias and minutes mismatch, and results/rotation_paired.csv for each comparison. The 2,556 segments in results/rotation_stints.csv verify all 180 sets of minute totals with five distinct players at every instant. Start and end are elapsed regulation minutes. The segments prove that these workloads can fit within a game. They do not model which combinations a coach would choose.

## Second private build · development diagnostics

No new hypothesis used 2025–26 outcomes. The frozen evaluation is reproduced without a model change. The following diagnostics reuse earlier development years. Consult verification.md for the independent calculations.

| Question | Evidence | Decision |
|---|---|---|
| Does a passer paired with a teammate who takes many threes improve forecasts? | On 60 team-seasons in 2023–24 and 2024–25, RMSE was 4.35475 with the player model, 4.35521 with separate volume terms and 4.35744 with their interaction. See fit_study.md. | Reject this interaction. No evidence here for a tactical bonus or penalty. |
| Do earlier errors give useful 80% season ranges? | On the same seasons, 46 of 60 player forecasts and 42 of 60 baseline forecasts covered the actual rating. See calibration.md. | Report the observed misses. Do not assign success probabilities to trades. |
| How much does the February improvement depend on the particular moves? | Of 2,000 shuffles of the same movers, 137 matched or beat the observed 0.062 RMSE reduction. Two of 17 omissions reversed the sign. See placebo.md for all 10,000 draws. | Label the historical improvement sensitive to team selection. |
| What if earlier roster changes are accounted for? | 547 listed players become 525 after 29 exits, three transfers and seven restorations. The isolated Knicks projection rises from +1.34 to +1.39 per 100. Detroit remains −1.29 at display precision. | Use dated evidence for exploratory scenarios. Preserve original results and do not choose adjustments by later forecast error. |

Reproduce with the commands in README.md. Study records are in results/fit_run.json, results/calibration_run.json, results/placebo_summary.json and results/adjusted.json. Detailed results use the same file prefixes. No production claim follows from these comparisons.

## December 13, 2026 ET · development follow-up

Both tests use 60 team-seasons from 2023–24 and 2024–25. Keep the original reference and player estimates.

| Test | Comparison RMSE | Alternative RMSE | Decision |
|---|---:|---:|---|
| [Shared game workload](continuity.md) added to controls | 4.3650 | 4.3828 | Error rose in both seasons. No continuity adjustment. |
| [Restore all 93 plausible assignments](opening_sensitivity.md) to original listings | 4.3547 | 4.4879 | Error rose in both seasons. Offer as a sensitivity check only. |

The [pair search](pairs.md) tests scenario arithmetic. No counterfactual outcomes exist for scoring it. The [2027–28 test](prospective.md) remains unscored. No new model was compared on 2025–26.

## Role sensitivity and earlier production

The [box study](box_prior.md) reduced development team RMSE from 3.979 to 3.786 across 90 team-seasons and improved on the simple 4.213 reference. This merits further study. It does not replace the frozen model. The [team context check](context_check.md) changed the sign of 92 of 505 hypothetical New York additions with prior minutes.

With Cunningham at 20.779 minutes, directing cuts to Flynn and Fournier first changes the original estimate from −1.238 to +0.313. The six-month, production and team-margin checks give −0.629, −0.070 and +1.220 under that same rotation. This scenario followed the initial observation. It demonstrates sensitivity without establishing a likely coaching choice.
