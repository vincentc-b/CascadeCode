# Task execution design

Purpose: run one bounded implementation team in an isolated worktree with supervised file, test, commit, and lifecycle tools. Interfaces are Task graph/boot/wiring, SWE MCP, path guards, action recovery, lifecycle locks, and execution views. Owns `REQ-TASK-001` (implementation stays in assigned scope) and `DEC-TASK-001` (green post-commit supervised validation gates delivery).

Evidence: source and test references are linked from the implementation, navigation, turn-lifecycle, and delivery-collaborator sections below.

## Resuming an interrupted Task

[Supervisor recovery](supervisor_recovery.py) records the incident and
reserves the resume under the lifecycle lock. After unlocking, `_kickoff`
uses the [existing background queue](../workspace/kickoff.py) for the
original Task. Both a health sweep and a Feature team can request recovery.
They receive the recovery decision without waiting for the coding turn.
The original dispatch and worktree survive. See the
[Watchdog requirement](../watchdog/DESIGN.md) `REQ-WATCHDOG-RECOVERY-TURN-001`.

## Feature review

**REQ-TASK-REVIEW-001**. In automated workspaces, the Feature owns review of
each proposed commit. [request_task_review](../feature/task_review.py) uses
the existing execution ledger and the Feature queue. An exhausted validation
retry or failed attempt also goes to the Feature. A failed attempt cannot be
accepted. Review consumes no SWE slot and has no operator approval step.

A refused mandatory repair launch produces no engineering work to review.
[The SWE runner](swe_turn.py) records `repair_blocked` without consuming a
revision, creating a replacement or starting another provider on restart.
[Execution views](execution.py) recognize the same refusal in legacy pending
reviews without rewriting the ledger. A real request for changes or replan
adds its persisted review ID to the paid operation identity. Repeating the
same decision cannot spend twice. All revisions share the original incident
limits. See the [launch and replay tests](../../tests/task/test_swe_turn.py).

**DEC-TASK-REVIEW-001**. [review_task](../feature/task_review.py) is an
owning Feature tool. The review ID distinguishes successive requests, even
for identical failures. Replaying a decision returns its saved result. An
accepted decision applies only to its validated pair. A later base or
implementation change goes through revalidation before review resumes.
The supervisor resumes a pending review from the ledger and queue after
restart, without relaunching the SWE.

A [wait for a sibling correction](../feature/task_review.py) keeps the
validated delivery in the queue and the Task in review. The [merge
sweep](../task_rollup.py) ignores unrelated head moves during that wait.
On integration, it supplies the Architect's checks and current Feature SHA
in the validation retry. The SWE reuses applicable findings, repeats the
affected checks and runs final validation on the current pair before acceptance.
The wait consumes no revision. Existing provider limits still apply.

**REQ-TASK-HANDOFF-001**. On a coding turn,
[augment_swe_prompt_with_work_context](swe_turn.py) gives the SWE the current
Task and its pinned Feature plan. These take precedence over older feedback.
A late `TeamMessage` during `reviewing` or `awaiting_merge` must preserve
the pending handoff.

