# Prospective opening test for 2027–28

## Registered protocol v1

No live predictions or outcomes exist for this test yet. The protocol tests the ability to forecast observed team net ratings from preseason evidence. The prior 2025–26 comparison was already inspected. The 2026–27 season is in progress at registration and cannot serve as an unseen target. Use that season as history only after it has finished.

- Use the archived 2021–22 through 2025–26 regular-season panel unchanged, plus a separate complete 2026–27 regular-season extension. Use the same possession estimate and 240-minute normalization in the [data dictionary](DATA_DICTIONARY.md). No target-season games, inactive lists inferred from opening boxes, transactions learned later or retrospective edits may enter the forecast.
- Use ESPN player IDs from the 30 full club roster listings captured during September 30, 2027 UTC, including inactive players. The basketball cutoff is October 1, 2027 at 00:00 UTC. Seal once during October 1 UTC, before any regular-season game. Verify the schedule independently before sealing. If the season has already begun, the window is missed, the league format changes, or complete rosters cannot be documented, report the missed protocol. Do not backfill it.
- Lock the two existing rules. The reference is 65% of the prior team's net rating. The challenger fits the direct six-month ridge with penalty 12 and a home intercept using past regular-season games. Project each player's minutes when used with a 120-day half-life and two appearances of prior weight at 12 minutes. Allocate 240 minutes in proportion to those estimates, capped at 48 each. Unseen players receive zero impact. Center the challenger over 30 teams. Everyone starts available. No recalibration, tuning or alternate model selection.
- After June 30, 2028 UTC, compare those frozen predictions with full 2027–28 regular-season outcomes. Require 82 games per team, 1,230 distinct games, matching opponents and shared possessions. Net rating equals 100 times total point differential divided by total estimated possessions. Every team counts equally. Use RMSE as the primary score, plus MAE, signed forecast error and paired squared-error differences. Record both models regardless of the result.
- A challenger reduction below 0.10 RMSE leaves the reference preferred, including any loss. A reduction of at least 0.10 earns further replication only. A single season cannot establish statistical superiority, reliable trade effects or healthy-only accuracy. Leave the historical app unchanged.

## Operating instructions

These are future manual commands, separate from the historical rebuild. Run them in the staged directory using the pinned Python environment. Store the new inputs and outputs privately. Never put a future outcome file in the forecast directory. No regular-season score or forecast was produced for this protocol during development.

**Before the cutoff.** Independently verify the start date, every regular-season game in the extension, and each complete roster against the archived sources. Keep dated source captures and their hashes with the inputs. Resolve identity conflicts and provider revisions before sealing. File checks alone cannot verify that a roster is true or complete.

| File | Required contents |
|---|---|
| `data/boxes.parquet` | The exact historical panel already checked by the build. Its SHA-256 is pinned in the harness. |
| `extension.parquet` | Completed 2026–27 regular season only, one row per player-game. Use the panel schema and the same team codes and possession convention. Required fields are the nine game fields below plus pid, minutes, fg3a, ast, oreb, dreb, tov, fta, stl, blk and fga. Use integer player IDs and normalize team minutes to 240. |
| `rosters.csv` | Exactly team, pid, name, pos, captured_at and source_url. Use ESPN club codes, unique positive integer ESPN IDs, names, positions, timestamps in YYYY-MM-DDTHH:MM:SSZ format and HTTPS source URLs. Include each listed player once. The capture date must be September 30 UTC. |
| `outcomes.parquet` | For scoring only. Use one row per team-game, two per game, in 2027–28. Required fields are season (starting year), date (Eastern YYYY-MM-DD), game (ESPN ID as text), team, opp, home (Boolean), score, against and poss. Use the same estimated possessions for both sides. |

**During the seal window.** The console prints the SHA-256 of the exact JSON file. Record the digest in a separate timestamped private record before opening day. Retain the original prediction file and the exact source revision. Independent retention matters because a local clock and a read-only file cannot prove the creation date or prevent someone creating another file elsewhere.

```sh
python prospective.py seal --history data/boxes.parquet \
  --extension extension.parquet --rosters rosters.csv --out opening-2027.json
```

**After the target regular season.** Use the previously archived digest as the value of FORECAST_SHA256. Do not derive the expected digest from a file presented after the games. The scorer checks the digest, registered model, script, protocol and seal window before opening outcomes. The first game must be on a later calendar date than the seal. To avoid same-day timing ambiguity, an earlier or same-day opener invalidates the study.

```sh
python prospective.py score --forecast opening-2027.json \
  --expected "$FORECAST_SHA256" --outcomes outcomes.parquet --out observed-2027.json
```

Both commands create a new file exclusively with read-only permissions by default. Never delete an unsuccessful seal to substitute an improved forecast. Record invalid attempts and missing data in the study log. The report gives challenger minus reference changes, so negative values favor the player model. The test uses no random seed.

## Offline rehearsal

Run `python -m unittest test_prospective` in the staged directory. Every test uses synthetic fixtures. Only in the tests are the clock and historical digest replaced. The rehearsal checks complete scheduling, paired scores, normalized minutes, timestamps, season isolation, duplicate IDs, missing data, checksum mismatch, write-once files and distinct forecast and score windows. It cannot establish the accuracy of a future prediction.

Use canonical zero-padded dates (YYYY-MM-DD). Enter ? for an unknown position. Blank positions are rejected.
