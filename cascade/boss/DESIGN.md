# Boss orchestration design

Purpose: coordinate cross-tier rollups, Task merges, completion gates, and operator status. Interfaces are the boss graph, `merge_task_branch`, completion/rollup handlers, orphan detection, and `BossView`. Owns `REQ-BOSS-001` (integration respects tier gates) and `DEC-BOSS-001` (merge authority stays outside ephemeral Task agents).

Evidence: source and test references are linked from the implementation, navigation, integration, and closeout sections below.

Known gaps: publication remains dependent on exact accepted architecture lineage and cannot be inferred from a successful merge alone.



## Delivery and closeout

### Scoped reconciliation and release checks

**DEC-BOSS-SWEEP-001**. [on_task_merged](rollup.py) limits immediate completion
work to the owning Feature and its Epic. Periodic and startup
[reconciliation](../completion_reconcile.py) still covers other owners and
stack retargeting. A global [review sweep](../review.py) skips a closed direct
review only when both documents are physically completed on trunk, match the
original route, and neither checkout remains registered. Explicit observations
and scoped recovery still run. A verified terminal receipt missing its
`EpicCompleted` event re-enters the ordinary idempotent completion gate.

**REQ-BOSS-CHECKS-001**. The [forge adapter](../tracking.py) combines project
and forge requirements for the exact accepted merge. A missing mandatory check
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
    Fence --> Proof{Exact merge CI and intended integration}
    Proof -->|Missing or changed| Hold[Keep per-child prerequisite]
    Hold --> Restart
    Proof -->|Direct or proven parent squash| Verify[Independent acceptance and repair postcheck]
    Verify -->|Pending| Hold
    Verify -->|Verified| Delivery[Canonical target and one completion event]
    Delivery --> Gate{All children eligible and scope current}
    Gate -->|No| Hold
    Gate -->|Yes| Publish[Ordinary preflight and leased Epic review]
    Publish --> Approval[Human merge and independent landed CI]
    Approval --> Retirement[Guarded worktree retirement]
```

The [stacked recovery tests](../../tests/test_stacked_review_recovery.py)
exercise Git ancestry and duplicate release. [Epic closeout](../../tests/boss/test_epic_complete.py)
exercises pending CI, concurrent requests and restart.

Explore **Boss** in the [supervisor component view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
to open `cascade-boss-code`. [The model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
links the [Feature Task rollup](rollup.py), [Epic closeout and pinned review reader](epic_complete.py),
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
Epic's committed tree, then checks the exact accepted source and merge during
verification. Split reviews retain the independent tracking commit in
`EpicReviewSnapshot.tracking_revision`. Boss reads the reviewed Epic and its
current counterpart in tracking while independently checking product acceptance.
The lifecycle lock serializes disposition,
dispatch and closeout. Publication pushes the checked commit and accepted closeout
re-observes the review and the physical evidence before recording closure.

`_all_child_tasks_completed` uses the same cancellation proof for Feature rollup,
including the Feature owner commit. Feature publication records delivered Tasks in
its linear implementation history and retains the original Git evidence for
cancellations when it folds the branch. Workspace requires the exact cancelled
descendant and its disposition to survive checkout retirement.

The one non-operator retirement route is an automatic Task replacement after
the Feature's review limit. The shared
[`review_limit_replacement_satisfies_closeout`](../review_limit_replacement.py)
proof requires the cancelled Task's exact `task-review:<replacement>` identity and
generated reason, terminal cleanup, a terminal review request, the subsequent
single replacement mint, that replacement's review receipt, and its exact
two-parent `TaskMerged` commit. The pinned Feature-owner history must retain
either that merge or exactly one first-parent normalized publication commit for
the replacement whose stable patch identity matches the merge's reviewed
first-parent patch. A three-way reverse of the reviewed transition must still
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

```mermaid
flowchart LR
    Check[Read current merged child obligations] --> Auto{Exact review-limit replacement trail?}
    Auto -->|No| Match{Canonical cleanup and disposition match?}
    Match -->|Yes| Copies[Read physical copies at the pinned revision]
    Auto -->|Yes| Copies
    Copies -->|Match| History{Reviewed merge or exact normalized patch retained?}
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

