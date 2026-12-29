# Baseline replay

[Raw records](baseline.json) bind the [manifest](../task_061_001_001/scenario-manifest.json)
by SHA-256. All ten scenarios at f3c6a1414ee9e85e0496914566f67f51ba10e255
stop at pre-dispatch. The assignment authorizes local checks and supplies
Codex gpt-6.2-sol for implementation. It supplies neither an authorized live
gpt-5.6-sol delivery nor a sanctioned forge target. Each selector describes a
partial probe. The original fixture and shared exclusions remain in the manifest.
Zero eligible baselines, zero pairs and no threshold estimate.

Use [capture_delivery](../../../tests/lifecycle/test_delivery_capture.py) once per
side with the same scenario and pair_id. Supply observed matching_fields as nested
objects, shared_evidence explicitly false for exclusive runs, and counts from
the lifecycle ledger. Use one clock for both endpoints. Retain unknowns as null
with missing fields and an exclusion reason. Before pairing, verify both receipts,
revision pins and observed inputs. Use the direct interval for elapsed time even
when stages overlap.

## Scripted controls

The recorded control_run command ran from the pinned export in /tmp/replay6105
with disposable Git and retained ledgers under /tmp/ledger6105. Both selectors
passed. The clean trace closes epic_090 after Feature reviews. The second retains
feat_090's accepted merge while predecessor availability blocks publication.
The pinned test checks the absent remote branch, restores availability and
reconciles twice with exactly one successor publication and dispatch. The
retained review snapshot alone cannot establish the intermediate refusal.
The shared process endpoints cover both tests and supply no individual wall times.

## Publication refusal and recovery

In a fresh export of the manifest revision, apply [restart.patch](restart.patch)
with git apply and run python -m pytest -q tests/lifecycle/test_approval_to_rollup_scenario.py
-k stacked_publication_retry --tb=short. The probe writes /tmp/refusal6105.json
and requires a separate directory for each simultaneous run. It isolates the
availability change by omitting unrelated predecessor edits. Two instrumentation
attempts failed on missing Path and card bindings. The corrected probe passed.

The restart_control snapshots in [baseline.json](baseline.json) read feat_091
from the board, event log, Git ref and review store. With feat_090 unavailable,
cascade/boss/rollup.py:233 calls cascade/review.py:4982, which raises the recorded
refresh instruction before push. The exception supplies the reason and next
action. No refusal event, assigned remediation owner or recovery instruction
appears in the captured Feature events or review. A durable refusal receipt
cannot be recovered from those stores. The scripted forge exists in memory,
so reset_automation_memory clears poll caches and _tick_scan_active rereads
active state within the process. A fresh process restoring forge state remains
unverified. Restoring availability alone publishes the normalized head once.
The second reconciliation preserves the review, dispatch count and events.

## Architecture checks

Reviewed [root delivery ownership](../../../DESIGN.md#delivery-evidence-boundaries)
against the Feature and Epic design pins and the lifecycle source. The helper
reads caller data and returns a record. Callers own persistence. Existing Git
and ledger restart behavior, supervisor and team interfaces, War Room readers,
actors and deployment boundaries still apply. The landscape, context, containers
and component views retain their existing owners. The delivery Code view binds
capture_delivery as a Function under delivery-scenario as an independent element. The helper has no call edge to the scripted test. The [model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl),
views and contract passed validate_c4_workspace and the pinned symbol check.

The first manual wait expired at 90 seconds. The real pinned renderer and
cache test in tests/workspace/test_c4_render.py passed under its normal bound.
The unfiltered browser parameter sweep was interrupted after that pass to
limit scope. A temporary copy of test_architecture_browsing_browser_journey.py
included the helper in the disposable commit and selected capture_delivery
as the second lifecycle symbol. Running python -m pytest -qs /tmp/test_capture6105.py
-k 'mandatory_review_code_navigation and lifecycle' passed at disposable revision
bbb01b1a8805b74a8be5ce21b195956a3fbdbdc2. Chromium followed context → containers →
delivery-tests → delivery-scenario → Code, restored the deep link, opened pinned
source and returned via Level up. Cold load took 141.30 s and warm traversal
29.30 s. These timings describe architecture browsing only.

The corrected model passed validate_c4_workspace with the target directory. Browser timings above precede removal of the unsupported edge. The patch instruments an existing test in the disposable export only.
