---
id: feat_066_002
title: Reconcile managed stack divergence and preserve published delivery
tier: feature
status: completed
parent: epic_066
children:
- task_066_002_001
- task_066_002_002
- task_066_002_003
- task_066_002_004
- task_066_002_005
depends_on:
- feat_066_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: b5cb6fbc6de91e3d48b6f05dc6a823354833bb0a
created: '2026-12-25'
updated: '2026-12-26'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: cfb3b14d6ae2476bb6a6d6247458fe32d0badf78
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7834c7b2662b98a241ffe467b57450bc268a4d6d30b32fb14139eb57f272a457
approved_at: '2026-12-25T23:36:22.815532+00:00'
---
# Reconcile managed stack divergence and preserve published delivery

## Parent Epic

epic_066

## Scope

Scope: reconcile lifecycle-only movement in managed Feature stacks, including a predecessor advancing after a dependent activates. Require one covering base with both histories, exact tree, canonical documents, Task receipts, review identity and every declared dependency. Complete a four-Feature mock journey through Task delivery, publication interruption and closeout; refuse product conflict, missing authority, active writer or dirty work with affected heads, owner and prerequisite. Architecture: reconcile cascade-teams-code, cascade-workspace-code, cascade-task-code, cascade-feature-code and cascade-watchdog-code; exact symbols, source contract and owning designs. Mint implementation and independent end-to-end verification Tasks before dispatch.

## Data structures

- The existing FeatureDispatchSelection and persisted dispatch record identify the selected predecessor branch, activation base, and any accepted merge. Reconciliation evidence must pin source, predecessor, dependent, and Epic heads; their unique covering base; the exact candidate tree; canonical lifecycle document paths and identities; Task receipt set; original review identity; and every declared dependency. Do not turn a stale observation into authority.
- Use the existing integration worktree registration, Task delivery receipts, review registry, and lifecycle lock as authorities. A retry re-reads them and returns the same verified result or a typed refusal with affected heads, accountable owner, and next prerequisite.

## API contracts

- Workspace: [inspect_branch_synchronization](../../../cascade/workspace/branch_synchronization.py), [update_integration_branch](../../../cascade/workspace/branch_synchronization.py), and [merge_exact_lifecycle_candidate](../../../cascade/workspace/branch_synchronization.py) own read-only classification and exact guarded branch movement. The implementation task may add one narrow managed-stack adapter. It must require a registered clean checkout, idle writer, current branch and owner, one covering base with both histories, a materialized exact tree, and a valid physical board before any ref move. Changed heads or a product conflict refuse without overwriting work.
- Teams and Watchdog: [reconcile_team_delivery](../../../cascade/watchdog/team_delivery.py) and [plan_feature_dispatch](../../../cascade/stacked_dispatch.py) observe the same current stack. A lifecycle-only wait may request the Workspace adapter through the existing accountable owner; admission rechecks dependencies, approval, review identity, provider readiness, and active writer. No broad automatic merge authority is inferred from a passing dependency projection.
- Feature and Task: [prepare_feature_publication](../../../cascade/feature/publication.py), [validate_feature_publication](../../../cascade/feature/publication.py), and [reconcile_completed_task_delivery](../../../cascade/task/action_recovery.py) retain the validated Task receipts and published prefix. Publication pins the covering base and exact target/source pair, then rechecks review identity and lease. Interruption resumes from durable evidence without duplicating a Task or moving the original review to a new identity.
- Refusals identify the observed source and target heads, owner, prerequisite, and affected path or work ID when known. Missing authority, active writer, dirty checkout, product conflict, ambiguous base, invalid board, changed dependency, and stale review identity remain separate outcomes.

## Logic flow

```mermaid
flowchart TD
  A[Observe registered stack and current dependencies] --> B{Clean idle owner and exact heads?}
  B -->|No| R[Return owner, heads and prerequisite]
  B -->|Yes| C{One base covers both histories?}
  C -->|No| R
  C -->|Yes| D[Materialize exact candidate and scan canonical documents]
  D --> E{Tree, receipts, review and dependencies valid?}
  E -->|No| R
  E -->|Yes| F[Recheck heads and guarded branch update]
  F --> G[Task delivery and Feature publication]
  G --> H{Review and lease still current?}
  H -->|No| R
  H -->|Yes| I[Resume or close out from durable evidence]
```

## Task breakdown
- task_066_002_005
- task_066_002_004
- task_066_002_003
- task_066_002_002
- task_066_002_001

1. **Managed stack classification and guarded update (implementation).** Own Workspace branch synchronization and Teams observation. Reconcile lifecycle-only divergence, including an earlier predecessor advancing after dependent activation. Prove unique covering ancestry, both histories, exact candidate tree and physical board. Fence clean registered checkout, active writer, authority, current heads, dependencies and review identity. Return typed refusal details without moving refs on failure. Update cascade/workspace/DESIGN.md, cascade/DESIGN.md, the model and native cascade-workspace-code / cascade-teams-code nodes for actual symbols.
2. **Task receipts, Feature publication and Watchdog resume (implementation; depends on 1).** Preserve all declared dependencies and completed Task receipts across the reconciled base. Publish one validated Feature history with existing review identity, source lease and exact target; recover after interruption without duplicate publication. Wire bounded Watchdog re-observation to the guarded result, preserving ordinary approval and writer gates. Update cascade/task/DESIGN.md, cascade/feature/DESIGN.md, cascade/watchdog/DESIGN.md, model and native cascade-task-code / cascade-feature-code / cascade-watchdog-code nodes for actual symbols.
3. **Independent four-Feature mock journey (verification; depends on 1 and 2 delivery).** From the delivered candidate revision, exercise Task delivery, later predecessor advance, publication interruption/restart and closeout for four dependent Features. Assert unique covering base, exact trees, canonical documents, all dependencies and receipts, preserved review identities and one publication. Independently inject product conflict, missing authority, active writer and dirty checkout; assert affected heads, owner and prerequisite, no mutation, then successful authorized retry. Report any material finding to the implementation owner before recommending completion. Verify model source contract, local render, context → container → component → Code Explore, Level up, deep link and pinned source for the five affected Code views.

