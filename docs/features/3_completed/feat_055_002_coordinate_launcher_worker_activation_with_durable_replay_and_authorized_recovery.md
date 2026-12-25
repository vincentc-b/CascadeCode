---
id: feat_055_002
title: Coordinate launcher-worker activation with durable replay and authorized recovery
tier: feature
status: completed
parent: epic_055
children:
- task_055_002_001
- task_055_002_002
- task_055_002_003
- task_055_002_004
- task_055_002_005
- task_055_002_006
depends_on:
- feat_055_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 6bcbbb27b2e4160f214d16ffd6ef583aa68d1557
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  feature_lead: high
  feature_architect: high
  swe: medium
approved_at: '2026-11-29T07:14:44.042996+00:00'
---
# Coordinate launcher-worker activation with durable replay and authorized recovery

## Parent Epic

epic_055

## Scope

## Intent

Activate one compatible launcher/worker generation through a serialized, durable transition, preserving work ownership and independently verifying the actual runtime.

## Scope and acceptance

- Consume the exact candidate/protocol contract from feat_055_001. The existing launcher and SupervisorLock remain the only lifecycle owner. No second supervisor, recovery ledger, credential issuer or installer.
- Extend existing supervisor-owned lifecycle evidence with versioned request/candidate identity, stage receipts (prepare, drain, activate, ready, independently verified completion), retained last-working recipe and fixed persisted attempt budget. Atomic publication and replay must inspect live process facts; unknown/corrupt/stale receipts refuse.
- Stop admission and reuse configured worker drain, HTTP joins, live-turn cancellation and existing incident bounds. Preserve queue cursors/checkpoints, Task/review/action claims, incidents, roots, host/port and approved configuration.
- Implement worker-only reload only after positive compatibility. Otherwise terminate the old worker group, then re-exec the launcher in place while retaining the same open flock description and bound listener. Validate inherited descriptors before any work admission. Prove same-port exclusion and one active owner. PID alone cannot establish a new generation, including PID-preserving exec.
- Independently inspect launcher and worker boot/start identity, executable, loaded source/import bytes, roots, authority and capability generation. Keep readiness distinct from verified completion and incident/product postchecks. Reopen admission only after the transition gate.
- Support editable candidates and externally prepared installed-package environments under the existing external installation-authority boundary. Bind package artifact/provenance to signed evidence; Git checkout identity alone is insufficient package evidence. No package installation or source reset is authorized.
- Preflight failure preserves the serving pair. Failed activation/readiness consumes a finite budget for unchanged evidence across restarts. Resume a retained working recipe only with unchanged bytes and current explicit authority permitting that recovery; otherwise expose exact authority/rollback prerequisite.
- Duplicate request IDs return the same transition; competing candidates are serialized/refused by owner/generation. Interrupt and resume every persisted stage without lost/duplicated Task/review/incident ownership.
- Real-process tests cover full-pair protocol upgrade, worker-only reload, actual graceful termination, same-port ownership, restart interruption, concurrent requests, failed import/readiness, dirty/mixed roots, stale authority, absent rollback authority and split target/tracking roots. Fake transport is permitted, mocked successful lifecycle operations are not.

## Design and Task criteria

Own cascade/workspace/DESIGN.md lifecycle, persistence, restart and authority boundaries; reconcile cascade/watchdog/DESIGN.md postcheck and parent interfaces. Preserve REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001; assign new durable local IDs only once. Extend current behavior diagrams for normal activation, replay and authority refusal after implementation.

Review cascade-context/cascade-containers/cascade-cli-components/cascade-supervisor-components and reconcile actual boundary changes. Update integrated cascade-workspace-commands-code and cascade-watchdog-code for real transition/replay/independent-inspection symbols; inspect cascade-workspace-code queue/checkpoint consumers and justify unchanged mappings when applicable. Synchronize model/contract, accurate declaration kinds and source/parent metadata. No fictional code nodes or OS isolation claims.

Every affected Task must carry source-contract validation, pinned bounded render, actual context-to-Code/Level up/deep-link/pinned-source checks, source/design-link validation and normal/failure tracing. Preserve render caching/bounds and revision-pinned publication; report measured performance and gaps. Work records own implementation evidence/history.

## Planning gate

