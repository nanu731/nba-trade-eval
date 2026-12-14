# Roadmap

Version 4. The private historical app and cached-site preview pass the checks below. No public release. The current panel supports 2021–22 through 2025–26. The last historical season has already been scored. Do not reuse it for tuning or describe it as untouched.

1. 01 and 03 inventory free sources and freeze the validation protocol. 06 independently checks leakage and reserves unseen evaluation periods.
2. 02 reconstructs one historical deadline. 05 verifies date-specific transaction constraints. 04 scores simple forecasts. 06 repeats from a clean environment. Record all gaps before scaling.
3. Extend to all comparable history. 04 and 05 compare role, interaction and rotation models. 06 audits before opening final holdouts.
4. Validate linked trades, contracts, draft assets, playoff and market estimates independently. Withhold unsupported claims.
5. 07 builds accessible comparisons. 08 integrates with NSL, checks mobile, performance and zero-cost deployment. 06 reproduces published results. 00 reviews scope and release.

Proposed local stack: Python, Parquet, DuckDB, NumPy, pandas, SciPy, scikit-learn, statsmodels and pytest. Use a locked environment. Export compact versioned predictions for the existing site stack and run Playwright checks. Avoid a paid inference server.

Handoff log format: date | owner | task | files | checks | next owner | blocker. Coordinate parallel changes by file. Update here after each milestone.

## December 13, 2026 ET handoffs

| Owner | Inputs and task | Outputs | Verification | Next owner and remaining blocker |
|---|---|---|---|---|
| 00 Brain | Reconcile prior plan with existing code, protocol and saved results | README.md, ROADMAP.md | Compared stored metrics with clean replay and independent replication | 01 and 05 need dated roster, rights and cap evidence before release |
| 01 Research and 02 Engineering | ESPN cache, local draft windows, availability reports and trade terms | SOURCES.md, DATA_DICTIONARY.md, ingest.py, rebuild.py, requirements*.txt, results/build.json | 6,150 raw digests, panel and events hashes, 15 unit tests, eight reference RMSEs. Final rebuild in 48.075 seconds | 06 can reproduce locally. A clean public rebuild requires provider permissions and original vintages |
| 03 Statistics and 04 Modeling | Frozen opening and deadline estimators, earlier seasons only for rotation challenger | METHODOLOGY.md, EXPERIMENTS.md, rotation_study.py, results/rotation_*, season_lab.py, results/season_lab.json | 180 five-player schedules total 240 minutes. Development improvement of 0.009 failed the 0.10 gate. The last historical season favored the simpler reference | 00 retains the simple reference. Need an unseen season for new model claims |
| 01 and 04 | Pre-playoff regular seasons and April 2024/25 scoreboards | playoffs.py, playoffs.md, results/playoffs_* | All 64 scores reconciled. Schedule adjustment increased game RMSE by 0.054 | 06 and 07 limit this to a separate team benchmark. No playoff transaction forecast |
| 05 Simulation | data/trades.csv and results/replay.json | packages.py, packages.md, results/packages.json, test_packages.py | All 19 deals, 46 player movements, 22 participating teams including rights deals. Five package tests, linked pick checked | 07 presents isolated and combined results. Legality, salary coverage beyond one example and buyer reservation prices are unknown |
| 06 Audit | Saved panel, archived scores, frozen settings | audit.py, LIMITATIONS.md | Independent reconstruction of 120 opening team estimates, 30 deadline teams and 1,000 weekly refits. No new specification evaluated on the last season | 00 and 07 flag stale or absent listings, unobserved alternatives and understated uncertainty |
| 07 App | Snapshot, deadline, contract, draft and playoff outputs | TradeLab.html, template.html, app.js, engine.js, lab.css, extras.*, export.py, test_engine.cjs, smoke.cjs | Fixed undefined team labels. Rebuilt HTML byte-identical. 15,863 cross-checks, 3,480 round trips and all 19 deals passed. Four browser widths | 08 private preview. Player role changes still assume fixed impact |
| 08 Integration and 00 | Cached NSL portfolio revision, local fonts and standalone app | stage_site.py, INTEGRATION.md | Astro build, inline hashes, 13,889 assets, navigation and four preview widths passed. Original checkout untouched | No public release. Check current hosting revision, data rights and release approval separately |

## December 13, 2026 ET · second private build

