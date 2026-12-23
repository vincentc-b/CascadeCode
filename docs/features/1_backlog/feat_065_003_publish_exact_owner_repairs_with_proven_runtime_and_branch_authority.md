---
id: feat_065_003
title: Publish exact owner repairs with proven runtime and branch authority
tier: feature
status: backlog
parent: epic_065
children: []
depends_on:
- feat_065_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-12-22'
updated: '2026-12-23'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: medium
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
approved_at: '2026-12-23T15:29:03.188341+00:00'
---
# Publish exact owner repairs with proven runtime and branch authority

## Parent Epic

epic_065

## Scope

## Outcome
Ordinary retained Epic and Feature owners can repair conflicts or material required-check failures and publish the exact validated candidate to the original source branch using the production credential and policy path.

## Scope and acceptance
- Exercise real role/MCP registration, role gates, provider sandbox, owned checkout and retained owner with no remaining implementation Tasks. Prove scoped PR/check reads, bounded sanitized diagnostics, admitted fetch, conflict edits within allowed paths, project validation, commit and original-source publication.
- Audit cascade/agent/mcp_wrappers.py, planning_sandbox.py, capability_contract.py, codex_cli.py and cli_common.py; separate capability absence, missing credential and denied push. Prefer trusted scoped service publication when supervisor owns credentials; no credential text enters prompts, logs or War Room.
- Cover red tests and workflow/config failures, branch-unprotected mandatory Recovery contract policy, runner/transport failures, missing/skipped/cancelled/pending/stale runs, GitHub permission and ruleset refusals. Treat passive/unknown/external/approval evidence separately; never spend model calls on routine healthy or unchanged polling.
- Recheck current owner, action/review generation, scope, local cleanliness, remote source and actual target immediately before push. Use exact source lease and publish only the validated head; preserve original PR URL, discussion and existing approvals subject to forge policy. Do not write target, recreate PR or bypass rules.
- Exercise source/target movement during validation, competing writer, denied writes, unavailable checkout, failed final validation and crashes after validation or successful push before checkpoint. Reconcile a successful prior publication from fresh forge evidence without repeating the mutation.
- Reproduce Epic review conflict after another active Epic merges to configured trunk, with clean advancement control, retained completed children and original review. Finish repair/publication without operator shell; coordinate shared multi-Epic acceptance with Epic 070, while keeping this feature's recovery journey independently testable.
- Capture one authorized push to disposable GitHub review per distinct production credential/policy path needed for both owner types. The final acceptance must retain sanitized ref/review/head, actor, permission/denial and exact-head check evidence. If test refs/credentials or workflow permission are unavailable, report a specific external prerequisite; no fabricated live proof.

## Planned Task boundaries and architecture
1. Effective runtime/tool authority Task: actual Epic/Feature registry and MCP entry, source-linked cascade-agent-code, cascade-epic-code and cascade-feature-code; cascade/agent/DESIGN.md and tier designs. Integration tests must execute ordinary admission rather than infer tools from Python-call availability.
2. Exact leased publisher and crash recovery Task: cascade/team_review_recovery.py::resolve_owned_review_conflict, local_review_resolution_ready and publish_team_review_resolution; cascade/epic/review_recovery.py::publish_review_resolution, cascade/feature/review_recovery.py::publish_review_resolution; cascade/review_health.py::retry_review_health and cascade/review_validation.py::validate_exact_merge_candidate. Own cascade-teams-code, cascade-epic-code and cascade-feature-code and the shared cascade/DESIGN.md interfaces. Include real-Git concurrent-Epic scenario and scripted forge tests/test_review_recovery_journey.py and tests/test_review_rebase.py.

## Accepted-scope reconciliation and ownership

Planning baseline: main `0b7d43119`, integrated by `bd543c5f2`. Preserve this Feature identity and dependency order. Retain merged runtime fixes and prove remaining gaps through ordinary role/tool admission before implementation.