Feature architects must make the descriptor/lock handoff, persisted schema, exact finite limits and independent launcher verifier reviewable before Task sign-off. Any need to change Epic authority/scope requires an amendment. No live deployment is authorized.

## Data structures

The existing launcher is the only transition writer. It owns one schema-1 `.cascade/supervisor_transition.json` record of at most 64 KiB. The record contains the canonical request ID (1–128 ASCII bytes), exact prepared-candidate digest and evidence fingerprint, source/package kind, mode, workspace/target/tracking roots, host/port and approved configuration digest, stage and monotonically increasing sequence, at most 16 ordered stage receipts, three activation starts consumed, the last verified working recipe reference, its exact content digest and authority reference (each re-read on resume), and a bounded table of at most 16 terminal request-ID/content-digest pairs. A full table refuses another request with `transition_history_full`, so an ID is never evicted or silently permitted to be reused with different content. The record carries a SHA-256 checksum over canonical JSON and a writer fence: boot ID, process-start identity, random 128-bit launcher incarnation, exec challenge and generation. A receipt binds sequence, stage, request/candidate digest, writer fence, process identities, evidence digest and UTC time. Stage values are `prepared`, `draining`, `drained`, `activating`, `ready`, `verified`, `admission_acknowledged`, and terminal `refused`.

Under the existing `SupervisorLock`, each stage or attempt charge writes a bounded temporary file, fsyncs that file, atomically replaces the journal, fsyncs the containing directory and reads back the expected digest before the related irreversible action. The launcher alone changes transition fields. Worker serving/draining status updates preserve the versioned transition and cannot overwrite it. Missing journal means no pending transition; malformed schema/checksum, reordered receipts, stale owner, changed candidate or unknown critical fields fail closed. Same request ID and content digest rejoins the retained transition; a reused ID with different content refuses. A competing request refuses while an existing transition is unresolved. An unchanged evidence fingerprint never resets the three-start budget across restart, repeat request, watch update or failed readiness. An attempt is charged before each worker spawn or launcher exec, including recovery. Preflight refusal leaves the current pair serving and consumes no start.

The supported interfaces are `request_supervisor_transition(request_id, prepared_candidate, authority)` and explicit `resume_supervisor_transition(request_id)`; neither a status read nor a daemon restart implicitly creates another activation. The request reads at most the already bounded 256 KiB preparation recipe through Feature 1's `prepare_candidate`, and activation invokes `recheck_prepared_candidate` against exact bytes and configuration. The transition record enforces its own 64 KiB cap; control/readiness/observer messages are individually capped at 64 KiB and strict JSON depth 16. Preflight and observer each have a 30-second deadline; worker readiness retains a single 300-second deadline. The configured worker turn-drain window is capped at 300 seconds for an activation, followed by the existing five-second cancellation grace and a 30-second process-group termination/escalation deadline. Timeout is a typed failed attempt and cannot grant admission.

## API contracts

Feature 1 owns `PreparedCandidate`, `assess_protocol_compatibility`, `parse_admission_ack` and the closed `AdmissionGate`; this feature consumes those interfaces. A `worker_only` classification is a transport decision and needs a fresh host observation of the serving pair. An unknown launcher offer requires full restart. Preparation and ordinary local startup remain deployment-unverified. Transport-ready, host-observed, deployment-verified and process-local admitted are separate states.

For `worker_only`, persist drain intent, close admission, invoke the existing HTTP/turn drain, reap the old worker group, persist `drained` and charge an attempt before spawning the new worker under the same launcher, flock and listener. For `full_launcher_required`, persist the same intent and prove old worker group exit before `execve` in the launcher process. Preserve the SAME open flock description and listen socket across exec; do not unlock/relock or rebind. The exec path has an explicit inherited-FD allowlist. The successor validates descriptor type, device/inode or socket identity, local address, lock path, canonical roots, approved configuration, candidate evidence and the fresh exec challenge, then clears inheritance. PID, boot ID and start time may survive exec, so they are insufficient generation proof. An exec syscall failure remains in the old launcher, records a failed charged attempt and keeps admission closed; successor death requires a separately invoked bounded resume and never starts an unjournaled daemon.