| Owner | Inputs and task | Outputs | Checks | Next owner and blocker |
|---|---|---|---|---|
| 00 Brain | Reconcile the team-benefit question and approved scope | PROJECT.md, README.md, ROADMAP.md | Traced Hart and the Knicks–Pistons case from incoming minutes to team results. Original evaluation preserved | 00 keeps release private pending evidence and approval |
| 01 Research | Prior listings, transactions, league reports | data/roster_evidence.csv, data/roster_additions.csv, roster_evidence.md, SOURCES.md | 32 dispositions and seven additional IDs, all pre-cutoff. Checked all 46 movers | 02 needs complete team membership and authorized vintages |
| 02 Engineering | Locked panel, evidence and refits | roster_evidence.py, adjusted.py, test_roster_evidence.py, test_adjusted.py, results/adjusted.json, DATA_DICTIONARY.md | 525 unique players, 30 clubs, unchanged existing player inputs and refits, seven tests | 07 uses adjusted comparisons. Missing histories still possible |
| 03 Statistics | Prior season errors and fixed point forecasts | calibration.py, test_calibration.py, calibration.md, results/calibration_*, METHODOLOGY.md | Player coverage 46/60 versus baseline 42/60. Target 48 | 04 and 06 need unseen seasons |
| 04 Modeling | Prior workload and passing, shooting and deadline interventions | fit_study.py, fit_study.md, results/fit_*, placebo.py, placebo.md, results/placebo_*, EXPERIMENTS.md | Interaction raised RMSE by 0.00223 over main effects. 10,000 controls and 17 omissions | 00 keeps the simple model. Tactical fit remains open |
| 05 Simulation | Linked pick and contract sources | gafford.py, data/gafford.json, gafford.md | Four tests. Two option branches, opposite annual cap changes | 05 needs transaction-time payrolls and rules |
| 06 Audit | Development ledgers and replay estimates | verify_studies.py, verification.md, LIMITATIONS.md | 120 intervals, two interaction fits, 6,000 February assignments and 17 omissions replicated. Earlier 4,000 checked as score ledgers | 02 to retain earlier assignments on any new study |
| 06 and 00 | Fixed prior impacts and adjusted membership for Hart, Green and Jerome | verify_returns.py, results/returns.json, CASES.md | Independent allocation and paired ranges for 116 additions and 2,025 swaps matched engine.js | 07 presents exploratory cases only. The checks share fitted inputs |
| 07 App | Adjusted rosters, options and diagnostic results | engine.js, comparison.js, extras.js, app.js, template.html, lab.css, export.py, TradeLab.html | test_engine.cjs checked 600 adjusted club results plus original checks. smoke.cjs covered both roster bases, strict search and option changes | 08 to assess real assistive technology and user comprehension |
| 08 Integration | Bundled panel, original archives, cached NSL checkout | rebuild.py, results/build.json, results/portable_build.json, INTEGRATION.md | 37 unit tests, identical HTML in both builds, four widths each on standalone and staged app | No deployment. Release needs live revision, rights, user approval |

## Outstanding research

1. 01 and 02 need complete dated rosters for each season, including inactive and newly signed players, plus confirmed permissions for the intended use. Preserve historical membership as of each cutoff.
2. 05 needs transaction-time payrolls, guarantees, exceptions, pick conditions and roster limits. Two contract examples do not establish league-wide feasibility. Test future production and strategy assumptions before connecting control, draft assets or competing bids to team margin.
3. 03, 04 and 06 need a prospective evaluation frozen before outcomes, wider availability coverage, lineup evidence and additional seasons to assess interval coverage. Follow the original restrictions on the already scored 2025–26 panel.
4. 07 and 08 need assistive technology and user reviews. A public release remains outside this build.

For reproduction commands and the precise cutoff dates, seeds and checksums see README.md, results/build.json, protocol.md and LIMITATIONS.md.

## Private GitHub repository · December 13, 2026 ET

