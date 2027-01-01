---
id: task_071_003_001
title: Show merge and closeout on cards
tier: task
status: completed
parent: feat_071_003
children: []
depends_on: []
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 0f46f7b813ee4099081dea332f682bf348c9b618
created: '2027-01-01'
updated: '2027-01-01'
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
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: a6f9883f139d1c5906050710a08651d6da332d79
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7420458aecc01e5efa48f3eef71334e96db3e7ce5d80c3953fb68ef6459f3d3d
---
# Show merge and closeout on cards

## Parent Feature

[feat_071_003](../../features/2_active/feat_071_003.md)

## Depends on

None.

## Objective
Let engineering operators inspect and complete a registered Feature or Epic review from its existing War Room card. Implement the approved Feature plan and Epic dec_002 using Operate guidance, PRODUCT.md and cascade/war_room/UI-DESIGN.md.

## Observable outcomes
- Both card tiers show the actual review destination (including stacked Feature targets), registered host review link, displayed revision and applicable action. Keep long destinations readable and inspectable.
- Both stock GitHub and GitLab adapters require host fallback: explain that Cascade cannot guarantee the inspected destination throughout submission. Keep the registered host link and Recheck now available, including after the operator merges there. Do not imply stock adapters support guarded submission.
- Use the existing authenticated merge route with the inspected token where capability permits, and the existing scoped recheck route. Changed head/destination requires inspection; unavailable, permission-refused, changed, queued and unknown states have actionable text.
- Show host confirmation separately from Cascade closeout step and blocker owner while acceptance, stack integration or cleanup is pending. Preserve newer confirmation against delayed board responses and apply action responses only to matching row/review generation. Navigation/reload restores durable outcomes from the server without resubmitting a merge.
- Keep native keyboard activation, visible focus, disclosures and recheck access usable across updates. Verify 1280px and 390px representative viewports, both system preferences (board remains fixed dark), long identifiers and text enlargement.
- Update operator guidance with host fallback, recheck and pending-closeout meanings. Clearly identify simulator-only success as orchestration evidence, not stock host capability.

## Implementation guidance and ownership
Own the scoped card controls/styles, shared review projections/serialization and response presentation needed to integrate the delivered backend. Begin with cascade/war_room/static/war_room.js buildRow, cascade/review.py feature_review_views and _epic_recovery_projection, and cascade/war_room/review_routes.py handle_post_review_merge/handle_post_review_recheck. Reuse existing row controls, tokens, registry and backend acceptance gates; keep transient focus/request state local to the current row. Backend adapter refusal implementation/evidence belongs to feat_071_001; route defects to this Feature rather than weakening it.

Reconcile the committed proposal in cascade/war_room/DESIGN.md (REQ-WARROOM-MERGE-001, DEC-WARROOM-MERGE-001) and cascade/DESIGN.md shared review boundary against actual code. Own native cascade-dashboard-code and cascade-war-room-http-code updates for significant new helpers, source paths/symbols, relationships and workspace.contract.json. Keep true declaration kinds, component ownership, navigable context/container/component/Code paths and existing render bounds. Use the Feature diagram inventory; give concrete no-change reasons for unaffected levels. Designs describe current behavior without delivery history; put implementation chronology in Task evidence.

## Focused verification
Drive existing card/browser tests through actual UI code and routes with controlled responses. Hold a stale board response across a newer confirmation; return old-generation action results before and after a new generation; verify no regression or wrong-row action. Cover host fallback on both tiers, external merge then recheck, confirmation while closeout remains blocked, navigation/reload, unavailable capability, queued and lost response states with scripted host fixtures. Do not perform live merges. Reuse backend tests rather than duplicating adapter certification.

Apply the scoped UI adapter with verified approved local inputs, explicit staged product/visual context, source identities, rendered before/after evidence, self-review and focused checks. Record the exact candidate SHA and all material findings/dispositions for the separate verifier. Run source-contract validation and applicable focused tests; record design/model review and remaining limitations. Do not represent simulator success as live adapter success.

## Out of scope
Visual redesign, new host capability, new persistent client delivery state, dependency installation, and direct lifecycle completion from the browser.

## Skills

- skills/ui-design/SKILL.md
