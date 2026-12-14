# One player for two at the February 2024 deadline

The same basketball threshold can yield very different results for two players who each had one qualifying one-for-one swap. No eligible pair met both teams’ zero minimums for Josh Hart. Seventeen pairs did for Draymond Green. None of those 17 kept both lower endpoints at or above zero.

| Outgoing player | Minutes at destination | All pairs | Eligible pairs | Both estimates ≥ 0 | Both estimates and both lower bounds ≥ 0 |
|---|---|---:|---:|---:|---:|
| Josh Hart, New York | Projected | 4,193 | 4,161 | 0 | 0 |
| Draymond Green, Golden State | Projected | 4,210 | 4,178 | 17 | 0 |
| Ty Jerome, Cleveland | 32 | 4,226 | 4,194 | 0 | 0 |

Among qualifying pairs, Golden State’s largest estimated gain came from receiving Al Horford and Jrue Holiday. Golden State gained an estimated **0.52 points per 100 possessions** and Boston gained **0.01**. Their respective middle 80% ranges were −0.76 to +1.74 and −1.56 to +1.62. Both include losses. The search says nothing about whether Boston would agree, contracts, legal eligibility or the chances of success.

## Independent calculation

The study covers the rest of the 2023–24 regular season. It uses the adjusted roster immediately before February 7, 2024 ET and assumes full availability. For each of the other 29 clubs, enumerate each unordered pair of its players once. Exclude a return when any of the three exchanged players lacks prior playing time. Other players stay in their rotations.

Compare each team with its own unchanged roster. Divide 240 minutes by relative workload, reserving 32 minutes for Jerome only on the receiving team. Verify no player would need more than 48 minutes. Sum minutes times impact divided by 48 and subtract the unchanged team’s sum. The fixed team prior cancels. Each of the 200 weekly refits uses the same draw index before and after the deal. Round individual draw inputs to hundredths, then take the 21st and 180th ordered changes for each side. Apply minimums to unrounded results.

## Reproduction

After the [portable rebuild](../README.md), run `python verify_pairs.py` inside the staged build directory. The script reads only the adjusted roster, player estimates and refits from `results/adjusted.json`, `results/rosters.csv` and `results/sensitivity.csv`. It uses the standard library and the CSV reader in `verify_returns.py`. No browser, fitted-model training or future scores enter this calculation.

The output in `results/pairs.json` includes the cutoff, refit seed 20240207, interpreter version and SHA-256 hashes of the inputs and verification scripts. It lists all counts, up to five highest-ranked passing returns by seller gain, and three eligible pairs per buyer. Sampling uses the first, middle and last pairs ordered by player IDs. Each side’s three numbers are the estimate, lower endpoint and upper endpoint. The verification shares the fitted player estimates with the app. It checks exchange arithmetic and cannot establish predictive accuracy.

Two isolated runs under Python 3.13.9 produced identical JSON. A separate check of the JavaScript search reproduced the counts, top five and 261 sampled pairs. The largest absolute difference across the sampled estimates and endpoints was below 0.000000000001 points per 100 possessions.