The active repository is [nanu731/nba-trade-eval](https://github.com/nanu731/nba-trade-eval). The standalone app is TradeLab.html. The original files remain available in the research workspace. Use the repository for future development. README.md explains the Python entry point and docs/GUIDE.md covers the isolated build. Older studies refer to the scripts and outputs inside a staged build directory.

| Owner | Inputs and task | Outputs | Checks | Remaining work |
|---|---|---|---|---|
| 00 and 08 | Private GitHub import, reviewed source and processed panel | README.md, LICENSE, AGENTS.md, .github/pull_request_template.md, docs/REVIEW.md | Verified private visibility, curated tracked files and excluded raw archives and machine logs | Keep data private. No site release or external account grants |
| 02 and 06 | Python checkout and registered protocol review | rebuild.py, src/export.py, src/placebo.py, .gitattributes | Portable rebuild, isolated environment imports, 37 tests and registered hashes | Verify native Windows before claiming support |
| 06 and 07 | Ponytail review of minutes and selection state | web/app.js, web/extras.js, web/template.html, tests/smoke.cjs, tests/test_engine.cjs, TradeLab.html | Four browser widths, threshold boundaries and 2,025 two-team comparisons | User and assistive technology checks remain open |

## December 13, 2026 ET · third private build

| Owner | Inputs and task | Outputs | Checks | Remaining work |
|---|---|---|---|---|
| 00 Brain | Team-benefit question, approved decisions and prior studies | README.md, docs/PROJECT.md, docs/GUIDE.md | Trace the 17 Green matches to the estimates, ranges and selected annual charges | Preserve independence of future outcomes and keep the study private |
| 01 Research and 02 Engineering | Opening boxes and dated reports | src/opening_audit.py, data/opening_audit.csv, docs/opening_audit.md | Recovered 93 candidates and excluded one conflict. Archive replay matched | 37 of 90 openers lack coverage |
| 03 Statistics and 04 Modeling | Original forecasts and pregame candidates | src/opening_sensitivity.py, docs/opening_sensitivity.md | 60 forecasts, 200 paired refits per year, original predictions and draws checked. RMSE rose 0.133 | Conditional historical comparisons only |
| 04 Modeling and 06 Audit | Shared workload in prior games | src/continuity.py, docs/continuity.md | Independent reconstruction of 90 team estimates. Error rose 0.018 against controls in the 60 scored cases | Keep the simpler model. Need actual stint data for lineup claims |
| 03 and 06 | Fixed future rules and synthetic inputs | src/prospective.py, tests/test_prospective.py, docs/prospective.md | Eight synthetic tests for sealing, dates, integrity and scoring | Collect September 30, 2027 rosters, verify schedule and independently timestamp October 1 seal. Scoring after June 2028 |
| 05 Simulation | Adjusted membership and dated contract figures | data/charges.csv, docs/charges.md, web/charges.js | All 46 movers priced plus 40 others, separate cost bounds and missing amounts checked | 439 unknown, incomplete payrolls, rules and incentives. No legality conclusion |
| 06 Audit | Fixed Hart, Green and Jerome scenarios | src/verify_pairs.py, docs/pairs.md, tests/test_engine.cjs | 12,533 eligible pairs, 261 sampled results and five leaders checked | Estimates share fitted player inputs. No observed alternative or bids |
| 07 App | Roster sensitivity, charges and two-sided returns | web/, src/export.py, TradeLab.html, docs/REVIEW.md | Ponytail review, sorting, search, workload and roster changes, chart and threshold checks | Check comprehension and assistive technology with users |
| 08 Integration | Processed inputs and original archives, cached NSL site | rebuild.py, tests/smoke.cjs, docs/INTEGRATION.md | 50 Python tests, byte-identical diagnostics rebuild and four Playwright widths on both versions | No public release. Confirm rights, current site and hosting before deployment |

## Fourth private build · Cunningham and Burks review

| Owner | Inputs and task | Outputs | Checks | Remaining work |
|---|---|---|---|---|
| 00 Brain | Player and team interpretations, February 7 cutoff | README.md, docs/PROJECT.md, docs/GUIDE.md | Worked NY example with 20.8 fixed minutes and zero manual change | Real coaching choices and trade alternatives are unknown |
| 03 and 04 | Game margins, lagged box profiles and prior rosters | src/box_prior.py, docs/box_prior.md, tests/test_box_prior.py | Four synthetic tests, RMSE 3.979 → 3.786 over 90 development teams | Validate separately in genuinely unseen data. Preserve the registered future comparison |
| 06 Audit | 3,213 games through February 6, adjusted roster and original ratings | src/context_check.py, docs/context_check.md, docs/REVIEW.md | 554 coefficients reconstructed, 507 NY comparisons, independent production replication | Shared games cannot identify lineup effects |
| 05 and 07 | Simulation, active rosters, target minutes and player estimates | web/, src/export.py, tests/test_engine.cjs, tests/smoke.cjs | Minute conservation, named cuts, alternate ratings, linked transactions, warning resets | Priority groups approximate coaching decisions. One role override at a time |
| 08 Integration | Private app and portfolio shell | rebuild.py, TradeLab.html, docs/INTEGRATION.md | 54 Python tests, numerical checks, identical portable build, four browser widths on both outputs | No public release |
