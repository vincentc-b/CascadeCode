---
id: feat_055_001
title: Version launcher-worker compatibility and preflight exact upgrade candidates
tier: feature
status: completed
parent: epic_055
children:
- task_055_001_001
- task_055_001_002
depends_on: []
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
approved_at: '2026-11-29T07:14:43.655041+00:00'
---
# Version launcher-worker compatibility and preflight exact upgrade candidates

## Parent Epic

epic_055

## Scope

## Intent

Prevent a candidate worker from reaching a launcher that cannot understand its protocol, while preserving ordinary explicitly unverified local startup.

## Scope and acceptance

- Version startup/readiness, health and inherited listener/lock/authority envelopes. Define bounded schemas, supported-version rules and generation compatibility; return sanitized typed prerequisites for unknown, malformed, oversized or unsupported inputs.
- Provide the candidate/admission portion of the supported operator upgrade interface. Bind request ID, exact executable/environment, source or externally prepared package artifact, reviewed/integrated authority where required, workspace/target/tracking roots, host/port and approved configuration.
- Preflight syntax, imports, declared dependencies and protocol in a bounded separate process without installation, binding the serving socket or admitting work. Recheck candidate bytes before activation; dirty or moving evidence refuses.
- Prove positive worker-only compatibility and a closed worker admission gate. Transport readiness, host observation, deployment verification and work admission are distinct states. Ordinary local startup can be admitted after exact host observation while remaining deployment-unverified.
- Reproduce the old-launcher/new-worker readiness mismatch with real local processes and isolated Git roots through supported startup interfaces. Demonstrate the upgraded compatibility gate and ordinary local startup using existing subprocess harnesses.

## Ownership and interfaces

Own CLI candidate preparation and workspace launcher/worker handshake and compatibility assessment. Publish typed prepared-candidate and admission contracts for feat_055_002. Preserve REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001 in cascade/workspace/DESIGN.md. This feature owns the versioned admission request/acknowledgement parser and emitter plus the worker's closed admission gate. The successor owns drain, launcher exec, durable transition replay, independent pair verification and the coordinated transition's admission-release decision. No package installation, credential creation, production upgrade or parallel supervisor is authorized.

The Epic Architect resolved the admission boundary in the pinned parent: compare against the running launcher's boot-measured protocol and import identity; an unknown legacy launcher needs an explicit full restart. Preparation never grants work admission. The current process starts HTTP before readiness and has no acceptance acknowledgement. This feature must introduce a versioned prepared/admit exchange usable by the successor without treating a candidate's self-report or mutable source files as the old launcher's identity. The worker starts closed before HTTP and background lanes can do mutating work and opens only for an acknowledgement from the current launcher owner bound to its exact request, candidate and worker generation.

## Data structures

- `ProtocolOffer` v1: envelope version, startup/readiness/health/descriptor schema versions, supported worker protocol range, required capabilities and boot import/source generation. The launcher captures its own offer and measured import identity before source watching; a candidate offer is produced by the separate preflight process. Compatibility is a positive intersection of all required schema/capability constraints and the pinned launcher generation, never an inference from package version or PID.
- `ReadinessEnvelope` v1: version, request/candidate generation where present, worker process identity, loaded runtime identity and declared protocol. `DescriptorEnvelope` v1 names listener, lock and readiness descriptor numbers, lock token, workspace/configuration binding and authority-manifest reference. Descriptor validity is checked at the receiving process; this schema does not authorize handoff or installation.
- `PreparedCandidate` v1: request ID; discriminated `source` or `package` recipe; canonical executable path and SHA-256; exact source Git revision/clean-tree and source digest or externally prepared package/environment/import-closure/dependency digests; workspace/target/tracking roots; host/port; approved configuration digest; review/integration/authority references when verified deployment is requested; candidate offer; preflight result and timestamp. Paths are resolved and constrained to the intended roots. A source-only existing signed receipt remains valid for its existing claims but cannot authorize package activation or rollback. A package candidate requires the external signed receipt's new discriminated environment binding and exact permitted target; the receipt is verified, never created here.
- `CompatibilityDecision` v1: `worker_only`, `full_launcher_required`, or `refused`, with stable typed prerequisite code, bounded safe message and relevant request/candidate generations. `worker_only` is a prepared classification requiring a supported boot-offer/candidate-offer intersection and unchanged exact candidate evidence; an actual compatible reload needs a new worker process, host observation and exact admission acknowledgement. A protocol-changing candidate yields `full_launcher_required`; an unknown old launcher yields `legacy_launcher_restart_required`. Neither decision asserts deployment verification.
- `AdmissionRequest`/`AdmissionAck` v1: the prepared worker reports request ID, candidate identity digest, worker generation and process identity to the current launcher owner through its inherited control channel. The owner emits a bounded acknowledgement carrying those same fields, its boot-measured launcher generation, protocol version, explicit `admitted` or typed `refused` result and an absolute expiry. The worker accepts one positive acknowledgement only for its current generation after host observation; malformed, stale, replayed, mismatched, expired, missing or negative acknowledgement leaves the gate closed. A prior generation's acknowledgement cannot open a replacement worker. The owner emits a local-startup acknowledgement only after host observation and labels deployment verification separately. The coordinated transition owner in feat_055_002 supplies its independent pair-verification verdict before its release decision.

