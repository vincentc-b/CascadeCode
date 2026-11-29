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
- feat_055_004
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

### Architect-reviewed implementation gates

These are proposed implementation constraints, not claims about the current runtime. Feature planners must put the applicable rows into Task acceptance criteria before execution; changes to these boundaries require an epic amendment.

| Concern / owner | Required implementation and acceptance evidence |
|---|---|
| Compatibility and admission — feat_055_001 | Persist the launcher's startup protocol and measured import identity before it can observe source changes. Compare candidate launcher requirements against that boot identity, not files reread at mutable HEAD. Define a versioned prepared/admit exchange: a candidate can expose bounded read-only health while all mutating HTTP, startup repair, audit recovery, graph resume and Watchdog admission remain closed. Only the current owner can release the matching request/candidate generation. Unknown legacy launchers require an operator full restart; they cannot negotiate an interface they never loaded. Bound every readiness/control envelope by total bytes and an absolute deadline; sanitize parse errors. |
| Descriptor transfer — feat_055_002 | Prefer in-place launcher exec after the old worker and its process group have terminated within the existing drain/escalation bounds. Preserve the same open flock description and listening socket across exec, adopting rather than reacquiring/rebinding them. Validate descriptor type, lock file identity, socket address and workspace/configuration binding; inherit only the explicit descriptor allowlist and clear inheritance afterward. A worker also holds the lock today, so parent death is not evidence of lock release. Keep an exec-generation challenge distinct from PID/boot/start, which can survive exec. If exec itself fails, the old owner can report refusal/recover under valid authority. If the new launcher exits before it can recover, the durable recipe supports a separately invoked bounded resume; no additional immortal restart daemon is authorized. |
| Independent observation — feat_055_002 | Use a bounded observer process running from a retained, pinned trusted runtime, separate from the candidate launcher/worker, with no listener, admission, queue or lifecycle-writer authority. It compares fresh generation-bound startup reports with host process/executable/import-root observations, the approved launch recipe and boot-measured source closure. The launcher consumes its verdict; the worker never certifies its own parent. A saved verified flag, current disk bytes, candidate self-report or unchanged PID/start tuple alone cannot prove exec. Observer loss, missing retained verifier bytes or an unverifiable import closure leaves completion pending/refused. On restart, invalidate old live observations and perform a fresh check. This is the existing trusted local-code threat boundary, not isolation from a malicious same-user process or holder of the external signing key. |
| Durable ownership — feat_055_002 | The launcher alone writes transition identity/stages/attempt accounting. Worker lifecycle projection must not overwrite the journal when reporting serving/draining. Use a separately versioned section in the existing supervisor-owned state, with a writer-generation fence and bounded schema; preserve it across status writes. Persist intent and attempt consumption before irreversible steps; flush contents, atomically replace and fsync the directory. Invalid or missing required evidence fails closed instead of resetting attempts. Recovery of a half-written stage reconciles real worker/process-group, lock and listener facts before acting. Retain one active transition and a bounded outcome/history; repeated same-ID requests must either rejoin that exact content or reject reuse. |
| Package authority — feat_055_001 schema; feat_055_002 activation | Extend the external authenticated receipt with a discriminated source/package candidate binding. Package evidence must name the exact externally prepared environment, interpreter/launch entry, artifact digest, installed package/import closure and dependency inventory, together with reviewed/integrated lineage and explicit permitted activation/recovery targets. Recompute installed-byte evidence; package version or RECORD metadata alone is insufficient. Keep the existing source-only receipt usable for its existing claims, but it cannot authorize new package activation or rollback. Missing package/rollback evidence is a typed prerequisite. Test prepared package activation only when the exact environment already exists or its preparation has separate current installation authorization; do not disguise copying/extracting packages into an environment as a verification-only check. |
| Completion and visibility — feat_055_002 and feat_055_003 | Separate transport-ready, host-observed, deployment-verified and work-admitted states. Local startup/compatible reload without deployment authority may become host-observed and admitted, but remains deployment-unverified. A verified upgrade releases admission only after independent pair verification and a generation-bound acceptance acknowledgement. Read-only board/health inspection must be possible during this gate without starting repair or graph work. Preserve the admission decision across restart without trusting a stale process receipt. |

