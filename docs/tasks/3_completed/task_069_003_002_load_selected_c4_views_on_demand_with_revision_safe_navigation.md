---
id: task_069_003_002
title: Load selected C4 views on demand with revision-safe navigation
tier: task
status: completed
parent: feat_069_003
children: []
depends_on:
- task_069_003_001
owners:
- swe
skills:
- skills/ui-design/SKILL.md
- skills/design/SKILL.md
parent_rev: 806316bceb6dbf68fff6b9a5a6c881ff0b311217
created: '2026-12-30'
updated: '2026-12-31'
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
---
# Load selected C4 views on demand with revision-safe navigation

## Parent Feature

[feat_069_003](../../features/2_active/feat_069_003.md)

## Depends on

- task_069_003_001

## Objective

Use the delivered semantic inventory/selected-view API from task_069_003_001 in the C4 tab. Keep Work/comments usable through cold or failed rendering and preserve the integrated single-diagram review experience. Read feat_069_003 and backend closeout for final transport before implementation.

## Owned scope and visual context

Own the C4 and necessary tab resource flow in cascade/war_room/static/plan_viewer.js, minimal existing plan_viewer.css changes if required, focused browser tests and corresponding War Room DESIGN.md and native C4 Code source reconciliation. This Task also owns the narrow inventory producer change in cascade/war_room/plan_comparison.py, any necessary compact hierarchy projection in cascade/war_room/architecture_routes.py, and focused producer/consumer tests. Supply verified nearest parent view references (key and level) for inventory members from the authorized current and proposed semantic models, including current-only removed views and ambiguous parents. Keep the response bounded and free of target details and SVGs. Other backend work, sibling Markdown-tree work and cross-tab shell redesign remain outside this Task. Reuse mountPlanResources/mountReviewTabs from the completed prerequisite.

Apply skills/ui-design/SKILL.md. Explicit product input is PRODUCT.md; visual input is cascade/war_room/UI-DESIGN.md; surface is cascade/war_room/static/plan_viewer.js; tokens are plan_viewer.css. Operate mode for engineering reviewers inspecting changed architecture. Existing token/component ownership remains. Confirm current approved tool availability; native advisory inputs were not found during planning. Record refusal and use permitted source/rendered fallback if unavailable, with no installation or download.

## Observable outcomes

- Plan bootstrap performs no C4 request or SVG work. Selecting C4 loads compact inventory and offers changed/unchanged/added/removed views before selected layout completion. Do not call the eager full compatibility payload as a fallback.
- Request selected target details/overlay only for the selected key/level at the authorized snapshot pair. No speculative unselected SVG fetching or browser rendering. Cache immutable responses under work/pair/key/level and reuse warm selections.
- Keep independent states for inventory and selected layout. A failed/pending layout leaves the inventory, Work, comments and review controls usable. Local retry preserves pair and selected view; explicit Refresh comparison adopts new pins.
- Guard every response and retry by page lifetime, work identity, snapshot pair and selection generation. Out-of-order old selection or old revision responses never replace current inventory/canvas or enable approval. Dispose obsolete listeners, polling and requests.
- Preserve context → container → component → native Code, Level up, ambiguous destination chooser, semantic target inspection, changed markers, removed-side navigation, side-correct source links, deep-link reload and zoom/pan/Fit. Do not silently switch to proposed-only or two-pane rendering.
- Keep keyboard/focus behavior and status announcements usable during loading/retry. Text labels accompany color states; long names wrap and controls remain reachable.

## States and evidence

Review real rendered loading, ready, empty/missing model, failed/retry, stale/newer revision, conflict, removed view, interrupted render and unavailable source. Use 1440×900 and 390×844 in light/dark; exercise keyboard-only selectors, target inspection and retry, visible focus, long identifiers, deep links and comment anchor access. Preserve existing visual conventions; no new visual system or product document creation.

Use existing paired_c4_review_cases.mjs, test_project_c4_colors.py, test_single_c4_comparison.py and progressive plan browser fixtures as appropriate. Add focused request assertions: zero C4 on initial plan; no unselected SVG; rapid view A/B with A returned last; refresh to new pair with old response last; failed selected request then same-pair retry. Readiness stays disabled until current authoritative evidence, independently of comparison completion. Avoid duplicate comments/review actions after retries.

Verify a fresh direct Code selection and deep-link reload with the hierarchy emitted by the actual inventory producer. Check that Level up reaches the correct component for an existing and a removed Code view without loading unselected overlays.

## Architecture and closeout

Reconcile cascade-diagram-review-code and affected cascade-dashboard-code with actual selection/resource entry points. Add native Code nodes for significant new functions, correct Function kind, parent, source path/symbol; synchronize model/views/contract and remove stale links. Existing context/container/component structure stays unchanged because this is a resource-lifetime change within the current surface. Record any deviation for the Feature owner.

Trace normal navigation and stale-response/retry against delivered source; update owning DESIGN.md current behavior and keep history in Task evidence. Validate source contract and render changes using supported existing tools. Record self-review playbooks/tool availability, candidate revision, viewport/theme/state screenshots or artifacts, request/renderer reuse evidence and material findings with dispositions. Independent verification follows delivery in a separate Task. No new dependencies or accepted snapshot edits.

## Skills

- skills/ui-design/SKILL.md
- skills/design/SKILL.md
