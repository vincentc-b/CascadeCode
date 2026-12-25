---
id: feat_052_003
title: Accepted-selection persistence and runtime handoff
tier: feature
status: completed
parent: epic_052
children:
- task_052_003_001
- task_052_003_002
- task_052_003_003
depends_on:
- feat_052_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: c36b04d973a1935b6ea09a613c4eea3b893a497e
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  feature_lead: codex-auto-review
  feature_architect: codex-auto-review
  swe: gpt-5.6-sol
approved_at: '2026-12-01T02:25:01.065833+00:00'
---
# Accepted-selection persistence and runtime handoff

## Parent Epic

epic_052

## Scope

Implement REQ-MODEL-004/005/006 for transactional persistence before activation side effects and consistent Epic/Feature/Task boot, dispatch, recovery, restart, fingerprints, and child handoff. The accepted selection is the only runtime authority after admission: no boot, dispatch, recovery, retry, restart, or provider turn may reconstruct it from brief preferences or project defaults.

In scope: activation admission, canonical selection serialization/checkpoint state, legacy concrete-field compatibility, Epic → Feature → Task inheritance, provider/model/reasoning/Flex resolution, recovery authorization, idempotent retries, and lifecycle integration tests.

Out of scope: provider discovery/inventory mapping, preference authoring/UI, new provider isolation, dependency installation, and Feature 4's final cross-feature Structurizr publication/navigation review.

## Requirements and invariants

- **REQ-MODEL-004 — atomic activation admission:** validate the confirmed selection and existing document/inventory/config readiness evidence, persist the canonical accepted selection, and authorize activation as one fail-closed transaction. Persistence commits before activation event emission, worktree creation, queue/child handoff, or provider launch. Any stale revision, missing/malformed role mapping, unavailable/capability-incompatible provider/model, unsupported reasoning/Flex, legacy-provider mismatch, or persistence error leaves zero activation side effects.
- **REQ-MODEL-005 — canonical runtime consumption:** Epic, Feature, and Task boot/dispatch/recovery/restart consume the accepted selection and fingerprints from durable state. They preserve one provider for the team, role-keyed concrete model IDs, per-role reasoning, and team-wide `flex_mode`; they do not silently fall back to volatile defaults.
- **REQ-MODEL-006 — descendant and compatibility handoff:** descendants inherit the accepted selection through the existing handoff mechanism. Legacy documents remain readable; concrete legacy fields are admitted only through an explicit compatibility path and unavailable/invalid legacy selections require replacement through the same admission boundary.

## Data structures

The persisted accepted-selection record is versioned and JSON/SQLite serializable. Its owner is the activation admission/checkpoint boundary, not a graph's in-memory state. It contains:

- `provider`: admitted concrete provider ID;
- `models`: complete role-keyed map for the activated team (`epic_manager`, `epic_architect`, `feature_lead`, `feature_architect`, and `swe` where descendant scope requires them);
- `reasoning`: admitted role-keyed reasoning values, preserving absence as provider default;
- `flex_mode`: one team-wide admitted boolean/nullable value, never per-role;
- `document_revision`, `inventory_revision`, and `config_revision`: exact readiness inputs used for admission;
- `selection_fingerprint`: existing canonical fingerprint derived from provider/models/reasoning and reviewed provenance;
- `provenance`: source/evidence mapping from `EffectiveSelectionBatch`, including legacy-compatibility status;
- schema/version and stable activation/selection identity sufficient to replay an already-persisted selection without duplicating lifecycle effects.

Use the existing `EffectiveSelection`, `EffectiveSelectionBatch`, `selection_member_fingerprint`, `selection_fingerprint`, and `admit_work_selection` contracts where they fit. Do not create a second fingerprint algorithm or recovery mutation path. Serde rejects unknown/missing critical fields; malformed role coverage fails closed.

## API contracts

