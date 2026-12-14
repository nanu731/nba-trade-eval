# NBA Trade Eval

**Would both teams improve if they made the trade?** NBA Trade Eval compares two rotations for each team, estimates who absorbs the minutes and searches all 29 destinations for a return that meets both teams’ needs.

[Open the offline app](#run-the-app) · [Player examples](docs/CASES.md) · [Methodology](docs/METHODOLOGY.md) · [Validation](docs/verification.md) · [Limitations](docs/LIMITATIONS.md)

![Trade Lab comparing the Knicks and Pistons at the February 2024 deadline, with estimated changes of +1.39 and −1.29 points per 100 possessions](docs/preview.png)

## Whose minutes does Cade Cunningham take?

The original February 2024 model gives Cunningham a rating of −1.21 and Alec Burks +3.56. It infers ratings from whole-game margins and minutes. Teammates who usually play together can share credit or blame.

Give Cunningham 20.8 minutes in New York without sending anyone back. If every Knick loses the same share of playing time, the model projects **−1.24** per 100. Take Evan Fournier’s and Malachi Flynn’s projected minutes first and the same model projects **+0.31**. The second refit range runs from −0.66 to +0.94. Both are hypothetical rotations.

Try **What if · Cade Cunningham to NY** in the trade menu. Compare [role settings](docs/GUIDE.md#test-a-players-role), [team context](docs/context_check.md) and [earlier box stats](docs/box_prior.md). The evidence cannot establish that the Knicks would be worse with Cunningham.

<details>
<summary>Compare the four estimates at the same minutes</summary>

![Cunningham on the Knicks with Fournier and Flynn giving up minutes first. The four estimates range from −0.63 to +1.22.](docs/role.png)

</details>

## A trade for Josh Hart

On the adjusted February 7, 2024 rosters, keeping Hart is worth an estimated **1.03 points per 100 possessions** to New York compared with distributing his minutes among teammates. Washington gains the most from adding him outright at **+2.00**. What happens when the other team has to give up a player?

Only one of 505 one-for-one swaps with prior minutes for both players leaves both teams ahead on the point estimates.

| Team | Receives | Net rating change | Middle 80% of refits |
|---|---|---:|---:|
| New York Knicks | Rui Hachimura | +0.03 | −1.16 to +1.07 |
| Los Angeles Lakers | Josh Hart | +0.07 | −0.99 to +1.26 |

Both ranges cross zero. Changing the weights assigned to past games can erase either small gain. [Compare Hart, Draymond Green and Ty Jerome](docs/CASES.md).

## What if the other team offers two players?

Using the same February rosters, we checked every pair from each potential buyer. Both teams had to break even in points per 100 possessions. The last column applies the same test to the low end of each team’s refit range.

| Player offered | Eligible pairs | Both estimates pass | Both lower ends pass |
|---|---:|---:|---:|
| Josh Hart | 4,161 | 0 | 0 |
| Draymond Green | 4,178 | 17 | 0 |
| Ty Jerome at 32 minutes | 4,194 | 0 | 0 |

Among the 17 qualifying returns for Green, Al Horford and Jrue Holiday gave Golden State the largest projected gain (**+0.52**). Boston barely broke even (**+0.01**). Golden State would take on about **$24.5 million** in additional annual charges under the selected contract figures. Either estimate could turn negative. Trade legality and willingness remain unknown.

[Pair calculations](docs/pairs.md) · [Contract sources and incentives](docs/charges.md) · [Walkthrough](docs/GUIDE.md)

<details>
<summary>See the 17 returns for Green on the chart</summary>

![Golden State's estimated change on the horizontal axis and the buyer's on the vertical axis. Seventeen two-player returns clear zero for both.](docs/returns.png)

</details>

## Run the app

Download the repository or clone it, then open [TradeLab.html](TradeLab.html) locally in a browser. All calculations run on your device. No server, API key or Python installation is required to explore the app.

| View | What you can do |
|---|---|
| **Trade lab** | Build both sides, change availability, trace redistributed minutes and inspect the break-even return. |
| **Players** | Compare 29 destinations, set a new workload and screen one or two players against each team’s minimum gain and cost limit. |
| **Deals** | Replay 19 historical transactions and explore two contract examples. |
| **Backtest** | Compare forecasts with observed results and inspect the sensitivity checks. |

## How the model works

The Python pipeline uses 6,150 regular-season games from 2021–22 through 2025–26. Each forecast limits basketball evidence to games before its cutoff. The opening scenarios cover a full regular season. The February 2024 scenario covers the remaining regular season.

1. Estimate player impact with regularized regression and give recent games more weight.
2. Allocate 240 minutes per team under a 48-minute player cap, then reallocate them after each move.
3. Compare the projected net rating of each new rotation with its keep scenario. Repeat with 200 paired refits to show sensitivity to historical game weights.

The app defaults to healthy availability. It cannot verify an unobserved alternative season, team willingness, tactical adaptation or salary-cap legality. [Read the scope and evidence limits](docs/LIMITATIONS.md).

## Historical performance

Root mean squared error measures team forecast error in points per 100 possessions. Lower is better.

| Regular-season sample | 65% of prior team rating | Player model |
|---|---:|---:|
| Development · 2022–23 through 2024–25 | 4.213 | **3.979** |
| Previously evaluated · 2025–26 | **5.123** | 5.165 |

The player model led in development. The simple baseline did slightly better in the last historical season. Adding a passer–shooter interaction also failed to reduce development error. The baseline remains the reference for forecast accuracy.

[Experiment register](docs/EXPERIMENTS.md) · [Test protocol](docs/protocol.md) · [Calibration](docs/calibration.md) · [Deadline controls](docs/placebo.md)

Two further tests on the 2023–24 and 2024–25 development seasons raised forecast error. We kept the original model. See [shared game experience](docs/continuity.md), [missing opening players](docs/opening_audit.md) and [roster sensitivity](docs/opening_sensitivity.md). The [2027–28 forecast protocol](docs/prospective.md) has only been tested on synthetic inputs.

## Reproduce the study

Use Python 3.13 and Node.js 24. Run from a fresh clone with an unused output directory.

```bash
git clone https://github.com/nanu731/nba-trade-eval.git
cd nba-trade-eval
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python rebuild.py --portable --out build
(cd build && node test_engine.cjs)
```

The build verifies input hashes, reruns the forecasts, executes 54 Python tests and writes the app and a run manifest to `build/`. The Node check compares the rebuilt JavaScript calculations with Python results, including 2,025 one-for-one swaps, counts across 12,533 eligible pairs and detailed results for 261 sampled pairs. [Reproduction guide](docs/GUIDE.md) covers browser tests and the separate archive rebuild.

## Repository guide

| Location | Contents |
|---|---|
| [src](src/) | Python models, transaction ledgers, validation and HTML export |
| [web](web/) | Browser calculations, controls, templates and styles |
| [tests](tests/) | Python tests, numerical comparisons and Playwright scenarios |
| [data](data/) | Processed panel, source manifest, transaction evidence and two frozen summaries |
| [docs](docs/) | [Data dictionary](docs/DATA_DICTIONARY.md), [sources](docs/SOURCES.md), [review](docs/REVIEW.md) and [roadmap](docs/ROADMAP.md) |

## License

Copyright © 2026 Narayan Lekhi. Original software is available under the [MIT License](LICENSE). Third-party data and league materials retain their own terms. This private research repository does not grant redistribution rights to those materials.
