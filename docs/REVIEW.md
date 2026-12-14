# Ponytail code review

**Scope** — A private, single-user research application, one local Python rebuild at a time and one interactive browser session. The review used Ponytail 5.4.0 on the Python pipeline and browser logic. The findings below refer to the initial GitHub import.

| Finding | Impact | Resolution and check |
|---|---|---|
| Changing roster basis could carry Miles Norris’s 32 minutes to Trae Young. | Every destination and return would use the wrong workload. | Reset the workload when the player ID changes and retain it when the ID stays the same. Covered in [smoke.cjs](../tests/smoke.cjs). |
| Ruling out Josh Hart could silently select Jalen Brunson in a follow-up deal. | The app would price a different package. | Require a new selection and clear the combined result until both players are chosen. Browser test covers removal and reselection. |
| A roster warning could stay hidden after returning from an opening snapshot. | A chosen player could disappear without explanation. | Synchronize the warning and evidence panel. The browser test removes DaQuan Jeffries after returning to the deadline. |
| A small negative change could display as 0.00 and fail a zero minimum. | Readers could interpret rounding as a filter error. | Explain unrounded comparisons. [Engine tests](../tests/test_engine.cjs) exercise unequal cutoffs, exact endpoints, near misses and missing history. |
| Checkout conversion could change registered hashes. | A valid checkout could fail before training. | Enforce LF text and binary Parquet in Git. Export the app in UTF-8 with LF endings. |
| Testing the saved app could miss a broken rebuild. | A stale file could pass validation. | Copy the tests into the isolated run directory and execute them there. Compare the resulting HTML with the tracked copy. |
| User-site installations could pass version checks but fail during training. | The isolated run could stop midway. | Document a virtual environment and verify imports in the child environment before fitting. |
| The placebo design hash was reported without reading its source. | A changed protocol could retain its old fingerprint. | Hash the registered section of placebo.md before running the controls. Reject changes before reading outcomes. |

**Verdict** — The identified issues were addressed for the private historical application. The review does not establish causal trade value or authorize public data redistribution. Native Windows, mobile Safari and screen reader testing remain outstanding.

For later changes, run `/ponytail-review` locally against the diff, review the connected code, describe each reproducible failure and retest fixes. The [pull request checklist](../.github/pull_request_template.md) records this step. No third-party reviewer account has access.
