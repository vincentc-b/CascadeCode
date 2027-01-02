# Watchdog design

During startup [run_watchdog](loop.py) offers pending validated Tasks to
[their owning teams](../workspace/kickoff.py) before remote review
reconciliation. The durable delivery queue remains available for later
maintenance passes.

Purpose: observe canonical state, admit dependency-ready work, and coordinate bounded recovery. Interfaces are dispatch/activation, queues, poll loop, capability registry, incidents/reservations, health audit, and model resolution. Owns `REQ-WATCHDOG-001` (automation obeys lifecycle gates) and `DEC-WATCHDOG-001` (generation-bound reservations converge recovery).

Evidence: source and test references are linked from the recovery-admission, active-path authority, runtime-fence, and health-audit sections below.

Known gaps: runtime resolution, restart, and recovery symbols require pinned-symbol validation against the reconstructed Code view.

**REQ-WATCHDOG-QUEUE-RETENTION-001**. A local completion move must preserve
Feature dispatch evidence and Epic child completion events through review.

**DEC-WATCHDOG-QUEUE-RETENTION-001**. [Queue cleanup](events.py) reads the
registered Epic and Feature IDs once per pass. Retain their queues until
checkout retirement, including the interval before a review is recorded.
For retired teams the existing pending review and recovery checks still
apply. Completed Task queues remain independently eligible for cleanup.

**REQ-WATCHDOG-RECOVERY-TURN-001**. A health sweep that resumes a Task
must let the watchdog finish its pass while the agent is still working.
Review monitoring, sequencing and startup health must remain available.

