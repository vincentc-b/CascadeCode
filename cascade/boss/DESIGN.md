# Boss orchestration design

Purpose: coordinate cross-tier rollups, Task merges, completion gates, and operator status. Interfaces are the boss graph, `merge_task_branch`, completion/rollup handlers, orphan detection, and `BossView`. Owns `REQ-BOSS-001` (integration respects tier gates) and `DEC-BOSS-001` (merge authority stays outside ephemeral Task agents).

Evidence: source and test references are linked from the implementation, navigation, integration, and closeout sections below.

Known gaps: publication remains dependent on exact accepted architecture lineage and cannot be inferred from a successful merge alone.



[Completion reconciliation](../completion_reconcile.py) shares the review
sweep's forge observations. A merged original PR can supersede a still-unpublished
parent repair once its children finish. The Epic receives the retained branch
for inspection. After restart, a missing `FeatureCompleted` event triggers a check of the
observed target. A local completion commit still awaiting publication needs a
push. An already synchronized Epic can resume the handoff immediately.
For local delivery, reconciliation also revisits a registered completed Feature
whose Epic has not received the event. Resume integration of the terminal card
and verify its parent and status in the Epic before notifying it or retiring the checkout.

## Delivery and closeout

[Task delivery](../task_rollup.py) distinguishes a queued validation from
a historical receipt. Review, retry admission and merge use the same pending
evidence lookup. [Task merge](merge.py) checks the Architect decision and accepted validation
pair against the actual Git candidate under the lifecycle lock. The existing
equivalent-commit rule still applies. Changed heads return to validation.
Before marking the Task complete, automated delivery saves the merge identity
on the queued action. [Recovery](../task_rollup.py) checks the parent queue
under the same lock and appends a missing `TaskMerged` before clearing the
pending identity. A lost acknowledgement cannot duplicate the event. Rollup
waits for this handoff. A toast has no effect on delivery.