The chosen handoff avoids simultaneously active launcher owners. A forked successor that shares admission, an unfenced unlock/relock interval, and rereading mutable source to label an old process are rejected alternatives. The short-lived observer adds verification, not a deployment service. If concrete feature planning cannot establish this trust or descriptor contract, return the specific amendment before implementation.

```mermaid
sequenceDiagram
    actor Operator
    participant Owner as Current launcher owner
    participant Old as Old worker
    participant Observer as Bounded pinned observer
    participant New as Candidate launcher and worker
    Operator->>Owner: exact candidate and idempotent request
    Owner->>Owner: compatibility/authority preflight; persist intent and budget
    Owner->>Old: close admission and drain
    Old-->>Owner: terminated; process group fenced
    Owner->>Observer: pinned recipe and fresh exec-generation challenge
    Owner->>New: exec; retain validated lock/listener; adopt transition
    New-->>Observer: startup closure and prepared process receipts
    Observer->>Observer: independent host/source/authority checks
    Observer-->>New: generation-bound verdict
    alt matching acceptable verdict
        New->>New: persist completion; acknowledge worker admission
    else refusal, timeout or interruption
        New->>New: keep admission closed; consume fixed budget
        New-->>Operator: authorized retained-recipe recovery or exact prerequisite
    end
```

This proposed flow is owned by workspace lifecycle. Watchdog retains incident closure and durable work owners retain their queues/checkpoints; no new graph, task, review or incident ledger is introduced. Feature 1 must establish the candidate contract and worker-only path without claiming full launcher activation. Feature 2 implements this handoff and observer; Feature 3 proves the whole journey and operator projection.

## Cross-module constraints

Build on `cascade/workspace/{launcher,worker,up,source_fingerprint,supervisor_readiness,supervisor_status,runtime_identity,lock}.py`, CLI, existing drain and incident budgets. The owning implementation teams reconcile caller and callee contracts together. The authority, recovery-progress and trunk-convergence contracts already in this checkout are the starting point; delivery IDs are coordination references, not runtime authority. No new dependency on an unread sibling spec is asserted.

Respect split target/tracking ownership: source/environment and process evidence bind the runtime target, while board/queue/checkpoint ownership follows the configured repository roles. Preserve accepted review/integration revisions and installation decision boundaries. A source update cannot authorize a rollback, credential change or installation.

## Core dependencies

The canonical dependency manifest is the software prerequisite authority. Revision 2 declares existing Python 3.12.8, Git 2.34.1, Docker 28.0.0, PyYAML 6.0.3, cursor-sdk 1.0.37, langgraph 1.2.14, langgraph-checkpoint-sqlite 3.1.1, pytest 9.0.3, setuptools 80.9.0 and the repository-pinned Structurizr image digest. Binary/RECORD/image integrity and imports are checked without installation. The executor identity is used only for local development checks, not as inferred production deployment identity. Canonical revision-2 verification completed successfully for all ten entries before child creation; approval and sign-off recheck readiness. No new runtime library is proposed.

## Feature breakdown
- feat_055_004
- feat_055_001
- feat_055_002
- feat_055_003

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

