# Managed stack reconciliation: architecture proposal

This is a planning record. The owning designs describe the current system;
implementation Tasks reconcile this proposal with delivered source and publish
the resulting design and C4 changes.

## Boundaries and authority

| Boundary | Current entry points | Proposed contract |
|---|---|---|
| Stack observation | [`plan_feature_dispatch`](../../../../cascade/stacked_dispatch.py), [`reconcile_team_delivery`](../../../../cascade/watchdog/team_delivery.py), [`dispatch_feature`](../../../../cascade/watchdog/dispatch.py) | Observe named source, predecessor, dependent and Epic refs together. A lifecycle-only divergence may reach the accountable Feature owner. Observation cannot grant merge, provider or publication authority; dispatch repeats its existing dependency, approval, review, provider and writer gates. |
| Physical reconciliation | [`inspect_branch_synchronization`](../../../../cascade/workspace/branch_synchronization.py), [`update_integration_branch`](../../../../cascade/workspace/branch_synchronization.py), [`merge_exact_lifecycle_candidate`](../../../../cascade/workspace/branch_synchronization.py) | Prove one covering base descending from the registered activation base, retaining both histories and the exact product tree. Materialize a private candidate, scan canonical board documents, then recheck registered clean checkout, owner, idle writer and every head under the lifecycle lock before moving a ref. |
| Task delivery | [`reconcile_completed_task_delivery`](../../../../cascade/task/action_recovery.py), [`retry_pending_task_merges`](../../../../cascade/task_rollup.py) | Rejoin existing durable Task receipts for the newly covered Feature history. A changed source/target pair requires the ordinary supervised revalidation; a receipt cannot authorize a different tree. |
| Feature publication | [`prepare_feature_publication`](../../../../cascade/feature/publication.py), [`stack_publication_evidence`](../../../../cascade/feature/publication.py), [`validate_feature_publication`](../../../../cascade/feature/publication.py), [`record_exact_candidate_proof`](../../../../cascade/review.py) | Preserve the original review generation, every declared dependency, validated Task trailers and exact target/source pair. Require authoritative final validation for every completed Task at initial preparation and every post-review preparation, validation and recovery entry. Recheck the source lease and review identity; interrupted publication resumes from Git and durable receipts without publishing twice. |

The Git refs and registered worktrees remain physical authority. Canonical board
documents, declared dependencies, Task receipt ledger and review registry retain
their existing owners. The candidate proof is derived for one observed set of
heads; it is not a new durable permission or a second receipt store.

## Execution, failure and restart

```mermaid
sequenceDiagram
    participant Watchdog as Watchdog and Teams
    participant Owner as Accountable Feature owner
    participant Workspace as Workspace guarded Git update
    participant Board as Canonical board scanner
    participant Delivery as Task and Feature delivery
    Watchdog->>Owner: Current stack wait with pinned refs
    Owner->>Workspace: Request exact lifecycle reconciliation
    Workspace->>Workspace: Prove one covering base and both histories
    Workspace->>Board: Scan private exact candidate
    alt Clean registered owner, idle writer, valid board and unchanged heads
        Board-->>Workspace: Candidate tree and canonical identities
        Workspace->>Workspace: Recheck authority and move exact ref
        Workspace-->>Owner: Result heads and tree
        Owner->>Delivery: Revalidate Task receipts and original review
        Delivery-->>Watchdog: Published or recoverable exact result
    else Conflict, missing authority, active writer, dirty work or changed evidence
        Workspace-->>Owner: Typed refusal with heads, owner and prerequisite
        Owner-->>Watchdog: Retain original action and wait
    end
    Note over Owner,Delivery: Restart rereads Git, board, receipts and review before retry
```

For a normal trace, a predecessor advances with lifecycle-only documents after
the dependent activates. The owner proves that one base covers the selected
predecessor and dependent histories, that the candidate tree and canonical
documents match, then continues the existing Task and Feature delivery action.
For a refusal trace, a product conflict or changed head prevents ref movement;
the response names the observed heads, accountable owner, affected path or work
ID and next prerequisite. Active writer, dirty checkout, missing authority,
ambiguous base, invalid board, changed dependency and stale review identity
remain distinct reasons. After interruption, the same action reloads physical
and durable evidence and either rejoins the published prefix or requires a new
proof. No checkout cleanup follows from a failed candidate.

The independent journey exposed a receipt authority gap: a completed Task can
have no `queued_merge.metadata.final_validation`, while
[`publication_task_receipts`](../../../../cascade/task/action_recovery.py)
returns a null value and publication continues. The same preparation succeeds
when final validation disappears after the original review is registered. The
correction Task owns receipt revalidation at `prepare_feature_publication`,
`validate_feature_publication`, checkpoint and normalization recovery, with its
Task receipt collaborator. It must distinguish a missing, invalid or changed
completed receipt from a legitimate retry, report the Feature owner, observed
source and target heads and next prerequisite, and leave refs, review state and
operator bytes unchanged on refusal. The independent verifier restores the
authoritative receipt, restarts through the production entry points and checks
one continuation with the same review identity, original target and exact
completed Task set.

