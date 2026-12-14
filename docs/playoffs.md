# First-round playoff benchmark

## Protocol fixed before scoring

Use the local ESPN April snapshots for 2024 and 2025. Every first-round matchup has four guaranteed games in those files. Include games 1–4 of all eight series each year, two at each arena. Exclude play-ins, games 5–7, and later rounds. Game 5 availability depends on prior results and the end of the cache. Hold 2025–26 outside the analysis.

At the start of each postseason, estimate team quality from that season’s 1,230 regular-season games alone. Freeze ratings after the last regular-season date and condition on the eventual first-round opponents and home assignments. Never use playoff outcomes, appearances, injuries or minutes as predictors. A game forecast equals home advantage plus the home team’s rating minus the away team’s rating. Compare three specifications.

* **Home only** uses the league mean home point margin with every team rated zero.
* **Raw margin** adds each team’s season point differential per game to the comparison, always subtracting the opponent’s corresponding rating.
* **Schedule adjusted** jointly fits home advantage and all 30 team effects by least squares with the sum of the ratings constrained to zero. Each row includes +1 for the home team and −1 for the visitor.

The primary score is equal-game RMSE of home point differential, in points per game including overtime. The scoreboard lacks the box statistics needed for playoff possession estimates. Report MAE, signed bias, year-by-year changes and paired squared error differences. A secondary score compares each series’ first four games as a unit using the Game 1 host’s mean margin across both venues. Leave one series out at a time for descriptive sensitivity. With only 16 matchups from two brackets there is no model selection or confidence claim. This is a separate historical benchmark. It cannot quantify trade effects, healthy-roster changes or playoff series win probabilities.

## What changed

Accounting for the opponent’s raw regular-season point differential reduced pooled game RMSE by **2.158 points** compared with home advantage alone. Adjusting team ratings for regular-season schedule strength raised RMSE by 0.054 points relative to raw margin. Both years showed the same direction. This sample offers no reason to add that adjustment.

| Game margin forecast | April 2024 RMSE | April 2025 RMSE | Pooled RMSE | Pooled MAE | Mean error |
|---|---:|---:|---:|---:|---:|
| Home only | 14.811 | 19.389 | 17.252 | 13.025 | −1.736 |
| Raw margin | 13.526 | 16.514 | 15.094 | 11.221 | −1.736 |
| Schedule adjusted | 13.559 | 16.586 | 15.148 | 11.264 | −1.756 |

Across 64 games, a negative mean error means the home team outscored its opponent by more than forecast on average. The adjusted model’s paired mean squared error rose by 1.631 points squared versus raw margin. Removing one series at a time left its game RMSE between 0.036 and 0.061 points higher. For the mean margin over four games per series, RMSE was 11.981 for home only, 8.587 for raw margin and 8.678 with schedule adjustment. This smaller error reflects the different target and averaging across games.

All ratings are retrospective and freeze after the April 14, 2024 and April 13, 2025 regular-season finales respectively. Only the opponent and venue enter from the later matchup. No play-in results are used to update ratings. There are no separate estimates for coaching adjustments, roster turnover, changes in availability or pace. The same teams can appear in both years, and four games between one pair of teams share conditions.

## Reproduction and provenance

Run from the project root after generating `data/boxes.parquet`.

```sh
/opt/anaconda3/bin/python playoffs.py
```

Pass `--cache PATH` for a different local ESPN cache root and `--out PATH` for a clean output directory. The default root is `~/Documents/GitHub/nba-match-predictor/data/cache`. The input files `espn_202404.json` and `espn_202504.json` are cleaned scoreboard snapshots from the sibling repository’s `scripts/fetch_history.R`. They were collected November 4, 2026 at 21:48:13 and 21:48:19 UTC. Historical publication times, revisions and redistribution rights remain unverified. This is a free local calculation. Re-fetching the [April 2024](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=202404&limit=1000) and [April 2025](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=202504&limit=1000) feeds may yield revised data. Missing comparable inputs block this diagnostic.

`results/playoffs_run.json` records SHA-256 hashes for source snapshots, the exact regular-game rows used, code and result tables, plus runtime versions, retrieval times and fitted home effects. No random sampling or seed. `results/playoffs_games.csv` stores game forecasts from the home perspective. `results/playoffs_series.csv` uses the Game 1 host throughout. `results/playoffs_metrics.csv` and `results/playoffs_omit.csv` hold paired errors and leave-one-series-out sensitivity. Years in these files are playoff calendar years.

All 220 April regular-season scoreboard entries matched the corresponding ESPN summaries on teams and points. These two feeds share a provider. Every playoff game reconciled to its period scores. All 16 matchups passed the venue, sequence and coverage checks. A second export to a temporary directory matched all five files byte for byte. A separate calculation from each team’s own rows and a least-squares fit using an omitted team as reference reproduced the forecasts.