Planning review inspected `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, relevant Watchdog/War Room interfaces and the C4 source/model/views. The current workspace design accurately says coordinated compatibility/rollback is absent; no speculative implementation was inserted into current-state designs. Baseline `validate_c4_workspace` passes with 341 elements, 437 relationships and 25 views. Baseline `python -m pytest -q tests/workspace/test_supervisor_readiness_projection.py tests/workspace/test_runtime_identity.py --tb=short` passes: 12 tests in 75.70s. These checks do not prove the proposed upgrade or browser navigation. Epic Architect reviewed this inventory against the current implementation and established the implementation gates above; final role sign-offs bind the saved plan revision. Feature closeout must record reviewed design paths, exact diff, verification and remaining gaps; remove superseded current-design prose rather than append delivery history.

### Architect review evidence and publication scope

Reviewed `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md` and `cascade/war_room/DESIGN.md`, focusing on lifecycle ownership, parent navigation and postcheck/projection consumers. Workspace design now explicitly documents current descriptor retention, readiness/admission ordering, status-writer/durability limits and worker-only/source-only verification. The other designs remain accurate at their owning boundaries; their requirements are referenced rather than copied. Reviewed current normal startup through `up` → launcher spawn → worker HTTP/readiness → host verification, and launcher-loss failure through inherited lock retention → worker drain/exit. The source contains no coordinated upgrade today.

The planning diff changes the epic proposal and clarifies current-state prose only. No implementation symbol, component, container, external actor or static relationship changes in this revision: the existing `cascade-workspace-commands-code` launcher/worker/drain/authority/verifier nodes still describe the running code. Therefore this planning publication is explicitly `no_diagram_change`; it is not an exemption for the implementation. The inventory above requires the owning features to publish model/contract and Code-view changes when their new interfaces and symbols exist. The proposed sequence is recorded in this work plan, not presented as implemented behavior in DESIGN.md. The unchanged model is pinned by the publication's committed plan references to `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{workspace.dsl,model.dsl,views.dsl,workspace.contract.json}`; no accepted snapshot is rewritten.

Architect reran `validate_c4_workspace`: 341 elements, 437 relationships, 25 views passed. `python -m pytest -q tests/workspace/test_feat_018_003_supervisor_lifetime_integration.py --tb=short` passed: 2 tests in 23.17s, covering launcher SIGKILL with inherited lock retention and second-signal process-group escalation. All 404 local links in the five reviewed designs resolve; `git diff --check` passed. The manager's 12-test baseline remains supporting current-state evidence. No claim is made that proposed activation, packaged deployment, integrated browser navigation or warm-render performance has been tested. Those acceptance gaps belong to the named features; exact Task schemas, time/byte bounds and verifier entry symbols must be reviewed at feature planning, not invented in the current C4 model.

## Open questions

No unresolved epic architecture choice remains. Descriptor/lock handoff, independent observation, package authority and admission ordering are resolved by the implementation gates above. Concrete schema/budget/API choices belong to the named feature plans and must satisfy these gates before Task dispatch; material deviations require an amendment. Child execution remains gated on prerequisite readiness and human plan approval. Production installation/rollback authority is absent and needs its own exact reviewed request.


## Corrective lifecycle work and retained package acceptance

In reply to: cmt_001 on feat_055_003. The human root comment is now delivered as handoff `crh_eaacf044f804209a1d41`. Impact decision `eid_1a2c6e4cc2c0d0fe7f79` and its applied disposition created `feat_055_004` in backlog, depending on `feat_055_001`, `feat_055_002` and `feat_055_003`. The supported lifecycle replied in the original thread as cmt_002 and cmt_003. The earlier missing-handoff prerequisite is satisfied; no further root comment is requested.

The corrective feature owns guarded superseded/unexecuted disposition of the original never-admitted generation-1 request, original-review acceptance and exact merge/first-parent reconciliation, historical approval provenance, pinned architecture acceptance/promotion, independent postcheck, restart/refusal coverage and affected DESIGN/C4 updates. Its plan contains the cross-level diagram inventory, source anchors, Task ownership and required verification. Original repair generation, owner, request and pins remain immutable; no executed or verified repair is fabricated. Implementation requires current-revision Epic Manager/Architect sign-offs and the separate supported human corrective-feature approval; historical approval of Epic plan `6bcbbb27b2e4160f214d16ffd6ef583aa68d1557` does not approve corrective code.

Fresh inspection confirms original PR #291 merged as `ce11e7c514bce8de318dd1c44d3a8ee28e85d26e` from `41c57759e295f9dbc18efe6d3c9df04caca3525f`, actual first parent `8b452657e0a3ec9265401223424c00032a8fc753`. Recovery contract run `46311707690` passed on the source; exact merge check-runs are empty. The canonical repair is still waiting on `stale_target_head`, unadmitted/unexecuted/unverified. Architecture unit `architecture-review-73a0db2a3d956b51184bb2e74c317ca86414ab9a854e94162e38f20be1ba6f4c` is staged without acceptance/promotion; historical evidence reports `reconciliation_receipt_missing`. Corrective work creation does not resolve these gates.

**Package acceptance remains required.** The human explicitly instructed keeping it in scope. The earlier unapproved deferral proposal is no longer pursued. Epic Manager owns obtaining the responsible external installation actor and exact pre-existing environment/root, interpreter/entry, artifact/digest, recomputed installed-byte/import closure and dependency inventory, accepted reviewed/integrated bindings, protected current signed receipt/trust-key references and permitted activation/recovery targets. Successful public prepare/activate/resume with real processes, bounded cleanup and fresh independent launcher/worker proof bound to one transition/exec generation remains necessary. Synthetic/copied-source fixtures, RECORD metadata and a package version are insufficient. No installation, copying, extraction or credential issuance is authorized by dependency readiness.

Design review for this planning turn inspected Feature late-repair, Epic parent-adapter, Watchdog independent postcheck and Boss completion contracts, the relevant implementation entry points and existing native Code view keys; Workspace ownership/retirement contracts remain governing. No implementation, design or model is changed by minting the corrective plan. The plan assigns future interface/state/flow changes to their owners rather than claiming them implemented. Required current-design reconciliation, source-contract/render/navigation verification and remaining acceptance evidence are explicit in feat_055_004 and must be completed against its final diff. Epic closure remains held until corrective and original acceptance gates, including package success, pass.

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

- `dec_003` · 2026-11-29 · Epic Architect · **Launcher handoff, verification and package authority**
  Chose Require in-place exec preserving validated lock/listener descriptors after worker termination, a bounded independent observer from retained pinned code, generation-fenced lifecycle writes and explicit admission acknowledgement. Package activation and recovery require an extended external signed environment binding..
  Rationale: Current worker readiness precedes work admission acceptance, both processes retain the flock, PID/start identity survives exec, and the existing worker/source receipt cannot prove launcher code or a complete package environment. These are explicit implementation gates assigned to the sequential features, not verified current capabilities.
  Honors: All five success criteria; one lifecycle owner; ordinary unverified local startup; no dependency installation or credential creation; finite replay budgets and independent incident postchecks..

- `dec_004` · 2026-11-29 · Epic Manager · **Pending package scope proposal and lifecycle routing**
  Chose Persist Feature 3's concrete package-success deferral proposal for explicit operator review without accepting the deferral. Retain every existing acceptance gate and require a real delivered corrective change-request handoff before impact disposition..
  Rationale: The completed Feature amendment tool refused before creating an amendment, and canonical handoffs are empty. An Epic-owned pending proposal makes the scope choice reviewable while preserving completed Feature provenance. Fresh merge checks remain absent although source Recovery contract passed; lifecycle and architecture reconciliation are still incomplete.
  Honors: Approved package authority and real-process success requirements; no inferred approval, fabricated repair verification, installation, credential issuance or accepted-snapshot changes. Epic Manager owns follow-up work/acceptance-owner assignment if deferral is explicitly approved..

- `dec_005` · 2026-11-29 · Epic Manager · **Completed Feature corrective handoff routing**
  Chose Route the corrective request through a new root comment on completed feat_055_003, which the supported comments router delivers directly to the active Epic. Stop requesting explicit Feature escalation, which requires an active Feature..
  Rationale: Canonical handoffs and Epic comments are empty. Source inspection confirms escalate_feature_comment refuses completed Features, while route_feature_comment supports direct parent delivery. The Epic MCP offers no root-comment creation adapter; a real operator/lifecycle-owner comment is required before impact disposition.
  Honors: Preserve original repair generations and accepted-work provenance; no direct store mutations, fabricated handoff, scope waiver, installation or inferred approval. Package deferral remains a separate pending operator proposal..

- `dec_006` · 2026-11-29 · Epic Manager · **Feature change impact triage**
  Chose eid_1a2c6e4cc2c0d0fe7f79: material request crh_eaacf044f804209a1d41; disposition corrective_feature; affected feat_055_003; accepted siblings feat_055_001, feat_055_002; baseline generation none; impact accepted_work, architecture, sequencing..
  Rationale: In reply to: cmt_001. Create separately reviewed corrective lifecycle work for the never-admitted generation-1 repair feature_repair:feat_055_003:c24a68e14c39f66ead250fe8 and externally merged original PR #291. Preserve immutable request, owner, generation and original pins; allow a distinct superseded/unexecuted disposition only after fenced proof of absent admission/authority/introduction/claim/execution. Reconcile original review acceptance, exact merge/first-parent and required CI, historical approval provenance, staged architecture acceptance/promotion and independent postcheck before Boss closeout/retirement. Require restart/refusal coverage and owning DESIGN/C4 updates. Fresh forge inspection confirms merge ce11e7c514bce8de318dd1c44d3a8ee28e85d26e from 41c57759e295f9dbc18efe6d3c9df04caca3525f, successful source run 46311707690, and zero merge-SHA check runs; source CI is not accepted-merge CI. Package acceptance stays in scope as expressly required by the human; the earlier unapproved deferral proposal is not pursued. No direct ledger edits, fabricated verification, CI bypass, competing original review, installation or credential issuance. Corrective implementation remains gated by revision-bound role sign-offs and the supported human approval boundary.
  Honors: Originating thread cmt_001; handoff crh_eaacf044f804209a1d41..

- `dec_007` · 2026-11-29 · Epic Architect · **Human corrective request and package acceptance**
  Chose In reply to: cmt_001. Proceed with corrective feature feat_055_004 under impact decision eid_1a2c6e4cc2c0d0fe7f79. Retain successful prepared-package activation in Epic acceptance and stop pursuing the unapproved deferral proposal..
  Rationale: The delivered human handoff now enables the supported corrective-feature route and explicitly requires package acceptance. The saved corrective plan preserves original repair provenance while requiring separate external-merge acceptance, architecture promotion, restart/refusal tests and owning DESIGN/C4 updates.
  Honors: Original package-success scope; current authority boundaries; distinct superseded intent and executed repairs; revision-bound corrective approval; no CI bypass, installation, credential issuance or fabricated provenance..

- `dec_008` · 2026-11-29 · Epic Architect · **Corrective plan manager review and validation**
  Chose Sign off the saved corrective plan e4d2cd5483296019ff4274099d75cee0e5c9cb5cab500fcc9fc8991e231ea8f1 for feat_055_004 as Epic Manager; hand off to Epic Architect for independent review and exact-plan sign-off before the supported human approval step..
  Rationale: Read back the saved plan and idempotently reapplied the same disposition: one corrective feature and the same revision returned. Existing handoff/impact/disposition regression tests passed (11 tests in 5.13s); C4 source-contract validation passed using the architecture workspace directory; git diff --check passed. The first validator invocation used the repository root and failed to find workspace.contract.json; corrected invocation passed. Reviewed current Feature/Epic/Watchdog/Boss design contracts and Workspace ownership constraints against the plan; required implementation/design/Code-view changes, restart/refusal coverage and final navigation/render evidence remain assigned to the corrective team, not claimed complete.
  Honors: In reply to: cmt_001. Preserve package acceptance, original action/review provenance and separate source/accepted-merge CI. No lifecycle repair or closure is claimed; no accepted architecture snapshot is modified..

- `dec_009` · 2026-11-29 · Epic Architect · **Corrective architecture plan review and sign-off**
  Chose Reviewed and signed corrective plan e4d2cd5483296019ff4274099d75cee0e5c9cb5cab500fcc9fc8991e231ea8f1 for feat_055_004 through sign_off_corrective_plan. Both required roles now match; human_approved=false. Keep package acceptance in the reviewed scope pending explicit canonical reconciliation of the separate Epic package comment..
  Rationale: Reviewed root/package and Feature/Epic/Watchdog/Boss/Workspace design boundaries, native view keys and source paths. Normal admission binds owner/request/generation; _recheck_action refuses moved target, _observe_repair_review refuses mismatched publication generation, and Boss retains the child blocker. The corrective plan assigns a distinct unexecuted disposition, separate original-review/approval/architecture reconciliation and independent postcheck with restart/refusal coverage, and a context/container/component/Code/behavior inventory to Feature Architect and Task SWE. No source, design or model changes are made in this planning diff; implementation diagrams, render/navigation and acceptance remain Feature 4 work. Routing/disposition/handoff suite: 11 passed in 7.76s. C4 source-contract validation and git diff --check passed. read_comment(cmt_001) resolves to Epic's separate pending-operator-review deferral approval, not the Feature comment; the delivered corrective handoff identifies the Feature thread. Epic Manager must reconcile that distinct comment, follow-up ID/owner and scope through canonical tools without conflating thread identities. Idempotent apply_impact_disposition without title returned a title-required refusal; no duplicate feature was created, and the dedicated sign-off successfully read the existing outcome.
  Honors: Original action ID, generation and pins remain immutable; superseded intent is not executed/verified repair. No source CI substitution for merge CI, accepted snapshot rewrite, installation or credential issuance. New corrective human approval is required by cascade/epic/change_dispositions.py:require_corrective_feature_ready_for_approval and the saved corrective authorization section. This review does not certify operational reconciliation or package success..
## Amendment log

_(none)_
