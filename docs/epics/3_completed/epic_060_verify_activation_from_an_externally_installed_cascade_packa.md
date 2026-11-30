---
id: epic_060
title: Verify activation from an externally installed Cascade package
tier: epic
status: completed
parent: null
children:
- feat_060_001
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-11-30'
updated: '2026-11-30'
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
plan_approved_at: '2026-11-30T03:10:00.342308+00:00'
---
# Verify activation from an externally installed Cascade package

## Intent

Complete Epic 55's deferred installed-package demonstration in an isolated workspace. The Epic 55 Manager owns acceptance and coordinates with the external installation actor and an independent reviewer; Epic 60 records the verification evidence and acceptance handoff. Package acceptance remains **unverified**. Epic 55 remains closed; its deferral and GitHub issue #293 are historical context.

The human handoff identifies an existing installation and assigns implementation of the package journey to the operator. Remaining team work is independent verification, not another package installer, journey implementation or runtime redesign.

### Success criteria

- Independently identify and measure the exact installed environment, wheel, interpreter, entry point, complete resolved dependency inventory and actual runtime import closure. Bind evidence to the accepted review and clean reviewed/integrated revisions.
- Authenticate current externally signed package and recovery authority through protected receipt/key references, permitting the exact activation and retained recovery targets.
- Witness real public prepare, activate and explicit resume on an isolated listener. Independently inspect both live processes against the same transition and fresh exec generations before asserting deployment verification or work admission.
- Retain reproducible commands, exact identities/revisions, bounded outcomes, failure/resume evidence, recovery authority and clean shutdown. An independent reviewer examines the evidence; the Epic 55 Manager records acceptance. Missing evidence remains an explicit gap.

## Macro-architecture

