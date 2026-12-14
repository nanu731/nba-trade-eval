# Trade Lab data dictionary

## Implemented panel

`data/boxes_manifest.csv` has one row per ESPN event. The `game` string joins to `data/boxes.parquet`. Each manifest row stores `season`, Eastern `date`, `source_url`, UTC `retrieved_at`, cache-relative `path` and SHA-256 of the entire archived JSON wrapper. Retrieval time does not establish when a historical revision became available. See SOURCES.md for reproduction and provenance.

`data/boxes.parquet` has one row per listed player per game. The unique key is `(game, pid)`. Use one row per `(game, team)` before aggregating team outcomes. All 6,150 games are completed regular-season games. The panel contains 160,154 listings and 1,056 distinct players.

| Fields | Meaning |
|---|---|
| `season`, `date`, `game` | Starting year, Eastern scheduled game date in YYYY-MM-DD form and ESPN event ID as text. Seasons start in 2021 through 2025. |
| `team`, `opp`, `home` | ESPN abbreviations for the two clubs and a Boolean home indicator. Examples include NY, GS, NO, WSH, UTAH and SA. |
| `pid`, `name`, `pos` | Integer ESPN athlete ID, display name and listed position. Names and positions can change. Use the ID for joins. |
| `did_not_play`, `minutes_raw`, `minutes` | Source DNP flag, rounded box minutes including overtime and minutes normalized to 240 per team-game. DNP rows without a line get zero counts. Missing raw minutes stay null. |
| `linked_id`, `estimated_line` | A CHI placeholder was linked to ESPN 5107156 on 33 rows. In 22 of those rows, the only missing line was estimated from the team's residual counts and remaining game minutes. See ingest.py. |
| `pts`, `fgm`, `fga`, `fg3m`, `fg3a`, `ftm`, `fta` | Points, all field goals made and attempted, threes made and attempted and free throws made and attempted. |
| `oreb`, `dreb`, `ast`, `tov`, `stl`, `blk` | Offensive and defensive rebounds, assists, individual turnovers, steals and blocks. |
| `score`, `against`, `poss` | Team and opponent final scores including overtime. Shared possession estimate averages both teams' FGA + 0.44 FTA − offensive rebounds + total turnovers. |

Of 205 missing raw minute entries, 184 receive zero normalized minutes. Eight additional lines record points with zero reported minutes. Rounded zero is a possible short appearance. A DNP, a missing line and an omitted player give different evidence about availability. The listing is an imperfect roster proxy. Ingestion checks game counts, team sides, duplicate identities, shot arithmetic, scores, normalized minutes and positive possession estimates. See `data/boxes_qa.json` for the original scan.

## Forecast and evaluation files

Paths in the table are relative to `results/`. All basketball deltas use points per 100 estimated possessions except the separate playoff benchmark. Keep observed outcomes and oracle minutes outside predictor inputs.

| File | Grain and interpretation |
|---|---|
| `rosters.csv`, `opening.csv` | One row per player in the Feb 7, 2024 pregame reconstruction (547), or per opening listing in four seasons (1,693). `id` matches `pid`. `minutes` is historical exposure with a one-year half-life. `mpg` is a shrunk workload conditional on playing. `mp` is the normalized deadline rotation allocation. |
| Same roster files | Columns `0.5`, `1`, `2` and `inf`, where present, are direct ridge coefficients by half-life in years. `off` and `defense` are joint-model contributions with positive values helping the team. Their sum is `impact` in these files. The season app instead maps the six-month coefficient to `impact`. Unseen players receive a zero contribution prior and 12 MPG. `s_*` are shrunk per-36 deviations from league rates. |
| `deadline.csv`, `replay.json` | Team row keyed by ESPN code. `baseline` is pre-deadline net, `regressed` is 65% of baseline, `keep` is the roster blend, `delta` covers all registered player trades, `forecast` equals keep plus delta. `actual` and `games` describe Feb 9 through Apr 14, 2024. |
| `destinations.csv` | 547 players × 29 other teams. `loss` compares keeping against removing, `gain` compares adding against current and `minutes` is incoming rotation time. There is no reciprocal compensation or salary screen. |
| `packages.json` | One row per historical package, with directed players, asset bundles, evidence URLs, linked moves and team comparisons. See packages.md and the original `data/trades.csv`. Legality is unknown. |
| `sensitivity.csv`, `season_lab.json` | 200 paired weekly refits per player. The deadline CSV stores four decimal places. The app packs integer hundredths by player ID. Refit index aligns within each snapshot only. |
| `seasons.csv`, `metrics.csv`, `paired_vs_regressed.csv` | 120 team-seasons with predictions and observed net, model errors by year and pooled development, and paired squared-error differences. Negative differences favor the challenger. `oracle_minutes` uses realized minutes for diagnostics only. |
| `rotation_*.csv`, `rotation_run.json` | Optional development comparisons, roster turnover, paired differences and feasible five-player schedules. See METHODOLOGY.md for the grouping rule and interpretation. |
| `draft.csv` | Draft slots 1–60 with estimated four-year WAR and 5th and 95th percentiles of refitted curves across 500 draft-class resamples. These bounds describe curve uncertainty. Individual player outcomes can vary more widely. |
| `playoffs_*.csv`, `playoffs_run.json` | Calendar year and game or first-round series. Positive margin favors the home team in game rows and the Game 1 host in series rows. Units are points per game. See playoffs.md. |

