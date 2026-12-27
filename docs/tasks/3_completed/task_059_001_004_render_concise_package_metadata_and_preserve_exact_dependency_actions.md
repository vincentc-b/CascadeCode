---
id: task_059_001_004
title: Render concise package metadata and preserve exact dependency actions
tier: task
status: completed
parent: feat_059_001
children: []
depends_on:
- task_059_001_003
owners:
- swe
skills: []
parent_rev: 0eb248684a2c968d0d8d5209835fc0d513875c4b
created: '2026-12-03'
updated: '2026-12-03'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
  swe: low
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-sol
    epic_architect: gpt-6.2-sol
    feature_lead: gpt-6.1-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: low
  flex_mode: false
  document_revision: e73bc04e38860a5ec888795e2f0e70b8f2906e55
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:910fecfb255a4719a9918f56d4d7e8ebfbc9edeff0b6a5afa70dd99c309cdd4d
  selection_fingerprint: sha256:a1220c23ad7cdb21572c0c6b3b4fde2249a5f55539d25c12629556caa81f5ac2
---
# Render concise package metadata and preserve exact dependency actions

## Parent Feature

[feat_059_001](../../features/2_active/feat_059_001.md)

## Depends on

- task_059_001_003

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Depends on
task_059_001_003.

## Acceptance criteria
- renderInto/appendPanel show package_review new package rows by default, with exact versions, previous versions, direct/transitive introduction, licence facts/provenance, datasets/licences/provenance and source/integrity/security facts. Distinguish unknown/not assessed from evidenced none. Use safe text DOM nodes for all untrusted data and compact accessible disclosures.
- Explicit not_required or reliably complete-empty review with no pending canonical action has no dependency panel on board/overview, including action-response rerender. Remove/hide a previously populated host correctly and preserve action acknowledgement independently without resurrecting an empty package panel.
- Incomplete/stale/unavailable evidence and missing/invalid manifest remain visible compact diagnostics. An unchanged baseline prerequisite with failed verification or needed approval remains actionable separately from package summary rows. Raw technical evidence is collapsed by default.
- Before human installation approval, expose all applicable exact canonical binding fields including target, version/source/digest, operation, destination and cleanup. Only canonical dependency rows create selections; informational transitives cannot create approvals. Submit existing unchanged manifest-revision/binding payloads, preserve stale approval handling and retry request identity across refresh, ambiguous failure and acknowledged response.
- Preserve accessibility, current action feedback and no-dependency suppression after both success and error responses. Honest legacy fallback must not display the entire unchanged dependency list as new packages.
- Update cascade/war_room/DESIGN.md with current source-linked render/action flow, empty and incomplete states and failure/retry behavior. Record actual renderInto/appendPanel and response collaborators for final cascade-dashboard-code reconciliation.

## Files likely touched
cascade/war_room/static/dependency_review_ui.js, dependency_review.css, existing board/room insertion seams only if necessary; tests/war_room/dependency_review_ui_cases.mjs and test_dependency_review_ui.py; cascade/war_room/DESIGN.md.

## Implementation notes
Use existing vanilla JS/CSS and browser harness; no library or broad redesign. Metadata is informational, without legal/security clearance. Preserve runAction acknowledgement when renderInto suppresses a host; do not dereference missing feedback nodes.

## Test plan
Extend existing browser cases (no redundant snapshots): default new-only rows and deduplication; multi-licence and dataset unknown/none; malicious metadata; explicit-none and complete-empty initial/after-action host suppression; unavailable/incomplete/stale review; blocked unchanged prerequisite; exact binding disclosure before approval and unchanged payload; no selectable transitives; retry/ambiguous failure/stale approval/accessibility and feedback. Run focused pytest UI wrapper, Node harness and relevant dependency HTTP tests. Record manual/browser checks performed and gaps.

## Out of scope
Evidence acquisition, new approval types, resolver/network requests from browser, unrelated War Room layout or shared C4 edits.

## Parent Feature
feat_059_001 (epic_059), pinned by generated parent_rev. Read its Data structures, API contracts and diagram-impact inventory as the sealed interface contract.

## Skills
Default SWE role playbooks plus skills/design/SKILL.md for design reconciliation; no new software installation is authorized.

## Delivery documentation
Review changed DESIGNs against final code, source links, parent/child interfaces, stable requirement/decision ownership and current-behavior prose. No work IDs/history in DESIGNs. Record reviewed paths, actual checks and unresolved gaps in Task closeout. Shared model/views/contract edits belong to the final architecture task; report source symbols and impacts for that task. Do not rewrite accepted architecture snapshots.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