4. **Receipt authority correction (implementation; depends on 2).** Task 3 found that a completed Task with missing `queued_merge.metadata.final_validation` can enter publication as a null receipt. Task 4 must refuse missing or invalid completed Task receipts before first publication and after review registration, including renewed preparation, validation, checkpoint and normalization recovery. It must preserve the original review identity, target and exact Task receipt set without ref or review writes on refusal, then permit one continuation after authoritative receipt restoration. Reconcile the owning Task/Feature designs and native Code views for changed symbols.
5. **Independent receipt and restart verification (depends on 3 and 4).** Task 5 reruns both real-Git receipt reproducers before first preparation and after review registration, then the affected four-Feature journey against delivered repair code. It checks missing, invalid and restored receipts across restart, with refusal before writes, original review target and identity, and one authorized continuation without duplicate model calls, reviews, ref moves or branch updates.

### Diagram impact inventory

| Level / view | Owning design and source anchors | Proposed update and verification |
|---|---|---|
| Landscape / cascade-landscape; context / cascade-context | cascade/DESIGN.md; same people, Git host and supervisor | No new actor or external dependency in this scope. Recheck unchanged boundaries against the mock journey. |
| Containers / cascade-containers | cascade/DESIGN.md; existing supervisor, Git repository and local state | No new process or data store. Recheck persistence and restart against current owners. |
| Components / cascade-supervisor-components, cascade-team-components | cascade/DESIGN.md and child designs | Reconcile Teams, Workspace, Feature, Task and Watchdog collaboration only where the implemented call path changes. |
| Code / cascade-teams-code, cascade-workspace-code | cascade/DESIGN.md, cascade/workspace/DESIGN.md; reconcile_team_delivery, inspect_branch_synchronization, update_integration_branch, merge_exact_lifecycle_candidate | Task 1 maps exact new and changed symbols with declaration kinds, cascade.parent, cascade.sourcePath and cascade.sourceSymbol; validate source contract and navigation. |
| Code / cascade-task-code, cascade-feature-code, cascade-watchdog-code | cascade/task/DESIGN.md, cascade/feature/DESIGN.md, cascade/watchdog/DESIGN.md; publication_task_receipts, stack_publication_evidence, prepare_feature_publication, validate_feature_publication, dispatch_feature | Task 2 maps delivered collaborators. Task 4 owns completed receipt revalidation before and after review registration, changed declarations, source contract and pinned Task/Feature Code nodes; Task 5 independently verifies Explore, Level up, deep link and source opening. Watchdog changes only if its caller contract changes. |
| Behavior | Workspace, Feature, Task and Watchdog designs | Tasks 1 and 2 reconcile normal execution and restart. Task 4 owns prewrite completed receipt refusal at initial preparation and after review registration, plus restored receipt retry in the Task/Feature designs; Task 3 traces the original mock journey and Task 5 independently repeats the affected journey after repair. |

### Architecture proposal and planning review

The [managed stack architecture proposal](_planning/feat_066_002_architecture_proposal.md) records the source-linked boundaries, execution and restart traces, and full C4 impact inventory. The planning review examined `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/task/DESIGN.md`, `cascade/feature/DESIGN.md`, `cascade/watchdog/DESIGN.md`, the pinned model, views and source contract. The current designs and views describe the existing owners and recovery gates; no baseline code or interface changed in this planning turn, so no current-design or model edit is warranted. The implementation Tasks own exact symbol, diagram and design reconciliation against their delivered diff. The independent verification Task checks the full four-Feature journey and native Code navigation. Local proposal links resolve, `git diff --check` passed, and the C4 source contract validated 27 views. A rendered navigation check and product behavior proof remain delivery acceptance evidence. The receipt correction stays inside the existing Task receipt and Feature publication components: no actor, container, store or component owner is added. The current Task design accurately records the null receipt reader; Task 4 must replace that statement and update the Task and Feature Code views against its delivered guard. Task 5 rechecks the affected navigation and refusal/restart path.

## Risks & upward questions

The completed Task receipt gaps found by the independent journey were corrected and independently rechecked. No open Feature blocker is recorded.

## Decision log

None yet.

## Closeout

Completed child work: `task_066_002_001` (Prove and reconcile managed Feature stack histories), `task_066_002_002` (Preserve Task receipts and publish reconciled Feature history), `task_066_002_003` (Independently verify the four-Feature stacked delivery journey), `task_066_002_004` (Reject missing completed Task receipt before Feature publication), `task_066_002_005` (Independently verify completed Task receipt refusal and resumed publication).

Closeout review: `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/task/DESIGN.md`, `cascade/feature/DESIGN.md`, and `cascade/watchdog/DESIGN.md` were reviewed against the integrated implementation and final verifier. Task and Feature designs describe the receipt refusal and restart flow; the remaining boundaries require no further change because the final Task changed only the real-Git verification fixture. The five assigned native Code views and 27-view source contract were checked during child reviews; the Task/Feature source contract passed 196 tests. The focused four-case stacked-delivery test passed after the final merge. The independent verifier rechecked missing and restored receipts, original review identity, and one restart continuation. The integration checkout was clean at closeout. No unresolved design or C4 gap was reported.
