# Git continuity: planning architecture proposal

This record is proposed scope and review evidence. The Epic spec owns delivery
criteria and decisions; the owning `DESIGN.md` files state current behavior.
Implementation teams must reconcile this proposal with delivered source before
completion.

## Baseline and responsibility boundaries

The [C4 workspace](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.dsl),
[model](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl),
[views](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and [source contract](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json)
describe the existing local Service, Git/worktree boundary, forge, operator and
agents. The [package design](../../../../cascade/DESIGN.md) owns cross-tier
coordination; [Workspace](../../../../cascade/workspace/DESIGN.md) owns physical
Git and checkout proof; [Feature](../../../../cascade/feature/DESIGN.md) owns
approval, Task delivery and publication; [Boss](../../../../cascade/boss/DESIGN.md)
owns completion; [Watchdog](../../../../cascade/watchdog/DESIGN.md) owns dispatch
and independent observation. No new service, store or forge authority is proposed.

Equivalence must be proved at the consuming decision. Git SHA alone cannot
express approved plan material, Task deliverables, architecture lineage or
accepted merge checks. Each gate compares its own pinned inputs with current
physical and canonical evidence, reports changed material, and retains the
original provenance. A verified equivalent commit can reuse a receipt only when
its owner, scope and dependent evidence still match. An ambiguous comparison
keeps the owning action pending and preserves bytes and refs.

The shared Git recovery path remains one guarded chain:

```mermaid
sequenceDiagram
    participant O as Operator / forge
    participant W as Watchdog and dispatch
    participant T as Owning team and action ledger
    participant G as Workspace Git proof
    participant B as Boss and independent review
    O->>G: Advance trunk, predecessor or original review
    W->>T: Recheck current owner and persisted obligation
    T->>G: Inspect exact base, refs, tree, checkout and writer
    alt Equivalent and authorized
        G-->>T: Covering candidate and provenance proof
        T->>G: Guarded branch update or original-source publication
        G-->>B: Exact resulting head and tree
        B->>O: Verify original review and accepted-target checks
    else Product conflict, missing authority or dirty work
        G-->>T: Affected heads, owner and prerequisite
        T-->>W: Persist typed wait on original action
    end
    Note over T,B: Restart re-reads physical evidence before one continuation
```

## Current implementation anchors and intended changes

| Boundary | Current source and state | Proposed owner responsibility |
|---|---|---|
| Plan and approval | [canonical_plan_revision](../../../../cascade/epic/planning_signoffs.py), [approval_evidence](../../../../cascade/feature/readiness_evidence.py), [validate_c4_workspace](../../../../cascade/workspace/c4_source.py) bind plan, approval and architecture evidence. | Feature A: compare decision-dependent material across equivalent histories while preserving original approval and architectural lineage; changed material re-enters only affected review. |
| Stack selection and dispatch | [_covering_predecessor](../../../../cascade/stacked_dispatch.py), [review_target_branch](../../../../cascade/stacked_dispatch.py), [_dispatch_feature](../../../../cascade/watchdog/dispatch.py), [record_dispatch_attempt](../../../../cascade/feature/readiness_evidence.py) use saved selection, refs and dispatch receipts. | Feature B: prove a unique covering base and preserve the entire dependency set through repeated predecessor movement and restart. |
| Physical branch integration | [retry_team_integration_branch_update](../../../../cascade/team_branch_recovery.py), [_update_integration_branch](../../../../cascade/workspace/branch_synchronization.py), [merge_exact_lifecycle_candidate](../../../../cascade/workspace/branch_synchronization.py) use the original action, registered worktree, Git refs and physical board. | Feature B and Feature D: auto-reconcile lifecycle-only movement, fence active writers and product conflicts, and preserve staged, unstaged and untracked operator bytes. |
| Task and Feature publication | [_resume_queued_merge](../../../../cascade/task_rollup.py), [prepare_feature_publication](../../../../cascade/feature/publication.py), [validate_feature_publication](../../../../cascade/feature/publication.py), [record_exact_candidate_proof](../../../../cascade/review.py) retain Task receipts, normalized history and exact candidate proof. | Feature B: require both predecessor histories and exact Task deliverables in the published tree, including interrupted normalization and retry. |
| Original stacked review | [persist_if_stacked_review_integration_gap](../../../../cascade/stacked_review_recovery.py), [_reconcile_stacked_acceptance](../../../../cascade/review.py), [reconcile_stacked_native_retargeting](../../../../cascade/stacked_dispatch.py) use one decision action and the original review identity. | Feature C: verify current forge acceptance and native retargeting across deleted/retained refs and target races without synthesizing a predecessor or new review. |
| Closeout and observation | [reconcile_feature_review_completions](../../../../cascade/review.py), [try_complete_epic_result](../../../../cascade/boss/epic_complete.py), [reconcile_completion](../../../../cascade/completion_reconcile.py) re-read review and canonical board state. | Features C and D: require exact accepted source/merge, local and remote target ancestry, canonical terminal documents and current required checks before one release. |

The original action ledger and review registry are the resume keys. Git refs and
worktrees are mutable physical state; board documents and Task receipts supply
canonical lifecycle state. Neither a green check on the wrong SHA nor a stale
saved terminal phase proves publication. Feature planners must specify the
precise compared fields and the invalidation rule for each consumer, then give
new entry points exact source links when Tasks implement them.

## Diagram impact and delegated acceptance

| Level / view key | Owner and impact | Task acceptance and verification |
|---|---|---|
| Landscape `cascade-landscape`; context `cascade-context` | Root and package. Unchanged: the same operator, local Cascade, agents, Git repository and forge participate; scope changes only their existing decision rules. | Trace an outside trunk merge and current forge acceptance through existing relationships. |
| Containers `cascade-containers` | Package and Workspace. Unchanged: JSON/action evidence, Git worktrees and review observations remain in the existing runtime and repository; no separate process or persistence boundary is added. | Trace restart from saved action and physical refs. Do not depict a Python module as a deployed container. |
| Components `cascade-supervisor-components`, `cascade-team-components` | Package, Workspace, Feature, Watchdog and Boss. Existing owner boundaries remain. Feature B/C/D Tasks update descriptions or relationships if implementation moves a decision across owners. | Compare caller and callee interfaces for dispatch, branch update, original review and closeout; verify typed refusal and current owner. |
| Code `cascade-epic-code`, `cascade-feature-code`, `cascade-watchdog-code`, `cascade-workspace-code` | Feature A plan/approval Task owns exact comparison anchors and approval/architecture lineage; Feature B stack selection Task owns covering-base/dispatch anchors. | Native custom views with `cascade.codeComponent`, real declaration kind, source path/symbol and contract entry for every significant new symbol. Follow context → container → component → Code, Level up, deep link and pinned source. |
| Code `cascade-teams-code`, `cascade-workspace-code`, `cascade-task-code`, `cascade-feature-code` | Feature B branch/recovery Task owns action, guarded merge, Task receipt and publication anchors. Current proposal adds source nodes for the existing team branch retry and stacked-gap classifier. | Normal two-predecessor merge, changed head, dirty writer, crash after mutation, restart and no duplicate model calls or writes. Check renamed/deleted symbols and component ownership. |
| Code `cascade-teams-code`, `cascade-boss-code`, `cascade-watchdog-code`, `cascade-workspace-code` | Feature C review/retarget Task owns original-review and accepted-target anchors. Feature D concurrent-Epic Task owns trunk synchronization and closeout anchors. | Current forge response, stale green, deleted predecessor, wrong target, target movement, competing writer and accepted ancestry; original PR identity persists. |
| Supplementary flow | Owning package, Workspace, Feature and Boss designs. The flow above is proposal only. | Each implementation Task reconciles one normal and one failure/restart flow in its owning design against actual code, state and receipts. |

Feature planners must mint implementation and independent mock journey Tasks for
each affected path. The [scripted delivery journey](../../../../tests/lifecycle/test_approval_to_rollup_scenario.py)
and [Recovery contract](../../../../.github/workflows/recovery-contract.yml)
are the system acceptance boundary: disposable real Git worktrees, deterministic
agents and forge responses, production dispatch/review/closeout, concurrent
operator write, persisted blocked reasons and one continuation after restart.
The existing clean journey remains required. Focused tests for source helpers
earn their place only where this system journey cannot identify a failure.

The War Room remains an Operate surface. If a Task changes its blocked-state
presentation, its Feature plan assigns the scoped UI adapter, current product
and visual context, responsive/keyboard review, and an independent rendered
verification Task. A backend-only change does not create a visual redesign.

## Planning review and limits

Reviewed current boundaries: [package](../../../../cascade/DESIGN.md),
[Workspace](../../../../cascade/workspace/DESIGN.md),
[Feature](../../../../cascade/feature/DESIGN.md),
[Boss](../../../../cascade/boss/DESIGN.md), and
[Watchdog](../../../../cascade/watchdog/DESIGN.md). The package design adds
current source-linked branch recovery and stacked-gap flow; the C4 Teams Code
view and source contract add those existing entry points. These edits describe
present code. Future comparison and race behavior is assigned above and is not
claimed to exist. The other designs remain accurate for current behavior; Task
owners must update them at implementation closeout.

No dependency was installed for this review. Canonical dependency checks are
satisfied. The informational package review reports an unsupported native-tool
source; that gap does not establish or waive a software installation decision.

Verification on the planning checkout: `validate_c4_workspace` accepted 27
views, 663 elements and 929 relationships; both new Function declarations
resolve by Python AST, and all 36 proposal links and 223 package-design links
resolve locally. The focused stacked-review recovery suite passed 10 tests.
The bounded local Structurizr render completed with 27 views and semantic
artifact SHA-256 `ef2a28004fc1897faf9375f5e1e0a6f8857b97988c65bf49df6bfd385dc9de48`.
The current-owner assertion in the broader reconstructed-design test fails
because the `feat_067_002` C4 fragment owner record is absent from this Epic
checkout; source-contract validation itself passed. Browser navigation and
source opening for the new Code nodes remain a delivery verification task.
Architecture publication of the exact plan, corrected design and model tuple is
ready as `architecture-review-d3b7a5fbd53041444a0b054c233944142b16d2dcaf71b6fb13257161beaca35a`.
The earlier operation was superseded after the design correction. The corrected
operation reused the completed independent render and returned ready.

Manager review traced the successful branch retry and its conflict return to the
original action in `cascade/team_branch_recovery.py`, and the persisted completion
blocker in `cascade/stacked_review_recovery.py`. The package design now distinguishes
the branch retry’s Workspace call from the classifier’s action-ledger write. Both
functions appear in the Teams Code view. The architect signed plan revision
`48629abb0e2e0b75ebd09ed3319ecbcc13cf4c9a` after the corrected publication.
Epic Manager sign-off remains a separate planning prerequisite.
