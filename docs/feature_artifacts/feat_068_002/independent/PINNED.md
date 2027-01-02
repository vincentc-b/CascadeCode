# Planning recovery publication verification

The reviewed code, hierarchical designs, model and contract are from
`c89439fbecfe6bd813f884d5ff5017519b577eec`. The earlier local preview
at `442dc0669a2ae6e9928d669895679cd1173e2245` identifies the verifier merge.
`git diff --stat c89439fb 442dc066` shows only the independent report and
eight PNGs. Reuse the Feature-accepted live board and plan checks from
the preceding independent review, including the corrected queued message,
single refusal and keyboard retry. The archived report at 442dc066:docs/feature_artifacts/feat_068_002/independent/REPORT.md
records the original Operate context and preliminary checks. Package acquisition
metadata remains incomplete. This correction exercises architecture only.

## Reproduction

Use tests/war_room/test_architecture_browsing_browser_journey.py in a disposable copy with
the planning-recovery family. Set revision to the full Feature hash above,
fetch it from the checkout into the fixture repository and reset the disposable
copy to that revision before starting the local server. Use the same constant
for the provenance assertion after opening each pinned source. Require one
ready render attempt with default settings and semantic view coverage.
In the reload run include planning-recovery in the deep-link check for every
node. Compare URL and pressed selection after reload before opening source.

From cascade-context open Cascade, then Containers. In Supervisor inspect
Epic → resume_dependency_bootstrap and Workspace → submit_dependency_planning
and _run_kickoff. Return to components after each group. From context take
War Room → Dashboard → renderInto and HTTP → handle_installation_approval.
Check each symbol in native Code detail and source, then Level up. These
bindings cover the approval response and the dispatcher path to the locked
receipt described in the Epic, Workspace and War Room designs.

## Local Chromium result

Snapshot `architecture-snapshot-2b3fdacd548c25d95ff13d76115cdf8ee92bb14b78fc027dee603d8eb7cba220`
passed all five source and Feature SHA checks, five selection-preserving
reloads and component returns. One operation, one attempt across contexts
and reloads. Cold 117.96 s, warm traversal including reloads 23.21 s,
190.31 s total (1 passed, 25 deselected). Local measurements only.
Accepted publications remain intact.

Two overlapping exploratory runs had fixture timing problems. One missed
the initial rendering status within 20 seconds. The other returned a broken
pipe on warm snapshot delivery and was stopped after the successful retry.
The fresh reload run above passed with the original timeouts. Use its ID
for review. No product change was needed for the provenance correction.
