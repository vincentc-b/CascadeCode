---
id: task_069_002_002
title: Load Design comparisons on selection with pinned retry and refresh
tier: task
status: cancelled
parent: feat_069_002
children: []
depends_on:
- task_069_002_004
owners:
- swe
skills:
- skills/ui-design/SKILL.md
- skills/design/SKILL.md
parent_rev: 1af6dffdf6eca44c76aa04436d3a642d15052f45
created: '2026-12-30'
updated: '2026-12-30'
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
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 7a2584893f96dbdae7c80c9e92e929fa317961d4
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:2cc8538e9ffc3bb6dd064f0874a566633da1fc14fcf24b0a5408448d1c5740ef
cancellation_reason: Feature requested replacement by task_069_002_005. Reviewed e51037d38...58d7077c1. Chromium confirmed that opening Design directly from Work now exposes the published Requirements & decisions panel. One refresh race remains. In mountPlanResources, the brief-comparison promise calls pinComparison(value) before mountBriefComparison checks its generation. I held a Work brief for proposal C, opened Design and loaded C, then pressed Refresh designs. With the document SHA unchanged I released the old brief for C while the refreshed inventory was in flight, then returned a valid inventory for proposal D. Design showed “Comparison changed. Reload the plan.” and zero selectable files. The submitted regression releases the brief after the refreshed inventory and misses this ordering. Gate the shared-pair mutation on the same current comparison generation as the brief rendering. Add this order to the focused browser regression, retaining the opposite order. Verify D’s tree and selected content load, no C brief reappears, and Work can reveal a fresh D brief without another refresh. This is within the approved UI task.
cancelled_at: '2026-12-30T20:23:42.129498+00:00'
cancellation_request_id: task-review:task_069_002_005
cancellation_step: complete
---
# Load Design comparisons on selection with pinned retry and refresh

## Parent Feature

[feat_069_002](../../features/2_active/feat_069_002.md)

## Depends on

- task_069_002_004

## Objective
Integrate the delivered design-inventory and design-comparison API into the existing Design tab. Read the full Feature plan and backend handoff before coding. Preserve Work/comments/readiness and C4 independence.

## Observable behavior
Opening Design loads metadata only. Present the full authorized hierarchy including unchanged context and explicit path/status labels. A user selecting an entry triggers only that file's content request; keep an unselected prompt before selection. Reuse renderDocumentComparison and changed-block navigation for both sides/proposed-only mode and correct one-based source lines.

Maintain distinct inventory and selected-file loading/failure/retry states. Oversized, unsupported or unavailable files leave tree entries and comments usable. Show newer revision notice with explicit refresh; retry preserves the pinned pair. Responses including failures must match work_id, document_sha, comparison_id, entry_id and local selection generation before rendering. Rapid A/B selection and delayed A success/failure cannot overwrite B. Refresh invalidates older generations and cached presentation. Reuse immutable successful results without authorizing from client state. Remove eager legacy full-document acquisition from Design paths and do not wait on C4 preview/render.

## UI ownership and acceptance
Own scoped plan_viewer.js, necessary plan_viewer.css and focused browser tests. Mode Operate; use existing PRODUCT.md and cascade/war_room/UI-DESIGN.md, theme tokens and existing Work/Design/C4 tabs. No shared visual redesign. Visible loading and local error announcements, text status independent of color, clear selected state, keyboard activation, stable focus after retry and narrow stacking are required. Check 1440x900 and 390x844 in light/dark themes with long Unicode paths and realistic content.
Apply the assigned UI adapter and record source/visual identities. The pinned archive/native engine are absent from this Epic's declared inputs; do not install/download. Use the adapter's documented explicit-source/browser fallback, record missing native context evidence and any unavailable upstream guidance. Do not represent self-review as independent acceptance.

## Architecture
Reconcile War Room owning design and cascade-diagram-review-code / cascade-dashboard-code with actual loader and selection-generation entry points. Update native source metadata/model/contract/view relationships together; source kinds must match declarations and component ownership. Keep sibling C4 code paths stable. Validate source contract and normal, stale-response, retry and restart/refresh sequences. Record exact source links and no-change reasons for unaffected levels.

## Verification
Use focused Node and real Chromium production-source fixtures. Hold older inventory and file replies through rapid selection and revision refresh; deliver them last. Fail a selected file then retry; assert comments, Work, other files and canonical approval controls stay correct. Delay C4 independently and prove Design still works. Count requests and verify no unselected text/diff acquisition, warm selection reuse, correct line/highlight navigation and no duplicate review actions. Capture rendered states and self-review findings/dispositions on the delivered revision. Report actual timing/bytes limits; broader forwarded/concurrent lifecycle verification remains sibling scope.

## Skills

- skills/ui-design/SKILL.md
- skills/design/SKILL.md
