---
id: task_071_003_002
title: Independently verify the operator journey
tier: task
status: completed
parent: feat_071_003
children: []
depends_on:
- task_071_003_001
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: b30f0f535d534f1d1457272e7340491f1bbb7928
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
# Independently verify the operator journey

## Parent Feature

[feat_071_003](../../features/2_active/feat_071_003.md)

## Depends on

- task_071_003_001

## Objective
Independently verify the delivered card implementation against the Feature plan, Epic dec_002 and REQ-WARROOM-MERGE-001. Start from the delivered implementation candidate SHA after task_071_003_001 completes. Record the tested SHA and ensure final findings apply to the current candidate.

## Observable acceptance
- On both Feature and Epic cards, actual destination and registered host review link are inspectable. Stock GitHub/GitLab fallback explains that Cascade cannot guarantee the inspected destination branch and commit during submission. Recheck now remains accessible after merging at the host.
- A host-confirmed merge is visible while Cascade closeout is still pending, with current step and blocker owner. Delayed board refresh or stale action results never regress confirmed outcomes or affect another generation/row.
- Stacked Feature, last Feature and Epic journeys retain correct destination and completion semantics. Closed without merge never completes delivery.
- Keyboard users can inspect, activate and recheck without losing meaningful focus; long destinations, controls and status remain readable at representative 1280px/390px widths, text enlargement and both system preferences. Follow the documented fixed-dark board convention.
- Operator guidance and closeout explicitly identify simulator-only success as orchestration evidence. Backend stock adapter refusal evidence is owned by feat_071_001; do not claim a live guarded submission capability.

## Independent verification scope
Use real browser UI, actual HTTP routes and the real controller with scripted host responses/local repositories. Start before the trigger, keep scheduled polling held back, observe external merge then activate Recheck now and verify scoped reconciliation/persisted effects without another operator action. Cover changed revision/target, policy refusal, queue admission, lost successful response, delayed board refresh, navigation away/back, reload, restart/recovery and repeat observations. Assert no duplicate submission/completion event; use observable synchronization, not fixed sleeps. No live merges.

Apply skills/ui-design/SKILL.md with verified pins, explicit staged PRODUCT.md and cascade/war_room/UI-DESIGN.md, actual card/styles, shape context as needed, independent critique/rubric and technical audit guidance. Preserve qualitative findings independently of advisory detector output until synthesis. Record effective skill identity, actual commands/context diagnostics, rendered evidence and limitations. Treat SWE self-review as input rather than independent proof.

Own focused verification fixtures/tests and evidence. Report implementation defects to the Feature team with reproduction, user impact and disposition; do not silently patch implementation in this verification Task. Re-run material fixes against the new delivered revision.

## Architecture verification and documentation
Review the full Feature diagram impact inventory and final diff. Verify context → containers → cascade-war-room-components → cascade-dashboard-code/cascade-war-room-http-code, Level up, deep-link restoration and representative pinned source nodes. Trace buildRow, feature_review_views/_epic_recovery_projection, handle_post_review_merge and handle_post_review_recheck through normal fallback/observation and failure/reload paths. Check significant new symbols, kinds and component ownership against source, and stale renamed/deleted anchors in isolated fixtures.

Own cascade-delivery-components/cascade-delivery-code reconciliation for significant new scripted-journey entry points, matching native Code elements/relationships in model.dsl and workspace.contract.json, and the owning DESIGN.md test-only boundary. Do not invent deployed containers for test helpers. Verify warm artifact reuse, no per-view process startup and retained render bounds; report measured evidence rather than a latency promise. Validate source contract, use the supported pinned local renderer and verify actual UI navigation; a successful render alone is insufficient. Do not rewrite accepted snapshots or bypass revision-pinned publication.

## Closeout
Record candidate SHA, commands/results, rendered states, events/persistent effects, design paths and view keys reviewed, concrete no-change reasons and gaps. Each material finding needs a fix with fresh evidence or explicit owning-review disposition. Separate fixture/simulator evidence from stock adapter evidence and disclose any unverified case. Provide the Feature team enough evidence to review the combined outcome once before publication.

## Required delayed-board scenario
Hold an older board response before the external merge. Activate Recheck now and wait until the selected card visibly shows host confirmation alongside pending Cascade closeout; then release the older response and verify both facts survive on that card. The registry remains the durable state owner.

Present the destination as last inspected and use the registered review link for current host state. Label successful in-card submission evidence as scripted orchestration evidence.

## Skills

- skills/ui-design/SKILL.md