[Rollup](rollup.py) respects the final [Lead review](../feature/DESIGN.md#approval-evidence-and-readiness)
on automated Features with a configured team. The merge hook can run before
queue delivery. The queue cursor and checkpoint identify unread work and
pending steps. An admitted Feature turn still owns the review even if the
checkpoint has no next step and the Lead is checking readiness on its own
thread. [The final review journey](../../tests/feature/test_graph.py) covers
the handoff and release. Once complete, Cascade can
synthesize closeout from the final children and publish without another role
turn or approval record. Manual delivery retains its existing path.

[Boss candidate selection](view.py) leaves retained Tasks under a Feature in
`3_completed` to [orphan reporting](orphans.py). Neither a backlog Task nor
a stale-parent retry should acquire the dispatch lock for a closed owner.
A repair that reopens the Feature makes its children eligible for normal
selection again. [Dispatch reconciliation](../../tests/test_approval_dispatch_integration.py)
checks this transition without deleting historical documents.

### Scoped reconciliation and release checks

**DEC-BOSS-SWEEP-001**. [on_task_merged](rollup.py) limits immediate completion
work to the owning Feature and its Epic. Periodic and startup
[reconciliation](../completion_reconcile.py) still covers other owners and
stack retargeting. A global [review sweep](../review.py) skips a closed direct or integrated stacked
review only when both documents are physically completed on trunk, match the
original route, and neither checkout remains registered. Explicit observations
and scoped recovery still run. A verified terminal receipt missing its
`EpicCompleted` event re-enters the ordinary idempotent completion gate.

**REQ-BOSS-CHECKS-001**. The [forge adapter](../tracking.py) combines project
and forge requirements for the exact product-trunk merge. A missing mandatory check
keeps delivery pending even on an unprotected target. Malformed policy or
unavailable evidence prevents verification. [Adapter tests](../../tests/test_tracking_find.py)
cover this decision independently of source-branch results.

### Delivering local Feature completion

**DEC-BOSS-LOCAL-TERMINAL-001**. For local delivery without a forge review,
[Feature rollup](rollup.py) integrates the work before recording completion in
the owning checkout. If the registered Epic still contains its active copy,
[merge_feature_branch](merge.py) integrates the new completion commit through
the same lifecycle checks. The Epic copy must show completion under the
correct parent before the FeatureCompleted event. A busy merge defers the event
until reconciliation. This preserves [exact mutation ownership](../board/DESIGN.md#automated-lifecycle-writer-boundary).
[Route tests](../../tests/war_room/test_dispatch_routes.py) cover both the
ready-to-close prompt and an interrupted handoff.

### Child completion evidence

**REQ-BOSS-ACCEPTED-INVENTORY**. A human request through
[confirm_epic_complete_result](epic_complete.py) atomically records the Epic,
approval and sorted child scope under `.cascade/close_requests/` on the
operator trunk. A changed scope requires human renewal. [Restart reconciliation](../completion_reconcile.py)
and a current accepted observation rejoin the lifecycle fence. The ordinary
Epic gate checks the union of declared and parent-linked children, the pinned
review tree, current delivery and repair obligations. A child blocker retains
the affected IDs. A verified terminal Epic follows its existing retirement
receipt. Only the Epic publication path may create or reuse a leased review.

```mermaid
flowchart TD
    Human[Authorized close] --> Intent[Atomic close scope]
    Intent --> Sweep[Observe all owned reviews]
    Restart[Lifecycle recovery] --> Sweep
    Sweep --> Fence[Recheck generation and evidence under lock]
    Fence --> Proof{Accepted merge and intended integration}
    Proof -->|Missing or changed| Hold[Keep per-child prerequisite]
    Hold --> Restart
    Proof -->|Direct or proven parent squash| Verify[Independent acceptance and repair postcheck]
    Verify -->|Pending| Hold
    Verify -->|Verified| Delivery[Canonical target and one completion event]
    Delivery --> Gate{All children eligible and scope current}
    Gate -->|No| Hold
    Gate -->|Yes| Publish[Verify remote base and publish Epic review]
    Publish --> Review[Review and CI run concurrently]
    Review -->|failed checks| Team[Epic team resolves or plans follow-up]
    Team --> Review
    Review -->|accepted| Approval[Human merge and independent trunk CI]
    Approval --> Retirement[Guarded worktree retirement]
```

The [stacked recovery tests](../../tests/test_stacked_review_recovery.py)
exercise Git ancestry and duplicate release. [Epic closeout](../../tests/boss/test_epic_complete.py)
exercises pending CI, concurrent requests and restart.

Explore **Boss** in the [supervisor component view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
to open `cascade-boss-code`. [The model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
links the [Feature Task rollup](rollup.py), [Epic publication and closeout](epic_complete.py),
and [review publication](../review.py) to the [Board disposition proof](../cancellation_feedback.py)
and [Workspace physical reader](../workspace/closeout.py).

`REQ-BOSS-CHILD-001` allows a cancelled direct child to discharge its own
closeout obligation after complete teardown and one exact authenticated
disposition. Boss requires the projected parent and child to match canonical
cleanup, owner, request and decision. The physical read independently requires
each child and its parent at their expected paths in the committed review tree,
including the feedback on that physical parent. Missing, stale, conflicting or
duplicate copies hold closeout. A replacement releases general closeout only
after matching delivery acceptance on the intended target. A decision to cancel
the parent leaves closeout held. Retired children stay in history and supply
neither completion handoffs nor dependency delivery.

`DEC-BOSS-CHILD-001` uses keyed Git reads for the physical proof so the merged
board cannot fill a missing copy. `_epic_close_blocker` evaluates current
obligations before review. `_incomplete_epic_review_children` reads the registered
Epic's committed tree before publication. Split reviews retain the separate
tracking commit in `EpicReviewSnapshot.tracking_revision`. The lifecycle
lock serializes disposition, dispatch and closeout. Publication pushes
the checked commit. The later merge check needs only the registered review.

`_all_child_tasks_completed` uses the same cancellation proof for Feature rollup,
including the Feature owner commit. Feature publication records delivered Tasks in
its linear implementation history and retains the original Git evidence for
cancellations when it folds the branch. Workspace requires the exact cancelled
descendant and its disposition to survive checkout retirement.
For [review replacements](../feature/task_review.py), the superseded Task
points to the new direct child. Rollup still requires that child to deliver.
No separate cancellation decision is needed for a change of implementer.
[Feature turns](../feature/task_review.py) report this same check so a team
working in an older checkout can rely on the live delivery result.

The one non-operator retirement route is an automatic Task replacement after
the Feature's review limit. The shared
[`review_limit_replacement_satisfies_closeout`](../review_limit_replacement.py)
proof requires the cancelled Task's exact `task-review:<replacement>` identity and
generated reason, terminal cleanup, a terminal review request (failed attempts can lack a validated commit), the subsequent
single replacement mint, that replacement's review receipt, and its exact
two-parent `TaskMerged` commit. The pinned Feature-owner history must retain
either that merge or exactly one first-parent normalized publication commit for
the replacement whose stable patch identity matches the merge's reviewed
first-parent patch. Both patch IDs exclude only the lifecycle paths defined
by [Feature publication](../feature/publication.py). This allows the last Task
commit to carry board changes while preserving the check on every other path.
[Regression tests](../../tests/boss/test_review_limit_replacement_closeout.py)
adopt the publisher's actual history before repeating closeout.
A three-way reverse of the reviewed transition must still
affect the pinned tree; an already-absorbed reverse proves the delivery was
removed, while later evolution of delivered paths remains valid. A trailer or
completed card alone is insufficient. The replacement must be completed under
the same Feature. Boss closeout and Feature publication repeat the same proof
against the pinned Feature-owner tree on restart; missing, reordered, mismatched,
incomplete, removed, reverted,
duplicate, or forged evidence keeps closeout held. This route does not create
cancellation feedback and cannot satisfy an operator cancellation, which
continues to require the authenticated Board disposition above. When both
routes occur under one Feature, Boss evaluates
each retired Task independently: an automatic replacement cannot erase valid
operator proof, and valid automatic evidence cannot excuse missing or forged
operator feedback.

Feature publication and closeout use the original review events. After
acceptance and retirement the existing completion receipt covers the direct
Feature delivery in its Epic. Watchdog can prune the queue. Later changes
to a delivered file are ordinary engineering work.
[Epic checkout retirement](../workspace/DESIGN.md#work-ownership-and-retirement)
checks the integrated branch without replaying those Task decisions.

```mermaid
flowchart LR
    Check[Read current merged child obligations] --> Auto{Exact review-limit replacement trail?}
    Auto -->|No| Match{Canonical cleanup and disposition match?}
    Match -->|Yes| Copies[Read physical copies at the pinned revision]
    Auto -->|Yes| Copies
    Copies -->|Match| History{Reviewed merge or matching delivery patch retained?}
    History -->|Yes| Review[Check reviews and comments]
    History -->|No| Hold
    Match -->|No| Hold[Keep parent closeout held]
    Copies -->|Missing or changed| Hold
    Hold --> Later[Retry from persisted cleanup and decision]
    Review --> Recheck[Recheck accepted review generation before retirement]
```

[Child supersession tests](../../tests/board/test_child_supersession.py) cover
interrupted feedback, dispatch fencing, replacement acceptance and independent
proof failures. The [Epic review journey](../../tests/lifecycle/test_operator_trunk_closure_journey.py)
covers acceptance and retirement. [Feature publication tests](../../tests/feature/test_publication.py)
cover folded history and cancellation proof readback.

For an active Feature awaiting independent repair verification, Boss releases
the lifecycle lock before [publication](../feature/publication_status.py)
inspects the exact candidate and board history. For an
[accepted mandatory-check Task](../feature/DESIGN.md#delivered-repair-and-publication-recovery),
the delivery and leased push checkpoint provide publication evidence.
Other scoped repairs still require the local validator. The publisher
rechecks the review generation, scope and remote heads under the lock
before a push. A checkpoint alone cannot prove a successful check or merge.
The [repair journey](../../tests/test_late_repair_convergence.py) exercises
this path through closeout reconciliation.

During Feature completion reconciliation, Boss records the observed disposition
of the polled review before checking its acceptance evidence. This lets the
War Room show an Epic-target merge while exact-generation verification is still
pending. Only the closeout checks below can emit Feature completion.

`REQ-BOSS-CLOSEOUT-001`: Normal Feature closeout checks child completion,
comments and review gates under the canonical lifecycle lock. A completed-path
Feature can still have an open review; document position alone is not forge
acceptance. [current_feature_obligation](rollup.py) also requires the current
repair generation's reserved or original child to be terminal without a live lease, the
current approval and dependencies. For review-enabled delivery it consumes the
shared [Feature delivery projection](../review.py) and requires exact acceptance
of the current generation plus independent ancestry of that merge on the
intended Epic branch. A merge callback, green checks, a closed forge row, stale
heads, or an accepted merge that is absent from the target cannot authorize the
completion event. Open-review repair first asks Watchdog for a fresh independent
postcheck outside the lifecycle critical section; only the resulting exact action,
generation, corrected-head, required-check and Epic-integration receipt can make
that repair historical. Boss consumes the fresh return value instead of trusting
the action's prior verified phase, so a later failed run, target drift or
unavailable policy blocks completion. Review-disabled delivery retains its
supervised local merge proof. This predicate runs before the completed fast path
and its result gates both `FeatureCompleted` and checkout retirement.
Repair publication deliberately retains an active Feature document in its source
checkout. After the independent receipt verifies the accepted merge on the
intended Epic target, Boss moves that exact source document to completed before
retirement proof. Admission, green checks, publication, or forge acceptance alone
cannot perform this terminal source mutation.
In split-root operation, a completed tracking projection with an exact
delivery-pending repair can still enter guarded review publication; it is not
mistaken for terminal delivery merely because the tracking copy is completed.
For the legacy repair route, the active delivery generation may exist before its
review is published. [`current_feature_obligation`](rollup.py) consumes the
Feature's admission-bound receipt for an original queued request before the
admission and publication gates. A missing exact receipt retains the delivery
prerequisite even for a completed child. The supervisor completion sweep
consumes the settled original merge action, including after queue removal.
Once the exact repair child is delivered and all current gates pass, a missing
or older published generation is `review_not_published`, selecting idempotent
review publication/recovery even for a completed-path Feature (including split
tracking/product roots). An open current review or newer mismatched publication
cannot authorize closeout or trigger a replacement review; scoped open-review
repairs still use the independent postcheck and original-review publication path.

Epic review preparation accepts a Feature in `3_completed` with status `cancelled` only
when cleanup completed without error and the canonical Epic contains the matching
resolved `continue_reduced_scope` feedback (same child, parent, reason and
cancellation timestamp). The cancelled Feature remains historical, not delivered;
missing, stale, unresolved, replacement/replan or parent-cancellation dispositions
still block this gate. The publication checkout must not contain an open child copy.
All normal review, architecture, and comment gates continue to apply.
`DEC-BOSS-CLOSEOUT-001`: Keep supervised Git integration and rollup outside the
Task agent, preserving validation evidence and returning refusals to its durable
queue instead of discarding the source checkout.
Under `REQ-BOSS-001`, Boss invokes Workspace's descendant-aware retirement proof under
the existing lifecycle authority after accepted Feature/Epic closeout. Boss logs
the proof's missing evidence and owner action and leaves the branch, checkout and
registry intact on refusal; it does not rank board copies or maintain a second
retirement ledger. Workspace independently rereads the same shared Feature
delivery projection before it persists descendants, so a stale callback or an
unsynchronized intended Epic target cannot exploit time between Boss closeout
and checkout retirement.
Boss obtains the Watchdog postcheck before the lifecycle lock on every normal or
already-terminal Feature path. `_current_open_review_postcheck_matches` accepts
only the greatest active repair identity, or—when no repair authority remains—a
fresh receipt matching the externally accepted original source and merge. A
`superseded_unexecuted` action therefore clears only its execution obligation;
it cannot satisfy delivery, emit completion or bypass the exact CI, approval and
architecture gates. Restart repeats the observation and emits the completion
event at most once.

`REQ-BOSS-MERGE-001`: Boss Task, Feature and Epic acceptance delegates to
Workspace's exact lifecycle merge gate while retaining the lifecycle lock,
comment and architecture gates, current delivery evidence, source cleanliness
and target preflight. Refusals preserve exact kind, affected IDs, evidence paths,
diagnostic and owner action for recovery. Boss does not repair, delete, rank or
choose physical board copies. Epic promotion permits only the established
activation-pointer resolution and still refuses every unrelated conflict.

The [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connect `cascade-context` → `cascade-containers` →
`cascade-supervisor-components` → `cascade-boss-code` for
`element.component.boss`. [Workspace](../workspace/DESIGN.md#work-ownership-and-retirement)
owns branch preflight and retirement; [Task](../task/DESIGN.md) owns validation
and durable attempts; [package review contracts](../DESIGN.md#delivery-and-review-boundaries)
own forge state. These functions collaborate within the local supervisor.

| Entry point | Responsibility |
|---|---|
| [merge_task_branch](merge.py) | Under the lifecycle lock, validate accepted delivery, target and comments, then integrate and persist completion. When both owner and trunk Task documents exist, completion moves the physical trunk copy independently of request-local board snapshots. |
| [promote_epic_to_trunk](merge.py) | Under product-trunk preflight, consume the same exact physical/history gate and preserve the managed activation-pointer exception. |
| [retry_pending_task_merges](../task_rollup.py) | Resume durable queued actions; retain source/target validation metadata and attempt history. A dirty owning Feature checkout is a pre-attempt wait, not a failed Task; see the [shared delivery contract](../DESIGN.md#delivery-and-review-boundaries). |
| [try_complete_feature](rollup.py) | Serialize rollup; stage completed document for review and reconcile accepted closeout. |
| [_complete_verified_repair_source](rollup.py) | After the fresh closeout gate, persist the retained active source document as completed before retirement; absent or already terminal source is an idempotent no-op. |
| [reconcile_open_review_repair](../watchdog/incident_postcheck.py) | Collect fresh forge/check evidence before the lifecycle lock and persist an unchanged exact-generation verification receipt. |
| [current_feature_obligation](rollup.py) | Join the current repair delivery prerequisite under the lifecycle lock and fence closeout and retirement to the current review generation. |
| [_current_open_review_postcheck_matches](rollup.py) | Bind the fresh postcheck result to the greatest scoped repair action before any closeout side effect. |
| [feature_delivery_view](../review.py) | Derive retained Feature ownership and delivery phase from current local review, repair, completion, and target evidence without polling the forge. |
| [feature_review_generation](../review.py) | Read immutable per-generation review facts; top-level fields remain the current compatibility projection. |
| [feature_review_pending](../review.py) | Read an unclosed registry row or the completed-document preparation window; missing acceptance is not a completed delivery receipt. |
| [_require_repair_review_route](../review.py) | Compare a repair review's URL and source/target route with fresh forge facts before reuse or acceptance. |
| [_require_open_review_repair_identity](../review.py) | Join scoped repair publication to the admitted original review identity, observation or checkpointed action. |
| [matching_exact_result_receipt](../review.py) | Re-read the Task-owned settled receipt and compare complete candidate, review, profile and runtime identity before acceptance and independent repair verification. |
| [_actual_accepted_merge_identity](../review.py) | Require forge URL, route, source, actual merge SHA and observed target head for the current review generation without substituting ancestry or the prospective candidate. |
| [_accept_current_review_generation](../review.py) | Admit closeout only when the current candidate receipt and accepted Feature identity agree, then atomically recheck generation, URL, evidence revision, route and observed heads before closing the row. A proven lifecycle-only source move uses the ordinary review gates, not an additional approval of unchanged content. |
| [ensure_feature_review / reconcile_feature_review_completions](../review.py) | Publish and observe current forge evidence; call closeout after acceptance. |
| [poll_feature_reviews](../review.py) | Reconcile the scoped action from durable delivery, select publication while its bound generation lacks a candidate proof, and join the observed proof before independent verification. |
| [task_lifecycle_lock](../task/lifecycle_lock.py) | Reentrant process lock then tracking-trunk `flock`; synchronizes execution, actions and lifecycle mutation. |
| [prove_terminal_retirement](../workspace/integration_worktree.py) | Recheck terminal shared Feature delivery, then verify and canonically persist every terminal descendant before best-effort checkout retirement. |

A lifecycle push can advance the observed target after acceptance.
For the same accepted source and merge, [`_accept_current_review_generation`](../review.py)
refreshes the observed Epic target after local ancestry and
registry generation checks. The independent postcheck requires that current
pair. [`try_complete_feature`](rollup.py) obtains a fresh receipt before its
locked closeout gate. The gate joins the corrected source to the accepted
merge and current target. A stale pair keeps the completed Task history and leaves
the repair awaiting verification.

The [completion sweeper](../completion_reconcile.py) calls
`reconcile_feature_review_completions` before reevaluating Feature and Epic
lifecycle gates. A retained checkout can outlive a completed delivery.
For background scheduling only, a closed direct Feature review can skip a
forge read when both merged records are complete, both canonical completed
documents are tracked and clean on trunk, all visible Tasks are terminal
and the repair ledger confirms no active repair. Missing evidence, dirty
documents and ledger read errors keep the review eligible. Explicit requests
and supplied observations bypass this filter. It writes no acceptance state.

### Stacked review closeout

In a stack, the child PR targets another Feature branch in the same Epic. That
Feature is the predecessor, even when the plan lets both Features start
independently. [Stack reconciliation](../review.py) checks the registered
route and records the original review identity, source and merge commits.
A review merged into a predecessor Feature can remain pending until the
intended Epic target contains the child merge. For a squash of the predecessor,
the predecessor's accepted source must contain the child merge and its accepted
integration anchor must be on the Epic line. The current accepted-generation
gate verifies the accepted merge route before finalization. Replay reads the registry and
target, checks durable completion evidence, and emits a transition only when a
completion is newly recorded. The native `cascade-boss-code` view links the
sweep, stacked acceptance and accepted-generation gates.

`REQ-BOSS-STACK-RECOVERY-001`: An accepted child review on a predecessor is
released to its intended Epic only when the current generation still names the
original URL and exact source and merge commits, the forge reports the same
accepted review, and local and fetched Epic ancestry prove the route. A predecessor ref
may be retained or deleted; its absence is not evidence of Epic integration.
The canonical completed Feature document must be present under the correct Epic
before completion is emitted. Open, unmerged, wrong-target, contradictory or
unavailable observations keep a named prerequisite.

`DEC-BOSS-STACK-RECOVERY-001`: Join the registry generation, dispatch route,
physical Git proof and canonical board under the existing lifecycle and registry
fences immediately before finalization. The existing completion event gate owns
idempotency across sweeps and restart. `_merged_review_record` may admit a
native target move only for the original PR identity and source; it cannot
rewrite the original acceptance pins. `_reconcile_stacked_acceptance` consumes
the accepted merge and intended Epic route. Closed stacked rows replay the
original and predecessor observations through the same Git and CI checks.

When both PRs merge between polls, the forge can delete the predecessor
branch before Boss observes the child merge. The predecessor's forge receipt
can supply the missing tip if its source is the exact child merge, that
commit is an ancestor of the predecessor merge, and the observed Epic head
contains that merge. This lets Boss record the child receipt before the
predecessor finishes closeout. The child waits at `verify_stack_predecessor`
until predecessor acceptance is proven. A conflicting live tip still blocks
reconciliation. Boss never recreates the deleted branch.

For a generation-zero parent targeting the Epic, the
[registered sibling check](../review.py) can explain the changed source
when the forge allows operator delivery. It requires an ordinary child
generation on the same forge, the original predecessor tip as the first
parent, the published sibling source as the second and a merge tree identical
to the sibling tree. Extra edits, repair generations and required reviews
retain their existing approval checks. Watchdog repeats this proof during
[the independent postcheck](../watchdog/DESIGN.md#open-review-observation).

Once integration is proven, `_finalize_merged_review_record` reads the Epic
card. If it is still active, `_stack_completion_matches` requires the Epic
copy to match the published card and the registered Feature checkout to
contain only the exact move to `3_completed` and status change. Boss can
then commit and push that move to the Epic. A missing card or an unproven
move leaves `complete_canonical_feature` pending. An already completed
card needs no additional commit.

[`stacked_release_current`](../review.py) binds
the receipt to the generation, accepted source, merge and parent.
[`_emit_feature_completed`](rollup.py) compares the observed row under the
registry lock inside the lifecycle fence and checks the intended Epic feed
before append. Replay can recover a missing receipt from that event.
`current_feature_obligation` and
`_child_feature_satisfies_closeout` hold the parent gate until that same delivery
generation and canonical completion agree. No local board state stands in for
forge acceptance.

```mermaid
flowchart TD
    Review[Fresh original review and generation] --> Pins{Source, merge and route pins agree?}
    Pins -->|no or unavailable| Wait[Retain typed prerequisite]
    Pins -->|yes| Tip{Predecessor tip available?}
    Tip -->|deleted| Receipt{Exact tip proven by predecessor receipt?}
    Receipt -->|no| Wait
    Receipt -->|yes| Child[Record child merge]
    Tip -->|verified| Child
    Tip -->|unknown or conflicting| Wait
    Child --> Git{Predecessor accepted and Epic integration proven?}
    Git -->|no| Wait
    Git -->|yes| Card{Epic card completed?}
    Card -->|active| Move{Exact local move and unchanged Epic card?}
    Card -->|missing| Wait
    Move -->|no| Wait
    Move -->|yes| Push[Commit and push completion to the Epic]
    Push --> Fence[Recheck generation, heads and canonical completion]
    Card -->|yes| Fence
    Fence -->|changed or incomplete| Wait
    Fence -->|current| Release[Record completion once for intended Epic]
    Wait --> Review
```

The native [Boss Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links [`_merged_review_record`](../review.py),
[`_reconcile_stacked_acceptance`](../review.py),
[`_registered_stack_advance`](../review.py),
[`_stack_completion_matches`](../review.py),
[`current_feature_obligation`](rollup.py) and
[`_child_feature_satisfies_closeout`](epic_complete.py). The
[stacked recovery tests](../../tests/test_stacked_review_recovery.py) and
[Epic closeout tests](../../tests/boss/test_epic_complete.py) are inspectable
verification scenarios.


```mermaid
flowchart TD
    Queue[Durable validated Task action] --> Decision{Feature team decision}
    Decision -->|wait for correction| Hold[Keep delivery queued without spending a revision]
    Hold -->|sibling completed and merge in Feature history| Recheck[Synchronize and repeat verification]
    Recheck -->|fresh validated pair| Queue
    Decision -->|revise or replan| Team[Return feedback to Task]
    Decision -->|original at limit| Replace[Dispatch one replacement]
    Decision -->|accept| Pair[Check current source and target]
    Pair -->|current and gates pass| Merge[Merge Task and persist terminal record]
    Pair -->|stale or refused| Preserve[Preserve work and recovery evidence]
    Merge --> Rollup[Current repair, child, comment and approval gates]
    Rollup --> Review[Publish Feature review; stage completed document]
    Review --> Receipt{Exact candidate receipt still matches?}
    Receipt -->|no| Preserve
    Receipt -->|yes| Accept[Observe actual forge merge identity]
    Accept --> Target{Accepted merge on intended Epic target?}
    Target -->|no| Preserve
    Target -->|yes| Source[Persist verified repair source as terminal]
    Source --> Event[Emit FeatureCompleted once]
    Event --> Proof[Workspace delivery recheck + descendant persistence + canonical readback]
    Proof -->|complete| Close[Attempt retirement]
    Proof -->|refused| Preserve
```

An admitted scoped open-review repair reuses the original review only when its
durable URL, forge, source/target route, observed generation and heads still
agree with the registry and a fresh forge snapshot. Its current generation then
records the newly published source and target heads under the same URL and
publication action. Merged, closed, missing, unknown or conflicting forge facts
stop this route before push or review creation. Other already-admitted legacy
delivery routes may retain their linked follow-up behavior; they cannot be
selected by an open-review repair action. Registry writes are atomic, so restart
joins the checkpointed repair generation without creating a duplicate review.
The generic open-review poller never pushes a scoped repair under an earlier
generation. It routes a delivered repair through `ensure_feature_review`,
which normalizes the owned source, validates the exact remote target candidate
under the existing cumulative budget, re-observes both review heads, leases the
source push and atomically stores the corrected source, exact proof and repair
generation. It does not publish the Epic owner's unrelated local commits.
An interrupted receipt can be recovered only against the same exact proven
source; an already accepted older unbound generation remains a typed corrective
prerequisite, not a retroactive proof. A completed review-rebase invocation
replays only historical results after action-kind and owner authentication.
Feature completion follows the accepted merge into its intended Epic.
The [Epic integration policy](../../DESIGN.md#scripted-feature-delivery) assigns
integration checks to the Epic PR. A missing, pending or red branch-push job
does not delay the Feature event, dependent release or retirement. The final
acceptance write compares the observed generation, URL, evidence revision, route
and heads under the registry lock; a callback superseded during proof resolution
returns pending and cannot replace or close the current receipt.
The accepted registry write and independent repair postcheck precede terminal
target document mutation. `_unverified_child_repair_blocker` also checks the
latest child repair on Epic closeout, including the terminal-document fast path
and Workspace retirement. Board position alone never clears the obligation.

Actions in `executions.json` retain authoritative delivery and repair evidence;
the pending merge list is a scheduling index. Feature records in `reviews.json`
have a schema version, immutable `generations`, and `current_generation`; their
top-level fields project the current generation for compatibility. A generation
binds its repair action, route, observed heads, accepted merge, publication
action and reconciliation status. Restart retries queued actions and polls the
same current row. A stale callback fails its generation/URL/ref fence and cannot
close or retire a newer obligation. A queued Task merge refused with `not_active`
because its Feature is completed is a `parent_lifecycle_mismatch`. The durable
action retains its validation evidence and authoritative generation; unchanged
observations do not claim another merge attempt. The immediate parent routes
that generation through Feature repair admission before delivery resumes.

Verification: [merge tests](../../tests/boss/test_merge.py),
[rollup tests](../../tests/boss/test_rollup.py),
[queue tests](../../tests/task/test_rollup_queue.py), and
[completion integration](../../tests/test_completion_rollup_integration.py).
The [late-repair convergence journey](../../tests/test_late_repair_convergence.py)
exercises parent admission, one reserved repair Task, current-head publication,
fresh checks, human merge, independent postcheck, terminal source persistence,
and retirement against real temporary Git repositories.

## Epic remote acceptance

Under [REQ-ROOT-CHECK-002](../../DESIGN.md#periodic-delivery-checks),
[`ensure_epic_review`](../review.py) fetches the configured remote product
branch into a [detached workspace](../workspace/closeout.py) and verifies its
physical board history. It stages the terminal plan in the registered Epic
worktree and restores unrelated specs from that same fetched revision.
Only the Epic branch is pushed. The PR opens ready for review while CI runs. Lookup and creation use the same remote,
source and target, including on non-default remotes.

`DEC-BOSS-REMOTE-PR-001` keeps the operator checkout outside PR preparation.
Private commits, staged or unstaged edits, untracked files and local recovery
state have no bearing on the proposed remote merge. A prior
`trunk_preflight_*` refusal without a URL retries through ordinary publication.
[Restoring unrelated plans](../review.py) compares paths with rename
detection disabled so two similarly worded Feature plans remain distinct.
The [publication regression](../../tests/boss/test_merge_targets.py) verifies
preservation of a remote-only document and idempotent review preparation.
Successful publication replaces that refusal with the open review and an empty
local sync receipt. Existing reviews keep their URL. The
[Git lifecycle journey](../../tests/lifecycle/test_operator_trunk_closure_journey.py)
covers restart, publication with local edits and post-merge preservation.

**REQ-BOSS-001**. The Epic implementation PR carries the completed plan.
Boss checks Feature delivery, cancellation decisions, human comments and
architecture before publishing it. Once a review exists,
[`_finish_epic_completion_result`](epic_complete.py) goes directly to that review.
A War Room confirmation from a guarded adapter, Recheck and the scheduled
monitor all use the same [registered review](../review.py). For a merge
outside Cascade, the controller can read the original PR by URL in one
forge call. The forge must report `merged` on the registered URL, Epic source
branch and original product target. Open, unknown, retargeted and closed
without merge all leave the Epic open.

**REQ-BOSS-CLOSEOUT-002**. [`refresh_epic_review_snapshot`](../review.py)
atomically records completion for that observation. A stale writer cannot
replace a newer registration. [`_complete_registered_epic`](epic_complete.py)
emits one `EpicCompleted` event under the lifecycle lock. A restart between
the write and notification recovers the missing event from the receipt.
Deleted branches, retired Feature queues, expired repair evidence and
subsequent target commits cannot undo the merge. The forge enforces PR
policy before merge. A red check on the merged commit needs separate
follow-up and leaves the Epic closed.

**DEC-BOSS-CLOSEOUT-002**. Store the merge in the existing review registry.
Record revisions and checks when supplied. After notification,
[Workspace](../workspace/DESIGN.md#remote-trunk-inspection-and-synchronization)
can fast-forward a clean checkout to a current target containing the merge.
Missing merge SHA, local edits or divergence defer maintenance. Destructive
retirement still requires local ancestry, authorized checkout and terminal
documents at both ends. A verified colocated Epic merge covers descendants.
A stale writer cannot reverse the merge. The [registry](../review.py)
retains the accepted route while CI and maintenance can change independently.
The existing sync record reports an outstanding retirement prerequisite.
The [completion sweep](../completion_reconcile.py) retries retained Epic
checkouts without another merge decision. Offline promotion keeps its local
checks because it has no forge receipt.

After either route succeeds, [Boss](epic_complete.py) asks Workspace to
[retire local branches](../workspace/DESIGN.md#local-branches-after-epic-closure).
A later sweep batches cleanup for previously notified, verified Epics.
It can resume after an interruption between notification and branch removal
without another merge decision or event. The [closeout journey](../../tests/lifecycle/test_single_review_epic_closure.py)
covers a failed cleanup followed by a successful retry.

The [monitor journey](../../tests/lifecycle/test_operator_trunk_closure_journey.py)
exercises a delayed forge response and a dirty checkout. The
[recovery journey](../../tests/lifecycle/test_single_review_epic_closure.py)
deletes the remote source and interrupts event delivery. The
[review state tests](../../tests/test_epic_review_state.py) cover stale
registrations, wrong routes, missing child records and failed maintenance.

```mermaid
flowchart TD
    Start[Reconcile Epic] --> Registered{Implementation PR exists?}
    Registered -->|No| Prepare[Check readiness and publish PR]
    Prepare --> Observe
    Registered -->|Yes| Observe[Read original review or use supplied observation]
    Observe --> Merge{Registered URL and branches merged?}
    Merge -->|No| Wait[Keep Epic open]
    Merge -->|Yes| Complete[Record completion and emit EpicCompleted once]
    Complete --> CI[Report post-merge checks independently]
    Complete --> Sync{Safe local sync?}
    Sync -->|No| Preserve[Preserve checkout and retry maintenance]
    Sync -->|Yes| Retire[Check descendant delivery before removal]
```

The [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
trace War Room and Watchdog through the Boss completion sweep. In
`cascade-boss-code`, `finish-epic` routes published work to `merged-epic`.
It calls `epic-refresh`, then `emit-epic`, then `finish-retirement`.
The [browser journey](../../tests/war_room/test_architecture_browsing_browser_journey.py)
opens these functions from the rendered Code views. The shared
[review evidence contract](../DESIGN.md#delivery-and-review-boundaries) owns
forge normalization; [Workspace](../workspace/DESIGN.md) owns checkout cleanup.

## Feature approval and dispatch

Feature approval authorizes the Epic-authored Feature scope, not an immutable
copy of every planning detail. The standard Data structures, API contracts,
Logic flow, Task breakdown, Risks & upward questions, Decision log and
Candidate repair and delivery handoff sections are delegated planning/handoff
sections. Updates there retain the existing
human approval. Scope, acceptance requirements, other document sections,
title, parent and model/provider/reasoning selections remain authorization
inputs. Dependencies are independently re-evaluated at dispatch; new children
remain unapproved, including late corrective children. Corrective dispositions
requiring current-revision dual sign-off retain exact-plan approval.

[Approval evidence](../feature/readiness_evidence.py) retains the original
timestamp and full approved revision, and separately binds the approved scope.
The supervisor can migrate legacy records from an exact matching current or
bounded historical owning-document revision; missing proof never authorizes
work. This migration is action-boundary work, not a board poll. Existing
architecture tuple, affected-work, comment, provider and dependency gates
remain authoritative.

[BossView](view.py) identifies candidates without a forge poll. Its Task
dependency filter consumes the same
persisted [Feature delivery projection](../review.py) as canonical dispatch, so
a closed row, missing or stale generation, or accepted commit absent from the
intended target is not advertised as dispatchable. The projection's local Git
ancestry check is bounded and read-only. [Canonical dispatch](../watchdog/dispatch.py) rechecks all
gates and [plans the base](../stacked_dispatch.py), including multiple
predecessors. The [stack coverage check](../watchdog/DESIGN.md#dependent-feature-retries)
can discount verified sibling backlog relocations when proving implementation
ancestry. With stacking enabled, the next eligible sweep starts the Feature
from a covering branch or a clean combination of the Epic and parallel
review commits. Open prerequisite PRs can stay open. A previously
selected base can be replanned only before an integration checkout exists.

A review merged into a still-open stacked predecessor is accepted by the forge,
but is not yet delivered to the Epic. The review ledger retains that merge's
original URL/base, generation and accepted commit; the board shows **Merged ·
awaiting upstream integration** and the child disappears from the open-review
queue without releasing integration-dependent gates. After the predecessor is
accepted on the Epic, close the child only if its merge is in Epic ancestry or
the predecessor's exact accepted source contains it and its accepted integration
commit is reachable from the Epic. Otherwise the existing stacked-review gap
recovery remains authoritative.

A repair with a recorded `superseded_unexecuted` disposition clears the repair-verification blocker on its parent Epic. The original Feature review still has to close before the Epic can close.

Offline promotion has no forge receipt. It promotes the live plan over the activation pointer and integrates the owner's terminal commit before proving retirement. This local path can return a retryable retirement blocker. [Merge-target tests](../../tests/boss/test_merge_targets.py) verify the plan, branch ancestry and checkout cleanup.

A merged Feature keeps its completion receipt for the accepted review generation when its event queue is pruned. An externally advanced review remains pending until its current independent integration and Feature completion evidence are present. Once all child deliveries qualify, the operator can submit the Epic for its own review. For a verified remote merge, the Boss publishes Epic completion even if checkout retirement must wait.

[Selected observations](../completion_reconcile.py) are scoped to the original
owner. Feature delivery requires a current completion receipt and
`FeatureCompleted` before dependent admission and parent preparation. A
selected Epic merge skips Feature reconciliation entirely.

During a sparse scheduled pass, [reconcile_completion](../completion_reconcile.py) checks the parent of each newly completed Feature so the last delivery can start Epic review preparation before the Epic has a registered route. Manual observations require verified delivery before waking the parent.
