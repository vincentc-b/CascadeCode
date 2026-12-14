# Canonical cancellation feedback closeout

Task `task_064_003_002`. Implementation source revision
`3fd8e4fcec7a11f25139bde918875e981c1fc731`. The supervised validation receipt
binds the deliverable commit and Feature base separately.

## Implementation and design review

[Board](../../cascade/board/DESIGN.md#child-cancellation-and-parent-feedback)
owns the child checkpoint and the exact parent feedback. Both team adapters
enter [cancel_work_item](../../cascade/cancellation.py). Restart after terminal
cleanup rechecks the surviving owner and completes one feedback entry without
repeating teardown. The retained-copy path requires committed parent and child
evidence, retains the original source location and commit, and holds on divergence.
An interrupted parent cancellation retains copied descendant records and pins the
original checkout revision before artifact removal. The fixtures verify a
detached owner, a moved ref during partial Task teardown, and preservation of
registered dirty and live worktrees.

[Workspace Commands](../../cascade/workspace/DESIGN.md#cancellation-commands-and-operator-delivery)
and [War Room](../../cascade/war_room/DESIGN.md#cancellation-evidence-and-answers)
use the same authenticated answer ledger. A matching answer can resume application.
A different choice or stale generation refuses. The replacement test scopes
dispatch to the admitted Task and verifies general release only after the
replacement's completed document and accepted integration agree. The existing
independent review-copy closeout work is assigned to the follow-up Task.

| View | Reconciliation |
|---|---|
| `cascade-landscape`, `cascade-context` | The operator, Cascade and Git forge still supply the same external responsibilities. |
| `cascade-containers` | CLI, War Room, supervisor and repository artifacts still form the runtime and storage boundaries. The tracking lifecycle lock covers document writes and the product registration covers Git teardown. |
| `cascade-supervisor-components`, `cascade-team-components` | Existing Epic and Feature adapters enter Board admission. Board continues to use Workspace for ownership, teardown and the shared decision ledger. |
| `cascade-cli-components`, `cascade-war-room-components` | The existing supervisor handoffs now describe CLI cancellation and authenticated Board disposition. |
| `cascade-board-code` | The cancellation, feedback, disposition, owner proof and dispatch gate name their actual Python functions. |
| `cascade-workspace-commands-code` | `main` delegates to `_run_cancellation_command` in `cascade/cli.py`. |
| `cascade-war-room-http-code`, `cascade-dashboard-code` | The HTTP decision routes bind the displayed evidence. Dashboard projects it through `project_cancellation_feedback` and renders it with `appendCancellationEvidence`. |
| Board, Workspace and War Room design sections linked above | The docs describe normal execution, interrupted application and owner or evidence refusal. |

## Verification

The focused native regression suite passed 178 cases before the final
live-lease guard. A separate native run on the final Workspace ownership and
teardown test selection passed 9 cases. The clean-tree supervised command
selects 188 cases, including the new partial teardown and live-lease scenarios,
both HTTP and CLI entry points, and the C4 source, closure and binding checks.

```sh
pytest -q \
  tests/test_cancellation.py \
  tests/test_cancellation_feedback.py \
  tests/board/test_child_supersession.py \
  tests/board/test_cancellation_persistence.py \
  tests/boss/test_epic_complete.py \
  tests/workspace/test_operator_decisions.py \
  tests/war_room/test_operator_request_journey.py \
  tests/workspace/test_c4_source.py \
  tests/workspace/test_c4_closure.py \
  tests/workspace/test_c4_bindings.py \
  tests/workspace/test_integration_worktrees.py::test_mutation_owner_ignores_completed_copy_in_sibling_worktree \
  tests/workspace/test_integration_worktrees.py::test_mutation_owner_rejects_changed_registry_identity \
  tests/workspace/test_integration_worktrees.py::test_mutation_owner_uses_tracking_root_in_split_project \
  tests/workspace/test_integration_worktrees.py::test_mutation_owner_split_root_rejects_changed_owner_despite_completed_sibling \
  tests/workspace/test_integration_worktrees.py::test_mutation_owner_refuses_snapshot_and_missing_registered_owner \
  tests/workspace/test_integration_worktrees.py::test_mutation_owner_accepts_returned_lifecycle_root \
  tests/workspace/test_integration_worktrees.py::test_cancel_owned_worktree_removes_only_clean_registered_artifacts \
  tests/workspace/test_integration_worktrees.py::test_cancel_owned_worktree_reports_dirty_refusal_without_mutation \
  tests/workspace/test_integration_worktrees.py::test_cancel_owned_task_preserves_a_fresh_execution_lease
```

The actual pinned Structurizr and Chromium journey passed with
`pytest -q -s tests/war_room/test_architecture_browsing_browser_journey.py -k cancellation-feedback`
(1 passed, 8 deselected). It traversed Context → Containers → Components → Code
for Board, Workspace Commands, War Room HTTP and Dashboard, opened pinned source
for seven symbols, returned to Components and restored four Code deep links.
The fixture revision was `7948d888486aca14b3f61801f2a9063ec35cd7bf`.
All four model files and the five representative source files matched the
implementation revision byte for byte. Source-contract negative cases cover a
wrong owning component and both missing and renamed declarations.

One render attempt produced all 25 views. Render scheduling to ready took
82.12 seconds, the initial browser load took 91.39 seconds, and warm traversal
took 106.41 seconds against the same render artifact. Ancillary context requests
logged broken pipes and deadlines during navigation. The browser assertions passed.

The separate run of the three legacy cases in `tests/test_cancellation_cleanup.py`
stopped at `provider_preflight_blocked` during Epic activation. Their
configured-provider rerun is assigned to the follow-up Task. The focused Git
fixtures exercise cleanup, interruption, live work and dirty refusal without
requiring provider activation.