`data/finance.json` contains USD cap and protected-base scenarios for the New York–Detroit package. Missing terms are unknown. See financial.md. The optional `data/events.parquet` is diagnostic and its possession proxy is unvalidated. See events.md.

The standalone app adds a display-only `line` array to each player's profile. It contains regulation-normalized minutes, total points and total assists from the previous regular season, or the current season before Feb 7 in the deadline view. Zero prior exposure gives a null line. The deadline `last` field is the most recent listing date, which can include a DNP.

## Proposed extensions

| Grain | Fields and meaning |
|---|---|
| Source snapshot | source_id, version, retrieved_at, available_at (earliest supported knowledge time), sha256, rights |
| Forecast | as_of (UTC cutoff), season (starting year), horizon, phase (regular or playoffs), scenario_id |
| Event | game_id, event_id, period, seconds_left, pre_event_margin (offense minus defense), type, points |
| Possession | game_id, possession_id, offense_id, defense_id, lineup segments, points, garbage_flag |
| Player stint | player_id, team_id, start, end, minutes, offensive and defensive possessions |
| Skill | player_id, as_of, skill, successes, opportunities, rate, effective_exposure, uncertainty |
| Rotation | scenario_id, team_id, player_id, projected_minutes per regulation game, availability, role shares |
| Transaction | package_id, step, effective_at, from_team, to_team, asset_id, conditions, legality_status |
| Contract | player_id, season, guaranteed_usd, cap_hit_usd, option_type, control_status |
| Prediction | forecast_id, scenario_id, team_id, ortg, drtg, net, paired_delta, interval bounds, model_version |

Stable canonical IDs require source crosswalks. Null means unknown, never zero. Unknown knowledge dates require review before historical use. Separate realized outcomes and actual minutes from predictors. Validate five players per team, legal event order, unique asset ownership and score reconciliation.

Candidate skill families include spacing, self-creation, rim pressure and finishing, passing, off-ball offense, possession management, offensive rebounding, defensive rebounding, perimeter defense, interior defense and team defense. Test redundancy before locking.

### Private interface fields

Within each snapshot a player's optional line is [normalized minutes, points, assists] from the immediately preceding regular season or from the current season before February 7 for the deadline. No positive minutes gives null. The deadline-only last field is the last box listing date, including DNPs. These display fields are added during export and are excluded from fitting. The minutes override fixes the incoming player at the selected workload and distributes the balance proportionally to the other players, capped at 48 minutes. The delay is the possession share in the first rotation before the follow-up. All player draws are stored at hundredth-point precision. Browser results can differ from unrounded calculations in the last decimal.

## Second private build

| Path | Record and units |
|---|---|
| data/roster_evidence.csv | One earlier departure per ESPN pid. team and last identify the final listing, date and event identify the change, dst records a transfer where known. Blank dst removes that assignment. |
| data/roster_additions.csv | One absent player with prior minutes per pid. team, name, date, url and note support the addition. The date identifies the source. |
| results/adjusted.json | Teams store corrected player IDs, keep net and combined deadline delta. Cases store isolated deltas by deal and team. Net and delta are points per 100 possessions. Additions include 200 paired impact draws stored in hundredths. |
| results/calibration_teams.csv | One year, team and model. Earlier sample size, prediction, actual, error, interval endpoints, coverage flag and interval score. See calibration.md. |
| results/fit_teams.csv | One opening team per season. Prior passing, shooting and cross-player features plus forecasts and outcome per 100. See fit_study.md for scaling. |
| results/placebo_draws.csv and results/placebo_omit.csv | Each row is one league draw or one omitted participant group. Changes subtract keep error. Bias is signed. See placebo.md. |
| data/gafford.json | Contract ledger and annual dollar differences by option branch for Dallas and Washington. Future totals exclude the transaction season. Unknown payroll, rights and pick values remain unverified. |

The independent example ledger in results/returns.json uses one record per player and destination workload. Each retention, destination, home and away triple stores the point estimate and the lower and upper refit endpoints, in that order, per 100 possessions. The passing and strict arrays contain eligible return IDs at zero minimums. The file records hashes, cutoff, environment and seed. No later team outcomes enter this calculation.

## Dated comparisons

- [charges.csv](../data/charges.csv) has one row per covered player. Join on pid. Name, whole USD annual cap charge, URL and note describe the selected 2023–24 contract. A missing row means unknown. [Definitions](charges.md)
- [opening_audit.csv](../data/opening_audit.csv) has one row per team, opening game and matched prior player. Season is the starting year. Date and prior_date are game dates. Report and scheduled tip times are UTC. Review separates 93 candidate assignments from one conflict. A player may recur in another season. [Matching rules](opening_audit.md)
