# Coordinated activation contract closeout

The Feature owners reconciled this Task's durable handoff into the canonical
Feature work record. This artifact records review and validation evidence; it
does not duplicate the full authoritative schema.

## Accepted contract

- The existing lock-holding launcher is the only transition writer. It owns one
  schema-1 `.cascade/supervisor_transition.json` record capped at 64 KiB, with
  canonical checksum, boot/start identity, random 128-bit launcher incarnation,
  exec challenge and generation fence.
- The record retains at most 16 ordered stage receipts and 16 terminal
  request-ID/content-digest pairs. It tracks `prepared`, `draining`, `drained`,
  `activating`, `ready`, `verified`, `admission_acknowledged` and terminal
  `refused`, the exact prepared candidate/evidence, one last verified recipe and
  three activation starts. Recovery consumes the same three-start allowance;
  restart, repeated request, source watch or failed readiness cannot replenish
  it.
- Every charge or stage is written to a same-directory temporary file,
  file-`fsync`ed, atomically replaced, directory-`fsync`ed and read back before
  the related irreversible effect. Duplicate exact requests rejoin; changed
  content under the same ID, competing work, full terminal identity table,
  corruption, stale owner, unknown fields or moved evidence refuse explicitly.
- Preparation consumes no start and preserves the serving pair. Activation
  reuses `PreparedCandidate` and `recheck_prepared_candidate`; editable evidence
  binds clean source/executable/import bytes, while packages require the exact
  external environment, artifact, installed-file/dependency/import closure and
  permitted target. Git identity alone is not package authority.
- Worker-only replacement closes admission, performs the configured drain
  capped at 300 seconds, uses the existing five-second cancellation grace and
  30-second termination bound, proves the old worker group gone, charges a
  start, then retains the same launcher/flock/listener.
- Full-pair replacement proves the old worker group gone and executes the
  launcher in place. Only the same open flock, bound listener and bounded
  observer exchange cross exec. The successor validates descriptor identity,
  address, lock path, canonical roots, configuration, candidate evidence and a
  fresh exec challenge before use. PID/boot/start identity cannot prove an exec
  generation.
- A retained `upgrade_observer` process runs from pinned trusted bytes with no
  listener, lock, journal writer or admission authority. Its one-use message is
  capped at 64 KiB and 30 seconds. It independently re-reads launcher and worker
  executable/import bytes, roots, protocol/capability, process and signed
  authority facts. The launcher persists `verified` before issuing the exact
  one-use `AdmissionAck`; interruption requires fresh inspection.
- Readiness, independent pair verification, process-local worker admission and
  later Watchdog incident/product postchecks are distinct. Watchdog does not
  write the transition, own starts, perform handoff, install software or grant
  recovery. Recovery requires unchanged retained bytes, current external
  authority explicitly permitting that environment and an unspent start.
- `request_supervisor_transition` and explicit
  `resume_supervisor_transition` are the mutation boundary. Status read and
  restart never create an activation. Recipe input remains 256 KiB; journal and
  observer/control/readiness messages are 64 KiB; JSON depth is 16; preflight
  and observation are 30 seconds; readiness remains one 300-second deadline.

The canonical Feature record supplies the full stage-specific replay matrix,
typed refusals, Mermaid flow, task dependencies and decisions. It authorizes no
live deployment, package installation, source reset or second supervisor.

## Design ownership review

Reviewed `cascade/workspace/DESIGN.md` and `cascade/watchdog/DESIGN.md` against
`launcher_protocol.py`, `upgrade_candidate.py`, `lock.py`, `up.py`,
`launcher.py`, `worker.py`, `admission.py`, `runtime_identity.py`,
`supervisor_status.py`, Watchdog postcheck source and the pinned C4
model/views/contract.

Workspace owns proposal requirements `REQ-WORKSPACE-ACTIVATION-001..003` and
`DEC-WORKSPACE-ACTIVATION-001`. Watchdog owns only
`REQ-WATCHDOG-RUNTIME-ACTIVATION-001` and
`DEC-WATCHDOG-RUNTIME-ACTIVATION-001`. Existing
`REQ-WORKSPACE-RUNTIME-001` and `DEC-WORKSPACE-RUNTIME-001` remain unchanged.