- Extend the effective-runtime Task to support the retained Epic/Feature owner's bounded semantic repair session selected by Feature 001, within the existing durable review action and exclusive checkout. No new Task/Feature planning round solely for branch reconciliation. Substantial implementation and risk-required independent execution retain normal Task/approval routes.
- Extend that Task with durable independent acceptance assignment during active repair. Reproduce `_mint_repair_action`, `_mint_task` and `reserve_repair_child` refusing a second verifier specification after the immutable implementation reservation. Provide a supported owner tool path that preserves the implementation reservation, original review/request, role separation and separate verifier identity. Bind verification to the exact delivered candidate and relevant material inputs; changed relevant bytes invalidate it, restart rejoins it. Do not substitute Watchdog post-merge CI for pre-human-review independent product acceptance. Feature 004 independently exercises both successful and failed verifier outcomes.
- For UI-scoped implementation and independent verification, the Feature team must pass `skills: ["skills/ui-design/SKILL.md"]` to guarded Task minting and inspect persisted metadata, mirrored Skills text and available worktree skill. If tools/assignment are refused, report the exact blocker through the owning workflow; never rewrite the implementation reservation or waive required acceptance.
- The leased-publisher Task consumes the same durable action from mechanical or owner repair and publishes only its exact validated source once. Recheck lease, candidate, review generation, scope, ownership and all material acceptance prerequisites immediately before publication/readiness. A changed acceptance obligation routes to scoped independent Feature/Epic review under the accepted Epic 061 model; unchanged relevant evidence can be reused with proof. Required forge checks and human approval/merge remain separate.
- Add production-path tests for zero-turn mechanical publication and one-session bounded semantic repair; preserve the substantial-change Task control. Cover changed inputs, independent acceptance missing/red, lost authority, movement, competing writer and interruption at every durable stage. Feature 004 owns end-to-end latency/audit evidence.
- Runtime/assignment Task owns `cascade-agent-code`, `cascade-feature-code`, `cascade-epic-code`, `cascade-task-code` and relevant component edges; inspect `cascade/feature/repair.py::reserve_repair_child` and actual Task minting/role gates before selecting new symbols. Publisher owns `cascade-teams-code` and tier wrapper views. Reconcile Agent/Feature/Epic/Task/shared designs and source contracts, including assignment persistence and failed-verifier recovery.

## Shared delivery contract

Implement only the assigned slice of the owning Epic brief. Reuse the existing action ledger, registry, single-writer claims, finite incident/validator budgets, scoped provider/service operations and approved checks. A refreshed observation is evidence, never approval to push or reopen accepted work. Preserve original review URL, accepted history, completed Tasks, unrelated paths and operator checkout.

Before Task dispatch, the Feature Architect must publish revision-pinned DESIGN.md and C4 evidence. Feature planning must mint named Tasks for the implementation boundaries below and copy their architecture acceptance criteria. Those Tasks own new native Structurizr Code declarations with real sourcePath/sourceSymbol, declaration kind and component ownership; no speculative symbols or separately deployed module boxes. Reconcile model.dsl, views.dsl and workspace.contract.json together. Verify normal execution and failure/restart from source, context → container → component → Code, Level up, deep links and pinned source opening. Check renamed/deleted anchors, warm artifact reuse and unchanged render bounds. Record measured evidence and gaps in work records.

Run focused real-Git journeys and production-path integration checks. Script only forge/provider transport and deterministic evidence; do not replace admission, ownership, repair, candidate validation, rollup or publication with success stubs. Do not install dependencies or mutate live GitHub refs without current exact authority.

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

Implementation remains unapproved. Feature planning must assess current-main fixes, name exact implementation/independent verification Tasks and reconcile architecture before dispatch. External live-ref/credential authority and any unavailable UI evidence remain explicit acceptance prerequisites.

## Decision log

None yet.
