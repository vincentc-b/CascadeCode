---
id: task_060_001_002
title: Independently witness and review the installed-package activation journey
tier: task
status: completed
parent: feat_060_001
children: []
depends_on:
- task_060_001_001
owners:
- swe
skills: []
parent_rev: e6ea682d72604d57760a3c9dc11f73cb73b7f7bc
created: '2026-11-30'
updated: '2026-11-30'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Independently witness and review the installed-package activation journey

## Parent Feature

[feat_060_001](../../features/2_active/feat_060_001.md)

## Depends on

- task_060_001_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Purpose and execution gate
Independently verify the operator-owned real public installed-package journey. Begin receipt-dependent or live work only after the operator supplies protected current authority references and a concrete isolated execution/cleanup handoff. If missing, record the precise gate and stop dependent execution; do not substitute a synthetic receipt, source-only test or an inferred success.

## Acceptance
1. Recheck the predecessor's exact wheel, interpreter, installed-byte, 42-dependency and import-origin evidence with the pinned Epic 60 inventory and exact venv checker. Record any drift without regenerating the inventory. Authenticate current signed schema-3 receipt/key references, distinct activation and retained recovery targets, accepted PR #303 evidence for the original wheel, plus separately verified PR #304 corrected-source, artifact and executed identities if corrected-build behavior is cited; clean exact reviewed/integrated checkouts and installed byte/lineage bindings through the existing verifier. Do not transfer a claim between those lineages or put secret contents in evidence.
2. Witness the operator's public `prepare`, `activate` and explicit `resume` commands against the handed-off loopback-only non-production workspace/listener. Capture commands, exact revisions, request/candidate/authority digests, journal owner/transition/exec fences, persisted stages and remaining start budget. Independently reread both live PID/host-boot/process-start identities, fresh exec/observer nonces, executable/interpreter and import roots, closure bytes and admission result. Prove continuity of the open listener and flock, and closed admission until fresh pair inspection, verified persistence and exact acknowledgement. Health or an operator success claim alone is insufficient.
3. Witness one bounded interruption/resume and one stale, mismatched or absent-authority refusal before disruption using the operator's existing journey/source/refusal coverage. Classify the reported withheld-observer rehearsal as a pre-drain prepared-stage interruption with zero starts; it does not prove post-drain restart, consumed-budget preservation or retained-target recovery. Obtain separate post-drain and explicit-recovery evidence, or mark those cells unknown. Verify explicit recovery uses current recovery authority, preserves consumed starts and retained state, and obtains fresh pair evidence before admission. Distinguish external-package success from synthetic/source fixtures.
4. Respect the operator's declared exact roots/port, owned PIDs and cleanup path; perform no business work. Bound preflight and observer to 30 s each, every public control exchange to 30 s, drain to 300 s and whole observed scenario to 600 s. On timeout stop, record the stage and use only the operator-authorized cleanup/recovery route. Independently check all owned PIDs exit and listener/lock release; preserve external venv, wheel and authority.
5. Publish a sanitized reproducible matrix with separate software-ready, authority-valid, transport-ready, pair-verified, admitted, recovery-verified and cleanup-confirmed verdicts, exact evidence references and explicit unknown/refused cells. Have an independent reviewer inspect the protected raw evidence and matrix. Request Epic 55 Manager acceptance; Epic 60 Manager records that decision and gaps. Keep package acceptance unverified until those gates pass.

## Architecture acceptance and closeout
Reconcile the final operator diff against `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, model/views and source contract. Trace normal receipt → prepare → pair observation → admission and failure → explicit resume → fresh evidence. For context (`cascade-landscape`, `cascade-context`), container (`cascade-containers`), components (`cascade-cli-components`, `cascade-supervisor-components`), native Code (`cascade-workspace-commands-code`, `cascade-workspace-code`, `cascade-watchdog-code`) and Workspace behavior diagrams, record concrete unchanged reasons grounded in the diff or route changed boundaries to the operator owner. Existing owners: REQ-WORKSPACE-RUNTIME-001, REQ-WORKSPACE-UPGRADE-001, REQ-WORKSPACE-ACTIVATION-001/002/003. Validate contract and checkout-relative links. Any operator architecture change requires synchronized design/model/contract/source symbols, supported pinned rendering, context → container → component → Code navigation, Level up, deep-link restoration, pinned-source inspection, stale-symbol/ownership checks and measured warm artifact reuse before acceptance. Do not rewrite accepted snapshots. Record paths, verification and gaps in the work record.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
