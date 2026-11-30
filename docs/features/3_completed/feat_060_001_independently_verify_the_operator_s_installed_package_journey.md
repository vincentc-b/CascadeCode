---
id: feat_060_001
title: Independently verify the operator's installed-package journey
tier: feature
status: completed
parent: epic_060
children:
- task_060_001_001
- task_060_001_002
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 289f8eadac69ced9a54cf3cc57eeb36cf305d2e3
created: '2026-11-30'
updated: '2026-11-30'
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
approved_at: '2026-11-30T03:09:59.285520+00:00'
---
# Independently verify the operator's installed-package journey

## Parent Epic

epic_060

## Scope

# Independently verify the operator's installed-package journey

## Scope
The operator owns implementation and execution of the package journey. This feature owns independent evidence collection and review only: reuse existing public prepare/activate/resume interfaces, the supplied external installation and the Epic 60 inventory. Do not duplicate the operator's harness, install dependencies, issue credentials, modify runtime behavior, or reopen Epic 55.

## Requirements and acceptance
1. Recheck the exact wheel, interpreter, installed bytes and resolved dependencies using docs/epic_artifacts/epic_060_verify_dependencies.py with the handed-off venv interpreter. Record differences explicitly; never regenerate the pinned inventory merely to make a check pass. Account for the inherited host packages and duplicate visible Cascade distribution by proving actual import origins.
2. Before any receipt-dependent execution, obtain protected receipt/key references, current signed schema-3 activation and retained recovery targets, accepted PR #303 evidence for the original wheel, clean exact reviewed and integrated checkout paths, and the operator's isolated workspace/listener and cleanup handoff. Treat corrected-source/PR #304 behavior as a separate claim until its exact source, artifact and executed identities are verified. Verify current authority and byte/lineage bindings through the existing verifier; no synthetic receipts or secret contents in evidence. Missing external material blocks this acceptance row, not software declaration.
3. Independently witness the operator's real public prepare, activate and explicit resume runs. Capture exact commands, revisions, request/candidate/authority digests, journal fences/stages/start budgets, both live PID/boot/start identities, fresh exec/observer nonces, interpreter/import roots, runtime closure bytes and admission result. Re-read live facts; health, a saved receipt or the operator's success claim alone is insufficient. Prove the same open listener/flock and closed admission until fresh pair verification.
4. Include a bounded interruption/resume scenario and refusal of stale/mismatched or absent authority before disruptive effects; use the operator's existing journey and source/refusal coverage, not a second implementation. The reported withheld-observer rehearsal stopped at prepared before drain with zero starts; it supports only pre-drain refusal/resume. Obtain separate post-drain and explicit-recovery evidence for consumed-budget and retained-state claims, or mark those gates unknown. Verify current recovery authority, preserved remaining start budget and retained state. Source-only and synthetic package tests cannot satisfy external-package success.
5. Operator owns process cleanup: loopback-only non-production workspace/listener, no business work; predeclare exact roots/port and retained artifacts. Bound preflight/observer to 30 seconds, each public control exchange to 30 seconds, any drain to 300 seconds, and the whole observed scenario to 600 seconds. On timeout stop the scenario, record the stage, and use only the operator's authorized cleanup/recovery path. Check all owned PIDs exit and listener/lock release; preserve externally owned venv, wheel and authority material.
6. Publish a sanitized reproducible matrix distinguishing software-ready, authority-valid, transport-ready, pair-verified, admitted, recovery-verified and cleanup-confirmed. An independent reviewer examines the raw protected evidence and the matrix. Epic 55 Manager retains acceptance ownership; Epic 60 Manager records that decision and remaining gaps. Until then package acceptance stays unverified.

## Task planning and architecture acceptance
Use two Tasks in dependency order: first a read-only installed-bundle and operator-handoff audit, then one bounded live verification Task after the protected handoff is concrete. Keep the final independent review separate from the operator's implementation. Task acceptance must incorporate every requirement above and the Epic 60 all-level diagram-impact inventory. Read DESIGN.md, cascade/DESIGN.md and cascade/workspace/DESIGN.md against the final operator diff. Trace normal receipt→prepare→pair observation→admission and failure→explicit resume→fresh evidence paths. Existing owners are REQ-WORKSPACE-RUNTIME-001, REQ-WORKSPACE-UPGRADE-001 and REQ-WORKSPACE-ACTIVATION-001/002/003.

No product/model/design behavior change is planned. Record concrete unchanged reasons for cascade-landscape/context, cascade-containers, cascade-cli-components/supervisor-components, cascade-workspace-commands-code/workspace-code/watchdog-code and the owning behavioral diagrams. Validate source contract and links. If the operator implementation changes these boundaries, route changes to that implementation owner and require synchronized model/contract/design/source symbols, supported pinned rendering, context→container→component→Code navigation, Level up, deep-link restoration and representative pinned-source inspection, stale-symbol/ownership checks and measured warm artifact reuse before acceptance. Do not silently rewrite snapshots or broaden this feature to implementation repair.