Epic closeout accepts a Feature in `3_completed` with status `cancelled` only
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
| [merge_task_branch](merge.py) | Lifecycle lock; validate current delivery, target, comments and architecture; merge and persist completion. When both owner and trunk Task documents exist, completion reads and moves the physical trunk copy independently of request-local board snapshots. |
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
| [_accept_current_review_generation](../review.py) | Admit closeout only when the current candidate receipt, accepted identity and exact-SHA post-merge CI green observation agree, then atomically recheck generation, URL, evidence revision, route and observed heads before closing the row. A proven lifecycle-only source move uses the ordinary review gates, not an additional approval of unchanged content. |
| [ensure_feature_review / reconcile_feature_review_completions](../review.py) | Publish and observe current forge evidence; call closeout after acceptance. |
| [poll_feature_reviews](../review.py) | Reconcile the scoped action from durable delivery, select publication while its bound generation lacks a candidate proof, and join the observed proof before independent verification. |
| [task_lifecycle_lock](../task/lifecycle_lock.py) | Reentrant process lock then tracking-trunk `flock`; synchronizes execution, actions and lifecycle mutation. |
| [prove_terminal_retirement](../workspace/integration_worktree.py) | Recheck terminal shared Feature delivery, then verify and canonically persist every terminal descendant before best-effort checkout retirement. |

A lifecycle push can advance the observed target after acceptance.
For the same accepted source and merge, [`_accept_current_review_generation`](../review.py)
refreshes the target and its exact merge CI together after local ancestry and
registry generation checks. The independent postcheck requires that current
pair. [`try_complete_feature`](rollup.py) obtains a fresh receipt before its
locked closeout gate. The gate joins the corrected source to the accepted
merge and current target, including the exact merge CI head pair. A stale pair keeps the completed Task history and leaves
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

The stacked acceptance path in [review.py](../review.py)
records the original review identity and accepted source and merge SHAs.
A review merged into a predecessor Feature can remain pending until the
intended Epic target contains the child merge. For a squash of the predecessor,
the predecessor's accepted source must contain the child merge and its accepted
integration anchor must be on the Epic line. The current accepted-generation
gate checks exact accepted CI before finalization. Replay reads the registry and
target, checks durable completion evidence, and emits a transition only when a
completion is newly recorded. The native `cascade-boss-code` view links the
sweep, stacked acceptance and accepted-generation gates.

`REQ-BOSS-STACK-RECOVERY-001`: An accepted child review on a predecessor is
released to its intended Epic only when the current generation still names the
original URL and exact source and merge commits, the forge reports the same
accepted review, required checks are green on the accepted merge and observed
target, and local and fetched Epic ancestry prove the route. A predecessor ref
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
An active or missing canonical Feature on the Epic leaves
`complete_canonical_feature` in the registry. Only its lifecycle owner can
supply that terminal document. [`stacked_release_current`](../review.py) binds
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
    Pins -->|yes| Git{Git objects and local/remote Epic ancestry agree?}
    Git -->|no| Wait
    Git -->|yes| CI{Current accepted merge checks green?}
    CI -->|no| Wait
    CI -->|yes| Fence[Recheck generation, heads and canonical completion]
    Fence -->|changed or incomplete| Wait
    Fence -->|current| Release[Record completion once for intended Epic]
    Wait --> Review
```

The native [Boss Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links [`_merged_review_record`](../review.py),
[`_reconcile_stacked_acceptance`](../review.py),
[`current_feature_obligation`](rollup.py) and
[`_child_feature_satisfies_closeout`](epic_complete.py). The
[stacked recovery tests](../../tests/test_stacked_review_recovery.py) and
[Epic closeout tests](../../tests/boss/test_epic_complete.py) are inspectable
verification scenarios.


```mermaid
flowchart TD
    Queue[Durable validated Task action] --> Pair[Check current source and target]
    Pair -->|current and gates pass| Merge[Merge Task and persist terminal record]
    Pair -->|stale or refused| Preserve[Preserve work and recovery evidence]
    Merge --> Rollup[Current repair, child, comment and approval gates]
    Rollup --> Review[Publish Feature review; stage completed document]
    Review --> Receipt{Exact candidate receipt still matches?}
    Receipt -->|no| Preserve
    Receipt -->|yes| Accept[Observe actual forge merge identity]
    Accept --> MergeCI{Required CI green on exact accepted SHA?}
    MergeCI -->|unknown, pending or red| Preserve
    MergeCI -->|yes| Target{Accepted merge on intended Epic target?}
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
Prospective green, forge acceptance and exact post-merge CI are separate
generation facts. Target synchronization, lifecycle closeout and retirement do
not begin while exact accepted-SHA CI is unknown, pending or red. The final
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
[`ensure_epic_review`](../review.py) invokes Workspace inspection before moving
the Epic document or pushing its integration branch to the configured remote.
Forge lookup and creation bind non-default remote repository identity. A blocked publication
persists a typed prerequisite and exact inspection in the existing review
registry, without inventing a review URL or accepted merge. Resume re-observes
the checkout and only publishes after the prerequisite is satisfied. The
publication route continues to require normal human review; an open review
is not a finalization permit.

