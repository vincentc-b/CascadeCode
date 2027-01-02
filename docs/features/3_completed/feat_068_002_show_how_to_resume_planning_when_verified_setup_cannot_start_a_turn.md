---
id: feat_068_002
title: Show how to resume planning when verified setup cannot start a turn
tier: feature
status: completed
parent: epic_068
children:
- task_068_002_001
- task_068_002_002
- task_068_002_003
- task_068_002_004
depends_on:
- feat_068_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: c912ffb2d6a1f8dd17257395a504c845cb8cf469
created: '2027-01-01'
updated: '2027-01-02'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: high
  feature_architect: medium
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: b93d74668353cbdbe4b93ac9c72ded91beaa5964
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:25c76bd1fde381099d2120844bb90f4bbf1df58e8c2c2c6ba7e8baf0af6ab5bf
approved_at: '2027-01-02T02:55:21.660117+00:00'
---
# Show how to resume planning when verified setup cannot start a turn

## Parent Epic

epic_068

## Scope

Close the remaining recovery and architecture findings from Epic integration revision c4b4ba145. In the ordinary Dependencies panel, report what happened to consent, verification and planning when the approved setup succeeds and the planning dispatcher declines the turn during drain. Use the existing local operator and retry mechanisms. Preserve the single action on the normal path and the original Feature’s completed delivery.

## Acceptance criteria

- Start before the approval click, interrupt planning admission after successful verification and observe the real controller return a retry requirement with zero planning turns. On both board and plan, make the missed handoff and available next action clear. Check this separately from a successfully queued turn. Use the shared panel and the UI-design skill for implementation and independent verification.
- After admission returns, use the ordinary page to recover. Check the saved approval and setup count, observe the next planning turn, and cover reopening the page. Exercise the production entry point with controlled installer and provider results. Reuse the completed Feature’s direct and forwarded success evidence where the product behavior is unchanged.
- Reconcile the repair, recheck, manual-audit and operator-answer descriptions in the War Room, Workspace and covering designs with local operator attribution. Trace the Epic controller to the graph worker and its durable handoff receipt in the affected native Code views. Keep source bindings and publication evidence pinned to the reviewed candidate. Preserve external authentication, explicit scope and agent restrictions.

## Data structures

Use current installation bindings, canonical readiness and the existing action-scoped handoff receipt. A ready projection alone cannot establish queue acceptance. After reopening, offer safe replay for the current verified scope when handoff is uncertain. Only a confirmed decline warrants a definite refusal message.

## API contracts

POST /api/approve_dependency_installations carries the reviewed Epic, manifest revision and selected bindings. Read continuation.ready and planning_status together. Both queued and retry_required can have planning_resumed=false. Keep pending, submission, verification failure and lost replies distinguishable. Revalidate the displayed scope on retry.

## Logic flow

```mermaid
flowchart TD
    Consent[Explicit approval] --> Verify[Inspect and verify authorized setup]
    Verify -->|Ready| Admit{Planning admission}
    Admit -->|Drain| Retry[Show saved approval and retry planning]
    Retry -->|Operator retries after drain| Verify
    Admit -->|Queued| Worker[Check receipt under graph lock]
    Worker -->|Missing| Turn[Hand off graph turn]
    Turn -->|Accepted| Save[Record receipt]
    Worker -->|Present| Stop[Skip duplicate]
```

## Architecture and verification plan

### Diagram impact inventory

Proposal 0a86ab6b57dafed99d4b8586077544528b024164 and covering text 3028b158d. Review architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{workspace.dsl,model.dsl,views.dsl,workspace.contract.json} with DESIGN.md, cascade/DESIGN.md and cascade/{war_room,epic,workspace,watchdog}/DESIGN.md. The Feature team owns the proposal, task_068_002_001 reconciles implementation and task_068_002_002 independently checks the result.

- cascade-landscape and cascade-context retain the same operator, systems and provider trust boundary. cascade-containers retains the loopback HTTP path, dispatcher process and repository state. No extra store or service. cascade-war-room-components and cascade-team-components retain Dashboard, HTTP, Epic and Workspace ownership. Check upward navigation and existing relationships.
- War Room owns cascade-dashboard-code (dependency_review_ui.js renderInto) and cascade-war-room-http-code (dependency_routes.py handle_installation_approval and server.py local_operator). Trace scoped approval to continuation feedback on both pages. Verify review_routes.py repair attribution and token-bound recheck, health_routes.py empty manual request and operator_requests.py explicit generation-bound answer. Cross-check Workspace submit_operator_answer and restart reconciliation, plus Watchdog observation limits. Existing observers and agent permissions keep their scopes.
- cascade-epic-code names cascade/epic/dependency_resume.py resume_dependency_bootstrap. Its cross-owner edge leads to cascade-workspace-code in cascade/workspace/kickoff.py through submit_dependency_planning and _run_kickoff. Inspect queue refusal, graph-lock replay and successful receipt touch. Keep nodes in their owning views. Update native symbols, kinds and contract for significant additions.
- Supplementary War Room approval and Workspace recovery diagrams explain when verification survives refusal. Epic owns inspection and recovery of interrupted setup. After acceptance before receipt persistence, a crash can replay the same message ID. Check duplicate suppression once durable.

### Experience and evidence

Use Operate mode for local operators on the board and /plan shared Dependencies panel. Follow skills/ui-design/SKILL.md with PRODUCT.md, cascade/war_room/UI-DESIGN.md and actual panel tokens. Reuse existing controls, density and accessible status conventions. Check desktop and narrow phone, light and dark, keyboard focus, live feedback, pending/disabled, long or incomplete review data, verification errors and stale scope. Record pinned inputs, offline context, rendered observations and limitations in work evidence. Use controlled setup and provider outcomes only.

Drive the real panel through approval, successful verification and a controlled drain before background submission. Require zero turns, visible saved approval and recovery, then reopen and retry to one turn with one setup. Compare queued separately. Reuse current direct and forwarded normal success. Record revision, actual controls, response, counts, receipts and dispositions. Validate source contract, supported render, component drill-down, Code navigation back and deep links, pinned sources, stale symbols and ownership failures, bounded cold and warm reuse. Keep accepted evidence intact and refresh publication references on movement.

## Task breakdown
- task_068_002_004
- task_068_002_003

- task_068_002_001 delivers the shared flow, regression coverage and candidate reconciliation.
- task_068_002_002 depends on task_068_002_001 and independently verifies that candidate with the same UI skill. Return material findings to the implementation owner and check corrections before publication.

### Planning review

Reviewed the pinned War Room parent and current operator and verification sections with Workspace, Epic, Watchdog and covering designs. The Epic receipt description matches the controller. Source validation passed for 27 views after removing a foreign include. The local renderer returned ready with the contract-declared source owner on the proposal. Browser navigation, final UI and source reconciliation require the delivered candidate.

## Risks & upward questions

Package review reports incomplete acquisition metadata. Existing verified tooling supports scoped work. Preserve the incomplete state in evidence. A volatile enqueue can be lost before pickup. Use the existing guarded replay path.

## Decision log

None yet.

## Closeout

Completed child work: `task_068_002_001` (Make declined planning recoverable from Dependencies on board and plan), `task_068_002_003` (Keep planning feedback visible through live board refreshes), `task_068_002_004` (Independently verify planning recovery and pinned architecture on the delivered revision). Reconciled child cancellations: `task_068_002_002` (Independently verify planning recovery and pinned architecture on the delivered revision).
