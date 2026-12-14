# How far do missing opening names move the forecasts?

## Design recorded before scoring

Keep all original estimates and evaluations frozen. Use the 2023–24 and 2024–25 development years only. Compare each season’s unchanged opening forecast with a sensitivity that restores **all** nonconflicting candidates identified by opening_audit.py. No selection by player reputation, later playing time or forecast accuracy. Membership uses retrospective opening listings and pregame reports. These reports occur after the October 1 basketball cutoff. This is a conditional historical exercise.

Fit the original six-month direct player model on preceding regular seasons only. Apply the original projected minutes rule to all listed players plus candidates and center across the 30 teams. Use the existing 200 refits per year with seeds 20231001 and 20241001. Estimate impact and workload for every restored player from prior games. Assume full availability in both scenarios. No diagnoses or actual opening minutes are used. Require the original forecasts and refits for unchanged players to agree with the frozen implementation.

Score only after generating both forecasts for each year. Report equal-weight season net rating RMSE, average and maximum absolute changes in team estimates, and yearly and pooled results. A better result cannot justify changing the primary model. A worse result cannot establish that any player should be removed. Coverage is incomplete and the actual outcome includes missed games. Reports identify potential team membership, without proving it. Recentring shifts some clubs with no additions. Neither 2022–23 nor 2025–26 receives an alternative roster.

## Results

Adding all 93 candidates increased pooled RMSE from 4.355 to 4.488 in 60 development team-seasons. The mean absolute forecast shift was 0.34 points per 100 possessions. This scenario gives a full rotation role even to players who may have been unavailable. Its error against realized results cannot identify a healthy roster's true strength.

| Opening year | Candidates | Original RMSE | Expanded RMSE | Largest absolute rating shift |
|---|---:|---:|---:|---:|
| 2023–24 | 44 | 4.479 | 4.500 | 1.58 |
| 2024–25 | 49 | 4.227 | 4.475 | 2.19 |

Run `python opening_audit.py` and `python opening_sensitivity.py` inside a staged build. The output JSON contains the input hashes, seeds, player additions, league-centered net ratings and summaries. The companion CSV lists both forecasts for every team. The interactive app keeps the original opening rosters by default. Change Roster basis to explore pregame candidates. Coverage and source limitations are in [the roster audit](opening_audit.md).
