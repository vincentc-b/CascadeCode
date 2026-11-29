# Task 3 integrated architecture review

Reviewed the Task 3 merge `5f800705` against the Feature branch, the owning
Workspace and War Room designs, root and package summaries, Watchdog's postcheck
boundary, and the pinned target C4 model, views and source contract. This review
does not accept the Feature or the externally prepared package journey.

The launcher control socket now returns a bounded typed refusal for conflicting
request identity and unavailable recovery authority. The CLI retains the safe
prerequisite without exposing raw paths or exception details. A refusal before
journal publication keeps the serving pair; a retained failed transition requires
explicit resume. Workspace's design records these current control and recovery
rules. The War Room health projection now clears saved host and deployment
verification when an active transition journal is missing, corrupt or unsupported;
ordinary no-transition startup keeps its separately supported state.

The diff changes no actor, runtime process, listener, persistence owner, admission
writer or Watchdog postcheck interface, so `cascade-context`,
`cascade-containers`, `cascade-cli-components`,
`cascade-supervisor-components`, `cascade-war-room-components` and
`cascade-watchdog-code` retain their boundaries. The native
`cascade-workspace-commands-code` view now describes the real `main` Function
and `LauncherTransitionServer` Class and connects their call. The source contract
adds the matching relationship. The health correction remains in the existing
`supervisor_health_http_payload` Function represented by
`cascade-war-room-http-code`; the Dashboard consumer and its Code view do not
change. The existing Workspace sequence covers persistent stages and explicit
resume. No accepted architecture snapshot was changed.

Focused integrated validation:

- `pytest -q tests/workspace/test_c4_source.py tests/workspace/test_supervisor_readiness_projection.py::test_invalid_active_transition_downgrades_verification_without_mutating_evidence tests/workspace/test_supervisor_readiness_projection.py::test_no_transition_preserves_independently_verified_local_start tests/workspace/test_transition_control.py --tb=short`: 24 passed in 2.68 seconds.
- `git diff cad0bbcf 5f800705 -- architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl cascade/war_room/DESIGN.md DESIGN.md cascade/DESIGN.md cascade/watchdog/DESIGN.md README.md` confirmed no Task 3 changes to these boundaries.
- `git diff --check cad0bbcf 5f800705` found one extra blank line at the end of `tests/workspace/test_upgrade_refusal_journey.py`; it has no behavioral or architecture effect and remains for Task 4 cleanup.

Task 4 still owns final cross-Task durable ownership evidence, end-to-end design
and C4 reconciliation, pinned render and actual navigation, and the scenario
ledger. Successful activation from an externally prepared package remains open:
the named environment, current external signed authority and exact activation
and recovery targets have not been supplied. No package acceptance follows from
the source-process or refusal checks.
