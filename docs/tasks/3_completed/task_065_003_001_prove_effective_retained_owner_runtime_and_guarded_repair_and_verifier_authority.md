---
id: task_065_003_001
title: Prove effective retained-owner runtime and guarded repair and verifier authority
tier: task
status: completed
parent: feat_065_003
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 1bc2b220cd58a6b9f3311d7571147e25c59b3ca1
created: '2026-12-24'
updated: '2026-12-24'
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
# Prove effective retained-owner runtime and guarded repair and verifier authority

## Parent Feature

[feat_065_003](../../features/2_active/feat_065_003.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Acceptance and scope: audit actual Epic/Feature registry, ordinary owner MCP transport, role gates, provider selection/sandbox, owned checkout, bounded sanitized scoped PR/check reads/fetch and credential/push capability distinctions. Prove one bounded-semantic owner session, substantial-change Task control and no new Task for mechanical work. Preserve integrated fixes. Current backend mint_task has repair_request_id/repair_verifier and separate reserve_repair_child slots, while advertised MCP schema omits both arguments; exercise actual invocation, not direct Python availability, and repair only demonstrated omissions. Verify distinct persisted verifier identity, implementation reservation immutable, role separation, exact delivered candidate/material requirements, refusal on missing/red verifier or changed relevant bytes, restart without duplicate assignment; use guarded skill assignment for any skin-in-scope work under existing policy (this Task is backend only).
Approval authority: trace exact original accepted approval mode/scope digest, current scope digest, retained marker/Closeout and admission/refusal. Integrated repair_task_authorized binds live generation, named/persisted reservation, original approved_at and authoritative introduction/event, but no independent accepted-scope/receipt comparison. Reproduce current three original-review Task-shaped parent-request, mandatory and advanced-target-conflict journeys via ordinary dispatch on pinned baseline; compare receipt and committed introduction. Only unchanged approved scope plus independently authenticated current repair authority for immutable child can authorize repair dispatch. Genuine changed scope requires normal renewal; missing receipt/provenance, stale or lost authority, wrong child or generation, changed material and unrelated ordinary dispatch fail closed across restart. No synthesized renewal, approved_at mutation, global exclusions, new authority migration or duplicate child. Route unproved wider mechanism to Feature Architect/Lead. Report exact causal disposition and supported prerequisite to Feature 002.
Files likely: cascade/agent/{mcp_wrappers,planning_sandbox,capability_contract,codex_cli,cli_common}.py; feature/{registry,mint,repair,readiness_evidence}.py; watchdog/dispatch.py; tier registrations and only relevant Task acceptance bindings. Focused production-path tests, including tests/test_late_repair_convergence.py and tests/feature/test_repair.py. Retain actual gate/claim/budget/stage evidence; script transport only.
Architecture: reconcile cascade/agent/DESIGN.md, cascade/feature/DESIGN.md, cascade/epic/DESIGN.md, cascade/task/DESIGN.md, cascade/watchdog/DESIGN.md and shared cascade/DESIGN.md interface; native cascade-agent-code, cascade-feature-code, cascade-epic-code, cascade-task-code, cascade-watchdog-code (repair_task_authorized, repair_event_authorizes, _dispatch_task), and missing team/supervisor component relationships. Landscape/context and containers use existing actors and supervisor/store boundaries. Trace actual normal, scope/refusal, lost-authority and restart flows. Update model.dsl/views.dsl/workspace.contract.json together, real source symbols/kinds and component ownership, validate source/link contract and render, verify context→container→component→Code, Level up, deep links, pinned source opening, stale symbols/ownership, artifact reuse and render bounds. Preserve scope and approved architecture gate; report evidence and gaps in Task closeout. Exclude leased publisher implementation (next Task), legacy publication provenance (Feature 002), convergence (Feature 004), live unapproved ref operations.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
