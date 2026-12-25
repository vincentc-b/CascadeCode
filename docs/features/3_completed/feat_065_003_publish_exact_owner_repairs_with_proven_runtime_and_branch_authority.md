---
id: feat_065_003
title: Publish exact owner repairs with proven runtime and branch authority
tier: feature
status: completed
parent: epic_065
children:
- task_065_003_001
- task_065_003_002
- task_065_003_003
depends_on:
- feat_065_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 834c95b61d501080cc22a600bf4284ec968bf11b
created: '2026-12-22'
updated: '2026-12-24'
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

Reuse the canonical Feature repair action, approval receipt, authority event, immutable implementation and verifier reservation, exact candidate and validation receipt, incident claim/budget and original review. Current checkout `92f9d78fe40944a635c3d6bd73b5c52e4ea55ff8` contains the source-equivalent `repair_task_authorized` fallback from `fe822f7da` via the completed predecessor. Keep ordinary scope-mode/exact-mode approval semantics. Compare the saved accepted scope digest with authenticated pre-introduction material and current material after accounting only for the exact authorized lifecycle introduction. Missing provenance, a material scope difference or lost authority must refuse. No automatic receipt renewal or broader scope exclusion. Reuse the separate persisted verifier reservation; bind it to the exact delivered candidate and all relevant material inputs.

## API contracts

Runtime Task owns actual Epic/Feature registry, MCP schema and guarded dispatch, including repair request and verifier arguments reaching `_mint_task`, `_mint_repair_action`, `reserve_repair_child`, `repair_task_authorized` and `_dispatch_task`. The existing backend supports `repair_verifier`; the advertised `mint_task` schema omits both repair arguments. Trace the real owner call, prove refusal or success and change only remaining gaps. The `repair_task_authorized` fallback checks the live action, original timestamp, direct named/persisted child, event and introduction, but has no direct comparison against the accepted scope receipt or later material changes. Verify positive and negative controls against actual source and receipt mode before correcting. Preserve named legacy continuation only within its existing authorized contract. Publisher Task owns exact local resolution, validation and lease publication through tier wrappers and shared service. Independent verification Task executes the delivered integrated candidate via production entry points, records exact candidate/authority/check evidence and dispositions, and routes proven defects to the owning Task.

## Logic flow

```mermaid
flowchart TD
  A[Retained owner and exact review action] --> B{Authority, accepted scope and current pins proven?}
  B -->|No| R[Typed refusal or existing approval route]
  B -->|Yes| C{Admitted repair lane}
  C -->|Mechanical| P[Exact validation and scoped publisher]
  C -->|Bounded semantic| O[One scoped owner session]
  C -->|Task-shaped| T[Immutable reserved implementation Task]
  T --> V[Distinct verifier bound to delivered candidate]
  O --> P
  V --> P
  P --> L{Fresh authority, acceptance, source lease and target match?}
  L -->|No| R
  L -->|Yes| H[Original source publication and durable receipt]
  H --> J[Restart reconciles fresh exact forge evidence]
```

## Task breakdown
- task_065_003_003
- task_065_003_002
- task_065_003_001

Planned sequence: effective runtime and guarded repair/verifier authority; exact leased publisher and crash recovery; independent integrated production-path verification. Architect must publish pinned proposal prior to execution. No extra corrective Task for predecessor history/provenance or Watchdog convergence.

## Risks & upward questions

Architecture proposal/signoff remains outstanding before Task execution. Diagram-impact inventory: landscape/context unchanged (same actors, forge and responsibility boundary); containers unchanged (existing supervisor, provider, repository and durable action ledger); `cascade-team-components` and `cascade-supervisor-components` verify existing Agent/Feature/Epic/Task/Watchdog/shared-team edges support guarded assignment/publication; update only missing collaborator edges. Runtime Task owns `cascade-agent-code`, `cascade-feature-code`, `cascade-epic-code`, `cascade-task-code`, and `cascade-watchdog-code` (`repair_task_authorized`, `repair_event_authorizes`, `_dispatch_task`), with Agent/Feature/Epic/Task/Watchdog and shared designs. Publisher owns `cascade-teams-code`, tier wrapper views and shared/tier designs; trace `resolve_owned_review_conflict`, `local_review_resolution_ready`, `publish_team_review_resolution`, `retry_review_health`, `validate_exact_merge_candidate` and registered wrappers. Existing Feature repair flow, approval evidence and bounded delivery sections, shared owned review resolution and Watchdog authority flow reviewed against current source. Reconcile supplementary normal, refusal and crash/restart sequences with actual persistence and owner boundaries; validate model/views/contract, source symbols/kinds, local render and context-to-Code/Level up/deep links/pinned source UI navigation with warm reuse bounds. Architect owns proposal and review before execution; Tasks own final source/diagram reconciliation; independent Task verifies exact candidate. External live disposable GitHub ref/credential/workflow authority must be current and exact; report actual prerequisite if unavailable. The three parent-request, mandatory and advanced-target-conflict Task-shaped journeys must run with original approval unchanged and no fixture renewal. Separate Feature 002 legacy provenance and Feature 004 convergence remain their owners' responsibilities.

