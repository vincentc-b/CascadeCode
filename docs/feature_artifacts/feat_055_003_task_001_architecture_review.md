# Task 1 architecture review

Reviewed the committed Task branch `task/task_055_003_001` at `15dee518`
against the owning Feature plan `ec2a6b576ae7bb7246dfa7b08258c3785eb3ff3c`.
The branch is active and has not been integrated into the Feature checkout.
This review is of committed source only; it is not Task acceptance or a new
architecture publication.

## Reviewed artifacts

- `cascade/war_room/DESIGN.md`, including the supervisor upgrade health and
  banner requirement, decision and normal/unavailable sequence.
- `cascade/workspace/supervisor_readiness.py`,
  `cascade/workspace/supervisor_status.py`,
  `cascade/workspace/supervisor_transition.py`,
  `cascade/war_room/health_routes.py`,
  `cascade/workspace/degraded_responder.py`, and
  `cascade/war_room/static/war_room.js`.
- The Task diff to the target model, views and source contract. It adds native
  `cascade-war-room-http-code` and `cascade-dashboard-code` nodes with source
  paths and declaration kinds for the health route, projection and banner.
- The unchanged root, package, Workspace and Watchdog design boundaries were
  compared with the owning planning review; final reconciliation belongs to
  Task 4 after all implementation is integrated.

## Material gaps in the committed diff

1. `supervisor_readiness.py` derives host and deployment verification from
   status fields without a fresh exact join to transition request, candidate,
   writer sequence, launcher exec challenge, boot, process start and capability
   generation. No periodic producer observation is visible. A saved status can
   therefore outlive its process and still appear verified.
2. `read_supervisor_status` still calls `read_text` without the planned 64 KiB
   input limit. `supervisor_health_http_payload` does not enforce the planned
   16 KiB encoded response limit. Identity strings are clipped instead of
   rejected when oversized.
3. `pollSupervisorHealth` still ignores failed polls, leaving a previous
   success banner apparently current. The committed browser code does not
   invalidate late responses or a hidden-tab resume.
4. The Task's War Room design states bounded, current behavior without the
   limits and freshness gates above. It needs reconciliation after source is
   corrected. A successful render cannot establish these runtime properties.

The Task owner received these findings through the canonical team message
`feat_055_003:feat_055_003:architect-task1-committed-diff-review-20261129`.
No product file, accepted snapshot or source contract was changed by this
review. Source-contract, pinned rendering, browser navigation and focused
behavior checks must be repeated against the corrected, integrated revision.
The prior planning publication's `no_diagram_change` result covers only the
planning revision; implementation architecture review remains open.

## Re-review of committed correction

The Task branch reached `4361e419`, including implementation commit `2c5fa218`.
The 64 KiB status read cap, eight-level JSON limit, 16 KiB encoded health fallback,
and exact operator identity rejection address the corresponding earlier findings.
The revised design accurately states that the existing status producer has no
complete request/sequence/exec-challenge pair tuple. The projection therefore
withholds a verified active transition instead of promoting a saved journal stage.

Three material gaps remain:

1. `pollSupervisorHealth` ties its success-expiry timer to the newest request
   token. A later poll increments that token before its response arrives, making
   the prior timer inert. At a three-second poll interval and ten-second request
   timeout, a successful banner can remain visible for about 13 seconds. Expiry
   must follow the last displayed success independently of request ordering.
2. `supervisor_health_http_payload` can derive
   `admission.deployment_verified=true` from a stale status/runtime receipt when
   no admission-gate snapshot is supplied, including in the degraded responder.
   This contradicts an unavailable upgrade projection and the fail-closed
   verification claim. Current serving admission snapshots also need a fresh
   generation-bound claim before presentation as verified.
3. Every active transition is currently `process_observation_unavailable` because
   no complete producer tuple exists. `supervisorBannerText` then omits the known
   bounded journal stage, outage and remaining-start budget. Present those known
   fields with the unavailable warning while withholding pair verification and
   work admission. Reconcile the War Room requirement and behavior diagram with
   that presentation.

The Task owner received these findings in canonical message
`feat_055_003:feat_055_003:architect-task1-re-review-20261129-v2`.
Task acceptance, corrected-revision behavior checks, pinned rendering and actual
Code navigation remain open. No accepted snapshot or Task implementation was
changed by this review.

## Integrated review

Task 1 merged into the Feature branch at `572e8c028a6c371b07eaf59084319005bd23088f`.
The merged browser timer expires displayed success after ten seconds even when a
newer request is pending. The 64 KiB status limit, eight-level nesting limit,
16 KiB health fallback and exact identity bounds are present. The merged War
Room design records the current unavailable-pair behavior. Native
`cascade-war-room-http-code` and `cascade-dashboard-code` nodes name existing
functions with matching `Function` declaration kinds and source paths; their
component scopes remain connected in the authored views and source contract.
These source observations do not replace the Task owner's reported focused
test, render and Chromium results.

The current integrated source still has three gaps for the next process journey:

1. The degraded responder passes `http_serving=True` while returning HTTP 503.
   Without a gate snapshot, the shared payload can derive transport readiness
   and deployment verification from saved status. It needs fresh process-bound
   evidence and a fail-closed degraded presentation. A direct call with a
   recent saved `verified` receipt but no live process returned
   `transport_ready=true`, `deployment_verified=true` and
   `operator_upgrade.state=unavailable`; the reproduction used a temporary root
   and exited successfully.
2. `supervisorBannerText` hides a known journal stage, outage and remaining start
   budget whenever the pair projection is unavailable. It should show those
   bounded facts alongside the unavailable warning, without promoting saved
   completion or verification.
3. The status producer still lacks the exact pair tuple. An active transition
   consequently returns `process_observation_unavailable`; successful public
   upgrade acceptance needs a fresh launcher and worker observation joined to
   one transition and exec generation.

The Task 2 owner received the exact cases in canonical team message
`feat_055_003:feat_055_003:task2-postmerge-health-gaps-20261129`. Successful
prepared-package activation remains open pending a named external environment
and signed authority. Task 4 still owns final cross-design reconciliation and
pinned context-to-Code, Level up, deep-link, source and warm-cache acceptance
against the final integrated revision. No accepted snapshot was changed.
