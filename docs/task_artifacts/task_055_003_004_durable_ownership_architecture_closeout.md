# Task 055.003.004 durable-ownership and architecture closeout

## Implemented boundary

The upgrade acceptance fixture now uses the canonical tracking-owned stores
instead of placeholder files. It creates a blocked Task with a consumed queue
cursor and one unread delivery event, a SQLite graph checkpoint, a queued
execution record, a claimed review-validation action, and a reserved incident
budget operation. The successful and refused public CLI journeys configure
separate product and tracking Git repositories and compare these stable
identities before and after worker drain, worker-only activation, full-pair
launcher exec, refusal, replay and process shutdown. Board reads remain available
while admission is closed. The product commit tree and tracked worktree remain
unchanged; queue, checkpoint, execution/action and incident-budget ownership
remain under the configured tracking root.

The real replay exposed two closed-loop defects. A persisted transition retained
only the authority manifest ID, so public resume could not reconstruct the
current signed authority. After journal publication, candidate recheck also
consulted public health even though incomplete-transition health correctly clears
host-observed evidence. The launcher control boundary now retains and boundedly
opens the exact signed-authority path as a regular no-follow file, and the lock
owner supplies its measured launcher offer to post-publication and replay
rechecks. Resume binds the reopened canonical authority and reconstructed request
content digests to the journal before adoption. Missing, oversized, symlinked or
changed authority fails before drain. No new journal, supervisor, authority, or
admission path was introduced.

## Scenario evidence ledger

The deliverable source revision is the commit containing this ledger; the final
supervised command records its exact `HEAD^{commit}` and `final_validation`.
Every process command below has a finite timeout, and the subprocess fixtures own
launcher, worker, observer and browser cleanup.

| Feature scenario | Current command and observation | Retained predecessor evidence |
|---|---|---|
| Local start, legacy mismatch and explicit full restart | `timeout --kill-after=10s 6m pytest -q tests/workspace/test_upgrade_success_journey.py --tb=short`; local start was admitted but deployment-unverified, then the full-pair path retained the launcher PID/listener while changing exec generation and worker PID/start. | `test_upgrade_candidate.py::test_prepare_source_candidate_in_separate_process_and_recheck`; `test_full_pair_activation.py::test_real_full_pair_exec_adopts_same_listener_and_admits_verified_worker` |
| Compatible editable reload, drain and same-port exclusion | Same public success command; the old worker exited, the new worker matched source/capability generation, health showed the closed gate, board GET stayed `200`, and a second `cascade up` on the port was refused. | `test_worker_activation.py::test_real_worker_only_activation_requires_fresh_proof_on_retained_listener`; uncooperative-process-group coverage in `test_worker_activation.py` |
| Coordinated protocol change and package candidate | The same source-candidate journey verified a fresh launcher/worker tuple and warm observation renewal. Successful external-package activation remains open because no named prepared environment and current signed package/recovery authority were supplied. | `test_full_pair_activation.py::test_real_full_pair_exec_adopts_same_listener_and_admits_verified_worker`; `test_upgrade_candidate.py::test_external_package_receipt_binds_existing_bytes_and_target` (parser/refusal evidence only) |
| Interruption and replay at persisted stages | `pytest -q tests/workspace/test_activation_lifecycle_matrix.py --tb=short`: 6 passed in 1.31 seconds for `prepared`, `draining`, `drained`, `activating`, `ready`, and `verified`; each adoption retained exact queue cursor, checkpoint messages, action claim and incident reservation. | `test_supervisor_transition.py::test_resume_adopts_fresh_fence_invalidates_observation_and_keeps_budget`; `test_real_process_crash_preserves_charge_for_explicit_resume` |
| Duplicate/conflicting request, same-port and observer loss | The public success journey checked same-port exclusion and fresh pair renewal; the focused predecessor suite remains the exact conflict/observer gate. | `test_supervisor_transition.py::test_real_process_requests_serialize_same_and_conflicting_ids`; `test_full_pair_activation.py::test_boot_pinned_observer_refuses_before_real_worker_drain` |
| Dirty source, readiness/protocol/authority and bounded retry refusals | The focused command below covers changed source plus missing, oversized, symlinked and changed-but-valid retained authority before adoption or drain; the old pair, board, target tree and tracking ownership remain current. | `test_upgrade_observer.py::test_observer_rejects_pid_only_old_exec_and_mixed_roots`; `test_transition_control.py::test_running_launcher_requires_retained_authority_for_explicit_recovery`; the retained three-start tests in `test_supervisor_transition.py` |
| Durable delivery/checkpoint, review claim, incident and split roots | `timeout --kill-after=10s 6m pytest -q tests/workspace/test_upgrade_success_journey.py tests/workspace/test_upgrade_refusal_journey.py tests/workspace/test_activation_lifecycle_matrix.py tests/workspace/test_transition_control.py tests/workspace/test_supervisor_transition.py tests/workspace/test_launcher_activation.py --tb=short`: 38 passed in 142.83 seconds. Stable snapshots compared owner path, queue cursor/end, unread event type, checkpoint message count, execution attempt/phase, action/generation/claim, and incident operation/claim/state/reserved usage. | Existing Workspace owner, Watchdog reservation and incident postcheck suites remain separate gates; an upgrade never substitutes for their product/incident postchecks. |

