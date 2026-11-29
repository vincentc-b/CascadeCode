# Task 055.003.002 upgrade-success closeout

## Implemented boundary

The public subprocess journey and retained predecessor scenarios exercise ordinary
local startup, legacy mismatch, compatible worker-only reload, editable-source
activation, and coordinated full-pair replacement with real launcher and worker
processes. The checks bind successful presentation to the terminal transition,
the process-local admission gate, and a fresh independent launcher/worker tuple.
They assert graceful worker exit, retained listener/flock ownership, same-port
exclusion, exact PID/start/generation facts, bounded outage presentation, readable
board state while admission is closed, unchanged product Git trees, and local
startup remaining deployment-unverified.

Pair observations are renewed about every three seconds only after the retained
observer rechecks both live process identities, launcher source, exact launcher
argv and `PYTHONPATH` import-root evidence, and worker import-closure bytes. A
same-PID launcher exec with changed argv cannot renew the old generation. When
the pair tuple is stale or mismatched, health retains supported transport and
work-admission facts but clears deployment-verification claims in both the
operator process slots, admission snapshot, and compatible runtime-identity projection.

## Verification

All commands used finite timeouts where the scenario can start processes. Owned
fixtures terminate their launcher, worker, observer, and browser processes.

- `timeout --kill-after=10s 6m pytest -q tests/workspace/test_supervisor_readiness_projection.py tests/workspace/test_upgrade_observer.py tests/workspace/test_upgrade_success_journey.py tests/workspace/test_upgrade_candidate.py::test_prepare_source_candidate_in_separate_process_and_recheck tests/workspace/test_worker_activation.py::test_real_worker_only_activation_requires_fresh_proof_on_retained_listener tests/workspace/test_full_pair_activation.py::test_real_full_pair_exec_adopts_same_listener_and_admits_verified_worker tests/war_room/test_ui_render.py -k 'supervisor_banner or upgrade or test_real_worker_only_activation_requires_fresh_proof_on_retained_listener or test_real_full_pair_exec_adopts_same_listener_and_admits_verified_worker or test_prepare_source_candidate_in_separate_process_and_recheck' --tb=short`: 13 passed, 58 deselected in 207.36 seconds.
- `pytest -q tests/workspace/test_supervisor_readiness_projection.py tests/workspace/test_upgrade_observer.py --tb=short`: 18 passed in 0.68 seconds on the final working diff. This includes the stale saved-receipt downgrade and a real same-PID `execve` generation refusal.
- `timeout --kill-after=10s 6m pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache tests/war_room/test_architecture_browsing_browser_journey.py::test_branch_architecture_is_pinned_navigable_and_refreshes_whole_snapshot --tb=short`: 16 passed in 193.07 seconds. This validates the source contract, pinned local render and warm artifact reuse, then exercises context → container → component → Code, Level up, deep-link restoration, and pinned-source opening.
- `git diff --check`: passed before commit.

The retained predecessor source is pinned by the Feature plan at
`3e1e521a05cdbc1bb1dcfc3eb7ea423b03c46fd2`; its named candidate, worker-only,
and full-pair scenarios were rerun above rather than treated as inherited proof.

## Design and architecture reconciliation

Reviewed `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`,
`cascade/watchdog/DESIGN.md`, and `cascade/war_room/DESIGN.md` against the final
implementation. Workspace and War Room designs now state the exec-evidence
renewal and stale-verification behavior. Watchdog remains unchanged because its
coordinated-activation postcheck is explicitly a proposal with no implemented
source symbol; this Task neither calls Watchdog nor closes a product incident.

Landscape/context and container views are unchanged because the operator,
external-authority, process, repository, listener, and persistence boundaries do
not change. Component ownership is unchanged: Workspace owns transition and pair
observation, while War Room consumes the bounded projection. Existing Code nodes
still resolve to the same real functions and declaration kinds; the correction
adds fields and checks inside those functions, not a new entry point or
relationship. The source-contract and pinned navigation checks above confirm no
stale symbol or ownership reference, so no model/view/contract edit is warranted.
No accepted architecture snapshot was modified.

## Open package prerequisite

Successful external-package activation remains open. No named already prepared
environment and artifact, current signed external package receipt/key, or exact
activation and recovery targets were supplied. The source-copy and synthetic
package fixtures are not acceptance evidence. No package was installed, copied,
extracted, or manufactured to close this row; the Feature/Epic owner must supply
the exact external material and authority before that public-interface check can
run.