## Diagram impact and Task ownership

| Level and view | Proposal and owner | Verification |
|---|---|---|
| Landscape `cascade-landscape`; context `cascade-context` | Same operator, agents, Git and forge. No external participant is added. Feature planning reviews the existing boundary. | Trace a later predecessor advance to the accountable Feature owner. |
| Containers `cascade-containers` | Existing supervisor, local Git, board files, receipts and checkpoint stores. No new runtime or store. Feature planning reviews persistence and restart. | Restart the interrupted publication against surviving refs and receipts. |
| Components `cascade-supervisor-components`, `cascade-team-components` | Task 1 owns changed Teams → Workspace observation and guarded update relationships; Task 2 owns Task, Feature and Watchdog delivery relationships. | Trace caller and callee for normal continuation and typed refusal. |
| Code `cascade-teams-code`, `cascade-workspace-code` | Task 1 owns the exact changed symbols around `reconcile_team_delivery`, `plan_feature_dispatch`, `inspect_branch_synchronization`, `update_integration_branch` and `merge_exact_lifecycle_candidate`, plus any narrow adapter it adds. | Confirm actual declaration kinds, `cascade.parent`, `cascade.sourcePath`, `cascade.sourceSymbol`, source contract and pinned source opening. |
| Code `cascade-task-code`, `cascade-feature-code`, `cascade-watchdog-code` | Task 2 owns delivered receipt and publication collaborators. Task 4 owns exact changed symbols around `publication_task_receipts`, `stack_publication_evidence`, `prepare_feature_publication` and `validate_feature_publication`, including any gate it adds; it reconciles Task and Feature Code nodes, source contract and owning designs. Watchdog nodes change only if the repair changes its caller contract. | Compare persisted receipts and review identity before and after review registration and interruption; validate declaration kinds, model, source contract, navigation and pinned source. |
| Behavior | Task 1 reconciles the Workspace normal/refusal sequence; Task 2 reconciles Task, Feature and Watchdog delivery/restart flows. Task 4 owns initial and post-review receipt refusal and restored-receipt restart flow in the Task and Feature designs. | Task 3 independently verifies four dependent Features; Task 5 repeats both receipt refusals and the affected journey from the delivered repair revision. |

Each implementation Task must update its owning `DESIGN.md`, model and source
contract for actual changed symbols and relationships, including the native
custom Code view metadata. Task 3 checks Explore from context through container
and component to Code, Level up, deep-link restoration, stale symbols and pinned
source for all five affected views. It also records bounded render and warm
navigation evidence. The accepted physical board and review gates remain
independent of a passing model render.
Task 4 must keep the native Task and Feature Code views connected to their
components and update declaration metadata and pinned source links for any
changed or added symbol. Task 5 rechecks context to container to component to
Code Explore, Level up, deep-link restoration and source opening on the changed
nodes, along with one normal and one refusal/restart trace. The landscape and
context actors, container runtime and stores, and Teams, Workspace and Watchdog
interfaces are unchanged by this receipt gate unless the implementation diff
shows a new caller or state owner.

## Planning review

Reviewed [`cascade/DESIGN.md`](../../../../cascade/DESIGN.md),
[`cascade/workspace/DESIGN.md`](../../../../cascade/workspace/DESIGN.md),
[`cascade/task/DESIGN.md`](../../../../cascade/task/DESIGN.md),
[`cascade/feature/DESIGN.md`](../../../../cascade/feature/DESIGN.md),
[`cascade/watchdog/DESIGN.md`](../../../../cascade/watchdog/DESIGN.md),
the [model](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl),
[views](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and [source contract](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json).
The current Workspace design describes exact candidate and owner gates; the
Feature, Task, Watchdog and package designs describe stack selection, receipts,
publication and restart. Existing views contain the affected component and
Code boundaries. This proposal does not change current code or interfaces, so
the baseline designs and model need no factual edit. The implementation Tasks
own source-linked reconciliation against the resulting diff; their completion
evidence must report every changed and unchanged view with a concrete reason.
The receipt finding changes the required publication guard within the existing
Task receipt and Feature publication components. It adds no actor, process,
store or component owner at planning time. The current Task design accurately
states that the receipt reader can return null; the current Feature design
accurately describes its recovery evidence. Task 4 must replace those current
facts with the implemented refusal contract and update native Code views if
its source symbols or relationships change. Task 5 supplies independent
behavior and navigation evidence before Feature completion.
The [receipt architecture review request](feat_066_002_receipt_architecture_review.json)
covers both initial preparation and post-review receipt authority against the
current Feature plan.
The Task and Feature designs and Code nodes were reviewed against the current
receipt reader and publisher; root, Workspace and Watchdog boundaries were
checked for a changed caller or state owner. Native navigation and the repaired
refusal/restart behavior remain Task 5 acceptance evidence.
