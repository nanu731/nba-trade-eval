# Trade Lab data and reproducibility

## Build the historical app offline

From the project directory on the development Mac, run the command below. It needs the existing source archives listed here. There is no network request, paid service or deployment.

```sh
/opt/anaconda3/bin/python rebuild.py --diagnostics
```

The command prints its new working directory at startup. A successful run ends with `PASS` and the path to `build.json`. Open the adjacent `TradeLab.html`. Use `--out /path/to/new-directory` to choose a location. Existing directories are refused. Rebuilding does not update the original project outputs.

The default build checks the source hashes, imports the box panel, runs the separate playoff benchmark, reconstructs the deadline and opening forecasts, generates weekly sensitivity refits, checks the ledger and exports the offline app. It reproduces the already scored 2025–26 check from the frozen specification. It does no model selection. It checks eight recorded RMSE values to 1e-7 after scoring. The build log records input and output SHA-256 values, software, seeds, cutoffs, commands, elapsed times and errors. Keep this log local because its arguments include local paths.

The optional `--diagnostics` flag also reproduces the availability, rotation, independent audit and event reports. The `--panel data/boxes.parquet` shortcut accepts only the exact prior panel. It bypasses raw summary verification and still requires the April scoreboards and private draft file. With diagnostics, event reconstruction also requires raw summaries.

### Environment

Use Python 3.13.9. The macOS arm64 Conda lock includes the native libraries and SHA-256 values for all 81 package archives. The commands below install from the existing local package cache, using a fresh environment and cache directory. Run in a separate shell to scope the temporary settings.

```sh
work=$(mktemp -d)
sed -E 's|https://repo.anaconda.com/pkgs/main/[^/]+/|file:///opt/anaconda3/pkgs/|' requirements-osx-arm64.txt > "$work/local.txt"
export CONDA_ENVS_PATH="$work/envs" CONDA_PKGS_DIRS="$work/pkgs" CONDA_NO_PLUGINS=true
HOME="$work" /opt/anaconda3/bin/conda create --prefix "$work/envs/trade" --solver classic --no-default-packages --offline --yes --file "$work/local.txt"
"$work/envs/trade/bin/python" rebuild.py --diagnostics --out "$work/run"
```

The portable `requirements.txt` pins Python dependencies. Native memory layout, numerical libraries and Parquet encoding can vary across platforms. Only the locked Mac environment has been tested for byte equality. The build rejects a changed panel even if it might be numerically equivalent. This is a local reproduction with archived inputs. A fresh public download cannot promise the original vintage.

### Reproduction check

The Dec 14, 2026 UTC check started with an empty output directory, a new Conda environment and the original cache. The full pipeline completed in 46.6 seconds after environment creation. All 15 unit tests and the independent numerical audit passed. All 6,150 wrapper digests, both Parquet outputs, the eight error checks and the model result files matched. The regenerated QA file differs because the frozen run skips unrelated inputs and records two additional minute diagnostics. A separate test altered a single wrapper by one newline. Frozen ingestion rejected it before writing a panel or changing the manifest.

The Conda lock SHA-256 was `e7659893ea5437a9c92fe7914dca336c35c9d0cd39acabcff6592a1375bae224`. The panel SHA-256 was `7b340d92d3ee619050d5b8c19f700d6519f607bf527b88647f6db85764f1199a`. Reproducing the same inputs and outputs verifies implementation consistency. It does not establish forecast accuracy on new seasons.

## Admitted for local retrospective analysis

All sources below were available in existing local files at zero incremental cost. Exact knowledge times at the historical forecast dates, licensing for third-party data and redistribution rights remain unverified. Keep the raw files, row-level exports and app private pending a rights review. Use only pre-cutoff games for estimation. Later rosters, transaction terms and schedules have the distinct uses described below.

