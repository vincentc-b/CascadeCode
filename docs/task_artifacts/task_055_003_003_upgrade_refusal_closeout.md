# Task 055.003.003 upgrade-refusal closeout

## Implemented boundary

The launcher-owned transition socket now returns a closed version-1 refusal for
request identity conflicts and unavailable rollback authority. The response
contains only the stable prerequisite code and safe message. The public
`cascade upgrade activate|resume|recover` boundary preserves that type in a
bounded JSON error instead of reducing it to a generic stale-owner failure or
printing exception paths.

The launcher distinguishes a refusal before journal publication from a
post-journal failure. A pre-journal candidate or authority refusal directs the
operator to prepare fresh exact evidence; only a retained transition directs the
operator to explicit resume. Neither path grants admission or creates recovery
authority.

The new public subprocess scenarios use real `cascade up`, launcher, worker,
loopback control and HTTP processes. Missing resume/recovery identity leaves the
same launcher and worker PIDs serving, leaves the journal absent, and keeps
health and board readable. A signed source candidate changed after preparation
is refused before drain and journal publication; the original pair remains
admitted and the health result exposes the exact safe authority prerequisite
without candidate, authority, receipt, recipe, fence or stderr content.

## Verification

All process commands used finite deadlines and the fixtures own launcher,
worker and observer cleanup.

- `pytest -q tests/workspace/test_transition_control.py tests/workspace/test_upgrade_refusal_journey.py --tb=short`: 7 passed in 17.71 seconds before the changed-source case was added; the added changed-source case passed separately in 22.01 seconds.
- `python -m py_compile cascade/cli.py cascade/workspace/launcher.py cascade/workspace/transition_control.py tests/workspace/test_upgrade_refusal_journey.py && pytest -q tests/workspace/test_transition_control.py tests/workspace/test_upgrade_refusal_journey.py tests/workspace/test_c4_source.py --tb=short && git diff --check`: 22 passed in 46.05 seconds on the final working diff.
- `pytest -q tests/workspace/test_supervisor_transition.py::test_real_process_crash_preserves_charge_for_explicit_resume tests/workspace/test_upgrade_observer.py::test_observer_rejects_pid_only_old_exec_and_mixed_roots tests/workspace/test_transition_control.py::test_running_launcher_requires_retained_authority_for_explicit_recovery --tb=short`: 3 passed in 0.47 seconds at revision `31f8fa92` plus the working diff.
- `pytest -q tests/workspace/test_transition_control.py tests/workspace/test_upgrade_refusal_journey.py tests/workspace/test_supervisor_transition.py tests/workspace/test_upgrade_observer.py tests/workspace/test_activation_lifecycle_matrix.py tests/workspace/test_upgrade_candidate.py tests/workspace/test_worker_activation.py tests/workspace/test_full_pair_activation.py --tb=short`: 47 passed in 174.67 seconds before the final changed-source scenario and next-action correction. This covers the retained three-start charge, exact/conflicting request serialization, all persisted interruption stages, malformed/oversized protocol and readiness, import/source/package refusal, observer/process/root identity, worker termination and listener/lock ownership scenarios.
- `pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache tests/war_room/test_architecture_browsing_browser_journey.py::test_branch_architecture_is_pinned_navigable_and_refreshes_whole_snapshot --tb=short`: 16 passed in 217.79 seconds. The run validates the native source contract and pinned render, then traverses context → container → component → Code, Level up, deep-link restoration and representative pinned source while reusing the warm render artifact.
- Follow-up health reconciliation after the successful-process Task merge makes
  malformed and unsupported journals, and an active observation whose journal
  is missing, clear saved host/deployment verification in both serving and real
  degraded-503 projections. The reads preserve exact journal bytes and create no
  files; ordinary no-transition local startup retains independently supported
  verification. `pytest -q tests/workspace/test_supervisor_readiness_projection.py tests/workspace/test_feat_018_003_backoff_degraded_integration.py tests/workspace/test_transition_control.py tests/workspace/test_upgrade_refusal_journey.py tests/workspace/test_supervisor_transition.py::test_real_process_crash_preserves_charge_for_explicit_resume tests/workspace/test_upgrade_observer.py::test_observer_rejects_pid_only_old_exec_and_mixed_roots --tb=short`: 29 passed in 62.79 seconds. The degraded-process assertion now records the launcher responder truthfully as transport-not-ready while it returns HTTP 503.

Final supervised validation is recorded separately by the Task delivery gate
after the deliverable commit.

## Design and architecture reconciliation

Reviewed `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`,
`cascade/watchdog/DESIGN.md`, and `cascade/war_room/DESIGN.md` against the final
implementation. Workspace now states the bounded typed control refusal and its
safe CLI projection. Watchdog and War Room are unchanged because the correction
does not add a postcheck producer, read schema or UI consumer.

Context and container views are unchanged: the operator, process, listener,
repository and authority boundaries do not move. Component ownership is
unchanged under Workspace commands. The existing `main` and
`LauncherTransitionServer` Code nodes retain their real Function/Class symbols;
their descriptions are current, and the model/source contract now includes the
previously implicit CLI-to-control relationship. No accepted snapshot was
edited. The source validation and pinned navigation results above found no stale
symbol or changed ownership.

The follow-up health correction remains inside the existing
`supervisor_health_http_payload` Function node in `cascade-war-room-http-code`.
Its model description already requires stale or incomplete pair evidence to fail
closed, so no model, contract, view, context, container or component change is
needed. The Workspace design now states the malformed/unsupported/missing-active
journal rule and the independent no-transition local-start exception.

## Remaining feature-level evidence

Successful externally prepared package activation still lacks the exact external
environment and current signed package/recovery authority identified in the
pinned Feature plan. This Task did not install, copy or synthesize package
material. Task 4 remains responsible for the final cross-Task durable-ownership
ledger and full Feature architecture acceptance.
