# February 2024 trade comparisons

The explorer covers all 19 entries in the local [February 7–8 ledger](deadline.md). The 40 team appearances span 22 clubs. Seventeen deals involved 46 signed players, including two three-team transactions. Two deals involved only rights, picks or cash. All 28 nonplayer rows retain the recorded bundles and their sources.

## Reading the numbers

Each comparison starts with the same February 7 pregame roster estimate and uses the February 9 through regular-season-end horizon. Net rating is points scored minus points allowed per 100 estimated possessions. Everyone starts available. Transfers immediately trigger a fresh allocation of 240 minutes. The team anchor and player estimates stay fixed.

| JSON field | Interpretation |
|---|---|
| `keep` | No deadline moves |
| `after`, `delta` | Apply just this package’s signed-player transfers together. Delta equals after minus keep. |
| `full`, `fullDelta` | Apply every signed-player transfer across both dates together. Full delta equals full minus keep. |
| `incoming`, `outgoing` | Signed players for this package only |
| `players`, `assets`, `sources` | Transfers by sending and receiving team, with the reported consideration and source links |
| `linked` | Other packages sharing the identified Oklahoma City pick |
| `legality` | Unknown throughout. Historical execution does not certify independent reconstruction. |

For example, Detroit’s projected net rating starts at −8.28. The New York package alone takes it to −9.58, while the combined deadline roster projects at −8.55. Adding individual changes would reuse minutes and can yield a different answer. A club outside a selected deal has no isolated change. Only participating clubs appear in that deal’s table.

A rights-only move has zero immediate rotation change. Its economic value remains unestimated. The same 2024 first-rounder appears in the Oklahoma City to Dallas swap and the Dallas to Washington Gafford package. Both rows share one `assetId` and mark Washington as the final holder at this deadline. Isolating the Gafford player exchange assumes the necessary pick is available. Other assets are directional text bundles, without a comprehensive ownership ledger. No later pick outcomes, waivers, roster cuts, salary savings or re-signing decisions enter the estimates. The availability, tactical fit, contract and source limitations in [deadline.md](deadline.md) and [financial.md](financial.md) still apply.

## Rebuild and checks

From the project root, after generating the frozen replay, run

```sh
/opt/anaconda3/bin/python packages.py
/opt/anaconda3/bin/python -m unittest -v test_packages
```

The exporter compares all 30 combined projections with the replay and rejects missing or mismatched teams. Five tests check ledger coverage, independent proportional calculations across every team in each scenario, pass-through pick terms, independence from observed outcomes and malformed inputs. No model fitting, randomness, forecast error changes or new holdout evaluation occurs. Local run used Python 3.13.9, NumPy 2.3.5, pandas 2.3.3, SciPy 1.16.3 and scikit-learn 1.7.2.

| File | SHA-256 at verification |
|---|---|
| `data/trades.csv` | `810f60d941c3ff188792749c1f2124c9a6872ab30ad25ac7524d5c1a98b630ae` |
| `results/replay.json` | `d950985cf4b872cd50bd63d024072189d2d45c74a2a25754568c1ed0d7025ebc` |
| `results/packages.json` | `23bbfb41d829abd19e72cc1499550573c84b9847cabf62e9da68d7574c80703c` |
