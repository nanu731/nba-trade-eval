# Does playing in the same games help predict team performance?

## Protocol fixed before computing the new feature

If teammates learn to coordinate through repeated exposure, a projected rotation with more similar prior workloads in the **same games for the same side** should outperform its forecast after controlling for talent, team strength and roster continuity. This is a single exploratory directional test on previously studied development seasons. It leaves the forecasts in protocol.md unchanged. Exclude all seasons after 2024 at the Parquet read.

For each October 1 cutoff in 2022, 2023 and 2024 use the first regular-season listing for each team solely to identify player and team IDs, including nonparticipants. Historical membership is reconstructed. Use all earlier regular seasons for the unchanged six-month direct ridge rating, centered across teams, and the frozen proportional 240-minute rotation in model.py. All additional features use the immediately preceding regular season. Each opening player's weight is projected minutes divided by 240.

For each distinct pair of players, compare two vectors of historical minutes. Each entry corresponds to a team in a particular game. A missing entry has zero minutes. Divide the sum of elementwise minima by 400 plus the sum of elementwise maxima. This shrinks sparse histories toward zero using the same 400-minute convention as the skill estimates. Average over pairs using the product of projected weights, normalized over distinct pairs. Include shared history at any club. Opponents get no credit for that game.

Use three controls. The first is prior team net rating. The second is the weighted mean of each player's prior minutes for the current club divided by 400 plus their total prior minutes. The third repeats the pair calculation after summing minutes by club, ignoring whether the players appeared in the same games. This captures the overlap expected from having played for the same organization, even at different times. Players without history contribute zero to exposure and stay in the weight denominator.

Each year, use only completed earlier forecast folds to fit the difference between realized team net and the player forecast. Standardize the controls and fit ridge with penalty 100 as in fit_study.md. Remove linear dependence of game exposure on the controls and intercept by ordinary least squares. Standardize this residual and fit one unrestricted ridge coefficient with penalty 100 to the remaining forecast errors. All transforms use training rows only. Set the extra correction to zero if training residual standard deviation is at most 1e-12. Center each correction over the 30 projected teams. The first fold has no trained corrections.

Compare against controls alone on top of the player model, the unchanged player model and 65% of prior net. Use equal-weight RMSE on the 60 teams in 2023–24 and 2024–25. Report paired changes in RMSE and mean squared error, MAE, prediction bias and individual seasons, including the 2022–23 warm-up separately. Each eligible season is the sensitivity check when the other is omitted from scoring. Require a pooled improvement of at least 0.10 per 100 possessions against every reference, wins against each in both years and two positive slopes to justify further testing. Two seasons cannot establish reliability. No tuning, new holdout use or changes to trade values follow this test.

The panel has normalized box minutes and no starter or stint fields. Players can play in the same game without sharing the floor. Workload similarity can reflect player roles, absences, coaching and reporting errors. The design cannot isolate tactics, health, simultaneous minutes or causal effects of trades.

## Results

**Keep the six-month player forecast unchanged.** Knowing which teammates had similar minutes in the same games raised forecast error in both seasons that could test the idea. The added effect even changed sign between fits. This evidence offers no basis for a continuity bonus or a trade penalty.

| Sample | 65% of prior net | Player forecast | With controls | With game overlap | Change from controls |
|---|---:|---:|---:|---:|---:|
| 2022–23 warm-up | 3.3733 | 3.0946 | 3.0946 | 3.0946 | 0.0000 |
| 2023–24 | 4.4747 | 4.4789 | 4.5022 | 4.5088 | +0.0066 |
| 2024–25 | 4.6746 | 4.2270 | 4.2234 | 4.2530 | +0.0296 |
| Both testable years, 60 team-seasons | 4.5757 | 4.3547 | 4.3650 | 4.3828 | +0.0178 |

Values are RMSE in points per 100 possessions. Lower is better. The full model raised pooled RMSE by 0.0281 from the player forecast. It beat 65% of prior net by 0.1929, but lost that comparison in 2023–24. Its mean absolute error was 3.3775, against 3.3580 for controls alone. The game overlap coefficient per training standard deviation went from −0.0211 on 30 training rows to +0.1957 on 60. The average absolute correction rose from 0.0230 to 0.2009.

## Reproduction

From the repository root, use the locked environment in README.md.

```sh
PYTHONPATH=src python -m unittest continuity
python src/continuity.py
```

In the flat build use `python -m unittest continuity` and `python continuity.py`. The script checks the SHA-256 of the protocol above the Results heading. It writes `results/continuity_teams.csv` with 90 forecasts, controls, overlap features and realized ratings. In `results/continuity.json`, the top-level metrics cover the 60 eligible team-seasons. Seasonal entries use the starting year. Paired differences subtract each reference from the full model. Bias is prediction minus actual. The report records each cutoff, training size, coefficients, package versions and hashes of the code, protocol, ledger and development data.

The run used Python 3.13.9 with no random draws. SHA-256 for the filtered panel serialized as a CSV with LF line endings was `69c9c1b2194e2656f772dff0dc18a39832fc95190575cbd80cedeb697622db3d`. The protocol digest was `7ceee5f72bb75d7b6b1026c0178d2a76f625b77bbb3754c02fc453410e86adb2`.