Reuse the existing [Workspace design](../../../cascade/workspace/DESIGN.md#worker-lifecycle-and-runtime-identity), [package interfaces](../../../cascade/DESIGN.md#parent-interfaces) and [root architecture](../../../DESIGN.md). Requirement ownership stays with REQ-WORKSPACE-RUNTIME-001, REQ-WORKSPACE-UPGRADE-001, REQ-WORKSPACE-WORKER-ADMISSION-001 and REQ-WORKSPACE-ACTIVATION-001/002/003. No product or architecture change is planned.

The operator supplies externally installed bytes, protected authority and the real-process journey. Independent verification remeasures those inputs and live facts. Existing interfaces are:
- `runtime_identity.verify_external_package_receipt`: exact environment/artifact/file/closure, signature, clean lineage and permitted target checks.
- `upgrade_candidate.prepare_candidate` / `recheck_prepared_candidate`: bounded preparation and freshness checks; preparation grants no admission.
- `supervisor_transition.SupervisorTransitionWriter` and request/resume/recover entry points: sole lock-owning journal writer, persisted stage/fence and shared finite start budget.
- `worker_activation.activate_worker_only`, `full_pair_activation.activate_full_pair` and `upgrade_observer.observe_runtime_pair`: retained listener/flock, fresh generation-bound independent observation and controlled admission.

Normal flow is receipt validation → exact preflight → persisted transition → live pair inspection → verified persistence → acknowledgement/admission. Refusal before drain preserves the serving pair. Failure after drain leaves admission closed; explicit resume reauthenticates retained evidence, invalidates old observations and preserves consumed starts. Durable queue/checkpoint/review/incident ownership stays unchanged.

### Diagram-impact inventory and ownership

The authoritative [model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl), [views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) and [source contract](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json) remain unchanged. The verification Feature owns final-diff reconciliation and must carry this table into Task acceptance; operator implementation owners own any required source/model changes.

| Level and view keys | Owning design / source | Required result and present verification |
| --- | --- | --- |
| Landscape/context: `cascade-landscape`, `cascade-context` | Root DESIGN.md; operator and Cascade boundaries | Unchanged: independent inspection adds no actor, service or external system. Existing declaration/view references passed source-contract validation. |
| Containers: `cascade-containers` | Root and cascade/DESIGN.md; CLI, supervisor, repository | Unchanged: same host processes and storage; venv inherits host packages and is not an OS/credential sandbox. No new deployment or data boundary. |
| Components: `cascade-cli-components`, `cascade-supervisor-components` | cascade/DESIGN.md and cascade/workspace/DESIGN.md; CLI, launcher, worker, transition writer | Unchanged: the operator exercises the existing owners/interfaces. Source-linked lifecycle table and normal/failure flow were reviewed. |
| Code: `cascade-workspace-commands-code` | cascade/workspace/DESIGN.md; prepare_candidate, verify_external_package_receipt, SupervisorTransitionWriter, resume_supervisor_transition, activate_full_pair, observe_runtime_pair | Unchanged: no implementation symbols/types/relationships are changed by the verification plan. Existing native custom view has component ownership and source path/symbol metadata; source-contract validation passed. |
| Code consumers: `cascade-workspace-code`, `cascade-watchdog-code` | Workspace and Watchdog designs; existing queue/checkpoint and postcheck consumers | Unchanged: evidence review creates no scheduler, recovery ledger or product-postcheck substitute. Verify retained state during the operator journey. |
| Supplementary behavior | Workspace worker-lifecycle and coordinated-activation diagrams | Unchanged: current preparation/refusal/admission and failure/resume diagrams cover the scenarios. Trace them against final source and observed execution; no success evidence is inferred from diagrams. |

Planning review covered root/package/Workspace design boundaries, source-linked entry points, journal persistence, failure/resume and model/navigation references. Local source-contract validation passed. No design, model, source contract or accepted snapshot was edited. Rendering and browser navigation were not rerun for this evidence-only plan, so no new UI or performance claim is made. If the operator's final diff changes architecture, acceptance requires synchronized owning designs/model/contract and native Code views, supported pinned rendering, actual context→container→component→Code/Level up/deep-link/pinned-source navigation, stale-symbol/ownership checks and measured warm artifact reuse. Route gaps to the implementation owner; do not silently expand verification scope or rewrite accepted snapshots.

## Cross-module constraints

The operator owns the package implementation, external authority and process cleanup. The team may verify existing installations without installation approval. Any install/upgrade/preparation needs separate current human authorization for the exact artifact/version/source/environment/scope. This plan and the software manifest grant none.

Before live execution the operator must identify exact isolated workspace/target/tracking roots, loopback port, retained recovery target, protected references and cleanup ownership. No production listener or business work is included. Preflight and observer deadline: 30 seconds each; public control exchange: 30 seconds; drain cap: 300 seconds; whole observed scenario cap: 600 seconds. A timeout records the last stage and stops the scenario; no automatic budget reset or unauthorized recovery. Observe process exit and listener/flock release during cleanup; retain externally owned wheel, venv, receipts and evidence.

Credentials and receipt contents stay out of board records. Source copies, synthetic signatures, versions, RECORD metadata, healthy endpoints, saved status and source-only tests cannot establish package acceptance. Use existing source/refusal coverage and the operator journey. A detected runtime defect is routed to its implementation owner with exact evidence.

## Core dependencies

The canonical software dependency manifest is ready at revision 3. Its host check executor is explicitly the human-authorized Linux x86_64 host `ip-172-31-37-14`; its recipe invokes and asserts the distinct exact venv interpreter and site root. The host executor identity is not substituted for installed-target evidence.

| Material | Exact identity |
| --- | --- |
| Wheel | `/tmp/cascade-epic55-distribution.OtOQh5ND/reviewed-artifacts/cascade-0.0.1-py3-none-any.whl`, Cascade 0.0.1 |
| Wheel SHA-256 | `13fdd9ebf14dc2f59853258e6d80e03872c2af6adc30a002adb5bba7028cc236` |
| Interpreter / site | `/tmp/cascade-epic55-distribution.OtOQh5ND/venv/bin/python`, Python 3.12.8; `venv/lib/python3.12/site-packages` under the same root |
| Entry | `cascade.workspace.worker`; resolved module path is inside the handed-off venv |
| Runtime bytes | 343 Python files; fingerprint `85efa9c0540737f199cec02ddafc92492a9f09f03dbfaf975b06fdabfe931cba`; all wheel Cascade files independently matched |
| Dependencies | 344 visible distribution records, including host and venv Cascade; 42 resolved runtime dependencies plus Cascade; installed file hashes, interpreter and Git 2.34.1 bytes are pinned |
| Evidence | [inventory](../../epic_artifacts/epic_060_dependency_inventory.json), SHA-256 `7aa4da8f40ba9594e1be82f7f1429af574d417321b82376ad3675dadf1e599c6`; [repeatable checker](../../epic_artifacts/epic_060_verify_dependencies.py) |
| Review lineage supplied | PR #303; reviewed `/tmp/cascade-epic55-wheel-fix` at `f0411d5865d5465b06ebee6488c87b7289d5d228`; integrated commit `6c7daf24d045f155671ee97fdcbd2fb4af5e8e71` |

The reviewed checkout is clean and at the supplied revision; local Git confirms ancestry into the supplied integrated commit. Current review acceptance and the exact clean integrated checkout remain to be verified against the protected receipt handoff. Dependency metadata and shipped-file comparison are prerequisite evidence, not a live runtime closure or deployment verdict.

External receipts are a separate acceptance prerequisite and have already been requested. Do not recreate that request as an installation gate or fabricate authority. Rerun the canonical dependency check if the exact material changes; investigate differences before any recapture.

## Feature breakdown

- **feat_060_001 — Independently verify the operator's installed-package journey.** One bounded verification workstream: first audit existing bytes, dependencies, import origins and handoff gaps in a read-only Task; then, after that Task and a concrete protected operator handoff, use one dependent Task to witness the single operator-owned live journey, review authority/lineage and fresh pair evidence, verify cleanup, and deliver the independent review matrix to the acceptance owner. The two Tasks separate available audit work from authority-gated live verification; they do not add a second journey or implementation.

The Feature's acceptance includes the full diagram-impact inventory, final design/source reconciliation, protected authority checks, finite bounds, exact live generation/state evidence, independent review and explicit gaps. It may progress on byte/source review while receipt-dependent execution waits. The original wheel/PR #303 and corrected source/PR #304 claims remain distinct until exact corrected source, artifact and executed identities are proven. The reported prepared-stage, pre-drain rehearsal with zero starts does not establish post-drain recovery or preservation of a consumed start budget.
## Open questions

No unresolved scope choice blocks plan review. These concrete external inputs block live acceptance:
- Installation actor/operator: protected current package/deployment receipt and verification-key references; exact permitted activation and retained recovery targets.
- Operator: exact clean integrated checkout and accepted review evidence, isolated roots/listener, executable journey commands, process ownership and cleanup handoff.
- Independent reviewer and Epic 55 Manager: examine the resulting evidence and record the acceptance decision.

Until those gates and the real-process scenarios pass, package acceptance remains unverified. Software readiness does not waive them.

## Decision log

- 2026-11-30 · Human · Brief approved through merge request review.

- `dec_001` · 2026-11-30 · Epic Manager · **Core dependencies**
  Chose Declare and verify the existing Cascade 0.0.1 installation bundle using the authorized host executor and the absolute handed-off venv interpreter; keep external receipts as a separate acceptance prerequisite..
  Rationale: Independent wheel/file measurement and complete resolved dependency inventory are available. Canonical manifest revision 3 is ready. Existing-installation verification needs no installation approval, and software readiness cannot establish signed authority or deployment.
  Honors: Human implementation handoff; dependency declaration phase; exact external installation identity; no installation or fabricated authority..

- `dec_002` · 2026-11-30 · Epic Manager · **Feature breakdown**
  Chose Limit feat_060_001 to independent verification of the operator-owned package journey and acceptance evidence; retain all live-process, recovery, cleanup and design reconciliation criteria..
  Rationale: The operator is implementing the package journey. A second implementation would duplicate work and compromise a clear independent verification boundary. Receipt-dependent work waits for the requested external evidence; byte/source review can proceed.
  Honors: Human scope instruction; original installed-package success criteria; Epic 55 acceptance ownership; design implementation-depth and closeout contract..
## Amendment log

_(none)_

- `amd_001` · 2026-11-30 · **accepted** · feat_060_001 · **Feature breakdown**
  Both planning roles support the two existing verification tasks. Release acceptance still requires protected authority and independent review.

## Closeout outcome

Feature 1 and both verification tasks are complete. The [independent witness review](../../task_artifacts/task_060_001_002_activation_witness_review.md) records that the protected release inputs were unavailable. The rehearsal verified recovery using test authority. Externally signed package activation remains unverified.
