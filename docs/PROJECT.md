# New NBA Metric

Can a team improve by trading a player, which destination values him most, and what return would justify the deal? Build a reproducible $0 forecasting model with team-specific metrics and an interactive NSL Analytics application.

Primary outcome is one regular season of team net rating under healthy availability. Compare realistic keep and trade rotations for both teams. Report retention loss, destination gain, full transaction change, uncertainty and feasible alternatives. Distinguish a player's personal production from team benefit. Test whether role and fit add predictive information beyond talent and minutes.

Use Green and Hart as hypotheses about retention and Jerome as a role-expansion example. Never tune to those stories. Compare all destinations as hypothetical fits. Require documented feasibility for actionable deals. Add deadline, playoff, market, contract and draft views with separate evidence. Publish negative findings where warranted.

Success requires a clean free rebuild, forward tests against simple forecasts, documented uncertainty, and a usable interactive comparison. The unseen alternative remains estimated.

## Private study status · December 13, 2026 ET

Trade Lab v4 answers the basketball part of the question with a one-season comparison or a separate historical deadline window. Players compares internal replacement, 29 destinations and returns that meet both teams’ minimums. Trade lab explains the rotation changes and break-even return. Deals and Backtest preserve the original replay. The app compares one- and two-player returns, shows 2023–24 annual charges where documented and offers an opening roster sensitivity check. Neither the shared-game test nor the expanded roster reduced error. The next unseen evaluation requires future inputs. Unknown legal feasibility, unobserved bids, roster gaps and limited validation preclude actionable recommendations or public release. See ROADMAP.md for current owners and DECISIONS.md for the unchanged scope.

The private Python implementation lives at [nba-trade-eval](https://github.com/nanu731/nba-trade-eval). See the repository README for the build and the roadmap for open research questions.

### Testing role changes

Hold a player’s projected minutes fixed and vary who gives up playing time. Compare the original deadline rating with separate [team context](context_check.md) and [prior production](box_prior.md) checks. A sign reversal across rotations or models is evidence of sensitivity. The studies do not identify an individual causal effect. The prospective comparison remains unchanged.
