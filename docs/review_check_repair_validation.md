# Mandatory review repair — integration work record

Task: `task_063_001_004`; parent: `feat_063_001` at
`4cf2abe0a0d27d18b63d19598c1ba792c0208c2a`. Starting product revision:
`48f3742fee8759376dbe25eb3ff75aefbaedde1a`. This is a delivery record, not an
accepted architecture snapshot. Board task documents are protected from SWE
writes; the report is stored here rather than altering the task's sealed plan.

## Scenarios and verification

| Obligation | Evidence (test module / scenario) |
|---|---|
| Epic project-required red on unprotected target, approval pending | `tests/test_review_health.py::test_normalized_epic_conflict_routes_once[True]`: real non-default release branch and bare origin; scripted GitHub API, explicit empty requirements and Recovery contract run 17; actual periodic poll; one action and inquiry across concurrent/reloaded observations; expired matching evidence refuses, then current re-observation resumes. Actual owner graph queue delivery invokes the metered manager once, executes guarded publication, preserves target, refuses invocation replay, then run 18 independently restores the original review with approval pending. Conflict variant retains the existing semantic decision path and independent accepted-merge gates. |
| Feature project-required red and child delivery | `tests/test_late_repair_convergence.py::test_parent_requested_open_review_repair_reuses_identity_until_verified_retirement[periodic-mandatory]`: actual activation, approved Feature, original source and target, GitHub command transport and periodic poll. Healthy approval-only observation spends no paid turns. Interruption after persistent observation and before admission is replayed; interruption after admission and before delivery preserves one authority event. Expired matching observation leaves the event unread and budget unchanged; fresh observation resumes the same material. Lead and architect each spend one metered turn; the reserved SWE child shares the claim, refuses expired evidence, and subsequently spends one turn to write, commit, run red/green tests and deliver through the ordinary Task merge. Exact candidate validation and original-review publication spend one validator operation. Original run 41 on the new head is not restoration; distinct run 42 restores the check without claiming delivery verification. The ordinary parent-request variant separately verifies merged delivery and retirement. |
| Project/forge policy, producer identity, optional red, pending/missing, unknown, stale pair, native retarget | `tests/test_tracking_find.py` (project policy union, GitLab project requirement, missing/stale result, duplicate check name, native retarget and exact merged-CI pagination); `tests/feature/test_repair.py::test_retargeted_conflict_replaces_waiting_observation_and_pins_local_heads`, `test_open_target_refresh_refuses_concurrent_generation_and_unrelated_target`. |
| Dependent reviews and delivery fences | `tests/test_review_health.py::test_scripted_normalized_check_runs_update_downstream_fence_without_redispatch`; `test_failed_check_reuses_material_repair_identity_and_changed_run_reevaluates_once`; `tests/watchdog/test_parent_lifecycle_postcheck.py` exact action, accepted merge CI and target proof. |
| Persistence refusal, duplicate/admission interruption, no passive dispatch | `tests/test_review_health.py::test_review_evidence_write_refusal_blocks_green_classification`, `test_normalized_non_actionable_health_is_a_typed_wait_without_recovery_event`, GitLab real-repo prepared/authority append interruption and concurrent admission; Feature integrated scenario above. |
| Failed repair, backoff, limits, replay | `tests/test_review_recovery_journey.py` timeout/restart, unchanged deterministic failure, exhaustion, policy correction, human gate and changed heads; `tests/task/test_incident_budget.py`; `tests/agent/test_provider_recovery_contract.py::test_metered_provider_exhaustion_refuses_physical_launch` (six actual scripted invocations, seventh denied), provider replay tests. |
| Passive UI, safe evidence, explicit recheck | `tests/war_room/test_open_reviews_api.py` bounded projections, cadence/provenance, expired/malformed evidence and authenticated/coalesced recheck; `tests/test_review_health.py` registry read parity and no forge calls during reads. |
| Source pin, view ownership, render | `tests/architecture/test_reconstructed_design.py` verifies new source declarations and owning native code views; `tests/workspace/test_c4_source.py` rejects moved component owner; `tests/war_room/test_architecture_http.py::test_ready_snapshot_exposes_validated_semantics_and_annotated_svg` reads the same pinned body after mutable checkout advances and refuses renamed/deleted declarations. |

Normal trace: `poll_reviews` -> `merge_request_snapshot` ->
`record_feature_review_evidence` -> `_mandatory_request` ->
`_route_epic_mandatory` / `request_feature_review_repair` -> original action,
claim and queue -> `_mandatory_repair_turn` / `_mandatory_child_turn` ->
`admit_provider_turn` -> scoped owner publication/validation ->
`reconcile_epic_check_publication` / `record_mandatory_check_restoration`.
Open green/approval wait is distinct from merge/acceptance.

Interrupted trace: the registry commits authoritative failure before any
admission. A repeat poll recovers it; a prepared Feature action and original
queue event survive an interruption. `_mandatory_queue_refresh_pending`
preserves the unread event if the matching observation expires; current
evidence allows delivery. The launch helpers repeat the freshness fence,
and durable provider operation identity prevents replay and overspending.
No replacement incident or additional allowance is created. Expiry after an
already staged role input, but before its provider launch, is fail-closed;
automatic resumption of that particular staged-role race was not exercised.
The second adapter remains owned by Feature 002, which consumes the same
`CheckObservation` / `CheckRequest` interfaces.

## Architecture reconciliation

Model, views and source contract are synchronized at the same proposal:
445 elements, 569 explicit relationships, 25 views. A checkout declaration
scan found no missing Python/JavaScript declarations or incorrect
function/class declaration categories. Newly added declarations and exact
view owners are covered by the source-linked test. No accepted review unit,
accepted pointer, historical render, or snapshot was modified.