Wire input ceilings: readiness and inherited/control JSON are at most 64 KiB total per envelope, prepared recipe at most 256 KiB, and diagnostic text at most 8 KiB. The existing 300-second overall startup deadline becomes an absolute read deadline even for slow partial input; candidate preflight has a 30-second wall deadline and bounded captured output. Parsing must reject duplicate/unknown critical fields, invalid UTF-8, excessive depth and unsupported versions with a typed, sanitized prerequisite; no raw payload, secret, path token or unbounded parser exception reaches health. The acknowledgement wait has an absolute deadline within the startup budget. Timeout and EOF refuse admission without retrying the same deterministic incompatibility. These bounds are ceilings, not a claim that all permitted candidates are safe to activate.

## API contracts

- `cascade upgrade prepare --root ROOT --request-id ID --recipe FILE` is the operator-facing preparation command. It reads a bounded versioned recipe, returns a bounded machine-readable prepared result or typed prerequisite, and does not bind the serving port, drain, install, mutate Git or admit work. `cascade upgrade apply` and live owner serialization belong to feat_055_002. A missing or stale live launcher offer leaves worker-only compatibility unproven.
- A stdlib-only compatibility parser/encoder is shared by the launcher and candidate subprocess. `launcher._spawn_worker` passes a versioned descriptor envelope; `worker.parse_launcher_handshake` verifies it and `worker._write_readiness` emits a bounded versioned receipt. `launcher._wait_readiness` reads at most the ceiling by the absolute deadline and returns a typed result. The launcher emits the exact admission acknowledgement after host observation and, for coordinated upgrades, only on the successor owner's release decision. The worker parses it on the inherited control channel and keeps the gate closed on timeout/refusal/mismatch. Ordinary local plain readiness may continue only on the explicitly supported local compatibility path; it remains deployment-unverified and requires the same exact host-observed admission acknowledgement before work. A structured legacy receipt cannot silently become verified authority.
- Candidate preflight runs a separate pinned executable with no inherited listener/lock, no worker or graph startup and no installation. It parses Python syntax, imports the specified entry points, checks declared dependencies against the exact prepared environment, and emits the protocol offer. It returns a bounded result to the caller. Source candidates must be clean exact Git checkouts; package candidates must already exist and match their external signed environment evidence. A second exact-byte/config/authority check immediately before activation is an explicit callable contract for feat_055_002. Refusal leaves the serving pair untouched.
- The worker gate covers mutating HTTP, startup repair, audit recovery, graph resume and Watchdog dispatch. Bounded read-only health and board inspection remain available while closed. Admission state is process-local, starts closed on every worker generation and cannot be restored from a health or status file. Health exposes separate bounded transport-ready, host-observed, deployment-verified and work-admitted fields plus a typed next prerequisite. This feature establishes the producer contract; feat_055_003 owns full War Room presentation.