A retained pinned observer entry point, proposed as `cascade.workspace.upgrade_observer`, is started from trusted retained source bytes before launcher exec as a separate bounded process. Its control descriptor is included in the explicit exec allowlist and closed after the verdict. It inherits no listener, lock, journal writer or work-admission descriptor. A one-use 64 KiB control exchange with a 30-second deadline binds its verdict to the candidate/authority digest, approved recipe, both launcher and worker process reports and live Linux host observations. Full-pair exec additionally requires the fresh exec challenge in the successor launcher's live process evidence. Worker-only reload retains the existing launcher generation, so its proof binds the prior measured boot offer and a fresh observer nonce to a current host inspection; the new worker must carry its current spawn generation. The worker-only observer binds the retained launcher's measured boot offer and a fresh inspection nonce without requiring an exec marker in its live argv. It measures the loaded import closure, executable, roots, protocol/capability generation, process identities and signed reviewed/integrated installation lineage. It independently re-reads both processes; self-report is input, never proof. Missing observer/retained bytes, stale receipt, unverifiable closure or an incomplete report keeps admission closed. Replay invalidates prior live observations and reruns inspection. The launcher writes the `verified` receipt before emitting Feature 1's one-use acknowledgement. It persists acknowledgement completion afterward; a crash between those writes requires fresh inspection and a new exact acknowledgement, while the old worker gate stays closed or drains on parent loss. Watchdog incident and product postchecks remain independent later gates.

Package activation consumes an exact already prepared environment and a discriminated signed package authority binding interpreter and entry point, installed-file bytes and import closure, artifact digest, dependency inventory, reviewed/integrated lineage and explicit activation or recovery target. Version or RECORD metadata and source-only authority are insufficient. The delivered schema-3 `verify_external_package_receipt` authenticates exact package bytes, reviewed/integrated lineage and distinct activation/recovery targets. [The package preparation test](../../../tests/workspace/test_upgrade_candidate.py) exercises a real prepared environment and exact recheck, so the authority-schema and preparation-fixture prerequisites are closed. The merged real-process package worker activation fixture exercises signed package evidence, independent observer proof and admission on the retained listener. Explicit package recovery reauthenticates the distinct recovery target; these fixtures do not establish a live deployment. No preparation, installation, extraction, copy, dependency upgrade or rollback is implied by this plan. Recovery uses the retained exact recipe only when current external authority explicitly names recovery to that environment; otherwise return `rollback_authority_required`.

Replay is locked and stage-specific. At `prepared` or `draining`, reconcile the live old worker and resume only an authorized drain. At `drained`, do not spawn without a persisted unspent charge. At `activating` or `ready`, verify live holders, bytes and authority before proceeding; changed or unknown evidence keeps admission closed and a retry needs a new persisted charge. At `verified` or `admission_acknowledged`, invalidate saved live observations and reinspect before any new acknowledgement. The journal never grants authority from a saved PID, status projection or receipt alone. Distinct safe refusal codes include `transition_corrupt`, `transition_stale_owner`, `request_identity_conflict`, `transition_history_full`, `transition_in_progress`, `candidate_evidence_changed`, `protocol_incompatible`, `deployment_authority_required`, `rollback_authority_required`, `observer_unavailable`, `launcher_verification_failed`, `worker_verification_failed`, `activation_budget_exhausted`, and `exec_failed`; responses contain no raw receipts or secrets.

Feature 3 receives a stable bounded read-only projection of current/candidate identities, stage, compatibility, remaining budget, outage state and safe next step. The projection excludes secrets and raw receipts. It is derived from the existing status and transition record, never a second recovery or work ledger.

## Logic flow

```mermaid
flowchart TD
  Request[Exact request and authority] --> Preflight{Recheck prepared candidate and live compatibility}
  Preflight -->|refuse| Serving[Keep old pair serving]
  Preflight -->|pass| Intent[Persist request and drain intent]
  Intent --> Drain[Close admission; drain and reap old worker group]
  Drain --> Drained[Persist drained; prove group exit]
  Drained --> Charge[Persist one of three starts]
  Charge --> Mode{Worker only?}
  Mode -->|yes| Worker[Spawn worker on retained listener]
  Mode -->|no| Exec[Persist exec challenge; exec launcher in place]
  Exec --> Adopt[Validate same lock/listener and FD allowlist]
  Adopt --> Worker
  Worker --> Ready[Bounded readiness while gate closed]
  Ready --> Observer[Retained pinned observer inspects both live processes]
  Observer -->|current| Verified[Persist verified then acknowledge exact gate]
  Observer -->|refuse or timeout| Closed[Remain closed; explicit bounded resume]
  Replay[Explicit resume after interruption] --> Inspect[Reconcile journal, live holders, bytes and authority]
  Inspect --> Intent
  Inspect --> Drained
  Inspect --> Observer
```

