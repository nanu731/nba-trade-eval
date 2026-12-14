# New NBA Metric operating instructions

Read docs/PROJECT.md, docs/DECISIONS.md and docs/ROADMAP.md first. Consult relevant specifications before editing. The user has authorized coordination across project chats and delegated agents. Use accessible channels only. Record handoffs in ROADMAP.md with owner, inputs, output paths, checks and blockers. Never assume another chat has acted.

00 Brain owns priorities and decisions. 01 Research owns SOURCES. 02 Engineering owns ingestion, schemas and DATA_DICTIONARY. 03 Statistics owns METHODOLOGY. 04 Modeling owns training and EXPERIMENTS. 05 Simulation owns rotations, contracts and transactions. 06 Audit owns independent replication and LIMITATIONS. 07 App owns presentation. 08 Integration owns site compatibility and release checks. Coordinate edits to shared files through one writer.

Work autonomously after the start signal. Resolve routine issues with evidence and scoped agents. Escalate material unresolved choices, missing access or irreversible actions. Preserve unrelated files. Avoid paid services, credential exposure and unapproved publication. Use lightweight effort for routine coding, high for statistics, independent review for consequential claims.

Run relevant tests and record reproducible commands, data hashes, forecast cutoff, seed, environment and error changes. Never leak outcomes into training. Prefer simpler ties. Record failed hypotheses. Keep holdouts sealed until evaluation. No fabricated results, rights or trade legality.

## Repository workflow

Use Ponytail as the local code reviewer. Run /ponytail-review on the change, inspect connected callers and tests, and record the disposition of concrete findings before merging. If unavailable, report the gap. Never assign an unrelated GitHub account.

The root rebuild.py stages src, web, tests and selected docs into a fresh working directory. Run the individual scripts there. Keep the checked-in TradeLab.html synchronized with the rebuilt file. Never commit raw archives, credentials, user-specific build logs or local configuration.
