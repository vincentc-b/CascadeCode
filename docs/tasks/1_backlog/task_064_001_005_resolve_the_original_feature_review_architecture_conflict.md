---
id: task_064_001_005
title: Resolve the original Feature review architecture conflict
tier: task
status: backlog
parent: feat_064_001
children: []
depends_on:
- task_064_001_004
owners:
- swe
skills: []
parent_rev: 262435b810801dc6c60de06223553e999428e2b7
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

[feat_064_001](../../features/2_active/feat_064_001.md)

## Depends on

- task_064_001_004

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria

Resolve the confirmed three-file Structurizr conflict for PR #342 on the exact generation-1 repair path. The observed remote source is 676cd6c43a808784d2095e871fe4e99a4ba42c24 and Epic target is af64c6491a6da272d1bc22606fb50de7f29ad0a6. Use the registered Task worktree. Preserve the original review route, active Feature repair marker and all four completed Tasks. Produce an exact conflict-free candidate for the intended Epic branch, preserving the Epic-owned current_valid_sign_offs node and all integrated recovery, operator request and approval-postcheck architecture. Leave publication and independent verification to the canonical Feature repair route.

## Implementation notes

An isolated Git merge reproduced conflicts only in architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}; cascade/epic/DESIGN.md merged automatically. The overlapping hunks on the Feature side already contain the Epic receipt-reader declarations. Preserve both responsibilities and resolve by semantic identity. Keep each declaration, edge and view inclusion unique and retain delivered views for Epic, Watchdog, Workspace, Task, HTTP and Dashboard. Landscape and context actors, service/data containers and owning components remain covered by the delivered model. Review cascade/{epic,watchdog,workspace,task,war_room}/DESIGN.md against the reconciled output. Use semantic changes only where necessary and preserve the accepted snapshots. No application behavior changes are in scope.

## Test plan

Verify the exact candidate against the admitted target head, the full native C4 source contract, and git diff --check. Run focused Epic readiness and sign-off, Watchdog planning recovery, Workspace operator replay, War Room operator journey and Feature repair publication safeguards. Exercise the affected Code navigation from Context through Components, pinned source, Level up, deep-link restoration and warm-render reuse. Include both orders of human approval and independent Watchdog verification and evidence of refused stale material. Record exact source and target SHAs and any gaps in the Task closeout.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
