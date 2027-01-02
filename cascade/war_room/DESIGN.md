# War Room design

## Local progress and long-running closeout

**REQ-WARROOM-PROGRESS-001**. The selected Task shows the recorded phase,
attempt and last heartbeat age. A live lease indicates worker availability.
An observed [validation interval](../task/DESIGN.md#validation-activity)
identifies a supervised implementation check. The board names unmet dependencies, merge conflicts,
parent-turn waits and local edits separately. An operator can draft a request
to the owning Feature without sending it or changing retry eligibility.

**REQ-WARROOM-TEAM-PHASE-001**. An active Epic or Feature displays its
phase beside its local activity and completed child count. A Feature can be
monitoring a PR while its team is idle. Only a live local turn earns the
Team active label. A healthy Task execution can separately show Worker active.
The Feature card identifies the current review and lists pending requests
in its details. Each Task appears once in **Feature review**, with its revision count or predecessor. A replaced
Task identifies its successor. A review of child work is distinct from PR
monitoring.

**DEC-WARROOM-TEAM-PHASE-001**. [The board](static/war_room.js) groups
reviewing Tasks by execution phase while their documents stay in the active
folder. The review row omits worker heartbeats and merge controls. A change
request or replan moves it back to the queue on the next board event.
A Task waiting for a sibling shows **Waiting for** and the correction ID.
The Feature excludes it from the count of queued Architect decisions.
If a correction disappears without a replacement, the Task shows
**Correction unavailable**. If the Task returns the same validated commit
and base after feedback or a replan, the Feature card flags
**Review needs attention** even when collapsed. The Task row shows
**Unchanged after feedback** or **Unchanged after replan** and directs
the operator to the Feature team. The Task stays in Feature review until the team acts or the
delivery changes.

The Task, Feature and [Open reviews pane](static/open_reviews_pane.js) show
a refused repair launch as blocked. The [PR view](../review.py) reads the
reserved child and incident budget from the same [snapshot](../feature/repair.py).
An exhausted allowance takes precedence over pending delivery and names the
operator decision needed for another paid turn. The independent check keeps
its own outcome and freshness, including when the target branch has moved.
For a refused SWE launch the operator can choose **Extend and resume**
in Open reviews. [POST /api/open-reviews/resume](review_routes.py) accepts
only the displayed Feature, action and Task identifiers from the local
operator. The [Feature service](../feature/repair.py) grants up to three
additional paid turns and 45 minutes of model time with a 90-minute execution
window from the grant, subject to incident maxima. Prior spend remains in the
ledger. A stale failure requires a recheck. The [browser journey](../../tests/war_room/test_ui_render.py)
checks the submitted identity and passive refresh. [HTTP tests](../../tests/war_room/test_open_reviews_api.py)
reject unauthorized requests, stale actions and caller-supplied allowances.

**REQ-WARROOM-TOOL-ACTIVITY-001**. A live coding session shows its elapsed
time, reported tool count and age of its last result when available. Show
revision work and elapsed supervised validation separately. Attempt timing
includes completed sessions, observed tool results, supervised checks and failed check counts.
A long check can have no new tool results while the worker stays connected.
The [browser test](../../tests/war_room/test_ui_render.py) exercises these
transitions using the existing board event stream.

[board_view_from_index](serialize.py) groups children once and reads execution
evidence for visible Tasks and active Tasks under visible Features in one batch.
[feature_phase](../feature/phase.py) projects the workflow from this snapshot.
Planning covers an empty task list. Implementation and review alternate as
new changes arrive. Once all remaining Tasks are complete the next phase is
PR preparation. The review record identifies monitoring and closeout. A repair
or replacement is reflected on the next read. The projection owns no transition
or approval and needs no restart recovery. See the [board browser
tests](../../tests/war_room/test_ui_render.py).

## Review actions and closeout feedback

**REQ-WARROOM-MERGE-001**. The Feature and Epic cards must show the host review
and its actual target before a merge request. Keep the target visible when it
is another Feature. Give the operator two independently updated facts on the
card so the operator can distinguish the host disposition from the current Cascade closeout step. Show the
responsible owner with a blocker. An older board response for the same card
must not overwrite a newer action result. Reopening the card recovers the
latest persisted observation. Use the review link and **Recheck now** for an
unavailable merge or uncertain submission.

The [review boundary](../DESIGN.md#operator-merge-and-delivery-confirmation)
owns admission and recovery. The board and Open Reviews share `merge_identity`, `merge_token` and the
generation's `merge_attempt`. [`handle_post_review_merge`](review_routes.py)
handles POST `/api/open-reviews/merge` with exactly `work_id` and
`merge_token`. The response carries disposition, reason, registered URL and
route facts when available. Stock GitHub and GitLab return `unsupported` with
`open_host_review_destination_guard_unavailable` and the target captured at
preflight. The host review link lets the operator inspect subsequent retargets.
Changed heads require refresh. Only confirmed
supplies a host merge SHA. Queued and uncertain keep observation available.
[`handle_post_review_recheck`](review_routes.py)
admits explicit observation and [`feature_review_views`](../review.py)
projects stored results. The [native HTTP and Dashboard Code views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
identify those entry points. [Open Reviews HTTP tests](../../tests/war_room/test_open_reviews_api.py)
cover local identity and repeated rechecks.

**DEC-WARROOM-MERGE-001**. The registered review generation owns durable
outcomes; the card owns only transient request and focus state. Both stock
hosts require the host review because their submission guards cannot bind the
inspected destination throughout execution. Show that reason beside the actual
destination and registered link. A host-confirmed merge remains visible while
a Feature awaits integration or cleanup. For an Epic, Recheck records the
registered merge and moves the card to Completed. A completed Epic offers
no further Recheck or open-review recovery action. A late response belongs only to
its original review generation and cannot regress a newer confirmed observation.

The [buildRow](static/war_room.js) card entry point consumes
[feature_review_views](../review.py), including its Epic recovery projection.
[appendReviewActions](static/war_room.js) reads the Feature review or the Epic
implementation review’s recovery entry. It displays both branch heads and
uses the registered host capability to choose the submission path. The board
replaces transient request state when the owner leaves scope or the inspected
identity changes. A matching confirmation takes precedence over a delayed
pending observation. A recheck can return a closeout wait before the board
refresh finishes. [Card journeys](../../tests/war_room/test_review_cards.py)
exercise keyboard access, reload and response ordering.
The browser posts only the inspected token to the loopback routes above;
server observations and existing receipts restore the card after reload. The
browser does not persist a separate delivery decision. The shared
[reconciliation flow](../DESIGN.md#operator-merge-and-delivery-confirmation)
owns failure and restart behavior.

```mermaid
flowchart TD
    Card[Feature or Epic card] --> Inspect[Actual destination and registered host review]
    Inspect --> Capability{Guarded submission available?}
    Capability -->|No| Host[Explain destination limit and open host review]
    Capability -->|Yes| Submit[Submit inspected token]
    Host --> Recheck[Recheck now]
    Submit -->|Changed| Inspect
    Submit -->|Queued or unknown| Recheck
    Submit -->|Confirmed| Result[Show host confirmation]
    Result -->|Epic| Done[Record completion and hide Recheck]
    Result -->|Feature| Track[Show integration or cleanup status]
    Recheck --> Observation[Read current registered generation]
    Observation -->|Confirmed| Result
    Observation -->|Pending| Inspect
    Reload[Reload or return to card] --> Observation
```

## Epic and Feature cards

**REQ-WARROOM-CARD-001**. Every Epic and Feature card names its current
stage and highlights its position on a connected row of bubbles. The text,
ring and accessible current step convey the same state. Keep team activity,
child progress and attention cues visible while explanations and supporting
evidence stay in keyboard-expandable **Details**. Preserve open disclosures
during live updates. On narrow cards the full path is readable in Details.
Cancellation and unknown states must never look like successful completion.

**REQ-WARROOM-CARD-PUBLICATION**. If preparation fails, display **PR preparation
failed** on the current step and expose a reason and last attempt time in
Details. [Board serialization](serialize.py) reads the local
[publication failure](../feature/publication_status.py) only for Features
preparing a PR. Board change events refresh the card without a forge lookup.
Keep the review action disabled until the published review is available.

**REQ-WARROOM-CARD-002**. Offer Epic plan review after team sign-off or
recorded approval. Before individual approval, **Review scope** opens the
Feature's portion of that reviewable Epic plan. Once authorized, a Feature's
**View plan** waits until the team has progressed beyond Task planning.
Readiness links respect the same availability. Enable **Approve plan** only
with positive readiness. A refused Feature eligibility disables approval.
Approval from the written scope requires that scope to be reviewable.
When a child needs architecture review context, **Review and approve plan**
opens the plan viewer so approval includes the evidence shown to the operator.
An interrupted bulk approval reports which independently approved Features
can start and which remain. Retrying preserves valid approvals.
In automated projects the Task card shows review progress and leaves merging
to the controller. Manual projects retain **Merge task**.
An open Feature PR does not count toward Epic completion, even if its branch
already contains a completed document. Offer **Close epic** only after
planning and child integration. Pending closeout has its own retry action. A draft or a URL
alone cannot enable an implementation review link.

**DEC-WARROOM-CARD-001**. [buildRow](static/war_room.js) renders the current
board snapshot using an ordered list, `aria-current="step"`, native disabled
controls and a disclosure keyed by work ID. The path can move back from
review to implementation. A highlighted position records no permanent
transition. [Epic planning](../epic/plan_readiness.py) supplies sign-off.
[Feature phases](../feature/phase.py) distinguish permission to plan from
Task work underway. [Publication](../review.py) supplies completion and
non-draft review evidence. Epic closure publishes a non-draft review and
[the close panel](static/epic_close_review_ui.js) requires a known forge
state. [Review links](static/open_reviews_pane.js) use team publication as
the handoff to human review. These are presentation rules with no new
permission, ledger or per-card request. The [dashboard Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connects board refresh, card rendering and projection. The Task lens passes
its existing metadata and execution records to [project_task_recovery](../feature/recovery.py)
so each active row avoids a separate scan of registered checkouts. See [browser
coverage](../../tests/war_room/test_ui_render.py) and [readiness
coverage](../../tests/war_room/test_board_feature_readiness.py).

## Live Task review

**REQ-WARROOM-REVIEW-ACTIVITY-001**. A pending Task shows **Awaiting Feature
review**. Both the Task and its parent identify an active review and show
elapsed time even when the Task list is collapsed. During a reported test
interval the clock measures **Running tests** from the first start until
the last completion. Then it measures the whole review again. A test exit
alone cannot signal a pass or acceptance. Identify the Architect on a live
Task review. Show **Lead · Reviewing integration** on the Feature during its
final review. Keep PR preparation distinct and require publication evidence
before enabling the review link.

**DEC-WARROOM-REVIEW-ACTIVITY-001**. [board_view_from_index](serialize.py)
joins the batched execution snapshot to [live turns](../agent/turn_registry.py)
by pending review ID for an Architect and by Feature ID for a Lead reviewing
integration. The latter keeps the review bubble active while the Lead checks
the combined result. The Feature stage or a busy team alone cannot identify
the Task under review. Show when the Architect has used the final focused
correction separately from the ordinary revision allowance. If the [single reminder](../feature/task_review.py)
also ends without a decision, show **Review needs attention** on the Task
until the Architect acts. The board receives changes through its existing event
stream. [appendReviewActivity](static/war_room.js) advances the visible clocks
on the browser's existing timer, without per-card reads. The
`cascade-dashboard-code` and `cascade-agent-code` [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
show both ends of this in-process exchange.

```mermaid
stateDiagram-v2
    [*] --> Queued: Feature decision requested
    Queued --> Reviewing: Matching Architect turn starts
    Reviewing --> Testing: First recognized test starts
    Testing --> Reviewing: Last test exits
    Reviewing --> Queued: First turn ends without decision
    Reviewing --> Attention: Reminder ends without decision
    Attention --> Reviewing: Architect revisits pending decision
    Testing --> Queued: Interrupted without decision
    Reviewing --> Waiting: Needs sibling correction
    Waiting --> Implementation: Correction integrated, repeat verification
    Waiting --> Attention: Correction unavailable
    Reviewing --> Integration: Accepted
    Integration --> LeadReview: Last Task integrated and Lead active
    LeadReview --> Implementation: Corrective Task
    LeadReview --> PreparingPR: Turn ends with all children complete
    Reviewing --> Implementation: Revision, replacement or replan
```

The [browser scenario](../../tests/war_room/test_ui_render.py)
`test_live_task_progress_in_real_browser` exercises overlapping commands,
clock updates, turn cleanup and revision dispatch with a simulated reviewer.
The [architecture browser journey](../../tests/war_room/test_architecture_browsing_browser_journey.py)
opens pinned sources for the registry, event reader and clock in the
`delivery-performance` scenario. Read-only navigation cases share a single
pinned repository, server and cold render per pytest worker. Each case opens
a fresh Chromium context. The suite checks every linked symbol, parsing each
Python file once per workspace, and verifies that reloads reuse the render.
Count the shared cold time once when summing traversal measurements. Journeys
that change revisions or repository layout keep their own repositories.

## Local change notifications

**DEC-WARROOM-PROGRESS-001**. Successful lifecycle commands request a fresh
board immediately. [checkLocalChanges](static/war_room.js) opens one
`EventSource` per visible tab on `GET /api/board-events`.
[The handler](server.py) subscribes before sending the initial revision
and active close receipt. [Local writers](../board_changes.py) send
nonblocking wakeups after execution, action and review ledger replacements,
board cache invalidation, plan approvals, sign-offs, turn changes and close transitions. One worker
supervises one project. The process-local generation and
[board_revision](local_changes.py) fingerprint let the client skip an
already rendered change. Notifications carry no lifecycle authority.

[applyBoardChanges](static/war_room.js) keeps the latest pending revision
during an in-flight read and checks it again when the read settles. Busy
responses preserve the old board and schedule a retry. Each shared lock
acquisition during a board read has a half-second wait limit. If the lock is
still busy, the server returns HTTP 503 with `Retry-After`. [Boss](../boss/view.py) skips automatic
dispatch for retained Tasks under closed Features. [Recovery replay](../recovery_progress/publisher.py)
releases the lifecycle lock before decoding and indexing each file, so the
board can read during replay. The server limits
streams to four of sixteen request slots. Only admitted streams bypass
the ordinary request deadline. Socket writes remain bounded. A three-second
keepalive checks for drain without recalculating board state. Hidden tabs
disconnect. Transport reconnects begin with a fresh hint. A fallback read
covers missed events and external changes once per minute while connected.
The fallback runs every ten seconds when disconnected or when the selected
Task lens needs fresh heartbeat ages. Forge observation remains independent.

**REQ-WARROOM-CLOSE-001**. A human close with `background: true` returns a
receipt. [WarRoomHTTPServer.start_close](server.py) joins repeated requests for
the same Epic and reports a busy worker for another Epic. Drain tracking includes
the worker. The latest 16 receipts are process-local. Reloading the board can
rejoin the running request from the stream. When the active job clears, the
browser reads its result from `GET /api/local-changes?close=<job>`. If the
stream is unavailable the browser checks that receipt while closing. A missing receipt
requires a fresh board read. Durable recovery starts when the
[canonical close command](../boss/epic_complete.py) records scoped human intent.

```mermaid
sequenceDiagram
    participant UI as War Room
    participant HTTP as Loopback server
    participant Worker as Close worker
    participant Boss
    UI->>HTTP: Confirm close
    HTTP->>Worker: Start once or join
    HTTP-->>UI: Accepted with job ID
    Worker->>Boss: Recheck children, review and retirement
    HTTP-->>UI: Active job event
    Boss-->>Worker: Completion or outstanding prerequisite
    Worker-->>HTTP: Store result and signal change
    HTTP-->>UI: Job no longer active
    UI->>HTTP: Read result and refresh board
```

The dashboard Code view links the browser subscription, local revision reader,
event stream, writer notification and worker admission. [HTTP concurrency tests](../../tests/war_room/test_http_read.py)
and [browser journeys](../../tests/war_room/test_ui_render.py) cover this boundary.

### Pinned architecture selections

[The architecture tab](static/architecture_tab.js) waits 180 ms for drill-down
navigation to settle. [Documentation lookup](architecture_routes.py) verifies
the selected view and level against the pinned snapshot directly. It does
not build previous navigation pages to locate the selection. The ordinary
paged navigation response keeps its metadata limits.

## Provider-neutral brief authoring

`REQ-WARROOM-BRIEF-001`: New brief templates and submissions use an exact
five-role `model_preferences` map plus one team-wide `flex_preference`. The HTTP
and browser authoring surfaces expose only bounded size and optional reasoning
guidance; they do not require provider discovery or include concrete provider or
model identifiers.

`REQ-WARROOM-BRIEF-002`: Editing revalidates provider-neutral preferences before
creating a review branch. Existing briefs without `model_preferences` remain on
the explicit legacy provider/model editor so opening an old document does not
silently migrate it.

`DEC-WARROOM-BRIEF-001`: Keep neutral and legacy authoring as separate payload
paths. This prevents volatile provider inventory and credentials from entering
new backlog briefs while retaining lossless maintenance of existing documents.

The route boundary is implemented by [brief template and validation](../briefs.py),
[lossless edit validation](../brief_edit.py), and the
[browser preference controls](static/brief_defaults_ui.js). Durable parsing and
serialization belong to the [Board preference contract](../board/DESIGN.md#provider-neutral-model-preferences).

```mermaid
flowchart TD
    Open[Open backlog brief] --> Kind{Preference map present?}
    Kind -->|yes| Neutral[Load bounded preferences]
    Kind -->|no| Legacy[Load concrete provider, models, reasoning and Flex]
    Neutral --> Validate[Validate the same representation]
    Legacy --> Validate
    Validate -->|invalid| Refuse[Refuse before review branch or write]
    Validate -->|valid| Save[Render review candidate]
    Save --> ReadBack[Board parser reads the persisted representation]
```

The integrated `cascade-war-room-http-code` view links
[`brief_template`](../briefs.py), [`load_brief_edit`](../brief_edit.py), and
[`validate_brief_edit`](../brief_edit.py) to the existing HTTP component. A
normal neutral create/read-back and a legacy edit/read-back use the same Board
codec; malformed preference input stops before persistence. No live provider
call is part of neutral authoring. The legacy editor may consume already
supplied inventory evidence to validate a changed concrete selection.

## Capability-aware activation confirmation

`REQ-WARROOM-ACTIVATION-001`: The existing
[`brief inventory routes`](brief_inventory_routes.py) expose work-scoped
activation defaults when `GET /api/brief/inventory` receives a `work_id`, and
refresh that projection through `POST /api/brief/inventory/refresh`. The bounded,
sanitized response carries opaque document, inventory, and configuration
identities with provider-specific role defaults and explicit model, reasoning,
and Flex capabilities. The [activation dialog](static/activation_dialog_ui.js)
requires the operator to review all five role selections and the team-wide Flex
choice. Reads and refreshes create no activation event, worktree, queue
authorization, persistence write, or provider turn. A provider-neutral backlog Epic has no reviewed
provider configuration yet; the board reports `selection_required` rather than
checking the legacy project-default provider. Activation inventory binds a
remote backlog snapshot to its verified approved Git revision and offers only
providers whose explicit role/size mappings pass current inventory admission.
When admission verifies that disabling unsupported Flex makes the defaults
valid, the dialog offers those role models with Flex off. It disables the Flex
control while the provider or any selected model lacks support. Confirmation
still submits the explicit Flex choice with all role selections.
When none is admissible, the dialog disables activation and renders concrete
mapping or availability refusals, clearing stale role choices on reopen.
A matching catalog refresh does not invalidate a selection solely by changing
its observation timestamp; stale inventory still fails closed. On confirmation,
the exact accepted selection is materialized in the owned Epic worktree without
rewriting the read-only snapshot or an unrelated local brief.

`REQ-WARROOM-ACTIVATION-002`: `POST /api/activate_epic` remains the existing
lifecycle boundary. The dialog submits the document, inventory, and
configuration identities, one provider, complete role model and reasoning maps,
and the team-wide Flex choice. Typed stale or unsupported refusals keep the
dialog open and refresh its evidence through the read-only inventory route.
[`WarRoomRequestHandler._handle_activate_epic`](server.py) rejects malformed or
incomplete maps and immediately re-reads the Epic and inventory through
[`resolve_activation_selection`](../agent/activation_readiness.py). That
readiness result is handed to the
[`activate_epic`](../watchdog/dispatch.py) transaction, which repeats admission
under its lifecycle lock and atomically persists the exact concrete selection
before activation side effects. Stale document,
inventory, or configuration identities; unavailable or legacy providers;
missing mappings; unsupported capabilities; and unavailable admission evidence
return credential-free typed refusals before dispatch. The handler neither
persists a partial selection nor launches a provider. The response serializer
[`_activation_selection_to_dict`](server.py) returns the accepted non-secret
selection fingerprint with its inventory and configuration identities. Exact
persistence retries are idempotent; lifecycle retries cannot duplicate an
activation event.

```mermaid
stateDiagram-v2
    [*] --> Inventory: Activate team
    Inventory --> Review: fresh identities and mapped defaults
    Review --> Persisted: explicit confirmation and locked admission pass
    Persisted --> Confirmed: concrete authority committed before activation
    Review --> Refused: stale or unsupported
    Refused --> Inventory: reopen and refresh
```

Focused verification is in
[`test_activation_inventory_api.py`](../../tests/war_room/test_activation_inventory_api.py)
and [`activation_dialog_ui_cases.mjs`](../../tests/war_room/activation_dialog_ui_cases.mjs).
The [confirmation boundary tests](../../tests/war_room/test_activation_confirmation_api.py)
cover complete handoff and prove malformed and typed readiness refusals do not
call the activation transaction.
The [transaction tests](../../tests/watchdog/test_activation_selection_transaction.py)
cover persistence-before-event, stale and malformed fingerprints, capability
refusal with no side effects, and exact retry idempotence.

Purpose: expose the loopback operator UI/API for status, approvals, chat attachment, review, recovery, and diagnostics. Interfaces are `serve`, route modules, serializers/views, explicit operator actions, and static/template assets covered by this owner. Owns `REQ-WARROOM-001` (operator actions are explicit) and `DEC-WARROOM-001` (the UI projects canonical services rather than owning state).

Evidence: source and test references are linked from the integrated C4 exploration, source inspection, brief-authoring, and activation-confirmation sections below.


Known gaps: unavailable forge descriptions limit historical attribution. Local
audit fixtures do not establish post-deployment live acceptance.

## Accountable open-review projection

`REQ-WARROOM-REVIEW-001`: Board rows, Feature room metadata, and
`GET /api/open-reviews` expose one consistent read-only projection of an original
Feature or Epic review. The projection identifies the review URL and number, accountable
Feature and Epic (Epic-only for an Epic-to-trunk review), source/target refs and pinned heads, source implementation status, delivery phase, bounded CI and
feedback evidence with freshness, latest repair request and generation, typed
admission/execution/verification flags, and the next prerequisite. A completed
Feature with an open review remains `review_pending` and visible as awaiting
review; a review without generation metadata is represented as generation zero.

`REQ-WARROOM-REVIEW-002`: Missing policy, check, feedback, occurrence-time, or
Feature metadata remains explicit `unknown` or `unavailable`. Presentation does
not infer green checks from an empty set or infer freshness without a persisted
observation time. An Epic conflict action requires a current persisted observation,
a nonempty action identity and an exact integer generation before displaying
admission. Check detail is limited to twenty sorted, single-line rows and
reports the omitted count. Check names and string generations retain exact
identity through 256 UTF-8 bytes; integer generations retain at most 64 decimal
digits, including zero. A normalized persisted observation is at most 32 KiB.
Oversized or malformed authoritative identity is projected as unavailable, not
truncated into another identity or inferred green. The open-review endpoint
returns at most one hundred rows and marks an omitted tail as `truncated`.

`REQ-WARROOM-REVIEW-003`: `POST /api/open-reviews/repair` accepts only a
local operator and one complete, bounded repair
envelope. The envelope binds a stable request ID, reason and JSON evidence to
the exact original review URL, forge, source/target refs and observed heads and
generation. Its response keeps admission, acknowledgement, live-owner join,
execution, refusal, verification and next-prerequisite fields distinct; HTTP
success is not completion. Identical content rejoins its durable action while
changed content, stale evidence, another writer, policy/approval waits and
closed-unmerged reviews retain the adapter's typed refusal or prerequisite.

`REQ-WARROOM-CHECK-001`: In support of [REQ-ROOT-CHECK-001 and
DEC-ROOT-CHECK-001](../../DESIGN.md#periodic-delivery-checks), the shared
open-review projection includes the last stored periodic check identity, owner,
scope, observation/freshness/next-check times, effective configured cadence and
schedule at observation, project/forge policy provenance, typed outcome and
reason, bounded exact run identities and HTTPS evidence links, material
generation and independent restoration status. A missing, legacy, stale or
malformed observation is unavailable as a periodic check even when a legacy
review-health summary remains inspectable. A successful run awaiting approval is
a passive wait, and restored checks do not establish delivery acceptance.
Restoration requires the current publication action, pair and material generation;
the repair and delivery gates remain independently visible. A legacy positive
receipt without explicit pass evidence projects as stale until the next poll.
The shared delivery prerequisite distinguishes publication, PR checks
and independent verification while retaining the completed implementation status.

`DEC-WARROOM-REVIEW-OBLIGATION`: [feature_review_views](../review.py) reads
the stored generation, action update time and bounded operation alongside the
independent restoration receipt. [recoveryObligation](static/open_reviews_pane.js)
keeps implementation completion visible through original publication, mandatory
run restoration, accepted merge identity and independent closeout. Elapsed time
measures age since the displayed stage update or check observation. Missing
times remain unknown. The [board and room](static/war_room.js) and open list
recompute the display on reload. [Epic projection](../review.py) distinguishes
a queued request, live owner, validation, source publication, pending CI,
human decision and exhausted allowance. The [closed card](static/epic_close_review_ui.js)
keeps failed merge checks and deferred checkout maintenance visible as
separate follow-up work. The open card joins the current unsaved
[operator request](static/operator_decision_ui.js) by work and action identity.
The authenticated owner plan validates the request again before accepting an
answer. A waiting or refused action alone supplies no decision link.

```mermaid
flowchart TD
    Reload[Board, room or open list refresh] --> Read[Stored review and repair generation]
    Read -->|Missing or stale evidence| Refresh[Show observation prerequisite]
    Read -->|Current| Step[Show publication or independent postcheck]
    Step -->|Matching live request| Plan[Open owner decision]
    Plan -->|Authenticated answer| Gate{Still current?}
    Gate -->|Yes| Save[Store response]
    Gate -->|No| Refresh
    Save --> Reload
    Refresh --> Reload
```

`DEC-WARROOM-CHECK-001`: [The periodic review projection](../review.py)
(`_periodic_review_projection`) uses the existing review registry and action
ledger, not a new check registry. It prefers the current observation to
historical repair request evidence, validates ownership and the bounded
contract, and projects only selected policy and run fields. Check links discard
credentials, query and fragment; the browser uses text nodes and permits only
HTTPS run links. Refresh and rendering do not query Git, forge or provider
authority or write evidence for this check. The existing delivery integration
projection retains its separate proof semantics.

`REQ-WARROOM-CHECK-002`: [handle_post_review_recheck](review_routes.py) accepts
`POST /api/open-reviews/recheck` from the local
human with only a stable Epic/Feature ID and the displayed observation revision
token. For owner obligations without an open review, see the [team projection](#stored-team-delivery-and-operator-trunk-evidence). The token is not authorization; it fences repeated submissions against
the current original review identity and observation revision. Unknown, closed,
unowned or mismatched scope is refused. The action invokes
[reconcile_open_review_health](../review_health.py), the same bounded
supervisor entry used by periodic polling. In-flight manual/periodic observations
coalesce in the supervisor process, and a replay of an already replaced revision
returns a refresh wait. The periodic schedule is independent of manual
admission. Durable repair admission, generation deduplication, budget, backoff,
approval and publication gates remain with the existing supervisor and owner;
the HTTP result reports observation/coordination, never accepted delivery.
The [native HTTP and Dashboard Code views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
link the local recheck route, persisted projection, and
[open-review pane](static/open_reviews_pane.js) evidence display.

```mermaid
flowchart TD
    Read[GET / refresh] --> Stored[Bounded registry and repair projection]
    Stored --> Display[Board, room and Open Reviews]
    Human[Recheck now] --> Auth{Local human and exact registered review}
    Auth -->|refused| Wait[Typed refusal or wait]
    Auth -->|valid| Join{Pass claim and revision current?}
    Join -->|busy or replaced| Wait
    Join -->|admitted| Observe[Existing supervisor observation]
    Periodic[Periodic poll] --> Observe
    Observe --> Gate[Persist, classify and apply generation and budget gates]
    Gate -->|unavailable or waiting| Wait
    Gate -->|eligible| Owner[Existing accountable owner request]
    Gate --> Restore[Independent restoration postcheck]
    Owner --> Restore
    Wait --> Read
    Restore --> Read
```

[`renderOpenReviewCard`, `appendPeriodicCheck`, and `submitRecheck`](static/open_reviews_pane.js)
render the bounded data and keep a pending action disabled across refreshes.
[`appendAccountableReviewState`](static/war_room.js) and
[`EpicCloseReviewUi.append`](static/epic_close_review_ui.js) use the same check
summary in board and room views. The existing health-audit and explicit Feature
repair controls are separate. The owning component and existing integrated
`cascade-war-room-http-code` and `cascade-dashboard-code` views are linked from the
[architecture source](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
Verification: [open-review API cases](../../tests/war_room/test_open_reviews_api.py),
[real browser rendering and action cases](../../tests/war_room/test_ui_render.py),
and [independent restoration](../../tests/test_review_health.py).

`REQ-WARROOM-REVIEW-004`: Review, board and room reads expose prospective
validation, accepted merge identity, exact merge-SHA CI, product-trunk sync,
physical-board proof, accountable repair owner/prerequisite and independently
verified closure as separate persisted dimensions. Exact revisions remain
visible. Pending, unavailable, stale and failed evidence are distinct, and only
the matching remote delivery evidence can establish verified closure.
The Epic moves to Done and reports `team_phase=closed` once the forge confirms
the registered implementation PR merged on its original route. Both focused
and full boards honor the receipt even if local trunk still has the active
copy. War Room Merge, Recheck and an externally observed merge all reach
[the same controller](../boss/DESIGN.md#epic-remote-acceptance). The controller
cleans up local branches after delivery. A retained branch or failed cleanup
leaves the card in Done. A closed, unmerged PR keeps its blocker. The panel reports post-merge CI,
board inspection and deferred local sync independently. Missing diagnostics
cannot revoke the completed receipt. Feature rows keep their own integration
status and mark product-trunk CI inapplicable.
An accepted Feature review whose scoped repair generation is still unverified projects
merge verification pending (including an explicit generation mismatch), not
successful closure. Epic review preparation reports the affected child IDs for
`child_repair_verification_pending` rather than requesting another approval.
`REQ-WARROOM-REVIEW-005`: The Feature board has Backlog, Active, and Merged and closed sections. The collapsed count shows how many teams have closed and how many are still in closeout. The board and Open Reviews pane consume the same
persisted review disposition; the display does not change the owning plan status.

| Polled disposition | Feature column and label | In Open Reviews |
| --- | --- | --- |
| Open or reopened | Active · Awaiting review | Yes |
| Closed without merge | Active · Review closed without merge | No |
| Merged into a stacked predecessor | Merged · awaiting upstream integration | No |
| Merged into the Epic target, verification pending | Merged · verification pending | No |
| Accepted merge, checkout retained | Merged · team closing | No |
| Accepted merge, completed plan, team stopped and checkout retired | Team closed | No |

The Epic card progresses from coordinating Features to **Preparing PR**
and **Monitoring PR**. Once published, the implementation link stays usable
through running, failing and passing checks. [The board](static/war_room.js)
uses the stored review observation and exposes the Epic as the owner of
integration failures. The [browser test](../../tests/war_room/test_ui_render.py)
exercises these transitions without triggering a forge read on GET.

Preparing a review keeps the staged Feature in Active. A live team without a
merged review also remains Active. Review-disabled and historical completed
Features retain their existing completed-document placement. A merged Feature
with pending delivery or a live team turn displays attention in the collapsed
count and retains Open team when expanded. The row identifies a live turn
separately from review verification. Feature retirement remains independently
controlled by the delivery and cleanup gates; Epic completion is not required.

`DEC-WARROOM-REVIEW-005`: Reuse the existing completed projection key and collapse
control for the Merged section, without introducing another physical lifecycle
folder or changing any delivery, approval or Epic close gate. The serializer
uses the existing review projection and process-local live-turn observation;
GET does not create a team or refresh forge evidence.

`DEC-WARROOM-REVIEW-001`: [`feature_review_views`](../review.py) joins the durable
review registry and Feature delivery projection with
[`latest_feature_repair_records`](../feature/repair.py). The latter performs one
canonical action-ledger read for a request and retains the latest waiting,
active, refused, or verified open-review generation for explanation without
granting execution authority. A request superseded before admission remains visible in repair history. The board uses the original review generation for delivery, CI and team closure.
For Epic reviews the same bulk reader joins canonical review-rebase evidence by
owner, URL, exact remote pair and review generation through
[`_epic_recovery_projection`](../review.py). Missing or ambiguous identity cannot
display admission or execution; completed action state is not independent
verification. An Epic card cannot submit the Feature repair form; it can request the scoped
deterministic observation described below. Operator-local trunk sync failure remains in the Epic close receipt rather
than a second MR conflict. The Epic room renders the same close and recovery
dimensions from the board. After the completed Epic queue is pruned, the physically completed Feature and its accepted commit in the verified Epic merge preserve the closure evidence. [`handle_get_open_reviews`](review_routes.py),
board serialization, and Feature document serialization consume that shared
projection. They do not call tracking transport, refresh forge evidence, start a
provider, enqueue work, or publish recovery progress. Product-root review
identity and tracking-root plans/actions remain joined through the configured
project context. The authorized Watchdog health pass persists a bounded
observation through [`record_feature_review_evidence`](../review.py) after its
forge query; unavailable publication remains a typed health wait rather than
allowing an action to proceed with evidence that readers cannot inspect.
[`_post_merge_delivery_projection`](../review.py) validates the current Feature
generation and its bounded prospective, acceptance and merge-CI payload without
Git or forge observation. Only the candidate SHAs and fingerprint from the
validation proof enter the response. A large private board history inside
the proof cannot hide a valid merge. Once the Feature is verified on its
Epic, an expired open-PR poll leaves the verified repair and Done label intact.
[`epic_review_snapshot_to_dict`](serialize.py) applies
the same fail-closed presentation rule to the Epic close receipt, including
local/remote heads, sync result and physical-board fingerprint. The registered merge determines closure independently.
Epic recovery route identities are checked without truncation; a malformed or
oversized route cannot establish owner admission.
Malformed, incomplete or oversized evidence becomes unavailable with a refresh
prerequisite; a mismatched generation or revision becomes stale. The typed
[`EpicReviewSnapshot`](../review.py) refuses new incomplete verified receipts,
while its persisted loader downgrades incomplete legacy flags before projection.
GET and dashboard polling do
not fetch Git, query a forge, validate CI, start a provider, scan an unbounded
ledger or mutate lifecycle state.

`DEC-WARROOM-REVIEW-002`: [`handle_post_review_repair`](review_routes.py)
derives the local operator from the loopback listener, validates the closed HTTP envelope,
and delegates once to
[`request_feature_review_repair`](../team_supervision.py). The route does not
create a launcher, ledger, replacement review or browser authority. Board and
room rendering and [`createOpenReviewsPane`](static/open_reviews_pane.js) show
the accountable Feature or Epic, original review, implementation/delivery distinction,
CI/feedback freshness, repair generation and typed next prerequisite. Only the
explicit form submits POST. Refresh and background reconciliation use the
read-only open-review GET, and response tokens prevent an older GET or action
response from replacing newer browser state.

The authoritative [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
represent this path in `cascade-war-room-components` and
`cascade-dashboard-code` as router → open-review handler → shared review
projection → canonical Feature repair or exact Epic recovery projection. `cascade-war-room-http-code` connects
the local repair handler to the existing operator verifier and durable
team-supervision adapter.

```mermaid
sequenceDiagram
    participant UI as Board, room, or open-review GET
    participant R as Shared review projection
    participant V as Durable review registry
    participant A as Canonical repair action ledger
    UI->>R: Read requested Feature or Epic rows
    R->>V: Load persisted review identities and generations
    R->>A: Load latest open-review repairs once
    R-->>UI: Exact revisions, independent delivery dimensions and typed prerequisite
    alt Missing or stale health evidence
        R-->>UI: Explicit unknown/unavailable or stale evidence
    else Oversized or malformed current, legacy, request, or postcheck evidence
        R-->>UI: Unavailable, not fresh or verified; refresh_review_observation
    end
    alt Verified remote Epic receipt
        R-->>UI: Done, team closed and verified delivery
        R-->>UI: Independent post-merge checks and local sync status
    else Review pending or remote proof incomplete
        R-->>UI: Active Epic with review status or next prerequisite
    end
    Note over UI,A: No forge query, provider start, queue write, or lifecycle mutation
```

The same flow applies after process restart: the reader reloads the registry and
action ledger, validates the complete selected evidence payload before projecting
it, and never repairs either file. A valid normalized observation retains exact
names and generations while displaying only its sorted row window. An oversized
legacy row or fallback postcheck produces no green rows, no verified repair flag,
unknown freshness and the safe refresh prerequisite until an authorized Watchdog
observation replaces it.

```mermaid
sequenceDiagram
    participant H as Local human
    participant UI as Open-review pane
    participant G as Read-only open-review GET
    participant P as Local operator repair POST
    participant A as Durable repair adapter
    H->>UI: Submit stable ID and reason
    UI->>P: Exact review identity and bounded evidence
    P->>P: Apply work admission and validate fields
    alt Admission closed or malformed
        P-->>UI: Typed HTTP refusal; no adapter call
    else Admitted
        P->>A: AuthenticatedHuman(local:operator) and complete request
        A-->>P: Admission, acknowledgement, execution, refusal, verification, next prerequisite
        P-->>UI: Preserve typed result
        UI->>UI: Ignore stale response tokens
        UI->>G: Subsequent refresh
    end
```

Verification: [open-review API tests](../../tests/war_room/test_open_reviews_api.py)
cover current repair evidence, missing evidence, completed/open legacy rows,
split product/tracking roots, shared board/room shapes, and read-only lifecycle
files, local delegation, malformed request refusal.
[Board UI coverage](../../tests/war_room/test_ui_render.py) preserves the active
awaiting-review lane and the merged attention section for a completed Feature and drives a real Chromium action
through pending, failed, admitted, executing, approval-wait and verified
presentation while refreshes remain GET-only.

## Stored team delivery and operator trunk evidence

`REQ-WARROOM-CHECK-003`: Apply the [shared periodic delivery contract](../../DESIGN.md#periodic-delivery-checks)
(`REQ-ROOT-CHECK-001`, `DEC-ROOT-CHECK-001`, `REQ-ROOT-CHECK-002`) to active
and closing Epic/Feature owners even when there is no open merge request.
[team_delivery_views](team_checks.py) reads the atomic tracking-root action ledger
and product-root review registry, with at most 1 MiB per source and 100 sorted
owner rows plus the omitted count. It uses the existing read-only board and
registration projection to identify accountable owners. No new ledger, provider,
Git observation, checkpoint inspection or write belongs to this GET.
[_team_check](team_checks.py) verifies material identity, scope, owner and freshness,
with observation time, next check and cadence recorded by the Watchdog
producer. The bounded `lifecycle` projection exposes the obligation class,
last progress source/time/age, accountable role or blocker, and the last action
result. Current Epic planning restoration is tied to the original plan and
architecture unit while the team waits for human approval. Missing, invalid or oversized evidence is
unavailable; expired evidence is stale, not healthy. The exact original request
and independent postcheck are distinct from the current observation and delivery
acceptance. An unresolved earlier generation remains visible as stale rather
than granting authority to the new generation. The common
[periodic evidence renderer](static/open_reviews_pane.js) includes a separate
classification for live/join, approval, dependency, provider, external waits,
owner failure and operator prerequisite.

`REQ-WARROOM-CHECK-004`: [trunk_inspection_projection](serialize.py) allowlists
persisted operator-trunk inspection, including current/configured branch, remote,
local/remote heads, ancestry, ownership, operation status, up to twenty paths
and omitted count, exact generation and preservation prerequisite. The
[Workspace inspection](../workspace/DESIGN.md#remote-trunk-inspection-and-synchronization)
owns the classification; unknown ownership includes mixed/unproved changes.
The view never infers provenance from paths and never offers repair of these
operator changes. Remote acceptance, merge CI, local synchronization and
physical board/closure remain separate evidence; a successful remote merge
does not authorize a local rewrite. A sync receipt alone cannot prove remote delivery.

`DEC-WARROOM-CHECK-002`: Reuse the local POST
`/api/open-reviews/recheck` ([handle_post_review_recheck](review_routes.py)).
The only inputs are one work ID and one current displayed token. A namespaced team token
binds the complete stored observation revision (including its timestamp), not a browser repair scope.
[recheck_team_delivery](team_checks.py) revalidates it under the existing lifecycle
lock before delegating to the bounded
[reconcile_owner_delivery](../watchdog/team_delivery.py) adapter. Concurrent
requests and periodic reconciliation share the lifecycle fence. The token
authorizes observation and readback. Periodic admission owns the original
action and its finite owner budget. Old revisions,
malformed identities and unregistered owners refuse without observation.
The existing open-review and health-audit views retain their distinct routes.

```mermaid
sequenceDiagram
    participant UI as Open reviews and team checks pane
    participant HTTP as Loopback War Room HTTP
    participant Store as Stored action and review evidence
    participant W as Existing Watchdog owner adapter
    UI->>HTTP: GET /api/open-reviews
    HTTP->>Store: Bounded read-only team obligation projection
    Store-->>UI: Check, request, postcheck and separate trunk receipt
    Note over UI,Store: Remote accepted plus local unknown/mixed = preserve heads and paths
    UI->>HTTP: POST recheck (work identity, stored token)
    HTTP->>Store: Validate token and owner under lifecycle lock
    alt Current exact token
        HTTP->>W: Recheck one owner and original evidence
        W->>Store: Persist observation and independently verify original obligation
        W-->>HTTP: Bounded outcome
    else Stale, invalid or unauthorized
        HTTP-->>UI: Refusal / refresh prerequisite, no observation
    end
    UI->>HTTP: GET stored evidence
```

The [C4 model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
link `cascade-war-room-components`, `cascade-war-room-http-code` and
`cascade-dashboard-code` to the actual HTTP, lock-fenced observation, projection
and rendering functions. See the [HTTP owner-receipt scenarios](../../tests/war_room/test_team_delivery_ui.py)
and [real browser rendering and recheck tests](../../tests/war_room/test_ui_render.py).
Neither a display nor a recheck result constitutes approval, delivery acceptance,
or local synchronization authority.

## Recovery summaries and planning transcripts

A Feature PR conflict shows the Lead’s current work on the Feature card and
the repair stage in Current recovery progress. If the incident page is delayed,
the room still displays the board’s current repair and next step. Board activity requires a live
turn. A reported blocker, a return without a merge or a rejected candidate
appears as a repair blocker with detail in the Feature room. A later attempt
keeps the original PR and clears obsolete blocker text. A conflict while
joining the stack uses the same Lead progress and blocker labels before
a PR exists. The repair completes when the controller verifies the local
merge. PR publication and integration remain separate steps.

`REQ-WARROOM-PROGRESS-001`: A safe current recovery entry distinguishes
requested/queued, acknowledged, investigating, executing, waiting/blocked with
a prerequisite and owner, retryable failure, exhausted attempts, verification
pending, verified completion, and stale/unavailable evidence. It carries stable
action/generation/attempt identity, nullable source occurrence time, observation
freshness, safe next step, sanitized target/reason and bounded receipt references.
Concurrent entries order unresolved blockers first, other unresolved work next,
and verified completion last; material occurrence and stable entry identity break
ties. A stale entry retains its last supported blocker priority.

`DEC-WARROOM-PROGRESS-001`: The safe presentation contract is version 1 and is
published ahead of GET under product-root work-ID hashes. Public consumers use
only an atomic pointer, its immutable manifest and bounded pages. The producer's
writer index and raw action/incident ledgers are not read surfaces. Missing,
expired, corrupt, identity-mismatched or incomplete evidence must remain explicit
pending/unavailable metadata rather than a healthy empty result.

The Watchdog [materializes this contract](../watchdog/DESIGN.md#current-recovery-progress-publication).
`GET /api/recovery/progress` and board serialization share
[`read_recovery_progress`](recovery_progress.py). The route defaults to 50 and
caps at 100 entries; its opaque cursor binds exact work ID, immutable revision
and row offset. A superseded revision returns a typed restart conflict. The
compatible `recovery_incident` board field is derived from the same selected
entry and carries additive version, revision, entry, freshness, count and
continuation metadata under `recovery_progress`, including a compact safe primary
with bounded receipt and milestone references. Across board rows, reads share
the 100-entry, 1 MiB source budget and each response remains below 256 KiB.

For a [published Epic owner wait](../recovery_progress/DESIGN.md#interfaces),
[`board_view_from_index`](serialize.py) passes the bounded primary through
[`board_recovery_projection`](recovery_progress.py). The row uses
[`appendRecoveryProgressEntry`](static/war_room.js) to show the Epic ID,
refusal, prerequisite and next step together. A restarted reader reopens the
published pointer. Expiry returns pending evidence until Watchdog republishes.

The dashboard renders that shared primary persistently on its board row and reads
the same immutable pages beside Historical for ordered concurrent incidents. The
room binds asynchronous results to work ID and projection revision, restarts a
superseded continuation, and never splices a late graph or revision into the
current panel. Historical polling starts a single-flight current-progress read
alongside each incremental transcript read, so committed notifications and their
milestones can appear independently while an authored reply remains pending. A
background read retains the displayed projection until its typed result arrives
and does not reset transcript scroll, paging cursors or high-water. State, stage,
owner, occurrence, freshness and delivery lag remain distinct; queued work is not
presented as execution and publication is not presented as verified completion.
Recovery text is assigned through DOM text nodes, while actions accept only local
root-relative URLs and committed milestone references resolve to stable transcript
fragments.

`REQ-WARROOM-TRANSCRIPT-001`: Historical chat preserves the owning Epic or
Feature's human and presentable role messages. Reading chat does not invoke a
graph or backfill a checkpoint. Task teams do not accept persistent-room chat.

`REQ-WARROOM-TRANSCRIPT-002`: Transcript writers serialize by graph across
processes. A successful append means its exact JSONL line reached durable storage
before its unique message/source key and byte range committed. Recovery completes
only an empty, complete, or matching partial intended tail; conflicting bytes or
an uncertain room owner stay pending without truncation. A completely visible
pending line is fsynced with its parent directory before its index row commits.

`REQ-WARROOM-TRANSCRIPT-003`: Each retained committed recovery receipt can add
one concise `System · Recovery` line to its owning Epic or Feature room. The
line preserves receipt and entry identity, action generation, attempt and
transition sequence, nullable occurrence, safe target/source reference and
direct, reconciled or legacy-unknown provenance. Neither model output nor an
observation timestamp can mint or deduplicate a recovery line.
The recovery fast path supplies one monotonic deadline to append admission,
graph thread/process fences and SQLite waits. Each sequential schema or lookup
statement recomputes its busy timeout from that same deadline. Exhaustion remains pending and
replayable; an admitted JSONL append/fsync is an indivisible filesystem mutation
and is not represented as a hard real-time guarantee.

`REQ-WARROOM-TRANSCRIPT-004`: Room movement remains recoverable across process
death after copy, source removal, owner publication, or incarnation reset. A
pending move blocks other transcript writers, accepts only its fingerprinted
destination, and never rewrites conflicting source or destination bytes.

`REQ-WARROOM-TRANSCRIPT-005`: Historical GETs expose at most 100 rows from no
more than 1 MiB of immutable projection source and serialize at most 256 KiB.
Versioned cursors bind graph, room incarnation, direction, append sequence and
older-page high-water. Missing or unsafe publication is pending, and a changed
incarnation requires restart. The compatible chat route returns only the latest
window with explicit completeness, incarnation and older-continuation headers.
An oversized body remains available as UTF-8-aligned immutable chunks of at
most 64 KiB after a labeled bounded preview; a cursor inside a UTF-8 character
is refused with typed `400 invalid_request`. Every successful incomplete detail
read advances its byte offset positively, and no row is silently deleted.

`REQ-WARROOM-TRANSCRIPT-006`: The Historical browser consumes versioned latest,
older and after pages while keeping transcript incarnation independent from the
current recovery projection revision. It merges rows only when graph and
incarnation match, preserves the older-page high-water and scroll position, and
restarts instead of mixing a stale page or detail response. Durable message IDs
provide keyboard-focusable anchors. Recovery milestones are labeled
`System · Recovery` separately from human and authored role replies; nullable
occurrence, append time and provenance remain visible. Incomplete import and
pending publication are explicit. Oversized previews open through bounded detail
continuations, and only allowlisted local references become links.

`DEC-WARROOM-TRANSCRIPT-001`: Keep authored history in the owning room's
`docs/_war_room/chat/<graph-id>.jsonl`. The room follows registered document
ownership, including a backlog Feature's parent and a completed Epic's surviving
tracking checkout. History and a current recovery summary have different
evidence sources; an authored conclusion does not change an action's state.
Epic and Feature role nodes persist a durable message ID. Direct kickoff and
explicit writer backfill use that ID with checkpoint lineage and message ordinal
as the role-reply source identity. Replaying one reply returns its committed row,
while distinct replies with identical author and body remain distinct. An older
author/body-only match is retained with null occurrence time and
`legacy_unknown` provenance rather than being assigned a fabricated identity.

`DEC-WARROOM-TRANSCRIPT-002`: JSONL remains authoritative. A writer-only SQLite
index under the canonical tracking runtime root records message/source
uniqueness, append sequence, offsets, room incarnation and one durable exact-line
intent. A rewrite intent records the original fingerprint, exact replacement and
target incarnation before replacing JSONL. Restart either repeats replacement
from matching original bytes or finishes index reset from matching replacement
bytes; other bytes remain pending. The adjacent graph-hashed advisory lock
fences append, explicit sync, rollback rewrite and room movement across
processes. Legacy rows are indexed in resumable passes of at most 100 rows and
1 MiB without rewriting their IDs or append timestamps; their source occurrence
remains unknown. Dispatch and terminal checkout retirement persist a move intent
with source fingerprint and target incarnation before copying committed history.
They durably remove the source, publish the new registered owner, and atomically
reset offsets and clear the intent under the same fence. Retry reuses that
incarnation. When terminal owner publication removes the checkout, routing
evidence at the destination can finish the retained move intent without
reopening the removed owner.

`DEC-WARROOM-TRANSCRIPT-003`: Use `recovery:<receipt-id>` as the unique transcript
source key. Route Task receipts through their current owning Feature, reject
ambiguous or unsafe evidence as typed pending, and return the committed message,
incarnation and append sequence only after the graph fence releases. Replaying a
receipt therefore returns the existing message without a second JSONL line.
Receipt-to-entry/graph/message mappings remain immutable across room rewrites and
moves. Their incarnation and append sequence are refreshed only from the current
fenced source acknowledgement. That private lookup opens only an existing,
compatible index read-only; it performs no schema initialization, repair,
legacy import or projection publication. The publisher opens its write
transaction before the fence and commits the mapping and entry references before
releasing it, so delayed acknowledgements cannot restore stale routing metadata.
Its bounded fenced lookup reads only complete intent-free index state; repair,
import and projection publication remain outside the publisher transaction, and
pending state remains eligible for replay.

`DEC-WARROOM-TRANSCRIPT-004`: After index commit, writers publish
content-addressed transcript pages and oversized-body blobs, then atomically
replace a graph-hashed direct pointer under the tracking runtime root. GET opens
only that no-follow pointer, its immutable manifest and the pages or detail blob
named by the request. It never opens writer SQLite, scans authoritative JSONL,
loads a checkpoint, repairs history or probes Git, providers or processes.
Rollback and legacy-label rewrites invalidate the pointer before replacement and
republish under the new incarnation, so interrupted mutation is unavailable
rather than stale healthy history.

`DEC-WARROOM-TRANSCRIPT-005`: Browser paging state is scoped to the selected
graph and published room incarnation. Latest reads replace that state; older and
after reads deduplicate by durable message ID and retain their supplied cursors.
A typed cursor restart discards the affected browser state and reloads latest.
Late responses from an earlier graph, incarnation or detail request are ignored.
The compatible chat array remains an API surface but is not the Historical
browser's paging authority.

The authoritative [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connect `cascade-context` → `cascade-containers` →
`cascade-war-room-components` → `cascade-dashboard-code`. The Dashboard
component owns these implementation nodes, even when a supervisor caller uses
the transcript library within the same Python runtime.

| Entry point | Input, output and boundary |
|---|---|
| [read_recovery_progress / read_recovery_progress_many](recovery_progress.py) | Open only a work-hashed direct no-follow pointer, its immutable manifest and requested pages. Validate exact work/repository identity, freshness, revision and row shape while enforcing aggregate source, row and response budgets. Missing, stale, corrupt and wrong-root evidence is typed pending. |
| [board_recovery_projection](recovery_progress.py) | Preserve the coarse `recovery_incident` surface while selecting its action and revision from the same safe entry returned to room consumers. Presentation never grants retry authority. |
| [loadCurrentRecoveryProgress](static/war_room.js) | Read and present revision-bound current and concurrent entries beside Historical, restart changed continuations, reject late graph responses and allow only local action or committed milestone links. Background reads retain the prior projection until the typed replacement arrives. |
| [handle_get_transcript / handle_get_chat](sidecar_routes.py) | Validate the versioned page/detail or compatible latest-window request and map invalid input, cursor restart and unavailable publication to typed 400, 409 or 503 responses. The compatible array adds `Link` and transcript completeness headers. |
| [publish_transcript_projection](transcript_pages.py) | Project only committed append-sequence/offset rows into content-addressed pages, bounded previews and exact detail blobs, then atomically advance the direct graph pointer. Partial legacy import is published as incomplete coverage. |
| [read_transcript_page / read_transcript_detail](transcript_pages.py) | Open only regular no-follow projection artifacts, enforce 50-default/100-maximum rows, 1 MiB aggregate source and 256 KiB response ceilings, and return incarnation/high-water cursors or UTF-8-aligned 64 KiB detail chunks. |
| [submitChatCompose](static/war_room.js) | Sends the draft directly to the attached graph. A successful write triggers Historical refresh, and a failed write restores the draft if that room is still attached and the composer is empty. |
| [pollChatSidecar](static/war_room.js) | Refresh graph/incarnation-scoped Historical state, merge after pages by durable ID, and single-flight the independent current-progress read without changing transcript scroll or page high-water. Latest, older and bounded detail helpers restart typed stale cursors without mixing history. |
| [graph_transcript_fence / _connect_index](chat_store.py) | Lock a graph at a stable tracking-root path across threads and processes and open its writer-only full-synchronous intent/offset index. Caller deadlines bound lock and SQLite waits, with the remaining busy timeout refreshed before each schema statement; admitted lock-file and database opens remain filesystem work. The SQLite file is not a GET surface. |
| [fenced_transcript_source_acknowledgement / _connect_existing_index](chat_store.py) | Hold the graph fence while opening only an existing compatible index read-only and yielding complete current source-key routing. Schema and routing queries each use the remaining caller deadline. Missing schema, pending intents, incomplete indexing, exhausted time or an unavailable room fail pending without initialization, repair, import or page publication. |
| [append_transcript_message / remove_message](chat_store.py) | Reconcile only an exact pending tail, durably stage intent, append and fsync JSONL, then commit uniqueness/offset before acknowledgement. Rollback and legacy-label rewrites journal the original fingerprint, replacement and target incarnation before replacement, then reset and re-import the index. Restart accepts only matching original or replacement bytes, retains message/source identity and leaves conflicts pending. |
| [move_transcript_room / resume_transcript_room_move](chat_store.py) | Journal the source fingerprint, destination and target incarnation before durable copy; remove the matching source and publish the lifecycle owner inside the graph fence; then rebuild offsets and clear the journal. Retry or terminal lifecycle recovery accepts only the journaled destination. Conflicting bytes remain untouched and pending. |
| [append_committed_recovery_receipt](recovery_milestones.py) | Validate safe receipt fields, resolve the owning graph across registered roots, and carry one remaining deadline through deterministic append and current fenced acknowledgement. Unknown routing, unsafe target/reference, contention or incomplete evidence remains pending and replayable. |
| [append_planning_turn_to_chat](planning_transcript.py) | Sanitize and append new role messages supplied by [graph invocation](../workspace/kickoff.py), carrying checkpoint ID, persisted ordinal and durable message ID. Provider failure details become a bounded system message without exposing raw output. |
| [sync_planning_transcript_to_chat](planning_transcript.py) | Explicit writer work loads the owning graph checkpoint and replays the same stable role-reply source keys. When a keyed system reply still carries the obsolete provider diagnostic for a dependency declaration, sync verifies the source message and repairs the stored text under the transcript fence. The message keeps its ID and timestamps. GET remains read-only. |

```mermaid
sequenceDiagram
    participant K as Workspace kickoff
    participant G as Owning graph and checkpoint
    participant T as Planning transcript library
    participant F as Graph OS fence and intent index
    participant C as Owning room JSONL
    participant P as Immutable page projection
    participant UI as Historical GET
    K->>G: Invoke admitted role turn
    G->>G: Persist role messages
    G-->>K: Return
    K->>T: New message slice + checkpoint lineage/ordinal
    T->>F: Fence graph; reconcile exact pending tail
    F->>F: Commit exact-line intent and expected offset
    F->>C: Append line and fsync
    F->>F: Commit unique key/offset; clear intent
    F->>P: Publish committed pages; advance direct pointer
    F-->>T: Release fence; acknowledge
    UI->>P: Read pointer, manifest and requested pages only
    alt Return-to-append interruption
        K->>T: Explicit checkpoint sync
        T->>G: Read saved messages and durable IDs
        T->>F: Replay the same source keys through durable append
    else Crash before index commit
        T->>F: Retry
        F->>C: Complete only matching empty/partial intended tail
        F->>F: Commit key/offset once
    else Unexpected tail or owner
        F-->>T: Pending; preserve all unrelated bytes
    end
```

```mermaid
sequenceDiagram
    participant L as Workspace lifecycle
    participant F as Graph fence and move intent
    participant S as Source room
    participant D as Destination room
    participant R as Owner registry
    L->>F: Persist source fingerprint and target incarnation
    F->>D: Copy and fsync history and parent
    F->>S: Remove matching source and fsync parent
    F->>R: Publish idempotent owner switch
    F->>F: Reset offsets; install incarnation; clear intent
    alt Restart at any boundary
        L->>F: Resume retained intent
        F->>D: Verify exact fingerprint
        F->>R: Retry switch or verify destination routing
        F->>F: Finish index transition once
    else Conflicting source or destination
        F-->>L: Pending; preserve both sides
    end
```

Action attempts and acknowledgements persist independently in the
[Task-owned ledger](../task/DESIGN.md#action-evidence-and-transcript-boundary).
Chat stores source occurrence and append times separately. Its recovery lines
are deterministic projections of committed receipts; they do not authorize a
retry or establish execution/verified resolution beyond the cited receipt.
Verification: [bounded progress scenarios](../../tests/war_room/test_recovery_progress_api.py),
[projection scenarios](../../tests/war_room/test_recovery_incident_projection.py),
[transcript scenarios](../../tests/war_room/test_planning_transcript.py) and
[read routing](../../tests/war_room/test_chat_poll_routing.py), and
[durability/recovery scenarios](../../tests/war_room/test_durable_chat_store.py)
exercise these boundaries, including two real writer processes, exact-tail crash
states, bounded legacy import, every durable room-move boundary, split roots,
terminal checkout removal, replacement-before-index rewrite recovery and GET
without graph construction.
[Recovery milestone integration](../../tests/recovery_progress/test_transcript_milestones.py)
checks duplicate receipt replay, distinct sequences, nullable occurrence,
after-commit notification and restart reconciliation with ordered references.
[Bounded transcript API scenarios](../../tests/war_room/test_transcript_pages_api.py)
check latest, older and incremental pages, legacy continuation headers, typed
restart/unavailable responses, projection-only GET, response ceilings and exact
multi-chunk UTF-8 detail reconstruction. The Chromium Historical journey in the
same file checks distinct milestone/authored rendering, keyboard anchors, older
scroll retention, incremental appends and preview-to-detail continuation. The
[browser refresh race harness](../../tests/war_room/war_room_refresh_races.mjs)
checks that Historical polling refreshes progress and transcript projections
together without duplicate reads.

## Bounded health-audit projection reads

`REQ-WARROOM-AUDIT-001`: Dashboard consumers read only the current projection
pointer, its one immutable manifest, and the requested current, coverage, or
history pages. Regular-file no-follow opens cap total source bytes at 1 MiB,
rows at 100, and the serialized result at 256 KiB. Missing, stale, corrupt,
incompatible, or wrong product/tracking evidence is typed `pending`; it never
becomes an empty healthy result.

`DEC-WARROOM-AUDIT-001`: `audit_projection_reader.py` validates the bounded
manifest header and each page it actually visits instead of calling the
producer's full-epoch validator. Filters are normalized exact work ID, owner,
verification status, and UTC occurrence bounds. Opaque cursors bind those
filters to section, epoch, page, and row offset and contain no path. A newer
pointer returns an explicit epoch restart. Budget exhaustion returns an
incomplete page and continuation while preserving producer `source_ref`,
legacy provenance, and `detail_truncated` without opening a recovery ledger.

## Refresh latency and coherent read projections

`REQ-WARROOM-PLAN-READ-001` — For the same evidence, the board and plan must
agree on active Feature approval. A pending architecture publication must
identify the outstanding work without asking for another scope approval.
A slow plan must identify the selected work and offer retry on failure.

`DEC-WARROOM-PLAN-READ-001` — Each resource that needs board state shares its request-local physical
scan and merged snapshot across its projections. The initial read must return
the selected Markdown, work identity, document revision and essential navigation.
A comments deep link must work while comparison services are pending or unavailable.
[WarRoomRequestHandler._handle_plan_resource](server.py) dispatches
`GET /api/doc/<id>?view=content` to [plan_content_to_dict](serialize.py).
The `/api/plan/<id>/review-state` and `/api/plan/<id>/brief-comparison` GETs
require one `document_sha`. They return `work_id` and `document_sha` alongside
[_review_state](server.py) evidence or [brief_comparison](plan_comparison.py)
fields. A changed revision returns HTTP 409 with `state: stale`. Reload reads
the selected document again before requesting evidence. The legacy
[WarRoomRequestHandler._handle_doc_with_snapshot](server.py) shares the review
projection. See `cascade-war-room-http-code` and `cascade-diagram-review-code`.

[bootstrapPlanViewer and initPlanComments](static/plan_viewer.js) are the
browser entry points. The [Code views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
place these responsibilities in `cascade-dashboard-code`, reached from
`cascade-war-room-components`. HTTP transport owns response compression.

Readiness uses the same [active Feature evaluator](serialize.py) as the board.
A backlog Feature uses its parent's focused projection. A current scope can still
await architecture publication. [Review resolution](architecture_routes.py) shares
a [request-local review store](../workspace/architecture_review.py) across lineage
and tuple lookups. Each approval mutation revalidates the current evidence.
The browser must disable approval until live readiness matches the displayed plan.
An independently loaded original brief, comparison or thread confers no authority.


`REQ-WARROOM-PLAN-READ-002` — Document rendering and comment-anchor mounting
are independent of readiness, original-brief comparison and architecture reads.
Resource state is keyed by work ID, document SHA and a browser request generation;
committed comparisons additionally retain their authorized base/proposal pair.
A response from an obsolete generation cannot replace content, attach threads or
enable an action. Document SHA is not a substitute for an architecture approval
tuple. Task pages retain their existing absence of separate planning threads and
architecture approval.

`DEC-WARROOM-PLAN-READ-003` — Keep the existing full document projection for
compatibility, and provide an explicit content-only read for the plan bootstrap.
Its serializer allowlists identity and navigation fields instead of invoking the
full readiness-enriched metadata serializer. Review state and original-brief
comparison are separate resources; the latter reads only the work document's
committed sides. Design and C4 reads begin when their tab is selected. This keeps
legacy consumers compatible without making their richer projections part of the
initial rendering dependency.

| Resource boundary | Entry points and failure behavior |
|---|---|
| Content-only work read | [HTTP document dispatch](server.py) and [document serialization](serialize.py): selected Markdown, SHA, ID, title, tier, parent/children and lifecycle metadata only. Unknown work returns not found. No readiness, delivery aggregation, design blob reads, line diffs or render operations. |
| Review state | [HTTP dispatch](server.py), [active Feature readiness](serialize.py) and [review envelope](architecture_routes.py): existing canonical readiness/dependency/action evidence with the observed document SHA. Mismatched expected SHA refuses as stale; missing evidence remains pending. Mutations still revalidate authority. |
| Original brief | [comparison context and selected text](plan_comparison.py): authorized committed work-document pair, excluding frontmatter. Uncommitted or unavailable proposals are scoped unavailable; no design tree traversal. |
| Threads | [initPlanComments](static/plan_viewer.js) and the existing comments API: preserve original anchors and historical/outdated labels. Browser generation guards prevent an old request from mounting into a new plan. |
| Browser resource lifetime | [bootstrapPlanViewer](static/plan_viewer.js): mount content first, independently start comments and review state, load brief comparison on explicit reveal, dispose superseded timers/listeners and reject obsolete responses. Each failed resource offers local retry. |

[Plan dispatch](server.py) reads the resolved path at its last touching commit
with [read_blob](../board/gitutil.py) and parses both frontmatter and Markdown
from that blob with [parse_text](../board/parse.py). This preserves commit-based
comment anchors across working edits. A missing committed blob yields stale.
Unversioned content carries a null SHA and cannot authorize review. Review
requires the live document to match the committed projection before and after
evaluation, including metadata and path. A mismatch returns 409 stale without
action evidence. After a commit, refresh obtains the new SHA and retries review.
The [HTTP regression](../../tests/war_room/test_http_read.py) exercises this
sequence independently of the registered brief revisions.

[mountPlanResources](static/plan_viewer.js) owns one page lifetime per work ID
and committed SHA. [readPlanResource](static/plan_viewer.js) checks both response
fields for readiness, approval reconciliation, dependency refresh and the original
brief. A local retry supersedes its observation. A stale review leaves controls
unavailable until a matching read succeeds. Dependency actions invalidate approval
scope and require fresh revision-bound readiness even when the action returns a
projection. Matched operator and dependency metadata remain usable while publication
is pending. Uncommitted Markdown remains readable.

[mountBriefComparison](static/plan_viewer.js) moves the existing article into the
proposed column on reveal, preserving its gutter handlers and thread anchors.
[mountReviewTabs](static/plan_viewer.js) loads the Design inventory on demand.
For published reviews, either Design or C4 mounts
[initPairedC4Review](static/plan_viewer.js) from publication metadata.
Design requests pinned context only on disclosure. Publication and context
failures have separate retries and leave file selection available.
The C4 tab starts the project preview and retains its current/proposed snapshot IDs across retries.
For split architecture repositories and published work without a registered planning
branch, the C4 tab requests a combined layout of the published review through
`POST /api/architecture/plan-preview` with `resource=publication`. The server
derives its inputs from the authorized review unit and tuple. This presentation
does not change approval evidence. Board and metadata reads never schedule it.
Leaving C4 invalidates pending preview responses and suspends preview polling.
Page exit stops polling and invalidates the mounted generation. A restored page
reloads content before accepting fresh evidence.

The content-only read does not create another persistent store. Canonical work
records, comment storage and architecture review evidence retain their existing
owners. Browser state is disposable: refresh obtains the current work identity,
clears readiness and reopens independent resources. A readiness request observes
the document identity around its projection and refuses a changed document;
approval POST remains the final authority check if evidence changes afterward.
On comparison failure the visible plan and comments remain usable. Comparison
retry retains its committed pair, or reports that explicit refresh is required.

Verification ownership follows `cascade-dashboard-code` and
`cascade-war-room-http-code` for document/review routes, and
`cascade-diagram-review-code` for brief-only comparison. The normal scenario is
content → comments and current readiness → optional brief comparison. The failure
scenario holds comparison replies across a document refresh, delivers them last,
and verifies that only current readiness can enable approval. Existing
[plan viewer tests](../../tests/war_room/test_plan_viewer.py),
[inline thread tests](../../tests/war_room/test_plan_inline_threads.py) and
[comparison tests](../../tests/war_room/test_plan_comparison.py) provide the
regression fixtures; independent rendered evidence is required for progressive
loading and stale-response behavior.

```mermaid
sequenceDiagram
    participant UI as Plan viewer
    participant Doc as Work document
    participant Threads as Comments
    participant Gate as Readiness and evidence
    UI->>Doc: Open work ID or refresh
    Doc-->>UI: Markdown, navigation and revision
    UI->>UI: Display plan and mount comment anchor
    par Review threads
        UI->>Threads: Load for selected work and revision
        Threads-->>UI: Threads with original anchors
    and Approval
        UI->>Gate: Read current readiness
        Gate-->>UI: Current evidence or scoped failure
    end
    opt Selection or revision changed before reply
        UI->>UI: Discard obsolete reply and keep current controls
    end
```

The server gives plan HTML and document reads a 45-second deadline. The browser names the selected work after three seconds and allows 50 seconds for document loading. These limits also bound degraded reads.

A failed panel offers its own retry. Reload reconstructs browser state from the
work ID and authorized revision. Outstanding responses belong to their original
request and selection. The approval control returns to pending on revision change.
Historical comments retain their original revision and outdated-thread indication.

[Feature readiness tests](../../tests/war_room/test_board_feature_readiness.py)
check that opening an approved active plan needs no board refresh.
[Viewer tests](../../tests/war_room/test_plan_viewer.py) exercise slow loads
and [comparison tests](../../tests/war_room/test_plan_comparison.py) verify
the pinned inventory and changed text.

`REQ-WARROOM-LIFECYCLE-FEEDBACK-001`: Activating an Epic team and approving
Epic plans or individual Features acknowledge the first operator click immediately, with a disabled
pending control that survives board redraws. A successful write shows an
acknowledgement before the follow-up board GET completes. The actual column,
readiness, and approval state still come from the canonical board; the UI must
not fabricate lifecycle state or require a full page reload. A refused write
shows its reason directly on the affected work row across polling; a lost response
is an unconfirmed outcome, not proof of failure. The activation route returns a
JSON conflict for known board/workspace errors rather than dropping its connection.
The Epic plan viewer shows pending and confirmed plan approval independently
from the Feature plan viewer's individual approval control. The Feature control
retains the exact review tuple, submits those displayed bytes, and shows typed
waiting, refusal, and unconfirmed outcomes beside the plan. A board Feature action first
loads and visibly presents its scoped review tuple, then submits that same tuple.
Its row-local status renders the typed approval result, canonical approval state,
explanation, affected work IDs, execution state, and readiness reasons. A timeout
or disconnect requires a fresh canonical board read before retry becomes available.
For an ordinary active Feature, [the board and plan page](serialize.py)
show the original approval as read-only and direct the operator to the PR
for plan changes. An unavailable record is reported separately from execution
and offers no renewal action. Corrective Features retain exact approval.
Backlog Task rows show checkout refusals before an attempt exists.
The [browser journey](../../tests/war_room/test_late_mint_feature_approval_e2e.py)
checks both surfaces and automatic Task dispatch after plan edits.

`DEC-WARROOM-LIFECYCLE-FEEDBACK-001`: The 10-second read deadline is not a
suitable mutation deadline: recorded activation and approval requests lasted
10.3 and 25.3 seconds respectively. The HTTP server gives activation the same 60-second connection deadline as
approval, rather than closing after the generic 10 seconds. Board activation,
Epic plan approval, and individual Feature approval use a 120-second client write
deadline. The corresponding action identity is keyed by operation and work ID to
suppress duplicate clicks across renders. A durable `ok` acknowledgement remains disabled until
canonical board state confirms the transition, including when a refresh fails.
An action response triggers a fresh single-flight board read; flight and Boss
panels refresh independently. Polling can also observe the durable transition
while the POST is still running. Background board reads defer their DOM update
across a pressed button's pointer gesture so a poll cannot remove the click
recipient between pointerdown and click. Only the latest deferred snapshot is
applied. The plan page protects its approval control from concurrent readiness
updates and checks `meta.plan_approved` after a lost response. The board keeps only
an in-memory Feature action presentation; canonical approval and readiness replace
or confirm it, while an older poll cannot erase a newer pending, saved, refused,
or unconfirmed result. No retry POST is issued automatically, no authorization or
dispatch gates change, and no client state is persisted as board truth.

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Pending: displayed review tuple submitted
  Pending --> SavedWaiting: durable approval, prerequisites remain
  Pending --> Refused: typed refusal
  Pending --> Unconfirmed: timeout or disconnect
  Unconfirmed --> SavedWaiting: canonical GET finds approval
  Unconfirmed --> Pending: explicit retry after canonical GET
  Refused --> Pending: operator retries displayed tuple
```

Regression coverage: `tests/war_room/war_room_refresh_races.mjs` exercises
slow writes, rerenders, acknowledgement before a slow or failed GET, duplicate
clicks, explicit refusal, ambiguous responses, and pointer gestures;
`tests/war_room/test_board_feature_readiness.py` drives the API-backed Feature
action through Chromium with exact tuple display, delayed and repeated clicks,
row replacement, typed refusal, ambiguous transport reconciliation and ARIA focus;
`tests/war_room/epic_plan_readiness_integration.mjs` exercises pending approval,
concurrent readiness updates, reviewed context, dispatch warnings and durable
readback after a lost response;
`tests/war_room/feature_plan_approval_integration.mjs` covers the corresponding
Feature plan state machine, and `tests/war_room/test_board_feature_readiness.py`
drives its loopback document and approval APIs through Chromium. The real Chromium test in
`tests/war_room/test_ui_render.py` drives both buttons through a held pointer
gesture, delayed POSTs, intervening polls and canonical lane/approval updates
without navigating away. The HTTP deadline regression in
`tests/war_room/test_dispatch_routes.py` proves a slow activation response
arrives past the generic request deadline.

`REQ-WARROOM-REFRESH-001`: The first board render is independent of flight,
dispatch summary, chat, audit, provider and pending-brief cancellation reads.
Cancellation controls are disabled while their separate lookup is pending or
unavailable and are refreshed when the lookup completes. Load the dispatch
summary, Open merge requests and Providers when their collapsed panels are
expanded. Authoritative review and provider actions remain explicit. The
browser starts supervisor health and audit reads alongside the initial board,
then chooses an active Epic when one is present, including an Epic whose
authoritative document lives in a registered worktree. Room focus follows the
attached team until the operator changes it.

`REQ-WARROOM-REFRESH-002`: `GET /api/board?view=focused` enriches the Epic
cards, the Features of the selected Epic or all active Epics, and only the Tasks
of a selected Feature. The configured completed-Epic display limit still applies.
The optional `room_feature` query retains the attached
Feature's room projection when its board lens changes. `epic` and `feature`
select the board scope. The compatible unscoped `GET /api/board` continues to
return the full Feature and Task projections and bounded Epic history. Scope
affects presentation, while dependency and lifecycle evaluation retain the
complete merged board as input. The focused
response includes global recovery incident notifications and feature attention
even when the corresponding cards are outside the selected lens.
Refresh cost includes local reads as well as HTTP bytes. A board without a
reviewed Flex selection must not read the provider recovery ledger for waivers.
Completed Epic receipts must remain visible without looking up live repair actions.

`REQ-WARROOM-REFRESH-003` — A busy board must retain the last complete
rows, announce the delay and retry automatically while visible. A card move
during projection must trigger at most one fresh scan per request. A redraw
must preserve open readiness details for the same Feature.
[HTTP read tests](../../tests/war_room/test_http_read.py) exercise late
writer contention, a moving card and recovery without operator input.

`DEC-WARROOM-REFRESH-001`: Serialize Epic readiness from the same request-scoped
board snapshot used for the rest of the response. `project_epic_plan_readiness`
is explicitly a read projection; it does not refresh all registered worktrees per
Epic. `compute_epic_plan_readiness` and approval/sign-off/dispatch boundaries still
fetch authoritative dependency evidence independently of a supplied or cached board.
A UI snapshot is never permission to execute a lifecycle action.

`DEC-WARROOM-REFRESH-002`: Apply the focus before costly per-row projections.
[`board_view_from_index`](serialize.py) batches Epic review snapshots and
completed-Epic staging, retains full pending-review revision evidence when a
backlog Feature requires readiness, and otherwise projects only the selected
Features' delivery evidence. [`loadBoardView`](static/war_room.js) shares an
in-flight read for the same scope and queues a fresh read after a scope change
or lifecycle action. A response for a superseded scope is discarded.
[Live updates](#local-progress-and-long-running-closeout) drive board reads.
[Waiver resolution](../provider_recovery_waiver.py) skips non-Flex batches.
Flex reads retain only waiver evidence from the last two ledger versions,
keyed by file identity and modification metadata under the ledger lock.
The next read observes an atomic replacement. Writes always use the full current
ledger. [Review projection](../review.py) joins live Epic actions only for
nonterminal reviews. [Provider readiness tests](../../tests/war_room/test_provider_readiness_projection.py)
and [board history tests](../../tests/war_room/test_completed_epic_board.py)
check those reads independently of machine speed.
The fallback backs off to at most sixty seconds on failure. For a busy board (HTTP 503 with an
integer `Retry-After` of one to sixty seconds), the browser keeps the last
rows, announces the wait and schedules that delay on the existing timer.
This also covers the first load. Stream hints during the delay are covered
by that fresh read. A successful read clears the busy state. Rebuilding
visible rows retains open activation readiness details by Feature ID so
operators can read a changed blocker without reopening the disclosure.
Selection, relevant new toasts and
confirmed actions can request an immediate read. Open Reviews refreshes when
its panel is open and the projected review membership changes. Amendments
load on expansion. A collapsed Health audit panel suspends background reads.
[Architecture navigation](static/architecture_tab.js) loads the Markdown
parser and shared viewer on first use, including a direct architecture link.
Initial toast
history is the most recent 100 toasts; later reads use the acknowledged byte
cursor, and the browser retains the most recent 200 displayed toasts. The
unscoped toast API continues to expose the full event history.

`DEC-WARROOM-REFRESH-003`: One server-side board projection may run at a time.
[`WarRoomRequestHandler._handle_board`](server.py) admits a competing read only
if the current projection releases its lock within the short acquisition
window (at most 500 ms). An occupied slot returns HTTP 503 with `Retry-After`;
disconnecting a timed-out client does not release the running projection.
A successful writer probe cannot guarantee later availability. The
[request context](../board/lock.py) bounds each lifecycle, pending merge,
priority, event, comment, provider, registry and merged-cache lock wait to
500 ms. The handler releases the slot on contention and returns 503 with
`Retry-After` without sending partial rows. It never holds the lifecycle
lock over the whole projection. These limits apply to lock waits, not the
total time to build or send a response. Writers outside the request keep
their existing synchronization.

If a scanned path disappears before evidence is read, the handler discards
the request snapshots and rebuilds once with a fresh merged scan. A second
failure is reported. Recovery evidence shares one canonical product root
within a batch and still checks the identity of each manifest. The handler
releases the slot when projection and response writing finish, including errors.
[`_json_response_with_headers`](server.py) negotiates gzip
for JSON responses of at least 4096 bytes and sends the encoded length and
`Vary: Accept-Encoding`. The SSH-forwarded browser therefore receives a small
focused payload while the existing uncompressed JSON representation remains
available to other clients.

```mermaid
sequenceDiagram
    participant UI as Browser board
    participant HTTP as War Room HTTP
    participant Board as Canonical merged board
    participant View as Dashboard projection
    UI->>HTTP: GET /api/board?view=focused
    HTTP->>HTTP: Acquire one board read slot
    alt Slot busy or protected read times out during projection
        HTTP-->>UI: 503, Retry-After
        UI->>UI: Keep rows and coalesce hints on the retry timer
    else Projection can proceed
        HTTP->>Board: Request-local snapshot
        HTTP->>View: Scope + complete board, batched evidence
        opt Card disappeared during projection
            HTTP->>Board: Rescan once without cached paths
            HTTP->>View: Rebuild from fresh snapshot
        end
        alt Complete projection
            View-->>HTTP: Visible rows and global notifications
            HTTP-->>UI: Negotiated compressed JSON
            UI->>UI: Render matching lens and retain readiness disclosures
            UI->>HTTP: Request details on selection or panel expansion
        else Rescan failed
            HTTP-->>UI: Report failure without partial rows
        end
    end
```

The [HTTP and Dashboard Code views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-war-room-http-code`, `cascade-dashboard-code`) link request
admission, JSON encoding, initial panel setup, board scope and projection.

Where planning architecture evidence is required, Epic readiness names a
missing, pending, stale or incomplete proposal as a sign-off blocker. A
published decision to keep C4 unchanged can satisfy the gate with its rationale.
An unchanged DESIGN.md needs its own explanation, shown with the design
comparison. Epic approval rechecks both role sign-offs against the current
architecture proposal.

Cold scans parse thousands of frontmatter records across retained worktrees. The
board parser prefers PyYAML's `CSafeLoader` when libyaml is available and falls back
to `SafeLoader`; both retain safe-constructor semantics, schema validation, dates,
round-trip behavior and rejection of Python object tags. This is parser acceleration,
not an additional stale-state cache or a relaxation of document validation.

Regression evidence: `tests/epic/test_plan_readiness.py` verifies no per-Epic fresh
scan in board serialization while authorization still refreshes; board parser
compatibility and unsafe-tag rejection are covered in `tests/board/test_parse.py`.
The [refresh race harness](../../tests/war_room/war_room_refresh_races.mjs)
covers independent cancellation lookup, optional-panel loading, superseded
scopes and forced post-action reads. [Board projection scenarios](../../tests/war_room/test_completed_epic_board.py)
verify that hidden Features and Tasks bypass per-row projection while selected
rows retain their data. [HTTP read scenarios](../../tests/war_room/test_http_read.py)
exercise gzip, bounded toast history and overlapping timed-out board requests.
[Browser scenarios](../../tests/war_room/test_ui_render.py) verify on-demand
Task and utility reads and [attention navigation](../../tests/war_room/test_feature_attention_api.py)
verifies focus and durable acknowledgement across refreshes.

Board serialization also batches completed-Epic staging checks into one integration
registry snapshot, and shares one durable recovery-action snapshot between incident
and task-delivery projections. These snapshots live only for that response; the next
request rereads the registries, and existing locks and standalone action-boundary
reads remain unchanged. `tests/war_room/test_projection_batching.py` verifies the
read count, empty snapshots, and refresh across requests.

## Supervisor upgrade health and banner

`REQ-WARROOM-UPGRADE-001`: Serving and launcher-degraded `GET /api/health`
share one version-1 `operator_upgrade` allowlist. It exposes current and
candidate launcher/worker generation identifiers, available PID/process-start
evidence, capability or protocol generation, compatibility, transition stage,
outage state, remaining starts and the next safe action. Transport readiness,
host observation, deployment verification and work admission remain separate
booleans. A listener, host observation or ordinary local startup cannot imply
deployment verification or admission.

`REQ-WARROOM-UPGRADE-002`: Journal and supervisor-status reads are each capped at
64 KiB, status JSON nesting at eight levels, the complete compact health response
at 16 KiB and local projection work at 100 ms. Request identity is at most 128
ASCII bytes, digests are exactly 64 lowercase hexadecimal characters, process and
generation identities are at most 128 ASCII bytes, display text is at most 256
UTF-8 bytes, and at most eight diagnostics are retained. Identity is rejected
rather than truncated. The response exposes no recipe or authority path, raw
receipt, writer fence, module path, environment, secret or stderr. Unsupported
schema or stage, corrupt or oversized input, an observation older than ten
seconds, and partial or changed process evidence become typed unavailable state
with an inspection prerequisite. GET and browser polling do not write the journal
or status, start an observer, inspect Git or a forge, call a provider, repair or
install software, or create authority.

`REQ-WARROOM-UPGRADE-003`: A candidate process slot remains absent until live
evidence binds the journal request, candidate digest, sequence/writer generation,
launcher incarnation and exec challenge, boot identity, launcher and worker
PID/start identities, and protocol/capability generations. Successful activation
publishes that observer-backed tuple only after the exact generation is admitted;
the live launcher renews it with another independent pair inspection about every
three seconds without advancing the transition or admission gate. Health
independently joins it to the current journal, status processes and
process-local gate. Missing, stale, partial or changed evidence remains typed
unavailable, stale or mismatched, and a saved verified stage never substitutes
for fresh pair evidence. While an active transition lacks that join, preliminary
process slots, admission snapshot and compatible runtime-identity projection
retain supported transport/work-admission facts but fail closed on host-observed
and deployment-verified claims. Serving health remains HTTP 200 and degraded launcher health
HTTP 503 with all transport, host, deployment and admission flags false. Browser
presentation retains bounded known stage, outage and remaining-start facts beside
an unavailable-evidence warning without promoting pair verification. Browser
polling uses a ten-second request deadline and three-second
visible cadence, rejects older response tokens, expires local success after ten
seconds even while a newer request remains in flight, and invalidates it while
hidden. Failure and visibility restoration show unavailable until a newer poll
succeeds.

`DEC-WARROOM-UPGRADE-001`: [`supervisor_health_http_payload`](../workspace/supervisor_readiness.py)
allowlists the expendable supervisor status and joins the receipt-free
[`read_supervisor_transition_projection`](../workspace/supervisor_transition.py).
[`handle_get_health`](health_routes.py) adds the process-local admission-gate
snapshot when the worker serves the request. The
[`degraded responder`](../workspace/degraded_responder.py) calls the same
projection with work admission unavailable. [`supervisorBannerText`](static/war_room.js)
renders active, refused and unavailable upgrade states via
`textContent`. [`pollSupervisorHealth`](static/war_room.js) owns the deadline,
freshness and response ordering. Neither function initiates an upgrade action.

**DEC-WARROOM-UPGRADE-002**. A serving local worker with `no_transition`,
ready automation, observed host, ready transport and admitted work puts the
deployment verification detail in **Health audit**. It suppresses the optional
`prepare_candidate` instruction. A prerequisite, degraded reason, recovery
failure, next action, error or trunk lock keeps the banner visible. A missing
expected transition remains a distinct warning. No admission gate, process
evidence or supervisor health API value changes. [Browser cases](../../tests/war_room/war_room_refresh_races.mjs)
cover the healthy response, blocked work, stale observations and missing evidence.

```mermaid
sequenceDiagram
    participant J as Bounded transition journal
    participant S as Supervisor status
    participant H as Shared health projection
    participant G as Admission gate
    participant B as Text-only banner
    J-->>H: Receipt-free stage, candidate and budget
    S-->>H: Fresh observer-backed launcher/worker generation tuple
    alt Worker serves GET
        G-->>H: Ready, observed, verified and admitted flags
    else Launcher serves degraded GET
        H->>H: Transport, observation, verification and admission unavailable
    end
    alt Schema, stage, freshness or exact pair evidence invalid
        H-->>B: Typed unavailable and safe inspection step
    else Current bounded evidence
        H-->>B: Transition, compatibility, outage and next step
    end
    Note over H,B: Read-only; no Git, forge, provider, repair, install or authority write
```

The War Room HTTP component owns the route and shared payload call. The Dashboard
component owns the poll and text-only banner consumer. The workspace transition
journal remains the sole lifecycle authority, and Watchdog consumes health but
does not gain transition-write authority. Root and package boundaries are
unchanged: the loopback War Room remains inside the supervised worker, while the
launcher can answer the same health contract during worker outage.

Verification locations: [health projection tests](../../tests/workspace/test_supervisor_readiness_projection.py)
cover bounded private/stale/corrupt evidence; [transition tests](../../tests/workspace/test_supervisor_transition.py)
cover receipt-free candidate and budget fields; [HTTP tests](../../tests/war_room/test_http_read.py)
cover the serving contract; [degraded process tests](../../tests/workspace/test_feat_018_003_backoff_degraded_integration.py)
cover the launcher response; and [UI tests](../../tests/war_room/test_ui_render.py)
cover polling and text-only transition/readiness presentation.

## Health-audit HTTP consumer

`REQ-WARROOM-AUDIT-002`: `GET /api/health/audit` exposes verified current incidents,
producer-published aggregate coverage, freshness, and bounded receipt/failure
metadata. `GET /api/health/audit/coverage` and `/api/health/audit/history` serve
epoch-pinned pages with a default of 50 and maximum of 100 rows. Exact work ID,
owner, status, and UTC occurrence-time filters preserve unknown and unverifiable
evidence as nonmatches. Malformed query input is a 400; a changed epoch or cursor
filter mismatch gives a bounded restart response. Each response names the epoch,
continuation, and completeness, stays within 256 KiB serialized bytes, and
preserves stable source references instead of reading large raw details. An empty
verified-current page with incomplete coverage does not claim health.
Parent lifecycle rows also carry the bounded typed Task, Feature/Epic, recovery
generation, blocked owner/operation, original validation, prior/required review,
request/acknowledgement/execution, freshness and verified outcome published by
Watchdog. A resolved generation leaves current only after a fresh authoritative
postcheck and remains in history across restart. Missing or malformed detail is
pending or truncated, never inferred as health.

`DEC-WARROOM-AUDIT-002`: GET routes use the
[bounded projection reader](#bounded-health-audit-projection-reads)
at the resolved product repository root. They do not inspect recovery ledgers,
canonical board/worktrees, Git, providers, or schedule audit/recovery work.
`POST /api/health/audit` remains the local manual admission route.
Repository identity, freshness and read-budget failures are visible as pending or
unknown status. The shared boundary is owned by
[the package design](../DESIGN.md#health-audit-read-boundary).

Verification locations: [route tests](../../tests/war_room/test_health_audit_routes.py)
and [reader tests](../../tests/war_room/test_audit_projection_reader.py) cover filtered pagination,
epoch/filter restart, stale and corrupt evidence, and strict source/response
budgets. The [integrated fixture](../../tests/war_room/test_audit_integrated_experience.py) follows real
producer output through the loopback routes across a new epoch and split
product/tracking roots, while the [browser race harness](../../tests/war_room/war_room_refresh_races.mjs) verifies
single-flight, read-only browser refreshes. The [GET benchmark](../../tests/war_room/benchmark_audit_get.py)
records warm loopback GET p95 and actual source/response bytes for a representative
10,000-attempt fixture. Local smoke evidence is not post-deployment acceptance.

## Feature activation explanations and new-work attention

`REQ-WARROOM-READINESS-001`: Activation explanations preserve `approved` and
`blockers` consumers. The board exposes a versioned summary, reasons, satisfied
prerequisites, owners, existing actions, observation freshness and actual dispatch
attempt evidence when available. A fresh human-action blocker takes precedence,
followed by unknown required evidence, known work/system waits, and evaluated
readiness awaiting dispatch. Passing gates never claims execution; historical
refusals remain separate from a newer evaluation. The browser renders these
projections without implementing eligibility rules.

Each Feature readiness object also exposes `approval.result`, `approval.state`,
`approval.eligibility`, `approval.eligible`, `approval.explanation`, and
`approval.affected_work_ids`. This approval-only projection is independent of
the compatible execution `blockers`: a current receipt remains `approved` while
ordinary predecessor, sibling, required integration, review, provider,
software, parent, or dispatch-base facts keep execution waiting. Missing or
stale receipt evidence never projects an approved state. Board GETs use the
request-scoped board and cached provider facts and do not write receipts,
dispatch work, or refresh external authority.

This presentation consumes
[`REQ-CASCADE-APPROVAL-001`](../DESIGN.md#feature-approval-authority). The board
action first reads and displays the Feature's revision-pinned review context,
then sends the Feature ID and those exact displayed context bytes to
`POST /api/approve_feature`. The response separates `approval_result`,
`approval_state`, `approval_explanation`, and `affected_work_ids` from
`execution_state` and `dispatch_pending`. The browser holds only a per-Feature
observation token, displayed context, in-flight request, and latest typed or
transport-uncertain outcome. That transient state neither grants approval nor
survives a browser or service restart. Durable state is the owning document's
`approved_at` plus the matching receipt in the tracking repository; after a
restart, only a current receipt-backed GET can reconstruct approved presentation.
An explicit refusal remains visible until newer canonical evidence or an
operator retry supersedes it. A timeout or disconnect remains unconfirmed until
a canonical GET establishes a current receipt or a safe unapproved retry state;
the client never converts transport uncertainty into success or an automatic
second POST.

`DEC-WARROOM-READINESS-001`: Board responses reuse request-scoped facts. Missing
cached evidence remains unknown; polling does not discover providers, perform
expensive per-feature Git probes, dispatch, or mutate lifecycle state. Action
boundaries re-evaluate their gates. This preserves truthful explanations without
turning browser refreshes into execution or repeated discovery. The API/client
split keeps the action state ephemeral and receipt ownership server-side: the
client may suppress duplicate gestures and order observations, while only the
approval service may write authorization and only canonical reconciliation may
report admission. Refusal and unconfirmed transport are therefore explicit
fail-closed gates, not alternate authorization paths.

`REQ-WARROOM-ATTENTION-001`: New-feature markers and collapsed-epic counts remain
separate from lifecycle and activation summaries. Viewing or rendering a feature
never acknowledges it. The board offers **Dismiss New badge** on the loopback page. This workspace-shared acknowledgement records actor/time, and does not approve, dispatch, edit plans or
clear blockers. Keyboard navigation, contrast and screen-reader labels support
both markers and actions.

`DEC-WARROOM-ATTENTION-001`: The UI consumes the canonical tracking-workspace
attention ledger through `feature_attention_routes.py`. A monotonic revision
prevents an older poll response from undoing an acknowledgement. Unavailable or
corrupt state remains visibly unavailable and disables acknowledgement; it never
silently resets the baseline. Ledger persistence belongs to
[`feature_attention.py`](../feature_attention.py), which shares state across
managed worktrees and split repositories using atomic writes and locking.
Completed, cancelled and retired children leave pending-attention aggregates
without deleting provenance; replay and plan edits do not recreate acknowledged
newness.

Verification: [readiness evidence](../../tests/war_room/test_feature_readiness_evidence.py),
[board readiness](../../tests/war_room/test_board_feature_readiness.py), and
[attention API/browser scenarios](../../tests/war_room/test_feature_attention_api.py)
cover missing/stale evidence, explicit acknowledgement, concurrent revisions,
refresh persistence and storage failure.

## Architecture review boundary

The War Room presents revision-pinned architecture resources and review state.
Snapshot view limits are maxima. [snapshot_projection](architecture_routes.py)
reduces a view page when its shared target/navigation metadata and requested
views exceed the 256 KiB response cap. Each page carries the targets represented
by its views plus any unrepresented semantic inventory on the first page; the
browser merges targets by semantic ID while following the strictly advancing
view continuation. This keeps large native Code inventories navigable without
repeating every target on every page. If one view and its targets cannot fit,
the route returns HTTP 413; it never raises the cap or returns a nonadvancing
empty page. [HTTP coverage](../../tests/war_room/test_architecture_http.py)
exercises lossless view and target continuation and the minimum-page refusal.
Publication, artifact ownership, destination, generation, ancestry and byte-digest
validation belong to the [workspace design](../workspace/DESIGN.md), specifically
[REQ-WORKSPACE-001](../workspace/DESIGN.md),
[REQ-WORKSPACE-002](../workspace/DESIGN.md) and
[DEC-WORKSPACE-001](../workspace/DESIGN.md). Registered owning
lineage determines each artifact's current revision; tracking and product
revisions remain distinct in split repositories. The UI does not grant permission
to publish or accept a stale review. Supported retries retain failure history and
exact proposal evidence.

The repository-owned [C4 model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
is authoritative; its [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
represent the War Room, supervisor and repository boundaries. Readiness,
attention and audit presentation stay within these components.
[Architecture HTTP tests](../../tests/war_room/test_architecture_http.py) and
[tab UI tests](../../tests/war_room/test_architecture_tab_ui.py) verify the local
consumer boundary; [publication tests](../../tests/workspace/test_architecture_publication.py)
verify owner-lineage and exact-revision enforcement.

## Integrated C4 exploration and source inspection

- `REQ-WARROOM-C4-001`: Operators can navigate system context → containers →
  components → authored Code views through verified semantic targets. Both branch
  browsing and comparison review start at system context when one is available;
  explicit view selections and deep links take precedence. Landscape is an
  optional overview in the view selector, not a parent level: Level up stops at
  context and never returns a landscape. If context is absent, choose an available
  non-landscape view, falling back to landscape for landscape-only models. Explore
  opens the broadest available next-level view directly; the view selector retains
  focused alternatives. In comparison review, Explore requires a
  unique same-level destination whose target set contains all alternatives
  when there are multiple choices; otherwise a named chooser is scrolled into view and focused, with Escape to dismiss.
  Referencing an element in another view does not imply that the view expands
  it. Comparison Level up prefers the verified originating parent from navigation
  history, then the broadest nearest parent when there is no origin;
  browser history and deep links restore snapshot, view, level and selection.
- `REQ-WARROOM-C4-002`: Selecting a code element exposes its declaration kind,
  source path and symbol, and an authorized source resource at the snapshot's
  code revision. Comparison details use the declaration kind from each side's
  semantic model.
  Source previews render plain text, never Markdown or executable HTML. Advancing
  HEAD cannot change the bytes of an existing source URL. Invalid opaque resource
  IDs fail rather than accepting caller-supplied paths.
- `REQ-WARROOM-C4-003`: Repeated navigation reuses immutable SVG responses and
  the bounded browser SVG cache. Selecting an element preserves the existing SVG
  and zoom in the branch browser. Comparison rebuilds preserve
  zoom and pan for each unchanged pinned combined diagram across background refresh,
  selection, discussion updates and consecutive renders before SVG loading
  completes. Fit explicitly resets that diagram; a new diagram identity starts
  fitted. Destroyed viewers cannot install late responses. Implementation
  designs are discoverable from the pinned ownership mapping, with Mermaid
  rendering for supplementary behavior diagrams.

`DEC-WARROOM-C4-001`: Native Structurizr custom views with validated component
scope appear as `codeViews` in the API and Code in the selector. Code nodes remain
verified SVG hit targets, not a separate documentation-only navigation system.
Requirements links and ownership context remain distinct; a source link does not
assert requirement coverage. Snapshot discovery/refresh is explicit, and diagrams
exclude uncommitted changes.

[architecture_routes.py](architecture_routes.py) projects authorized snapshots,
view scopes, design resources and pinned code resources. A code resource binds
the declared symbol as well as the pinned path; on-demand reading refuses a
missing file or declaration. Validation uses the fetched pinned bytes without
additional Git probes during view navigation.
[architecture_tab.js](static/architecture_tab.js) coordinates navigation and
previews; [plan_viewer.js](static/plan_viewer.js) owns shared SVG interaction.
Rendering and identity guarantees belong to
[the workspace design](../workspace/DESIGN.md#c4-code-model-and-rendering-contract).

Verification: [HTTP tests](../../tests/war_room/test_architecture_http.py),
[tab tests](../../tests/war_room/test_architecture_tab_ui.py), and
[comparison navigation](../../tests/war_room/paired_c4_review_cases.mjs).
The authored team views are in the repository
[view inventory](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).


`DEC-WARROOM-C4-002`: The comparison saves its viewer's viewBox before replacing
its DOM and destroys the discarded viewer. The restoration key includes side,
view key/level, repository, revision and SVG reference. At most 32 saved entries
are retained for the review instance; a pending viewer with no viewBox does not
overwrite saved coordinates. The default 15-second background refresh must not
reset the viewport to Fit. Viewport state is local presentation state, not review
evidence.

## Committed planning comparisons and project previews

- `REQ-WARROOM-COMPARE-001`: Plan and DESIGN.md comparisons cover the registered
  planning branch base through its latest committed HEAD, including multiple
  commits. Undispatched work uses its nearest registered planning ancestor.
  Ownership cycles, checkout/branch mismatches, unavailable revisions and an
  uncommitted proposed plan produce an unavailable result. The plan comparison
  excludes frontmatter; design comparison includes every changed DESIGN.md,
  including additions and removals, with nearby unchanged lines for context.
- `REQ-WARROOM-COMPARE-002`: The Work tab (labeled Epic / feature / task)
  initially shows the plan alone. When an
  original brief exists, the operator can reveal its comparison and revision
  labels. The DESIGN.md changes tab lists each path and status, including
  unchanged owners. Selecting a changed file shows one unified Git diff with
  old and new line numbers, removals, additions and three lines of context.
  Previous and next controls move between hunks and show the current position.
  Narrow screens stack the tree above the diff and wrap long lines.
  Comparisons include integrated task/feature commits regardless of author,
  but exclude uncommitted edits and work not yet integrated into the owner branch.
  C4 uses the full review width, while contextual documentation belongs in the Design tab.
- `REQ-WARROOM-COMPARE-003`: Opening C4 requests the current project integration
  revision versus the expected project after applying the selected committed
  proposal. Work already integrated into the project must remain in the preview.
  Merge conflicts are visible failures. Preview generation does not move real
  refs or alter the operator checkout/index, publish a review, grant approval,
  or promote accepted lineage. Tasks can preview without separate architecture
  approval. Split architecture repositories require a published review.
- `REQ-WARROOM-COMPARE-004`: Polling retains the authorized snapshot pair and
  reports when the project or proposal advances. Explicit C4 refresh requests
  a new integrated/projected snapshot pair. Design refresh independently renews
  its planning-base/proposal Git pair; neither comparison replaces the other
  tab's identity. Once project preview is requested, late
  publication responses or failures cannot replace it with publication data or
  an empty accepted baseline. Transient preview failures retry via the project
  loader. A merge conflict lists the affected paths and pauses polling until
  the operator retries. Uncommitted source changes are excluded.
- `REQ-WARROOM-COMPARE-005`: One diagram contains the union of both revisions:
  removals are red, additions green, semantic edits amber, and unchanged targets
  remain as context. Reviewed renames remain one changed target. A rewired
  relationship shows its old connection in red and new connection in green.
  Selection/focus remains visible without hiding change color; relationships use
  native SVG strokes. Dashed amber signals changes in deeper verified views
  without reclassifying an unchanged parent as edited.

`DEC-WARROOM-COMPARE-001`: [plan_comparison.py](plan_comparison.py) resolves Git
inputs on the server. Document comparisons use the registered branch base;
project diagrams use the latest project target HEAD when the preview is created.
These baselines answer different review questions. A private temporary index and
worktree perform a three-way merge; a deterministic commit object pins divergent
projections without moving a branch. Ancestor cases reuse the appropriate commit.

`DEC-WARROOM-PLAN-READ-002` — Separate inventory from selected document content so opening a plan
and expanding the tree require zero design text reads or line comparisons.
[comparison_context](plan_comparison.py) resolves the registered owner.
Inventory must bind both committed revisions and mapped documentation roots to
the work ID. Batched, NUL-delimited Git metadata gives each side's path, mode
and object identity. Compare the union, including unchanged descendants.
A move retains both paths (or appears as removal and addition). Presence and
mode distinguish an empty file, a missing side and a type change. Only regular
document blobs qualify for Markdown rendering. Refuse unsupported sides locally.
Git paths are data, including tabs, newlines, spaces and Unicode.

```mermaid
sequenceDiagram
    participant UI as Design tab
    participant API as Comparison service
    participant Git as Authorized repository
    UI->>API: Open tree for displayed work
    API->>Git: Resolve pins and read tree metadata
    API-->>UI: Pair identity and path statuses
    UI->>API: Select a member of this inventory
    API->>Git: Read present sides of this one document within limits
    API-->>UI: Bounded unified Git patch or file-specific failure
    UI->>UI: Check work, document SHA, pair, entry and generation
    alt File unavailable
        UI->>API: Retry same pair and entry
    else Explicit refresh
        UI->>UI: Retire brief and Design reads, clear both displays and release the shared pair
        UI->>API: Request inventory without pair token
    end
```

[mountReviewTabs](static/plan_viewer.js) delegates Design to
[mountDesignBrowser](static/plan_viewer.js) in `cascade-dashboard-code`.
Its [renderInventory](static/plan_viewer.js) closure in `cascade-diagram-review-code`
owns selection. Each request advances a local generation so late successes and
errors lose their destination. Tab changes retain the mounted comparison. Every new selection, including a return to a file, goes to the server for
authorization and tip detection. Refresh clears the selection.
[mountPlanResources](static/plan_viewer.js) shares the first successful owner and
code revision pair across brief and inventory in either order. Ordinary reads reject a different pair even when documentation lives in a
separate repository. Explicit Design refresh resets both generations and
restores the live plan article with its comments. The first successful read
then pins the shared pair again.
Published C4 reviews mount lazy requirements and decisions in a sibling region
so context updates preserve the tree, selection and displayed diff.
A newer tip prompts explicit refresh. Retry sends the issued pair, while
reopening the page starts discovery with the displayed document SHA.
The selected-file read must recheck authorization and membership before cache
reuse. Key reusable results by repository, mapping, immutable pair and selected
side paths. Git document reads have a ten-second timeout and a 2 MiB output limit. Keep the 2 MiB design text budget local to the selected file and bound line-diff work and serialized output. Projection Git operations have 30-second timeouts.
[compare_document](plan_comparison.py) compares brief and legacy document bodies.
The Design tab requests `format=unified` on the selected comparison.
[_git_diff](plan_comparison.py) compares the pinned blobs using bounded Git
diff and returns only the hunks, without temporary paths or duplicate source
bodies. Existing clients that omit the format receive both sources and one-based
line changes. The cache key includes the response format.
The combined input limit is 2 MiB and the line budget is 100,000 LF characters.
[_selected_text](plan_comparison.py) retains eight successful comparisons in a
process-local LRU. Each request rebuilds membership before looking there.
[renderDesignDiff and appendChangeNavigation](static/plan_viewer.js) render
the patch as text and move focus between hunks. Plan comparisons keep their
existing rendered Markdown layout. A failed or oversized file leaves the tree
usable. On restart reconstruct a missing inventory from the same pins. If the
pins cannot be resolved, offer explicit refresh. A newer HEAD alone cannot
replace an open comparison.

`REQ-WARROOM-COMPARE-006`: Inventory identity includes the work, registered
owner, repository and documentation mapping identities, and both immutable
revisions. Each entry records side presence, path, mode and object ID separately
from its presentation status. A missing side is not an empty document. Exact
object moves can be paired using metadata; ambiguous or edited moves remain
explicit removal/addition pairs without similarity reads. Authorization and
inventory membership precede selected-content cache access, including after
restart. A cache miss reconstructs the same pair rather than selecting HEAD.
Cached comparisons are disposable bounded process state, not approval evidence.
Unavailable pins require explicit refresh; file limits and unsupported modes
produce local failures and do not disable other entries or review threads.

For split repositories, [the inventory reader](plan_comparison.py) compares the
working ownership index with committed bytes within 2 MiB and parses UTF-8 text without stripping a byte order mark before applying Workspace's
[validate_design_index](../workspace/architecture.py) to every ownership row.
Both endpoints require unique code-to-documentation pairs from
[_recorded_candidates](../workspace/architecture_browsing.py). Each review or
receipt store has an 8 MiB acquisition limit. Runtime files take precedence.
Legacy files require matching HEAD, stage-zero index and working bytes plus clean Git status to detect executable mode changes. Each Git
read has a ten-second deadline. Invalid mappings, oversized evidence and missing
or ambiguous pairs yield `unavailable` before selected-cache access.

[WarRoomRequestHandler._handle_design_resource](server.py) dispatches two GET
resources under `/api/plan/<work_id>/`. Both require one `document_sha` from
content. `design-inventory` accepts an optional retained `comparison_id`.
Omitting it explicitly requests the registered tip. `design-comparison`
requires both `comparison_id` and `entry_id`. Extra, repeated or malformed
parameters return 400, missing work returns 404 and a revision conflict returns
409 with `state=stale`, `work_id` and the live `document_sha`.

[design_inventory and design_comparison](plan_comparison.py) return HTTP 200
with `work_id`, `document_sha`, `state` and `message`. A resolved pair includes
`owner_work_id`, opaque `repository_id`, `mapping_id`, `comparison_id`,
`current_revision`, `proposed_revision`, `current_documentation_revision`,
`proposed_documentation_revision` and `newer_revision_available`.
[_authorized_inventory](plan_comparison.py) validates the registered branch,
base and retained proposal ancestry. For unregistered work, ownership follows
the committed parent at each brief's last-touch revision. The server signs the
registered tip and pair identity with HMAC-SHA256 using a private 32-byte key
in the owner's common Git directory. Retained requests must verify that signature
before tree discovery or cache access. Restart reuses the key. Key loss or an
unissued intermediate revision yields `unavailable` and requires explicit refresh.
[_documentation_pair](plan_comparison.py)
uses the same Git history for a shared repository. A distinct tracking repository
requires a unique recorded documentation commit per code endpoint from
[Workspace evidence](../workspace/architecture_browsing.py). Tracking tree reads
are scoped to `design/<target-key>/`. The working and HEAD mapping must match
byte for byte and each read stops at 2 MiB. Unavailable or oversized mapping
evidence fails the resource with `unavailable`. A changed mapping, missing pin or unknown
entry yields `unavailable`. A retry sends the original pair until explicit refresh.

Tree reads stop at 2 MiB per revision and 4,096 design entries per side.
An inventory or selected payload above 2 MiB fails as a whole for that resource.
Each Git operation has a ten-second limit. Verification covers
[real Git selection and mapping](../../tests/war_room/test_plan_comparison.py)
and [HTTP revision fencing](../../tests/war_room/test_http_read.py).

Ready inventory `entries` contain `entry_id`, `path`, `status` (added, removed,
moved, changed or unchanged), `selectable`, `message` and `current` and `proposed`
descriptors with `present`, `path`, `mode` and `object_id`. A selection carries
the entry fields with descriptors named `current_side` and `proposed_side`.
In `ready`, `current` and `proposed` are text, `changed` compares text and
`removed_lines` and `added_lines` refer to original source positions.
`unsupported`, `oversized` and `failed` scope refusal to that entry. Treat
empty strings as content only for present sides of a ready result.

The native `cascade-diagram-review-code` view links the committed-pair resolver,
document coordinator, line comparison and browser rendering boundaries in the
[model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl).
Its parent is `cascade-war-room-components`; the HTTP entry boundary is shown
in `cascade-war-room-http-code`. The
[source contract](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json)
owns source metadata; these diagrams do not define separate processes.

`DEC-WARROOM-COMPARE-002`: `POST /api/architecture/plan-preview` accepts a work ID
and optionally the current/proposed opaque snapshot IDs. Server-resolved context,
shared projection evidence and ancestor checks bind the pair to its project and
proposal. It delegates rendering to the bounded snapshot scheduler. Draft payloads
have no approval context or reviewed tuple. Staged publications in
[review-units.json](../../architecture/review-units.json) retain their original
accepted baselines and pinned references; the project comparison does not
rewrite publication evidence or establish acceptance of working-tree edits. The
internal comparison consumes the complete validated snapshot (up to 100 views
and 5,000 target memberships per side), not the first transport-sized metadata
page. Over-limit comparisons refuse explicitly. When the project or proposal
advances, the operator can compare the latest revisions without changing the
review publication or silently moving the previously pinned snapshot pair.

POST `/api/architecture/plan-preview` accepts `work_id` and a `resource` of
`inventory` or `view`. Omitting the selector requests the complete compatibility
payload. The pair is `snapshot_ids` with `current` and `proposed` identifiers.
Selection uses `view_key` and `level`. Both resources accept `retry: true`
with a pinned pair to retry failed snapshot operations. A full queue returns
`render_unavailable` with the pair. Explicit retry requests bounded admission
on those pins, preserving both IDs even across restart. Selection also retries a failed combined layout under
its existing scheduler identity. Poll with the same pair after admission. Inventory
returns the authorized pair, project revisions, bounded view keys/levels,
side presence and semantic states; it contains no target arrays or SVG bytes.
A selected-view read requires that pair and an inventory member's key and level.
It rechecks ownership and membership before resolving cached target details or
one combined overlay. Invalid selection is a local error. The inventory remains
usable while a selected layout is pending, failed or interrupted.

[WarRoomRequestHandler._handle_plan_preview](server.py) validates this resource
boundary; [draft_diagrams](plan_comparison.py) owns projection identity and
semantic discovery. [mountReviewTabs](static/plan_viewer.js) pins the inventory to the work and
snapshot pair. Direct C4 entry reads inventory independently of published
review pages. An explicit split-repository refusal permits a labelled published
review for features and epics. The plan URL records the key, level and both
snapshot IDs for reload. The server reauthorizes the pair before navigation
resolves the key against inventory. [_snapshot_projection](architecture_routes.py) matches each view scope to the nearest shallower
views containing that semantic ID on each side. Inventory merges these references
by key and level, retaining ties and current-only parents. Level up matches them against
inventory and can also use verified drill choices from loaded views.
Change cues propagate up verified parent links before selection. For each side,
inventory assigns equal semantic IDs equal local ordinals across views within
the membership limit. Explore compares these sets on the selected side to
identify a unique covering view before fetching details. Ties retain the chooser. Before and
After use each target’s own pinned resource URL when available.
[createC4Selection](static/plan_viewer.js) loads the selected key
and level, polls pending layouts and retains verified details for that pair.
Changing selection or leaving C4 cancels the active read and timer. A retry
uses the same pins. Comparing latest revisions replaces the inventory and
invalidates details when the pair changes. A slow old selection cannot replace
a new canvas. Navigation metadata is bounded and contains no unselected target
details. Work content, comments and readiness keep their independent lifetimes.

`DEC-WARROOM-COMPARE-003`: Semantic target classification is shared across both
sides, with previous IDs inheriting reviewed rename state. Descendant-change
markers are derived for navigation without mutating the review payload. Viewer
installation removes exported inline pixel dimensions so the container controls
SVG sizing while the viewBox controls zoom, pan and Fit. The plan retains a
single combined diagram for each view. While the derived layout is pending or
unavailable, show its separate render status instead of switching to a
side-by-side current/proposed layout or publishing a partial combined artifact.
The semantic change summary and complete changed-view navigation remain available.

Verification: [comparison tests](../../tests/war_room/test_plan_comparison.py)
cover ownership, multi-commit document context, design inventory, project integration,
conflicts and pinned polling; [design browser scenarios](../../tests/war_room/test_design_tree_browser.py)
cover module selection, unified context, additions/removals, change navigation
and narrow screens; [comparison review scenarios](../../tests/war_room/paired_c4_review_cases.mjs)
cover navigation, descendant markers and zoom/pan restoration, including explicit
Fit and revision changes. [Chromium scenarios](../../tests/war_room/test_project_c4_colors.py)
cover semantic colors, responsive SVG sizing, drill/parent choices and publication
versus project-preview races. These fixtures do not claim live deployment acceptance.


## Single-diagram architecture differences

`REQ-WARROOM-C4-004`: The comparison uses one canvas with Zoom in, Zoom out and
Fit. It has no linked-view preference or alternate two-pane mode. All targets in
either revision's selected view remain inspectable, including removed views.
Clicking an expandable element (or pressing Enter/Space) opens its verified deeper
view, using the destination chooser when ambiguous. Clicking a leaf or relationship
selects it and exposes before/after semantic attributes, identity, parent, relationship
endpoints and available source metadata; absence is explicit. The Semantic targets
list allows inspection of expandable elements without navigation. Explore selected
element also opens verified deeper views from the inspection panel.
Removed targets navigate using current evidence, and surviving/new targets use
proposed evidence. An unavailable combined render shows pending/failure status,
never a proposed-only diagram that would hide removals.

`DEC-WARROOM-C4-003`: [initPairedC4Review](static/plan_viewer.js) retains its API
name and underlying two-revision navigation/review evidence, but creates only one
[createSemanticC4Viewer](static/plan_viewer.js). The display graph is a derived
comparison artifact, not either revision's actual architecture. It uses a fresh
layout of the union, with C4 element types as labels. Parent/containment changes
are inspected in before/after details rather than presenting conflicting parent
hierarchies as one real hierarchy. This avoids maintaining viewport alignment
between independently laid-out revisions. Rendering belongs to
[the workspace comparison contract](../workspace/DESIGN.md#derived-comparison-rendering).

The authoritative [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
expose `cascade-war-room-components`, `cascade-diagram-review-code` and
`cascade-comparison-render-code`. The diagram-review component coordinates the
browser and project-preview endpoint; Workspace owns derived graph construction
and bounded rendering. These responsibilities remain inside the existing runtime
and repository boundaries.

```mermaid
sequenceDiagram
    participant UI as Comparison page
    participant API as Project preview
    participant Union as Combined graph builder
    participant Scheduler as Render scheduler
    UI->>API: Open C4 or resume authorized snapshot pair
    API-->>UI: Pending, conflict, or compact semantic view inventory
    UI->>API: Select view key at this pair
    API->>Union: Resolve selected target details and layout identity
    Union->>Scheduler: Reuse or admit bounded batch
    alt Render pending or interrupted
        API-->>UI: Scoped status and same-pair retry
    else Verified artifact ready
        Scheduler-->>Union: Verified layout
        API-->>UI: Selected overlay and before/after target metadata
        UI->>UI: Restore matching view, selection and viewport
    end
```

Verification: [combined browser flow](../../tests/war_room/test_single_c4_comparison.py)
uses a real bounded render to check the single canvas, removals/additions/edits,
selection details, revision-side routing, refresh preservation and Fit.
[Navigation scenarios](../../tests/war_room/test_project_c4_colors.py) cover drill
and parent selection in the combined canvas. [Viewport regression scenarios](../../tests/war_room/paired_c4_review_cases.mjs)
cover rapid rerenders and new pinned revisions.

The board is a larger bounded read than ordinary sidecar GETs: allow 45 seconds
server-side and 50 seconds in the browser, retaining single-flight polling as
specified in `DEC-WARROOM-REFRESH-003`. A cold scan under startup recovery can
exceed the generic ten-second read limit. On-demand dispatch-summary and
open-review reads allow 85 seconds server-side and 90 seconds in the browser.
Open-review recheck, repair and resume use the team action deadline of
90 seconds on the server and 120 seconds in the browser. The [route tests](../../tests/war_room/test_dispatch_routes.py)
exercise responses that outlast the generic request deadline.
Lifecycle admission continues to use its own fresh checks.

A missing architecture review exposes written-plan approval only when review policy permits it and current corrective sign-offs are present. Readiness checks show the missing prerequisite. The approval POST rechecks the current policy.

Draft C4 preview creation has a 60-second server deadline and a 65-second browser deadline to allow project integration and snapshot preparation before returning render state.

Team attachment and chat submission allow 90 seconds for the server to persist the action and synchronize transcripts. Compose uses the current room's displayed history as its reply baseline. After the POST succeeds, the browser refreshes history and polls for a team reply for up to 120 seconds.

Completed Feature discussions remain readable from their surviving owner when the Epic checkout retires. The retirement transaction transfers child transcripts through the room-move journal and preserves document comment histories.

The board and plan viewer use the same written-plan eligibility and pending-signature reason. An active corrective plan can return to approval after both roles sign its revised scope.

Planning chat retains the team’s request for missing dependency information. Historical checkpoint errors for an incomplete declaration display the Dependencies prerequisite on replay. Provider failures display bounded diagnostics.


## Local operator authority

[WarRoomRequestHandler.local_operator](server.py) supplies `local:operator` for dependency actions, repair and resume, answers and acknowledgements. The [review routes](review_routes.py) bind repair to the operator and the exact request. Recheck uses a work ID and current observation token. The [manual health audit](health_routes.py) accepts an empty body and delegates admission to the configured callback. Both observations confer no repair authority. [Operator answers](operator_requests.py) carry the server attribution and displayed generation to [Workspace](../workspace/DESIGN.md#operator-decision-delivery). Merge uses its own operation policy. The identifier describes the access boundary and carries no claim about an individual account.

**DEC-WARROOM-LOCAL-001**. Access through the loopback War Room, including its SSH-forwarded page, establishes local operator authority. The server attributes consent to the local operator. Each operator decision requires an explicit action on the displayed scope. A page load or a read-only check grants no consent. Agent tool permissions and external service credentials have their own owners.

[`serve` and `WarRoomHTTPServer`](server.py) check the bound address for standalone and launcher-owned listeners. [`WarRoomRequestHandler.do_POST`](server.py) defers kickoffs around `_do_post`. Before dispatch, a supplied Origin must match the local HTTP Host including the browser-facing port so SSH forwarding can use a different port. A closed work admission gate returns HTTP 503 before action dispatch. The selected route owns validation of the operation and its current scope. [`renderInto`](static/dependency_review_ui.js) submits the selected bindings and manifest revision. [`handle_installation_approval`](dependency_routes.py) delegates the comparison and journal append to [`approve_dependency_installations`](../epic/dependency_approvals.py), which holds the dependency-state lock across both. The [Epic controller](../epic/DESIGN.md#software-dependency-verification-and-bootstrap) owns setup, verification and reconciliation of interrupted attempts. The controller requests planning when verification is complete and readiness is current. HTTP returns the handoff outcome with the approval.

```mermaid
sequenceDiagram
    actor Operator
    participant Panel
    participant HTTP as War Room HTTP
    participant Epic as Epic dependency services
    participant Queue as Planning dispatcher
    Operator->>Panel: Approve selected installations
    Panel->>HTTP: Submit reviewed bindings and revision
    HTTP->>Epic: Compare scope under lock
    alt Scope changed
        Epic-->>HTTP: Stale selection
        HTTP-->>Panel: Refusal and current review state
    else Scope current
        Epic->>Epic: Reuse matching approvals and append missing selections
        HTTP->>Epic: Resume bounded verification
        opt Ready and graph handoff receipt absent
            Epic->>Queue: Request planning turn
            Queue->>Queue: Check receipt under graph lock and record successful handoff
        end
        Epic-->>HTTP: Current blockers or ready and submission outcome
        HTTP-->>Panel: Approvals and continuation outcome
    end
```

A queued request reports `planning_resumed=false`. Drain at admission returns `retry_required` with verification still ready. The shared Dependencies panel distinguishes saved consent and verified software from planning admission. When admission declines, the operator can retry planning from the board or plan, including after reopening. The current approval and verified setup survive the refusal. [renderInto](static/dependency_review_ui.js) stores selected IDs and bindings before posting, then records current approval references on confirmed refusal in browser local storage by Epic and manifest revision, with in-memory fallback. A ready projection requires matching current approvals for the selection. A missing reply leaves admission unknown and requires matching bindings. It replays the selected bindings through the approval route. Queue admission or submission clears the hint. Clearing browser storage loses the hint across reloads. If continuation fails after the append, the response identifies the saved approval and the verification failure. After a lost response, the panel reads the durable projection. On a resumed attempt the controller inspects the target before repeating setup. Follow the HTTP and dashboard components to `cascade-war-room-http-code` and `cascade-dashboard-code`, or the Epic team to `cascade-epic-code` and then Workspace to `cascade-workspace-code`, in the [C4 views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).

## Software dependency retry

`REQ-WARROOM-DEPENDENCY-001`: The dependency panel presents the canonical
software-check outcome separately from installation approval. A completed
verification response ends its request identity; a subsequent explicit retry
generates a new identity even at the same manifest revision. An ambiguous
transport failure retains the in-flight identity so redelivery can be
deduplicated rather than re-executing the same request.

`DEC-WARROOM-DEPENDENCY-001`: Keep request identity in memory and session
storage until a response is acknowledged. Retire it before rerendering the
returned projection, so a new click requests a fresh check rather than replaying
a completed result. The server still owns durable attempt deduplication and
the [Epic verification and mutation gates](../epic/DESIGN.md#software-dependency-verification-and-bootstrap).

[renderInto](static/dependency_review_ui.js) starts each projection with an empty
selection. The operator reviews the manifest revision and expanded bindings,
then selects entries for one POST. Pending approval locks the choices. A stale
projection resets selection and an uncertain acknowledgement triggers a
canonical read before another selection. Current approvals identify saved
consent independently of outstanding verification. Verified entries retain their
receipts. Only current receipts covering every submitted binding at the same
Epic and manifest revision resolve a lost acknowledgement as saved.

The informational package review is supplied by the Epic-owned
[projection contract](../epic/DESIGN.md#resolved-dependency-review-evidence).
[work_meta_to_dict and board_view_from_index](serialize.py) consume
[project_dependency_status](../epic/dependency_status.py) for active Epic
software status; the board snapshot used by Feature-room reads carries the
same additive object. The HTTP action response helpers
[_accepted and _refuse](dependency_routes.py) return the same status projection.
Neither read path acquires or resolves package evidence. Missing or stale
review does not suppress canonical approval, failed-check or declaration
diagnostics; package rows are never installation bindings.

[renderInto and requestId](static/dependency_review_ui.js) implement the
retry controls; [handle_ping_team](dependency_routes.py) consumes the request
identity and current approval references. [handle_installation_approval](dependency_routes.py)
persists independent approvals before attempting continuation. The
`cascade-dashboard-code` and `cascade-war-room-http-code` views link these
entry points, including the board serializer and distinct package and canonical
action rendering collaborators. Verification: [browser retry scenarios](../../tests/war_room/dependency_review_ui_cases.mjs)
and [dependency HTTP actions](../../tests/war_room/test_dependency_actions_api.py).

An active Epic card in [war_room.js](static/war_room.js) shows **Review
dependencies** when the shared `needsInstallationApproval` check finds an
outstanding prerequisite without current approval. The button opens Details
and focuses the existing `appendPanel` region even while View plan is disabled.
During approval, [buildRow](static/war_room.js) uses the shared panel’s
`appendPanel` to reattach the pending host for matching Epic, manifest and
bindings. Ready board redraws restore the in-page result for matching approval
references. `loadBoardView` numbers reads at dispatch. For matching bindings,
`appendPanel` uses the acknowledged projection until a read started after
acknowledgement can supersede it. Reload discards that result and uses the saved retry evidence.
Only **Approve selected installations** submits the selected bindings.
The [plan viewer](static/plan_viewer.js) calls `renderInto`. Both surfaces
use [the shared renderer](static/dependency_review_ui.js), where
`appendPackages` renders only the projected delta, including version changes,
attribution, licence and dataset facts, source, distribution hashes and security
evidence. Unknown and not-assessed metadata are distinct from evidenced none.
Metadata is text, not executable markup or a legal/security clearance.
`needsAction` separately checks canonical status, prerequisites and bootstrap
blockers. A confirmed empty or not-required delta without outstanding action
clears and hides the host. Incomplete, unavailable and stale evidence produces
a visible diagnostic; legacy projections without delta evidence do not imply
that unchanged packages are new.

`appendDependency` renders outstanding canonical prerequisites separately,
with the exact binding expanded for approval and raw verification output in
a closed native disclosure. Only those canonical rows populate selection;
the installation request retains its manifest revision and unchanged bindings.
`runAction` applies the response projection through `renderInto` and updates
the readiness collaborator. If the new projection suppresses the panel,
acknowledgement is delivered in a separate status node rather than reopening
an empty package panel. Refusals use the same rendering path; transport failure
without a projection preserves the current controls and request identity.

```mermaid
flowchart TD
  P[Canonical status and package delta] --> R[renderInto]
  R --> E{Confirmed empty and no action?}
  E -->|Yes| H[Clear and hide host]
  E -->|No| M[Package facts or review diagnostic]
  M --> A{Canonical action pending?}
  A -->|Yes| B[Exact bindings and verification details]
  B --> S[Existing approval or retry route]
  S -->|Response with projection| R
  S -->|Ambiguous failure| F[Retain controls and retry identity]
  H -->|Action response| K[Separate status acknowledgement]
```

## Stored observation and operator submission

`REQ-WARROOM-DECISION-001`: Epic and Feature cards and plan detail show the
same stored observations and operator decision identities for the accountable
owner and affected Epic or Feature work. [work_delivery_views](team_checks.py)
reads one atomic ledger snapshot of up to 8 MiB for board or detail metadata.
[operator_request_summaries](operator_requests.py) exposes up to 20 current or
saved request links per work item. The [team card](static/open_reviews_pane.js)
also consumes those links within the existing bounded
[team_delivery_views](team_checks.py) response. The displayed progress age is
the age at observation. Reading and refreshing these surfaces use stored evidence.

`DEC-WARROOM-DECISION-001`: Use the owner plan URL with the exact action and
request IDs so the keyboard-accessible **Review and respond** link survives
reload and opens the same decision after the owner goes idle. The
[exact GET](operator_requests.py) reads the Workspace decision projection
for one owner, action and request. The [detail client](static/operator_decision_ui.js)
renders the objective, accountable owner, affected IDs, evidence reference,
decision, choices and consequences, and optional recommendation as text.
The evidence reference is an opaque identity. The browser shows the save, queue acknowledgement or wait, owner execution and
independent verification as separate facts. [operator_request_verification](team_checks.py)
joins the queued decision to the Watchdog projection by original action ID and
repair generation and checks the request against the action’s generation index. The original observation must still support the restoration
projection, including any exact planning receipt that explains a transition to
human approval. Missing or stale verification evidence remains explicit. The
raw answer and principal stay in the ledger.

The [answer POST](operator_requests.py) attributes each answer to the local operator and delegates the displayed action, request, generation,
evidence reference and choice or bounded text to
[Workspace](../workspace/DESIGN.md#operator-decision-delivery). Workspace owns the save, owner admission
and stable queue identity. A stale binding or conflicting answer produces a
typed refusal. After a lost response the client reads the exact row and can
show the durable save or accept an explicit identical retry. Watchdog owns the
independent check restoration and the approval service owns explicit plan approval.

Checkout conflicts reuse **User input needed** and **Review and respond**.
The exact request shows the Epic owner, affected work, delivery objective,
target commit, bounded path and change-layer metadata, local recovery location
and the effects of each choice. The [checkout evidence renderer](static/operator_decision_ui.js)
uses text nodes. The HTTP response carries the capture and rehearsal identities
and omits private file bytes, local-only path names and the authenticated
principal. GET reads stored evidence and leaves Git, the owner queue and
publication untouched.

For checkout requests, [operator_request_verification](team_checks.py) reads
the outcome retained on the exact decision. The detail shows local application,
historical preflight results and Boss verification independently. New Epic
PRs proceed without local checkout decisions. Boss verification records the
accepted-review gate readback after exact-merge CI, physical history and local
trunk convergence. An older decision shows its recorded outcome. The
[Workspace checkout handoff](../workspace/DESIGN.md#checkout-generation-handoff)
owns freshness and recovery. The [real-Git HTTP journey](../../tests/workspace/test_operator_checkout_application.py)
exercises the local operator answer, lost queue acknowledgement and stale target
without a browser-triggered write on GET.

[handle_post_review_recheck](review_routes.py) admits an observation
request. [recheck_team_delivery](team_checks.py) compares the stored token
under the lifecycle lock and asks Watchdog to reconcile with admission disabled.
A stale token returns `team_observation_changed_refresh`. The recheck contract
carries only the owner ID and observation token.

```mermaid
sequenceDiagram
    participant UI as Board and plan detail
    participant HTTP as War Room HTTP
    participant Workspace
    participant Ledger as Action ledger and owner queue
    participant Watchdog
    UI->>HTTP: Read board and open exact decision
    HTTP->>Workspace: Read owner, action and request
    Workspace-->>UI: Stored decision and outcome
    UI->>HTTP: Explicit local operator answer and displayed binding
    HTTP->>Workspace: Validate and save
    alt Stale evidence or conflicting answer
        Workspace-->>UI: Typed refusal
    else Current answer
        Workspace->>Ledger: Save answer and reconcile stable event
        opt Response lost or browser restarted
            UI->>HTTP: Read same exact request
            HTTP->>Workspace: Read durable save and queue status
            Workspace-->>UI: Recorded outcome
        end
        Watchdog->>Ledger: Independently check and record original obligation
        UI->>HTTP: Refresh the same request
        HTTP->>Ledger: Match restoration to original action and repair generation
        HTTP-->>UI: Separate check restoration state
    end
```

The [editable model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
show the Workspace handoff in `cascade-war-room-components`. Explore
**HTTP and operator identity** or **Dashboard and audit reads** to reach
`cascade-war-room-http-code` or `cascade-dashboard-code` and open pinned
declarations. The [operator journey](../../tests/war_room/test_operator_request_journey.py)
and [observation route coverage](../../tests/war_room/test_team_delivery_ui.py)
verify the save and recheck boundaries.


### Cancellation evidence and answers

The board and document reads use [project_cancellation_feedback](../cancellation_feedback.py)
to display the current cancellation checkpoint, canonical owner, reason, request,
disposition and prerequisite. A cleanup-to-feedback gap appears as pending on
passive reads. The [Review and respond form](static/operator_decision_ui.js)
displays the bound cleanup and replacement evidence with the operator request
generation. The [exact request route](operator_requests.py) rechecks the
displayed evidence without repairing records or publishing a new request.

The existing local operator answer route passes the displayed request, generation,
evidence reference and choice to [submit_operator_answer](../workspace/operator_decisions.py).
Workspace saves one matching answer, and Board applies it through the
[canonical cancellation disposition](../cancellation_feedback.py). A saved
answer can be replayed after an interruption. Conflicting choices and stale
evidence receive the shared refusal, and the persisted answer is independent
of cleanup and replacement acceptance.

The [native Code views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
`cascade-war-room-http-code` and `cascade-dashboard-code` link the read, answer and
presentation sources. The [HTTP journey](../../tests/war_room/test_operator_request_journey.py)
checks passive readback, local attribution, generation refusal and answer replay.

## Visual specification

The Dashboard’s product-side [visual specification](UI-DESIGN.md) and
[root product context](../../PRODUCT.md) describe its Operate mode, incumbent
visual identity, tokens and interaction guidance. The root
`REQ-ROOT-VISUAL-CONTEXT-001` and `DEC-ROOT-VISUAL-CONTEXT-001` remain in
[the root architecture](../../DESIGN.md). The dependency review panel's
[renderInto](static/dependency_review_ui.js) supplies its rendered states.
The [Workspace visual context contract](../workspace/DESIGN.md#visual-context-ownership)
governs how review tools consume these inputs.

### Operational presentation

`REQ-WARROOM-PRESENTATION-001`: Board, chat, plan, comparison, settings,
review and recovery controls expose loading, empty, pending, refused and
successful states where applicable. Status is expressed in text as well as
color. Controls and evidence remain usable at narrow and desktop widths,
with visible keyboard focus and continuity across presentation refreshes.
Exact revision, dependency, authority and action evidence remains accessible.

`DEC-WARROOM-PRESENTATION-001`: The four host and shared component styles
([board](static/war_room.css), [plan](static/plan_viewer.css),
[dependency review](static/dependency_review.css),
[architecture](static/architecture_tab.css)) implement the visual system.
The hosts retain their existing palettes. Browser presentation derives
eligibility and results from canonical projections and explicitly invoked
actions; authority, durable receipts, deduplication and recovery remain
with their owning services. Presentation can group evidence and feedback
without changing action payloads or retry identities.

The [Dashboard Code](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
view anchors `loadBoardView` and `reportBoardLoadFailure` in
[war_room.js](static/war_room.js), `bootstrapPlanViewer` in
[plan_viewer.js](static/plan_viewer.js), and `changeProviderRecovery` /
`updateProviderRecoveryDialogState` in the board host. Shared dependency
`renderInto` and `runAction` in [dependency_review_ui.js](static/dependency_review_ui.js)
present outstanding prerequisites, exact binding and independent approval and retry
actions. Board reads use `refreshBoard` → `loadBoardView` → `reportBoardLoaded`;
the wrapper calls `reportBoardLoadFailure` on rejection and retains the last good
board. Epic and Feature cards expose native lens toggle buttons with
`aria-pressed` derived from local Board focus. Keyboard activation and card
clicks call the same selection logic, with independent nested controls.
`buildRow` and `renderBoard` in [war_room.js](static/war_room.js) preserve the
focused lens by work identity across row replacement, falling back to the
Board heading if the card is removed. The lens requests a focused read and
keeps the attached room identity. The Plan bootstrap reads
`meta.software_dependency_status` on an active Epic document, then calls
`initDependencyReviewChrome` to mount the same renderer.
The projection callback invokes `applyReadinessToPlanBar` in
[epic_plan_readiness_ui.js](static/epic_plan_readiness_ui.js). Board and document
reads share [work_meta_to_dict](serialize.py), through
`WarRoomRequestHandler._handle_doc_with_snapshot` and `work_doc_to_dict` for
documents. Action responses carry `dependency_status`.

`runAction` moves focus to adjacent feedback when the initiating control held
focus, disables that control, and records each pending action. `settleAction`
waits for all overlapping actions before `reconcile` calls `readProjection`
(GET /api/doc/{epicId}) for current software status. A single response can
apply its returned projection. Manifest revision alone cannot order evidence
within a revision. A failed reconciliation offers a read-only refresh while
mutation controls remain disabled. Host generation, attachment and feedback
membership guard delayed callbacks against replacing a newer or detached panel.
Approval saved and blocked verification remain separately visible. Retry
transport ambiguity retains the submitted identity under
DEC-WARROOM-DEPENDENCY-001; `retireRequestId` compares the exact submitted key
and ID before retiring acknowledged retry storage. Server authority and receipts
remain with the dependency action handlers `handle_ping_team` and
`handle_installation_approval`.

The Architecture browser Code view anchors `createController`, `loadSnapshot`,
`renderTargetDetail` and `openDocumentResource` in
[architecture_tab.js](static/architecture_tab.js). Context changes clear the
prior snapshot and obsolete resource requests. Linked catalog and snapshot
loading retain the requested pin and selection until resolution, including
refusal and explicit retry. Snapshot projection reads use
[snapshot_projection](architecture_routes.py); only current generation and
resolved context can present results. Pinned document/source preview opens
adjacent to the selected detail and returns focus to its initiating control.
Diagram comparison Code anchors `initPairedC4Review`, `createPairedNavigation`
and `createSemanticC4Viewer` in the plan host. The HTTP Code view retains the
authorized action handlers. These are browser and HTTP collaborators within
the War Room components view.

```mermaid
flowchart TD
    Read[Canonical Board or document GET] --> Present[Present shared projection]
    Present --> Action[Explicit approved or retry action]
    Action --> Pending[Pending adjacent feedback]
    Pending --> Settled[Record action result or refusal]
    Settled --> Current{Current attached generation?}
    Current -->|No| Discard[Discard obsolete presentation]
    Current -->|Yes| Overlap{Overlapping actions?}
    Overlap -->|No| Apply[Apply returned projection if available]
    Overlap -->|Yes| Wait[Wait for all actions to settle]
    Wait --> Refresh[Canonical document GET]
    Refresh -->|Success and current| Apply
    Refresh -->|Read failure| Recovery[Show feedback and read-only refresh]
    Recovery --> Refresh
    Apply --> Present
    Reload[Reload or reconnect] --> Read
```

A refused or interrupted Board or Plan read leaves the operator able to recover
through the existing read/refresh paths. Provider inventory and pinned
architecture generations reject obsolete responses. Reload resolves current
projections; an explicit architecture deep link restores the pinned
selection under REQ-WARROOM-C4-001. Browser focus and view state are local
presentation state. Durable authority remains with the corresponding services.

Verification uses the actual [responsive layout tests](../../tests/war_room/test_responsive_layout.py),
[dependency UI tests](../../tests/war_room/test_dependency_review_ui.py),
[provider dialog tests](../../tests/war_room/test_provider_recovery_dialog_ui.py),
[plan tests](../../tests/war_room/test_plan_viewer.py) and
[architecture browser journey](../../tests/war_room/test_architecture_browsing_browser_journey.py).
Read-only architecture navigation cases share one pinned repository, server
and cold render per pytest worker. Each case opens a fresh Chromium context.
Source coverage checks every symbol and parses each Python file once per
workspace. Count the shared cold time once when measuring the suite. Journeys
that change revisions or repository layout keep separate repositories.

## Provider recovery and approval feedback

The [provider dialog](static/provider_recovery_dialog_ui.js) shows all five
roles on an Epic, the Lead, Architect and SWE on a Feature, and the SWE on a
Task. It shows the effective inherited model when a saved pin is missing
and warns that a Feature SWE change replaces unfinished Task overrides. The
[recovery command](../DESIGN.md#provider-selection-recovery) owns persistence.
The board reports a saved selection separately from approval and execution.

For a queued Feature under an active Epic, [the board](serialize.py)
projects `provider_configuration` independently of a failed launch.
**Use Epic settings** copies the applicable parent choices into the dialog.
The [configure route](provider_routes.py) accepts an explicit save with the
displayed selection fingerprint. An open backlog form cannot resume a team
if dispatch wins the race. The card uses the current approval evidence to
offer scope review after a change, even when an earlier approval timestamp
remains. A failed attempt stays visible until execution checks the new
settings. See the [end-to-end tests](../../tests/war_room/test_late_mint_feature_approval_e2e.py).

If an unavailable model blocks approval, [the HTTP handler](server.py)
returns the affected work IDs and the role and model from the failed checks.
[The Feature card](static/war_room.js) displays the explanation and lets the
operator retry approval after correcting the selection. See the
[operator guide](../../README.md#replacing-an-unavailable-model) and
[approval tests](../../tests/test_approval_selection_gate.py).

## Attempt timing on the Task board

**REQ-WARROOM-TIMING-001** projects up to five attempts per Task for the
keyboard-operated disclosure. The selected Feature supplies a cohort of up to
twenty most recent current or historical attempts. Comparative statistics use
only complete, successful and comparable queue-to-finish observations and
include sample size, missing-data count, median, nearest-rank 95th percentile
and population variance. Failed, incomplete, untimed and explicitly
incomparable attempts remain in bounded evidence with an exclusion reason.
Comparability requires an explicit matching persisted scenario, input and
environment fingerprint. The SWE-turn provider/model fingerprint is shown only
as a provider-configuration group and cannot authorize timing statistics; an
absent matched identity or comparability flag is unknown rather than implicitly
comparable. Pre-attempt dispatch refusals remain visible as a
separately bounded allowlisted history after a later queue or restart.
Stage summaries retain measured, estimated and unknown quality labels and
overlap groups from both retained detail and bounded aggregates rather than
letting truncation erase them or adding overlapping spans. Their statistics use
one median retained observation per attempt, with retained/observed counts and
a truncated-attempt count so repeated or dropped detail cannot silently
dominate the cohort.

**DEC-WARROOM-TIMING-001** derives cohorts at the existing batched board read
boundary. Queue, validation, setup and merge wait are parts of elapsed time and
must never be added to it. No per-row request, validation, architecture render
or transcript access is needed for the cohort or board rows. Exact detail is
read only after an operator opens an attempt and asks to inspect its evidence.
The browser caches pending and returned available, stale, missing or error
states by Task and immutable attempt identity. It retains expanded rows,
loading feedback, loaded evidence and exact-attempt keyboard focus across a
live refresh without duplicating the detail read. Active durations reflect the
most recent board render.

The [board serializer](serialize.py) joins Task execution views from one ledger
read for visible rows. [`project_attempt_evidence`](serialize.py) allowlists and
bounds each row, while [`task_cohort_projection`](serialize.py) derives cohort
statistics and excluded-attempt evidence from the same snapshot. The optional
`GET /api/task-attempt-evidence` read requires Task ID, attempt number and opaque
attempt ID; [`attempt_evidence_detail`](serialize.py) returns explicit
`available`, `missing`, `stale` or `error` states without triggering work.
[`renderTaskCohort`](static/war_room.js) orders the server-derived stage summary
without recomputing authority in the browser, while
[`appendTaskTiming`](static/war_room.js) labels current and historical spans.
[`loadAttemptEvidence`](static/war_room.js) performs the explicit detail read
and [`renderAttemptEvidence`](static/war_room.js) presents reason, owner and next
action with quality and overlap context; durable attempt history stays in the
execution ledger. A stale or partial projection retains its evidence state
until a current board response arrives. The
`cascade-war-room-components` and `cascade-dashboard-code` views in the
[architecture model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
identify this read boundary and its source entry points.

Verification uses the [bounded attempt projection tests](../../tests/war_room/test_attempt_evidence_projection.py)
for in-flight, failed, retried, historical and sessionless evidence, focused and
full board reads, one-ledger-read behavior, response bounds and exact-identity
detail states.

Read the stored [review projection](../review.py) for Feature state, closeout_step and blocker_owner. Boss owns pending verification. Epic forge_state, stage and blocker.owner come from the registered Epic snapshot. Card reads use local evidence only.
