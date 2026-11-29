---
id: epic_055
title: Upgrade launcher and worker atomically with verified runtime readiness
tier: epic
status: active
parent: null
children:
- feat_055_001
- feat_055_002
- feat_055_003
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-11-25'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6-astra
  epic_architect: gpt-6-astra
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  epic_manager: high
  epic_architect: high
  feature_lead: high
  feature_architect: high
  swe: medium
---
# Upgrade launcher and worker atomically with verified runtime readiness

## Intent

Make Cascade's own software update a coordinated, observable supervisor lifecycle transition. Epic 048 added reviewed installed/loaded runtime identity and changed the worker readiness handshake from a plain readiness signal to a structured receipt. The existing long-running launcher continued running its old code after main changed, spawned the new worker repeatedly, rejected the new readiness message, and exhausted five startup attempts. The War Room returned HTTP 503 even though the merged board and source checkout were healthy. The operator had to gracefully restart the entire launcher, not just the worker, after synchronization; health and board recovered. Preserve the independent runtime identity and signed deployment authority contracts from Epic 048 while making protocol-changing upgrades and ordinary source updates coherent, bounded and independently verified instead of requiring manual detection/restart.

### Success criteria

1. Define an explicit versioned compatibility contract for launcher/worker startup, health/readiness and any inherited sockets/authority manifest. Before activating new worker code, verify that the live launcher and candidate worker share a supported protocol and compatible runtime generation. An unknown or unsupported version produces a concise typed prerequisite instead of repeated parsing errors or false ready. Retain support for ordinary unverified local startup distinct from independently verified authorized recovery.
2. Provide an authorized, coordinated launcher-and-worker upgrade path for editable source and installed package updates. Bind the intended reviewed/integrated artifact and exact installed source/environment to the transition, preflight syntax/imports/dependencies and protocol compatibility, stop admitting work, gracefully drain active owners within the existing bounds, and reload both components when required. Preserve the workspace root, listen address/port, approved configuration, durable queue/checkpoints/claims, review and incident state. A worker-only update is allowed only when compatibility is positively established. Do not assert loaded provenance from mutable HEAD or a new PID alone.
3. Use durable lifecycle receipts for candidate preparation, drain, activation, readiness and independently verified completion, with replay-safe restart and one owner. Retain the last known working compatible runtime/launch recipe where an authorized reversible upgrade permits it. If preflight or readiness fails, stop bounded retries on unchanged evidence, keep/recover the last known healthy serving generation when safe, or expose an exact authority/rollback prerequisite. Never automatically install or roll back unreviewed code, silently change credentials/source trees or bypass an independent installation gate.
4. Keep health and War Room state truthful throughout update: report current versus candidate launcher and worker versions/revisions, compatibility, PID/start, capability generation, drain/activation stage, expected temporary outage and next safe step. A readiness receipt must remain bound to the actual live process, trusted source and runtime authority when required, using Epic 048's independent inspection; old-generation receipts, mixed source, wrong roots, unknown or stale manifests stay unverified. Do not expose secrets or raw large receipt payloads in errors. API/UI reads must be nonmutating and bounded.
5. Acceptance: reproduce the observed old-launcher/new-worker readiness mismatch with real local launcher and worker processes and isolated Git checkouts, using actual supported startup/upgrade interfaces. Demonstrate a compatible worker-only reload and a protocol-changing coordinated upgrade, graceful drain and replay, independent exact runtime postcheck, and recovery from failed candidate startup within a finite retry budget. Test restart interruption, concurrent upgrade requests, stale/invalid authority receipts, dirty source, same-port ownership, failed import/readiness, unsupported protocol, missing rollback authority, split target/tracking roots and ordinary local startup. Verify no lost or duplicated Task/review/incident ownership, no unintended product changes, consistent health/board after success and no repeated unchanged restart loop. Test actual process termination and readiness, not mocked successful returns.

## Macro-architecture

### Scope and governing contracts