| View | Owner and current source anchors | Result |
|---|---|---|
| `cascade-context` | `cascade/DESIGN.md`; no Code symbol | Unchanged: Operator, external authority, repositories and Cascade already cover the proposal. |
| `cascade-containers` | `cascade/DESIGN.md`; no Code symbol | Unchanged: CLI, supervisor/War Room and repository state remain; observer is not a deployed container or isolation claim. |
| `cascade-cli-components` | Workspace; `cascade.cli.main`, `prepare_candidate`, `up` | Add request/resume dispatch only when real functions exist. |
| `cascade-supervisor-components` | Workspace plus Watchdog consumer; `run_launcher_loop`, `drain_and_shutdown`, `verify_loaded_runtime_identity`, `reconcile_parent_lifecycle_incident` | Retain one supervisor; add actual transition/observer/postcheck collaboration without a second owner. |
| `cascade-workspace-commands-code` | Workspace; current candidate/protocol/launcher/drain/admission/runtime inspection nodes; `SupervisorLock` is real but has no dedicated node | Add only real record/store, request/resume, exec/replay and observer/authority symbols, with accurate kind/source/parent metadata. |
| `cascade-watchdog-code` | Watchdog; `reconcile_parent_lifecycle_incident`, `reconcile_open_review_repair`, `verify_incident_postcheck` | Add one real read-only activation-postcheck Function only when implemented. |
| `cascade-workspace-code` | Workspace; `kickoff_graph_queue_event`, `_run_queue_delivery_locked`, queue/checkpoint/worktree consumers | Concretely unchanged: activation does not move their state or ownership. |

No executable source symbol or deployment boundary changed, so `model.dsl`,
`views.dsl` and `workspace.contract.json` correctly remain unchanged. Adding
proposal-only nodes would be fictional. Implementation Tasks must synchronize
those three artifacts for real symbols and repeat source/design-link checks,
bounded pinned rendering, context → Code, Level up, deep-link and pinned-source
navigation, stale-symbol refusal, normal/failure/restart traces and cold/warm
reuse measurements.

## Source traces

Normal current-to-proposed path: `prepare_candidate` and
`recheck_prepared_candidate` bind candidate evidence; `SupervisorLock` and
`run_launcher_loop` retain one owner/listener; `drain_and_shutdown` provides the
bounded termination seam; the proposed in-place exec and retained observer
would inspect both generations; the existing `AdmissionAck` and `AdmissionGate`
would release only that exact worker. Watchdog later independently postchecks
the resulting runtime receipt.

Failure/restart path: preflight/refusal preserves service. Intent and start
charge are read back before effect. Explicit resume reacquires the single lock,
then reconciles the journal with live descriptor/process/byte/authority facts at
the recorded stage. Unknown or changed evidence stays closed. Recovery uses the
same remaining budget and external authority, so it cannot duplicate queue
cursors, checkpoints, Task/review claims or incident ownership.

## Verification and gaps

- Source contract plus bounded container-contract: 15 passed in 2.74 seconds.
- Revision-pinned renderer/cache plus Chromium architecture journey: 2 passed
  in 216.00 seconds before canonical Feature-owner reconciliation. The journey
  exercised context-to-Code, Level up, deep-link restoration, pinned source and
  warm artifact reuse.
- Protocol/candidate/real worker-admission/runtime-identity plus source contract:
  39 passed in 94.23 seconds.
- `git diff --check` passed.

The measurements are local evidence, not an SLA. The first two supervised
combined retries exceeded Cascade's 300-second wrapper deadline without a
pytest failure. A later browser-only run finished but was correctly marked stale
because the Feature-owner merge advanced HEAD during validation. Final
clean-tree supervised evidence is recorded by the Task gate after this
reconciliation.

No activation implementation exists yet. Integrated implementation must prove
the real full-pair and worker-only paths, every restart stage, concurrent
requests, actual termination, same-port exclusion, import/readiness failure,
dirty/mixed/split roots, stale/absent authority and package provenance. No
accepted architecture snapshot or live deployment was changed.