| Source | Coverage and use | Vintage and checks |
|---|---|---|
| ESPN NBA summaries | `--cache` defaults to `~/Documents/GitHub/nba-match-predictor/data/cache`. The manifest stores the precise summary URL, relative path, retrieval time and wrapper SHA-256 for each of 6,150 games across 2021–22 to 2025–26. | Retrieved Nov 5–8, 2026 UTC. The original scan excluded 121 out-of-scope files. Frozen replays load only manifest entries, so the exclusion counter is empty. All 150 team-seasons have 82 games. See DATA_DICTIONARY.md for missing lines. |
| ESPN NBA April scoreboards | Files `espn_202404.json` and `espn_202504.json` under the same cache. The first four games in each first-round series are evaluation targets. | Retrieved Nov 4, 2026 UTC. Exact URLs, hashes, schedule overlaps and regular-season cutoffs are in `results/playoffs_run.json`. See playoffs.md. |
| February 2024 trade terms | `data/trades.csv` contains the source URL for each signed player or directed bundle. Waivers are excluded. These are retrospective interventions. | Sources consulted Dec 14, 2026 UTC. See deadline.md and packages.md for conflicts, unresolved cash, rights and conditions. See financial.md and `data/finance.json` for the separate New York–Detroit case. No legality certification. |
| NSL draft study | `--draft` defaults to `~/Documents/GitHub/nba-draft-success/data/private/.source-player-windows.csv`. The original study joins Basketball Reference draft records with BBall Index production. Of 660 four-year windows for 2009–19, 650 pass completion, eligibility and nonmissing WAR checks. | The Nov 4, 2026 analysis uses a provider snapshot retrieved Oct 23. Exact upstream URLs and dates are in that project's `data/processed/provenance.json` (SHA-256 `35f7af11d319585c7ab85d169386044fc708169e1635fd791e4e2245fea03e93`). Mature cohorts limit horizon leakage. Historical WAR revisions remain possible. No raw provider file is copied into the build. |
| SportsDataverse injury reports | `--history` defaults to `~/Documents/GitHub/nba-match-predictor/data/availability_history.csv`. Evaluation only. Reports exist for 908 of 922 team-games. | Local extract refers to the Nov 5, 2026 UTC retrieval. The archive URL, source hash, local hash and selection limits are in healthy.md. |
| ESPN play events | Same summary cache. Coverage is incomplete. See events.md for season counts, discrepancies and exclusions. | Diagnostics only. Each selected game retains its own wrapper digest. Reconstruction relies on a separate cache scan. |

`rebuild.py` records expected SHA-256 values for the input manifest, panel, trade ledger, both scoreboards, player windows and availability extract. A mismatch stops the reproduction. Locate the original file or use the verified panel shortcut for missing summaries. Missing draft or scoreboard archives block this exact build. To examine a newer ESPN vintage separately, `python ingest.py --download` writes to `data/espn_recent/` and preserves the original manifest and panel. It requires external access and is outside this offline workflow.

## Other candidates pending verification

| Candidate | Intended use | Required checks |
|---|---|---|
| [NBA data archive](https://github.com/ramirobentes/nba_data) | Historical events and boxes | Partition completeness, revisions, coordinate gaps, permissions |
| [pbpstats](https://github.com/dblackrun/pbpstats) | Possession reconstruction cross-check | Event corrections, source availability |
| [nba_api](https://github.com/swar/nba_api) | NBA statistics and tracking | Endpoint access, missing games, permitted reuse |
| [NBA](https://www.nba.com/) | Transaction and box verification | Timestamped tracker, roster history |
| [NBPA](https://nbpa.com/cba) | Applicable labor agreement | Effective dates, exceptions, historic rules |
| [NSL draft project](https://www.nslanalytics.com/projects/nba-draft-success/) | Four-year WAR by slot | Refit only mature cohorts available at cutoff, underlying rights |
| [Engelmann article](https://www.roycewebb.com/p/how-to-build-an-nba-player-metric) | Methodological reference | Independent implementation |

Still needed: historical salaries, options, pick protections, availability and full roster snapshots. Compare free dated DARKO, BPM, EPM or LEBRON only if accessible and reproducible. Build local regularized adjusted plus-minus as a baseline. No paid dependency.

Before admission log exact URL, provider, data vintage, retrieval UTC, earliest knowledge date, seasons, missingness, checksum, license, redistribution permissions, fallback and cost. Verify access and redistribution separately. No dataset cleared for public redistribution here.

## Second private build

- roster_evidence.md and the two roster CSVs record the event, club, dated source and limits of each change. They combine transaction ledgers, club releases and league reports. The February 7, 2024 ET cutoff is exclusive for historical features. Review dates and source dates are separate. Inputs include retrospective records. Publication vintages and reuse rights are incomplete.
- gafford.md and data/gafford.json document Dallas, Washington and Oklahoma City. Team announcements establish the linked legs. The retrospective contract ledger supplies scenario amounts. These records describe an intervention. They never enter a player's fitted impact or guarantee a trade would be legal.
- The calibration, fit and placebo studies use the existing box panel and frozen intervention list. Hashes, cutoffs and seeds are in the study records listed in EXPERIMENTS.md. The portable run reads the panel and two frozen tables, results/draft.csv and results/playoffs_metrics.csv. The full run independently regenerates both tables and checks the same SHA-256 values. No new paid data or external service is required.

The first cache inventory, data/boxes_qa_discovery.json, records 121 out-of-scope records. The frozen run reads only the 6,150 admitted summaries and writes data/boxes_qa.json. The portable run writes only the verified panel hashes to its temporary QA file. The manifest and panel hashes are identical across these modes.

## Additional historical checks

[Annual charges](charges.md) documents the contract selection, source links, incentive sensitivity and missing amounts. [Opening audit](opening_audit.md) records pregame report coverage, prior-player matching and the conflicting waiver. The portable build pins both processed ledgers by SHA-256. The archive build can repeat the report extraction. No report text or medical detail is required in the portable build.