- `cascade/agent/selection_admission.py:admit_work_selection` remains the typed admission boundary. Extend its result/error contract for stale, unavailable, malformed/incomplete, capability-incompatible, unsupported reasoning/Flex, legacy replacement, and persistence failure outcomes.
- `cascade/watchdog/model_resolve.py:resolve_effective_selections`, `selection_member_fingerprint`, and `selection_fingerprint` remain the diagnostic/fingerprint boundary. Runtime adds an explicit canonical-selection path; the preference/default path is admission input only.
- `cascade/watchdog/dispatch.py:activate_epic`, `_activate_epic`, `dispatch_feature`, `_dispatch_feature`, `dispatch_task`, and `_dispatch_task` admit/read back before lifecycle side effects and define replay behavior.
- `cascade/epic/checkpoint.py:begin_activation_run` and the activation/checkpoint persistence owner store/reload accepted state without mixing it with transient LangGraph messages.
- `cascade/epic/boot.py:boot_epic`, `cascade/feature/boot.py:boot_feature`, and `cascade/task/boot.py:boot_task` load canonical state before graph seeding or provider resolution. `seed_epic_role_models`, `seed_feature_role_models`, and `seed_task_role_models` receive only accepted concrete values.
- `cascade/feature/recovery.py:retry_task` and `recover_task`, plus provider recovery paths, may change selection only through existing recovery authorization. Fingerprint drift, missing state, or conflicting descendant selection fails closed and does not launch a provider.
- Child handoff/document serialization copies accepted state/evidence; it does not regenerate it from `WorkMeta.model`, project tables, or brief preferences.

## Logic flow

```mermaid
flowchart TD
  A[Confirmed concrete selection] --> B[admit_work_selection + readiness/fingerprint checks]
  B -->|refused| C[typed refusal; no event/worktree/queue/child/provider]
  B -->|accepted| D[atomic canonical selection persistence]
  D --> E{already persisted?}
  E -->|same identity and evidence| F[replay existing activation state]
  E -->|new identity| G[authorize existing activation transaction]
  G --> H[activation event/worktree/queue]
  H --> I[Epic boot loads canonical selection]
  I --> J[Feature and Task child handoff copies record]
  J --> K[dispatch/recovery/restart reload same record]
  K --> L{fingerprint/readiness current?}
  L -->|no| M[fail closed; recovery authorization required]
  L -->|yes| N[provider turn using accepted role model]
```

If persistence succeeded but an activation event/worktree/handoff is only partially observed, retry rereads the same identity and reconciles existing evidence; it never emits a duplicate event, creates a second worktree, or launches a second provider turn solely because the first response was lost.

## Task breakdown

1. **task_052_003_001 — Persist accepted selection atomically before activation side effects.**

   Ownership: `cascade/agent/selection_admission.py`, `cascade/watchdog/model_resolve.py` serialization/fingerprint helpers, `cascade/epic/checkpoint.py`, `cascade/epic/activation.py`, `cascade/watchdog/dispatch.py`, and existing activation/selection-admission tests.

   Acceptance: canonical versioned record with the fields above; atomic ordering with injected persistence failure and all refusal classes leaving no event/worktree/queue/child/provider; same identity idempotence including partial observation; changed identity/evidence refusal; explicit legacy compatibility/replacement; focused success/refusal/rollback/retry tests; current design/source links for changed symbols and normal/failure architecture impact.

2. **task_052_003_002 — Consume accepted selection across runtime boot, dispatch, recovery, and child handoff.**

   Dependency: task_052_003_001.

   Ownership: `cascade/epic/boot.py`, `cascade/epic/graph.py`, `cascade/feature/boot.py`, `cascade/feature/graph.py`, `cascade/feature/recovery.py`, `cascade/task/boot.py`, `cascade/task/graph.py`, `cascade/task/wiring.py`, `cascade/watchdog/model_resolve.py`, `cascade/watchdog/boot_model.py`, and dispatch/provider handoff consumers.

   Acceptance: Epic/Feature/Task boot resolves only canonical state; role models/reasoning/Flex and evidence survive graph seeding/restart; dispatch/child/retry/recovery preserve it; missing/stale/conflicting state gives typed no-launch diagnostics; recovery uses existing authorization; tests cover normal handoff, restart, dispatch, recovery, drift, missing state, and no-provider launch; designs/source contracts trace normal and failure/resume paths.

3. **task_052_003_003 — Prove legacy, restart, recovery, and end-to-end handoff behavior.**

   Dependency: task_052_003_002.

   Ownership: existing integration suites under `tests/agent`, `tests/epic`, `tests/feature`, `tests/task`, and `tests/watchdog`, plus Feature-owned design reconciliation.

   Acceptance: real lifecycle proof that persistence precedes side effects and reaches Epic/Feature/Task; stale/capability/missing-mapping/legacy/readiness failures cause no launch or duplicate state; restart/recovery reload and reject stale fingerprints; tests reuse existing fixtures and avoid mock-only duplication; reconcile affected designs, source links, verification commands/results, traces, gaps, and required Code-view updates without claiming unrun architecture publication.

