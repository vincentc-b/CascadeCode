---
id: task_065_002_004
title: Restore original queued delivery continuation after late repair admission
tier: task
status: completed
parent: feat_065_002
children: []
depends_on:
- task_065_002_001
- task_065_002_002
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 84528062abdc86decb0ca0c958435f4f99ae13e9
created: '2026-12-24'
updated: '2026-12-24'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-5.6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 21ac4fb3b4e01608fc6c4eecb7b958b85328e29b
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:a385e3bcffac5cc46af78abd531b15d66f0475686b40466d89ded4f8823a014c
---
# Restore original queued delivery continuation after late repair admission

## Parent Feature

[feat_065_002](../../features/2_active/feat_065_002.md)

## Depends on

- task_065_002_001
- task_065_002_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope and acceptance

Correct the independently demonstrated Task 001 continuation regression on integrated input b0cd009097018226a16053eb47dfc004e645ddcc. This is a corrective slice of the existing Feature scope; keep Task 001/002 delivered records immutable. Task 003 remains independent. Both Watchdog owner-repair journeys reproduce the first divergent durable state: legacy parent-mismatch repair generation 1 is parent_enabled/resume_original_task_delivery; the original queued-merge action is already completed with immutable final_validation but no metadata.feature_repair, because it was queued before admission. _resume_queued_merge now calls reconcile_feature_repair_delivery rather than reapplying the validated pair, completed_repair_delivery requires explicit link/introduction ancestry, and retry_pending_task_merges skips completed unlinked entries. Boss refuses before publisher or postcheck. Restore exact admission-bound continuation for this original Task, including after the queue is empty and a restart between merge and receipt persistence. Do not blindly stamp metadata or weaken open-review Task-shaped receipt/ancestry checks. Require actual current admitted legacy route, same original queued action/request and exact immutable pair, canonical completed child, exact TaskMerged merge/source/base, current authority and unchanged generation; missing/mismatched/ambiguous records must fail closed. Reuse existing lifecycle locking, action, claim, budget, receipts and normal supervisor sweep. No extra runtime repair child, duplicate merge/push, fabricated evidence, renewed approval or bypass of publication/verification/human merge gates.

Run production-path split tracking/product roots and colocated tests/test_late_repair_convergence.py watchdog_owner_repair_delivers scenarios. Demonstrate post-push interruption is reached on split roots, restart/replay retains exact candidate and original operation receipts, and colocated postcheck progresses to the actual loaded-runtime prerequisite with original generation verified. Keep fixture waits bounded; disclose any timing-only fixture changes. Add focused real-Git controls for late admission after queuing, crash before receipt/empty queue, concurrent sweeps, wrong task/generation/route/pair/merge and absent provenance. Preserve the currently strict open-review Task-shaped and action-shaped paths, same-generation settled proof, exact history and stale-input refusal. Route independently discovered approval fingerprint gate and single-pin checkpoint provenance through Feature Lead; no unrelated approval or publication changes in this Task.

## Architecture and verification

Review cascade/task/DESIGN.md, cascade/feature/DESIGN.md, cascade/boss/DESIGN.md and shared cascade/DESIGN.md; update owning designs to express current late-admission join authority, durable receipt and failure/restart flow. Existing landscape/context, container and component boundaries retain actors, stores, interfaces and ownership; explain unchanged levels against final diff. Affected native views cascade-task-code, cascade-feature-code and cascade-boss-code, with Watchdog receipt consumer checked. Reconcile model.dsl, views.dsl and workspace.contract.json against real declarations and exact source symbols, especially cascade/task_rollup.py::completed_repair_delivery, _resume_queued_merge, retry_pending_task_merges; cascade/feature/repair.py::reconcile_feature_repair_delivery, mark_feature_repair_delivery_pending and cascade/boss/rollup.py::current_feature_obligation. Document normal/refusal/restart trace and single ownership of requirements; validate source contract and render, actual context/container/component/Code, Level up, restored deep links and pinned source; report warm reuse and unchanged bounds, and any gaps. Bind delivery evidence to exact candidate; independent reverify follows integration. No live mutation or installs.

## Skills

- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
