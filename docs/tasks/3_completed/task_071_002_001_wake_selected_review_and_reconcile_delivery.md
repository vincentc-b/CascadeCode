---
id: task_071_002_001
title: Wake selected review and reconcile delivery
tier: task
status: completed
parent: feat_071_002
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: d92ade95d739d7f919cca9e96b5cf83c02bf1171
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
# Wake selected review and reconcile delivery

## Parent Feature

[feat_071_002](../../features/2_active/feat_071_002.md)

## Depends on

None.

## Objective

When Merge or Recheck confirms that the current registered Feature or Epic review merged, wake its existing completion controller without waiting for the periodic review clock. Complete the handoff through Boss, stack reconciliation and eligible dispatch. Follow the owning Feature specification and shared cascade/DESIGN.md#operator-merge-and-delivery-confirmation (REQ-REVIEW-MERGE-001).

## Observable outcomes

- Accept the registered owner, route, generation and normalized host observation from the observation producer. Reject superseded evidence before delivery effects. Both direct merge confirmation and an external merge followed by Recheck enter the same reconciliation path as scheduled recovery.
- Host confirmation alone does not mark work delivered. Preserve remote history, CI, acceptance and upstream integration gates. A closed, unmerged review never completes delivery; a stacked landing remains pending until upstream integration is verified.
- Recheck affected stacks, wake eligible dependents, start Epic review preparation after its last Feature completes, and run normal Boss closeout after an Epic merge. Preserve approval, dependency, capacity and single-writer gates.
- Persist host disposition separately from delivery receipts and expose stored closeout step and responsible blocker owner to the card projection. Document the producer/consumer contract for the card team. Board reads make zero host requests.
- Restart or replay of the same observation resumes unfinished follow-up and produces one set of receipts, completion events and eligible dispatch effects. A failure after receipt persistence must not lose required downstream effects.
- An immediate selected-review wake incurs no host queries or dispatch for unrelated owners, including an unrelated registered review and an unregistered completion candidate. Necessary affected-stack/dependency/parent follow-up is allowed. Preserve the existing sparse background request budget.

## Implementation guidance

Reuse existing lifecycle ownership and durable receipts; avoid a second completion state machine. Inspect cascade/automation.py:poll_reviews and _due_reviews, cascade/completion_reconcile.py:reconcile_completion and reconcile_completion_with_prompts, cascade/review.py review observation/completion helpers, cascade/stacked_dispatch.py:reconcile_stacked_native_retargeting, cascade/boss/rollup.py and cascade/boss/epic_complete.py, plus dispatch/event consumers.

Current owner_id and review_ids paths differ: owner_id does not pass shared observations to Feature reconciliation, Epic owner selection needs inspection, and review_ids filtering can admit unregistered candidates. Treat these as inspection pointers, not a mandated implementation. Coordinate the observation seam with the existing producer contract; report any unavailable prerequisite to the Feature team instead of inventing a competing host submission path.

## Verification

Start before the observation and drive the real controller with periodic polling held back. Cover Merge confirmation and scripted external merge + Recheck. Observe durable receipts, events, stack state and eligible dispatch rather than calling only a final completion handler. Reuse/extend tests/boss/test_completion_wiring.py, tests/test_stacked_review_recovery.py and tests/lifecycle/test_single_review_epic_closure.py as appropriate.

Exercise a stacked landing awaiting upstream integration, the last Feature in an Epic, an Epic merge, closed-unmerged and stale-generation evidence, and an interrupted closeout resumed after restart. Control response order and failure boundaries. Repeat observations and count effects and host calls, including unrelated registered and unregistered candidates. Verify the card progress projection is read-only without host I/O and rerun existing sparse-poll budget coverage. Record actual commands/results and any remaining limitations.

## Architecture and documentation

This Task owns reconciliation of implementation documentation and native Code coverage for this slice:
- cascade-watchdog-code: observation-to-targeted-wake entry (intended entry beside automation.poll_reviews or the existing review controller), existing poll_reviews/_due_reviews and review observation anchors.
- cascade-boss-code: reconcile_completion[_with_prompts], Feature/Epic completion, persisted receipt and downstream follow-up relationships.
- cascade-supervisor-components and cascade-team-components: Watchdog/Boss/team handoff and ownership; update only changed relationships.
- Owning designs: cascade/DESIGN.md shared review contract, cascade/watchdog/DESIGN.md scheduling/recovery, cascade/boss/DESIGN.md delivery and follow-up; reconcile the progress interface with cascade/war_room/DESIGN.md without implementing card UI.

The existing cascade-landscape and cascade-context retain the same operator, Git host and responsibility boundaries; cascade-containers retains the same service and persistence boundaries. Confirm these no-change conclusions against the final diff.

For each significant new entry point, add a native custom Code node to its owning component with real sourcePath/sourceSymbol, correct declaration kind, cascade.parent and stable semantic identity; synchronize model.dsl, views.dsl and workspace.contract.json under architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5. Document normal execution, receipt ownership, interrupted follow-up and restart behavior. Keep architecture free of delivery-history attribution.

Validate source contracts and local rendering through repository tooling. Verify context → container → component → Code, Level up, deep-link restoration and representative pinned-source opening; check stale symbols/ownership, warm artifact reuse and unchanged render bounds. Reuse existing architecture journeys where applicable. Record actual evidence and gaps; rendering alone is insufficient. Do not rewrite accepted snapshots or bypass revision-pinned architecture publication.

## Out of scope

Host merge submission/admission implementation, card UI styling, global polling redesign, new approval gates or a new scheduler. Report concrete interface or scope blockers through the owning Feature workflow.

## Skills

- skills/design/SKILL.md