## Risks & upward questions

No unresolved product questions. Preserve the Epic contract that one provider serves the activated team, roles may select distinct models, Flex is team-wide, unavailable legacy providers require explicit replacement, and refusal is observable without provider launch.

Feature 4 owns final cross-feature architecture reconciliation/publication and integrated navigation/render verification. These tasks still own accurate current design prose, source-linked implementation coverage, and test evidence for changed symbols.

## Diagram-impact inventory

| Level/view | Owner and required action | Verification/evidence |
|---|---|---|
| Landscape/system context | No boundary change; record that the same Cascade system, human/provider actors, and external boundaries remain; no deployed system is introduced. | Check existing context view against final diff; unchanged result recorded in task 003 closeout. |
| Containers | Existing activation/lifecycle and runtime/provider containers gain a durable accepted-selection data flow; no new OS/deployed container. Tasks 001–003 verify activation, checkpoint, runtime, and dispatch relationships. | Trace persistence-before-side-effects and refusal/no-launch through existing container relationships. |
| Components | Changed components are activation admission/persistence, Epic/Feature/Task boot/graph seeding, watchdog resolution/dispatch, recovery, and child handoff. Tasks 001/002 own source-linked updates; task 003 reconciles sibling interfaces. | Listed symbols, current DESIGN links, normal and failure/resume traces. |
| Integrated Structurizr Code | Existing target `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}` covers Epic, Feature, Task, Watchdog, and Agent. Tasks identify changed/additional `cascade.codeComponent`, `cascade.parent`, `cascade.sourcePath`, `cascade.sourceSymbol`, and declaration-kind metadata. Feature 4 owns final integrated publication/navigation review. | Source-contract validation and representative context → container → component → Code navigation where available; missing pinned artifact remains explicit. |
| Supplementary behavior | Cover normal activation/handoff, stale/capability refusal, restart/resume, recovery drift, legacy replacement, and partial-observation retry/idempotence. | Integration tests and closeout traces with actual commands/results. |

## Decision log

- Three dependency-ordered tasks remain: persistence first, consumers second, integrated proof third; this minimizes duplicated scaffolding while enforcing canonical-before-consumer.
- UI/inventory mapping and preference authoring remain outside this feature; this feature consumes Feature 2's admitted selection and existing readiness evidence.
- Final Structurizr publication/navigation remains with Feature 4; each task still reconciles current design/source links for changed implementation symbols.

- `dec_001` · 2026-12-01 · Feature Lead · **Data structures**
  Chose Make the activation admission/checkpoint boundary the sole owner of a versioned accepted-selection record containing provider, complete role-keyed models, reasoning, team-wide flex_mode, revision evidence, provenance, fingerprint, and replay identity..
  Rationale: Runtime graphs and descendants need one durable source of truth; storing only resolved values in graph state would lose restart/recovery authority and permit default reconstruction.
  Honors: REQ-MODEL-004, REQ-MODEL-005, REQ-MODEL-006.

- `dec_002` · 2026-12-01 · Feature Architect · **API contracts**
  Chose Extend the existing admission/fingerprint/recovery boundaries rather than adding a parallel resolver or recovery mutation path..
  Rationale: admit_work_selection, resolve_effective_selections, selection_fingerprint, and existing recovery authorization already define typed readiness and provenance semantics; reuse keeps refusal and fingerprint behavior consistent.
  Honors: REQ-MODEL-004, REQ-MODEL-005, REQ-MODEL-006.

- `dec_003` · 2026-12-01 · Feature Lead · **Task breakdown**
  Chose Keep three dependency-ordered tasks: atomic persistence, runtime consumers/handoff, then lifecycle proof and design reconciliation..
  Rationale: Consumers cannot be migrated safely before canonical persistence exists, and integration proof is highest signal after both transaction and handoff paths are complete; UI/inventory and final architecture publication remain outside this feature.
  Honors: REQ-MODEL-004, REQ-MODEL-005, REQ-MODEL-006.

## Closeout

Completed child work: `task_052_003_001` (Persist accepted selection atomically before activation side effects), `task_052_003_002` (Consume accepted selection across runtime boot, dispatch, recovery, and child handoff), `task_052_003_003` (Prove legacy, restart, recovery, and end-to-end handoff behavior).
