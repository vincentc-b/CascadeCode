# Task 063.002.007 — runtime reconciliation receipt authority

## Implementation and acceptance evidence

Integration input: `3bc0faeb7ac8f825b3d4c485e1f2cba6954c3ac0`.
Pinned Feature: `f3190562c2a4726146f33bf7df9e3c6b69f11cea`.
The final tested Task and Feature revisions are bound by the supervised
`swe_run_tests.final_validation` result, not a pre-commit test run.

The authorized writer still invokes the unchanged implementation, design,
accepted-lineage, review and promotion validation under the lifecycle lock.
The default store writes `.cascade/reconciliation-receipts.json` in the target,
matching runtime review registry ownership rather than the architecture source
destination. Explicit paths remain independent, including explicit reads of
the initialized runtime file. The default reads an exact committed legacy
blob only before runtime initialization: Git commit/tree, stage-zero index,
status and on-disk bytes must agree. JSON shape, duplicate fields and receipt
identity are validated. No tracked legacy write, deletion, staging, ignore-rule
change or commit is performed. Initialization stores the exact repository,
path, revision, SHA-256, operation and destination, rechecked at the first
atomic write. An authorized identical replay initializes once; subsequent
identical replays are no-ops. Runtime history retains stale and earlier
receipts, even if the historical file later becomes dirty. There is no new
scheduler, ownership inference, review gate, dependency or delivery authority.

