# How much does team context matter for the Knicks?

At the February 7, 2024 cutoff, adding Cade Cunningham alone projects **−1.24 points per 100 possessions** for New York under the original assumptions. The estimate becomes **+0.14** when the player model uses only the part of each game’s margin left over after accounting for the two clubs’ season strength and home advantage. Alec Burks projects a gain in both calculations. The evidence does **not** establish that Cunningham would make New York worse or that Burks was the better player.

## Same rotation, different evidence

The example uses the adjusted [deadline rosters](roster_evidence.md), full availability and no outgoing package. Both calculations redistribute minutes proportionally. A rating is a fitted full-game coefficient. The change for New York accounts for how much a player plays and whose minutes he takes.

| Player | NY minutes | Original rating | After removing team context | Original NY change | NY change in stress test |
|---|---:|---:|---:|---:|---:|
| Cade Cunningham | 20.78 | −1.21 | +1.07 | −1.24 | +0.14 |
| Alec Burks | 13.76 | +3.56 | +5.29 | +0.55 | +1.30 |

New York has 18 listed players with 342.35 minutes of estimated workload before scaling to 240. For these additions the 48-minute ceiling never binds. Every incumbent gives up the same fraction of his minutes. The displaced minutes carry a weighted average rating of +1.654 originally and +0.748 after removing team context. Multiply the incoming rating minus that average by incoming minutes divided by 48. With proportional displacement, changing the incoming minutes alone can shrink or magnify the difference but cannot reverse its sign.

Of the 507 players on other adjusted rosters, 505 had recorded playing time. **92 of 505** NY add-only estimates switch sign. Seventy-five turn positive and 17 turn negative. The two players without prior minutes have a fixed zero coefficient and are excluded from this count.

## Why the sign changes

The original February estimator relates whole-game scores to how many minutes each player logged. Teammates often play in the same games. Players can inherit part of a club's success or struggles. Coaches also change minutes in response to the score. This model cannot observe who faced whom on each possession.

For this diagnostic, use all 3,213 regular-season games in the panel through February 6, 2024. Weight games with the original 365.25-day half-life. Fit a weighted least-squares model of home margin per 100 possessions using a constant and one indicator per team-season, +1 for home and −1 for away. Split every margin into the fitted club difference, home advantage and residual. Then apply the same player regression to each component, leaving all player minutes unchanged.

| Player | Club difference component | Home component | Residual component | Reconstructed coefficient |
|---|---:|---:|---:|---:|
| Cunningham | −2.28056 | −0.00042 | +1.07441 | −1.20658 |
| Burks | −1.73110 | −0.00051 | +5.29186 | +3.56025 |

The columns add before rounding because the regression is linear in its target. These are pieces of a fitted number, **not** estimates of how teammates caused performance. This stress test subtracts genuine contributions by players to their teams’ records along with shared context. It leaves the workload inputs intact and can overstate players whose minutes rose in favorable games. It differs from fitting a joint model with team effects. It also leaves Burks ahead on the fitted measure.

This exploratory check was prompted by the two examples. It has no independent forecast score, no matched refit interval and no role in selecting the primary model. The original weekly refits vary historical game weights only. They do not cover changes to the model itself. Never interpret the stress-test numbers as verified trade effects.

## Reproduce

After the [portable rebuild](../README.md), run `python context_check.py` inside the staged directory. The script filters the box panel before fitting. It requires the prior-data digest to agree with the adjusted roster run. It reads no post-cutoff results.

The independent calculation subtracts the away scoring equation from the home equation to get one row per game. Each player's feature is signed minutes divided by 48. The penalty on net player coefficients is 6. A constant feature of √2 gives a penalty of 3 on the implied home advantage. The direct sparse solve reproduces all 547 original coefficients and seven restored players within 0.000061. The script checks the component sum, orthogonality of the residual to the team model and complete normalized minutes.

`results/context_check.json` holds 554 player IDs, including six with no positive minutes. The original and adjusted lists overlap. The `ny.add_only` entries use just the 507 adjusted outsiders. Each entry reports minutes and changes under the original and residual-only specifications. The report includes environment versions and SHA-256 digests for the input ledgers, code and filtered training panel.

Python 3.13.9, NumPy 2.3.5, pandas 2.3.3, SciPy 1.16.3. Deterministic, no random draws. Filtered panel SHA-256 `69fa095110d7442297061715325b254be1e9f086a22ccfde211d0a428bbcba08`.