## Task breakdown

| Task | Deliverable | Depends on |
|---|---|---|
| task_055_002_001 | Reviewable transition schema, finite limits, descriptor/lock handoff, independent verifier and architecture proposal | — |
| task_055_002_002 | Serialized supervisor-owned journal, idempotent requests, replay and persisted budget | 001 |
| task_055_002_003 | External authority and independent launcher/worker runtime proof | 001 |
| task_055_002_004 | Compatible worker reload with drain and admission gates | 002, 003 |
| task_055_002_005 | In-place full-pair exec, descriptor adoption and explicit authorized recovery | 002, 003, 004 |
| task_055_002_006 | Real-process lifecycle matrix and final architecture reconciliation | 004, 005 |

### Diagram-impact inventory

| Level / view key | Owning design | Source boundary and required review | Task owner and verification |
|---|---|---|---|
| System context: `cascade-context` | `cascade/DESIGN.md` | Confirm external installation authority and operator boundary; update only if the implemented interaction changes it. | 001 inventories; 003 and 006 reconcile source and rendered navigation. |
| Containers: `cascade-containers` | `cascade/DESIGN.md` | Check launcher/worker runtime, listener and durable state; do not imply OS isolation or add a fictional deployment. | 001 proposes; 002, 005 and 006 reconcile and render. |
| Components: `cascade-cli-components`, `cascade-supervisor-components` | `cascade/workspace/DESIGN.md`; `cascade/watchdog/DESIGN.md` for postcheck | Trace `up`, `run_launcher_loop`, `run_worker`, `drain_and_shutdown`, runtime authority/verifier and Watchdog postcheck interfaces. | 001 inventories; 002–006 update affected boundaries and validate navigation. |
| Integrated Code: `cascade-workspace-commands-code`, `cascade-watchdog-code` | `cascade/workspace/DESIGN.md`; `cascade/watchdog/DESIGN.md` | Add only real transition, replay, handoff, verification and postcheck symbols; synchronize declaration kind, parent, source path/symbol and model contract. | 002–006 update and validate source contract, pinned render, context-to-Code, Level up, deep link and pinned source. |
| Integrated Code: `cascade-workspace-code` | `cascade/workspace/DESIGN.md` | Inspect queue/checkpoint consumers; retain mapping if their implementation and ownership are unchanged, with a concrete diff-based reason. | 001 inventories; 006 confirms final mapping and links. |
| Supplementary behavior | `cascade/workspace/DESIGN.md`; `cascade/watchdog/DESIGN.md` | Explain normal activation, persisted replay, authority refusal and independent postcheck with source-linked flow. | 001 proposes; 002–006 reconcile normal/failure traces and record measured render cost and gaps. |

## Risks & upward questions

- The transition schema, three-start budget, independent observer, launcher control path, worker-only and full-pair activation, explicit recovery, and real-process lifecycle checks are merged. A final revision-pinned architecture publication record for the integrated Feature revision has not been identified; this remains a publication gate.
- The predecessor's board spec is content-scoped from this Feature; the checked-in protocol implementation is the available baseline. Any Epic authority or scope change is routed through an amendment.

## Planning review and handoff

Reviewed the merged Task 004 diff, [Workspace design](../../../cascade/workspace/DESIGN.md), [Watchdog design](../../../cascade/watchdog/DESIGN.md), the C4 model/views/source contract, and the delivered `worker_activation.py`, `upgrade_observer.py`, `launcher.py` and `worker.py` interfaces. The worker-only coordinator rechecks a compatible prepared candidate, persists drain intent, proves the old worker process group exited, charges a durable start, verifies versioned readiness and the loaded worker, obtains fresh independent pair observations, persists verified state, and emits a generation-bound admission acknowledgement. The observer now supports a retained launcher without an argv exec marker; full-pair replacement still requires a fresh exec challenge.

