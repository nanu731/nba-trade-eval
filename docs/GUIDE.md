# NBA Trade Lab v3

Open **TradeLab.html** in a browser. The file includes all calculations needed for the interactive views and works offline. The source links open external sites only when selected. This is a private historical study. No paid service or inference server is required.

See **CASES.md** for worked comparisons of Hart, Green and Jerome.

## Try a trade

1. The February 2024 view opens with New York and Detroit. Dated adjustments change New York’s projection to **+1.39** points per 100 possessions. Detroit’s is **−1.29**. Switch to **Original replay** to reproduce +1.34 and −1.29. Open **What drives the change?** for minutes, outgoing contributions and the return each team needs to break even.
2. **Players** starts with Josh Hart. His projected value to New York over internal replacements is +1.03 per 100 in the adjusted scenario. Washington gains the most from simply adding him (+2.00). A swap also costs the buyer a player. Open **Find returns for Josh Hart**. With both minimums at zero, one of 505 eligible swaps passes. Selecting Rui Hachimura shows +0.03 for New York and +0.07 for the Lakers. Neither team clears zero throughout the central refit range. Test the lower ends with the checkbox.
3. Choose Cleveland’s Ty Jerome at 32 minutes. Compare his projected personal totals and team margin separately. The workload carries into a swap. Try Golden State’s Draymond Green as another case. No named player gets a special adjustment.
4. **Active** takes a player out of both rotations. **Minute changes** shows who absorbs the playing time. In **Link a second trade**, a delay of 100% leaves no time for the follow-up to contribute.
5. **Deals** preserves the original February replay. Detroit’s change across all deadline transactions is about −0.26. Adding that to the isolated result would double count the transaction. Explore the Knicks–Pistons pick scenarios or the Dallas–Washington contract option.
6. Choose an opening snapshot for a full regular season. Changing snapshots clears the deal and workload. **Backtest** remains fixed throughout.

## Compare packages

In **Players**, select Golden State and Draymond Green on the adjusted February roster. Open **Find returns for Draymond Green**, choose **Two players**, leave the minimums at zero and select **Zoom to matches**. Read Golden State’s change across the chart and the buyer’s change vertically. The table gives the same comparisons in text. Choose a pair to inspect the rotations.

With the default workload, 17 of 4,178 eligible pairs clear both minimums. Require both lower endpoints to clear zero and none remain. Turn the checkbox off and change the ranking to see what each team would prefer. Only 315 eligible pairs have complete contract figures. Either cost limit excludes all unpriced returns. A limit of zero allows the team to save money or break even. These limits apply to the annual charges of exchanged contracts only.

For the 2023–24 or 2024–25 opening, choose **Add pregame candidates** to test missing names. Reports were available after October 1. The alternative assumes all candidates can play. The original evaluation stays fixed in **Backtest**.

## What the model earned

The one-season player model beat the baseline in development but missed in the last historical season. Keep 65% of prior net rating as the statistical reference. The interactive model makes the roster comparison possible, with no demonstrated superiority in the last season. At the 2024 deadline, the recorded moves reduced RMSE by 0.062 beyond the unchanged-roster projection. That is a single historical comparison. Neither team’s alternative season is observable.

The ranges vary historical game weights only. They understate uncertainty for players with limited data. Rosters start from box listings. The adjusted February roster addresses 32 earlier departures, including three transfers, and restores seven missing players. Incomplete listings remain possible at every date. Estimates assume availability and fixed per-minute impact, and do not test chemistry or identify a fair market price. No suggested deal has certified salary matching, legality or complete contract coverage. The Knicks–Pistons example illustrates one accepted price.

## Rebuild and check

Start with the [README](../README.md) setup. The entry point is rebuild.py in the repository root. It stages the scripts, browser files, tests and registered protocols into a fresh, flat directory. Study notes refer to paths inside that directory. Run individual scripts from there after the build. The two supplied summaries are stored under data in Git and copied to results in the build.

```sh
python rebuild.py --portable --out build
(cd build && node test_engine.cjs)
cmp TradeLab.html build/TradeLab.html
```

For a second run, choose a new output name. Byte identity was checked on the locked macOS environment. Other numerical libraries can yield small differences. Inspect the numerical checks and build/build.json for actual run details.

## Browser checks

With Playwright and Chromium installed, run `node build/smoke.cjs`. The test opens the freshly generated HTML at 320, 375, 768 and 1280 pixels. Set BROWSER to the executable path to use an existing Chromium installation. Browser checks are optional for rebuilding.

## Original archives

The portable mode verifies the stored box panel, draft summary and playoff summary. The original archive run additionally reconstructs those sources, events and the availability diagnostic. Use `python rebuild.py --diagnostics --out build-full` with the archives documented in [SOURCES.md](SOURCES.md). The raw cache, private draft windows and injury report history remain outside Git.

The independent verification scripts check numerical consistency. The last season has already been evaluated. Do not reuse it for tuning or present it as a new unseen test.