**DEC-TASK-HANDOFF-001**. A message sent during validation can arrive after
the SWE has finished. [_swe_role_content](graph.py) checks the execution phase
and keeps that input in the checkpoint without invoking the provider. A later
`TaskChangesRequested` can resume coding with both the message and the
[clarified assignment](../feature/DESIGN.md#writing-and-clarifying-assignments).
See [`cascade-task-code`](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and [graph tests](../../tests/task/test_graph.py).

The first `automation.task_review_rounds` requests for changes (default two)
send feedback to the same Task. [swe_commit](git_tools.py) amends the
existing single implementation commit where possible. At a positive limit
the [Architect](../feature/DESIGN.md) may allow a validated original one
`focused_revision` for a remaining defect. This follows the same feedback
and fresh validation path. Another ordinary rejection
retires that attempt and mints a new Task with the original plan, skills,
dependencies and revised prompt. Outstanding dependents follow the replacement.
The replacement inherits the exhausted allowance. The Feature can use
`replan` with a different approach to resume that same child. A repeated
decision can neither create another child nor queue a second revision.
If the same validated Task commit and Feature base return after feedback or a replan,
automatic review pauses. The Feature retains the pending decision across
restart and can act on it when the prerequisite changes.
The rejected branch stays out of the Feature. [Rollup](../boss/rollup.py)
and [publication](../feature/publication.py) count the replacement as
required work. See the [lifecycle scenarios](../../tests/lifecycle/test_approval_to_rollup_scenario.py)
and [validation cases](../../tests/task/test_delivery_blocker_validation.py).

[The supervisor](../workspace/DESIGN.md) offers queued work to the owning
Feature after the coding checkpoint finishes. A busy team or changed commit
still goes through the existing delivery checks.

## Validation activity

**REQ-TASK-SCOPE-TESTS-001**. Keep routine validation local to the behavior
changed by the Task. The SWE can name the pytest targets that best exercise
the plan, including indirect effects and changes to shared code.

**DEC-TASK-SCOPE-TESTS-001**. [The runner](git_tools.py) honors an explicit
guarded command first, then the repository's `validation.command`. Otherwise
it compares the Task tree to the synchronized Feature base for final delivery
or to the Task starting revision during editing, including untracked files.
[Selection](../validation_command.py) uses changed pytest files and existing
tests named for changed Python modules. For JavaScript and CSS in a
module's `static/` folder, it also looks for matching pytest files in the
owning module's test directory. The SWE can choose specific pytest cases
when the dependency crosses modules. If nothing matches, the SWE chooses
a target in the same turn. Only an actual green run on the clean deliverable
can enter the queue. [Git tests](../../tests/task/test_git_tools.py) cover
selection, focused overrides and commit evidence.

**REQ-TASK-ACTIVITY-001**. [swe_run_tests](git_tools.py) brackets supervised
checks with [validation_activity](execution.py). A running execution records
its UTC start marker and the last elapsed duration measured with a monotonic
clock. The lifecycle lock covers only the writes. Cleanup checks the original
marker before updating an attempt. A delayed result cannot overwrite the next
attempt. The activity signal grants no delivery evidence. Only the existing
exact commit and base checks can authorize delivery.

**DEC-TASK-TOOL-ACTIVITY-001**. [The coding session](swe_turn.py) shares
observed tool counts and timestamps with the existing heartbeat. A matching
session start token protects the [execution record](execution.py) from late
updates. Check counts cover supervised validation. Tool counts cover the
provider's reported completions, including unsuccessful calls. Neither
measurement establishes correctness. Failed check counts stay with the
attempt even after a later pass resets the retry budget. Commands and output
stay out of the activity fields.

Atomic execution and [action](action_recovery.py) ledger replacements signal
[board subscribers](../board_changes.py) without waiting for a browser. A
missed notification cannot roll back the write or change retry eligibility.

**DEC-TASK-ACTIVITY-001**. Execution and recovery writers keep the atomic
ledger compact. A board read passes its existing execution and action snapshots
to [recovery_status](../feature/recovery.py). Dispatch and recovery commands
reread authority. See the [execution tests](../../tests/task/test_execution.py).

### Exact deterministic validation reuse

**REQ-TASK-VALIDATION-REUSE-001**. [`swe_run_tests`](git_tools.py) may reuse only
a complete passing result whose versioned identity exactly matches the current
Task id, clean committed source commit and tree, required Feature base, full
argv and selected scope, effective validation configuration and reuse policy,
the effective Python interpreter bytes behind either a Python command or
console-script shebang, bounded dependency manifests, the complete standard
library, and the admitted pytest dependency graph. The runner does not infer
dependency closure from source syntax because Python call bindings are dynamic.
It requires complete installed-distribution manifests and records each package
content identity with live size and filesystem change identity. The standard
library is bound by the installed Conda package manifest when present, with a
bounded byte-hash fallback for other interpreters. Missing manifests or members,
unavailable roots, external `PYTHONPATH` entries, and file/byte bound violations
make the identity unprovable and force ordinary physical execution without a
reusable receipt. All environment names and values are represented by a digest
rather than storing values as secrets. A dirty or absent deliverable never
receives a `final_validation` pair from reuse.

An eligible physical pytest process loads the source-pinned
[`validation_runtime`](validation_runtime.py) observer as `sitecustomize` during
interpreter startup, before pytest configuration and test collection. Python
bytecode is redirected to the per-run observer directory so ambient `.pyc`
files cannot become unproved inputs.
The irreversible, bounded audit hook and terminal module inventory report every
import origin, readable filesystem input, and filesystem-backed compile or exec
code origin observed in the pytest process without relying on filename suffixes.
Worktree paths are compared with the exact blob in the admitted commit. Ignored
or untracked code or data inputs, code loaded outside ordinary imports, and
symlinks that escape the worktree therefore make the run
ineligible. The same hook marks process
creation, system execution, fork, spawn, and exec boundaries ineligible because
the parent cannot prove descendant imports or executable behavior; it never
infers that behavior from the parent's inventory. The physical result remains
available, but a later request must run again. Other origins are compared with
the complete standard library, frozen pytest
distribution set, and runner-owned observer directory. A test-added path,
auto-loaded plugin, dynamically selected package, missing observation, or other
origin outside that boundary leaves the public green result intact but settles
the operation as ineligible. It cannot become a reusable pass or consume the
orphan/failure retry allowance. This runtime proof catches alias assignment and
other dynamic imports without maintaining a source-syntax exception list.

[`_validation_identity`](git_tools.py) recomputes every input before admission.
The `[validation]` configuration may set `reuse = false` or
`mandatory_fresh = true` for every command, list exact argv arrays in
`mandatory_fresh_commands`, or list matching argv members in
`mandatory_fresh_scopes`. Mandatory-fresh requests execute physically and do
not consult or create reusable receipts. The ordinary result shape and exact
Task/Feature final-validation pair are unchanged on a warm hit. Admission and
join recheck that the stored pair exactly equals the identity's Task id, source
commit and Feature base; a corrupt or mismatched green row is not reusable.

**REQ-TASK-VALIDATION-REUSE-002**.
[`admit_validation_operation`](execution.py) serializes receipt decisions with
the Task lifecycle lock. It stores the complete JSON-safe identity beside its
fingerprint in the existing execution ledger, joins a simultaneous live exact
operation, admits changed material separately, and retains at most 32 receipts.
A dead owner becomes an interrupted receipt before the existing three-attempt
validation limit admits recovery. [`settle_validation_operation`](execution.py)
uses atomic replacement and accepts only the reserved live operation. A failed,
partial, timed-out, interrupted, malformed or late result cannot become a
reusable pass. Restart rereads the same ledger; no process-local cache grants
authority.

**DEC-TASK-VALIDATION-REUSE-001**. Keep deterministic reuse at the supervised
Task runner and execution-ledger boundary. Review-validation receipts, required
forge checks and independent acceptance retain their separate identities and
coverage classes. This avoids a general cache service and keeps final delivery
authority at the existing clean-head pair.

```mermaid
flowchart TD
    R[Supervised request] --> I[Recompute current identity and clean head pair]
    I -->|unknown, dirty, or mandatory fresh| P[Run physical command]
    I -->|exact settled pass| H[Return stored ordinary result]
    I -->|same live operation| J[Join and read terminal result]
    I -->|changed or absent| A[Atomically reserve operation]
    A --> P
    P --> S{Complete green, current pair, all observed file inputs pinned, and no child execution?}
    S -->|yes| G[Atomically settle reusable pass]
    S -->|unknown input or process boundary| U[Settle ineligible; future calls run physically]
    S -->|non-green| F[Settle failed, timed out, or interrupted]
    J --> S2{Terminal receipt complete?}
    S2 -->|yes| H
    S2 -->|no| X[Return refusal or non-green result]
```

On restart, a settled exact pass follows `I → H`. A running receipt with a dead
owner follows `I → A → P` within the bounded attempt policy; its abandoned row
cannot be inferred green. Focused verification is in
[`test_validation_reuse.py`](../../tests/task/test_validation_reuse.py), with
the established public runner and activity behavior retained by
[`test_git_tools.py`](../../tests/task/test_git_tools.py) and
[`test_execution.py`](../../tests/task/test_execution.py). The native
[`cascade-task-code`](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
view links identity, admission and settlement to their real declarations.

## Attempt journey observations

**REQ-TASK-JOURNEY-001**. Each dispatched execution receives an opaque
`attempt_id` in addition to its monotonic attempt number. The execution ledger
retains at most 64 stage observations for the current attempt, 16 dispatch
observations and 16 completed attempt snapshots. The bounded detail reserves the
first observation for every stage reached and maintains one count/quality/overlap
summary per stage, so a long tool sequence cannot erase eligibility, queue,
session or provider evidence. The summaries are not added across overlap groups
or treated as elapsed journey time. An observation names its source, measured/estimated/unknown
quality, overlap group and elapsed time when known. Optional reason, owner,
next-action and configuration fingerprint fields are short strings; prompts,
command output, credentials and arbitrary provider payloads are not accepted.

[`record_stage_observation`](execution.py) checks both the attempt number and
opaque identity before appending. This makes delayed provider, session, command
or validator completions harmless after redispatch. [`stage_activity`](execution.py)
uses a process-local monotonic clock and never reconstructs a monotonic start
after restart. Historical or sessionless evidence with no valid endpoint is
`unknown`, not zero. The legacy session and validation aggregates remain for
existing consumers, while stage rows carry overlap provenance so they are not
summed as independent elapsed time.

[`journey_observations_enabled`](execution.py) is the narrow measurement
boundary. Journey observation is enabled by default and by the explicit
`CASCADE_TASK_JOURNEY_OBSERVATIONS=enabled` value. The explicit `disabled`
value suppresses additive dispatch, provider, tool/wrapper, validation-stage,
Git, review/merge and render observation work. It does not suppress the tool or
provider call, lifecycle and validation state, authorization checks, delivery
handoff, or immutable attempt fencing. Re-enabling observation after restart
therefore still rejects a completion carrying an earlier attempt identity.

[`invoke_tool`](graph.py) measures the registered tool call and its graph
checkpoint/message persistence separately. [`record_tool_observations`](execution.py)
attempt-fences both intervals and appends them in one ledger write. Provider
callbacks that report only completion retain an explicit
`provider_reported_completion_without_timing` unknown instead of inventing a
duration. Entering `awaiting_merge` starts review/merge wait evidence and reads
the bounded scheduler ledger once. A completed receipt owned by the current Task
attempt supplies estimated scheduler turnaround because its creation-to-terminal
interval may include queue wait. An active receipt remains unknown and is
reconciled in place after the scheduler durably records completion; scheduler
startup retries a missed callback. [`reconcile_render_completion`](execution.py)
requires the recorded operation fingerprint and attempt identity, including for
a terminal attempt archived before redispatch. It adjusts only the changed render
quality summary so aggregate counts remain authoritative when bounded detail has
been evicted. Task board projections remain read-only. A Task with no receipt is
explicitly `task_did_not_request_render`. The matched `short-clean`
scenario in
[`scenario-manifest.json`](../../docs/task_artifacts/task_061_001_001/scenario-manifest.json)
owns candidate overhead measurement. An isolated ledger-write microbenchmark
does not substitute for that matched delivery comparison.

**DEC-TASK-JOURNEY-001**. The lifecycle-root execution ledger remains the only
attempt authority. Successful dispatch promotes the latest bounded eligibility
observation into the new attempt; refusals do not create an attempt. Provider
turn, provider-wait, tool completion and validation observations use the same
writer. Current and prior attempts remain distinct across validation retry,
stall recovery and full redispatch.

```mermaid
stateDiagram-v2
    [*] --> Refused: eligibility refusal
    [*] --> Queued: eligible dispatch creates attempt_id
    Queued --> Running
    Running --> Running: bounded session/provider/tool/validation rows when enabled
    Running --> Running: delivery without additive rows when disabled
    Running --> Queued: same-attempt recovery
    Running --> Terminal: completion or failure
    Terminal --> Queued: redispatch creates a new attempt_id
    Running --> Running: late completion rejected when identity differs
```

Verification: [attempt journey tests](../../tests/task/test_execution.py) and
[graph integration tests](../../tests/task/test_graph.py) cover normal,
interrupted, retried, sessionless, tool/persistence, long-tool-history,
receipt/no-render, terminal restart reconciliation and late-completion paths. The native
[`cascade-task-code`](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
view links the measurement setting, dispatch, general stage and batched tool
writers to their real source declarations.

## Dispatch blockers


The execution ledger can hold a `dispatch_blocker` before the first Task
attempt. The Watchdog records the owning Feature, plan revision, material
generation, observed time, accountable role and required planning evidence.
The Task remains in its backlog lane until canonical admission succeeds.
`mark_queued` retains the previous record in attempt history and creates the
first actual execution lease only when dispatch succeeds.

Known gaps: minting and boot entry points require pinned-symbol validation against the reconstructed Code view.

`REQ-TASK-MODEL-001`: [`boot_task`](boot.py) validates the current accepted
selection after its parent-revision fence and before checkpoint seeding or the
`TaskActivated` event. The SWE model, reasoning, provider, and team Flex come
from the accepted record. Missing preference-era state, fingerprint drift, or a
conflict with mirrored concrete fields invokes the existing fail-closed Task
path and launches no provider; a supervised retry repeats the same checks.
The [integrated lifecycle scenario](../../tests/watchdog/test_accepted_selection_lifecycle.py)
checks the inherited SWE checkpoint and proves readiness-identity drift leaves
lifecycle evidence unchanged.

When the Feature SWE changes, [provider recovery](../DESIGN.md#provider-selection-recovery)
updates the Task document and any existing checkpoint between turns.
A backlog Task without a checkpoint reads the new selection at boot.
The update preserves the assignment, checkpointed queue offset and review history.

## Durable incident lineage and policy

`REQ-RECOVERY-BUDGET-001`: Every recovery action and material generation that
belongs to one original incident shares one durable, finite policy record. A
replacement or child action must cite an already-bound parent action; its own
identity cannot create another allowance. Ambiguous legacy consumption waits
for an owner decision. Exhaustion retains one escalation identity, and only an
independently authenticated, finite extension within trusted maxima can make
the record active again.

`DEC-RECOVERY-BUDGET-001`: Store versioned `incident_budgets` beside `actions`
in tracking-root `.cascade/executions.json`, using the existing lifecycle lock
and atomic replacement. The record keeps original admission time, action and
generation bindings, policy ID/version/defaults/maxima, consumption quality,
charged and in-flight totals, unique operation receipts, the live top-level
claim, append-only extension receipts, and the first exhaustion escalation.
The original admission time is the earliest valid durable action/attempt time;
missing or malformed legacy time requires an owner decision instead of renewing
the elapsed allowance. This avoids a generation-local counter and introduces no
scheduler or database.

[bind_incident_budget](incident_budget.py) verifies the current action incident
contract before anchoring an original identity. A new original identity must
equal its existing action identity; subsequent actions need both the original
identity and a parent already present in the binding list. The action incident
envelope carries `original_incident_id` separately from
`authoritative_generation`, so material evidence can change without resetting
the policy. [read_incident_budget](incident_budget.py) projects one record and
remaining allowance without creating state.

[extend_incident_budget](incident_budget.py) accepts the request-scoped
`AuthenticatedHuman` produced by the human-facing boundary, rejects the
recovering team's identity, hashes the complete extension facts into an
idempotent receipt, and enforces the trusted maxima. Actor text or action-owner
state is not extension authority. [record_incident_budget_exhaustion](incident_budget.py)
derives one stable escalation identity and retains its first reason across
replay and later extension.

[reserve_incident_operation](incident_budget.py) is the versioned operation-consumer
boundary. Under `task_lifecycle_lock` it verifies the bound current generation,
trusted policy version, accounting integrity, persisted transient backoff,
original elapsed deadline, a single live claim, operation serialization, and
charged plus reserved allowance in every dimension. Its admitted result carries
a bounded permit and durable receipt. Pending, exhausted, and owner-decision
results carry the policy version and any existing receipt; replay never returns
a new permit. Claim age is not proof of abandonment. A different live caller
waits, while proven-dead or uncertain work requires authoritative reconciliation.

[settle_incident_operation](incident_budget.py) removes the exact in-flight
reservation and adds actual known or estimated process attempts, paid turns,
process/model seconds, and known tokens exactly once. Interrupted or unknown
work charges at least its full reservation and retains the claim for reconciliation.
Elapsed time is measured from the original incident start rather than summed as
runtime. Nested provider, MCP, tool, and validator work reuse the top-level claim
but receive separate serialized receipts. A provider child must cite the live
parent operation identity; sharing the claim string alone grants no nesting
authority, and unrelated competitors wait. `claim_complete` releases that claim
only after its owner has settled the final operation.

```mermaid
flowchart TD
    A[Canonical action incident generation] --> B{Original or linked action?}
    B -->|original action identity| C[Create versioned incident budget]
    B -->|bound parent and original identity| D[Append action/generation binding]
    B -->|ambiguous lineage| W[Wait for owner decision]
    C --> L{Origin and legacy usage known?}
    L -->|yes or no attempts| Active[Active finite policy]
    L -->|missing or malformed| W
    Active --> R{Atomic operation reservation}
    R -->|bounded permit| S[Serialized launch and exact settlement]
    R -->|live owner or backoff| P[Pending with existing receipt]
    R -->|ambiguous or corrupt| W
    S -->|interrupted or unknown| W
    S -->|allowance remains| Active
    S -->|deadline or cumulative limit| X[One durable exhaustion escalation]
    X --> E{Authenticated independent extension within maxima?}
    E -->|yes| Active
    E -->|no| X
```

The record meters both process work and paid provider work; this component does
not itself launch a provider turn. The Agent boundary's
[admit_provider_turn / settle_provider_turn](../agent/provider_metering.py)
uses the same operation API immediately around physical provider dispatch.
A completed provider call uses the measured local duration, rounded up to
whole seconds, even when token counts are missing. Unknown token usage keeps
the token reservation. A five-minute reservation can therefore settle at
13 seconds for a short call or above five minutes when a call overruns.
[Provider recovery tests](../../tests/agent/test_provider_recovery_contract.py)
cover both cases. The lifecycle
flock serializes ledger mutation across local processes; permits bound allowance
but do not claim operating-system, network, or remote-provider isolation.
Unknown legacy use is marked unavailable rather than inferred, and caller-
supplied legacy totals alone cannot establish trusted historical accounting.
Focused temporary-repository verification is in
[`tests/task/test_incident_budget.py`](../../tests/task/test_incident_budget.py).

Review publication is a concrete consumer of this API. Its material generation
contains exact source and target heads, prospective result commit/tree, review
URL/identity/generation, the approved validation profile and command, coverage
class, policy owner and approval revision, finite timeout and attempt budget,
budget policy ID/version, and effective interpreter digest, dependency bytes and
import roots. Material admission cannot increase `attempt_bound`. Candidate
feasibility and its physical board are established before reservation. Before a
real validator process starts,
the Teams component reserves one tool attempt and the configured worst-case
process runtime under the original incident and stable top-level publication
claim. The validator carries a distinct operation receipt and settles on success,
red result, launch error, timeout, or interruption. Each receipt retains the
JSON-safe launch `attributes`; a validator nested under a provider operation uses
`attributes.parent_operation_id` to bind that exact parent and claim. For a
`review_validator` whose original action is `review_rebase`, the same receipt also
stores `material_fingerprint` for the admitted source tree, command, timeout,
policy and runtime identity together with the complete immutable JSON-safe
`exact_validation_material`. A deterministic failure fences that exact material
across restart and A–B–A cycles. A different source SHA, including an empty commit,
is new material and can
reserve only the original incident's remaining allowance; numerical exhaustion
still requires an independent finite extension. A legacy deterministic
`review_rebase` validator receipt without a verified fingerprint fails closed
after restart. Validators linked to non-`review_rebase` owner actions retain their
parent/claim attributes but receive no material exception, so deterministic
failure conservatively exhausts the whole incident. A normal success settles the
same receipt without a retry fence. Transient failure uses the ledger's persisted
5-second then 10-second jittered backoff and three-operation ceiling. Unknown
classification waits for owner reconciliation. Extensions keep all prior
attempts, decisions, charges and the first escalation.

The Teams publication owner attaches the settled receipt identity to the matching
review generation. Boss acceptance and Watchdog's later repair postcheck call the
same `match_review_validation_receipt` reader through the review adapter; neither
creates a new operation or allowance. Duplicate callbacks and restart reuse a
settled green, preserve a deterministic-red fence, and fail closed on legacy,
in-flight, changed-generation or incomplete evidence. Task continues to own
admission and charging; forge acceptance and merged-revision CI remain separate.

Profile resolution and feasibility do not grant allowance: the executable and
working directory must exist, then `reserve_incident_operation` must issue the
matching live receipt. Command or timeout drift after reservation refuses before
spawn. Task validation, review publication validation and Epic product acceptance
remain distinct coverage classes.

The Task gate exposes paid-turn and model/token dimensions to the Agent-owned
consumer. Provider receipts retain provider/model/invocation identity and explicit
validated launch-route attribution for direct, manual, periodic, audit, briefing,
provider-switch, parent and replacement-action entry points, plus explicit
known, estimated or unavailable token evidence in each operation observation;
cached input is not added to known input plus output. Interrupted provider work
retains its complete reservation. Review publication does not itself meter those
turns. The full Task validation gate remains separate from repository review
validation, and Epic product acceptance remains a later lifecycle obligation.



## Action evidence and transcript boundary

`REQ-TASK-RECOVERY-EVIDENCE-001`: An attempt's claim, number and outcome belong
to the action ledger under `task_lifecycle_lock`. A recovery display cannot grant
repair authority or treat an attempt result as independent incident verification.

`DEC-TASK-RECOVERY-EVIDENCE-001`: Reuse the tracking-root
`.cascade/executions.json` action records and atomic replacement boundary.
The [action implementation](action_recovery.py) exposes
`acknowledge_team_recovery` (timestamp the matching routed owner),
`_claim_resume_attempt` (append an open attempt and claim),
`record_action_checkpoint` (idempotent per-attempt checkpoint), and
`finalize_attempt` (outcome, classification, completion time and claim release).
Each material write appends a schema-v1 receipt with the action generation,
affected work, attempt/claim identity and a monotonic action-local sequence in
the same atomic replacement. `resume_action` commits `execution_started` only
after preflight succeeds and before it releases the lifecycle critical section
for the executor. `resume_action` registers an ephemeral live token projected by
`_executor_live_identity` before handing that committed start to the progress
publisher, then retains the token through the actual executor call. The token
matches the worker runtime/process generation and the receipt's exact graph,
action generation, attempt and claim. It expires within 30 seconds unless a
matching registered worker refreshes it, ends earlier with claim expiry, and is
invalid immediately after executor exit or observed worker death/restart.
Unknown, legacy, inaccessible, expired or mismatched identity never establishes
execution. These observations cannot reclaim a claim, change retry policy, or
replace the durable start/outcome receipts. A refusal instead commits `preflight_refused` and never
constitutes execution evidence. Review-publication claims also bind process
identity; other claims do not universally contain that proof.
The ledger remains monolithic: every transition loads and atomically replaces
the complete JSON document, so write cost grows with retained actions and
receipts. The notification fast path does not make source writes byte-bounded.

```mermaid
flowchart LR
    Request[Durable routing marker] --> Ack[Owner acknowledgement]
    Ack --> Claim[Locked eligible attempt and claim write]
    Claim --> Preflight{Preflight}
    Preflight -->|allowed| Start[Commit execution-start receipt]
    Start --> Token[Register exact executor live token]
    Token --> Notify[After-lock best-effort notification]
    Notify --> Execute[Executor outside claim critical section]
    Execute --> EndToken[Remove token on executor exit]
    Preflight -->|refused| Finalize[Persist failed outcome]
    Execute --> Checkpoint[Persist attempt checkpoints]
    Checkpoint --> Finalize
    Execute -->|process interruption| Open[Retained open attempt and claim]
    Open --> Reconcile[Owner-specific restart reconciliation]
    Finalize --> Verify[Separate authoritative incident postcheck]
```

The [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and `cascade-task-code` in the [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
expose these functions beneath `cascade-team-components`. Receipts remain in the
authoritative action record after transcript acknowledgement and continue to be
the source evidence. The after-lock publisher notification carries the committed
receipt and snapshot to the owning Epic/Feature transcript before progress
references are published; it may be missed or fail and never changes repair
authority or outcome. Restart consumers replay the retained sequence and the
receipt-keyed graph index returns the same message. The [War Room design](../war_room/DESIGN.md#recovery-summaries-and-planning-transcripts)
owns current presentation limits; [Watchdog](../watchdog/DESIGN.md#recovery-admission-and-active-path-authority)
owns independent verification. [Action recovery tests](../../tests/task/test_action_recovery.py)
exercise claim races, persisted attempts, checkpoints and restart behavior.
[Transition receipt tests](../../tests/task/test_transition_receipts.py) cover
missed notification, concurrent action writes, generation/attempt identity,
preflight refusal and a held executor whose start is visible before completion.
[Live observation tests](../../tests/workspace/test_live_observations.py)
cover held execution, exact matching, expiry, inaccessible/dead processes and
worker generation changes.

The Watchdog-owned [current progress publisher](../watchdog/DESIGN.md#current-recovery-progress-publication)
consumes these receipts after commit and by restart replay. Its SQLite index is
derived and disposable: it does not replace `executions.json`, allocate claims,
or authorize a retry. Consequently an enqueue, `mutation_ready`, execution-start
receipt, successful attempt, or completed publication remains evidence of only
that transition; none establishes verified resolution without the independent
same-generation postcheck.

## Interrupted review publication attempts

`REQ-TASK-CHECK-BUDGET-001`: A mandatory review failure binds an existing
action-generation to its Task-owned cumulative incident budget before the
owner queue event. Epic review resolution uses its original `review_rebase`
action; Feature uses a stable `review_repair_validation` anchor linked by its
repair receipt. [`_mandatory_repair_turn`](../agent/graph_turn.py) resolves the
canonical action for an owning team event and constructs an
`IncidentProviderTurn`; [`_mandatory_child_turn`](swe_turn.py) binds the
reserved repair Task to that same allowance using its durable attempt,
validation retry and any review decision that returned the work. Both entry points require a fresh actionable
persisted observation. An expired observation cannot launch a paid turn.
A forward Epic target refresh or a rerun of the same failing obligation
retains the same budget and claim. Local validation consumes tool allowance.
Polling and push discovery spend no provider turns. A confirmed target
race preserves its physical attempt number and the charge for any completed
validation. It does not consume the separate engineering failure limit. The provider boundary reserves the operation before
launch. Identical operation identities, missing current evidence, backoff,
live claims and exhausted allowance cannot mint new paid turns. The same
claim is used by the exact review validator and guarded publication; an
independently verified passing check is not final delivery evidence.
The [native Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
`cascade-task-code` links the reserved-child admission to the Agent provider gate.
Verification: [owner dispatch scenarios](../../tests/test_review_health.py),
[reserved-child journey](../../tests/test_late_repair_convergence.py) and
[incident accounting](../../tests/task/test_incident_budget.py).


Scoped Feature publication without an existing incident budget creates one
stable `review_repair_validation` accounting action for the admitted repair
generation. It uses the same exact-material admission, reservation, matching
green receipt, deterministic-failure fence and cumulative allowance as review
rebase. Existing linked budgets and claims are reused rather than reset.
The accounting action is completed only after the leased publication and
generation receipt have been recorded; repair verification remains independent.

Review-rebase attempts claimed through `resume_action` additionally persist the
owning process identity. `reconcile_abandoned_review_publications` runs before the
watchdog reads team boards, so a malformed conflict resolution cannot hide a dead
publication owner. Under the existing reentrant lifecycle lock it verifies death,
enqueues a claim-specific `BranchActionRecoveryRequested` before committing the
state transition, and closes the unfinished attempt as `owner_decision`. Replay
checks the stable event identity. Completed attempt history is preserved and the
same logical action is reused. Live, inaccessible and legacy-unidentified owners
are not reclaimed. This path does not retry Git or assert that a local merge commit
was published. [Publication recovery](../team_review_recovery.py) independently
checks the source checkpoint, validation and live PR before any retry.
After the [publication reconciler](../team_review_recovery.py) verifies the
remote pair, checkpoint and exact validation receipt,
[`record_observed_review_publication`](action_recovery.py) saves completion
on the original action even if the watchdog already returned the attempt
to its owner. A reload must show that completion without another attempt,
validation or push. The [restart tests](../../tests/test_review_rebase.py)
exercise both orderings in `cascade-task-code`.
See `cascade/DESIGN.md` for publication validation and timeout requirements.


## Implementation and navigation

The [C4 team view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) has key
`cascade-team-components`; the parent view is `cascade-supervisor-components`.
See the [cross-team execution diagram](../DESIGN.md#team-execution).
This team is a checkpointed LangGraph, not a separate operating-system service.
The SWE executes within the supervisor's bounded turn lifecycle.

```mermaid
flowchart LR
    Boot["boot.py: activation"] --> Graph["graph.py: ensure_task_graph"]
    Wiring["wiring.py: role execution"] --> Graph
    Graph --> State["state.py: graph state"]
    Graph --> Registry["registry.py: scoped tools"]
    Graph <--> Checkpoint["checkpoint.py: SQLite saver"]
    Graph --> Runtime["agent runtime / provider turn"]
```

| Implementation | Responsibility |
|---|---|
| [boot.py](boot.py) | Seeds activation context and model selections. |
| [graph.py](graph.py) | Compiles the graph, ingests events, and executes role turns. |
| [state.py](state.py) | Defines checkpointed role, message, and queue state. |
| [checkpoint.py](checkpoint.py) | SQLite state under `.cascade/checkpoints/<work-id>.sqlite`; thread ID is the work ID. |
| [registry.py](registry.py) and [wiring.py](wiring.py) | [SWE tools](swe_mcp.py) cover scoped file access, commit, supervised validation, failure handoff, messages to the Feature and reads of related evidence and architecture requests. The [provider tests](../../tests/agent/test_swe_turn.py) verify the exact Cursor tool set and CLI host. |
| [role skills](../watchdog/role_skills.py) | Resolves the default playbooks, including design authoring/review. |

## Turn lifecycle

```mermaid
flowchart LR
    Start --> Ingest
    Ingest --> Input{Late TeamMessage during review or merge?}
    Input -->|yes| Context[Save context and preserve the handoff]
    Context --> End
    Input -->|no| Turn[Check turn eligibility]
    Turn -->|admitted| Plan[Read current Task and pinned Feature]
    Plan --> SWE
    Turn -->|blocked| End
    SWE --> End
    End["End of this invocation"]
```

Ending an invocation does not mean the work item is complete. Later events resume
the work's graph state. Queue offsets prevent already consumed events from being
treated as new input. Checkpoints retain execution context; Markdown work state,
Git history, and durable action receipts remain the delivery evidence.

Dispatch pins the Feature plan in the Task and `TaskDispatched` event before
cutting the execution branch. The boot hook verifies the dispatched parent
revision and task/feature identities; a later sibling mint does not invalidate
a valid dispatched pin. Task wiring loads the role skills and transitions the
worktree from `booting` to `coding`. Both direct kickoff and queued delivery
refuse to start a Task that is not active or whose run is still booting. The
scripted-provider recovery tests install these same boot hooks instead of
bypassing the gate.

Provider failures, tool authorization failures, and blocked review gates do not
authorize advancing lifecycle state. Recovery inspects durable state and the
preserved worktree before resuming the owning team. See
[shared supervision](../team_supervision.py) and
[branch recovery](../team_branch_recovery.py).
An incident-related SWE turn carries the original incident, claim and unique
provider-operation identity through the shared Agent runner; missing or refused
budget admission launches no provider.

Verification: [graph and lifecycle tests](../../tests/task/).

Task graphs use one SWE node. Automated delivery requires supervised validation, [Architect acceptance](#feature-review) and the [integration checks](../task_rollup.py). Checkpoint cleanup is explicit in [checkpoint.py](checkpoint.py).

Libraries, provider/MCP wiring, and the precise sandbox boundaries are described in [Team libraries, wiring, and isolation](../DESIGN.md#team-libraries-wiring-and-isolation).

The integrated Structurizr code view is `cascade-task-code`. From the supervisor components view, Explore **Task team**; select a code node for its pinned source. This view is the navigable implementation structure; the diagrams above supplement it with lifecycle context.

## Durable delivery collaborators

`cascade-task-code` exposes [resume_action](action_recovery.py),
[_record_execution_start](action_recovery.py),
[_append_action_transition](action_recovery.py), the after-lock notification
boundary, and the incident
budget lineage/reserve/settle/read/extension/escalation entry points in
[incident_budget.py](incident_budget.py),
[queue_task_merge](../task_rollup.py),
[execution_lease_is_live and execution_view](execution.py), and [swe_run_tests](git_tools.py)
alongside the graph and tool registry.
The action ledger in tracking-root `.cascade/executions.json` preserves attempts,
claims and final validation evidence across worker restart. A Task contract
revision can create a ledger entry before dispatch. Execution views preserve
that revision history and report idle health until execution evidence appears.
Once a Task is queued or running, the heartbeat drives its health. War Room
uses the backlog status for an idle Task in the backlog.
Recovery retains the
Task identity and checks live execution ownership. [Boss](../boss/DESIGN.md#delivery-and-closeout)
consumes the validated source/target pair; [Workspace](../workspace/DESIGN.md#work-ownership-and-retirement)
checks the receiving parent. Source or target movement requires the supervised
validation workflow, not a manually edited queue record.
When a current repair action owns the Task, the queued delivery metadata also
stores that action ID, generation, and Feature ID. This joins the exact green
pair to its repair obligation without changing the stable queued-action ID.
The queue persists and binds the original incident budget before advertising the
scheduling index, so a first merge refusal cannot become ambiguous legacy use.
It advances a matching repair receipt to `delivery_pending`.
[`completed_repair_delivery`](../task_rollup.py) joins the canonical completed
child, the queued validation pair, the repair introduction ancestry and the
`TaskMerged` event naming the exact Feature merge. For an explicitly linked repair child, the merge must contain the tested
source and base as its ordered parents on the delivery history. For the original
queued Task admitted after validation, the Feature's
[late-admission authority](../feature/DESIGN.md#delivered-repair-and-publication-recovery)
supplies the exact admissible target parent. The tested source and this parent
must be the ordered merge parents, including a lifecycle-only cleanup when the
event records that cleanup. The immutable validation remains on the queue
action. The Feature receipt carries the generation link without changing queue
metadata. The ordinary supervisor completion sweep can recover the receipt after the
original merge has settled.
A merge event or completed status alone cannot authorize repair publication.
Implementation and independently assigned verifier Tasks carry distinct IDs
and queue validation pairs for the same repair generation. The Feature-owned
[verifier material gate](../feature/DESIGN.md#delivered-repair-and-publication-recovery)
uses this exact merge proof to recheck the verifier's implementation base and
its delivered candidate. A green implementation pair cannot fill the verifier
slot.
The [Feature receipt consumer](../feature/DESIGN.md#delivered-repair-and-publication-recovery)
persists that historical join before history normalization may replace the
Task commits. The scheduler can reconcile a completed child even after its
queue index entry is removed. A later mismatch retains the completed child and
the original action history.

`ParentLifecycleMismatch` is stored additively on that same queued action when
the Boss merge gate returns `not_active` for a completed Feature. Its
`authoritative_generation` fingerprints the registered owner and parent status,
delivery/repair identities, tested source/target pair, current review record,
approval/comment/dependency gates and execution lease. The first refusal remains
an immutable attempt. Before any later merge claim,
[retry_pending_task_merges](../task_rollup.py) recomputes the generation; an
unchanged observation performs no merge, turn, message or publication. A live
Task/Feature turn and `busy` remain scheduling waits and spend no attempt.
[rearm_clean_target_task_action](action_recovery.py) permits a legacy terminal
dirty-target refusal to resume only with the original exact validation, matching
refusal heads and a clean receiving checkout. The action records the clean-target
recheck without removing earlier attempts. The [shared delivery contract](../DESIGN.md#delivery-and-review-boundaries)
owns the pre-attempt wait; an unrelated terminal refusal is not rearmed.
The Task boundary supplies the preserved validation pair and completed delivery
action to the Watchdog postcheck. It does not treat a request, worker completion,
or local status move as verification; original action and incident history remain
inspectable after authoritative resolution.

`REQ-TASK-DELIVERY-003`. An upstream PR problem belongs to that Feature team.
Local Task delivery on a dependent branch proceeds independently while the
owning Feature monitors the stack.

`DEC-TASK-DELIVERY-003`. [record_upstream_review_observation](../task_rollup.py)
keeps the Watchdog's observations on the existing queued action for diagnostics.
Only direct dependents of the reviewed Feature in the same Epic receive them.
[Queued delivery tests](../../tests/task/test_rollup_queue.py) verify that
observations leave local delivery available.

`REQ-TASK-DELIVERY-002`: A queued delivery is valid only for its exact Task
source and Feature target heads. [retry_pending_task_merges](../task_rollup.py)
uses branch synchronization before
[_request_delivery_revalidation](../task_rollup.py) withdraws stale scheduling,
records the replacement pair, and queues the original Task for supervised final
validation. The old validation and every action attempt remain in the ledger;
only a later green result may replace the current queue evidence. The retry
event precedes the queued execution projection. If execution stops between
those durable writes, replay of the exact replacement pair restores the queued
phase without appending another event or consuming an action attempt, then
withdraws the stale merge schedule.
On successful resume, `_resume_queued_merge` retains the parent identity read
before the lifecycle move and records source/target metadata from the queued
validation receipt. It does not reopen the Task through a request-local board
snapshot that can still name the pre-move active path. Blocker reconciliation
uses that retained parent and skips a post-move Task read when the parent has no
matching delivery blocker. If a stale snapshot prevents matching-blocker cleanup
after the durable merge, the ordinary Watchdog health sweep replays that
independent cleanup without replaying the action. Boss separately synchronizes
an intentional physical trunk copy after the authoritative owner card completes.
Before Git integration, [merge_task_branch](../boss/merge.py) rechecks the
canonical merged-board Feature and requires its exact active column. This keeps a
historical product-side document in a split project from authorizing delivery
after the tracking owner has completed the parent.

[Task checkout retirement](worktree.py) leaves the local branch available
through Feature integration. After Epic closure, [Workspace](../workspace/epic_cleanup.py)
can retry the same clean checkout removal for a registered Task whose original
commits were normalized during publication. The Task must belong to the
closed Epic on trunk. A live execution lease or local edits preserve the
checkout. The [cleanup tests](../../tests/workspace/test_epic_cleanup.py)
cover retry and recovery of the original commit.

```mermaid
flowchart LR
    Queue[Queued Task action + green pair] --> Compare[Read source and target heads]
    Compare -->|exact| Repeat{Same delivery after feedback or replan?}
    Review -->|wait for correction| Wait[Hold validated pair]
    Wait -->|named sibling integrated| Sync
    Repeat -->|yes| Hold[Wait for explicit Feature decision]
    Hold --> Review{Feature review}
    Repeat -->|no| Review
    Review -->|accept| Merge[Merge into Feature]
    Merge --> Checkout[Release clean checkout and keep branch]
    Checkout -.->|Epic closes| Archive[Move idle branch tip to a recovery ref]
    Review -->|revise| Feedback[Return feedback to SWE]
    Review -->|one focused correction on validated original at positive limit| Feedback
    Review -->|ordinary rejection at limit| Replace[One replacement with revised prompt]
    Replace --> Retry
    Review -->|replan replacement| Feedback
    Feedback --> Retry
    Compare -->|moved| Sync[Guarded branch synchronization]
    Sync -->|refused| Retain[Retain checkout, action and old evidence]
    Sync -->|clean| Retry[Queue exact replacement pair for supervised tests]
    Retry -->|green| Queue
    Retry -->|red| Retain
    Retry -->|interrupted after event| Replay[Restore queued execution phase]
    Replay --> Retry
```

The [team delivery check](../watchdog/DESIGN.md#periodic-team-delivery-observation)
uses the existing action and incident-budget collaborators in
`cascade-task-code`, even though its accountable owner is an Epic or Feature.
One durable recovery inquiry binds its original action ID and evidence; a stable
provider operation per role shares the same finite allowance and replay
refuses another physical launch. An unsuccessful settled owner investigation
retains its original escalation rather than starting another incident while
the receipt remains unproved. Task validation and merge authority are unchanged.

## Operator decision ledger

`REQ-TASK-OPERATOR-001` requires an immutable presentation and at most one
authenticated answer for the original action and material generation.
[record_operator_request](operator_decisions.py) derives a stable request ID
from that pair and the action’s generation history, then fences the canonical
action owner and any assigned role.
Presentation includes the objective, affected IDs, opaque evidence reference,
decision, choice labels and consequences, text limit and optional justified
recommendation. Evidence references identify artifacts resolved by the owning
service. They carry no filesystem or network access authority.

`DEC-TASK-OPERATOR-001` stores these rows on the original action in
`executions.json`, the same ledger used by
[record_owner_decision and record_owner_resolution](action_recovery.py) for
semantic team decisions. [record_operator_answer](operator_decisions.py)
compares request identity, material generation and the exact displayed evidence.
It serializes choice or text validation, principal, answer and dispatch identity
under the existing lifecycle lock and atomic replacement. A concurrent
different submission receives a conflict. An identical submission can recover
its persisted answer. A new generation keeps prior rows available as history.
Saving the answer leaves the original incident, claims and attempt accounting
intact. [capture_and_route_action_failure](action_recovery.py) refreshes a
Watchdog team delivery action's generation in the same write as its routed
evidence. A later graph acknowledgement changes delivery evidence while the
material generation remains stable. The provider reservation rechecks the
answer's current generation and role before charging the original allowance.

[read_operator_decisions](operator_decisions.py) provides up to 20 rows from an
8 MiB bounded atomic read, filtered by owner and optionally by action and
request. Saved input, queue acknowledgement and provider outcome are separate
evidence. The independent Watchdog postcheck owns restoration. See
[Workspace replay](../workspace/DESIGN.md#operator-decision-delivery) and
`cascade-task-code` in the [native views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).

## Execution evidence for supersession

[`execution_view`](execution.py) reads the tracking-root execution ledger under
the lifecycle lock. [Board admission](../board/DESIGN.md#direct-child-supersession-admission)
uses existing Task execution evidence as a prerequisite to preserve started
work. [Watchdog dispatch](../watchdog/DESIGN.md#direct-child-supersession-dispatch)
checks the durable admission before launching or retrying a Task. The
[native Task Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-task-code`) anchors the execution reader.
[Integration tests](../../tests/board/test_child_supersession.py) cover the
dispatch race and an unstarted Task with a provisioned checkout.

### Scoped playbooks at boot

[Feature minting](../feature/mint.py) records the assigned skill paths in the
Task document. [`boot_task_wired`](wiring.py) uses the admitted Task worktree.
[`refresh_task_playbooks`](wiring.py) supplies that checkout and the Task
assignment to [`load_role_skills_context`](../watchdog/role_skills.py).
Watchdog owns default selection and path validation under
[`REQ-WATCHDOG-SKILLS-001`](../watchdog/DESIGN.md#architecture-authoring-skill-delivery).

```mermaid
flowchart LR
    A[Task metadata and admitted checkout] --> B[Resolve SWE playbooks from Task worktree]
    R[Restart or corrective turn] --> H{Eligible execution?}
    H -->|Live lease or integration pending at restart| S[Skip restoration]
    H -->|Eligible| B
    B -->|Missing, escaping or unreadable file| F[Record Task failure]
    B -->|Validated path and text| C[Read graph checkpoint]
    C -->|Empty| D[Seed playbooks and recovered queue offset]
    C -->|Existing| E[Update playbooks in place]
    D --> G[Enter coding]
    E --> G
```

[`apply_skill_playbooks`](skills_context.py) addresses the graph by Task ID.
Boot, eligible restoration and admitted corrective turns refresh playbooks
from the Task checkout while preserving other checkpoint fields, including the
queue cursor. The graph checkpoint, board, and execution lease are addressed
through the supervisor root. An invalid or unreadable playbook fails the Task
through its normal failure lifecycle before SWE continuation. A checkpoint containing the playbook establishes what guidance was
loaded. Execution and rendered results require their own work evidence.

[load_skills_context](skills_context.py) reads validated paths and text.
[augment_swe_prompt_with_skill_paths](swe_turn.py) reads the checkpoint entries
into the SWE prompt. [restore_active_task_runs](wiring.py) recreates active
TaskRun records after supervisor restart, preserving the Task assignment
from metadata and skipping deliveries already awaiting integration or
owned by a live executor. Eligible runs reload the files and update the
checkpoint before entering coding. The checkpoint remains the persistent store for
loaded playbook text. See [Watchdog skill resolution](../watchdog/DESIGN.md#architecture-authoring-skill-delivery).

The [Task Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-task-code`) connects the boot hook, playbook writer and graph.
[Checkpoint scenarios](../../tests/task/test_skills_context.py) and
[path validation scenarios](../../tests/watchdog/test_skills.py) cover these boundaries.

## Task validation timing

**REQ-TASK-TIMING-001** keeps monotonic subprocess duration and preflight
duration separate per execution attempt. [Execution](execution.py) records
the check count, last duration, cumulative duration and measured setup on the
existing completion write. Setup starts at entry to [swe_run_tests](git_tools.py)
and includes synchronization, evidence preparation and entry into the timing
context. The command interval includes subprocess launch and output capture.
Neither interval establishes a successful result. A late completion cannot
write its timing to a replacement attempt. Merge wait begins when the worker
hands off or a refusal first blocks integration.

**DEC-TASK-TIMING-001** uses a single Git history walk for deliverable
discovery. Non-merge commits retain reverse history order. NUL-separated
names keep unusual filenames distinct from commit boundaries. The runner
still checks the clean tree, Task head and Feature base immediately before
validation. Timing carries no authorization to reuse passing tests.

```mermaid
sequenceDiagram
    participant S as SWE tool
    participant G as Git
    participant E as Execution ledger
    participant P as Test command
    S->>G: Check worktree and synchronize Feature
    S->>G: Inspect deliverable history and pin both heads
    S->>E: Record active check
    S->>P: Execute checks
    P-->>S: Exit or interruption
    S->>E: Record command and setup if the attempt still owns the check
    alt Passing committed delivery
        S->>E: Queue delivery and begin merge wait through result handler
    else Failure or missing evidence
        S->>E: Retain failure or request fresh validation
    end
```

The first queue timestamp survives retries within one attempt. When a
checkout or approval refusal precedes dispatch, the next attempt retains
the first observation of that blocker. This measures only the observed wait.
The [SWE session](../workspace/in_flight_turn_watchdog.py) includes tool calls.
A matching context exit records elapsed time and count on the existing
cleanup write. Missing or interrupted contexts cannot prove a full session.
The session entry also persists a bounded provider-configuration fingerprint
over the selected provider, model, reasoning level and Flex mode. This supports
provider grouping but cannot establish timing comparability by itself: matched
statistics additionally require an explicit scenario, input and environment
identity. Historical attempts without that identity remain inspectable with
unknown comparability. A repair turn that changes provider configuration within
one attempt is labeled mixed instead of replacing the original fingerprint.

The lifecycle root's `.cascade/executions.json` is the attempt ledger.
[`mark_queued`](execution.py), [`mark_running`](execution.py), validation
activity and [`execution_views`](execution.py) preserve attempt numbers and
bounded history across a fresh dispatch. The [supervisor dispatch](../watchdog/dispatch.py)
owns eligibility and pre-dispatch refusal; the Task ledger owns observed
execution intervals. A restart reads the persisted record and rechecks its
owner before a late completion can update it. Durations from different clocks
or overlapping stages are independent observations, not additive parts of a
wall-clock total. The `cascade-task-code` view in the [architecture model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links these entry points to the Task component.

Render evidence uses the scheduler operation identity as its restart-stable
fingerprint. A pending receipt is retained as unknown and reconciled in place
when that same operation reaches a terminal status, preserving one observation
and one aggregate count across process restarts. The interval from scheduler
creation to terminal update is estimated scheduler turnaround because it may
include queue wait; it is not represented as measured renderer execution.

## Stack publication recovery

[publication_task_receipts](action_recovery.py) reads queued merge final validation under one lifecycle lock in cascade-task-code. A completed queued merge must supply exactly its Task ID, deliverable SHA and Feature base SHA. Missing or malformed evidence rejects the entire batch without changing attempts or rearming delivery. [reconcile_completed_task_delivery](action_recovery.py) retains the queue metadata and attempts when closing an obsolete blocker.

The queued merge action is the persistent handoff to the owning Feature; its
final validation pair is not a record of which Task acceptance criteria passed.
[`swe_run_tests`](git_tools.py) binds supervised checks to committed source and
base before the delivery handoff. Restart reads the original action and its
unchanged evidence under the lifecycle lock. The [Feature publication boundary](../feature/DESIGN.md#task-receipts-and-publication-boundary)
consumes this identity and checks the integrated branch separately.
