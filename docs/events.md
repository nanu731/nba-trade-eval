# Retrospective ESPN event audit

Local diagnostics only. No forecast cutoff, model fitting, seed, tuning or future-use eligibility. Season is starting year. Completed type 2 games only, excluding Cup finals by UTC date. Prefer rotation files with plays when both caches cover an ID.

| Season | Cached games | With plays | Pass all checks |
|---|---:|---:|---:|
| 2023 | 1230 | 870 | 312 |
| 2024 | 1230 | 0 | 0 |
| 2025 | 1230 | 400 | 128 |

## Reconciliation

Across 2540 team games, mismatches against team totals are listed below. Score compares both reconstructed points and the final play scoreboard with the header. Individual rebounds exclude team rebounds. Turnovers include team turnovers.

| Field | Team games differing |
|---|---:|
| 2m | 4 |
| 2x | 53 |
| 3m | 5 |
| 3x | 326 |
| 1m | 2 |
| 1x | 1 |
| orb | 37 |
| drb | 25 |
| to | 30 |
| score | 11 |

0 games have clock reversals, 573 have scoring differences along the play path and 341 have at least one box or final discrepancy. Failures can overlap. All remain flagged in the export.

## Q4 sensitivity

Across all games with plays, 797 reached the moving boundary and 449 later fell below it. At each Q4 play check the pre-event margin against ceil(10 + seconds left / 48). A triggering basket affects subsequent events. Also check every post-event score for a crossing or recovery. Naive drops the tail after the first crossing. Restoration cancels every exclusion in that game, even if the lead grows again. Overtime stays in. These retrospective flags depend on later outcomes.

Among 440 games passing every check, 265 have events in the naive tail, 149 are restored and 116 still have exclusions. These games average 198.35 approximate possession groups for both teams combined, including overtime.

Counts below use only games passing all checks. The threshold changes the mix of retained events. No predictive ranking follows.

| Retained | 2M | 2 misses | 3M | 3 misses | FTM | FT misses | ORB | DRB | TO | eFG% | FTA/FGA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 25791 | 21341 | 11366 | 19890 | 15644 | 4470 | 9524 | 28854 | 12195 | 54.651 | 0.2566 |
| Naive | 23874 | 19826 | 10491 | 18240 | 14290 | 4054 | 8767 | 26638 | 11104 | 54.687 | 0.2533 |
| Restored | 24917 | 20654 | 10965 | 19112 | 15089 | 4292 | 9177 | 27836 | 11710 | 54.680 | 0.2562 |

## Scope and reproduction

Each row is a selected event, keyed by game_id and source sequence. Shot codes use point value and m for makes or x for misses. Team rebounds are separate because dead balls can occur between free throws. Defensive rebounds identify the preceding offense. Margins are relative to that offense.

poss_proxy is an approximate within-game grouping for inspection. It joins offensive rebounds and same-clock and-ones, resets on team changes, makes, turnovers, defensive rebounds and period boundaries, and leaves flagged special free throws unassigned. Unmarked retained balls, jump balls, dead-ball rebounds, score corrections and trips without shots or turnovers can cause errors. Do not use these groups as validated possession denominators. Smooth weighting, lineup validation and independent source reconciliation remain open.

Run `/opt/anaconda3/bin/python events.py` from the project root. Python 3.13.9, pandas 2.3.3, PyArrow 21.0.0. Each selected raw file has a SHA-256 in the export. SHA-256 of their sorted concatenated hex digests is `3b6bcfc60a6f7bdb65bd9423d7a1b30cb5d566e7c74b0aa45b981ed9da34e637`.