The live consumer inventory is `validate_reconciliation_closeout` (including
the lifecycle gate and Watchdog's exact original-obligation postcheck),
`architecture_context._target_commit_evidence`, and
`architecture_browsing._read_receipt_state` / `_recorded_candidates`.
They all already resolve the default store; no independent reader migration
or alternate fallback was added. The split-browsing regression now resolves
a newer code commit through a real runtime receipt with an exact pinned
tracking design. The separate `historical_inventory._receipt_commit_map`
reads the legacy Git blob at its requested baseline, not live bytes.
The tests prove live agreement and pinned historical separation, including
colocated and split tracking with target-owned architecture and split
tracking-owned design. The earlier receipt still exists after a distinct
receipt for a newer implementation, with the same immutable historical pin.
Initialization evidence proves the read, not historical trunk drift ownership.

The real-Git Epic journey has three passing cases: policy zero, historical
unknown/mixed, and the actual current-policy writer. The latter refuses a
missing v1 receipt, records the exact valid receipt during pending review,
reopens both stores, checks the exact receipt and policy gate and keeps the
operator trunk clean. The scripted forge reports the actual separately merged
Git revision and exact landed CI; the real closeout path proves physical board,
architecture, independently verified local synchronization, retirement and
one terminal event. The mixed case preserves commit history, index, files and
remote refs on refusal; explicit operator reconciliation preserves the rescue
branch, which remains unchanged through independent closeout. No operator
mutation after normal publication in either positive case. The forge responses
and provider transport in the acceptance fixtures are scripted; no claim is
made about live external review acceptance.

## Design and diagram-impact reconciliation

Reviewed pinned Root, current package `cascade/DESIGN.md` delivery boundary,
Workspace, Boss, Board, Watchdog, Epic, Feature, Task and War Room design
interfaces against the implementation and final scoped diff. The Workspace
design owns `REQ-WORKSPACE-RECONCILIATION-001` and extends the existing
`DEC-WORKSPACE-OWNER-002` runtime ownership decision. Its source links, writer
table, normal/refusal/restart diagram and live/historical reader inventory
describe the present contract. The Watchdog design links that owner for the
existing independent postcheck. No duplicated requirement owner or delivery
chronology in either design.

| Level / view key | Owner / source and disposition |
|---|---|
| Landscape, `cascade-landscape`, `cascade-context` | Root: unchanged operator, forge, provider and local supervisor actors; no new external authority. |
| `cascade-containers` | Root/package: same local supervisor and Git/board/runtime boundary; receipt persistence moves within existing target runtime alongside review registry. No new process or OS isolation. |
| `cascade-supervisor-components`, `cascade-team-components` | Package: Workspace still owns review/receipt persistence, Watchdog observes and independently rechecks, Boss owns closure/retirement. Existing collaborators and roles, not a new component or queue. |
| `cascade-workspace-code` | Workspace: source-linked Class `ReconciliationReceiptStore`, Functions `record_reconciliation_receipt`, `validate_reconciliation_closeout`, `_target_commit_evidence`, `_read_receipt_state`, `_receipt_commit_map`; model, native custom view and contract updated together. Writer and validator link review and receipt store; live readers link runtime receipt store; historical reader deliberately has no runtime dependency. |
| `cascade-watchdog-code` | Existing `record_team_delivery_restoration` → `validate_reconciliation_closeout` relationship remains accurate; independent exact head proof and original queue/claim/budget unchanged. |
| `cascade-boss-code`, other existing Code views | No change to `_epic_finalization_blocker`, `_merged_epic_review_landed`, synchronization, ownership or queue-delivery symbols. The corrected destination makes the existing fence pass for authorized system-only activity, without weakening it for historical unknown drift. |
| Supplementary behavior | Workspace current-state diagram: absent/committed/refused source → authorized append under lifecycle lock → atomic target runtime → restart. Watchdog postcheck links the same live validator. |

The model uses the existing native Code component owner, declaration kind and
source symbols. Source-contract tests reject changed ownership and renamed or
deleted pinned declarations. The actual browser journey validates the model
and all native Code kinds/symbols, Context → Containers → Components → Code,
Level up and deep-link restoration; source previews resolve the exact pinned
revision for the receipt store/writer, validator, context/browsing and historical
readers as well as Task F's queue and observation nodes. The real bounded
renderer produced one ready artifact operation/one attempt; navigating warm
did not start another render. No accepted snapshot or architecture publication
artifact was changed. Root §9.4 activation/read resolution remains Epic-owned.

## Checks

Pre-commit evidence (implementation diffs over the integration input, not
final clean-tree evidence):

- `/opt/conda/bin/python3.12 -m pytest -q tests/workspace/test_reconciliation_receipts.py tests/lifecycle/test_operator_trunk_closure_journey.py tests/workspace/test_architecture_browsing.py tests/workspace/test_architecture_context.py` — 21 passed in 53.67s, including all three closure cases.
- Broad focused command: `/opt/conda/bin/python3.12 -m pytest -q tests/workspace/test_reconciliation_receipts.py tests/workspace/test_historical_inventory.py tests/workspace/test_historical_reconciliation.py tests/workspace/test_architecture_context.py tests/workspace/test_architecture_browsing.py tests/workspace/test_architecture_destination.py tests/workspace/test_architecture_review.py tests/watchdog/test_team_delivery_check.py tests/watchdog/test_team_delivery_receipt_journey.py tests/lifecycle/test_operator_trunk_closure_journey.py tests/workspace/test_closeout_workspace.py tests/test_epic_review_state.py tests/test_review_health.py tests/workspace/test_feat_017_queue_batch_classify.py tests/workspace/test_feat_017_queue_cursor_race.py tests/war_room/test_team_delivery_ui.py tests/workspace/test_c4_source.py` — 243 passed in 283.52s.
- `/opt/conda/bin/python3.12 -m pytest -q tests/workspace/test_reconciliation_receipts.py tests/workspace/test_architecture_browsing.py tests/lifecycle/test_operator_trunk_closure_journey.py` — 29 passed in 56.04s after the split browsing proof was added; subsequent unborn-branch case separately passed (1 passed, 20 deselected).
- `/opt/conda/bin/python3.12 -m pytest -q -s tests/workspace/test_c4_source.py tests/war_room/test_architecture_browsing_browser_journey.py -k 'team_delivery_source_binding or pinned_team_delivery_symbol or (mandatory_review_code_navigation and team-delivery)'` — 9 passed, 18 deselected in 245.70s; actual isolated model/source revision `200aa55b170be6e368420686ee66d6e2a4dcec64`, cold ready 79.75s, warm traversal 160.69s under concurrent test load. Some background context requests reached their existing deadlines; required navigation and pinned-source assertions passed, one render attempt, no new warm render. These measurements are not a universal latency promise. Final browser traversal groups consecutive nodes in the same Code view to avoid unnecessary repeated navigation.
- `git diff --check` — passed. Inspected source paths, actual declaration kinds,
  source contract bindings and owning design links; historical accepted
  snapshots and root DESIGN.md unchanged.

Final supervised validation command on the clean deliverable (all focused
reconciliation, historical, context/browsing/gate, closure, Task F recovery,
source-contract and actual browser proofs):

```text
pytest -q
 tests/workspace/test_reconciliation_receipts.py
 tests/workspace/test_historical_inventory.py
 tests/workspace/test_historical_reconciliation.py
 tests/workspace/test_architecture_context.py
 tests/workspace/test_architecture_browsing.py
 tests/workspace/test_architecture_destination.py
 tests/workspace/test_architecture_review.py::test_approval_pins_reviewed_tuple_for_all_lifecycle_boundaries
 tests/workspace/test_architecture_review.py::test_gate_revalidates_diagram_model_binding_before_approval
 tests/workspace/test_architecture_review.py::test_legacy_policy_rejects_invalid_persisted_model_claim
 tests/workspace/test_architecture_review.py::test_gate_reports_freshness_and_scoped_acceptance_holds
 tests/workspace/test_architecture_review.py::test_runtime_review_store_preserves_committed_legacy_and_restarts
 tests/workspace/test_architecture_review.py::test_runtime_review_store_refuses_unproved_dirty_legacy
 tests/watchdog/test_team_delivery_check.py
 tests/watchdog/test_team_delivery_receipt_journey.py
 tests/lifecycle/test_operator_trunk_closure_journey.py
 tests/workspace/test_closeout_workspace.py
 tests/test_epic_review_state.py
 tests/test_review_health.py
 tests/workspace/test_feat_017_queue_batch_classify.py
 tests/workspace/test_feat_017_queue_cursor_race.py
 tests/war_room/test_team_delivery_ui.py
 tests/workspace/test_c4_source.py
 tests/war_room/test_architecture_browsing_browser_journey.py::test_mandatory_review_code_navigation_uses_actual_model_and_sources[team-delivery]
```

The final result/actual revision pair is the final-validation receipt delivered
with this Task. Full repository suite and production forge sign-off are separate;
this Task neither publishes an accepted architecture snapshot nor claims Feature
or Epic integration approval.