[`preflight_epic_review_trunk`](../review.py) joins an exact pre-review local
application when the original action has current authority. It then inspects
the configured product trunk again. Before push it compares the original
eligible inspection generation, including the remote head. Remaining local
changes hold normal publication, with a recovery reference when one exists.

Under `REQ-BOSS-001`, [`_merged_epic_review_landed`](epic_complete.py) requires
the expected Epic source and configured trunk target. It obtains a
[fresh detached remote-trunk workspace](../workspace/DESIGN.md#remote-trunk-inspection-and-synchronization),
observes the forge review as merged, and requires its accepted merge SHA to be
an ancestor of that fetched revision. Before consuming the document it resolves
the accepted merge's first parent and asks Workspace to prove that the fetched
physical board retains that pinned terminal and cancellation history. A moved
target, unavailable split-root ownership, malformed/duplicate board, or reopened
terminal descendant returns no accepted document and leaves the closeout
obligation pending. It then checks the Epic document: an active document must
match the source blob, while a completed document must match title, children and
body. Missing registration, unavailable forge evidence, wrong route, absent merge
ancestry or document mismatch also returns no accepted document. Completed-document
mismatch persists an actionable `epic_document_mismatch` blocker with the board
and synchronization evidence instead of silently waiting. Large GitHub PRs use
the authoritative PR head, not the last row of a bounded commit listing.

`REQ-BOSS-CLOSEOUT-002`: Epic review acceptance is not verified closure.
`_merged_epic_review_landed` requires the accepted identity and post-merge CI to
name the same merge SHA and freshly fetched target, then consumes Workspace's
physical-board fingerprint and `OperatorTrunkSyncResult` independently. The
registry retains the observation generation, accepted SHA, observed target,
post-merge result, board proof, local/remote heads and sync result. Only matching
green CI with complete policy and newest generation-bearing result evidence, a
valid board, and equal observed, remote and local trunk heads set
`verified_closure`; only that receipt permits completion notification and
worktree retirement. Verified, blocker and terminal writes use
[`persist_epic_review_snapshot`](../review.py) to compare the exact generation,
URL, route and observation identity under the registry lock. An intervening
observation therefore remains current and unverified instead of inheriting stale
proof. A dirty, diverged, wrong-branch or moved checkout is
preserved and records its operator prerequisite.

The [Workspace evidence contract](../workspace/DESIGN.md#operator-checkout-evidence)
describes the preflight inspection generation and the synchronization readback
that the [native Boss Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links to their source.
Remote delivery remains a separate dimension from the local inspection:
the accepted merge and CI observation survive a blocked synchronization. A failed recheck records the blocker against the saved observation. Only a fresh review observation can replace its merge, target and checks together under a new identity.
Boss passes the exact observed target and merge to the sync fence and checks
local head and material generation again before persisting verified closure.
Closeout synchronization can consume only an application bound to its
accepted merge and target. [`_current_accepted_epic_review`](epic_complete.py)
observes the original forge route and exact merge-SHA CI after synchronization. The outer merge SHA and check receipt must agree directly with the saved proof because the observation digest prefers the nested accepted identity. A later trunk head requires fresh target and board evidence for the same review.
Boss also repeats the first-parent physical-history proof. A saved decision
or an observed local application leaves these independent checks outstanding.
A restart between verification and retirement repeats the accepted proof.
The terminal Epic document is staged before review. Post-merge closeout keeps
the reviewed source commit intact and proceeds to retirement from the verified
landed document. Feature completion reconciliation skips Epic review records.
After retirement, [`_epic_finalization_blocker`](epic_complete.py) independently
rechecks the same observed target, accepted merge, checkout material generation
and synchronization board fingerprint without moving trunk. It re-observes
the forge acceptance and exact CI before terminal persistence. Any changed or
unavailable evidence preserves the remote delivery and blocks terminal
persistence and notification until a fresh verification succeeds. Historical
completed receipts remain inspectable.

```mermaid
flowchart TD
    Close[Human close / resumed close request] --> Preflight{Fresh product trunk inspection}
    Preflight -->|blocked| Receipt[Persist owner and prerequisite; no publication]
    Receipt -->|authorized local reconciliation then fresh observation| Preflight
    Preflight -->|clean ancestor or equal| Publish[Stage and publish owned Epic branch]
    Publish --> Review[Normal human review and remote merge]
    Review --> Remote[Accepted identity, CI and physical board]
    Remote --> Sync{Exact fenced local synchronization}
    Sync -->|mixed / unknown / changed| Pending[Retain remote delivery; persist local blocker]
    Pending -->|reconcile and restart| Remote
    Sync -->|proved| Recheck{Accepted merge CI and board still match?}
    Recheck -->|yes| Verified[Persist matching independent proof]
    Recheck -->|changed| Pending
    Verified --> Retirement[Existing retirement gates]
    Retirement --> Finalize{Same trunk and board receipt?}
    Finalize -->|changed or unavailable| Pending
    Finalize -->|proved| Complete[Completion event]
```

The shared typed snapshot rejects a newly produced verified receipt when any of
those exact identities or either board proof is absent. Incomplete persisted
legacy flags are downgraded on load, so Boss and passive readers cannot treat a
partial receipt as closure after restart.

`DEC-BOSS-CLOSEOUT-002`: Keep these receipts in the existing review registry and
reuse Workspace's safe synchronization boundary. Restart repeats remote
inspection and rejoins the same material observation identity; a stale or
interrupted observation cannot promote a newer generation. Completion event
deduplication and terminal document persistence remain separate idempotent
steps, so interruption after Git or registry persistence resumes without a
duplicate notification. Normal context-manager exit cleans the private checkout.

```mermaid
flowchart TD
    Route[Expected source and trunk route] --> Fetch[Workspace fetch and detached inspection]
    Fetch --> Forge{Fresh accepted identity and exact-SHA CI green?}
    Forge -->|yes| Ancestor{Accepted merge on fetched trunk?}
    Ancestor -->|yes| History{Pinned physical history retained?}
    History -->|yes| Document{Epic document matches?}
    Document -->|yes| Sync{Physical board proven and operator trunk converged?}
    Sync -->|yes| Accept[Persist verified generation and return remote document]
    Sync -->|no| Wait
    Forge -->|no or unavailable| Wait[Retain closeout obligation]
    Ancestor -->|no| Wait
    History -->|no or unavailable| Wait
    Document -->|no| Wait
```

The [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connect `cascade-boss-code` → `element.code.boss.merged-epic` →
`element.code.boss.epic-snapshot-write` and Workspace's
`element.code.workspace.verified-trunk`. These are collaborators in one local
runtime, not isolated services. The shared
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
predecessors; it never starts a branch lacking required ancestry. A previously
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

Epic completion returns a retryable retirement blocker until Workspace has verified the descendants, moved the discussions and released the checkout. Repeated Close requests resume from the verified merge.

A merged Feature keeps its completion receipt for the accepted review generation when its event queue is pruned. An externally advanced review remains pending until its current independent integration and Feature completion evidence are present. Once all child deliveries qualify, the operator can submit the Epic for its own review. The Boss publishes Epic completion after verifying the accepted trunk merge, synchronizing trunk, and retiring the Epic worktree. A retirement failure leaves closeout retryable.

If verification resumes after retirement, the verifier reads the Epic plan from the exact source commit identified by the merged review. The post-merge verifier compares the fetched board directly with the accepted merge’s first parent in one history pass. Concurrent forge refreshes must match the persisted stage and verification status before writing.

In `cascade-boss-code`, [refresh_epic_review_snapshot](../review.py) re-observes
a retained Epic's original review; [the independent landed verifier](epic_complete.py)
compares the full observation identity and matches the settled resolution
publication receipt before admitting closure. Missing resolution request identity
for a registered Epic action refuses closure rather than treating it as an
ordinary review. The retirement boundary repeats
this verification instead of treating the persisted verified flag as permission.
