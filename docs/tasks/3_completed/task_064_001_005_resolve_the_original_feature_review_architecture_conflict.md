---
id: task_064_001_005
title: Resolve the original Feature review architecture conflict
tier: task
status: completed
parent: feat_064_001
children: []
depends_on:
- task_064_001_004
owners:
- swe
skills: []
parent_rev: 83fd08cc9951d503a12d1a8a4d33f16bead5af09
created: '2026-12-13'
updated: '2026-12-13'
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
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-5.6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 74e7c383f27158146e749f2a83a9468c6eb05f7c
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:925c6021f3572cef14a62ee0ea4cc59521cc48bf92bf6645855718edd1d9a38c
---
# Resolve the original Feature review architecture conflict

## Parent Feature

[feat_064_001](../../features/2_active/feat_064_001_resume_stalled_planning_and_collect_operator_decisions.md)

## Depends on

- task_064_001_004

## Acceptance criteria

- Resolve the confirmed three-file Structurizr conflict for PR #342 on the exact generation-1 repair path. The observed remote source is `676cd6c43a808784d2095e871fe4e99a4ba42c24` and the Epic target is `af64c6491a6da272d1bc22606fb50de7f29ad0a6`.
- Use the registered Task worktree and preserve the original review route, active Feature repair marker, and all four completed Tasks.
- Produce an exact conflict-free candidate for the intended Epic branch while preserving the Epic-owned `current_valid_sign_offs` node and all integrated recovery, operator-request, and approval-postcheck architecture.
- Keep each semantic declaration, relationship, contract entry, and view inclusion unique. Preserve delivered coverage for Epic, Watchdog, Workspace, Task, HTTP, and Dashboard.
- Reconcile the affected owning designs against the resolved model. Do not rewrite accepted architecture snapshots.
- Leave review publication and independent verification to the canonical Feature repair route.

## Files likely touched

- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json`
- Only if reconciliation identifies a current-behavior mismatch: `cascade/{epic,watchdog,workspace,task,war_room}/DESIGN.md`

## Implementation notes

An isolated Git merge reproduced conflicts only in the three architecture artifacts above; `cascade/epic/DESIGN.md` merged automatically. The overlapping Feature-side hunks already contain the Epic receipt-reader declarations. Resolve by semantic identity and retain both the Epic receipt reader and the integrated Feature behavior.

Landscape and context actors, service/data containers, and owning components remain unchanged. The native Code views are `cascade-epic-code`, `cascade-watchdog-code`, `cascade-workspace-code`, `cascade-task-code`, `cascade-war-room-http-code`, and `cascade-dashboard-code`. Use semantic changes only where necessary. No application behavior change is in scope.

## Skills

_(none)_

## Test plan

- Validate the exact candidate against the admitted source and target heads.
- Run the full native C4 source-contract validation and `git diff --check`.
- Run focused Epic readiness/sign-off, Watchdog planning recovery, Workspace operator replay, War Room operator journey, and Feature repair publication safeguards.
- Exercise Context → Containers → Components → Code navigation, pinned source, Level up, deep-link restoration, and warm-render reuse for representative affected nodes.
- Cover both orderings of human approval and independent Watchdog verification, plus refusal of stale material.
- Record the exact source and target SHAs, reviewed designs, verification results, and any gaps in the Task closeout.

## Out of scope

- Product behavior changes.
- New runtime, persistence, component, container, system, or actor boundaries.
- Rewriting accepted snapshots.
- Publishing or independently verifying the repaired Feature review outside the canonical repair route.