## Logic flow

```mermaid
flowchart TD
  Operator[Operator prepares exact candidate] --> Parse[Bounded recipe and authority validation]
  Parse -->|invalid| Refuse[Typed prerequisite; serving pair unchanged]
  Parse --> Preflight[Separate process: syntax, imports, dependencies, protocol]
  Preflight -->|fail or timeout| Refuse
  Preflight --> Pin[Bind exact bytes, roots, executable and configuration]
  Pin --> Compare{Boot-measured launcher offer available?}
  Compare -->|unknown legacy| Restart[Full launcher restart prerequisite]
  Compare -->|supported intersection| WorkerOnly[Prepared worker-only decision]
  Compare -->|protocol change| FullPair[Prepared full-launcher decision]
  WorkerOnly --> Recheck[Activation owner rechecks exact evidence]
  FullPair --> Recheck
  Recheck -->|moved or dirty| Refuse
  Recheck --> Successor[feat_055_002 owns drain, activation and release decision]
```

## Task breakdown
- task_055_001_002
- task_055_001_001

1. Version launcher/worker wire envelopes and positive compatibility. Implement bounded parsing, boot-measured launcher offer, explicit local-unverified path and typed health/prerequisite projection. Focused parser and process tests prove deterministic refusal and a prepared worker-only classification. Reconcile workspace design and native Code model/contract for actual symbols.
2. Implement exact candidate preparation, external source/package authority schema, separate bounded preflight and activation recheck contract. Add the supported CLI prepare command and exact admission request/acknowledgement parser and emitter. Implement a process-local worker gate closed before mutating HTTP, startup repair, audit recovery, graph resume and Watchdog; keep bounded read-only health/board access. Accept only the current owner's request/candidate/worker-generation acknowledgement after host observation; timeout, refusal, stale/replayed or mismatched acknowledgements stay closed. Ordinary local startup may be admitted while deployment-unverified. Use real-process isolated-Git mismatch/local/compatible cases. Distinguish a prepared `worker_only` classification from an actual compatible worker reload: prove a new process is host-observed and admitted by the exact acknowledgement, and prove refusal/timeout keeps all mutating lanes closed. Reconcile the CLI/workspace design interfaces and Code model/contract against the final diff; run final architecture navigation and link checks.

Task 2 depends on Task 1. Each task must update its affected current-state design/model when implementation lands, validate the source contract and bounded pinned local render, trace one normal and one refusal path, and record reviewed design paths and evidence in its work closeout. Task 2 owns the integrated acknowledgement and gate relationships in `cascade-workspace-commands-code`. The second task additionally verifies full context → container → component → Code navigation, Level up, deep-link restoration, representative pinned-source opening and warm artifact reuse. Keep design prose free of delivery history and preserve revision-pinned publication.

## Diagram-impact inventory

| Level / view keys | Owner and impact | Verification |
|---|---|---|
| `cascade-landscape`, `cascade-context` | Review external operator, installation-authority and repository boundaries in root/package/workspace designs. No new external actor is planned; update only if the implementation changes that boundary. | Compare final diff and actual context navigation; record a concrete unchanged reason if applicable. |
| `cascade-containers` | Review CLI, supervisor and repository persistence relationships. Protocol/preflight remain existing runtime processes; no new deployed container is planned. | Trace candidate preparation and startup through current containers; update any changed communication/persistence edge. |
| `cascade-cli-components`, `cascade-supervisor-components` | Workspace design owns workspace command and supervisor interfaces. Add CLI preparation/compatibility responsibility, launcher acknowledgement emission, worker gate and changed collaboration relationships as implemented. | Check both sides of CLI-to-launcher and launcher-to-worker interfaces; navigate from context to each component. |
| `cascade-workspace-commands-code` | Update model.dsl, views.dsl and workspace.contract.json together for real CLI, launcher, worker, acknowledgement parser/emitter, admission gate, preflight and runtime-identity symbols and relationships. Preserve `cascade.codeComponent`, semantic IDs, declaration kinds and `cascade.parent/sourcePath/sourceSymbol`. | Validate source contract, bounded pinned render, Code navigation, Level up/deep link and pinned source opening. Reject stale renamed/deleted symbols. |
| Behavior in `cascade/workspace/DESIGN.md` | Show candidate/preflight, prepared worker-only classification versus actual reload, acknowledgement, closed admission paths, legacy refusal and local-unverified admission, including inputs, outputs, process-local state, failure/restart gates and the future coordinated activation boundary. Reconcile `cascade/DESIGN.md` parent interface. | Follow normal/refusal source traces and resolve links; retain REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001 without duplicating ownership. |