At the Task 004 review, `tests/workspace/test_worker_activation.py` passed all five cases in 108.02 seconds in this integration worktree. It uses real worker processes, listener and flock, and tests stale, missing and changed final observer proof. The test injects an in-process observer callback, so it does not establish the default observer subprocess path. At that review, `activate_worker_only` and `acknowledge_verified_worker` had no production caller in `launcher.py` or `up.py`; Task 005 subsequently connected the lifecycle entry point. I notified Task 005's owner to connect the lifecycle entry point or explicitly hand it to Task 006, and to cover the default observer process before lifecycle acceptance.

Diagram impact after Task 004: `cascade-context` and `cascade-containers` retain the same actors, deployed processes, listener and persistent-state boundaries. `cascade-cli-components` and `cascade-supervisor-components` still place lifecycle coordination in Workspace rather than another deployment. `cascade-workspace-commands-code`, its model and source contract now include the real worker activation and observer declarations. `cascade-workspace-code` queue/checkpoint consumers and `cascade-watchdog-code` postcheck symbols remain unchanged because Task 004 did not edit those interfaces. [Workspace design](../../../cascade/workspace/DESIGN.md) links the coordinator and its stage sequence; [Watchdog design](../../../cascade/watchdog/DESIGN.md) retains independent incident/product postchecks. Task 006 owns final cross-level reconciliation and fresh revision-pinned diagram publication against completed source, including bounded render, context-to-Code, Level up, deep link, pinned-source navigation, stale-symbol checks and warm reuse evidence.

The Task 002 closeout records 46 focused and 65 expanded passing tests, source-contract validation, and a real pinned render. Its browser journey reached Code and opened pinned source, then failed at a later branch-refresh documentation-revision assertion; the final navigation gate remains open. Task 003 records 26 passing authority/observer/runtime tests, a 74.77-second pinned render/cache test, and two passing browser journeys in 256.32 seconds. Its package fixture proves prepare/recheck of an already prepared environment, not live activation. No package install, deployment or source reset occurred. Task 005 and Task 006 have merged. The final lifecycle matrix and architecture checks are recorded in Closeout.

Design review of the current worker-only implementation checked [Workspace design](../../../cascade/workspace/DESIGN.md), [Watchdog design](../../../cascade/watchdog/DESIGN.md), and the transition writer, worker coordinator, retained observer and launcher entry points. At the Task 004 review, the Workspace design stated that the journal and compatible worker-only drain/replay existed while full-pair exec and authorized recovery were pending. Source symbol checks and `git diff --check` passed. No C4 view or source-contract change is needed for this prose correction: the existing Code view already names the worker coordinator and observer, and the context, container, component and queue/Watchdog boundaries did not change. The default observer subprocess, supported production caller, full-pair flow and final navigation/render checks remain open for Tasks 005–006.

Task 005 integration review: merged commit `1a4c599b` connects the bounded local `cascade upgrade activate`, `resume` and `recover` control actions to the lock-holding launcher. `activate_launcher_transition` dispatches the fresh compatibility decision to the worker-only coordinator or `activate_full_pair`; the full-pair path drains the old group, charges a persisted start, execs the launcher in place, validates inherited lock/listener/observer descriptors and requires the retained observer before the worker acknowledgement. The Workspace design and integrated Workspace commands Code view identify those source entry points. The task includes a real-process full-pair test and focused control/replay tests; its test suite is not a substitute for Task 006's complete lifecycle matrix. I reviewed `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, the root `cascade/DESIGN.md`, and the model/views/source contract against the merged source. The root context/container and Watchdog postcheck boundaries have no changed implementation in Task 005; Workspace lifecycle and Code declarations do. Task 006 reconciled final Workspace design links, normal/failure/resume behavior and package evidence, and ran bounded render and browser navigation checks. A final revision-pinned architecture publication identifier is still required. No package installation or deployment occurred in this integration review.

## Decision log

- `dec_001` · 2026-11-29 · Feature Architect · **Transition ownership and replay**
  Chose Use one launcher-owned, fsynced transition record with ordered receipts and a persisted three-start budget..
  Rationale: The existing supervisor lock provides the serialization boundary; write/readback before side effects and live-fact replay prevent status or process IDs from becoming authority.
  Honors: Existing SupervisorLock, status projection, durable queue/checkpoint/action stores and no-second-supervisor constraint..

