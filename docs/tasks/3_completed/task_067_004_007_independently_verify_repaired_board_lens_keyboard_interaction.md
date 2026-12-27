---
id: task_067_004_007
title: Independently verify repaired Board lens keyboard interaction
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_006
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 816003ba0482b82961a550317169d8340c839eaa
created: '2026-12-22'
updated: '2026-12-22'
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
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: medium
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 19927cccee3db76b8a47edb5361e3645138a8cd3
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:6d09391492b92743be1046da0675561ea4725ef4b2edf6cbb73508ffe2011007
---
# Independently verify repaired Board lens keyboard interaction

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_006

## Acceptance criteria

- Independently establish the exact integrated Task 006 candidate and changed source identities; reproduce K1 on baseline evidence and verify the repair on the candidate using production-script Chromium at 1440×900 and 390×900.
- Epic and Feature lens controls, including backlog/active/completed rows, support keyboard and pointer selection/deselection, accessible names and selected state, visible retained focus through synchronous/asynchronous rerenders, and sensible fallback when removed. Nested actions, drag/reordering and bounded layout remain usable.
- Observe the existing focused GET, expected child projection, unchanged attached room, no lifecycle mutation, failed/obsolete read retention and recoverable interaction.
- Inspect affected owning DESIGN/UI-DESIGN and native Dashboard Code source contract against the actual code; verify normal/failure path and any changed pinned-source/navigation links. Record exact tests, evidence, adapter/context/provider identities and limitations. Distinguish fresh candidate evidence from inherited Task 005 results.
- Dispose each material finding through its owner; keep Feature acceptance open for unresolved material gaps. If original PR #359 is accepted and normally integrated, verify its ancestry/bytes, all six responsive tests and actual lazy-fetch/disclosure keyboard/expanded geometry; otherwise retain the existing owner handoff as unresolved.

## Files likely touched

- `docs/feature_artifacts/feat_067_004/keyboard-lens-verification/` (independent report, reproducible probe and retained observations)
- Read-only inputs: Task 005 independent evidence, Task 006 repair evidence, actual Board JS/CSS, existing Board and responsive tests, War Room DESIGN/UI-DESIGN and native Dashboard Code/source contract.

## Implementation notes

Independent targeted acceptance of dec_008 on exact delivered integrated Task 006 candidate, preserving Task 005's original broad independent findings and evidence. Verify actual production-script Chromium keyboard and pointer lens selection/deselection on Epic and Feature rows including backlog/active/completed at 1440×900 and 390×900; accessible name/selected state, visible focus and retention through synchronous/asynchronous rerender, fallback when target removed; focused GET and child Task projection, unchanged attached room, no lifecycle mutation, nested controls isolated, drag/reordering intact, no overflow. Exercise failed/obsolete read with retained last good scope and recoverable interaction. Reuse 005 actual independent evidence and focused tests, record candidate revision and affected source hashes and evidence, actual assigned skill/version/context/provider and limitations; report material findings and route to owner rather than implement. Review final affected DESIGN/UI-DESIGN and native dashboard Code/source contract links, normal/failure navigation and pinned source if changed; preserve prior architecture receipts and confirm no regressions to focus-scoped reads. Re-run affected targeted checks and explicitly distinguish prior broad evidence from fresh candidate results; if accepted PR #359 has been normally integrated, run corrected six responsive tests and actual production lazy disclosure keyboard/fetch evidence; otherwise preserve owner handoff as unresolved. Retain original Task 005 F3, Plan/Board and architecture findings/limitations. No implementation edits.

## Skills

- skills/ui-design/SKILL.md

## Test plan

- Independently use real Chromium and production scripts with representative synthetic data, both declared widths, actual Tab/activation and pointer paths, nested controls and drag/reordering. Capture state, focus, scope and no-mutation observations through refresh, removal and failed/obsolete responses.
- Rerun directly affected existing Board tests and repair regression, verify changed source/design/model links and navigation/pinned source as applicable. Preserve broad Task 005 F3/Plan/Board/architecture findings and limitations.
- On an accepted, normally synced PR #359 candidate, rerun tests/war_room/test_responsive_layout.py (six tests) and production lazy fetch, keyboard/click opening, reachable Refresh and expanded geometry. Preserve the original failure and owner disposition if the correction has not integrated.

## Out of scope

- Product implementation, tests owned by repair team, server/authority/API changes, provider setup, PR #359 correction and independent alteration of accepted architecture artifacts.
- Repeating all unaffected Task 005 work or accepting a material gap without owner disposition. Report repair needs to the Feature Lead.