An atomic upgrade is one serialized, durable transition to a compatible launcher/worker pair. It permits a bounded, explicitly reported outage; it does not promise zero downtime. Keep the existing supervisor, lock, listener, graph queues/checkpoints, action claims, incident budgets and installation authority. No second daemon, deployment service, credentials issuer, task scheduler, recovery ledger, automatic package installer or source-tree reset is in scope.

Preserve [REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001](../../../cascade/workspace/DESIGN.md#worker-lifecycle-and-runtime-identity), [workspace repository ownership](../../../cascade/workspace/DESIGN.md), and [Watchdog incident verification](../../../cascade/watchdog/DESIGN.md). Ordinary local startup and ordinary compatible source reload remain available without deployment authority and explicitly unverified. A signed authority receipt is required for a transition claiming verified deployment; a healthy endpoint, mutable HEAD, compatibility declaration or new PID cannot supply it.

The execution/test target is the declared Linux x86_64 development host, with isolated Git repositories and loopback ports. No production installation environment or live deployment is authorized by this plan. Package activation consumes an externally prepared, separately authorized candidate environment; it does not install packages. Any implementation/test step needing installation must first declare its exact artifact, environment and scope and obtain the separate current human authorization.

### Interfaces and ownership

| Boundary | Existing entry points and responsibility | Required contract |
|---|---|---|
| Operator admission | `cascade.cli.main`, `workspace.up.up`, `runtime_identity.create_runtime_authority` | A supported explicit upgrade interface admits a pinned candidate launch recipe and request identity. Validate workspace/target/tracking roots, host/port, approved configuration, executable, source/package artifact digest, reviewed/integrated lineage and authority before drain. Dirty or moving candidate evidence is a typed prerequisite. |
| Compatibility | `launcher._spawn_worker`, `launcher._wait_readiness`, `worker.parse_launcher_handshake`, `worker._write_readiness` | Version startup/readiness, health projection and inherited-descriptor/authority envelopes. Declare supported versions and runtime-generation compatibility independently of package version. Bound input bytes and parse time. Unknown, oversized or incompatible input fails once with a sanitized typed prerequisite. Plain local readiness never becomes verified authority. |
| Lifecycle owner | `launcher.run_launcher_loop`, `SupervisorLock`, `worker.drain_and_shutdown` | The existing launcher is the only upgrade owner. Serialize identical/concurrent requests and fence replay using request/candidate generation and process-start identity. Positive compatibility permits worker-only reload; otherwise replace launcher and worker through a validated handoff/re-exec under the existing lock/listener ownership. No competing listener or worker may admit work. |
| Durable state | `supervisor_status.read_supervisor_status/write_supervisor_status`, existing runtime and incident evidence | Extend the existing supervisor-owned lifecycle record with versioned transition identity, immutable candidate/last-working recipes, stage receipts, finite attempt budget, process observations and next prerequisite. Publish atomically and reconcile incomplete writes against live process facts. This is lifecycle evidence, not a second work/recovery ledger. Keep large evidence out of health responses. |
| Verification | `runtime_identity.verify_loaded_runtime_identity/verify_current_loaded_runtime_identity`, `watchdog.incident_postcheck` | Independently verify the actual live launcher and worker, including boot/start, executable, source/module bytes, roots, authority and capability generation. A new compatible launcher must be observed rather than trusted to self-certify. Completion remains separate from readiness and from incident/product postchecks. |
| Operator projection | `supervisor_readiness.project_supervisor_health`, degraded responder, `WarRoomRequestHandler.do_GET`, `war_room.js:supervisorBannerText` | One bounded, nonmutating projection shows current/candidate identities, compatibility, drain/activation stage, outage, retry budget and next action. Do not expose credentials, raw manifests or unbounded stderr. Rendering never performs upgrade, installation, Git mutation or repair. |

### Transition and recovery

1. Prepare: under the current owner, record the request and exact candidate identity; preflight candidate syntax/imports/dependencies in a separate bounded process and negotiate compatibility without binding the serving port or starting work. Recheck immutable inputs immediately before activation.
2. Drain: record the transition before closing admission; reuse the configured drain window and handler/agent cancellation bounds. Preserve durable queue cursors, graph checkpoints, review claims and incident reservations. No new owner starts until the old owner is drained or fenced.
3. Activate: record the intended recipe and permitted recovery before replacement. Use worker-only reload only on positive protocol/generation compatibility. Otherwise hand off/re-exec the launcher and worker with validated listener/lock descriptors and exact root/configuration/authority context. Re-exec can retain a PID, so PID change is not a success criterion.
4. Observe: candidate readiness is a fresh generation-bound process receipt. Independent process/source inspection verifies both components and the exact installed environment. Publish completion only after these checks and consistent health/board observation; then reopen admission.
5. Recover: preflight failure leaves the serving pair untouched. Activation/readiness failure consumes a persisted finite budget keyed to unchanged candidate evidence. Reactivate the retained working recipe only if the retained bytes still match and current authority explicitly permits that recovery. Missing rollback authority or unrecoverable ownership exposes a typed operator prerequisite. Never rewrite source, install code, silently relax verification or reset the budget merely because a process restarted.
6. Replay: on interruption at every stage, acquire the same owner lock, inspect live process/listener ownership, reopen the durable transition and resume only the missing step. Duplicate request IDs return the existing transition; conflicting candidates wait/refuse with the owner and generation. Corrupt/unknown receipts fail closed. An older launcher lacking this protocol requires an explicit full-launcher restart prerequisite; no software can retroactively teach that process a new handshake.

Feature planning must make the concrete descriptor handoff, persisted schema, byte/time/attempt bounds and independent launcher inspection mechanism reviewable before implementation. Failure to prove these within existing authority boundaries requires an epic amendment, not a permissive fallback.

## Cross-module constraints

Build on `cascade/workspace/{launcher,worker,up,source_fingerprint,supervisor_readiness,supervisor_status,runtime_identity,lock}.py`, CLI, existing drain and incident budgets. The owning implementation teams reconcile caller and callee contracts together. The authority, recovery-progress and trunk-convergence contracts already in this checkout are the starting point; delivery IDs are coordination references, not runtime authority. No new dependency on an unread sibling spec is asserted.

Respect split target/tracking ownership: source/environment and process evidence bind the runtime target, while board/queue/checkpoint ownership follows the configured repository roles. Preserve accepted review/integration revisions and installation decision boundaries. A source update cannot authorize a rollback, credential change or installation.

## Core dependencies

The canonical dependency manifest is the software prerequisite authority. Revision 2 declares existing Python 3.12.8, Git 2.34.1, Docker 28.0.0, PyYAML 6.0.3, cursor-sdk 1.0.37, langgraph 1.2.14, langgraph-checkpoint-sqlite 3.1.1, pytest 9.0.3, setuptools 80.9.0 and the repository-pinned Structurizr image digest. Binary/RECORD/image integrity and imports are checked without installation. The executor identity is used only for local development checks, not as inferred production deployment identity. Canonical revision-2 verification completed successfully for all ten entries before child creation; approval and sign-off recheck readiness. No new runtime library is proposed.

## Feature breakdown
- feat_055_003
- feat_055_002
- feat_055_001

The following features are created in strict dependency order; canonical software prerequisites are satisfied. Each feature must include the relevant design/model reconciliation in its Task acceptance criteria; do not defer all documentation or regression tests to the last feature.

| Slice | Ownership and acceptance | Dependency |
|---|---|---|
| feat_055_001 — Compatibility and candidate admission | Versioned bounded wire/health/descriptor contracts; immutable candidate recipe and syntax/import/dependency/protocol preflight; typed incompatibility; preserve ordinary local unverified startup. Establish a real-process reproduction of the old-launcher/new-worker mismatch and positive worker-only compatibility case. Own workspace lifecycle interfaces and CLI entry contract. | None |
| feat_055_002 — Coordinated activation, durable replay and authorized recovery | One owner, stage receipts and fixed retry budget; bounded drain; launcher/worker replacement preserving listener, lock, configuration and durable work ownership; exact independent launcher/worker verification; last-working recipe and authority-gated recovery. Cover editable sources and externally prepared installed-package environments. Own lifecycle persistence and watchdog postcheck integration. | feat_055_001 |
| feat_055_003 — Truthful upgrade visibility and integrated process acceptance | Bounded read-only health/degraded/War Room display and operator instructions; comprehensive public-interface process journeys and ownership reconciliation; final code/design/C4 navigation and revision-pinned review evidence. Own UI/API projection and integrated acceptance, retaining preceding features' focused tests. | feat_055_002 |

### Acceptance and economical verification

Use existing subprocess helpers in `tests/harness/cascade_up_subprocess.py` and runtime fixtures in `tests/workspace/test_runtime_identity.py`. Fake provider/forge transport is allowed; mocked successful process start, stop, drain or readiness is not evidence.

- Demonstrate with isolated Git roots and actual CLI/startup interfaces: old/new readiness mismatch; compatible worker-only reload; protocol-changing full-pair upgrade; ordinary local startup; editable and externally prepared package candidate activation.
- Interrupt preparation, drain, activation and readiness; replay with concurrent same/different requests. Observe real process termination, process-start identities, descriptor ownership and same-port exclusion. Verify the candidate does not admit work before the transition gate.
- Reject dirty/moving source, failed import, failed/oversized readiness, unsupported protocol, stale/invalid/mixed-root authority, old-generation receipt and missing rollback authority. Show bounded unchanged-evidence retries across launcher restarts; recover the old serving pair only when its bytes and authority are still valid.
- Seed pending Task deliveries, graph checkpoints, review/action claims and incidents; compare durable identities/cursors/reservations after success and failure. No lost or duplicated ownership and no unintended product/source changes. Exercise split target/tracking roots.
- Check health and board throughout and after the transition. Reads are bounded and nonmutating; secrets and raw receipts are absent. Independently recheck exact launcher/worker runtime after success.
- Run focused runtime, drain, supervisor-lifetime, readiness projection/War Room and incident-postcheck tests according to changed paths. Retain real-process integration coverage and one integrated matrix; avoid duplicate mock-heavy unit suites. Record commands, finite timeouts, results and failures in work records.

## Diagram-impact inventory and design review

Authoritative architecture remains `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{workspace.dsl,model.dsl,views.dsl,workspace.contract.json}`. Preserve semantic IDs and revision-pinned review/publication. Do not modify accepted snapshots. Existing diagrams describe the current system; planned behavior belongs in this work record until implemented.

| Level / view keys | Owning designs and source anchors | Required work / owner / verification |
|---|---|---|
| Landscape/context: `cascade-landscape`, `cascade-context` | `DESIGN.md`, `cascade/DESIGN.md`; CLI, installation authority and local tooling boundaries | Compatibility team reviews boundaries; no new system/provider is intended. Keep unchanged only if the final diff confirms the same external actors and authority. Architect verifies this reason. |
| Containers: `cascade-containers` | Root/package/workspace designs; `up.up`, `run_launcher_loop`, `run_worker` | Activation team clarifies launcher/worker execution, listener ownership and existing persistence. Do not model modules as new deployed services or imply OS/credential isolation. Trace normal replacement and interrupted handoff. |
| Components: `cascade-cli-components`, `cascade-supervisor-components`, `cascade-war-room-components` | Workspace, Watchdog, War Room designs; lifecycle owner, postcheck, HTTP projection | Respective feature teams reconcile request/admission, transition persistence, independent verifier and projection relationships with implementation. Preserve one authoritative owner per requirement/decision. |
| Integrated Code: `cascade-workspace-commands-code` | `cascade/workspace/DESIGN.md`; CLI, `up`, launcher, worker, status, runtime identity symbols above | Compatibility/activation teams add actual version/preflight/transition/replay/inspection entry points and relationships to model and contract together. Accurate Function/Method/Dataclass kinds and `cascade.parent/sourcePath/sourceSymbol`; no fictional source symbols. |
| Integrated Code: `cascade-watchdog-code`, `cascade-workspace-code` | Watchdog/workspace designs; `incident_postcheck`, queue/checkpoint resume and lock ownership | Activation team updates verification wiring when changed; queue/checkpoint algorithms stay with current owners. Explicitly verify unchanged mappings if only consumed. |
| Integrated Code: `cascade-war-room-http-code`, `cascade-dashboard-code` | `cascade/war_room/DESIGN.md`; `do_GET`, health projection and supervisor banner | Visibility team updates source-linked projection/UI relationships and bounded failure displays. Validate actual source kinds and consumer/producer agreement. |
| Behavior | Workspace state/sequence diagrams, Watchdog postcheck flow, War Room projection flow | Activation/visibility teams document normal, drain, replacement, interrupted replay, authority refusal and permitted recovery. Lifecycle evidence belongs in the existing supervisor boundary. |

Every affected feature's Task criteria must require source-contract validation, supported pinned local rendering, real UI context → container → component → Code navigation, Level up, deep-link restoration and representative pinned-source opening. Cover renamed/deleted symbols and changed ownership, failure/isolation behavior and warm artifact reuse. Preserve render bounds and batch rendering; record measured performance rather than a universal latency promise.

Planning review inspected `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, relevant Watchdog/War Room interfaces and the C4 source/model/views. The current workspace design accurately says coordinated compatibility/rollback is absent; no speculative implementation was inserted into current-state designs. Baseline `validate_c4_workspace` passes with 341 elements, 437 relationships and 25 views. Baseline `python -m pytest -q tests/workspace/test_supervisor_readiness_projection.py tests/workspace/test_runtime_identity.py --tb=short` passes: 12 tests in 75.70s. These checks do not prove the proposed upgrade or browser navigation. Epic Architect review of this inventory, concrete handoff/verification constraints and final plan revision remains required before manager sign-off. Feature closeout must record reviewed design paths, exact diff, verification and remaining gaps; remove superseded current-design prose rather than append delivery history.

## Open questions

- Epic Architect must review the descriptor/lock handoff and independent launcher-verification boundary, confirm design ownership/inventory, and identify any material amendment before plan sign-off.
- The implementation must demonstrate reversible activation for externally prepared package environments without treating the current Git-only authority path as sufficient package evidence. If existing signed authority cannot bind that environment, extend the authenticated evidence contract under the same external authority; do not create credentials or broaden install permission.
- Child execution remains gated on canonical prerequisite readiness and human plan approval. Production installation/rollback authority is intentionally absent; any later deployment needs its own exact reviewed request.


## Decision log

- 2026-11-25 · Human · Brief approved through merge request review.

- `dec_001` · 2026-11-29 · Epic Manager · **Scope and sequencing**
  Chose Deliver feat_055_001 compatibility/preflight, then feat_055_002 coordinated activation/replay/recovery, then feat_055_003 bounded visibility and integrated process acceptance. Atomic means one serialized generation transition with bounded outage, not zero downtime..
  Rationale: Resolve protocol and authority admission before process replacement, keep core lifecycle ownership in the existing supervisor, and verify the integrated journey without duplicating schedulers or ledgers.
  Honors: All five brief success criteria; pragmatic testing and one owner per durable requirement. Each feature carries affected design/C4 Code-view and real-process verification criteria..

- `dec_002` · 2026-11-29 · Epic Manager · **Prerequisites and deployment authority**
  Chose Use verified existing local software from dependency manifest revision 2 for development checks. Consume externally prepared candidates; no installation, credential issuance, source reset or live deployment is authorized. Rollback requires exact retained bytes and explicit current authority..
  Rationale: The observed executor is a known local validation target, not evidence of an intended production deployment. Existing-installation verification needs no approval, while installation and rollback authority remain independent of compatibility/readiness.
  Honors: Dependency declaration before planning, exact runtime identity and signed authority contracts, ordinary unverified local startup, and separate human installation authority..
## Amendment log

_(none)_
