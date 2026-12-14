# What would it take to trade Josh Hart?

The Knicks would need a player who can replace Hart’s contribution after minutes shift across the roster. On the adjusted February 7, 2024 snapshot, the model values keeping him at **+1.03 points per 100 possessions** versus dividing his minutes among the remaining Knicks. Washington gains **+2.00** from adding him outright, the largest estimate among 29 destinations. Neither number tells us what Washington would give up.

Once the other team sends a player back, the answer changes. Of 505 eligible one-for-one swaps, **only the Lakers’ Rui Hachimura** leaves both teams at or above their starting projections. The estimates are small enough that their signs change when historical games receive different weights.

| Team receiving a player | Change per 100 | Middle 80% of refits |
|---|---:|---:|
| New York receives Hachimura | +0.03 | −1.16 to +1.07 |
| Los Angeles receives Hart | +0.07 | −0.99 to +1.26 |

Neither side has a reliable edge here. These results cannot tell us whether the Lakers would agree or whether the exchange meets league rules.

## Three player questions

Each row uses the same historical cutoff and healthy availability. Retention compares keeping the player with replacing him internally. Destination gain assumes the recipient gives up no player. The final column counts swaps that clear zero for both teams on point estimates, followed by the count when both lower endpoints must also clear zero.

| Player and minutes at destination | Retention per 100 | Largest standalone gain | Eligible returns | Pass / stricter |
|---|---:|---|---:|---:|
| Josh Hart, projected | +1.03 | Washington +2.00 | 505 | 1 / 0 |
| Draymond Green, projected | +2.09 | Washington +2.59 | 506 | 1 / 0 |
| Ty Jerome, projected | −1.04 | Charlotte −0.49 | 507 | 0 / 0 |
| Ty Jerome, 32 | −1.04 | Washington −1.53 | 507 | 0 / 0 |

**Green.** The lone point-estimate match is Jrue Holiday. Golden State gains 0.01 and Boston gains 0.08 per 100. This exercise cannot tell us whether Green’s defensive organization transfers to a different roster. The model values each player through his estimated impact and the teammates whose minutes move.

**Jerome.** Even the highest-ranked destination has a negative estimate. Holding historical impact fixed and asking him to play 32 minutes increases the size of that estimated loss. More minutes can raise personal totals while the team projection falls. The result says little about how his skills might develop or change in another role. His Cleveland retention estimate stays fixed because the workload override applies only after a move.

## Reproduce the comparison

Open TradeLab.html, select Players and leave the roster basis on Dated adjustments. Use projected minutes, then try 32 for Jerome. Open Find returns across all 29 teams. Leave both minimums at zero and toggle the lower-end requirement. Selecting a return opens both rotations. The search excludes exchanged players with no prior minutes, resets availability and checks values before rounding.

The exercise covers the remainder of the 2023–24 regular season. It excludes salary matching, picks, contracts, negotiations and other transactions. A small difference between teams can come from different teammates losing minutes. The ranges vary weekly weights across 200 paired refits. No success probability has been estimated.

Run `python verify_returns.py` followed by `node test_engine.cjs` after rebuilding. The verifier uses historical player estimates and draws, reconstructs team membership from the evidence ledger, and independently normalizes minutes. It checks that no individual cap binds in these examples. The browser engine reproduces all 116 single additions, four retention scenarios and 2,025 two-team swaps including range endpoints. This is a calculation check using shared estimates. The alternative outcomes are unobserved.
