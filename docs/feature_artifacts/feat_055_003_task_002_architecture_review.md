# Task 2 architecture review

Reviewed committed `task/task_055_003_002` at `e8be4259` against the Feature
plan `ec2a6b576ae7bb7246dfa7b08258c3785eb3ff3c` and integrated Feature
branch `5e9d200c`. The Task is active and its changes are not integrated here.
This is a review of committed source, not Task acceptance or architecture
publication.

## Reviewed boundaries

- `cascade/workspace/supervisor_readiness.py`, `supervisor_status.py`,
  `launcher.py`, `worker.py`, `worker_activation.py` and
  `full_pair_activation.py`, including the observer-backed status producer and
  health join.
- `cascade/war_room/DESIGN.md` and `cascade/workspace/DESIGN.md` against the
  changed producer and consumer behavior.
- The target model, views and source contract. The new
  `cascade-workspace-commands-code` successor-status node names the real
  `_publish_successor_status` function with `Function` declaration kind,
  component parent, source path and symbol. Context and container boundaries
  do not change in this diff: the same launcher, worker, listener, status and
  transition journal remain in use. Final navigation and pinned render checks
  belong to integrated acceptance.

## Material gaps

1. `UpgradeProcessObservation.observed_at` is created once during worker-only
   or full-pair activation. Later launcher and worker status writes retain that
   timestamp. The ten-second freshness gate necessarily downgrades a live
   admitted pair to `process_observation_stale`, with no periodic independent
   process observation to restore it. Refresh must recheck the current pair and
   exact transition generation through the existing owner path; changing a
   status timestamp alone would not provide fresh host evidence.
2. The degraded responder calls `supervisor_health_http_payload` with
   `http_serving=True` and no admission snapshot. The fallback still derives
   `host_observed` and `deployment_verified` from a saved runtime receipt.
   A dead previous worker can therefore appear verified in an HTTP 503
   response. Degraded transport, host, deployment and admission claims must
   fail closed.
3. The projection reads a bounded transition summary and then the full journal
   separately. It joins the observation to the latter without matching that
   record's request, candidate and sequence back to the summary. A concurrent
   transition can combine a previous stage or budget with a newer observed pair.
   Use one bounded record or reject changed identity across the two reads.
4. The branch does not change `supervisorBannerText`. The integrated browser
   still hides a known stage, outage and remaining budget when pair observation
   is unavailable. Show those bounded journal facts with the unavailable
   warning, without promoting verification or admission.

The owner received these findings in canonical team message
`feat_055_003:feat_055_003:architect-task2-committed-review-20261129`.
Successful prepared-package activation remains open because the exact external
environment and current signed authority have not been supplied. The new source
journey does not claim package acceptance. No accepted snapshot or Task source
was changed by this review.

## Correction review at `8f9fa493`

The Task branch now refreshes admitted pair evidence through the independent
observer, fails the degraded admission flags closed, checks the journal identity
across its two bounded reads, and renders known stage/outage/budget while pair
evidence is unavailable. Those changes address the four findings above in the
reviewed source. Integrated acceptance and package success remain open.

Two proof gaps remain:

1. A fresh status and admission snapshot can carry an expired pair observation.
   A read-only reproduction in the Task worktree supplied an observation older
   than ten seconds to `supervisor_health_http_payload` and returned
   `operator_upgrade.state=unavailable` with
   `reason=process_observation_stale`, but both
   `operator_upgrade.current.worker.deployment_verified` and
   `runtime_identity.deployment_verified` remained `true`. The fallback process
   and runtime projections still take saved verification from the status/admission
   receipt without the fresh pair join.
2. `refresh_upgrade_process_observation` uses `observe_worker_activation` for
   continued verification. That observer checks the launcher's PID, start,
   executable and source-tree bytes, but does not check the live launcher argv
   exec challenge or loaded launcher import closure. A same-PID exec can keep
   PID/start while changing the running launcher generation, yet the refresh
   renews the old challenge. The full-pair activation observer checks those
   facts before initial admission; renewal needs equivalent generation proof.

These findings were routed to the active Task owner through canonical team
message `feat_055_003:feat_055_003:task2-refresh-review-8f9fa493-20261129`.
Reviewed `cascade/workspace/supervisor_readiness.py`, `worker_activation.py`,
`upgrade_observer.py`, `launcher.py`, `full_pair_activation.py`,
`degraded_responder.py`, the War Room banner and both owning designs. This
follow-up changed no model or design source; the source-contract and pinned
navigation checks remain acceptance gates after correction and integration.

## Integrated review at `cad0bbcf`

Task 2 is merged into the Feature branch. Its final correction renews pair
evidence through the retained observer, compares the live launcher argv and
import root with the accepted exec evidence, and downgrades saved verification
when a known transition's pair observation expires. The focused final checks
and pinned architecture navigation are recorded in
`docs/task_artifacts/task_055_003_002_upgrade_success_closeout.md`. Context,
container and component ownership remains unchanged; the Workspace Code view
contains the real successor-status publisher and its source contract validates.

One failure path remains for the active refusal/replay Task. A direct call on
this merged branch with a corrupt journal and fresh saved serving/admission
status returned `operator_upgrade.state=unavailable`,
`reason=transition_corrupt`, and `stage=unavailable`, while both
`admission.deployment_verified` and
`runtime_identity.deployment_verified` remained true. The final downgrade in
`supervisor_health_http_payload` currently runs only when the projected stage
is not `unavailable`; malformed transition evidence takes the other branch.
The exact reproduction was sent to `task_055_003_003` in canonical message
`feat_055_003:feat_055_003:task3-corrupt-transition-health-verification-20261129`.
This is a failure-presentation gap, not a claim that Task 2's successful source
journey failed. Task 3 should cover corrupt/unsupported transition evidence and
degraded health while keeping ordinary no-transition local startup truthful.

Successful external-package activation is still open because no named prepared
environment or current signed package authority was supplied. Final integrated
architecture and durable ownership acceptance remain with the subsequent Task.
