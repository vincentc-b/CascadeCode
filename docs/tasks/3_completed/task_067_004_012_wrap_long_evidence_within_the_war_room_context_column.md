---
id: task_067_004_012
title: Wrap long evidence within the War Room Context column
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_010
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: a0ba06edc500da456c2989c985000d30f0cc7688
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
# Wrap long evidence within the War Room Context column

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_010

## Acceptance criteria

- Reproduce Task010 blocked-close P2 desktop path crossing into Board/accountability text and P3 narrow gutter spill on admitted bytes; retain measured before evidence.
- Scope existing Context CSS to #epic-room-review-state, #flight-report-body, .flight-path-list and directly related local layout rules. Long evidence wraps within Context with complete exact text/copy and links. No adjacent overlap, clipping, hidden evidence or horizontal document overflow at 1440×900, 720×900 and 390×900. Include long paths, unbroken identifiers, overlap strings, pending/blocked and empty flight states; preserve visual hierarchy and resize behavior.
- Finish close remains enabled only by existing authority, keyboard reachable, focused/hit-testable and operational; retain refresh/navigation/restart and action semantics, no product JS changes. Check shared consumers and accepted responsive disclosure and keyboard focus affected by style.
- Apply approved UI adapter and resolved explicit context using pinned native inputs, archived Operate/critique/audit and layout/harden/adapt/polish as applicable, craft-floor before edits; retain exact source/skill/digest/context, actual browser observations and limitations. Self-review and concrete unchanged DESIGN/model rationale; independent 013 verification follows.

## Files likely touched

- `cascade/war_room/static/war_room.css` only product writer
- `tests/war_room/test_responsive_layout.py` or focused new `tests/war_room/test_context_evidence_layout.py` only if needed for real geometry regression; coordinate with 011 which owns lifecycle tests
- `docs/feature_artifacts/feat_067_004/context-wrapping-repair/`

## Implementation notes

Epic dec_012. Operate audience engineering operators and maintainers examining blocked Epic close, accountability and in-flight evidence. Read PRODUCT.md and cascade/war_room/UI-DESIGN.md (wrap long evidence, exact copied identifiers), War Room DESIGN REQ-WARROOM-PRESENTATION-001, actual template and war_room.js appendAccountableReviewState/renderFlightReport/refreshFlightReport. Existing JS renders literal text; remedy local CSS line breaking and min-width constraints. Use production-host/live fixture Chromium and Task010 followup evidence, actual long feature paths, exact text and measured range bounding rects of Context and Board/accountability, not just page width. Preserve current tokens, focus and authority, no redesign. Record concrete C4 no-change rationale: same Dashboard/HTTP, no new symbol, interface or state.

## Skills

- skills/ui-design/SKILL.md

## Test plan

- Use original `tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart` and Task010 followup Chromium observer/probe as applicable, with production CSS and actual assertion phases; capture before/after at all three widths.
- `python -m pytest -q tests/war_room/test_responsive_layout.py` and focused geometry regression if added. Rerun production responsive disclosure and K1 focused replay from prior reports, verify no horizontal/local overlap and unchanged behavior. Record exact commands and counts.

## Out of scope

Production JS/HTML, authority/API, runtime/provider setup, lifecycle fixtures and historical evidence, redesign, global styling changes, altering copied strings or concealing overflow, new C4 nodes without actual architecture change.