**DEC-WATCHDOG-RECOVERY-TURN-001**. Keep the recovery decision synchronous
and [queue the model turn](../task/DESIGN.md#resuming-an-interrupted-task)
after releasing the lifecycle lock. The [slow-agent regression](../../tests/watchdog/test_watchdog.py)
holds the resumed turn open until the tick returns. This exercises the
same background delivery contract as an ordinary queue event.

## Accepted-selection runtime fence

`REQ-WATCHDOG-MODEL-001`: Activation persists a versioned accepted-selection
record before lifecycle effects. [`resolve_accepted_backend`](model_resolve.py)
is the boot/restart boundary for Epic, Feature, and Task roles: it checks the
canonical selection fingerprint, current non-secret inventory/configuration
identities, and mirrored concrete fields. Dispatch and recovery reach the same
boot hooks, while child minting copies the record unchanged. A missing
preference-era record or any stale/conflicting evidence produces a typed model
configuration refusal; graph seeding and provider launch do not occur.
The [integrated lifecycle scenario](../../tests/watchdog/test_accepted_selection_lifecycle.py)
composes this transaction with descendant minting and boot/restart replay. The
adjacent activation-readiness, transaction, and runtime suites retain the typed
stale, mapping, capability, legacy-replacement, and recovery refusal matrix.

## Interrupted Epic provisioning

`DEC-WATCHDOG-ACTIVATION-001`: An existing registry row does not, by itself,
prove that planning started. A new explicit human activation may resume a
single-repository backlog Epic's existing checkout only when no return manifest,
plan approval, child work, current/archived checkpoint or `EpicActivated` queue
evidence exists. Recheck dependency and provider admission on the current
reviewed brief. Workspace must prove the exact unlocked registered branch/path,
clean Git status and `original base ≤ checkout HEAD ≤ reviewed base` ancestry.
Fast-forward to the approved base, prepare the checkout and refresh its base
registration without deleting or resetting a branch. Dirty, divergent,
branch-only or previously activated runs remain refused and preserved. The usual
activation inserts one durable event and starts one run only after materializing
the live document. No GET or automatic retry admits this action.

Regression tests in `tests/test_backlog_snapshot.py` reproduce remote historical
duplicate child documents and reuse a staged checkout on a newer approved base;
`tests/watchdog/test_dispatch.py` covers refusal of actual work or activation
evidence.


## Dispatch authority after publication

**REQ-WATCHDOG-PUBLICATION-001** requires an authorized Feature to remain
active across an interrupted, tree-preserving publication rewrite. A later
unrelated introduction must still fail the normal authorization check.

**DEC-WATCHDOG-PUBLICATION-001** keeps the original `FeatureReadyToPlan`
queue event. If the current introduction is too late, [_authorized](loop.py)
requests the [verified original tip](../feature/DESIGN.md#stacked-publication-history)
and checks the same relative path and dispatch time there. This proof is
available whenever ordinary timing would refuse the move, even if the
watchdog scans within the first two seconds of dispatch. Missing pins,
a different checkout, divergent history, unequal rewrite trees or a missing
original introduction cannot establish authority. A later closeout edit
preserves dispatch when the active path survives each intervening first-parent commit on the Feature branch.
A deletion followed by restoration, even with identical bytes, breaks that
continuity. Each repeated rewrite must prove its own pair of trees. The fallback never creates an event or renews
approval. Repair, Task and Epic authorization remain independent.

**REQ-WATCHDOG-PUBLICATION-002**. A scan may revert only the active path
it inspected. A stale copy or a plan that moved during verification cannot
send the current owner to backlog.

**DEC-WATCHDOG-PUBLICATION-002**. The scan checks the
[merged board](../workspace/DESIGN.md#work-ownership-and-retirement) before
testing dispatch authority. [_try_revert](loop.py) passes the inspected path
to the [Board move](../board/DESIGN.md#lifecycle-mutation-owner-interface).
The move checks the resolved owner's current path under its existing lock.
A mismatch leaves both paths alone. The next scan reads the current board.

## Task planning evidence recovery

### Dispatch journey attribution

`REQ-WATCHDOG-JOURNEY-001` — [`dispatch_task`](dispatch.py) measures the
canonical eligibility pass with a local monotonic clock and records one bounded
allowlisted outcome after releasing the lifecycle lock. Refused results retain
the normalized reason and accountable Watchdog owner without creating an
execution attempt. An admitted result is promoted by Task `mark_queued` into the
new immutable attempt before boot. The observation records the admission decision without changing it.

`DEC-WATCHDOG-JOURNEY-001` — Dispatch instrumentation uses the Task-owned
execution ledger rather than an observer database or per-row callback. Its
write is bounded and atomic, and cannot authorize dispatch, recovery, review or
merge. The native
[`cascade-watchdog-code`](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
view retains `_dispatch_task` as the gate implementation and connects the public
dispatch boundary to the Task-owned `record_dispatch_observation` writer.

`REQ-WATCHDOG-DISPATCH-002` — Eligible Tasks proceed under an approved Feature.
A changed plan, a new diagram or an upstream PR health issue does not require
an operator to release an individual Task. If execution cannot start, show the
current reason, owner and next step.

`DEC-WATCHDOG-DISPATCH-002` — [Feature dispatch](dispatch.py) checks approval
once and moves the admitted document intact. Its newly created checkout
may initially contain a predecessor's historical copy. [Task dispatch](dispatch.py)
reuses ordinary active Feature admission and checks dependencies, provider,
capacity and explicit holds. Corrective Features retain exact approval and
live repairs still require direct-child authority. A refused checkout stays queued. The execution
record retains the latest defect until admission. The next eligible sweep
updates the parent pin and archives the wait when dispatch succeeds.
[Dispatch tests](../../tests/watchdog/test_dispatch.py) cover changed plans,
verification after closeout and recovery after malformed Markdown.

A Task awaiting [Feature review](../feature/task_review.py) releases its
execution slot. Review feedback returns through the Task queue. Upstream CI
observations remain available to the Feature team for PR repair.

The [board evidence rules](../board/DESIGN.md) govern both the physical
scan and pinned predecessor lookup used in checkout validation.

### Admission and queued-delivery boundary

The [Task dispatcher](dispatch.py) owns the decision to start execution. Its
[`_dispatch_task`](dispatch.py) checks planning architecture and scope approval
before provider capability and checkout history, and
[`_record_task_planning_wait`](dispatch.py) writes the latest pre-execution
refusal to the Task execution ledger. Missing or stale architecture also emits
one request per material architecture generation on the Feature queue. The
Feature's [`retry_task`](../feature/recovery.py) enters the same dispatcher with
the observed attempt number; it does not grant a separate admission path.

After execution, [Task rollup](../task_rollup.py) owns the durable queued merge.
The [queue sweep](../workspace/kickoff.py) returns an unanswered technical
review to an idle Architect once. The [Feature review contract](../feature/DESIGN.md)
keeps decision authority with the team and bounds automatic reminders even
across worker restarts.

[`retry_pending_task_merges`](../task_rollup.py) checks the parent turn, source
and target heads, validation identity, and target cleanliness before
[`resume_action`](../task/action_recovery.py) claims the existing action. The
tracking repository persists the refusal in `.cascade/executions.json`, the
Feature queue persists its refresh request, and the queued delivery action
retains merge attempts and validation evidence. Restart reads these stores;
neither a queue event nor a War Room projection authorizes a merge. The
[Feature recovery contract](../feature/DESIGN.md#child-admission-and-recovery)
and [Task delivery contract](../task/DESIGN.md#durable-delivery-collaborators)
own the receiving interfaces.

```mermaid
flowchart LR
    Sweep[Watchdog Task sweep] --> Authority{Current architecture and approval?}
    Authority -->|refused| Refusal[Persist pre-execution refusal]
    Authority -->|current| Admission{Provider, checkout and remaining gates current?}
    Admission -->|refused| Refusal[Persist pre-execution refusal]
    Refusal -->|architecture stale| Refresh[Feature queue: one refresh generation]
    Refusal -->|later eligible sweep| Sweep
    Admission -->|eligible| Run[Original Task execution]
    Run --> Queue[Original queued merge action]
    Queue --> Gate{Current owner, heads, validation and clean target?}
    Gate -->|wait| Queue
    Gate -->|eligible| Claim[Claim existing action once]
    Claim --> Merge[Boss merge gate and receipt]
```

The [supervisor component view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and its `cascade-watchdog-code` view show the admission entry point. The
`cascade-feature-code` and `cascade-task-code` views show the retry and queued
action entry points; the [source contract](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json)
pins their source symbols. The normal and refusal paths are exercised by
[dispatch tests](../../tests/watchdog/test_dispatch.py) and [queued delivery
tests](../../tests/task/test_rollup_queue.py). These tests do not, by themselves,
establish end-to-end continuation across an architecture refresh and restart.

## Current recovery progress publication

The significant producer, its SQLite projection state, fenced transcript mapping
protocol, pending behavior and restart replay are owned by the
[Recovery progress design](../recovery_progress/DESIGN.md). Watchdog calls
[`drain_recovery_progress`](../recovery_progress/publisher.py) at the beginning
of `watchdog_tick`, before `process_lock` and slow lifecycle, Git or provider
work. It supplies authoritative receipts and postcheck observations but does not
own the projection's requirements or decisions. War Room owns transcript
durability and the bounded read surface.

The `cascade-watchdog-code` view links the tick, bounded drain and immutable
publisher, including the durable mapping writer; `cascade-dashboard-code` owns
receipt serialization, graph append, deadline-bound graph fence and read-only
existing-index source-key lookup. Publisher and transcript lock/SQLite waits
consume one caller deadline; admitted filesystem/source work remains a separately
measured baseline and can leave replayable pending work.

## Dispatch ownership transition

Feature dispatch binds the dependency-checked board selection to its source
checkout before registering the destination Feature worktree. Registration
transfers mutation ownership, so the selected document is then relocated into
that exact checkout and activated before the dispatch event is emitted. This
ordering admits backlog documents retained outside the Epic checkout without
allowing a sibling copy to win by board rank, and it prevents the empty newly
registered checkout from being mistaken for the relocation source. Tasks
minted after this transition are owned by the Feature checkout and follow the
ordinary Task dispatch and supervised validation path. In automated
colocated work, a retained product-trunk source is an input only: relocation
reads matching committed bytes and does not delete or commit the operator
copy; dirty or ambiguous inputs refuse. A Task parent pin is written in the
Feature owner before the execution branch is cut. Split planning remains
in the tracking checkout. The [Workspace writer contract](../workspace/DESIGN.md#lifecycle-and-mutable-architecture-evidence-destinations)
owns destination and provenance rules.

The temporary-repository acceptance matrix in
[`tests/test_late_repair_convergence.py`](../../tests/test_late_repair_convergence.py)
crosses this transition before exercising late repair, review generation and
parent integration. The Watchdog Code view links the actual relocation
function and Workspace's protected product-checkout predicate. Container and
supervisor component boundaries remain unchanged.

## Feature delivery dependency gate

`REQ-WATCHDOG-DISPATCH-001`: Integration-required execution starts only when
each completed Feature dependency has current evidence of integration on its
intended Epic target, or an explicit supported terminal disposition.
`DEC-WATCHDOG-DISPATCH-001`: Keep lifecycle planning readiness in
[`evaluate_dependencies`](../dependency_evaluation.py) and apply the shared
read-only [Feature delivery projection](../review.py) as a separate action gate.

[`dependencies_met`](dispatch.py) applies the same checks to Epic activation,
Boss Task candidates and convergence diagnostics. Candidate selection uses
one board snapshot. Dispatch still refreshes the owning document before a
write. [`_dependency_review_pending`](dispatch.py) reads one bulk delivery projection
for the Task's Feature dependencies. Missing review evidence, a closed review
without accepted current-generation heads, a later generation than the accepted
one, or an accepted commit absent from the intended target returns
`feature_awaiting_merge`. [`dispatch_task`](dispatch.py) performs this check for
ordinary and recovery dispatch because [`retry_task`](../feature/recovery.py)
re-enters the same canonical boundary. Under the dispatch lock, a retry must
still refer to the blocked attempt observed during admission. A stale request
returns `not_retryable` even if a later attempt has also blocked.
[Concurrent retry tests](../../tests/war_room/test_dispatch_routes.py) exercise
this race. Planning status is unchanged and does not
claim that delivery is verified.

Serial Feature admission uses
[`feature_dispatch_blockers`](../stacked_dispatch.py) with the same delivery
predicate. With stacking enabled (the default), independent teams can run
concurrently. Declared dependencies determine the dispatch base. A published
repair releases a same-Epic dependent when the receipt and current PR match
on generation, action and heads. The order in which Features become ready for
[publication](../feature/publication_stack.py) determines the PR chain.
Intended-target integration remains a separate closeout requirement.

Individual approval is not an admission shortcut. A legally incomplete
predecessor may coexist with a current approval receipt while the Feature stays
in backlog. Every later Watchdog or Boss reconciliation still requires that
receipt, satisfied dependencies, applicable intended-target delivery,
serial-mode sibling checks, provider/software readiness, review gates, and a valid
dispatch base. Restart reuses those canonical facts and cannot infer approval
from a document timestamp whose matching receipt is absent or stale.

```mermaid
flowchart TD
    Approval[Current timestamp and matching receipt] --> Ready[Lifecycle dependencies complete]
    Ready --> Delivery[Read current Feature delivery]
    Delivery -->|missing, closed-unverified, stale, wrong target| Wait[feature_awaiting_merge]
    Delivery -->|verified intended target| Gates[Ordinary execution gates]
    Ready -->|stacking explicitly enabled| Stack[Select supported predecessor base]
    Gates --> Start[One execution admission]
```

Verification is in
[`tests/test_feature_delivery_consumer_gates.py`](../../tests/test_feature_delivery_consumer_gates.py),
using temporary Git repositories and normal activation and approval.

## Publication-owner liveness

The first step of `watchdog_tick` reconciles proven-dead review-publication process
claims before any board projection or dispatch. It performs no model call, Git
mutation or automatic retry. The existing owner-recovery event path receives one
claim-specific inquiry and remains available for completed teams with unfinished
review obligations. Board errors later in the pass cannot leave these identified
dead claims indefinitely running. Unknown process identity is not proof of death.
See `cascade/task/DESIGN.md` and `cascade/DESIGN.md` for the durable transition and
publication validation contract.

Review-validator admission does not add a second Watchdog budget or capability.
The Teams publication path consumes the same Task-owned cumulative gate directly;
Watchdog continues to own observation, proven-dead owner reconciliation and the
independent postcheck. Landscape, context, container and `cascade-watchdog-code`
remain unchanged because no Watchdog source symbol, persistent store or runtime
boundary changes at this interface.

## Original recovery incident identity

Watchdog incident envelopes preserve `original_incident_id` independently from
`authoritative_generation`. The generation continues to fingerprint current
material evidence and capability authority; changing it does not create or own
another cumulative allowance. Task owns the durable lineage, trusted policy,
extensions, and escalation under
[`REQ-RECOVERY-BUDGET-001`](../task/DESIGN.md#durable-incident-lineage-and-policy).
Watchdog remains an observation and capability consumer and does not maintain a
second budget store. Existing envelopes without an original identity remain
readable; expensive admission must not infer fresh allowance from that absence.

[`incident_budget_identity`](incidents.py) reads the original identity without
substituting the work ID or material generation. After the ordinary capability
reservation is accepted, [`reserve_budgeted_operation`](reservations.py) passes
that identity, the exact Watchdog claim token, operation identity and worst-case
charge to Task's cumulative gate. Its returned permit is distinct from the audit
observation and capability claim. [`settle_budgeted_operation`](reservations.py)
settles the corresponding Task receipt on success, refusal, timeout or
interruption. The wrappers do not keep allowance, reclaim a claim by lease age,
or launch work when Task returns pending, exhausted or owner-decision.

[`record_result`](reservations.py) distinguishes completion of the bounded
adapter invocation from completion of the wider lifecycle incident. A known
deferred, refused or no-op owner result charges the attempted invocation and
releases its budget claim; it does not manufacture lifecycle success or turn a
completed invocation into an unclassified execution failure. Adapter errors and
unsafe results retain failure settlement semantics. This permits a later owner
or restart to use the remaining original allowance while the independent
postcheck continues to decide whether the incident itself is resolved.

The `cascade-watchdog-code` view includes
[`incident_record`](incidents.py) as the envelope boundary and the reserve/settle
consumer functions above. Focused lineage and
restart coverage is in
[`tests/task/test_incident_budget.py`](../../tests/task/test_incident_budget.py),
while [`tests/watchdog/test_incidents.py`](../../tests/watchdog/test_incidents.py)
retains generation/history compatibility coverage. Watchdog settlement mapping
is covered by
[`tests/watchdog/test_reservations.py`](../../tests/watchdog/test_reservations.py),
and the real-repository post-push/restart path is covered by
[`tests/test_late_repair_convergence.py`](../../tests/test_late_repair_convergence.py).

## Health-audit projection contract

`REQ-WATCHDOG-002`: Projection source decoding preserves durable references,
identity and provenance while bounding reads and exposing failures as coverage.
`DEC-WATCHDOG-002`: Use a versioned projection schema and typed source references
so consumers can pin a consistent epoch without interpreting raw ledgers.

`audit_projection.py` owns schema version `3`, the source decoder, and the typed
producer models.  The canonical ignored publication root is
`.cascade/health_audit/projections/` under the resolved product repository.  A
manifest records the immutable epoch, observation/freshness times, interval,
product and tracking identities, page counts for `current`, `coverage`, and
`history`, plus per-source revision/failure markers.  Every summary repeats the
schema version and keeps occurrence, latest attempt, and latest successful
verification as separate timestamps.  Recovery-ledger success is an attempt
result and does not populate `last_verified_at`; canonical audit reconciliation
supplies that timestamp.  The audit lane publishes complete epochs;
the War Room consumes them without importing source classification logic.

`source_ref` is an opaque tuple of a fixed store name, its durable row key, and
an optional zero-based `incident_history` ordinal.  It never contains a path.
The compatible stores and collections are:

| Store | Runtime file | Collection |
|---|---|---|
| `action_recovery` | `executions.json` | `actions` |
| `orphan_delivery` | `orphan_delivery_recoveries.json` | `recoveries` |
| `remediation_dispositions` | `remediation_dispositions.json` | `dispositions` |

The decoder uses regular-file, no-follow reads capped at 1 MiB per source and
does not write those ledgers.  Missing, unreadable, malformed, non-regular, or
oversized sources become typed coverage failures.  A malformed row or history
item affects only its own reference, so readable neighbors remain visible.
Summaries indicate `detail_truncated` once a source record exceeds the bounded
detail allowance; they retain a reference and selected identity/state fields,
not evidence objects, provider prompts, credentials, arbitrary result payloads,
or hidden reasoning.

A modern source row qualifies as a current candidate only when its `work_id` is typed and
unambiguous (including agreement with nested `work.work_id`), its generation is
a complete SHA-256 incident identity, its failure class is nonempty, and its
outcome is not successful.  Its source attempt is also indexed in
history.  Prior `incident_history` entries remain historical and are addressed
by ordinal.  Rows lacking one of those identity elements are historical and
unverifiable, with explicit coverage.  The legacy remediation shape—incident
`child_id`, `observed_child_sha`, and `supervisor_id` plus outer `action`,
`result`, `reason`, and `observed_at`—is always historical/unverifiable.  The
child SHA is provenance only and is never promoted to an authoritative
generation.

Producer state transitions are conservative: a valid unresolved modern source
attempt may be a `proven_incident` candidate; an authoritative successful verification is
retained as history with its own success timestamp; unavailable, ambiguous, or
legacy evidence is `pending`/`unverifiable`; and freshness expiry is represented
as `stale` during reconciliation.  Only a fresh authoritative observation may
move a row into or keep it in `current`, and only authoritative satisfaction of
the relevant obligation may resolve it.  Request delivery, acknowledgement,
result text, or a reported fix is follow-up state, not verification.

The focused compatibility fixtures live in
`tests/watchdog/test_audit_projection.py`.  They cover all three stores, current
and prior generations, the legacy shape, malformed adjacent rows, bounded large
evidence, stable references, and byte-for-byte source immutability.  Pages built
from these models are intended for 50-row default/100-row maximum pagination
and the 256 KiB response ceiling.

## Bounded candidate reassessment

`REQ-WATCHDOG-003`: Each completed audit pass fairly revisits ongoing work and
historical unresolved obligations, advances beyond unavailable candidates, and
keeps selection and observation within the pass budget.
`DEC-WATCHDOG-003`: Persist separate tier positions for the ongoing and
historical pools, plus a counter that reserves at least every fourth admission
for history while both pools contain candidates. This prevents a continuous
stream of active work from starving retained obligations across restarts.

Candidate inventory reads the canonical board from the tracking repository and
registered worktrees, with product-side Git and worktree references. Nonterminal
and recently completed work enters the ongoing pool. Older completed work enters
the historical pool when an unresolved action, review, reconciliation, cleanup,
or registered worktree names it. Multiple references to one typed work ID
produce one candidate with all reasons and source references. A missing or
malformed canonical document remains an unavailable candidate for later retry.

The receipt's opaque cursor carries both pool positions, tier rotation, and the
historical admission counter. Each selected candidate has its own continuation
so a timeout, unavailable document, or completed prefix can advance without
skipping the unobserved suffix. The audit worker shares a read-only board
snapshot within one pass; every repair still rechecks canonical state. The
worker admits at most 100 candidates and 60 seconds per pass, and gives each
observation at most two seconds. A process boundary reaps the worker and its
subprocesses when the whole pass cannot finish. Candidate failures retain a
retry reason and do not turn missing evidence into a healthy result.

`tests/watchdog/test_audit_candidates.py` verifies pool rotation, retained
references, split-root identity, unavailable evidence, and cursor continuation.
`tests/watchdog/test_audit_lane.py` verifies observation deadlines, timeout
advancement, partial-page continuation, snapshot reuse, and worker cleanup.

## Projection publication

`REQ-WATCHDOG-004`: A completed audit pass publishes consistent current,
coverage, and history evidence without treating an interrupted write as a
completed pass. A missing or invalid epoch is pending rather than healthy.
`DEC-WATCHDOG-004`: Write immutable pages and a manifest before atomically
replacing one epoch pointer. Readers pin the pointer's epoch so a concurrent
publication cannot mix pages from different observations.

The producer reconciles source attempts with canonical audit observations.
Only a matching work ID, generation, and failure class can place an incident
in `current`. Unmatched attempts and observation failures stay in `coverage`;
prior current rows become stale coverage when their verification expires.
History retains prior source attempts and legacy provenance across passes.
Completed passes also carry forward pending coverage when a candidate was not
reassessed. The manifest includes source revision and failure markers. The
producer checks them again before writing and aborts if it detects a change.

`REQ-WATCHDOG-005`: The immutable schema-2 manifest carries bounded aggregate
verification counts by status and reason, section row/page counts, observation
and freshness times, interval, and product/tracking repository identities. These
counts are produced with the epoch so consumers can report coverage without
scanning all pages.

`DEC-WATCHDOG-005`: Coverage counts are grouped by verification status and by
at most 64 most-common reason strings; the remaining reason count is explicit
in `other_reasons`. Status and reason totals each equal the coverage row total,
and section page/row totals agree with the 100-row page ceiling. A pass with a
legacy schema-2 manifest lacking these fields republishes even when its rows
are unchanged. The full-epoch validator checks every page before declaring an
epoch complete. The bounded dashboard reader is owned by
[War Room](../war_room/DESIGN.md#bounded-health-audit-projection-reads) and
validates the pinned header and only the requested pages. The shared
[package boundary](../DESIGN.md#health-audit-read-boundary) keeps source
classification with the producer.

Each page contains at most 100 rows and 256 KiB of serialized JSON. The
producer writes and syncs every page and its manifest under a new epoch,
then replaces `current.json` and syncs the publication directory. An
interruption before pointer replacement leaves the prior epoch readable and
the incomplete directory unreferenced. The lane records publication failure
without advancing its receipt cursor. An unchanged pass reuses the prior epoch
and writes no projection files. `read_projection_manifest` checks the pinned
epoch and returns a pending reason for missing, malformed, incompatible, or
invalid pages.

`tests/watchdog/test_audit_projection.py` verifies matching authority, page
bounds, restart reconciliation, unchanged publication, corrupt pages, and an
interrupted pointer swap. `tests/watchdog/test_audit_lane.py` verifies that a
publication failure leaves the pass pending.

The bounded War Room consumer is owned by
`cascade/war_room/audit_projection_reader.py`; it does not call the full-epoch
`read_projection_manifest` publication check.

## Architecture authoring skill delivery

`REQ-WATCHDOG-SKILLS-001`: Epic Manager, Epic Architect, Feature Lead, Feature
Architect, SWE and Boss defaults include [Frugal Engineering](../../skills/roles/frugal_engineering/SKILL.md)
and [Design](../../skills/design/SKILL.md). Both guide decisions about what to
automate and where to rely on team judgment. Task-specific skills extend and
deduplicate SWE defaults. Missing required or assigned files and paths outside
the checkout fail validation. Planning and Boss prompts load effective playbook
text. Task activation loads SWE playbooks into graph state for subsequent turns.

`DEC-WATCHDOG-SKILLS-001`: [role_skills.py](role_skills.py) owns defaults and
resolution. [The design skill](../../skills/design/SKILL.md) owns the authoring
contract, including integrated component-to-code navigation, real source symbols,
lifecycle/isolation detail and verification. Planning establishes architecture,
SWE reconciles it with implementation, and review checks coverage. Planning prompts
explicitly require an impact inventory through integrated Code views and Task
acceptance criteria; SWE, self-review and Boss playbooks reference the same
depth contract. Merely having
a rendered diagram is not proof of completeness.

Both Feature roles share the [planning guide](../../skills/roles/feature_planning/SKILL.md)
when present in their checkout. Older checkouts can still plan using the tool
description and dispatch prompt. [Prompt tests](../../tests/feature/test_graph.py)
cover delivery to both roles.

[resolve_effective_skills](role_skills.py) selects defaults and additive SWE
paths, then delegates confinement and file-presence checks to
[effective_skill_paths](skills.py). [dispatch_task](dispatch.py) also validates
assigned paths against the registered Feature product checkout at admission,
including paths delivered by a prerequisite before trunk integration.
[`planning_skill_root`](role_skills.py) selects the admitted Epic or Feature
product checkout for scoped planning guidance (the document owner can reside
in a separate tracking repository). Boss guidance uses the supervisor product
root. The `cascade-watchdog-code` view shows these
validation entry points, and `cascade-teams-code` shows the shared
load_role_skills_context entry used by the teams. The same path checks apply
to all playbooks offered through the repository skill mechanism. File read
failures propagate as skill-path errors; Task loading and refresh use the
actual Task checkout while persistence continues at the supervisor root.

Verification: [role defaults and loading](../../tests/watchdog/test_role_skills.py),
[Task playbooks](../../tests/task/test_skills_context.py),
[SWE prompt delivery](../../tests/task/test_swe_turn.py), and
[Boss prompt delivery](../../tests/boss/test_model_turn.py).

## Repository health-audit configuration

The tracked [cascade.toml](../../cascade.toml) disables periodic health auditing
with `automation.health_audit.enabled = false`. Normal work automation remains
enabled independently. The [local manual audit](../war_room/health_routes.py) remains
available through [War Room admission](../war_room/DESIGN.md#local-operator-authority); disabling the schedule does not certify health or erase previous
audit evidence. [config.py](config.py) validates these independent settings;
[worker.py](../workspace/worker.py) wires the lane and conditionally starts
automatic investigations. This is a repository operational choice, not a
requirement for responsive architecture rendering.

## Local follow-ups

After a Lead turn [releases the graph](../workspace/kickoff.py), the
[Boss](../boss/orders.py) dispatches eligible children of that Feature and
the supervisor revisits its unpublished work. An explicit drain uses the
same command. Capacity remains workspace-wide.

On each [work tick](../automation.py), dispatch precedes maintenance.
One completion pass covers due reviews and unpublished Features with
finished children. Between polls, only local candidates need a check.
The remote health check receives only due PRs. A merge or maintenance
pass can release dependencies in time for a second dispatch. Idle ticks
skip that scan. See the [wiring tests](../../tests/boss/test_completion_wiring.py)
and [lifecycle scenarios](../../tests/lifecycle/test_approval_to_rollup_scenario.py).

## Open-review observation

**REQ-WATCHDOG-CONFLICT-001** The owning Feature team must hear about an
open PR conflict even after completion or a native stack move. When the repair
workflow cannot take the conflict, [_notify_feature_conflict](../review_health.py)
queues `FeatureReviewConflict` for the Lead. The notice carries the PR URL,
branches, published commits, any differing GitHub base commit and the reason
repair is waiting. The existing queue records delivery once per URL, branch
pair and commit pair across polls and restarts. A changed pair can wake the
Lead again. An active repair keeps ownership.

**DEC-WATCHDOG-CONFLICT-001** Separate evidence sufficient to contact the
owner from evidence sufficient to change a branch. The [forge adapter](../tracking.py)
confirms the open PR, source and branch names and reads the target branch twice.
If GitHub reports an older base SHA, the monitor retains it as a diagnostic
and withholds CI credit. For a conflicting Feature PR, the [repair workflow](../feature/repair.py)
uses the verified live branch heads. A clean merge in isolation still leaves
GitHub blocked until the source branch includes the current target. Cascade
validates that candidate before publishing on the existing PR. The Epic stays
unchanged. If repair cannot start, the Lead receives the notice.
[Native retargeting](../stacked_dispatch.py) follows the verified branch name.
A different source or an unconfirmed route cannot wake the old owner.
[Recovery tests](../../tests/test_review_recovery_journey.py) cover the
mechanical update, write refusal and restart after publication. The
[Lead handoff test](../../tests/test_late_repair_convergence.py) covers
unpublished local work, restart and a single conflict notice.

**REQ-WATCHDOG-ACCEPTED-REPLAY**. [Accepted health](../review_health.py)
passes the current observation to the [Boss sweep](../review.py) only while
the registry route, heads and generation match. Siblings share a bounded
read pass. [reconcile_open_review_repair](incident_postcheck.py) consumes
fresh independent original or repaired delivery evidence. A pending acceptance
prerequisite invalidates replay even when an earlier verification succeeded.
The registry and action ledger retain outstanding work across restarts.

```mermaid
flowchart LR
    Read[Forge observation] --> Record[Persist normalized evidence]
    Record --> Match{Current generation and original route}
    Match -->|Changed| Refresh[Wait for new observation]
    Match -->|Current| Boss[Reconcile owned siblings]
    Boss --> Checks{Independent postcheck current}
    Checks -->|No| Refresh
    Checks -->|Yes| Receipt[Generation-bound proof]
```

[Parent lifecycle verification](../../tests/watchdog/test_parent_lifecycle_postcheck.py)
covers exact review proof and generation drift.

`REQ-WATCHDOG-REVIEW-001`: A registered open review is healthy only when its
normalized current-head evidence is green. Failed required checks, actionable
feedback and a confirmed merge conflict are actionable even when the forge
reports clean mergeability. Pending or missing checks, stale evidence, unknown
policy, approval-only waits and transient forge failures remain typed waits and
cannot enqueue a provider turn.

`REQ-WATCHDOG-REVIEW-004`: Implements the root
[periodic delivery check contract](../../DESIGN.md#periodic-delivery-checks)
(`REQ-ROOT-CHECK-001`). The existing review poll cadence hosts
`open_review.delivery`. [read_mandatory_review_policy](config.py) validates
the optional exact-name list separately from automation admission and health
audit configuration. No additional scheduler or durable ledger is needed.
The [shared observation and request types](../periodic_checks.py) identify
work scope, accountable owner, bounded evidence, material generation, observation
and freshness times, common outcome and independent predicate. These are
observations, not owner claims. The stored outcomes are healthy, actionable
failure, passive wait or unavailable; legacy health states remain compatible.
A confirmed red mandatory check precedes approval and unrelated missing or
pending checks; optional red checks do not create a mandatory repair.
The [package evidence contract](../DESIGN.md#delivery-and-review-boundaries)
owns forge/project policy normalization and check identities.


`DEC-WATCHDOG-REVIEW-001`: Reuse the Epic resolution-action handoff for a
confirmed Epic-to-trunk conflict or current mandatory check failure and the generation-bound Feature repair writer
for actionable Feature observations. Neither evidence classification nor a queue
acknowledgement grants execution authority. Identical material rejoins the
durable action; changed material must pass fresh admission and the existing
single-writer and incident-budget gates.

The [Watchdog Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
includes [poll_reviews](../automation.py), the periodic entry point. When automation
is enabled, [_due_reviews](../automation.py) wakes an open review when its
publication changes or a Feature or Epic merge changes its source or target
branch. A single Git advertisement for the watched refs runs each automation
interval while an Epic PR is open (15 seconds by default). Otherwise the
minimum interval is one minute. A changed head wakes the affected review.
Git can advertise a new target while the forge still reports the PR open.
The monitor checks each affected open Epic once more on the next probe,
then resumes the normal fallback cadence. If the first Git probe failed,
the first successful probe also refreshes the open Epic. A branch change
alone never marks a PR merged. The [scheduling tests](../../tests/boss/test_completion_wiring.py)
bound these retries. The [Git journey](../../tests/lifecycle/test_operator_trunk_closure_journey.py)
drives the poll through event publication and the HTTP board.
A direct push to the same Epic PR can advance its stored source if the
registered checkout matches that fast-forward and there is no owned repair.
Only the Epic's own review recovery actions need a publication lookup.
The monitor compares
heads in memory. An unchanged ref or a failed lookup creates no event.
A local closure wakes siblings and stacked dependents on the next tick.
Only the normal forge observation can route a conflict or check failure.

**DEC-WATCHDOG-REVIEW-CADENCE-001**. [review_poll_interval](../review.py)
gives pending GitHub CI and active failures a five-minute fallback, transient
outages ten minutes, and green, approval-only and historical reviews thirty
minutes. [review_poll_state](../review.py) keeps unfinished Feature
integration and pending product-trunk CI on the five-minute cadence.
[Review rotation](../review_health.py) uses the existing verification slot for a
completed Epic with a pending push job, including on startup. Settled Epics
share the historical slot. [Restart coverage](../../tests/test_review_health.py)
checks both queues with an older completed Epic present. A completed Feature never waits for an Epic branch job. Slower
configured intervals and the large-board allowance of 15 seconds per open
review plus two verification slots still apply to periodic reads. New events
can wake a review earlier. The stored next check and expiry use the same
cadence, with expiry after two intervals. Manual rechecks stay available.

Lifecycle, health, stack retargeting and completion share the selected review
IDs. Open observations are reused within the sweep. An explicit GitHub rate
limit response stops further REST calls for that snapshot. Planning recovery
keeps its own clock. Restart clears timers and preserves the review registry
and repair claims. [Review monitor tests](../../tests/test_review_health.py)
exercise remote pushes, sibling closure and fallback timing against a Git remote.
The default forge snapshot transport shares a 30-second deadline across its
queries; remote pair fetches for Epic admission are limited to 15 seconds.

[reconcile_open_review_health](../review_health.py) reads registered reviews and
uses [merge_request_snapshot](../tracking.py) for the normalized original-review
identity, exact heads, mergeability, policy, current check generations and human
feedback. Before classification can route work,
[record_feature_review_evidence](../review.py) bounds check names, generations,
heads, feedback counts and diagnostic text and stores the current observation in
the canonical review registry. Exact check names and string generations are
limited to 256 UTF-8 bytes, integer generations to 64 decimal digits, check
presentation to twenty rows plus an omitted count, and the serialized normalized
observation to 32 KiB. Oversized or malformed authoritative identity writes a
bounded unavailable marker when the registry remains writable and refuses the
observation. The registry write is serialized and atomically replaced. If the
review record is missing or persistence fails, reconciliation returns the typed
`review_evidence_persistence_failed` prerequisite and does not route repair from
evidence that read-only consumers cannot later inspect.
Classification also requires every target-required check to carry the observed
source head and a nonempty, non-boolean generation; a status-only green map is
stale evidence. The independent repair postcheck repeats that rule for the fresh
source/target pair before the Feature ledger can record verification. Integer
zero remains a valid generation.
[_route_actionable_review_health](../review_health.py) dispatches normalized Epic
conflicts and mandatory failures to [_route_epic_repair](../review_health.py). That path checks the
registered Epic checkout and resolved product trunk route, matches persisted and
fetched remote heads to the forge observation, and permits only clean local source
descendants. A target advance keeps the same [Epic investigation](../team_review_recovery.py).
The team can integrate new changes and revalidate on its original allowance.
When the PR source already includes both sides of an earlier conflict, the
monitor retires that inactive conflict before dispatching a mandatory repair.

GitHub can report an older PR base while two branch reads agree on a newer tip.
A conflict is still actionable. A failing mandatory job linked to the same Epic
PR, source commit and branch names can also trigger investigation. Passing
Epic results after target movement must link every required job to the
exact PR and both current heads. Source-only success stays unproven. The [tracking tests](../../tests/test_tracking_find.py)
cover stale bases and wrong PRs. The [review health tests](../../tests/test_review_health.py)
exercise saved merges, a second conflict and advancement during validation.
For Feature reviews the router constructs the material identity and calls
[request_feature_review_repair](../team_supervision.py). It checks the direct
Epic parent (or separately authenticated human) and joins a live owner rather
than starting a competing writer. [admit_open_review_repair](../feature/repair.py)
checks the original URL, forge, generation, route, remote heads, local owner
pins, approval, dependencies and governing comments before classifying the
repair. The router projects the persisted lane and reason with the original
action identity. A mechanical reservation emits no owner wakeup; the bounded
semantic and substantial Task lanes reuse the stable owner event. Material
approval or unavailable canonical checkout evidence waits with its prerequisite.
The registered predecessor Feature is an eligible actual target with its
persisted dispatch selection; direct Epic authority and dependency gates
remain independent. For an advanced published source,
[_open_source_observation](../review.py) proves the clean registered pair,
ancestry and coordination-only content before
[record_feature_review_evidence](../review.py) compares the generation and
observation revision. The normalized policy and run evidence must bind the
new source and actual target. The original recorded pins remain inspectable.
An unavailable, competing or material observation waits; a healthy
observation refreshes the registry without allocating a repair Task. A stale
automated waiting request with proven coordination descendants, unchanged
approval and exact green evidence can use the existing unexecuted disposition;
its immutable request and pins remain available for independent acceptance.

```mermaid
flowchart TD
    R[Original registered review] --> P{Exact pins and coordination proof}
    P -->|Unavailable or changed authority| W[Wait for current evidence]
    P -->|Proven| C{Registry generation and revision match}
    C -->|Changed| W
    C -->|Current| H{Current health}
    H -->|Green| S[Persist passive observation]
    H -->|Actionable| A[Reuse guarded Feature admission]
    A -->|Mechanical| M[Durable reservation without wakeup]
    A -->|Bounded semantic or substantial Task| O[Existing owner wakeup]
    A -->|Material approval or unavailable proof| W
    A -->|Existing writer or restart| J[Join durable generation]
```


### Owner handoff, restart and verification

`REQ-WATCHDOG-CHECK-001`: [`_mandatory_request`](../review_health.py)
constructs a [MandatoryReviewRequest](../periodic_checks.py) from the persisted common observation,
original MR identity, known effective policy, exact current pair and mandatory
red producer/run rows. The owner receives the precise run inspection step
instead of arbitrary forge log content; no diagnostic retrieval occurs on
passive or repeated observations. Observation clock and diagnostic text are
not idempotency material. [`_route_epic_mandatory`](../review_health.py)
queues work for the admitted owner of an untouched failing source.
Either trigger can resume a committed correction on that same action.
Feature uses its existing direct-parent request. Both reuse the
original budget; the Feature prepared receipt and Epic action survive a missed
queue append. A waiting unadmitted Feature request has bounded admission
rechecks; a live or authority-bearing owner is not replaced. Exhausted
allowance requires original-incident reconciliation or an authorized extension.
The native `cascade-watchdog-code` view includes the effective policy, scoped
request, Epic admission and restoration entry points. The common observation and
request types are adapter-independent; a separate team-health adapter can reuse
that interface without introducing a second scheduler or incident ledger.

An acknowledgement records that the owner entered a turn. If the same
failure remains current and the Epic is still awaiting an owner decision,
[`_remind_idle_epic_owner`](../review_health.py) can queue one reminder
after five minutes without progress for each new settled provider turn.
An observation alone cannot qualify. The delay starts at the latest action
update, acknowledgement or operation settlement. A live owner, unsettled
operation, pending human decision or inactive budget prevents the reminder.
The lifecycle lock and existing event history prevent repeated polls or a
restart from queuing another reminder for the same settled work. The [recovery scenario](../../tests/test_review_health.py)
checks the original incident, metered turns, publication and independent
restoration.

`REQ-WATCHDOG-CHECK-002`: [`record_mandatory_check_restoration`](incident_postcheck.py)
uses a fresh persisted observation after exact publication. For Epic,
[`reconcile_epic_check_publication`](incident_postcheck.py) joins the matching
source checkpoint and settled green validation through
[shared push discovery](../team_review_recovery.py). A later forward target
advance leaves the observed source write intact. Discovery binds it through
[`record_epic_check_publication`](../review.py), a compare-and-set generation
advance that preserves the previous pins. For Features,
[`matching_exact_result_receipt`](../review.py) matches the current
generation to the same [publication proof](../feature/DESIGN.md#delivered-repair-and-publication-recovery)
used at acceptance. An accepted mandatory-check Task uses the original
push checkpoint. Other repairs use the settled local validation receipt.
Neither can substitute for a fresh success on the forge.

The restoration receipt binds the
original mandatory name, producer, distinct run identity, unchanged policy and
exact published source/target. It requires explicit actual success or passed
evidence from the fresh run in both the observed and persisted results, including
with known-empty forge policy. Skipped, neutral, missing, pending, cancelled,
stale, moved and malformed results leave a prerequisite. A stored row without
actual-pass evidence requires a fresh observation. Publication and validation
receipts establish their respective stages. This receipt has
`delivery_verified = false`; approval-only waits do not prevent check restoration,
and it does not release dependent Task fences, closeout or retirement.

Both copies must bind the same named row, source, identity, generation and
status. A passing ledger receipt also carries `actual_pass: true` so replay
cannot upgrade a legacy receipt during an interrupted refresh.
The registry retains the observed pair and producer/run evidence across
restart. The restoration check re-reads the registry under the lifecycle lock
before writing the action ledger. A changed record or publication generation
requires a fresh join. Interruption before the ledger write leaves the postcheck
eligible for re-observation. After the write, repeated observations reuse an
identical receipt. The War Room reads the stored postcheck state after reload.

```mermaid
flowchart TD
    A[Observe original review and current run] --> B[Persist exact review evidence]
    B --> C{Current publication and original mandatory run proof}
    C -->|Fresh actual pass| D[Store restoration receipt]
    C -->|Unavailable or insufficient| E[Retain postcheck prerequisite]
    E --> A
    D --> F[Watchdog and War Room read persisted outcome]
```


The Epic [admit_resolution_action](../resolution_actions.py) stores the exact
request and admission/refusal under its idempotency key.
[capture_and_route_action_failure](../task/action_recovery.py) persists the
recovery episode and deduplicates the owning team's inquiry by investigation ID,
including interruption between queue append and routing-marker write.
Feature admission similarly persists request digest, action generation,
introduction evidence and event identity before
[kickoff_graph_queue_event](../workspace/kickoff.py) schedules delivery.
[deliver_queue_kickoffs](../workspace/kickoff.py) and
[_run_queue_delivery_locked](../workspace/kickoff.py) recheck eligibility and the
queue cursor under graph ownership. The [Epic checkpoint](../epic/checkpoint.py),
[Feature checkpoint](../feature/checkpoint.py) and durable queue retain role progress and cursor; a new process resumes eligible
interrupted work rather than treating an unread event as a new repair generation.
The watchdog hands queue discovery to the [Workspace eligibility and restart
contract](../workspace/DESIGN.md#queue-eligibility-and-restart) under
`REQ-WORKSPACE-QUEUE-001`. Empty queues and idle retired Features are filtered
before checkpoint access while pending admitted recovery remains wakeable.

[bind_incident_budget](../task/incident_budget.py) and
[admit_provider_turn](../agent/provider_metering.py) retain the original
Task-owned cumulative allowance and reserve a paid turn before incident-related
dispatch. The observer owns neither allowance nor a provider launcher.
Missing authority, dirty/divergent owner state, stale heads, unavailable evidence,
an incompatible active writer or exhausted allowance cannot authorize a new
provider turn. The registry, resolution action, repair ledger, queue, checkpoints
and charged operation receipts survive restart; process-local wakeups and locks
do not constitute durable execution or a new permit.

The owner uses [publish_team_review_resolution](../team_review_recovery.py) and
[check_and_publish_review_rebase](../review_rebase.py), which require exact
candidate material, board/history proof, bounded validation, current authority
and matching remote heads/source lease. Drift preserves the owned work and
requires fresh evidence. A push is not acceptance or verification.
[reconcile_open_review_repair](incident_postcheck.py) rereads the original Feature
review, exact corrected source, current check policy/results and intended target
integration before [mark_feature_repair_verified](../feature/repair.py) records
the matching receipt. Epic merge confirmation remains
under the [Boss closeout contract](../boss/DESIGN.md#delivery-and-closeout).
The observer never reruns CI, executes forge text, opens another review or
merges the original review.


The same actionable observation calls the Task-owned
[record_upstream_review_observation](../task_rollup.py) boundary for queued
deliveries owned by dependent Features. Watchdog supplies the normalized blocker,
material generation and observed source/target route but does not claim or retry
a downstream Task. Task admits the observation only when the route names the
observed Feature and its Epic and the queued Task's direct owner declares that
same-Epic Feature dependency. The
[Task delivery contract](../task/DESIGN.md#durable-delivery-collaborators) owns
local delivery independently of the upstream repair. The Watchdog-to-Task observation edge is visible in
`cascade-supervisor-components` and `cascade-team-components`; each endpoint
opens its owning Code view. Task persistence nodes retain their Task component
ownership.

```mermaid
flowchart TD
    Review[Tracked review] --> Snapshot[Fresh forge snapshot]
    Snapshot --> Policy[Trunk declaration + forge policy; exact current run]
    Policy --> Route[Confirm heads and reconcile registered route]
    Route --> Persist[Validate lossless bounds; persist observation]
    Persist -->|write succeeds| Classify[Normalized evidence classification]
    Persist -->|invalid identity, missing record or write fails| Unavailable[Typed evidence-unavailable wait; no provider]
    Classify -->|red check, feedback or conflict| Identity[Material review and repair identity]
    Identity --> Fence[Prove route and dependency; record affected queued Tasks]
    Fence --> Task[Task-owned generation comparison and verified release]
    Identity -->|Feature| Repair[Join one Feature repair generation]
    Classify -->|Epic conflict or mandatory red| EpicPair[Prove owner, trunk route and exact heads]
    EpicPair -->|stale or unavailable| Wait
    EpicPair -->|clean owned source| EpicAction[Admit or join the original resolution action]
    EpicAction -->|first inquiry| Queue[Durable owner event]
    EpicAction -->|same mandatory failure| Idle{Acknowledged and idle for five minutes?}
    Idle -->|no| Wait
    Idle -->|yes| Reminder{Budget active, operations settled, no live owner or human decision, no previous reminder?}
    Reminder -->|no| Wait
    Reminder -->|yes| Once[Queue one reminder on the same action and budget]
    Once --> Queue
    Repair --> Queue
    Queue --> Checkpoint[Eligible cursor and checkpoint replay]
    Checkpoint -->|ordinary inquiry| Fresh{Current actionable observation for mandatory repair?}
    Checkpoint -->|reminder| Decision{Still awaiting owner with no human decision?}
    Decision -->|no| Wait
    Decision -->|yes| Fresh
    Fresh -->|expired or unavailable| Wait
    Fresh -->|fresh matching material or non-mandatory repair| Budget[Task incident allowance and execution gates]
    Budget -->|refused| Wait
    Budget -->|permit| Publish[Owner guarded exact-head publication]
    Publish -->|drift or refusal| Wait
    Publish -->|leased push| Restore[Independent fresh mandatory check restoration]
    Restore --> Postcheck[Separate acceptance and target postcheck]
    Postcheck -->|not proven| Wait
    Postcheck -->|exact proof| Verified[Record verified obligation]
    Publish --> Pending[New head checks pending]
    Pending --> Restoration[Independent current original mandatory run recheck]
    Restoration -->|Fresh green, approval may wait| Restored[Persist check restoration only]
    Restoration -->|Stale, red or unavailable| Wait
    Classify -->|pending, missing, stale, unknown, approval or transient| Wait[Typed wait; no provider]
    Pending --> Snapshot
    Classify -->|current green| Human[Human-controlled original review merge]
```

Green observation does not merge a review or prove intended-target integration.
The [shared review contract](../DESIGN.md#delivery-and-review-boundaries) and
[Boss closeout](../boss/DESIGN.md#delivery-and-closeout) retain acceptance and
integration ownership. Snapshot, classification and actionable routing are
native nodes in `cascade-watchdog-code`, below `cascade-supervisor-components`;
the existing direct-parent adapter and Feature action remain visible in their
owning team Code views in the
[authoritative views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
Verification: [review-health tests](../../tests/test_review_health.py),
[forge transport tests](../../tests/test_tracking_find.py) and
[configuration tests](../../tests/watchdog/test_config.py).
For a native stack retarget, `reconcile_open_review_health` persists a
compare-and-set refresh of the open target ref and head, only for the same
published source and review generation and the original or accountable Epic
target. [reconcile_review_observation](../tracking.py) classifies against the
reconciled route. A moved target with only source-bound check results retains
a current-candidate-pair prerequisite for that source across repeated polls;
native retarget cannot turn an old source run into a proven pair. A missing
branch response during an outage leaves the previous target evidence intact.
For a previously uncertain pair, the [GitHub adapter](../tracking.py) compares
the check run's pull request URL, number, branch names and both commit IDs
with the current review. Every failed mandatory check in the request must
match by GitHub App run ID. This permits repair only. Success still requires
the ordinary candidate proof. The observer
retains the registered conflict and feedback paths independently. It routes
a repair writer only after the refreshed evidence is persisted. Confirmed conflict material
also includes the local owner heads, so an unadmitted stale observation cannot
deduplicate a materially newer repair. The Feature admission gate independently
checks exact local pins and ancestry. It pairs the deleted active card with
the completed card even when the predecessor never held the active card.
For a stacked target, [clean_review_pins](../review.py) reuses the publication
proof for later risk and closeout notes. The dependent must retain the exact
completion at the common ancestor and its current tip. A dirty checkout,
changed scope or unique product edit still blocks admission.


`REQ-WATCHDOG-STACK-OBSERVATION-001`: A stacked review observation binds the
original URL and source, current review generation, live target ref and commit,
and current required-check results before the evidence writer can refresh a
route. A moved target or changed source between observation and registry write
keeps a typed wait; a prior green source pair cannot satisfy the new target. Restart reobserves the same original review and joins
the retained registry generation. [Boss](../boss/DESIGN.md#delivery-and-closeout)
owns intended-Epic integration and completion; Watchdog publishes observations
without inventing acceptance.

`DEC-WATCHDOG-STACK-OBSERVATION-001`: Keep the refresh in
[`reconcile_open_review_health`](../review_health.py) and the compare-and-set
[`record_feature_review_evidence`](../review.py) writer. The existing registry
is the durable replay boundary. The [native Watchdog Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links these functions to forge snapshots and accepted identities;
[review-health tests](../../tests/test_review_health.py) exercise the observation
boundary. [`_reconcile_accepted_review_health`](../review_health.py)
passes the polled row to the writer. Only the next evidence revision with
matching route and acceptance pins can reuse that snapshot for Boss replay.
[`_merged_health_outcome`](../review_health.py) exposes a durable wait before
retirement.

```mermaid
flowchart TD
    Poll[Poll original review] --> CAS{Generation and evidence revision match?}
    CAS -->|yes| Join[Join accepted merge identity and sibling observations]
    CAS -->|no| Wait[Refresh on next sweep]
    Join --> Gate{Boss integration and canonical closure proven?}
    Gate -->|no| Hold[Report registry prerequisite]
    Hold --> Wait
    Wait --> Poll
    Gate -->|yes| Done[Observe completion on intended Epic]
```

[The registry evidence writer](../review.py) calls
`_observe_external_merge` for an advanced merged source, with proof of the
merge parents and reachability. The native Watchdog Code view exposes that
boundary. An open published descendant with a different registered source
pin currently fails the evidence writer's route comparison; merged-source
proof cannot reconcile an open observation.
The [retarget regression](../../tests/feature/test_repair.py) exercises a stale
wait followed by a native retarget with local owner commits and one authority
event, including replay.
The postcheck cases in
[parent lifecycle postcheck tests](../../tests/watchdog/test_parent_lifecycle_postcheck.py)
cover changed heads, red results and malformed generations without weakening the
exact repair-generation fence.

`REQ-WATCHDOG-REVIEW-002` assigns integration checks to the open Epic PR.
A confirmed failure uses the existing Epic team notification and repair
budget. The team decides how to resolve it, including whether to plan a new
Feature. The accepted Feature stays closed. Watchdog skips completed Feature
receipts during background health rotation. It continues observing unfinished
integration and the exact product-trunk merge checks. A verified Epic merge
closes the Epic even when that push job is pending. Red product-trunk
checks require a separate corrective scope and leave the Epic closed.

Each untargeted pass rotates through up to eight live reviews, one accepted
review awaiting verification and one historical review. An explicit check
for one owner goes directly to that review.

The independent `reconcile_open_review_repair` postcheck verifies the corrected
PR source checks, accepted identity, target ancestry and applicable approvals.
With an active repair it retains the generation and owner fence before
verification. With an externally advanced
original review and no active repair, `_recheck_original_review_acceptance`
re-reads the merge first parent, tree and target reachability through the saved
external-source row and checks the applicable candidate proof. For a
[registered sibling merge](../boss/DESIGN.md#stacked-review-closeout), it
repeats the same approval and Git checks as Boss. A changed tree or missing
sibling receipt cannot establish that exception. A
`superseded_unexecuted` action is not active repair authority and is never marked
verified; its existence neither satisfies nor replaces this original-review
postcheck. Polling and GET projections remain
read-only; only the existing producer lane persists observations or changes an
exact repair generation.

```mermaid
flowchart TD
    Start[Closeout or retirement replay] --> Active{Active repair generation?}
    Active -->|yes| Repair[Recheck review, action owner and exact generation]
    Active -->|no; external observation| Original[Re-read merge parent, tree and target reachability]
    Repair --> Gates[Exact candidate, merge identity, approval and architecture]
    Original --> Gates
    Gates -->|current| Verified[Return fresh matching postcheck]
    Gates -->|missing or changed| Refuse[Typed prerequisite; preserve records]
    Active -->|no external evidence| Refuse
```

An accepted review with a still-unverified scoped repair remains a distinct
delivery prerequisite. The poller cannot push repaired source under the prior
review generation; its delegated publication writer must bind the exact proof
and repair identity before the postcheck can verify. Boss does not move a
terminal target document until the exact current postcheck succeeds.

`REQ-WATCHDOG-REVIEW-003`: The producer publishes one bounded current generation
containing prospective source/target identity, accepted merge identity, observed
target and product-trunk CI where applicable. The existing content identity, current review
generation and action backoff fence unchanged evidence, so repeated dashboard
reads cannot trigger another model turn or validation. Epic closeout records the merge of the registered review. It publishes completion before attempting local
sync and recording the separate sync receipt. A later [completion sweep](../completion_reconcile.py)
can retry [local branch cleanup](../workspace/DESIGN.md#local-branches-after-epic-closure)
from verified receipts even after the Epic checkout is gone. War Room consumes only those persisted projections;
unavailable persistence remains an observation prerequisite rather than a
license to recompute evidence on the GET path.

## Coordinated activation and incident postchecks

`REQ-WATCHDOG-RUNTIME-ACTIVATION-001`: A supervisor transition does not resolve
an incident or satisfy a product postcheck. Watchdog independently rereads the
current incident, review and runtime evidence through its existing postcheck
paths. Missing, stale, dead, dirty, mixed-root, unintegrated or
capability-mismatched evidence remains pending or refused.

`DEC-WATCHDOG-RUNTIME-ACTIVATION-001`: Keep Watchdog separate from the launcher
transition writer and worker admission gate. Workspace's retained observer
verifies the live pair before admission; Watchdog's later incident/product
postchecks retain their own authority and generation checks. Watchdog does not
own activation attempts, lock/listener handoff, software installation or
recovery authority, so these responsibilities introduce no second supervisor
or recovery ledger.

[`reconcile_parent_lifecycle_incident`](incident_postcheck.py) reinspects the
live reviewed worker receipt and capability generation before incident closure;
[`reconcile_open_review_repair`](incident_postcheck.py) rechecks the current
review and action generation or routes an externally advanced original review
to `_recheck_original_review_acceptance`. Both are Function nodes in
`cascade-watchdog-code`. There is no dedicated coordinated-activation postcheck
entry point or new Code relationship. The retained observer's verdict is a
Workspace activation gate, not a Watchdog postcheck result.

## Recovery admission and active-path authority

`REQ-WATCHDOG-REPAIR-001`: Audit repair requires a fresh canonical incident,
a supported capability for its accountable owner, and a matching durable claim.
An attempt result cannot replace authoritative health verification.
`DEC-WATCHDOG-REPAIR-001`: Recheck local fingerprints under the lifecycle lock
and run bounded external observation outside that critical section. Reuse
reservations to reject stale generations and duplicate claims.
`DEC-WATCHDOG-REPAIR-002`: Persist attributable stage receipts in the selected
owner ledger and reserve terminal resolution for a fresh Watchdog postcheck.
Each persisted stage is enriched with the incident source/generation, original
incident when known, work, attempt/claim and a monotonic source sequence. The
sequence, rather than message text or timestamp, distinguishes repeated equal
stages. Restart reuses the committed sequence and a missed notification is
replayed from it; missing capability retains one executable handoff or the
probe's precise operator prerequisite.

The [Feature repair continuation](../feature/DESIGN.md#delivered-repair-and-publication-recovery)
uses the same stage receipt builder in its existing action ledger. Committed
resolution and exact candidate publication advance its delivery obligation.
The independent Watchdog postcheck retains its exact review and required-check
verification authority.

The [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connect `cascade-context` → `cascade-containers` →
`cascade-supervisor-components` → `cascade-watchdog-code`, owned by
`element.component.watchdog`. The [package](../DESIGN.md#delivery-and-review-boundaries)
connects the team adapters and [Boss](../boss/DESIGN.md#delivery-and-closeout)
delivery consumer. War Room consumes the bounded projection described above.

| Source entry | Contract |
|---|---|
| [watchdog_tick / _authorized](loop.py) | Reconcile dead publication claims, scan active documents, and match an authorizing queue event to the active path introduction. |
| [dispatch_audit_recovery](audit_recovery.py) | Bounded observation/admission → exact capability resolution → claim acceptance → executor. |
| [CapabilityRegistry](capabilities.py) | Owner/tier/failure-specific capability metadata and finite retry policy. |
| [reserve_after_recheck / accept_claim / record_result](reservations.py) | Canonical fingerprint, generation and claim-token comparison; persist attempts in the selected durable store. |
| [recovery_stage_receipt / transition_receipt_v1](incidents.py) | Bind actor, capability, permitted evidence keys and result, then enrich the persisted stage with source, generation, work, attempt/claim and monotonic sequence identity. |
| [_incident_contract](audit_recovery.py) | Bind a completed-parent Task mismatch to its exact Feature owner and mismatch generation before reservation. |
| [_bind_original_incident](audit_recovery.py) | Bind the queued delivery action and its canonical generation to the sole Task-owned incident allowance before owner work. |
| [_execute_reservation](audit_recovery.py) | Invoke the selected owning-team adapter after exact claim acceptance and record its structured result. |
| [reconcile_parent_lifecycle_incident](incident_postcheck.py) | Re-read the exact owner, delivery, repair/review generation from the adapter acknowledgement, accepted heads, lease, descendant and retirement facts, then require a fresh host inspection of the reviewed worker receipt and capability generation. |
| [reconcile_open_review_repair](incident_postcheck.py) | Observe the original forge review and normalized required-check policy/results outside lifecycle critical sections, then re-read the exact action, review generation and evidence digest under the owner fence before recording verification. |
| [_required_checks](incident_postcheck.py) | Require current-target policy and a green, source-bound, generation-bearing result for every required name. |
| [verify_incident_postcheck](reservations.py) | Atomically close only the matching generation and retain its deferred attempt in history. |
| [_incident_projection](audit_projection.py) | Serialize bounded typed lifecycle evidence into immutable pages. |

```mermaid
flowchart TD
    Observe[detected: bounded authoritative observation] --> Capability[assigned: resolve capability and owner]
    Capability --> Recheck[admitted: lock and recheck local fingerprint]
    Recheck -->|fresh| Reserve[Persist reservation and accept exact claim]
    Recheck -->|changed / unavailable| Refuse[waiting: typed refusal or one handoff]
    Reserve --> Execute[executing: owner operation]
    Execute --> Result[validating / publishing: persist owner evidence]
    Result --> Verify[verifying: fresh authoritative postcheck]
    Verify -->|obligation satisfied| Resolved[resolved: original generation closed]
    Verify -->|still blocked| Pending[waiting: retained incident]
```

Reservations and action attempts survive restart. Interrupted claims are
reconciled using their exact token and execution identity; a live process is not
reclaimed just because time elapsed. Dispatch returns whether execution was
admitted, not whether the obligation is healthy. Reservation, result and
postcheck writers notify the deterministic publisher only after their ledger
replacement and lock release. Notification failure is ignored because the
retained incident receipt is replayable and the notification grants no repair
capability. The active-path scanner accepts
`FeatureReadyToPlan` for Features, `TaskDispatched` for Tasks and `EpicActivated`
for Epics, checking introduction timestamps. For a generation-bound repair,
[repair_event_authorizes](../feature/repair.py) joins `FeatureRepairAuthorized`
to the live action, exact owner/path/ref bindings, and the committed introduction
blob. Open-review repair authority additionally binds the canonical request
digest, original review URL and generation, observed head pair, and retained
claim/budget identities. An arbitrary active-path move or replay for changed
review evidence therefore lacks recovery authority. Only the greatest live
generation is eligible; mutation-owner changes and an introduction commit/blob
that is no longer on the current owner head also refuse the event.

**REQ-WATCHDOG-REPAIR-CLOSEOUT-001**. A scan between verification or
handoff of an open PR repair and Boss closeout must preserve the original
active Feature document. The scanner checks the latest repair and its
original Git introduction. Moving the document into active again requires
fresh authority. The closed repair grants no new dispatch or publication.
The [watchdog regression](../../tests/feature/test_repair.py) exercises
both the closeout interval and a subsequent unauthorized move.
[`_dispatch_task`](dispatch.py) additionally calls the Feature-owned
[repair Task authority](../feature/DESIGN.md#generation-bound-late-repair) for a
repair-marked Feature or an open-review repair action. This requires the direct
named or persisted child, current open-review route, independent original
approval receipt comparison, and verifier candidate proof when applicable. A
current ordinary receipt alone grants no repair dispatch. Refusals persist the
planning wait before any Task branch is cut. The `cascade-watchdog-code` view
links dispatch to the exact event, receipt and verifier checks.

`REQ-WATCHDOG-REPAIR-POSTCHECK-001`: An open-review repair remains verification
pending until fresh forge evidence names the original URL and route, the current
published generation and corrected source head, and an accepted merge reachable
from the intended Epic target. The postcheck consumes authoritative normalized
`required_check_policy` and `required_check_results` evidence for that same head;
missing, unavailable, stale or non-green evidence returns a typed prerequisite.
Each required result names its current forge run or pipeline generation and
corrected source head. A persisted green result is not reused: every Boss
closeout rereads the original review, current target head, authoritative policy
and newest normalized results. The local intended Epic ref equals that fresh
target head and contains the forge-accepted merge object.
It does not infer success from mergeability, Feature/Task status, queue
acknowledgement, publication, or validation of an older head.

Verification for `REQ-WATCHDOG-REPAIR-POSTCHECK-001` is in
[the parent-lifecycle postcheck tests](../../tests/watchdog/test_parent_lifecycle_postcheck.py):
`test_open_review_postcheck_marks_only_exact_current_green_generation` checks
the original review, corrected head and intended-target proof;
`test_open_review_postcheck_retains_generation_when_check_policy_is_missing`
checks the retained pending generation when authoritative policy is unavailable.

```mermaid
sequenceDiagram
    participant Boss
    participant Watchdog as reconcile_open_review_repair
    participant Forge
    participant Ledger as action/review stores
    Boss->>Watchdog: pre-closeout verification request
    Watchdog->>Ledger: read current action, review generation and corrected source
    Watchdog->>Forge: fresh original review, target policy and check generations
    alt identity, head, policy, checks and Epic integration agree
        Watchdog->>Ledger: re-read digest under owner/lifecycle fence
        Watchdog->>Ledger: persist exact verified receipt
    else missing, stale or changed evidence
        Watchdog-->>Boss: verification pending + typed prerequisite
    end
    Note over Watchdog,Ledger: Restart retains the receipt; closeout still refreshes forge and target evidence
```

The parent-lifecycle postcheck treats missing, unverified, dead, stale, dirty,
mixed-root, unintegrated or capability-mismatched runtime evidence as pending.
Review validation and accepted Git heads cannot substitute for that process-local
proof. It records only bounded receipt identities in the incident result and uses
the existing exact-generation verification transition; it does not create a
runtime success setter or a second lifecycle ledger.

The `feature.feature_repair` capability is limited to Task-tier
`parent_lifecycle_mismatch` incidents owned by the exact direct Feature. Its
required evidence includes the document revision, Feature identity, and durable
mismatch generation; its action-recovery store permits three finite attempts.
Admission freshly observes the Task, reserves the audit generation, accepts the
exact claim token, and then calls Feature `recover_task` with the separately
fenced mismatch generation. Feature repair repeats owner, status, approval,
comment, dependency, checkout, head, and live-lease checks under the lifecycle
lock. Changed evidence refuses the stale request. The result retains selected
operation/owner, request, acknowledgement, execution, refusal, next prerequisite,
and verification independently. Parent reactivation is execution evidence but
remains deferred until a later authoritative postcheck verifies the original
validation pair, completed Task delivery, current immutable repair and review
generations at accepted heads, parent integration, descendant survival, retired
leases and registered worktrees. Deferred mismatch generations remain postcheck
candidates after the board becomes healthy, so restart and repeated sweeps use
the same check without replaying merge, worker, message, repair or publication.
Unknown legacy acceptance and changed facts remain pending.

The stage record is not a sandbox or a second queue. Its permitted-input list
records the evidence keys authorized by the selected descriptor; the owner tool
still rechecks actual values and all approval, comment, credential, installation,
scope, dependency and mutation gates. The Task-owned operation receipt is charged
before an executable owner adapter. Exhaustion therefore refuses repeated paid
recovery while unrelated incident claims remain independently eligible.

If the capability is missing or broken, its probe records the exact resume
prerequisite and the existing investigation outbox creates one generation-keyed
handoff to an eligible planning owner. Repeated unchanged reassessment is
coalesced by the investigation fingerprint and reservation cooldown. The outbox
message and any graph wakeup are coordination evidence only; neither is recorded
as an executed repair. If no legal owner can receive the handoff, the durable
probe prerequisite remains the operator action.

Verification: [authorization](../../tests/watchdog/test_watchdog.py),
[audit recovery](../../tests/watchdog/test_audit_recovery.py),
[parent lifecycle recovery](../../tests/watchdog/test_parent_lifecycle_recovery.py), and
[parent lifecycle postcheck](../../tests/watchdog/test_parent_lifecycle_postcheck.py), and
[reservations](../../tests/watchdog/test_reservations.py).

For an externally advanced native merge, the Watchdog and review callback check
the original source ancestry, the second merge parent, resulting tree and
reachability from the observed target. An unprotected GitHub target with no
required review decision or outstanding feedback permits the operator’s explicit
decision for the exact original review URL, merged source and merge commit.
A protected target continues to require its forge approval.

A byte-exact ordinary Feature completion move follows the
[shared source-equivalence decision](../DESIGN.md#review-publication-safeguards).
The independent original-review postcheck recomputes this proof from Git. It accepts a local Epic descendant for an
original review when the local target contains the exact observed remote head
and that remote head contains the accepted merge. For an external code or
plan advance, exact delivery approval still applies.
Scoped repairs use the same ancestry check before and during the locked
postcheck. This permits subsequent local closeout commits. Both the observed
remote target and its accepted merge must be reachable in order. The required checks remain
bound to the corrected PR source. The independent postcheck binds the
candidate receipt and registry evidence revision. A verified repair still
rechecks its accountable owner while the checkout is retained.
The newest open-review repair generation is authoritative even when blocked,
refused or superseded; its disposition cannot expose an older verified action.

## Periodic team delivery observation

`_observe` in [team delivery](team_delivery.py) rechecks the Boss
[child closeout contract](../boss/DESIGN.md#child-completion-evidence) before
classifying a closeout obligation. A cancelled child supplies a digest of its
resolved evidence after the proof passes. Delivered children still require the
consumed completion handoffs and their independent acceptance evidence.
For forge delivery, the observer ignores private commits on local trunk and
legacy checkout refusals before publication. Only local promotion checks
ancestry against the local product branch. An unresolved post-merge sync
still belongs to the operator. [Delivery tests](../../tests/watchdog/test_team_delivery_check.py)
cover both delivery modes.
An interrupted cleanup, missing feedback or moved review generation remains a
prerequisite on the next observation. `cascade-watchdog-code` links the recheck to
the Epic gate and Feature rollup. [Supersession and replay tests](../../tests/board/test_child_supersession.py)
verify closure inputs after interrupted teardown and feedback.


`REQ-WATCHDOG-CHECK-003`: [poll_reviews](../automation.py) gives Epic planning
observation a 15-minute default cadence independent of forge review polling.
[reconcile_team_delivery](team_delivery.py) rotates through at most eight
owners per pass. [reconcile_owner_delivery](team_delivery.py) checks the
registered branch and checkout, a queue bounded at 1 MiB, and a checkpoint
cursor on an exact event boundary. Delivery observation checks at most twenty
child handoffs. The observation distinguishes internal planning, child handoff,
rollup and closeout. The blocker identifies live ownership, unread input,
checkpoint recovery, unknown evidence, or the current operator, dependency,
setup, provider, approval, review or delivery prerequisite.

The action ledger's `periodic_team_checks` collection retains one current
observation per owner. Its `lifecycle` record identifies the obligation
classification, last observed progress source, time and age, accountable role or
blocker, last action and result, and next check. For idle recovery, the first complete planning
observation and each changed evidence generation start a 30-minute grace period.

**Epic 066 planning handoff.** In a paired turn the Manager can encounter
`architecture_publication_pending` just before the Architect publishes and
signs. The Architect checkpoint names a newly written dependency evidence
snapshot. [Event delivery](../workspace/kickoff.py) requests a recheck when
the writer is idle, before the unchanged-queue shortcut. If the sole valid
sign-off matches this snapshot and only the Manager is missing, the handoff
is eligible immediately. The regular sweep can recover the checkpoint after
a restart. The hint affects scheduling only and is excluded from the incident
identity. Admission and execution still recheck ownership, plan, publication,
dependencies, human gates, queue state, provider and budget. A repeated
receipt or a role's chat reply cannot initiate a new handoff.

A changed owner commit or ordinary queue input counts as progress. Dirty
checkout evidence, live ownership and uncertain evidence defer admission. The
clock high-water mark survives restart and prevents admission after rollback.
Progress ages, clock timestamps and check times do not enter the request
generation. The [War Room reader](../war_room/team_checks.py) returns a bounded
projection. Rechecks bound to the displayed owner and token refresh the observation without
admitting another owner inquiry.

For an active unapproved Epic, [plan readiness](../epic/DESIGN.md#implementation-and-navigation)
joins the canonical plan, published architecture unit and current dependency
evidence. Exactly one current receipt establishes which role owes the other
receipt. Both current receipts establish a human approval wait. Missing
architecture, incomplete evidence, and unresolved prerequisites defer paid
execution. An overdue role inquiry names the registered checkout, canonical
plan revision, architecture unit, current counterpart receipt, exact role and
objective. Child delivery and consumed handoffs independently establish when an
exact closeout reconciliation receipt is due. That request binds branch/head,
original event byte ranges and their digests.

Under the lifecycle lock, the observer persists the original request before
the existing action router appends its inquiry. Restart rejoins the same
investigation and budget. The graph writer validates current material before
staging. Ordinary input has priority and can consume a queued copy without
staging it. An unchanged, unspent obligation can re-admit identical inquiry
bytes after a consumed copy. A live graph, staged input, unread copy, unknown
cursor or prior provider operation prevents a competing delivery. For Epic
planning, [the graph](../epic/graph.py) selects only the requested role and
[team_delivery_turn](team_delivery.py) rechecks the role and original material
before the provider adapter reserves the stable operation. An admitted inquiry
can resume from an old checkpoint after the evidence is re-read.

[record_team_delivery_restoration](incident_postcheck.py) independently reads
the original consumed inquiry and its current gate. For planning it requires
the original owner, plan, architecture unit, current counterpart evidence and
a current receipt for the requested role. The owner's checkout must still
descend from the observed head. Sign-off can commit receipt evidence without
changing the canonical plan. If approval comes first,
[`_observe_approved_epic_planning`](team_delivery.py) requires
[Workspace proof of the approval-only commit](../workspace/DESIGN.md#epic-approval-transition-proof),
then rereads both dependency-bound role receipts for the original revision and
architecture unit. A later approval queue event may still be unread. The
original inquiry must already be consumed, with an integer checkpoint cursor
at a known queue event boundary.
Changed or unavailable evidence leaves the action unverified. Closeout uses the [Workspace receipt validator](../workspace/DESIGN.md#revision-bound-reconciliation-receipt-authority)
and the original child handoffs. A finished investigation with an unresolved
obligation retains the original action and exhausts automatic allowance.
Independent restoration leaves human approval, delivery acceptance and
retirement under their own gates.

```mermaid
flowchart TD
    Poll[Planning cadence or review poll] --> Observe[Observe owner, queue and current gate]
    Observe --> Ledger[Persist progress and blocker]
    Ledger --> Gate{Exact obligation eligible?}
    Gate -->|Wait, rollback or unknown| Retain[Keep next observation and prerequisite]
    Gate -->|Overdue role or exact closeout receipt| Claim[Bind original request and budget]
    Claim --> Queue[Append stable inquiry]
    Queue -->|Writer restart| Claim
    Queue --> Fence[Recheck under graph writer]
    Fence -->|Ordinary input| Consumed[Advance cursor and retain original action]
    Fence -->|Changed or unavailable| Retain
    Fence -->|Current| Turn[Meter scoped owner turn]
    Consumed --> Approved
    Turn --> Approved{Epic approved before postcheck?}
    Approved -->|Yes| Transition[Prove the approval-only commit]
    Approved -->|No| Proof[Independently re-read original gate and receipt]
    Transition -->|Original plan and current architecture| Proof
    Transition -->|Changed or unavailable| Retain
    Proof -->|Unproved, same material, unspent| Claim
    Proof -->|Changed, unavailable or spent| Retain
    Proof -->|Proved| Restored[Record restoration]
```

The [native model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
link the queue handoff in `cascade-supervisor-components` and
`cascade-team-components`. Explore **Watchdog** for `cascade-watchdog-code`,
including the observation, progress clock, role fence and postcheck.
`cascade-workspace-code` links queue staging and the closeout receipt validator.
Verification covers [real-board Epic planning recovery](../../tests/watchdog/test_epic_planning_recovery.py),
[delivery observation and queue replay](../../tests/watchdog/test_team_delivery_check.py)
and [independent delivery receipts](../../tests/watchdog/test_team_delivery_receipt_journey.py).

When an accepted repair reaches `review_pending`, the publisher owns the
next step. [Queue staging](team_delivery.py) consumes its exact TaskMerged
receipt without starting another Lead and Architect cycle. Unrelated merges
and comments still reach the team. The [repair journey](../../tests/test_late_repair_convergence.py)
checks that the accepted repair retains budget for validation and publication.

## Direct-child supersession dispatch

[`dispatch_feature` and `dispatch_task`](dispatch.py) read the
[Board supersession generation](../board/DESIGN.md#direct-child-supersession-admission)
inside the tracking-root lifecycle lock, before activation, queue events or
provider boot. This applies to direct calls and candidates from the scheduler.
An admitted generation returns `child_supersession_admitted` with its request
ID. Unreadable evidence returns `supersession_evidence_unavailable`.
A dispatch that wins the lock first leaves an active document or execution
evidence that Board uses to preserve the work.

The [native Watchdog Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-watchdog-code`) connects both dispatch entries to the fence.
[Concurrency and restart tests](../../tests/board/test_child_supersession.py)
exercise direct entry at both tiers while an admitted child still appears in backlog.

## Dependent Feature retries

**REQ-WATCHDOG-STACK-001** requires the dependent checkout to contain
all prerequisite implementations when stacking is enabled. [Stack selection](../stacked_dispatch.py)
reads the named refs together and uses Git's independent heads to test coverage.
If several heads remain, it retries the comparison after walking back consecutive
single-parent `docs: relocate` commits on Feature branches. Each must delete
exactly one backlog card. The original ID, tier and parent must match the active
or completed Feature in its registered checkout under the same Epic.
A commit that also changes product files remains part of the ancestry proof.

Only the comparison uses those earlier revisions. If one branch covers the
stack, dispatch selects its current head. Otherwise [parallel stack selection](../DESIGN.md#unpublished-stacked-review-selection)
combines the actual Epic head and the published prerequisite commits.
[dispatch_feature](dispatch.py) records the resulting commit as the checkout
base. Missing revisions, a changed selection or a Git conflict stop activation
before a dependent checkout is created.

**DEC-WATCHDOG-STACK-001** records the observed branches and revisions with
the failed admission. The [automation sweep](../automation.py) rechecks
topology before repeating provider discovery for the same refusal. A changed
result returns to normal dispatch under the lifecycle lock. The waiting
Feature cannot prevent the sweep from considering independent work.

## Delivery replay

Under the lifecycle lock [dispatch_feature](dispatch.py) records the admitted
board, approval, dependency, review, provider and base evidence through
[record_dispatch_attempt](../feature/readiness_evidence.py). Repeated observations
with complete current identities retain the attempt ID. The existing stacked
selection binds the predecessor before checkout creation. [dispatch_task](dispatch.py)
checks parent, lease, retry attempt and planning gates before emitting work.
An active owner prevents a second boot. See `cascade-watchdog-code`.

## Stack publication recovery

[reconcile_team_delivery](team_delivery.py) rotates bounded owners. After checkout and writer checks, [_observe](team_delivery.py) in cascade-watchdog-code compares the unpublished stack snapshot with current local heads. For approved unpublished Epic closeout, it resolves the product trunk and tests its pinned commit against the clean owner HEAD with Git rev-list. Any incoming commit leaves reconciliation to the Epic owner through [guarded synchronization](../workspace/branch_synchronization.py). Only an owner head containing the observed base can resume admission. Drift yields a passive wait with the observed target and prerequisite. A fresh observation on the next sweep uses the original delivery gates. Execution and postcheck repeat the unpublished base check. Published Epics use their own review route, generation, accepted merge and target from the durable Epic snapshot. Boss can replay a completed receipt after restart without staging another owner turn.

In cascade-watchdog-code, [reconcile_open_review_health](../review_health.py) hands a merged Epic observation from either polling or manual Recheck to [wake_selected_review](../automation.py) before processing optional check evidence. Feature Recheck still records the evidence revision first. The wake consumes the registered row and normalized snapshot without advancing poll deadlines. Scheduled recovery uses the same Boss reconciler. A changed registration requires fresh observation unless the stored receipt proves the exact landing. Epic verification advances the observation generation, so replay checks its identity and generation before resuming event delivery.