| Views | Owning design and actual symbols |
|---|---|
| Landscape/context/containers | Root `DESIGN.md` reviewed: existing operator, forge, provider, repository artifacts and supervisor are unchanged; HTTP/queue/repair changes remain inside the existing worker and stores. |
| `cascade-supervisor-components`, `cascade-watchdog-code` | `cascade/watchdog/DESIGN.md`: `poll_reviews`, `merge_request_snapshot`, `_effective_review_policy`, `_mandatory_request`, TypedDict `MandatoryReviewRequest`, `_route_epic_mandatory`, `current_failure_matches`, `reconcile_epic_check_publication`, `record_mandatory_check_restoration`; source links and normal/wait/postcheck flow aligned. |
| `cascade-team-components`, `cascade-epic-code`, `cascade-feature-code`, `cascade-teams-code` | `cascade/DESIGN.md`, `cascade/epic/DESIGN.md`, `cascade/feature/DESIGN.md`: existing `admit_resolution_action`, `request_feature_review_repair`, `admit_open_review_repair`, `_open_review_admission_gates`, `publish_team_review_resolution`, `record_epic_check_publication`; shared recovery/validation and existing owner boundaries. |
| `cascade-agent-code`, `cascade-task-code` | `cascade/agent/DESIGN.md`, `cascade/task/DESIGN.md`: `_mandatory_repair_turn`, `_mandatory_child_turn`, `admit_provider_turn`, `reserve_incident_operation`, provider settlement, reserved child and cumulative budget; no provider tool grant or new authority. |
| `cascade-war-room-components`, `cascade-war-room-http-code`, `cascade-dashboard-code` | `cascade/war_room/DESIGN.md`: authenticated HTTP-to-Watchdog recheck edge, `handle_get_open_reviews`, `handle_post_review_recheck`, `_periodic_review_projection`, `appendPeriodicCheck`, existing `createOpenReviewsPane`. |
| `cascade-workspace-code`, `cascade-architecture-browser-code` (architecture browser) | `cascade/workspace/DESIGN.md`, `cascade/war_room/DESIGN.md`: `_run_queue_delivery_locked`, `_mandatory_queue_refresh_pending`, `materialize_c4_source_closure`, `resource_bytes` validate same-material delayed delivery, explicit code include ownership and pinned declarations; on-demand validation does not add a separate renderer or Git probe during view navigation. |
| `cascade-board-code`, `cascade-boss-code` | Board and Boss designs reviewed: neither implementation nor authority changes. Existing delivery projection and independent acceptance/closeout checks consume the same registry; restored checks do not move work or weaken integration. Workspace remains queue and architecture owner, not another repair writer. |

Removed legacy delivery chronology and validation log from the package design;
the original historical record can be inspected at the starting revision
(`git show 48f3742f:cascade/DESIGN.md`, section “Two-tier recovery regression
and final Feature diagram reconciliation”). Current designs retain durable rules,
ownership and test references rather than work IDs or timed results.

## Actual pre-commit checks

- Broad native regression command: `pytest -q tests/test_tracking_find.py
  tests/test_review_health.py tests/test_review_publication_safeguards.py
  tests/test_review_recovery_journey.py tests/watchdog/test_parent_lifecycle_postcheck.py
  tests/task/test_incident_budget.py tests/task/test_swe_turn.py
  tests/feature/test_repair.py tests/war_room/test_open_reviews_api.py
  tests/workspace/test_c4_source.py tests/architecture/test_reconstructed_design.py`.
  220 passed, 2 failed (323.01s; concurrent browser/test contention).
  Exact-candidate fixture timed out rather than returning its intended red;
  isolated rerun of that exact test passed (26.33s total, including multiple
  validator invocations). Historical reconstruction test incorrectly required
  historical attribution in current design; it now checks the original
  pinned design revision rather than reintroducing history. Its full module
  rerun passed (5 passed). No accepted historical bytes rewritten.
- Epic conflict and mandatory scenarios: 2 passed (12.25s). Feature parent-request
  and integrated periodic mandatory variants: 2 passed (130.01s with browser
  contention). Physical budget exhaustion: 1 passed (0.64s). Source ownership
  and pinned declaration HTTP checks: 6 passed (2.77s); exact scoped snapshot
  HTTP test with stale declaration and missing file: 1 passed (8.71s).
- Pinned local Structurizr image:
  `structurizr/structurizr@sha256:c89b54231c42da90484e6bf4e398f36a40123cb4b12c9d5f09c27eef3dc9644c`,
  no pulling/installing. Native validation exited 0. Real Chromium browser test
  `pytest -q -s tests/war_room/test_architecture_browsing_browser_journey.py -k mandatory_review_code_navigation`
  passed on full authored model copied into isolated committed repository
  `1504f860109463184927df06fbd5ad7ce34d218a`. Cold render+page readiness
  85.50s, warm traversal of nine owning components 96.31s (186.14s total).
  Context -> container -> component -> Code, representative pinned source
  opens, Level up and Agent deep-link restoration executed; exactly one
  ready render operation/attempt. Default renderer deadline remains 180s,
  memory 1536 MiB, CPUs 2, pids 256, tmpfs 512 MiB. These measurements are
  observations, not latency guarantees. Browser navigation caused some
  disconnected background HTTP requests; required assertions succeeded.
- `git diff --check` passed. The final supervised gate on the committed
  deliverable supplies exact Task and Feature head identities; its outcome
  belongs to the delivery receipt, not the architecture documents.

No live forge/provider transport, merge approval, accepted architecture
publication, new dependency or trunk synchronization adapter was introduced.