## Dependencies and gates

Use the Epic's canonical software manifest, currently ready; do not install dependencies. Epic Architect's pinned implementation gates govern boot identity, prepared/admit exchange, package evidence and admission. Feature Architect reviews the concrete schema and task criteria before implementation plan sign-off. Changes to Epic boundaries require an amendment. The successor owns coordinated activation, independent pair-verification release decisions and replay; this feature owns acknowledgement transport and the closed worker gate.

## Risks & upward questions

The live launcher cannot be taught a new protocol by changing on-disk code. Admission acknowledgement is a process-local capability for the exact worker generation; an old status record or a prior acknowledgement cannot reopen work after restart. Unknown legacy boot identity must return a full-launcher restart prerequisite. Package candidates can be prepared only against an already present exact environment and authenticated external receipt; no local prepared package implies deployment authority. A candidate prepared before launcher or configuration movement must fail activation recheck. Process reproduction may need a deliberately older fixture, but must use real local processes and supported startup interfaces rather than a mocked readiness success.

Planning review inspected `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/cli.py`, `cascade/workspace/{up,launcher,worker,update_preflight,runtime_identity,supervisor_status,supervisor_readiness}.py`, the C4 model/views/contract and the subprocess harness. Current workspace design accurately describes the existing plain/structured readiness behavior, pre-ready retry loop, and lack of coordinated compatibility admission. I reviewed the admission change against the worker HTTP, startup, graph and Watchdog entry points; Task 2 must name and enforce each closed path and reconcile the design/model once code exists. No DESIGN.md edit is needed for this proposal: proposed behavior is recorded here until source exists. The baseline view keys and code owner are identified above; implementation tasks own changed model and design. No render or browser navigation is claimed by this planning inspection.

## Decision log

None yet.

- `dec_001` · 2026-11-29 · Feature Architect · **Compatibility and candidate contract**
  Chose Use a versioned, bounded prepared-candidate and wire contract. Compare candidates to the launcher's boot-measured protocol/import identity; require an exact recheck at activation. A legacy unknown launcher yields an explicit full-restart prerequisite. Ordinary local startup stays unverified..
  Rationale: The existing launcher reads an unbounded readiness line and may continue running old code while spawning a new worker. Preparation alone cannot authorize work admission or assert deployment authority.
  Honors: Feature acceptance, Epic Architect's pinned admission and package authority gates, REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001..

- `dec_002` · 2026-11-29 · Feature Lead · **Admission acknowledgement and worker gate**
  Chose Task 2 owns the bounded admission request/acknowledgement parser and emitter and the process-local worker gate. An acknowledgement binds the current owner, request, exact candidate and worker generation; only a positive current-generation acknowledgement after host observation opens work. Task 2 proves this with real processes. Feature 2 owns the coordinated transition's independent pair-verification verdict and release decision..
  Rationale: The existing readiness receipt precedes background work and does not gate mutating HTTP or recovery lanes. Task 1 is already active and its protocol compatibility contract can be consumed by Task 2 without changing the live execution contract. A prepared worker_only result alone cannot prove an admitted reload.
  Honors: Epic 055 architect-reviewed admission gates, feature acceptance, REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001..

## Closeout

Completed child work: `task_055_001_001` (Version launcher-worker envelopes and prove positive compatibility), `task_055_001_002` (Prepare exact upgrade candidates and prove real-process gate).
