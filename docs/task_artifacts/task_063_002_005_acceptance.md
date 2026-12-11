# Task 063.002.005 — isolated delivery and C4 acceptance evidence

## Scope and disposition

Production source and the authored architecture have not been changed by this
Task. The integration input was `3147ffa89681f910fd9d913fbec04fcd43ce4d89`
(Feature parent plan `d2111f34f127f3a6c9927aa41a7c66d69bf4ea7e`,
Epic amendment `c7c2157d7af426bcb1a0ec507295d0e7a1955ff8`). The deliverable
revision is the clean commit identified by the final supervised
`swe_run_tests.final_validation` receipt.

**Feature acceptance is not green.** In addition to the already assigned
competing-input liveness gap, a current-policy reconciliation writer dirties
operator trunk. Both gaps need their owning Feature Lead disposition. The
independent acceptance tests below distinguish working paths from this
outstanding product behavior; no gate has been weakened to obtain a pass.

## Executable acceptance

- `tests/lifecycle/test_operator_trunk_closure_journey.py` uses a disposable
  operator repository and bare origin, an independent reviewer clone, the actual
  Epic activation writer, Board projection/write, architecture review store,
  Boss confirmation/reconciliation, physical board proof, synchronization,
  retirement, and War Room HTTP. Only forge responses are scripted. The
  prepared Feature completion is an input to the Epic journey: its branch is
  reachable and the real completion emitter supplies the queue event. The
  corrected automated lifecycle writes reach the registered Epic worktree;
  while its implementation review is pending the real review-unit writer
  saves, reviews and approves an exact committed plan/design tuple in runtime
  storage. Reopening the store retains the policy, approval, and digest/revision
  of the untouched committed legacy baseline. That baseline is a read/migration
  proof, not a producing receipt for any local change. Under the existing
  grandfathered policy-zero contract, no receipt is required; green accepted
  merge identity, exact landed CI, physical board, equal local/remote head and
  retirement are separate assertions. Pending CI does not close the Epic.
  No operator changes to its checkout are needed after publication. The
  terminal event is emitted only once across repeated reconciliation.
- The historical mixed variant first refuses publication before staging or
  pushing; the reviewer subsequently merges the ordinary Epic review. It
  introduces local-only lifecycle evidence and operator commits, staged and
  unstaged legacy registry bytes, and an untracked operator note. The actual
  sync/refusal path retains accepted merge evidence and an operator prerequisite
  with unknown ownership. Two repeated close attempts compare local branch,
  HEAD, reachable commits, actual index bytes, index entries, status and all
  tracked/untracked working bytes; remote branch refs remain identical. War
  Room presents the separate accepted merge and operator prerequisite. The
  explicit simulated operator reconciliation preserves the staged and working
  versions and all original commits on a local rescue branch before restoring
  clean main at its original base. Cascade then independently fast-forwards and
  verifies closure; the rescue branch is never pushed. The pending handoff is
  a durable input; the provider admission journey is separate below.
- `tests/watchdog/test_team_delivery_receipt_journey.py` exercises both
  planning tiers with real Git, approval, child proof, actual policy-v1 approved
  architecture tuple, checkpoint cursor and reconciliation validator (not a
  mocked successful gate). Epic child delivery uses the legitimate offline
  ancestry-and-event contract; Feature uses the reachable TaskMerged SHA.
  An unread handoff and an actual live graph lock are passive waits. Exactly
  one original action and event are retained over repeated observations and
  authenticated recheck. The actual queue filter, checkpoint batch commit,
  mandatory owner admission and provider adapter are used; only provider
  probe/credential/transport and forge availability are scripted. Each owner
  uses one metered physical transport call; replay is refused by the existing
  budget. The reported result alone does not restore the obligation. The
  real receipt writer and independent postcheck prove the original generation
  and consumed child byte range. War Room shows restored evidence, not delivery
  acceptance. This is the normal isolated owner-dispatch path; it drives the
  queue and metered role entry points explicitly rather than scheduling a
  full autonomous graph. The competing-input production queue/provider
  journey belongs to the assigned next Task, not this test.