## Prerequisites and delivery
Software manifest revision 3 is ready; inventory SHA-256 is 7aa4da8f40ba9594e1be82f7f1429af574d417321b82376ad3675dadf1e599c6. External receipts and operator execution handoff are pending acceptance inputs. Work can audit existing bytes and source now; dependent live execution waits for those inputs. Deliver evidence and a precise review recommendation, never an unsupported deployment claim.

## Diagram-impact inventory

| Level and view | Current result and Task acceptance |
|---|---|
| System: `cascade-landscape`, `cascade-context` | Evidence collection adds no actor, authority or external-system boundary. Recheck the operator's final diff for a changed boundary. |
| Container: `cascade-containers` | The host launcher/worker, listener and durable stores remain the modeled runtimes and state. The inherited-dependency venv does not create process or credential isolation. Recheck actual topology. |
| Component: `cascade-cli-components`, `cascade-supervisor-components` | Public preparation, transition, observer, admission and Watchdog ownership remain with existing components. Recheck collaborators and interfaces. |
| Native Code: `cascade-workspace-commands-code` | Existing source-linked candidate, package receipt, journal, activation, observer and gate symbols cover the journey. Recheck symbols, kinds, ownership and links. |
| Native Code consumers: `cascade-workspace-code`, `cascade-watchdog-code` | Queue/checkpoint and product postcheck ownership remains unchanged; the verification task adds no store or scheduler. Recheck the final operator diff. |
| Behavior: `cascade/workspace/DESIGN.md` lifecycle diagrams | Existing receipt/preflight refusal, persisted transition, independent pair inspection, admission and explicit replay paths describe current behavior. Trace normal and refusal/resume paths against source. |

Any changed operator implementation boundary belongs to its implementation owner. Require synchronized model, contract, owning designs and source symbols, supported pinned rendering, context → container → component → Code navigation, Level up, restored deep links, representative pinned-source inspection, stale-symbol and ownership checks, and measured warm artifact reuse. This feature records the result and does not rewrite accepted snapshots.

## Data structures

No product data structure is added. The sanitized evidence matrix records each gate as `passed`, `refused` or `unknown`, with command/revision/digest references and protected raw-evidence locations; it never stores secret values. Journal and health fields remain owned by Workspace.

## API contracts

Reuse the public `cascade upgrade prepare`, `activate` and `resume` interfaces, the existing external package receipt verifier and read-only health projection. No API change is planned. A saved health receipt is a projection, not independent pair proof.

## Logic flow

```mermaid
flowchart TD
  A[Recheck pinned software and import origins] --> B{Protected current authority and operator handoff concrete?}
  B -->|no| G[Record precise gate; keep package acceptance unverified]
  B -->|yes| C[Authenticate receipt, targets, bytes and lineage]
  C -->|refused| G
  C --> D[Witness public prepare and activation]
  D --> E[Re-read live pair and persisted journal fence]
  E -->|verified| F[Confirm exact admission acknowledgement]
  E -->|interrupted| R[Explicit resume with current authority and retained budget]
  R --> E
  F --> H[Witness refusal, recovery and cleanup; publish sanitized matrix]
  H --> I[Independent raw-evidence review and manager acceptance]
```

## Task breakdown

1. `task_060_001_001` — audit the installed bundle and import origins; record protected handoff gaps and the current architecture inventory. This can proceed with existing read-only inputs.
2. `task_060_001_002` — after task 1 and a concrete operator handoff, witness one bounded real installed-package journey and obtain independent evidence review. It depends on `task_060_001_001`; missing protected authority stops receipt-dependent execution and leaves acceptance unverified.

## Risks & upward questions

The signed release receipt/key references and exact current corrected source, artifact and executed identities are not yet present in the feature record. The operator rehearsal reports an isolated workspace/listener and cleanup result, but those claims still require independent current handoff and inspection. The operator supplies them through protected channels before the live task's dependent steps. Epic 55 Manager owns final package acceptance; Epic 60 Manager records the decision and gaps.

Planning review read `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, the C4 model/views/source contract, and `docs/epic_artifacts/epic_060_architect_planning_review.json`. The exact venv checker returned `epic_060_existing_prerequisites_verified`; local `validate_c4_workspace` passed for 380 elements and 25 views, and all 344 file links in the four reviewed designs resolved. No design or model file changed in this planning turn because the work only plans independent evidence collection against existing boundaries; final operator-diff reconciliation and navigation checks are assigned to task 2.

## Decision log

- `dec_001` · 2026-11-30 · Feature Architect · **Task breakdown**
  Chose Use a read-only installed-bundle and handoff audit first, followed by one bounded live verification Task that depends on it and gates receipt-dependent execution on the operator's concrete protected handoff..
  Rationale: The software inventory and source are available now, while signed authority references and the isolated live handoff are not. The split yields useful independent evidence immediately without treating software readiness or synthetic tests as deployment acceptance.
  Honors: Feature requirements 1–6, the Epic 60 architecture inventory, and the operator's ownership of implementation, execution and cleanup..

## Closeout

Completed child work: `task_060_001_001` (Audit installed-package identity and prepare the operator handoff), `task_060_001_002` (Independently witness and review the installed-package activation journey).
