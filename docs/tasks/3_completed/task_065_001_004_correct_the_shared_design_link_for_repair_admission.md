---
id: task_065_001_004
title: Correct the shared design link for repair admission
tier: task
status: completed
parent: feat_065_001
children: []
depends_on:
- task_065_001_003
owners:
- swe
skills: []
parent_rev: 385cf9edef87e4b1178e34729550c8da767509c4
created: '2026-12-23'
updated: '2026-12-23'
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
# Correct the shared design link for repair admission

## Parent Feature

feat_065_001

## Depends on

- task_065_001_003

## Acceptance criteria

- Correct exactly the broken Markdown link in `cascade/DESIGN.md` from `feature/DESIGN.md#feature-repair-admission` to `feature/DESIGN.md#generation-bound-late-repair`. Epic 065 granted parent-owner scope for this one link in `epic065-task003-audit-disposition-link-scope`.
- Confirm the delivered Task 003 candidate still has the broken link and the intended owning heading exists in `cascade/feature/DESIGN.md`. Verify the corrected relative path and Markdown heading slug resolve. Record the before/after link, heading, and fix revision in the work record.
- Verify the scoped diff contains only the authorized link correction and ordinary Task delivery evidence. The Feature Lead and Architect independently review the correction before final revision-pinned architecture publication and sign-off. Preserve Task 003 evidence and the unresolved downstream failures routed to Feature 004.

## Files likely touched

- `cascade/DESIGN.md` (one Markdown link only)
- Owned Task work record and delivery evidence

## Implementation notes

The existing full C4 hierarchy and source contracts remain applicable: actor boundaries, containers, component ownership, source symbols, native Code navigation, model and view definitions are unaffected by this Markdown fragment correction. No additional diagram or architecture boundary changes are required. The Feature Architect owns final architecture republication against the corrected revision.

## Skills

_(none)_

## Test plan

- Check relative file and heading slug resolution independently of the link text.
- Run `git diff --check`, review scoped diff, and run `/opt/conda/bin/python3.12 -m pytest -q tests/workspace/test_c4_source.py`. Record actual results.

## Out of scope

All other parent design or product content, production source, tests, model changes, publication operations and downstream closeout/audit fixes.