- Existing closeout regressions cover clean local divergence, remote movement
  during history proof, actual merge conflict, concurrent edits during proof
  and retirement, interrupted fast-forward, ignored collision, split board
  ownership and exact accepted remote merge. They run Git and the real
  verification; race injections call the real proof before introducing change.
  Existing review-health, publication safeguards, Board, lifecycle, architecture
  gate, and passive War Room suites exercise the adjoining contracts.

### Outstanding defects, routed to Feature Lead

1. The parent Feature already assigns `task_063_002_006` the competing ordinary
   input / admitted team inquiry liveness defect, including production queue
   delivery across waits and restart. It remains outstanding; the normal
   independent receipt scenario is not evidence of its repair.
2. **New material gap: reconciliation receipt writer destination.**
   `cascade/workspace/reconciliation.py:ReconciliationReceiptStore.__init__`
   defaults to product-root `architecture/reconciliation-receipts.json`;
   `record_reconciliation_receipt` validates and writes it there. That path
   is tracked in the integration checkout. In the disposable current-policy
   journey, creating a valid receipt during the pending review causes
   `git status --porcelain` to report exactly
   `?? architecture/reconciliation-receipts.json`. After the reviewer lands
   the green exact merge the ordinary Boss path refuses local sync (unknown
   ownership, operator prerequisite), preserves every byte and emits no
   completion. The exact reproduction is reported as an explicit expected
   failure by the `current-reconciliation-writer` case; other unexpected
   failures are not swallowed. No policy waiver, ignore rule, commit on main,
   or manual cleanup is used to pass this current-policy variant. The same
   writer is used for the verified owner receipts in the separate tests, so
   those tests prove owner restoration but cannot prove clean-trunk closure.
   Feature Lead should assign the owning Workspace writer fix and require
   restart/migration/preservation plus rerun of this case. A valid current-policy
   system-only closure is therefore still an acceptance gap.

## Design impact inventory and review

Reviewed the pinned root and current `cascade/DESIGN.md`,
`cascade/{board,workspace,boss,watchdog,epic,feature,task,war_room}/DESIGN.md`
against the integration source, model and view contracts. No production design
is superseded by a test-only diff. Root §9.4's automated activation/read-resolution
correction remains assigned to Epic integration under accepted amd_002; Board
and Workspace already describe actual automated ownership. No edit of root,
accepted snapshots or ancestor work records. Delivery history belongs here,
not in design prose. The additional receipt writer gap is not an assertion of
a new architecture or a claim of successful implementation.

| Level and authored views | Owner / source anchors reviewed | Disposition |
|---|---|---|
| `cascade-landscape`, `cascade-context` | Root | Unchanged: the operator, existing forge, provider, local product and tracking repositories are the same participants; test fixtures add no production dependency. |
| `cascade-containers` | Root and Package | Unchanged: the same local supervisor, War Room, CLI, repository, runtime state and provider boundaries apply. No new process or OS isolation is asserted. |
| `cascade-supervisor-components`, `cascade-team-components` | Package, Workspace, Boss, Watchdog | Existing lifecycle, review poll, check adapter and owner graph relationships remain. Both families share observation/request, action registry and metered dispatch. |
| `cascade-board-code`, `cascade-workspace-code` | Board and Workspace: `store.write_doc/read_doc/move_doc`, `integration_worktree.automated_product_checkout/resolve_mutation_owner`, `architecture_review.ArchitectureReviewStore`, `branch_synchronization.inspect_operator_trunk/synchronize_operator_trunk`, `closeout.create_verified_trunk_workspace/VerifiedTrunkWorkspace.verify_history` | No node/relationship change. Actual destination and refusal proof exercised; reconciliation writer gap above must be resolved by owning Team, not redrawn as a new authority. |
| `cascade-boss-code` | Boss: `review.preflight_epic_review_trunk/ensure_epic_review`, `epic_complete._merged_epic_review_landed/_epic_finalization_blocker` | Existing source nodes and normal/refusal/restart diagram retain distinct accepted review, exact sync and post-retirement final fence. |
| `cascade-watchdog-code`, `cascade-epic-code`, `cascade-feature-code`, `cascade-teams-code`, `cascade-task-code` | Watchdog, Epic, Feature, Task: `automation.poll_reviews`, `team_delivery.reconcile_team_delivery/reconcile_owner_delivery/team_delivery_turn/filter_team_delivery_events`, `incident_postcheck.record_team_delivery_restoration`, `workspace.kickoff._run_queue_delivery_locked`, `reconciliation.validate_reconciliation_closeout`, `graph_turn._mandatory_repair_turn/run_planning_role_turn`, `incident_budget` | Existing code/behavior views correctly show observed handoff, operational writer, finite budget and independent verification; competing ordinary batch retains the known unresolved liveness gap. No second scheduler. |
| `cascade-war-room-components`, `cascade-war-room-http-code`, `cascade-dashboard-code` | War Room: `team_checks.recheck_team_delivery/team_delivery_views/_team_check`, `serialize.trunk_inspection_projection`, `review_routes.handle_post_review_recheck`, `static/open_reviews_pane.js.renderTeamCheckCard` | Existing passive read and authenticated token-bound recheck relationships. Closing/terminal owner and outcome read separately from remote delivery. |