- `dec_002` · 2026-11-29 · Feature Architect · **Full-pair handoff**
  Chose Use a gated candidate launcher that inherits the existing lock and listener while the old launcher remains the transition owner and independent verifier until an exact admission grant..
  Rationale: This retains same-port exclusion, allows the old trusted process to verify new loaded code, and makes premature candidate admission fail closed.
  Honors: Protocol compatibility, graceful drain, one active lifecycle owner, and PID-preserving exec uncertainty..

- `dec_003` · 2026-11-29 · Feature Architect · **Deployment and recovery authority**
  Chose Require current external signed evidence for each candidate and a separate explicit receipt naming recovery to the retained exact working recipe..
  Rationale: A saved recipe or clean Git checkout does not authorize installed package bytes or rollback; the same authority boundary must prove both.
  Honors: External installation authority, editable and package candidates, no installation or source reset..

- `dec_004` · 2026-11-29 · Feature Lead · **Full-pair exec and observer gate**
  Chose Supersede dec_002: use in-place launcher exec only after old worker-group exit, adopting the same open flock and listener with a fresh exec challenge; a retained pinned observer independently verifies both live processes before admission..
  Rationale: The epic contract requires one launcher process and exact descriptor continuity. PID/start identities survive exec, and a candidate process cannot independently attest itself. A separate observer without listener, journal or admission authority closes that proof gap.
  Honors: Approved epic in-place exec, one transition writer, closed worker gate, finite persisted retry budget and external deployment authority..

- `dec_005` · 2026-11-29 · Feature Lead · **Worker-only observer generation proof**
  Chose For a retained launcher during worker-only reload, bind its prior measured boot offer and fresh observer nonce to a current host inspection; require a new worker spawn generation. Require a live exec challenge for the successor launcher only on full-pair replacement..
  Rationale: The worker-only path does not exec the launcher, so its live argv cannot gain a new exec marker. Full-pair PID/start identities survive exec and still need the stronger challenge.
  Honors: One launcher owner, independent live pair verification, closed worker admission, exact persisted transition and full-pair exec generation proof..

## Closeout

Completed child work: `task_055_002_001` through `task_055_002_006`; all six are merged and the integration worktree is clean.

Final source review covered `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/DESIGN.md`, the architecture model/views/source contract, and the merged launcher, journal, observer, authority, worker and full-pair entry points. Workspace's source-linked design describes the same open flock/listener handoff, boot-pinned observer, admission gate and explicit stage replay as the code. Watchdog's design now states its existing independent incident/product postcheck boundary as current behavior; it does not claim a dedicated activation postcheck Function. The context and container views retain the same actors, launcher/worker and stores. CLI/supervisor components retain Workspace lifecycle ownership. `cascade-workspace-commands-code` was updated for actual activation symbols and declaration kinds; `cascade-workspace-code` queue/checkpoint mapping is unchanged because those consumers and their ownership did not change. `cascade-watchdog-code` is unchanged because no Watchdog postcheck symbol or caller was added. No accepted snapshot was rewritten.

The merged Task 006 supervised validation reported 61 passing checks in 151.53 seconds. Separate focused checks reported 11 passing tests. A pinned C4 source/render check passed, and two real browser journeys passed in 162.94 seconds, covering context-to-Code, Level up, deep-link restoration, pinned source and warm reuse. On this integration revision, `tests/workspace/test_c4_source.py` passed 14 checks and `git diff --check` passed. The combined architecture run also reported two obsolete reconstruction baseline/owner assertions; they were not treated as passing evidence. Real-process fixtures cover compatible worker reload, full-pair exec, lock/listener continuity, observer refusal, stage interruption/replay, package activation and closed-to-open admission. They use prepared test environments; no production install, package upgrade, source reset or live deployment occurred.

Publication gap: the available Task 006 handoff has no final architecture-review or diagram-change publication identifier for the merged Feature revision. The model and design evidence is ready for a revision-pinned architecture publication; Feature publication sign-off must use the actual resulting record rather than infer it from a successful render.
