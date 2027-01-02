# Feature team design

Purpose: run the persistent tactical team that decomposes Features, responds to review, and coordinates Task integration. Interfaces are Feature graph/boot/wiring, guarded Task creation, publication/review polling, comments, briefing, and branch recovery. Owns `REQ-FEATURE-001` (Feature context survives Task turnover) and `DEC-FEATURE-001` (Task writes and ancestor reads are guarded).

Known gaps: A restored replacement that lacks its review or merge record requires operator reconciliation.

Evidence: source and test references are linked from the implementation, navigation, turn-lifecycle, child-admission, and approval sections below.

The native [`cascade-feature-code`](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
view binds [`boot_feature`](boot.py) and [`mint_task`](mint.py) to their
source declarations under the Feature team component. Its source paths and
declaration kinds are recorded in the [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl).




## Implementation and navigation

`REQ-FEATURE-MODEL-001`: Feature boot validates the inherited versioned
accepted selection and seeds lead/architect checkpoints only from its concrete
role entries. [`mint_task`](mint.py) copies that same record into descendants;
[`retry_task`](recovery.py) re-enters canonical dispatch and boot, so missing,
conflicting, or drifted authority refuses before a provider launch.
The [integrated lifecycle scenario](../../tests/watchdog/test_accepted_selection_lifecycle.py)
verifies the Feature checkpoint and Task handoff retain the activation record
unchanged across boot-hook reinstall and replay.

The [C4 team view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) has key
`cascade-team-components`; the parent view is `cascade-supervisor-components`.
See the [cross-team execution diagram](../DESIGN.md#team-execution).
This team is a checkpointed LangGraph, not a separate operating-system service.
The lead and architect execute within the supervisor's bounded turn lifecycle.

```mermaid
flowchart LR
    Boot["boot_feature: validate accepted selection"] --> Graph["graph.py: ensure_feature_graph"]
    Wiring["wiring.py: role execution"] --> Graph
    Graph --> State["state.py: graph state"]
    Graph --> Registry["registry.py: scoped tools"]
    Graph <--> Checkpoint["checkpoint.py: SQLite saver"]
    Graph --> Runtime["agent runtime / provider turn"]
```

| Implementation | Responsibility |
|---|---|
| [boot.py](boot.py) | Seeds activation context and model selections. |
| [graph.py](graph.py) | Compiles the graph, ingests events, executes role turns, and assigns each authored lead/architect reply a durable ID before checkpoint persistence. |
| [state.py](state.py) | Defines checkpointed role, message, and queue state. |
| [checkpoint.py](checkpoint.py) | SQLite state under `.cascade/checkpoints/<work-id>.sqlite`; thread ID is the work ID. |
| [registry.py](registry.py) and [wiring.py](wiring.py) | Scoped tool registration and execution wiring. |
| [repair.py](repair.py) | Persists generation-bound admission, idempotent authority, child identity, and delivery progress; its read model projects the latest open-review repair generation for operator views. |
| [role skills](../watchdog/role_skills.py) | Resolves the default playbooks, including design authoring/review. |

## Turn lifecycle

```mermaid
flowchart LR
    Start --> Ingest
    Ingest --> Route{Actionable input}
    Route -->|TaskReviewRequested| Architect
    Route -->|Other| Lead
    Lead --> Lane{Final merge or authorized bounded repair?}
    Lane -->|Yes| End
    Lane -->|No| Architect
    Architect --> End
    End["End of this invocation"]
```

Ending an invocation does not mean the work item is complete. Later events resume
the work's graph state. Queue offsets prevent already consumed events from being
treated as new input. Checkpoints retain execution context; Markdown work state,
Git history, and durable action receipts remain the delivery evidence. The reply
ID stored with each authored message is reused by direct transcript append and
explicit backfill, so identical text from separate role nodes remains separate.

Provider failures, tool authorization failures, and blocked review gates do not
authorize advancing lifecycle state. Recovery inspects durable state and the
preserved worktree before resuming the owning team. See
[shared supervision](../team_supervision.py) and
[branch recovery](../team_branch_recovery.py).
An incident-related lead or architect turn carries the original incident, claim
and unique provider-operation identity through the shared Agent runner; missing
or refused Task-owned budget admission launches no provider.
Watchdog assignment names the exact Feature owner, registered capability,
permitted evidence keys and capability-authority revision. Feature repair and
publication write owner evidence but cannot mark the originating incident
resolved; the independent Watchdog postcheck owns that terminal receipt.

Verification: [graph and lifecycle tests](../../tests/feature/).

## Retry and terminal delivery

[Task recovery](recovery.py) uses the current board execution and delivery
action snapshot when available. A retry carries the observed blocked attempt
into [dispatch](../watchdog/dispatch.py) for a locked recheck. In local Git
delivery, [Feature rollup](../boss/rollup.py) verifies the completed record on
the Epic branch before announcing completion. [Route tests](../../tests/war_room/test_dispatch_routes.py)
exercise concurrent retry and interrupted delivery.

## Writing and clarifying assignments

**REQ-FEATURE-PLANNING-001**. The Lead and Architect own the assignment.
[mint_task](mint.py) keeps their Markdown together and adds the title,
parent, dependencies and skills. Earlier clients can still use `body_stub`.
The [planning skill](../../skills/roles/feature_planning/SKILL.md) gives
optional examples. Plan a test for each changed requirement and reuse
coverage that already demonstrates the outcome. For automatic workflows,
exercise the trigger through the controller to the observable result.
The [shared testing guidance](../../skills/roles/frugal_engineering/SKILL.md#test-the-behavior-at-risk)
helps the team choose a focused scenario. A repeatable manual check can cover behavior that
is difficult to automate reliably. Review the whole assignment, diff and
relevant evidence.
A requirement in notes counts. A missing heading or criterion ID alone gives
the SWE nothing to fix. Explicit verification obligations still apply.

**DEC-FEATURE-PLANNING-001**. Clarify ambiguity on the same Task to preserve
the implementer's work, review history and remaining revision allowance.
Under the lifecycle lock, [revise_task](recovery.py) replaces the full body
of an owned backlog, ready-to-plan, blocked or active child. It refuses a live
execution lease or blank body. Unchanged text is a no-op. A changed active
assignment also pins the current Feature revision. The execution ledger
records the intended body change before the document write and its commit
afterwards. Revision alone neither dispatches work nor decides a review.

```mermaid
flowchart TD
    Need[Feature team identifies ambiguity] --> Lease{Live execution lease?}
    Lease -->|yes| Wait[Leave running turn intact]
    Wait -->|between turns| Need
    Lease -->|no| Write[Revise owned assignment in place]
    Write --> Pending{Pending review?}
    Pending -->|no| Normal[Use ordinary dispatch or recovery when eligible]
    Pending -->|yes or restored after restart| Review[Architect uses current review ID]
    Review -->|failed attempt| Feedback[Return actionable changes or replan under review policy]
    Review -->|tested change| Pair{Validation still current?}
    Pair -->|yes| Decide[Judge change against clarified outcome]
    Pair -->|no| Validate[Revalidate same Task against current target]
    Validate --> Review
```

Follow `revise_task` in [`cascade-feature-code`](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl),
[review policy](#approval-evidence-and-readiness) and
[delivery revalidation](../task_rollup.py). [Recovery tests](../../tests/feature/test_recovery.py)
exercise ownership and lease handling. [The replacement journey](../../tests/lifecycle/test_approval_to_rollup_scenario.py)
covers clarification and publication on one branch.

## Delegated Task delivery ownership

`REQ-FEATURE-DELIVERY-OWNERSHIP-001`: A Task owns its delegated source and
test implementation. The Feature team reviews committed changes and coordinates
corrections through scoped Task recovery; its integration checkout must be
clean before accepting child delivery. A dirty Feature checkout is the
Feature owner's prerequisite, not evidence of a failed Task implementation.

[project_task_recovery](recovery.py) consumes the Task metadata and execution
already loaded for a [board card](../war_room/DESIGN.md#epic-and-feature-cards).
Only a contract revision comparison needs the Task body. The Feature tool
resolves ownership before calling that projection. Retry and revision
still validate the live owner. See [board recovery tests](../../tests/war_room/test_board_recovery_cost.py).

[recovery_status](recovery.py) distinguishes `feature_checkout_dirty` from
a live parent-turn wait and instructs the owner to preserve and reconcile its
local changes, then yield. [recover_task](recovery.py) returns that owner wait
without relaunching the Task. The [Agent coordination rule](../agent/DESIGN.md#delegated-implementation-ownership)
sets the same ownership boundary in prompts. The shared
[queued delivery contract](../DESIGN.md#delivery-and-review-boundaries) owns
the durable wait, validation identity and merge retry; the Feature role does
not bypass those gates.

Verification: [dirty-target handoff regression](../../tests/task/test_delivery_blocker_validation.py)
and [parent-turn yield](../../tests/feature/test_delivery_yield_guidance.py).

### Task receipts and publication boundary

[`publication_task_receipts`](../task/action_recovery.py) reads completed queued
merge evidence under the Task lifecycle lock. Each existing receipt identifies
the Task, its validated deliverable commit and the Feature base. The [Boss
merge](../boss/merge.py) checks lifecycle and architecture gates before merging
the Task into its owning Feature branch. An unavailable receipt or dirty owner
checkout is a delivery prerequisite; a timer or display row cannot fill it.

[`prepare_feature_publication`](publication.py) collects completed children and
constructs Task-shaped publication history. [`validate_feature_publication`](publication.py)
checks the clean source, unique Task trailers, expected child set and stable
source/base refs. The [review publisher](../review.py) owns the forge generation;
[`materialize_exact_merge_candidate`](../review_validation.py) and
[`validate_exact_merge_candidate`](../review_validation.py) provide the exact
source/target check for an admitted repair. The current queued merge receipt
contains no criterion-to-result map. These checks establish their own delivery
and publication boundaries, without representing a separate assessment of the
combined Feature behavior.

The [Lead review guidance](README.md) applies the delegated ownership boundary
to interactions in the combined diff: return a concrete contract failure to
its Task owner, then inspect the correction with current validation evidence.
The [real-Git candidate regression](../../tests/test_review_publication_safeguards.py)
(`test_exact_candidate_real_git_red_then_equal_size_same_second_green`) shows
why a source-only passing check can miss a consumer contract on the target,
and binds the corrected result to the new source/target pair. The
[review-generation regressions](../../tests/feature/test_review_generations.py)
cover original open-review refresh, idempotent replay and refusal when source,
target or review identity changes. These are evidence for existing validation
and publication boundaries; behavioral judgment belongs to the Feature team.

```mermaid
sequenceDiagram
    participant T as Task action ledger
    participant B as Boss merge
    participant F as Feature publication
    participant R as Review registry
    T->>B: Completed queued merge identity
    B->>F: Integrate validated Task into owned branch
    F->>F: Check clean Task-shaped history and stable refs
    F->>R: Publish or refresh exact review generation
    alt Missing receipt, dirty checkout or moved ref
        B-->>T: Retain original owner prerequisite
        F-->>R: Refuse publication; retain review identity
    end
    Note over T,R: Restart rereads the ledger, branch heads and review generation
```

The local repository stores the Task action ledger and review registry; the
Feature graph checkpoint stores turn context, not acceptance authority. The
`cascade-team-components`, `cascade-feature-code`, `cascade-task-code` and
`cascade-teams-code` views in the [C4 source](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
trace these entry points. [Task delivery tests](../../tests/task/test_delivery_blocker_validation.py),
[publication tests](../../tests/feature/test_publication.py) and [review
publication safeguards](../../tests/test_review_publication_safeguards.py)
exercise the current gates.

## Generation-bound late repair

`REQ-FEATURE-REPAIR-002`: [feature_repair](repair.py) records each request in the
existing action ledger before it grants repair authority. For owner-turn lanes,
it emits `FeatureRepairAuthorized`. The event and receipt bind one generation to the exact owner, active path, source/target refs,
and document digest. [Watchdog authorization](../watchdog/loop.py) admits the
active introduction only while all of those bindings and, after checkpointing,
the introducing commit and blob still agree.

[admit_open_review_repair](repair.py) admits a scoped parent or authenticated
human request against the original open Feature review without manufacturing a
Task delivery mismatch. Before queue authority, its action records the stable
request ID and canonical content digest, reason and evidence, accountable
Feature, authority, approval and scope references, review URL/forge/route,
observed source and target heads, immutable review generation, and any existing
claim and incident-budget identities. The lifecycle transaction re-reads the
mutation owner, Feature and parent status, approval, dependencies, governing
comments, review registry, heads, claim and finite budget. The review request's
own governing comment may remain open only when its root identity agrees across
the stable request ID, scope reference and request evidence; caller-supplied
comment lists cannot exempt unrelated blocking comments, which remain waiting.
Changed content under the same request ID is a terminal typed refusal; stale or
missing prerequisites return a typed next prerequisite without emitting queue
authority. A current repair writer is joined or deferred to instead of creating
a competing generation. Completed/open review records without an explicit
current generation use generation zero as their observed identity and follow
the same admission path.
[The shared request adapter](../team_supervision.py) supplies either the exact
direct Epic parent or an `AuthenticatedHuman`. For owner-turn lanes it schedules
the already-durable event through Workspace. It does not infer work from acknowledgement: the
action projection independently reports admission, queue acknowledgement,
execution and authoritative verification. Replay after an adapter crash reuses
this action ID and generation, and any recorded owner event. When the Feature graph already owns the
turn, [inspect_open_review_repair](repair.py) reads the canonical action under
the lifecycle read lock and compares the complete request digest before the
adapter joins that owner. An identical request reuses the action; changed
content under the same request ID returns the terminal
`request_content_changed` prerequisite without enqueueing or mutating it.

```mermaid
sequenceDiagram
    participant Feature as feature_repair
    participant Ledger as executions.json
    participant Queue as Feature queue
    participant Board as Feature document
    participant Watchdog
    Feature->>Ledger: persist prepared generation
    alt mechanical lane
        Feature->>Ledger: persist exact merge proof and exclusive reservation
    else bounded semantic or substantial Task lane
        Feature->>Queue: append FeatureRepairAuthorized once (exact bindings)
        Feature->>Board: commit exact active document
        Feature->>Ledger: checkpoint commit and blob
    end
    alt live owner replay
        Feature->>Ledger: inspect canonical request digest
        Ledger-->>Feature: join identical action or refuse changed content
    end
    Watchdog->>Ledger: rejoin live generation
    opt owner-turn introduction
        Watchdog->>Board: verify path, digest, commit and blob
    end
    Note over Ledger,Queue: Restart joins the stable event ID before appending
```

The `FeatureRepairAuthorized` payload also binds the open-review request digest,
review identity and generation, observed heads, claim and budget identity.
[repair_event_authorizes](repair.py) joins those fields back to the greatest
live action, current registered mutation owner and exact committed introduction;
the event is not independently executable authority. A stale event cannot
authorize an older generation even when its marker and commit remain in history.
While Boss closes the source, the [active scan](../watchdog/DESIGN.md)
continues to recognize its original authorized move after verification or
handoff. This keeps the registered Feature and the Epic in agreement.

For all open-review repair reasons, the action binds the observed remote pair
independently of clean local source and actual-target pins. The shared
[registered checkout and content proof](../DESIGN.md#owned-review-conflict-resolution)
resolves a predecessor Feature or owning Epic. Parent approval stays with
the direct Epic. Admission rechecks the local pins, dependencies, comments
and approval under the lifecycle fence. A newer observation can reserve a
generation for a stale unadmitted request while retaining its original pins
and request digest. Authority-bearing, claim-bound and budget-bound work
joins the current writer. Publication and independent postcheck require the
current exact review identity and heads.

[classify_open_review_repair](repair.py) records the selected lane and reason,
exact local source and actual-target pair, merge bases, tree proof and conflict
paths on the existing action. The original observed remote heads, authority,
request digest, approval and scope references remain immutable. A scoped parent
or authenticated human may provide `repair_scope.authorized_paths`,
`independent_task_acceptance` and `material_approval_required` in the request
evidence. For a monitored merge conflict with one proven merge base and no
explicit file list, the controller uses exactly the paths Git reports in the
local preview. A narrower supplied scope still applies. Out-of-scope paths or
a material scope change wait for approval. Without monitor evidence or proof
of the merge pair, the owner must establish the missing scope or evidence.
Mandatory red checks, actionable feedback and other work requiring independent
Task acceptance use the existing Task-shaped lane. A clean reconciliation or
identical trees with a single proven merge base admits a mechanical reservation.
It uses the existing live action generation and continuation prerequisite
without introducing an active Feature document or emitting a model-turn event.
For a conflict before a PR exists, [prepare_stack](publication_stack.py)
retains the source and published target and wakes the Lead once for the pair.
The graph runs the same repair turn and returns to publication after the merge
is validated. The prepublication action carries no permission to push or edit
the predecessor. The review target follows publication order even when teams
started independently.

A bounded semantic reservation uses the stable owner wakeup and active document
checkpoint. [`bounded_owner_turn_material`](repair.py) authenticates the exact
event, original scope and current review authority before exposing the admitted
conflict paths to the owner. For an exact event with authorized conflict paths,
the [Feature graph](graph.py) completes the owner session after the Feature Lead
through [`_after_feature_lead`](graph.py). A coordination note in the same batch
keeps the repair actionable. A recovery request for that action reuses its
original authorization and repeats the authority checks. The Lead resolves
the conflicts, runs focused checks and commits the two-parent merge. Cascade
compares it with Git’s automatic merge before updating the original PR source.
Product documentation and C4, including the workspace contract, are always
editable during conflict resolution. This permission excludes lifecycle records.
For an additional implementation issue, the Lead records specific files and a
reason with [report_repair_progress](review_recovery.py) and continues in the
same turn. An explicit implementation scope remains binding. The action retains
the original conflict list and any justified additions separately. The [monitor-to-publication test](../../tests/test_late_repair_convergence.py)
also exercises rejection of unrelated edits. Substantial work retains the ordinary
Lead and Architect planning round. The child-reservation gate refuses repair
Tasks in both reconciliation lanes. The retained lane material includes the required-check
policy, mandatory request, independent Task acceptance obligation and intended
Epic target. Continuation must consume the same generation and exact material.

```mermaid
flowchart TD
    A[Existing action under lifecycle fence] --> G{Current approval, registry and pins}
    G -->|Unavailable or stale| W[Typed prerequisite]
    G -->|Current| P[Inspect merge in disposable clone]
    P -->|Unavailable| W
    P --> C{Scope and acceptance obligations}
    C -->|Clean or equivalent| M[Mechanical reservation]
    C -->|Semantic choice| O[One owner wakeup]
    C -->|Independent Task acceptance| T[Existing Task reservation]
    C -->|Material approval| W
    M --> J[Rejoin exact generation on repeat]
    O --> J
    T --> J
```

For a mandatory-check repair, [`_open_review_admission_gates`](repair.py)
compares the request material against the persisted current mandatory
observation in addition to the ordinary owner, approval and head gates.
[`_admit_or_resume`](repair.py) binds the stable
`review_repair_validation` accounting action and original budget/claim before
the authority event. A prepared or authority-recorded action can resume
with the stored request after interruption. Retries reuse the same child.
The allowance limits new Task work. An accepted mandatory-check repair can
still publish to its original review after the allowance runs out.
The publisher rechecks delivery, scope, review generation and the source
lease. Its push checkpoint binds the delivery to the candidate and target.
Only a fresh forge run on that candidate can restore the mandatory check.
The native Code view also exposes [the request snapshot](repair.py) through
`_prepare_open_review_action` and the lifecycle-locked `_admit_or_resume`
entry point. The snapshot preserves the original request digest, approval
reference, review pair and intended document introduction before the ledger
permits an authority event.

The [Feature Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
`cascade-feature-code` links the admission gate to the Watchdog request contract;
[Task](../task/DESIGN.md#interrupted-review-publication-attempts) owns the
reserved child execution gate.
The [Watchdog check restoration receipt](../watchdog/DESIGN.md#owner-handoff-restart-and-verification)
does not mark the Feature verified or permit it to retire before the ordinary
delivery postcheck.

The normal review poller resumes publication once the reserved repair Task
has current delivery evidence and the Feature owner is idle. Completion
still requires independent verification.
Binding the original review to a repair generation before the child delivers
does not establish candidate publication. The poller must resume the scoped
publisher after delivery on that same generation until its exact candidate
proof is recorded; replay of a published candidate retains its receipt.
The source remains active until the independent current-generation verification
receipt is consumed, including when the target already contains a terminal
Feature document. Older accepted generations without an exact candidate receipt
are preserved as historical evidence and require supported corrective scope.

[latest_feature_repair_records](repair.py) reads the canonical action ledger once
for a set of Features and retains each Feature's greatest open-review repair
generation, including waiting, refused and verified phases that no longer grant
execution authority. This read model lets board, room and open-review consumers
explain the latest durable outcome without creating lifecycle state or treating
an older active generation as current. An unavailable ledger yields no repair
projection; the review and delivery projections remain explicit rather than
manufacturing an action from browser state.

When the original PR merges before a parent-requested repair publishes,
[repair reconciliation](repair.py) can supersede the unpublished attempt after
its children finish. The Epic receives a `TeamMessage` to inspect the retained
branch. This preserves unpublished work and lets verified delivery close.

### Never-authorized repair disposition

**DEC-FEATURE-OBSOLETE-REQUEST**. [retire_obsolete_review_request](repair.py)
binds the parent, original URL, forge, source route and generation to the
accepted native Epic retarget. The exact candidate and independent source
approval must still resolve. [supersede_unexecuted_feature_repair](repair.py)
owns the ledger transition. Its owner, authority, execution, child, claim and
writer absence checks run under the lifecycle fence. Retries read the terminal
disposition. Admitted delivery retains its generation and requires a live
[Watchdog postcheck](../watchdog/DESIGN.md#open-review-observation).

```mermaid
flowchart LR
    Request[Parent request] --> Route{Proven original retarget}
    Route -->|No| Keep[Preserve generation]
    Route -->|Yes| Guard[Recheck complete absence evidence]
    Guard -->|Unknown or active| Keep
    Guard -->|Proven passive| History[Retain unexecuted disposition]
    History --> Original[Original delivery gates]
    Keep -->|Published repair| Postcheck[Independent postcheck]
```

[Repair tests](../../tests/feature/test_repair.py) exercise native retarget
replay and conflicting authority.

`REQ-FEATURE-REPAIR-003`: A direct Epic parent or authenticated human may call
[supersede_unexecuted_feature_repair](repair.py) only for the original
open-review action and generation. The lifecycle transaction rechecks the
canonical Feature owner, request digest and immutable review URL, forge, route,
generation and stored source/target pins. It also proves that no newer repair
generation, `FeatureRepairAuthorized` event, introduction commit/blob, reserved
child, claim, incident budget, lease-bearing child, final validation, execution
result or verification receipt exists. Unreadable evidence, changed content or
any positive authority/execution fact returns a typed refusal without mutation.
If the original stacked PR was natively retargeted and merged into the owning
Epic, fresh forge identity, exact native merge ancestry and successful source
PR checks can prove the retarget while retaining the old request pins.
The disposed request grants no acceptance. The independent postcheck then
rechecks the actual original review acceptance under the work's bound
approval and review policy.

The action remains in the existing `executions.json` action map. Its original
request and pins are unchanged; only `phase = superseded_unexecuted`,
`next_action = reconcile_original_review_acceptance`, and one
`unexecuted_disposition` object are appended. That object contains status,
original action ID and generation, at most twenty normalized evidence-reference
key/value pairs (128-byte keys and 512-byte values), a SHA-256 digest over the
immutable action binding and references, disposition time, and explicit false
`admitted`, `executed`, and `verified` flags. The normalized disposition is at
most 32 KiB. Identical replay returns the stored row; changed replay evidence
refuses. This terminal state grants no queue authority and does not establish
review acceptance, delivery verification, or closeout.

```mermaid
flowchart LR
    Observe[Capture action and absence references] --> Fence[Lifecycle lock and owner/request/review fence]
    Fence --> Absent{Authority, child, claim, budget, lease or result exists?}
    Absent -->|yes or unknown| Refuse[Typed refusal; preserve action]
    Absent -->|no| Persist[Append superseded_unexecuted disposition]
    Persist --> Review[Reconcile original review independently]
    Persist -. no event .-> Queue[Feature queue]
```

Ordinary planning runs the Lead and Architect sequentially. Authorized bounded
repairs finish after the Lead. The [review routing](#approval-evidence-and-readiness)
selects a single role for each distinct review. Later Architect turns receive
outstanding Task reviews missing from the recent transcript.

In a split project, Feature and Task lifecycle documents remain in the tracking
checkout while their implementation branches and worktrees remain in the product
repository. Dispatch records the registered product branch/worktree on the
tracking document without relocating a second mutable copy. Review readiness and
completed-child enumeration read tracking; publication history, leases, validation
and pushes continue to use the physical product Feature worktree.

Libraries, provider/MCP wiring, and the precise sandbox boundaries are described in [Team libraries, wiring, and isolation](../DESIGN.md#team-libraries-wiring-and-isolation).

The integrated Structurizr code view is `cascade-feature-code`. From the supervisor components view, Explore **Feature team**; select a code node for its pinned source. This view is the navigable implementation structure; the diagrams above supplement it with lifecycle context.

## Task model selection

Before dispatch, a queued Feature can keep its own models or take a copy of
the Epic's current choices through [Change provider](../../README.md#replacing-an-unavailable-model).
The [board](../war_room/serialize.py) shows **Awaiting approval** when an
edit leaves the old receipt stale. The Feature can be approved before Task
planning starts.

New Tasks inherit the SWE selection through [mint_task](mint.py). An operator
changing the Feature SWE also updates existing unfinished assignments through
[provider selection recovery](../DESIGN.md#provider-selection-recovery).
The Lead and Architect can keep their own models. Before launch, review
changes to the approved selection through [Feature approval](../DESIGN.md#feature-approval-authority).
Active teams keep their admission. Task preflight still checks provider
availability and delivery checks still bind the implementation and base.

## Scoped Task skill assignment

[mint_task](mint.py) accepts additive repository-relative skill paths and
[_validate_skills](mint.py) checks containment in the Feature product checkout
and deduplicates paths. It records the assignment in
Task metadata and the Skills section; the dispatch gate checks file availability.
A future skill path can be named at minting when a prerequisite Task will deliver
it. The shared provider-facing mint schema accepts the optional string array
through guarded planning dispatch. The Task frontmatter is the assignment authority. See [Watchdog skill
resolution](../watchdog/DESIGN.md#architecture-authoring-skill-delivery) and
[Task playbook delivery](../task/DESIGN.md#scoped-playbooks-at-boot). The
`cascade-feature-code` view identifies the mint and validation entry points.
[Mint tests](../../tests/feature/test_mint.py) exercise metadata persistence
and confinement.

## Child admission and recovery

`REQ-FEATURE-REPAIR-001`: Task recovery preserves direct-child scope and checks
current execution ownership before resuming delivery.
`DEC-FEATURE-REPAIR-001`: Use the existing supervised Task recovery and final
validation boundary; a Feature tool cannot declare its own merge successful.
[mint_task](mint.py) serializes child creation with the lifecycle lock and refuses
blocked parents. Ordinary active Features allocate and persist a child directly.
An active repair generation additionally requires its admitted request identity;
[reserve_repair_child](repair.py) stores the Task ID, request fingerprint and
rendered specification digest in `executions.json` before the Task or parent
document is written. Restart reuses that reservation, verifies an existing Task
against the digest, and idempotently repairs the parent child list and
`TasksMinted` event. A completed Feature cannot mint without first passing the
generation-bound repair admission and becoming the exact authorized active copy.
The lifecycle lock covers reservation, Task/parent repair and event replay, so
concurrent callers join the reserved identity rather than allocating another
child or advertising another dispatch. The normal Task team remains responsible
for provider admission and final validation; replay does not create a parallel
repair executor or reset either finite operation identity.
[recover_task](recovery.py) delegates ordinary Task failures to
[supervisor_recover_task_delivery](../task/supervisor_recovery.py). For a
completed-parent delivery mismatch it instead verifies the queued action's exact
authoritative generation and invokes [feature_repair](repair.py) with the stable
queued-action request ID. The repair operation rechecks direct parentage,
mutation ownership, approval, comments, dependencies, checkout state, heads and
the execution lease under the lifecycle lock. Its typed projection keeps
selection, request/admission, acknowledgement, execution, refusal and verified
postcheck evidence distinct; parent reactivation alone is never verified
delivery.
For open-review repair, [Watchdog](../watchdog/DESIGN.md#recovery-admission-and-active-path-authority)
marks the exact generation verified before closeout after independently checking
the original review identity, corrected head, normalized current required checks
and intended Epic integration. [mark_feature_repair_verified](repair.py) accepts
only that generation-bound receipt and persists it in the existing action; Boss
cannot synthesize verification from delivery or publication. Missing or stale
evidence leaves the action, owner claim, child reservation and finite budget
identities intact across restart. The completed-parent Task-mismatch route keeps
its existing terminal incident postcheck after retirement. Feature recovery
cannot clear the shared incident or substitute an older accepted review generation.
[`retry_task`](recovery.py) does not own a parallel dependency decision. It
claims an eligible retry and calls canonical Task dispatch, which rechecks the
current attempt identity (defaulting legacy projections to the original zero
attempt) and delivery projection for every Feature dependency. Closed-unverified,
missing, stale-generation and wrong-target evidence therefore retain the
blocked Task and its recovery history; verified intended-target integration
continues through the ordinary one-execution admission gates. The canonical
dispatcher also retains the original Task while owner architecture and operator
scope authority are stale. Those waits do not call provider admission; once both
authorities are current, the same Task reaches provider and checkout gates on
the first eligible sweep.
Both entries appear in `cascade-feature-code`, linked from the scoped registry.
The [Boss closeout](../boss/DESIGN.md#delivery-and-closeout) and
[Workspace ownership](../workspace/DESIGN.md#work-ownership-and-retirement)
contracts govern the receiving parent and checkout. Failed target preflight
retains the Task; no graph checkpoint substitutes for delivery evidence.

```mermaid
sequenceDiagram
    participant Team as mint_task
    participant Action as feature_repair action
    participant Task as Task document
    participant Parent as Feature document
    Team->>Action: verify current action and reserve ID + digests
    Action-->>Team: same reservation on replay
    Team->>Task: write or verify exact backlog Task
    Team->>Parent: add child and breakdown idempotently
    Team->>Action: checkpoint child persistence
    Note over Action,Parent: A crash at either write resumes from the reservation
```

Publication reuses the admitted review's exact URL, forge and source/target
route. Before the first refresh, the immutable observed review generation and
heads must still match the action; after the refresh checkpoint, replay joins
the same publication action and current repair generation. A merged, closed,
missing or replaced original review is outside this scoped route and fails
before push or review creation.

For a Feature PR, [CI](../../tests/ci.py) compares the proposed merge with
the Epic or stacked predecessor. Changed tests and matching module tests
run with component integration coverage and the two-Feature journey.
The expensive diagram browser journeys run for architecture and C4 changes
and during full regression. Other War Room changes keep UI rendering tests.

A merged Feature retains its original review and delivery history. Verify
the source, accepted merge, applicable repair evidence and intended Epic
integration, then complete the Feature without waiting for a branch-push job.
Open-review repairs retain their corrected-source checks. A failure on the
Epic PR goes to the Epic team. The team can fix the review directly or plan
new work under the existing scope and approval rules. See
[the integration decision](../../DESIGN.md#scripted-feature-delivery).

### Implementation and verifier reservations

The [Feature Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
shows the guarded mint path in `cascade-feature-code`. The
[owner MCP schema](../agent/mcp_wrappers.py) advertises title, dependencies,
skills and body. The Python [`_mint_task` entry point](mint.py) additionally
accepts a repair request and verifier selector. A repair-marked Feature
requires the current request. Verifier minting requires the validated,
completed implementation Task as a dependency, its merge event and assigned
skills. [`reserve_repair_child`](repair.py) stores the child ID and request
and spec digests in the selected slot on the action.

```mermaid
flowchart LR
    Request[Guarded mint] --> Gate{Current request and eligible child?}
    Gate -->|No| Refuse[Refuse before reservation]
    Gate -->|Implementation| Primary[Implementation slot]
    Gate -->|Independent verification| Verify[Verifier slot]
    Primary --> Persist[Persist child and parent]
    Verify --> Persist
    Persist --> Mark[Mark selected child persisted]
```

Restart rejoins the same slot under the lifecycle lock. A changed spec or
request digest refuses replay before another child can be allocated.

## Approval evidence and readiness

`REQ-FEATURE-APPROVAL-001`. Initial Feature dispatch requires a matching owning-document approval
timestamp and current receipt. Missing, unreadable or mismatched evidence is
unknown; changed approved scope is stale. Neither state authorizes execution.
This implements the [shared approval boundary](../DESIGN.md#feature-approval-authority).

`DEC-FEATURE-APPROVAL-001` — [Approval evidence](readiness_evidence.py)
uses the existing locked, atomically replaced tracking file
`.cascade/feature_approvals.json`. Before launch, ordinary approval covers
the brief, title and execution choices. Named delegated planning sections
may evolve. The [Epic template](../epic/DESIGN.md#feature-plan-template)
identifies those sections. Corrective Features use exact revisions.

`REQ-FEATURE-APPROVAL-002` — Once an ordinary Feature starts, the team
can adjust its plan or requirements to resolve unforeseen issues. Include
the reason and the resulting changes in the PR. Explicit holds and blocking
comments remain effective. Independent delivery acceptance still identifies
the actual review URL, source and merge.

`DEC-FEATURE-APPROVAL-002` — The original approval timestamp and receipt
identify this run. [Approval evidence](readiness_evidence.py) returns the
original approved revision for an ordinary active Feature. Task dispatch
does not recompute the plan digest or request a new approval. Review the
resulting plan diff against the Epic in the PR. The saved execution identity
remains available to verify a later repair. Publication of a separate
architecture receipt does not gate each Task or Feature PR.

[Feature phase](phase.py) derives the following progression from the board,
Task executions, review registry and closeout evidence. Team activity is
independent. For example, a team can be idle while Cascade monitors its PR.

```mermaid
flowchart LR
    P[Planning] --> I[Implementing] --> R[Architect reviews Task]
    R -->|changes, replacement or replan| I
    R -->|wait for sibling| I
    I -->|correction integrated and revalidated| R
    R -->|accepted, more pending| I
    R -->|all Tasks integrated| L[Lead reviews integration]
    L -->|focused fix| I
    L -->|ready| A[Preparing PR]
    A --> M[Monitoring PR]
    M -->|CI, conflict or feedback| I
    M -->|delivery verified| C[Closed]
```

[Task review](task_review.py) sends the owning team a `TaskReviewRequested`
event with the exact tested change or the failure. The reviewing phase
includes time in the queue. [Live review evidence](../agent/DESIGN.md#feature-review-context)
identifies the Architect turn handling a request. An interrupted turn leaves the
[request pending](../task/DESIGN.md#feature-review). The Architect calls `review_task`
with the review ID and a decision. Only a current tested change can be
accepted. Each request for changes carries the team's instructions back to
the implementer. After `automation.task_review_rounds` ordinary revisions
(default two), `request_changes` replaces the Task and redirects pending dependents.

**REQ-FEATURE-REVIEW-006**. Report all known material gaps together. When a
validated Task needs another child to land before verification, choose
`wait_for_correction` with the unfinished sibling's `correction_task_id` and
the checks to repeat in `feedback`. This preserves ordinary and focused
revisions, including at the limit. Failed attempts need an actionable decision.

**DEC-FEATURE-REVIEW-006**. [review_task](task_review.py) rejects foreign
children, self references and cycles through dependencies or other waits.
The saved decision keeps the delivery queued without an idle reminder or
SWE turn. [correction_pending](task_review.py) follows a review replacement.
An unavailable child without a successor returns the decision to the Feature.
The [merge sweep](../task_rollup.py) waits for completion and a matching
`TaskMerged` commit in the owning Feature's history. Then it synchronizes the
checkout and sends the recheck instructions through the existing validation
retry. The [delivery tests](../../tests/task/test_delivery_blocker_validation.py)
cover unrelated commits, replay, revision counts and fresh acceptance.

**REQ-FEATURE-REVIEW-005**. When a tested original reaches a positive revision
limit and one concrete correction would finish the work, the Architect can
choose `focused_revision` once. The Architect judges progress and describes
the remaining requirement. Keep the Task, branch, prior work and dependencies.
The corrected commit still needs validation and acceptance. Failed attempts,
zero-revision policies and replacement Tasks retain their existing limits.

**DEC-FEATURE-REVIEW-005**. [review_task](task_review.py) uses the same review ID,
validation checks and feedback queue as ordinary revisions. The execution record
remembers the extra correction across restarts. Replaying a decision cannot
grant another turn. Existing repair budgets still apply. See the
[delivery journey](../../tests/task/test_delivery_blocker_validation.py).

**REQ-FEATURE-REVIEW-004**. A finished Architect turn without a recorded
decision must leave the original review recoverable. A team message alone
cannot accept a change or request a revision. Once the Feature has consumed
the request and is idle, the [watchdog queue sweep](../workspace/kickoff.py)
[reminds the Architect](task_review.py) once using the same review ID and
validation evidence. The existing Feature queue records the reminder across
restarts. A second turn without a decision surfaces **Review needs attention**
on the Task. A later decision can still resolve it. Neither the reminder nor
the warning consumes an SWE revision or grants approval.

**REQ-FEATURE-REVIEW-003**. The Architect decides technical Task reviews.
Once all children land, the Lead reviews the integrated result once against
Feature criteria and Epic intent. Both roles reuse existing validation and
run targeted checks for specific gaps. The Lead may mint a corrective Task.
Otherwise Cascade prepares the PR automatically. Explicit feedback, CI failures
and conflicts can still return to the team.

**DEC-FEATURE-REVIEW-003**. The [queue](../workspace/kickoff.py) consumes
activation, minting and intermediate merge receipts without calling a model.
The [graph](graph.py) routes `TaskReviewRequested` directly to the Architect
and coalesces final merges into a single Lead turn. Ordinary team notes in
the same batch remain context for the final merge. A later authorized repair
keeps priority. Once the Lead releases the graph, the supervisor checks for
corrective Tasks and retries local publication.
If the Lead has already created the reserved repair Task, the handoff ends
that planning turn. The Architect receives the child's delivery or actual
failure through the usual review event. A refusal before SWE launch spends
no revision. See the [Task contract](../task/DESIGN.md#feature-review).
The [queue scenario](../../tests/feature/test_graph.py) counts provider calls
and checks the handoff to [publication](../boss/DESIGN.md#delivery-and-closeout).
The `cascade-feature-code` [view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
shows both routes.

**REQ-FEATURE-REVIEW-002**. A replacement inherits the spent revision
allowance across restarts. A further rejection leaves the decision with the
Feature team. It can accept validated work, `replan` the same child with
a different approach, or consult the Epic team about scope. The Feature
must never need another Task solely to reconcile a checkout-local copy of
Cascade with the supervisor.

**DEC-FEATURE-REVIEW-002**. [review_task](task_review.py) reads the original
decision or the committed [handoff](../cancellation_feedback.py) to identify
the successor. A replay returns the saved result. A replan delivers one
`TaskChangesRequested` event. If validation returns the same Task commit
and Feature base after a replan, ordinary feedback or focused revision,
the controller leaves a pending decision with the Feature. It sends neither a fresh review event nor an idle reminder.
The team can accept the validated delivery or explicitly replan once the
blocker clears. A changed pair follows normal review. Both planning roles receive replacement IDs
and the [live child delivery check](../boss/rollup.py) in their turn context.
The [lifecycle scenarios](../../tests/lifecycle/test_approval_to_rollup_scenario.py)
cover rejection, restart, replanning and single-commit publication.

The [`cascade-feature-code` view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
shows the scope calculation. [Receipt tests](../../tests/war_room/test_feature_readiness_evidence.py)
distinguish planning handoffs from scope changes. [Dispatch tests](../../tests/watchdog/test_dispatch.py)
check that the parent pin refreshes after planning changes.

[`repair_task_authorized`](repair.py) supplies dispatch authority for a direct
Task explicitly named or durably reserved and persisted by the currently live
repair generation. It binds the original approval timestamp, owning Epic and
repair authorization event to the recorded introduction. The open-review route
also requires the original review registry and any active incident budget to
match through [`open_review_scope_authorized`](repair.py). The committed introduction's parent contains the exact prepared
pre-introduction document. [`repair_scope_approved`](readiness_evidence.py)
requires the saved approval mode, timestamp and digest to authenticate that
material and compares the current retained material after reversing the exact
introduction marker. The completed ordinary Feature can include implementation
notes and revised requirements. The repair must preserve that retained material.
Exact mode compares the full approved revision.
Ordinary Tasks inherit Feature admission. A repair-marked Feature requires
live repair authority even when normal approval is current. Missing receipts,
modified scope or stale authority withhold dispatch across restarts. The receipt
and original approval timestamp remain immutable during this check. Named
legacy queued-delivery continuation retains its existing authority contract.

```mermaid
flowchart TD
    A[Dispatch a direct child] --> B{Current repair event and immutable child?}
    B -->|No| R[Refuse repair dispatch]
    B -->|Yes| I[Read committed introduction and predecessor]
    I --> S{Saved approval matches prior and current retained material?}
    S -->|No| R
    S -->|Yes| V{Verifier assignment?}
    V -->|Yes| C{Exact delivered implementation candidate?}
    C -->|No| R
    C -->|Yes| D[Ordinary Task dispatch gates]
    V -->|No| D
```

The `cascade-feature-code` view traces the receipt comparison and verifier base
check. The `cascade-watchdog-code` view traces their dispatch caller.

[`_set_feature_approved`](../approvals.py) writes the document before the receipt.
A crash between these writes leaves unknown evidence. A repeated approval
of the backlog Feature rechecks prerequisites and completes the write.
An ordinary active Feature retains its original receipt and history.
[`migrate_legacy_approvals`](readiness_evidence.py) runs only at a
supervisor action boundary and requires proof from the approved document or
bounded owning-path Git history; read-only projections cannot mint receipts.

[`compute_feature_readiness`](readiness.py) combines supplied approval evidence
with dependency, parent, sibling, integration-base and review facts. It returns
the compatible `approved` and blocker fields plus a canonical approval state and
an independent `ApprovalEligibility`. The eligibility projection applies the
same pure approval-only predecessor allowlist as the mutation boundary: a known,
legal incomplete predecessor yields `eligible_waiting`, while missing,
cancelled, or illegal lifecycle evidence refuses or remains unavailable. Its
explanation and affected IDs do not erase execution blockers. The Watchdog
passes actual receipt state before admission; callers must not treat the
timestamp-only `feature_approved` helper as that proof.
Feature readiness treats a review closed without merge as pending for
integration. A reopened review returns to the ordinary awaiting-review state.
The existing dispatch path rechecks provider and lifecycle review gates.

```mermaid
stateDiagram-v2
    [*] --> NeedsApproval
    NeedsApproval --> Unknown: timestamp saved, receipt absent
    Unknown --> Current: explicit approval passes gates and saves receipt
    Current --> Stale: hashed scope, dependency declaration or selection changes
    Stale --> Current: explicit approval of current scope
    Current --> Waiting: execution gates block
    Waiting --> Current: facts reevaluated
    Current --> Dispatched: Feature admission succeeds
    Dispatched --> Dispatched: update plan and run Tasks
    Dispatched --> Review: inspect plan changes in Feature PR
```

The [C4 source](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and `cascade-feature-code` include receipt write/read, revision calculation and
readiness functions. The supervisor component view connects this owner to the
approval service and Watchdog. Verification locations:
[approval integration](../../tests/test_approval_dispatch_integration.py) and
[Feature tests](../../tests/feature/). Both scope and exact approval revisions
include the sorted dependency declaration, while mutable predecessor completion
state remains outside the receipt.

For a completed Feature whose delivered plan differs from the dispatch receipt,
an operator can call `approve_delivered_feature_revision` with the original
approval commit, review URL, exact source, native merge commit and reviewed full revision digest. Both Git
documents must match the stored approval timestamp. The original approved
document must reproduce the full revision and scope digests in the stored
approval. Its commit can live on a managed planning branch outside the
current checkout's history. The delivered document must exactly match the
current completed revision.
The operator decision appends a dated receipt to the original approval record.
Replays return that receipt. Dispatch keeps using its original authority, and
CI, review identity, architecture acceptance and retirement retain their own
checks.

Routine forge polling can recover an externally advanced native merge. It checks the original source is an ancestor of the final source, the final source is the second merge parent, and the merge is reachable from the observed target. The original review pins stay available for audit. A byte-exact active-to-completed move of the original reviewed Feature document follows the [ordinary reviewed merge contract](../DESIGN.md#review-publication-safeguards); changed content still requires the distinct external-source approval path.

A merged forge review continues to report closeout pending until lifecycle acceptance and checkout retirement. A stored closeout blocker supplies the reason.

After Feature retirement, exact delivery approval resolves the surviving Epic-owned plan. A stale copy in a sibling checkout cannot change the approved revision.

A health poll updates observed target and CI evidence while preserving the verified generation, source, first parent and tree of an already accepted merge.

## Owned review conflict resolution

The [Feature graph](graph.py) gives the Lead a single `FeatureReviewConflict`
turn when the [monitor](../watchdog/DESIGN.md#open-review-observation) reports
an unresolved conflict. The Lead checks the live PR and reproduces the merge
in isolation, then uses the existing repair workflow or reports a concrete
blocker. When GitHub reports a conflict and the current branches merge
cleanly, [mechanical reconciliation](repair.py) incorporates the published
target into the Feature. The [publisher](../review.py) validates the exact
tree, rechecks the remote heads and updates the existing PR source. Only a
fresh forge observation can confirm that the conflict cleared.
The notice leaves completed Tasks, scope approval and publication authority
unchanged. The Architect has no routine second turn. For a completed Feature,
[provider preflight](../agent/DESIGN.md) checks the retained planning team.
An unavailable model used for earlier Tasks cannot block the Lead's response.

The registered Feature entry point [publish_review_resolution](review_recovery.py)
accepts an explicit conflict-path list to start a local merge rather than publish.
The shared [owner-resolution contract](../DESIGN.md#owned-review-conflict-resolution)
checks current canonical ownership and approval, the exact original review and
remote head pair. Semantic conflicts remain in the owner checkout for decision;
restart does not abort or replace the merge. The native `cascade-feature-code`
view links the actual entry point. See [real Git tests](../../tests/test_review_rebase.py).

The independent postcheck in [Watchdog](../watchdog/incident_postcheck.py)
requires actual merge-SHA policy and generation-bearing results in addition to
corrected source checks. Boss joins the returned action identity to the current
registry's accepted source, merge and route before closeout; a verified repair
phase alone does not authorize retirement.

## Periodic delivery handoff

The [Watchdog team delivery check](../watchdog/DESIGN.md#periodic-team-delivery-observation)
binds Feature child TaskMerged byte ranges to the consumed checkpoint cursor,
intended Feature branch and reachable merge commits. Child delivery leases and
ordinary durable queue input take precedence over an additional inquiry.
The `cascade-feature-code` runtime and checkpoint nodes retain the existing
graph writer and shared provider admission. Only independent reconciliation
proof can restore the original receipt obligation; existing Feature acceptance
and integration evidence still govern dependency release and retirement.

## Direct Task supersession

The Feature planning registry binds [`supersede_task`](registry.py) to the
invoking Feature and workspace. The adapter submits the direct Task and exact
decision material to
[Board admission](../board/DESIGN.md#direct-child-supersession-admission)
and returns the typed fence and cleanup result. Task execution evidence
and durable Watchdog admission determine whether work can be preserved before
launch. The [native Feature Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-feature-code`) connects the registry to the adapter.
[Integration tests](../../tests/board/test_child_supersession.py) exercise
unstarted Tasks, dirty checkout preservation and restart after admission.


## Retired Tasks in Feature publication

[Feature publication](publication.py) selects implementation commits from
completed Tasks. It keeps cancelled Tasks as board history after either the
operator closeout proof or the shared automatic
[`review_limit_replacement_satisfies_closeout`](../review_limit_replacement.py)
proof passes against the pinned Feature-owner revision. The automatic route
omits only the cancelled original from expected Task commits; its exact completed
replacement remains required in the publication history.
The [publication builder](publication.py) writes the final Feature tree
into the last Task commit, including accumulated board changes. The shared
proof uses the same lifecycle path list as the publisher to compare delivered
changes. Reports and screenshots under `docs/feature_artifacts/` remain part
of the delivery. The normalized review keeps the exact board tree.
Before replacing the
unpublished branch tail, [Board](../cancellation_feedback.py) pins the former
commit for each scoped cancellation whose admission could otherwise lose Git
ancestry. A retry reads that pin and rechecks matching cleanup and disposition.
The pin preserves replacement merge ancestry when the replaced branch tail
contains the independently accepted Task delivery.
[Publication tests](../../tests/feature/test_publication.py) verify the retained
record and the delivered Task trailers. `cascade-feature-code` links Feature
publication selection to both retirement proofs and the Git provenance pin.

An unpublished Feature branch can have a remote checkpoint containing ordinary
Task commits, their merge commits, and lifecycle changes. If the checkpoint
fails normalized-publication validation, `prepare_feature_publication` classifies
each tagged commit against its completed Task merge action. The exact validated
deliverable must contain that commit, and a successful merge into the owning
Feature must contain the validated source and base and be reachable from the
checkpoint. An existing managed review, an unreceipted trailer or divergent
remote history prevents this classification. The checkpoint must be an ancestor
of the current Feature before the original remote SHA is retained as the
publication recovery ref and exact push lease. A retry after local normalization
requires the same lease, original tree, exact normalized revision and complete
validated Task list.
The final review tree and accepted Task deliveries remain identical.

### Delivered repair and publication recovery

`REQ-FEATURE-REPAIR-HISTORY-001` binds the review tree to the resolved
delivery, the approved Feature document and the complete set of completed Tasks.
The [shared history and exact-candidate checks](../DESIGN.md#review-publication-safeguards)
own the proof against the current target. The Feature owns the selection and
ordering of Task deliverables in that tree.

```mermaid
flowchart TD
    Pair[Validated Task pair] --> Action[Record final validation on the repair action]
    Action --> Delivery[Task merge and durable delivery receipt]
    Owner[Bounded owner resolution] --> Stage[Exact committed merge and authorized paths]
    Delivery --> Reconcile[Reconcile original action under lifecycle lock]
    Stage --> Reconcile
    Reconcile -->|Task delivery| Tail[Verify historical prefix and exact completed merges]
    Reconcile -->|Owner delivery| Proof[Check board history and exact source and target]
    Tail --> Proof
    Proof -->|current| Kind{Accepted mandatory-check Task?}
    Proof -->|stale| Hold[Retain work and outstanding prerequisite]
    Kind -->|yes| Publisher[Recheck scope, policy and remote heads]
    Kind -->|no| Validate[Obtain exact local validation receipt]
    Validate -->|green| Publisher
    Validate -->|unavailable or failed| Hold
    Publisher -->|changed| Hold
    Publisher -->|current| Push[Record checkpoint and push under lease]
    Push --> Match[Match observed source to the publication proof]
    Match --> Acceptance[Independent review and check verification]
```

[Task rollup](../task_rollup.py) calls
[`mark_feature_repair_delivery_pending`](repair.py) before adding a Task to the
merge queue. The action records its validated pair separately from the scheduling
entry. [`reconcile_feature_repair_delivery`](repair.py) joins the completed
child's exact merge evidence to the same action and generation, including the
reserved verifier when required. Selection of the latest live generation and
receipt updates share one locked read of the action ledger. The lifecycle
lock serializes receipt persistence and leaves completed child status intact even when publication is
pending. Missing or mismatched evidence leaves the action at its outstanding
prerequisite.

**REQ-FEATURE-REPAIR-CONTINUATION-001**. Keep an already reserved mandatory
repair with the same team and Task when the registered target advances.
[refresh_reserved_repair_target](repair.py) retains the original admission
and updates the working target only for the same open route, source, policy
and failed jobs on a proven descendant. A lagging GitHub base can explain
the existing failure. It cannot prove a pass, admit a new writer or authorize
publication. The publisher still validates the current candidate and both
remote heads.

Once the monitor observes the current repair PR merged, a repeated
[publication request](../review.py) returns its existing review. Only
merge reconciliation checks the landed target and accepts delivery.
This keeps the expected target advance out of publication failure handling.

**DEC-FEATURE-REPAIR-CONTINUATION-001**. [resume_exhausted_repair](repair.py)
reuses the original request, budget and unstarted SWE operation. A fresh
matching failure and the authenticated operator grant allow a single queue
event. Replay returns the recorded request. The [late repair journey](../../tests/test_late_repair_convergence.py)
covers target advancement, expired evidence, replay and independent restoration.

Queue admission order matters during original Task recovery.
[`late_original_delivery_base`](repair.py) joins the original queued request to
the admitted parent-lifecycle mismatch fingerprint, including its original
validated source and base, owner, approval and completed-parent observation.
Only the current unique legacy generation with the original Task and
introduction authority can supply this join. For colocated roots the exact
admitted introduction head is the merge target; its difference from the tested
base is limited to the Feature's lifecycle paths. For split roots, the tracking
introduction is proven in its owning repository and the original product target
observation supplies the merge target. The Task delivery consumer verifies the
canonical completed child, unique exact merge event and ordered Git parents.
The receipt, including the original pair and repair identity, is persisted under
the lifecycle lock. A replay after merge or queue removal finds the same
receipt without a new merge claim. A missing or ambiguous admission, a changed
pair or generation, or a missing exact merge keeps the prerequisite pending.
The original claim and budget remain bound to the existing action. An open-review
child requires its explicit repair linkage and introduction ancestry.


[`continue_mechanical_review_repair`](repair.py) materializes a clean admitted
merge in the registered owner checkout without launching a provider. A bounded
semantic repair consumes its admitted owner session and retains the same
action without reserving a Task. The registered tool can
[start that merge](repair.py) with the persisted path allowance. [`_owner_reconciliation_delivery`](repair.py)
requires the exact committed pair and uses the isolated merge preview to
reject undeclared implementation edits outside the conflicting files. The
mechanical lane also matches the admitted
merge tree. The stage receipt records the resolution
material and the admitted authority. A changed source, dirty checkout or
changed approval or policy withholds further delivery. When the admitted request
requires a separate independent verifier, the repair remains delivery-pending until
a separate verifier is reserved and its exact completed delivery is joined.
The owning Feature roles can select the separate verifier slot through
`mint_task` with the original `repair_request_id`, `repair_verifier` and assigned
skills. [`repair_verifier_candidate`](repair.py) authenticates the implementation
merge and compares the live product tree at assignment and dispatch. At receipt
reconciliation it compares the verifier's tested base to the implementation merge
and the current product tree to the verifier's delivered merge, with lifecycle
checkpoints accounted for. The review target and check policy remain bound.
Missing or failed verification and changed relevant bytes withhold readiness.
Changed verifier inputs return the same unpublished action to delivery pending.
Replay of identical material joins the persisted reservation and green validation
pair through [`reconcile_feature_repair_delivery`](repair.py).
The exact publication proof binds the verifier receipt through
[`_scoped_repair_authority`](../review.py). Watchdog includes verifier assignment,
validation and publication evidence in the lifecycle-lock comparison before
writing a verification receipt.

Ordinary publication uses [`_build_publication_tail`](publication.py) to
replay integrated deliverables in ancestry order and preserve the final tree.
The remote checkpoint, original local source and normalized result are pinned
in the same Git ref transaction as the source-branch update. A retry compares
the exact normalized commit and original tree with the pinned checkpoint.

Scoped Task repair publication uses [`_prepare_delivered_repair`](publication.py)
to retain the original review source and the delivered merge ancestry, including
the repair introduction and any merged Epic target. It checks the current
introduction authority, approved Feature, historical published Task set,
completed merge receipts and final physical board. Product edits after the
last validated merge require fresh delivery. The exact candidate identity binds
the complete Task history and Feature/Task record paths. This also permits a
subsequent repair to recover a prior retained history from its settled receipt.

[`ensure_feature_review`](../review.py) checks
`_scoped_repair_publication_pending` on restart. Early binding of the original
review generation can take place while the child is still running. Once the
delivery is receipted, a missing exact candidate proof still requires
publication on that generation. After interruption, the publisher rechecks
the retained history, verifier delivery, approval scope and check policy.
It reuses the accepted Task checkpoint for a mandatory-check repair or the
settled validation receipt for other repairs. The original forge review and
advertised refs must agree before it records the candidate.

If the forge still reports the previous head after the push, the publisher
waits for the candidate to appear. On replay,
[`_task_publication_recorded`](../review.py) checks the delivery and
candidate fingerprint against the original action. The checkpoint must
match both branch names, the old source, the target and the new source.
A missing or mismatched checkpoint cannot authorize a second push or
prove publication. A later repair can reuse that matched receipt to
recover its published Task history.

The owner repair tool and supervisor use this same path.
The [shared publication safeguards](../DESIGN.md#review-publication-safeguards)
describe the source lease and refusal behavior. [`mark_feature_repair_publication`](repair.py) joins
the observed candidate proof to its original action and records the verifying
stage. Watchdog checks forge restoration separately from Task acceptance and
the forge's approval and merge gates.

The [native Code views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connect `cascade-task-code`, `cascade-feature-code`, `cascade-teams-code` and `cascade-boss-code`
to the delivery join, stage receipt consumer and review poller. The [Boss
closeout gates](../boss/DESIGN.md) maintain the independent acceptance and
retirement obligations.

## Stacked publication history

**REQ-FEATURE-STACK-001** requires [publication](publication.py) to preserve
the integrated Task changes and the selected predecessor's published history.
Ordinary normalization preserves the exact tree above the unique shared base.
Private predecessor documentation inherited at dispatch must stay out of
every published commit. A missing target, ambiguous base or unverified change
of lineage stops publication. Later target-only changes stay on the target.
For [parallel open reviews](../DESIGN.md#unpublished-stacked-review-selection)
the registered combined commit bounds the Task history. Publish against the
Epic and identify the included prerequisites in the PR description.

**REQ-FEATURE-STACK-002** keeps the Feature branch available for additional
work until publication succeeds. The team's Task acceptance and closeout
provide the handoff. The supervisor waits for an active Feature turn to finish. A failed attempt must preserve dispatch history and
allow more accepted Tasks or updated closeout notes without operator approval.

**DEC-FEATURE-STACK-001**. [prepare_feature_publication](publication.py)
builds a disposable Git candidate using a private index. Each accepted Task
contributes one commit in integration order. The candidate must reproduce the
working tree exactly before separating inherited notes. [push_candidate](publication.py) pushes the candidate
SHA with an exact lease, including an absent branch on first push. A private
pending ref maps the candidate to its source for recovery if the forge
response is lost. The supervisor discovers an existing PR before creating one.
Scoped repairs keep their existing validation and publication protocol.

**DEC-FEATURE-STACK-002**. After the forge confirms the PR,
[adopt_feature_publication](publication.py) advances the working branch only
if its original head still matches. The same transaction preserves the
dispatch checkpoint and normalized tip under `refs/cascade/publication-dispatch`.
[publication_original_tip](publication.py) follows tree-equivalent pairs and
checks continuity of the active card for [Watchdog](../watchdog/DESIGN.md#dispatch-authority-after-publication).
An interrupted attempt leaves the original branch available for a fresh build.

**DEC-FEATURE-STACK-003**. A dependent can inherit a completed predecessor
plan and `DESIGN.md` edits committed locally after the predecessor PR opened.
When the shared base is the registered fork, [_exclude_predecessor_notes](publication.py)
removes that documentation delta in a temporary index for each Task commit.
Reapplying the delta must reproduce each original tree exactly. A conflict or
other unpublished path requires reconciliation. The resulting history starts
at the advertised PR head. The [publisher](../review.py) verifies that head
against the live predecessor before sending the candidate.
That commit can still show the predecessor as active. Leave the inherited
plan in the candidate and read the predecessor's current state through
[Workspace](../workspace/DESIGN.md#work-ownership-and-retirement).

Only after forge confirmation does adoption update the dependent checkout.
A local checkpoint with the candidate tree and the untouched source as its
parent preserves dispatch ancestry. It stays outside the PR. The [scripted
retry](../../tests/lifecycle/README.md#interrupted-stacked-publication) checks
the remote history, local closeout and restart. The [Git tests](../../tests/feature/test_publication.py)
exercise independent edits in the same file and an overlapping change.

## Stack publication recovery

**DEC-FEATURE-STACK-RECEIPTS**. [stack_publication_evidence](publication.py)
reads the accepted set through [publication_task_receipts](../task/action_recovery.py).
An earlier rewrite may have removed the original merge commits. Preserve
that prefix only if its receipts are unchanged and its normalized commit is
still an ancestor. Verify additional Tasks against their TaskMerged events,
Git parents and presence in the Feature. Missing or altered prior receipts
stop publication. A previous attempt cannot freeze the set of Tasks.

[Review](../review.py) verifies the advertised predecessor or selects the
Epic after verified integration. [publish_for_team](publication_status.py)
records a bounded explanation and attempt time, updates the board and sends
the Feature team one notification per distinct failure on a given head.
[Task delivery](../task_rollup.py) starts publication only after saving the final merge receipt.
[Completion reconciliation](../completion_reconcile.py) backs off automatic
retries from 30 seconds to 15 minutes. A changed Feature head or directed
retry bypasses the delay. Successful publication clears the error.

Feature integration can retire the checkout while the Epic still needs
its local branch. [Epic cleanup](../workspace/DESIGN.md#local-branches-after-epic-closure)
releases idle Feature and Task branch names after the Epic closes.
Recovery refs preserve the exact local tips, including commits rewritten
during publication.

```mermaid
flowchart LR
  A[Accepted Tasks and Feature closeout] --> B[Build and verify candidate]
  B --> C[Verify published target]
  C --> D[Push exact SHA and find or open PR]
  D --> E[Adopt confirmed tip and monitor]
  B -->|Failure| F[Report error and retain branch]
  C -->|Failure| F
  D -->|Failure| F
  F -->|New work or retry| A
```

[Git tests](../../tests/feature/test_publication.py) and the
[scripted lifecycle](../../tests/lifecycle/test_approval_to_rollup_scenario.py)
cover lease failures, restart, legacy rewrites, late delivery and target isolation.