All Code views use the same authored `model.dsl`, `views.dsl` and
`workspace.contract.json` in the configured architecture directory. The
renderer verification checks every actual backed source symbol kind/path,
component owner and native custom Code view containment. Stale renamed/deleted
symbols and changed component ownership are explicitly refused by the tested
source/contract validators. Existing focused Mermaid flows in Board, Workspace,
Boss, Watchdog and War Room describe normal and blocked/restart paths; retained
owner checkpoints and the action ledger are the canonical consumption and
admission evidence, not independent delivery acceptance.

## Local rendering and navigation evidence

No installation or live forge/provider use. Installed Python 3.12, Git, Docker
28.0.0, pinned Structurizr and Playwright Chromium were available.

- Initial combined real browser traversal (unchanged production source at the
  integration input, isolated copy pinned at
  `b41ce4cdcddff75c19c630feee65ff7a67a46823`) ran
  `pytest -q -s tests/war_room/test_architecture_browsing_browser_journey.py::test_mandatory_review_code_navigation_uses_actual_model_and_sources`:
  **1 passed in 282.66s**, cold 87.33s, warm traversal 189.74s. All old and new
  representative nodes were opened; source was resolved at the isolated commit.
- Bounded separate team-delivery variant, using the same model and source copy
  pinned at `e9c66f99565e416f447e18b5a14816a6eaa77388`:
  `pytest -q -s 'tests/war_room/test_architecture_browsing_browser_journey.py::test_mandatory_review_code_navigation_uses_actual_model_and_sources[team-delivery]'`:
  **1 passed in 146.60s**, cold 80.10s, warm traversal 62.42s. Context → Containers →
  Supervisor/War Room Components → native Code, Level up, deep-link reload,
  and pinned source for Watchdog, Workspace, Boss, Board, Epic and War Room
  representatives. One ready render operation, one attempt, zero additional
  render attempts on warm navigation; no per-view renderer startup. The final
  test also checks all rendered declaration kinds and scope using the existing
  render coverage checker and retains the default bounds (180s, 1536m memory,
  2 CPUs, 256 PIDs, 512m tmpfs). Timings are measurements, not promises;
  concurrent HTTP polling occasionally reported timeouts/broken pipes, while the
  tested navigation and pinned-resource operations completed.
- Initial real owner/contract run: `pytest -q tests/watchdog/test_team_delivery_receipt_journey.py tests/workspace/test_c4_source.py`:
  **20 passed in 12.72s**. Initial combined closure/owner rerun:
  **4 passed, 1 expected failure in 47.66s**. The final supervised run validates
  refinements to the assertions and the exact committed branch, and reports its
  own revision, scoped command, result and any expected failure.
