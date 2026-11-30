---
id: feat_060_001
title: Independently verify the operator's installed-package journey
tier: feature
status: backlog
parent: epic_060
children: []
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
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
2. Before any receipt-dependent execution, obtain protected receipt/key references, current signed schema-3 activation and retained recovery targets, accepted PR #303 evidence, clean exact reviewed and integrated checkout paths, and the operator's isolated workspace/listener and cleanup handoff. Verify current authority and byte/lineage bindings through the existing verifier; no synthetic receipts or secret contents in evidence. Missing external material blocks this acceptance row, not software declaration.
3. Independently witness the operator's real public prepare, activate and explicit resume runs. Capture exact commands, revisions, request/candidate/authority digests, journal fences/stages/start budgets, both live PID/boot/start identities, fresh exec/observer nonces, interpreter/import roots, runtime closure bytes and admission result. Re-read live facts; health, a saved receipt or the operator's success claim alone is insufficient. Prove the same open listener/flock and closed admission until fresh pair verification.
4. Include a bounded interruption/resume scenario and refusal of stale/mismatched or absent authority before disruptive effects; use the operator's existing journey and source/refusal coverage, not a second implementation. Verify current recovery authority, preserved remaining start budget and retained state. Source-only and synthetic package tests cannot satisfy external-package success.
5. Operator owns process cleanup: loopback-only non-production workspace/listener, no business work; predeclare exact roots/port and retained artifacts. Bound preflight/observer to 30 seconds, each public control exchange to 30 seconds, any drain to 300 seconds, and the whole observed scenario to 600 seconds. On timeout stop the scenario, record the stage, and use only the operator's authorized cleanup/recovery path. Check all owned PIDs exit and listener/lock release; preserve externally owned venv, wheel and authority material.
6. Publish a sanitized reproducible matrix distinguishing software-ready, authority-valid, transport-ready, pair-verified, admitted, recovery-verified and cleanup-confirmed. An independent reviewer examines the raw protected evidence and the matrix. Epic 55 Manager retains acceptance ownership; Epic 60 Manager records that decision and remaining gaps. Until then package acceptance stays unverified.

## Task planning and architecture acceptance
Plan one bounded verification Task after the operator handoff is concrete; separate final independent review from the operator's implementation. Task acceptance must incorporate every requirement above and the Epic 60 all-level diagram-impact inventory. Read DESIGN.md, cascade/DESIGN.md and cascade/workspace/DESIGN.md against the final operator diff. Trace normal receipt→prepare→pair observation→admission and failure→explicit resume→fresh evidence paths. Existing owners are REQ-WORKSPACE-RUNTIME-001, REQ-WORKSPACE-UPGRADE-001 and REQ-WORKSPACE-ACTIVATION-001/002/003.

No product/model/design behavior change is planned. Record concrete unchanged reasons for cascade-landscape/context, cascade-containers, cascade-cli-components/supervisor-components, cascade-workspace-commands-code/workspace-code/watchdog-code and the owning behavioral diagrams. Validate source contract and links. If the operator implementation changes these boundaries, route changes to that implementation owner and require synchronized model/contract/design/source symbols, supported pinned rendering, context→container→component→Code navigation, Level up, deep-link restoration and representative pinned-source inspection, stale-symbol/ownership checks and measured warm artifact reuse before acceptance. Do not silently rewrite snapshots or broaden this feature to implementation repair.

## Prerequisites and delivery
Software manifest revision 3 is ready; inventory SHA-256 is 7aa4da8f40ba9594e1be82f7f1429af574d417321b82376ad3675dadf1e599c6. External receipts and operator execution handoff are pending acceptance inputs. Work can audit existing bytes and source now; dependent live execution waits for those inputs. Deliver evidence and a precise review recommendation, never an unsupported deployment claim.

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

None.

## Decision log

None yet.