## Decision log

None yet.

- `dec_001` · 2026-12-24 · Feature Lead · **Task breakdown**
  Chose Retain the two approved implementation slices and add one dependent independent verification Task. Incorporate generation-bound approval/dispatch and verifier-tool admission into the runtime slice..
  Rationale: Integrated source contains prior repair authority and separate reservations. _scope_body retains repair introduction/Closeout and approval_evidence reports stale in existing production-path fixtures. repair_task_authorized checks the live action, timestamp, named or persisted child, event and introduction; it does not independently compare approved material scope or reject missing receipt. The backend exposes repair_request_id and repair_verifier but actual MCP schema omits them. Verify the exact gates and correct only proven gaps. Actual independent integrated journey evidence is still required.
  Honors: Epic routing dec_015/dec_016; unchanged approval and unrelated dispatch; no duplicate correction, no legacy provenance mechanism, no scope renewal or global exclusions; architecture publication before execution and independent product acceptance before human review..

- `dec_017` · 2026-12-24 · Feature Architect · **Architecture review**
  Chose Publish the guarded mint and verifier reservation design and native Feature Code proposal at d7ee369b6. Use the three existing Tasks and their recorded architecture acceptance criteria..
  Rationale: The Feature design and Code view now trace the locked Python mint, separate implementation and verifier slots, digest replay and refusal. The owner MCP schema omits both repair arguments. The dispatch fallback joins the live action, approved_at, event, owner and recorded introduction but lacks an independent comparison with approved material scope. Task 001 owns proving and closing these runtime gaps. Task 002 owns exact leased publication and interrupted-push reconciliation. Task 003 verifies the integrated candidate independently.
  Honors: Existing scope approval, parent review identity and child reservations. Preserve material-scope and provenance refusal. The scoped authority disposition is conditional on exact production journeys without fixture renewal..

- `dec_018` · 2026-12-24 · Feature Lead · **Independent acceptance and mandatory check restoration**
  Chose Withhold the mandatory Recovery contract restoration acceptance on candidate 7ce3174e8a239f6c1cbcdba27cf7bf45d08d2c44. Route the shared check-policy defect to Epic 065 for an accountable correction owner, with Task 002 providing the publisher contract and Task 003 preserving independent evidence..
  Rationale: Task 003 reported that replacing only the post-publication GitHub conclusion with skipped in test_normalized_epic_conflict_routes_once[True-False] still produced restored=True and a restored War Room projection. A direct current-run check confirmed that cascade/tracking.py normalizes skipped and neutral to success, and the normalization is present before the Task 002 merge. record_mandatory_check_restoration consumes normalized status after exact identity, policy and head checks. This locates the loss of execution evidence at the shared forge/policy boundary. Publication evidence alone cannot establish restoration. Require a fresh passing result for the original project-mandatory check, including known-empty forge policy. Retain the skipped negative and a true-success control on the corrected integrated candidate, and cover missing, pending, cancelled, stale and neutral outcomes while preserving forge-only and optional check semantics. The shared review evidence and Watchdog restoration contracts and existing cascade-watchdog-code nodes are the architecture reconciliation points for any correction.
  Honors: Existing Feature scope and approval, completed Task 002 delivery, verification-only Task 003, original review and exact publication safeguards. Retain the separate live GitHub authorization prerequisite and Feature 004 convergence boundary..

## Closeout

Completed child work: `task_065_003_001` (Prove effective retained-owner runtime and guarded repair and verifier authority), `task_065_003_002` (Publish exact leased owner repairs and reconcile interrupted publication), `task_065_003_003` (Independently verify integrated retained-owner authority and exact publication).
