---
id: task_069_001_002
title: Load the Work tab and review controls independently with revision guards
tier: task
status: completed
parent: feat_069_001
children: []
depends_on:
- task_069_001_001
owners:
- swe
skills:
- skills/ui-design/SKILL.md
- skills/design/SKILL.md
parent_rev: 39cc4bb5d2848ac570f72c0533779285fb4ef64b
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
---
# Load the Work tab and review controls independently with revision guards

## Parent Feature

[feat_069_001](../../features/2_active/feat_069_001.md)

## Depends on

- task_069_001_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Objective
Consume task_069_001_001's delivered API contract so plan content and comments remain usable during delayed, failed or obsolete review/comparison reads. Read the full Feature plan and backend delivery evidence before editing.

## Owned scope
Own plan_viewer.js, plan template/plan_viewer.css and narrowly necessary approval/dependency refresh helpers plus focused UI/browser tests. Own the Work tab and shared tab activation/resource lifetimes. Keep existing Design/C4 content implementations; invoke their current resources only on explicit tab selection until sibling Features deliver replacement APIs. Do not implement metadata-only design inventory or semantic C4 diff algorithms.

Bootstrap from the content-only endpoint, reveal Markdown and mount the existing comment anchor, then start comments and review-state independently. Request original-brief comparison only on reveal; preserve the existing plan-only/compare controls. Migrate approval and dependency refresh paths away from eager /api/doc reads. Preserve operator action and delivery/dependency metadata through independent review state.

## Observable outcomes
Direct /plan/<id>#plan-comments navigation and refresh reach Epic/Feature comments while both comparison types are withheld. Task pages show content promptly and preserve their current absence of separate planning comments/approval. Fence all responses, failures and retries by work ID, displayed SHA and request generation; preserve committed pair identity for comparisons. Dispose superseded timers/listeners and reject late replies rather than duplicating threads or mutations.
Approval is disabled while matching current readiness/evidence is unknown, failed or stale, including during refresh; no comparison success grants approval. Preserve canonical scope-vs-architecture states, exact POST evidence and original outdated-thread anchors. Failed resources have local retry and do not hide content.

## Experience contract
Apply skills/ui-design/SKILL.md using PRODUCT.md and cascade/war_room/UI-DESIGN.md, Operate mode and existing host tokens. Record actual effective skill identity and applicable guidance. This Epic has no declared native Impeccable inputs; do not acquire them. Follow the adapter fallback if approved inputs remain unavailable and explicitly record the missing native-context evidence.
Show loading, ready, empty, failed/retry and stale states with textual explanations and accessible status. Keep comment anchor, keyboard focus and long identifiers usable as content arrives. Validate light/dark at 1440x900 and 390x844, keyboard-only retries/compare controls, visible focus and disabled approval explanation. No new visual system.

## Architecture ownership
Reconcile War Room DESIGN.md and the Dashboard/HTTP/Diagram comparison native Code views and source contract against delivered JS and backend wiring. Add exact actual async helpers with correct declaration kind/parent/source anchors; remove stale connections to eager full reads. Preserve context/container/component navigation and immutable C4 source pins.

## Focused verification
Reuse plan viewer, inline thread, Epic readiness and Feature approval fixtures. Add high-signal races for refresh then old success/error, delayed comments/readiness, repeated local retry and late original-brief/C4 results. Use an actual browser with real templates/styles and representative synthetic Epic/Feature/Task content. Withhold/fail each comparison; verify content/comments remain visible, approval remains fail-closed and successful retry produces one current resource instance. Capture rendered states and actual content/comment timings with comparison work counts. Run focused regressions, source-contract validation and supported render checks; record source-only versus rendered evidence and unresolved limitations. Independent acceptance belongs to the dependent verifier, not this self-review.

## Skills

- skills/ui-design/SKILL.md
- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