The health assertions distinguish transport readiness, host observation,
deployment verification and work admission. Successful convergence additionally
matches launcher PID/start/exec/protocol generation and worker
PID/start/source/capability generation, renews the pair observation after 10.5
seconds, and proves no second supervisor owns the port. Refusal retains the old
live pair and does not publish a transition journal when candidate evidence
changes before admission.

## Design and architecture reconciliation

Reviewed `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`,
`cascade/watchdog/DESIGN.md`, `cascade/war_room/DESIGN.md`, and `README.md` against
the final Feature diff. Workspace design now records bounded signed-authority
reconstruction, launcher-owned post-publication compatibility evidence, and the
canonical durable-state matrix. Root/package, Watchdog, War Room and README need
no edit: actors, CLI syntax, public health schema, Watchdog postcheck ownership,
and operator prerequisites did not change.

Diagram-impact reconciliation:

- `cascade-context` and landscape are unchanged because operator, external
  authority and system responsibility boundaries do not change.
- `cascade-containers` is unchanged because launcher/worker, loopback listener,
  target/tracking repository and persistence boundaries are unchanged.
- `cascade-cli-components`, `cascade-supervisor-components`, and
  `cascade-war-room-components` are unchanged because the existing Workspace
  transition/control owner and War Room read-only consumer retain their
  relationships.
- `cascade-war-room-http-code` and `cascade-dashboard-code` are unchanged because
  this Task changes no health route, projection, response field or browser symbol.
- `cascade-workspace-commands-code` remains current: the changed declarations are
  the existing `LauncherTransitionServer`, `request_supervisor_transition`,
  `resume_supervisor_transition`, `recheck_prepared_candidate`,
  `activate_launcher_transition`, and `activate_worker_only` Function/Class nodes.
  Their source paths, declaration kinds, component ownership and relationships
  did not change.
- `cascade-workspace-code` and `cascade-watchdog-code` are unchanged because the
  Task consumes their existing queue/checkpoint/execution/action/reservation
  interfaces without changing a symbol or ownership boundary.

No accepted architecture snapshot was edited. The native model, views and source
contract therefore need no symbol or relationship change.

## Architecture verification and measurements

`timeout --kill-after=10s 6m pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache tests/war_room/test_architecture_browsing_browser_journey.py::test_branch_architecture_is_pinned_navigable_and_refreshes_whole_snapshot --tb=short`
passed 16 tests in 202.79 seconds. It validated all source symbols and component
owners, produced every contracted view in one validated renderer handoff, and
proved a second identical submission returned `cache_hit=True`, the same artifact
directory and binding manifest within its five-second wait bound. The browser
traversed Context → Containers → Components → Code, returned with Level up,
restored deep links, and opened representative revision-pinned source. Three
warm board refreshes added zero render operations, demonstrating artifact reuse
without per-view process startup. Renderer source/output/deadline limits remained
the existing 2 MiB/4 MiB/16 MiB and 180-second bounds.

A separate timed invocation of the same real renderer measured 25 views in one
handoff: cold render 66.571 seconds, warm identical submission 0.103577 seconds,
`warm_cache_hit=True`, and the same artifact directory. These are observations
from this checkout, not universal latency promises.

## Remaining gap

The successful externally prepared package row is material and remains open.
This checkout still names no pre-existing environment/artifact, current external
signed package receipt/key, or exact activation and recovery targets. No package
was installed, copied, extracted or synthesized. Feature completion must remain
blocked on the external material identified by the pinned Feature decision.
The gap was routed to `feat_055_003` with durable request
`task_055_003_004-package-authority-gap-v1`.
