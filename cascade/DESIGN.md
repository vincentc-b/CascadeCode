# Cascade package design

Purpose: expose the Python package and CLI composition root for repository-local delivery. Interfaces are `cascade.cli` and the domain packages below. Owns `REQ-CASCADE-001` (one local composition root) and `DEC-CASCADE-001` (domain packages remain independently testable).

Evidence: the [authoritative C4 source](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/README.md), package-local source links below, and the corresponding paths under [`tests/`](../tests/) provide inspectable architecture and behavior references. A delivery record binds any test result or reconstructed export to its exact revision; these durable links do not claim that a historical run proves the current checkout.

[Local change notifications](board_changes.py) connect execution, review,
board and team writers to the [War Room stream](war_room/server.py).
The stream only invalidates a projection. Existing lifecycle gates still own
activation, retry and [completion](boss/DESIGN.md#delivering-local-feature-completion).
The [dashboard](war_room/static/war_room.js) reads authoritative state on
each change and retains a slower fallback for external writes. The dashboard
Code view traces this path within the existing worker and browser components.
[Card requirements and decisions](war_room/DESIGN.md#epic-and-feature-cards)
derive stage, team activity and available actions from the same board read.
The browser retains expanded evidence across updates.

The CLI's Workspace boundary includes `cascade upgrade prepare --root ROOT
--request-id ID --recipe FILE`. It returns a machine-readable exact prepared
candidate or typed prerequisite and performs no installation, drain, activation
or admission. Workspace owns the source/package evidence, separate-process
preflight, activation recheck and launcher/worker acknowledgement contracts.

Known gaps: authoritative recovery source ledgers remain monolithic, so source
write and replay cost is measured rather than claimed to be byte-bounded.

## Parent interfaces

The package boundary reconciles the leaf owners without moving their requirement or
decision IDs. `cascade.board` is the filesystem lifecycle authority; Epic, Feature,
Task, Watchdog, Boss, comments, and War Room consumers use that authority rather
than maintaining another status store. `cascade.workspace` resolves repository and
architecture destinations and supplies revision-pinned context, bounded replay,
owned proposal staging, closeout receipts, and the bounded version-negotiated
launcher/worker startup contract documented by
[`REQ-WORKSPACE-PROTOCOL-001`](workspace/DESIGN.md#worker-lifecycle-and-runtime-identity).
Agent/provider execution consumes
those scoped contexts but cannot accept an architecture proposal or bypass its
owner review.

Software dependency bootstrap keeps installation authority and verification
separate in the [Epic contract](epic/DESIGN.md#software-dependency-verification-and-bootstrap);
[War Room](war_room/DESIGN.md#software-dependency-retry) owns retry delivery identity.
The [Epic review companion](epic/DESIGN.md#resolved-dependency-review-evidence)
uses the existing repository boundary for pinned baseline/proposed evidence.
The dashboard consumes its bounded status projection without running the resolver;
review rows remain informational and independent of canonical setup actions.
For UI work, [Workspace](workspace/DESIGN.md#advisory-ui-verification) resolves
project tool paths. The Epic team chooses which tools to declare and checks
them in the target environment.

Verification references live with each owning design; unavailable evidence does
not establish a successful lifecycle transition.

## Feature approval authority

`REQ-CASCADE-APPROVAL-001`: Human authorization is durable independently of an
execution attempt. A saved approval does not establish dispatch readiness, and
an execution refusal cannot erase a saved approval. The approval service owns
mutation; [Feature evidence](feature/DESIGN.md#approval-evidence-and-readiness)
owns receipt interpretation; [Watchdog](watchdog/DESIGN.md) owns admission; and
the [War Room readiness contract](war_room/DESIGN.md#feature-activation-explanations-and-new-work-attention)
owns operator presentation without acquiring approval authority.

`DEC-CASCADE-APPROVAL-001`: Keep approval orchestration in the existing local
service and reuse board timestamps and Feature receipts. A separate scheduler or
approval ledger would split authority. The process lock serializes approval
checks and writes; it is not a transaction across Git and JSON or an OS sandbox.

| Entry point | Responsibility and failure boundary |
|---|---|
| [`approve_feature`, `approve_epic_plan`](approvals.py) | Read the owner and dependency evidence from one freshly loaded board, preflight selected providers, and require corrective-plan and lifecycle review checks before new approval writes. Individual approval accepts only satisfied predecessors or known `dependency_incomplete` waits in legal noncancelled lifecycle state, then refreshes the owner and declaration again before writing. Epic approval checks the Epic dependency declaration and its current child set with the strict policy. |
| [`evaluate_action_dependencies`, `require_action_dependencies`, `require_feature_approval_dependencies`](planning_action_dependencies.py) | Refresh the merged board and evaluate canonical dependency status/column evidence. The strict adapter refuses every unsatisfied dependency for minting, sign-off, Epic approval and dispatch-related planning boundaries. The individual-approval adapter permits only legal incompleteness; unknown sources, missing work, cancellation, illegal status/column evidence, or a changed owner/declaration refuse with stable reasons and affected IDs. |
| [`require_lifecycle_review_gate`](lifecycle_review_gate.py) | Apply explicit holds and comment decisions. Enforce the displayed review context at approval and architecture reconciliation at Epic closeout where configured. |
| [`_set_feature_approved`](approvals.py) | Commit the initial owning Feature timestamp, then write its revision receipt through the Feature evidence owner. An active ordinary Feature can refine the plan in its PR using the original authorization. |
| [`reconcile_approval_dispatch`](automation.py) | Use Boss ordering and canonical Watchdog dispatch after approval when automation is enabled; later reconciliation can retry a wait. |
| [`WarRoomRequestHandler._handle_approve_feature`](war_room/server.py) | Decode the submitted review context and serialize approval/refusal. Provider and dependency failures have typed payloads; other exceptions use the generic conflict response. |

The individual HTTP result preserves `ok`, `feature_id`, `newly_approved`,
`dispatch_pending`, `dispatch_outcome`, and existing refusal fields. Additive
fields separate the authorization result from execution: `approval_result` is
`approved`, `refused`, or `unknown`; `approval_state` is the receipt-backed
`approved`, `unapproved`, `stale`, or `unknown` state; `approval_explanation`
contains a stable code and message; and `affected_work_ids` names the current
scope or wait. `execution_state` reports `waiting`, `admitted`, `completed`, or
`unknown`; `admitted` describes the canonical active board lane rather than a
claim about provider execution. A current receipt can therefore return HTTP
success with `execution_state: waiting` and `dispatch_pending: true` without
claiming that Feature execution started.

Approval admits an ordinary Feature once. Activation moves the admitted
document with its approval intact. The [Feature team](feature/DESIGN.md#writing-and-clarifying-assignments)
can revise the plan and clarify a child assignment between coding turns.
Review the plan changes against the approved Epic plan in the Feature PR.
Child dispatch does not reopen scope approval. Corrective Features and
explicit review repairs retain their separate authorization rules. The [Task graph](task/DESIGN.md#feature-review)
preserves pending reviews when messages arrive late. The Feature team owns
the [revision budget](feature/DESIGN.md#approval-evidence-and-readiness)
and can replan a replacement in place. The Architect can defer verification
until a named sibling correction merges. The existing queue then resumes
the original Task for fresh validation. Repeated unchanged evidence after
feedback stays with the Feature for an explicit decision.
Once all children land, the Lead checks integration.
[Closeout](boss/DESIGN.md#delivery-and-closeout) proceeds automatically when
the team finishes without adding work. The supervisor
reports the same handoff at dispatch, Task review and closeout. [War Room](war_room/DESIGN.md#local-progress-and-long-running-closeout)
[shows a queued request separately from an active review](war_room/DESIGN.md#live-task-review).
The [Agent registry](agent/DESIGN.md#feature-review-context) supplies the
live observation. The [Task ledger](task/DESIGN.md#feature-review) owns the decision.
[Task execution](task/DESIGN.md#validation-activity) publishes observed
tool completions and check timing through the same board updates.

Epic plan approval additionally uses
[`require_epic_plan_ready_for_approval`](epic/plan_readiness.py), including
software prerequisite readiness and revision-bound role sign-offs. The individual
Feature handler is a local operator action but does not call the request-scoped
human identity verifier. A receipt is not proof of request authentication.

```mermaid
sequenceDiagram
    participant HTTP as Approval HTTP handler
    participant Approval as Approval service
    participant Board as Owning board document
    participant Receipt as Feature evidence
    participant Dispatch as Boss / Watchdog
    HTTP->>Approval: Feature ID and displayed review context
    Approval->>Board: Lock, refresh owner and dependency rows
    alt dependency or authorization refusal
        Approval-->>HTTP: Typed refusal before approval writes
    else satisfied or known legal predecessor wait and authorization checks pass
        Approval->>Board: Recheck unchanged owner and declaration
        Approval->>Board: Commit approved_at
        Approval->>Receipt: Persist matching revision receipt
        Approval->>Dispatch: Existing reconciliation when enabled
        Dispatch->>Receipt: Require current approval evidence
        Dispatch-->>HTTP: Admission or dispatch wait; saved approval remains
    end
    Note over Board,Receipt: Interrupted writes can leave unknown evidence; restart must not infer approval from the timestamp alone
```

Navigate `cascade-context` → `cascade-containers` →
`cascade-supervisor-components` → `cascade-approval-code` in the
[authoritative C4 views](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
The component `element.component.approval` owns approval orchestration and the
shared planning dependency/review adapters. Its collaborators remain distinct
components, not independently deployed processes. Feature receipt and readiness
nodes belong to `element.component.feature-team` in `cascade-feature-code`;
Watchdog admission stays in `cascade-watchdog-code`. HTTP and dashboard nodes
remain under their War Room owners.

Verification references: [approval tests](../tests/test_approvals.py),
[dependency action tests](../tests/test_planning_action_dependencies.py),
[dispatch integration](../tests/test_approval_dispatch_integration.py), and
[provider refusal tests](../tests/test_approval_selection_gate.py). These are
inspectable test locations, not a claim that an unimplemented policy is verified.

## Provider selection recovery

**REQ-CASCADE-SELECTION-001**. An operator can replace the model choices
checked for an active item, including defaults for future children.
[Recovery](provider_recovery.py) validates the selection before writing the
owning document or its checkpoint. Only a queued Feature can need
[approval of revised settings](#feature-approval-authority). Approval checks
unfinished Tasks separately and identifies unavailable models by work ID
and role.

**DEC-CASCADE-SELECTION-001**. Use the [same role scope](agent/capability_contract.py)
as provider preflight for the document. Only the roles that run on this graph
belong in its checkpoint. Rebuild versioned selection evidence from the
validated choices and current inventory so [boot](watchdog/model_resolve.py)
can restore the same models. The [approval service](approvals.py) checks
the Feature and each unfinished Task against the current inventory. This
explains why selecting an available Lead and Architect can still leave an
unavailable SWE blocking approval.

**REQ-CASCADE-SELECTION-002**. A Feature SWE change updates every direct
Task in backlog, ready-to-plan, active or blocked state, including overrides.
This covers provider, model, reasoning and Flex. A change confined to the
Lead or Architect leaves Task choices intact. Completed and cancelled work
keeps its historical selection. An Epic edit does not rewrite existing Features.
A Task-level change affects only that Task until a subsequent Feature SWE
change replaces it. Repeating an unchanged Feature selection leaves later
Task overrides intact.

**DEC-CASCADE-SELECTION-002**. Approval and dispatch read the Task's own
selection. Updating only the parent would leave an unavailable model on
previously minted Tasks. The [command](provider_recovery_command.py) includes
affected Tasks in its turn admission hold and rechecks membership. Under the
Task lifecycle lock, [recovery](provider_recovery.py) refuses a live execution
lease, updates child documents and existing checkpoints, then saves the
Feature. This order keeps a partially applied change discoverable on retry.
A write failure triggers compensating restores in reverse order. Only the
requested active team receives a recovery turn. Approval remains a separate action.

**REQ-CASCADE-SELECTION-003**. An operator can change a backlog or
ready-to-plan Feature under an active Epic before dispatch, including after
a failed dispatch. The operator can copy the Epic's current choices into
the form and review them before saving. Saving affects only that Feature
and the unfinished Tasks covered above. It grants no approval and starts
no work.

**DEC-CASCADE-SELECTION-003**. Features keep their own selections because
teams can have different overrides and approval histories. The
[backlog command](provider_recovery_command.py) checks the displayed
selection fingerprint, Feature state, parent and affected children under
the same lifecycle lock as dispatch. Both commands share role validation,
document writes and rollback. A backlog save skips the Feature checkpoint
and recovery handoff. The [approval receipt](feature/readiness_evidence.py)
binds the previous selection, so a changed selection requires new approval.

```mermaid
flowchart TD
    Change[Operator changes the Feature SWE] --> Scope[Find unfinished direct Tasks]
    Scope --> Gate{Can the affected teams pause?}
    Gate -->|no| Wait[Keep existing selections and retry between turns]
    Gate -->|yes| Check[Recheck membership, selection and leases]
    Check -->|refused| Wait
    Check -->|ready| Tasks[Save Task documents and existing checkpoints]
    Tasks --> Parent[Save Feature selection]
    Tasks -->|write failure| Restore[Restore previous selections]
    Parent -->|write failure| Restore
    Parent -->|backlog| Review[Review the changed Feature scope]
    Parent -->|active| Resume[Update role pins and resume Feature]
    Review --> Approval[Check Feature and unfinished Tasks at approval]
    Resume --> Approval
```

The [`cascade-agent-code` view](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links `configure_backlog_feature_command` and `recover_active_item_provider_command`
to `apply_provider_selection`, the affected Tasks, board writes and execution
leases. The [browser journeys](../tests/war_room/test_late_mint_feature_approval_e2e.py)
cover direct edits, copying the Epic settings, a stale dialog, reapproval
and a single dispatch.

See [operator instructions](../README.md#replacing-an-unavailable-model),
[recovery tests](../tests/test_provider_recovery.py) and
[approval refusals](../tests/test_approval_selection_gate.py).

## Health-audit read boundary

`REQ-CASCADE-002`: Dashboard audit reads consume a bounded, immutable projection
epoch. The Watchdog owns source classification, reconciliation, aggregate coverage,
and publication; the War Room owns HTTP pagination and presentation. A dashboard
read cannot invoke lifecycle observation, recovery, Git, or provider work. A
missing, invalid, expired, or repository-mismatched epoch is pending or unknown,
never proof of health or authority for repair.

`DEC-CASCADE-002`: Keep producer and consumer within the existing Watchdog and
War Room components, using the product repository projection root as their shared
local interface. This preserves one source of incident authority and one read
budget at the UI boundary without a new service or C4 relationship. The producer
contract is owned by [Watchdog](watchdog/DESIGN.md#health-audit-projection-contract)
and the route contract by [War Room](war_room/DESIGN.md#health-audit-http-consumer).
The repository-owned architecture source remains
[`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/README.md).

Verification locations: [producer tests](../tests/watchdog/test_audit_projection.py)
and [consumer tests](../tests/war_room/test_health_audit_routes.py) cover each side
of the boundary. The [integrated fixture](../tests/war_room/test_audit_integrated_experience.py) verifies the shared interface
from retained recovery sources through an immutable epoch and loopback HTTP reads.
The representative large-ledger work and byte counts are recorded by
the [producer benchmark](../tests/watchdog/benchmark_audit_producer.py) and
[GET benchmark](../tests/war_room/benchmark_audit_get.py).

## Operator merge and delivery confirmation

**REQ-REVIEW-MERGE-001**. An operator can request a merge for the Feature or Epic
review and destination they inspected. Admission requires an authenticated human,
a current registered review and delivery evidence, and an operation supported
by the configured host and repository policy. The Git host decides whether the
review can merge. A changed review, source or target requires fresh inspection.
Where the adapter cannot protect the requested merge, the operator can open the
host review and trigger a scoped observation from the card.

**DEC-REVIEW-MERGE-001**. Host disposition and Cascade closeout have different
owners. [The host adapter](tracking.py) owns the normalized observation.
[Boss reconciliation](completion_reconcile.py) owns the transition from accepted
review evidence to delivery. A confirmed merge should wake the controller for the
registered review even if the service's [scheduled pass](automation.py) is not
due. Before contacting the host, admission durably records the pending submission
against the registered review generation. Concurrent clicks join that attempt.
A queued request or an ambiguous response needs observation. Repeating a
check, restarting the service or refreshing the board must never resubmit a
merge. Recovery uses the registered route and generation and existing delivery
receipts. The [War Room](war_room/DESIGN.md#review-actions-and-closeout-feedback)
owns the operator interaction.

[feature_review_views](review.py) joins the registered generation with its
merge receipt and host capability for both card tiers and Open Reviews.
A review observation can confirm a host merge even when the operator submitted
it outside Cascade. Delivery evidence and the accountable owner still come
from the Feature delivery or Epic close projection.

[request_review_merge](review.py) compares the inspected owner, registered URL
and number, forge, generation, both branches and both commits against the live
snapshot. Feature delivery must still await the published review. Epic delivery
also waits for its child reviews. Mandatory checks, review health and applicable
exact-result receipts gate the claim. Under the registry write lock,
`persist_merge_attempt` compares the current row and atomically writes
`.cascade/merge-attempts/<identity digest>.json`. The digest excludes polling
revisions so fresh evidence cannot authorize a second submission. Publication
and observation writes leave peer receipts intact. Host calls run outside the
lock. A crash even before dispatch leaves an uncertain claim.

[conditional_merge_adapter](tracking.py) returns no capability for GitHub or
GitLab because their source SHA guards leave the destination mutable. Eligible
requests return unsupported with the review link before claiming an attempt.
An executable path or echoed receipt cannot establish destination protection.
[submit_guarded_merge](tracking.py) requires a built-in host operation that
atomically checks the source head, destination ref and tip and preserves host
policy through execution. Existing unresolved claims remain pending until
regular review evidence collection observes a matching accepted identity.
A confirmed guarded Epic merge goes directly to the same controller as a
merged Recheck. Feature acceptance retains its independent integration checks.

The [native views](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connect cascade-supervisor-components to cascade-watchdog-code and
cascade-war-room-components to cascade-war-room-http-code.
[Guarded HTTP scenarios](../tests/war_room/test_open_reviews_api.py) exercise
origin selection and unsupported hosts. A test-only atomic host simulator covers
concurrency, retargeting and interrupted submission.


```mermaid
flowchart TD
    Action[Authenticated merge for displayed revision] --> Check{Current route, heads and policy?}
    Check -->|Changed or unsupported| Inspect[Show destination, reason and host review]
    Check -->|Admitted| Attempt[Record pending submission for this review generation]
    Attempt -->|New attempt| Host[Submit once through host adapter]
    Attempt -->|Existing attempt or restart| Observe[Observe registered review]
    Host -->|Refused| Inspect
    Host -->|Queued or response lost| Observe
    External[Recheck now or sparse scheduled recovery] --> Observe
    Host -->|Confirmed| Wake[Wake scoped controller with host evidence]
    Observe -->|Confirmed| Wake
    Observe -->|Still queued or unknown| Wait[Keep attempt pending until next observation]
    Observe -->|Closed without merge| Hold[Keep delivery open]
    Wake --> Boss[Match the registered review]
    Boss -->|Stacked| Upstream[Wait for upstream integration]
    Boss -->|Feature delivered| Release[Recheck affected stack, dependents and parent]
    Boss -->|Epic merged| Close[Record completion and emit EpicCompleted once]
```

Source anchors in the [native Code views](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
include [`review_recheck_token`](review.py) and [`reconcile_open_review_health`](review_health.py)
in `cascade-watchdog-code`, and [`reconcile_completion`](completion_reconcile.py)
in `cascade-boss-code`. [Controller wiring tests](../tests/boss/test_completion_wiring.py)
exercise the scheduled handoff and its scoped request budget.
[Single-review Epic closure](../tests/lifecycle/test_single_review_epic_closure.py)
exercises replay through the original review.

## Review publication safeguards

`REQ-REVIEW-PUBLISH-001`: a Git conflict resolution is not publishable until Git
can materialize the freshly observed source and target commits into one prospective
result commit/tree in a private checkout, that candidate contains valid lifecycle
documents with unique IDs and coherent physical identity, repository checks
succeed within a finite budget, and
the admitted remote heads and source lease still match.
`review_validation.validate_publication_board` scans the physical candidate,
including in split-repository sessions; it does not redirect to a tracking root or
silently omit malformed drafts as a normal board projection may.
Board's exhaustive scanner reports malformed files, symlinks, duplicate IDs,
tier/filename/status/column mismatches and invalid immediate-parent identity with
exact paths. Duplicate backlog/completed copies are rejected without choosing or
deleting one.
`review_validation.prove_accepted_terminal_history` independently scans that
candidate and one full pinned accepted revision. It requires every accepted work
ID and declared child to remain present, prevents completed or cancelled records
from reopening, and preserves cancellation reason, timestamp, cleanup outcome,
and exact parent feedback/disposition. Valid lifecycle path and frontmatter
transitions, including managed Epic activation pointers, do not require byte
equality. Unrelated accepted specifications remain retained.
`inspect_exact_validation_material` binds the fresh history-proof fingerprint,
accepted revision and retained/terminal IDs into the immutable publication
material before budget reservation. For a scoped repair,
[`_retains_required_source_paths`](review_validation.py) also checks that the
candidate preserves the exact source Feature and completed Task record blobs.
The effective validation policy file digest participates in runtime identity,
and a scoped repair also pins the owner policy file.
The spawned validator must match the admitted history proof, source record
blobs, candidate and runtime. Post-check refresh recomputes the proof; a
changed target, repaired tree or unavailable split-root inventory requires new
materialization and admission, so a prior green receipt cannot cross revisions.
This check establishes document consistency, not full Epic acceptance. It
runs against an owned exact-pair candidate; it is not a universal
precondition on every forge merge of a changed target. Successful source
publication or forge merge alone does not prove that the actual merged target
has unique board IDs or passes its own configured CI. An independent target
check and local/remote trunk convergence remain separate evidence.

The supervisor uses [the scoped Git publisher](tracking.py) to send the exact
validated commit to the original source ref under an explicit lease.
Immediately before push, Teams recheck the registered checkout, authority,
review generation, effective acceptance obligations, exact candidate receipt and
the actual remote source and target. Git transport uses the supervisor's
existing credentials with prompting disabled. Capability, authentication,
denied writes, stale leases and transport failures are separate outcomes.
Diagnostic output stays inside the publisher. Git's source lease protects the
write against a concurrent source writer. Target evidence is checked immediately
before the push and remains subject to forge merge policy.

The [Feature delivery contract](feature/DESIGN.md#delivered-repair-and-publication-recovery)
defines when the admitted merge, owner resolution or Task delivery is eligible
for publication. Its separate verifier is bound to the delivered material.
The shared exact candidate validator and cumulative incident receipts apply to
each lane. The corrected source and settled receipt are recorded in the
registry with the original review identity and accountable repair generation.

```mermaid
flowchart TD
    Owner[Retained owner and current repair] --> Local[Prove the clean candidate and acceptance evidence]
    Local --> Validate[Run or reuse exact candidate validation]
    Validate --> Fence[Recheck authority and original review pair]
    Fence -->|Changed or unavailable| Wait[Preserve checkout and report the prerequisite]
    Fence -->|Original source still advertised| Lease[Lease-push the exact source]
    Fence -->|Exact attempted candidate already advertised| Resume[Match fresh review and Git evidence to the receipt]
    Lease --> Receipt[Record original-review publication]
    Resume --> Receipt
    Receipt --> Observe[Observe forge checks and acceptance separately]
```

Historical completed review actions replay their durable result only after
owner and kind authentication, without mutable authorization or new spending.
Neither historical replay nor a terminal board row proves independent repair
verification. Boss checks repairs before Feature closeout, Epic publication and Workspace retirement.

`DEC-REVIEW-PUBLISH-001`: `review_rebase.check_and_publish_review_rebase` delegates
to a Teams-owned exact-candidate adapter before publication. The adapter creates a
non-local private clone, checks out the exact target, invokes Git's merge machinery
for the exact source, and returns deterministic prospective commit/tree identity or
a typed missing, unknown, or conflict refusal. It removes only its owned temporary
checkout; operator and team worktrees, refs, indexes and caches are read-only inputs.
Review publication uses changed Python test files, direct tests for changed modules,
and the review publication safeguard tests.
An explicit repository-owned `validation.command` takes precedence. The
[Task default](task/DESIGN.md#validation-activity) selects affected tests.
The [CI runner](../tests/ci.py) adds Feature integration journeys and selects
dispatch, review generation and open review tests when their upstream behavior
changes.
[PR CI](../.github/workflows/recovery-contract.yml) recalculates scope after
a base edit. Epic PRs and PRs targeting main run the complete suite. `validation.review_timeout_seconds` defaults to 300
seconds and accepts 1–3600 seconds. Before spawn the adapter scans candidate board
files and removes candidate bytecode. The child receives the candidate as its sole
`PYTHONPATH`, a fresh private bytecode prefix, disabled user-site imports, and hashes
of the prospective tree and candidate dependency declarations. Validation runs
without a shell in its own process group, with file-backed output and bounded,
path-sanitized 64 KiB diagnostic tails. A validator that changes tracked
candidate bytes cannot establish a green receipt. Timeout or cancellation
kills the check group and reaps its leader. Failure preserves the checkout and
returns a typed blocker; it never falls back to weaker checks or publishes anyway.
A hard kill of the hosting process can still orphan validator children; the owning
team must inspect those before another attempt.

`REQ-REVIEW-PUBLISH-002`: a process-interrupted publication must become actionable
rather than remain indefinitely running. Publication claims record process PID,
Linux boot identity and process start ticks. Before board-dependent work on each
watchdog pass, proven-dead owners are reconciled under the lifecycle lock: preserve
the attempt, close it as failed, clear the execution claim and enqueue one
claim-specific owner investigation. No Git operation occurs in this reconciliation.
Live owners are never reclaimed merely because a nominal lease expired. Unknown
legacy owners and unreadable process identity remain untouched, requiring operator
inspection. This is intentionally not a time-based automatic retry.

Before retry, [publication reconciliation](team_review_recovery.py) joins the
attempted source checkpoint, matching green validator receipt, fresh original
forge review and advertised Git refs. An observed push settles the original
attempt without a second write or validation charge. A proven-dead validator
reservation is charged conservatively against the original claim and follows
the bounded transient retry policy. The team must re-evaluate local and remote
heads, remaining validators and validation results before publishing again. A new attempt gets a new owner-decision identity;
resolved decisions from previous attempts cannot strand the action. Existing source
lease, remote-target revalidation, authorization and approval gates remain in force.
The supervisor may report publication completed only from actual publication or
verified reconciliation evidence, never merely from an enqueued investigation.

`REQ-REVIEW-PUBLISH-003`: Terminal-history evidence binds the exact candidate
source, target, result commit/tree and the pinned accepted revision. An optional
target-ref observation is checked before and after comparison; movement refuses
the proof and requires a fresh candidate. Split product/tracking sessions require
the physical candidate tracking root rather than inferred projection data.
Refusals carry every affected ID, accepted/candidate paths, exact revisions,
canonical owners when resolvable, and the owner-scoped repair prerequisite.
Validation performs no repair, and a repaired result is rescanned and reproved
independently.

Validation: `tests/test_review_publication_safeguards.py`,
`tests/test_review_rebase.py`, and `tests/task/test_action_recovery.py` cover invalid
boards, unchanged remotes on refusal, bounded checks, descendant cleanup, abrupt
owner exit, PID reuse, live/unknown owners and durable exactly-once handoff. The
publication safeguard fixture also covers real Git candidate red/green behavior,
equal-size same-second Python corrections, stale tracked bytecode removal,
deterministic identity, private cleanup, typed refusals and pre-spawn board failure.

These safeguards remain inside the existing supervisor, lifecycle-recovery and
review-publication components; they add no C4 container or external service.
The Task lifecycle lock and tracking-root ledger are local serialization and
persistence boundaries, not operating-system isolation for validators or remote
provider work. Landscape/context and container boundaries are unchanged because
the budget adds no person, external system, runtime process, database or network
path; the supervisor component view shows Watchdog consuming Task's gate.

`REQ-CASCADE-RECOVERY-002`: a bounded recovery journey exposes durable stage
receipts for detected, admitted, assigned, executing, validating, publishing,
verifying, resolved, and waiting states. Every receipt identifies its actor,
scoped capability, permitted input names, authority revision and durable result.
Owner execution, provider completion, queue acknowledgement, or push is never
resolution. Only Watchdog may append `resolved`, after a fresh postcheck of the
original obligation and exact authoritative generation.

The stage envelope is additive to the existing tracking-root action and incident
records. Task remains the sole incident-budget authority; tier teams remain the
repair and publication owners; Watchdog owns independent verification. Restart
reuses the claim, generation, operation and immutable receipt identities. Native
shell, child processes and remote provider work are not isolated by this local
ledger or by C4 component boundaries.

Every production validator is admitted separately from its material publication
generation. `publish_team_review_resolution` refreshes the durable review and
remote heads, resolves a named validation profile, materializes the prospective
result, and scans its physical board before it binds the canonical incident and
reserves the approved worst-case validator runtime
under one top-level claim and one unique operation receipt. A changed source,
target, validation profile, policy version, or interpreter environment can make a
generation materially eligible, but only remaining incident-wide allowance grants
a permit. The immutable material contains exact source and target SHAs,
prospective commit/tree, review URL/identity/generation, exact argv and coverage,
policy owner and approval revision, finite timeout/attempt budget, incident policy,
and effective interpreter digest, dependency bytes and import roots. Clocks,
temporary checkout paths and diagnostics are absent. Only a settled green receipt
with every field and fingerprint equal is reusable. Deterministic red fences that
exact material across restart and A–B–A changes; legacy or incomplete receipts
fail closed. Transient failure retains persisted bounded backoff and at most three
operations.
The legacy action attempt bound is never enlarged by generation admission.

`run_review_validation` verifies the live receipt before `Popen`, starts a local
process group, and settles known runtime on green, red, launch failure and timeout.
Timeout or interruption stops the complete local group; interruption retains the
worst-case reservation conservatively. `validate_exact_merge_candidate` classifies
evidence as product assertion, fixture/environment, timeout or unavailable and
supplies a finite owner action; fixture repair never changes the approved argv or
coverage. Provider work is metered separately at
the shared Agent adapter boundary, which reserves a paid turn and worst-case model
runtime before dispatch and settles one normalized invocation receipt. A green check
is still insufficient to publish after source, target, validation policy,
authorization, credentials or remote lease drift. Remote ancestry reconciliation
is the authoritative completion check after an interrupted push.

After a successful leased publication, `record_exact_candidate_proof` attaches
the receipt's immutable candidate/review/profile/runtime identity to the matching
current review generation. Forge acceptance remains a different fact:
`merge_request_snapshot` reports the actual accepted commit, observed target head,
URL and source/target route, and review reconciliation stores those fields with
the local review generation. `matching_exact_result_receipt` reuses the Teams
matcher before acceptance and again during the independent repair postcheck. A
changed generation, route, source, original target, prospective result, profile
or runtime makes the proof unusable. Missing actual merge or target identity
fails closed. The candidate commit/tree is not merged-revision CI proof.

For a Feature Task accepted to repair a mandatory check, the publisher
inspects the same candidate and board history. Its leased push checkpoint
binds the accepted delivery to the exact review pair without reserving a
second local test run. This receipt proves publication only. Watchdog
requires a fresh successful run on the published head for restoration.

### Publication implementation and recovery

The [terminal history proof](review_validation.py) preserves accepted child
records and dispositions. It admits a first scoped cancellation and its newly
added feedback only when the exact candidate copies pass the
[Board cleanup and disposition proof](cancellation_feedback.py). A conflicting,
unresolved or unproved addition leaves the normal history refusal in force.
Boss separately checks [the pinned review and current projection](boss/DESIGN.md#child-completion-evidence)
before Epic publication. `cascade-teams-code` shows the history proof and its Board
dependency. [Publication safeguards](../tests/test_review_publication_safeguards.py)
exercise the unchanged accepted-history refusals.


The [model](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connect `cascade-supervisor-components` → `cascade-teams-code` to the shared
publication pipeline. `element.component.teams` owns that pipeline;
`element.component.task-team` owns the action ledger in `cascade-task-code`.

| Source entry | Responsibility |
|---|---|
| [resolve_owned_review_conflict](team_review_recovery.py) / [preview_owned_merge](review_rebase.py) | Pin the registered owner and original route, preview conflicts in a disposable clone, and checkpoint authorized semantic paths without choosing a resolution. |
| [publish_team_review_resolution](team_review_recovery.py) | Carry canonical incident, claim and validator-operation identities from material admission through publication. |
| [admit_review_publication_generation / resume_action](task/action_recovery.py) | Preserve decisions and attempts; record material evidence without granting allowance or growing the attempt bound. |
| [bind_incident_budget / read_incident_budget](task/incident_budget.py) | Anchor every linked action and material generation to one original incident policy and expose its bounded restart-safe projection. |
| [reserve_incident_operation / settle_incident_operation](task/incident_budget.py) | Atomically issue one bounded receipt under the live claim and charge actual or conservatively retained use exactly once. |
| [admit_provider_turn / settle_provider_turn](agent/provider_metering.py) | Consume the Task-owned allowance immediately around an incident-related provider dispatch and retain normalized invocation evidence plus the validated launch route without granting route-specific allowance. |
| [extend_incident_budget / record_incident_budget_exhaustion](task/incident_budget.py) | Retain one exhaustion escalation and accept only independently authenticated finite additions within trusted maxima. |
| [reserve_budgeted_operation / settle_budgeted_operation](watchdog/reservations.py) | Consume the Task gate after a distinct Watchdog capability claim without owning another allowance. |
| [check_and_publish_review_rebase](review_rebase.py) | Validate the exact source/target candidate, recheck policy/remote authority and push the admitted source SHA under its lease. |
| [reserve_review_validation / run_review_validation](review_validation.py) | Reserve worst-case runtime before spawn, optionally bind the receipt to its live provider parent, verify the receipt, stop the process group, bound diagnostics and settle every exit. |
| [inspect_exact_validation_material / match_review_validation_receipt](review_validation.py) | Establish the complete candidate/review/profile/runtime identity and physical board before reservation; reuse only an exact settled green or fence exact deterministic red. |
| [record_exact_candidate_proof / matching_exact_result_receipt](review.py) | Bind the settled candidate proof to one review generation and make publication, acceptance and independent postcheck consume the same exact receipt comparison. |
| [_actual_accepted_merge_identity](review.py) / [merge_request_snapshot](tracking.py) | Keep actual forge merge SHA, observed target head, route and local generation separate from the prospective candidate proof; incomplete identity fails closed. |
| [_paged_rows / _post_merge_ci](tracking.py) | Read every result page for the exact product-trunk merge SHA and classify its required checks independently from source-head validation; incomplete pagination or identity remains unknown. |
| [record_feature_review_evidence](review.py) | Bound and atomically persist separate prospective, accepted-identity, product-trunk CI where applicable and observed-target dimensions in the current immutable review generation. Merged-source evidence appends native merge proof; an open coordination descendant refreshes current observation pins and retains the original open pair. |
| [materialize_exact_merge_candidate](review_validation.py) | Use a private Git clone and real merge path to produce deterministic prospective commit/tree identity or a typed refusal without mutating shared worktrees, refs, indexes or caches. |
| [validate_exact_merge_candidate](review_validation.py) | Scan candidate lifecycle documents, establish fresh source/bytecode and dependency identity, run the approved argv, and return classified bounded evidence. |
| [validate_publication_board](review_validation.py) | Request Board's exhaustive read-only identity scan for the exact publication checkout before validation. Board owns physical schema and hierarchy invariants; Teams owns this publication gate. |
| [prove_accepted_terminal_history / TerminalHistoryRefusal](review_validation.py) | Compare fresh candidate and pinned accepted physical inventories, preserve terminal/cancellation history, bind exact revisions, and return owner-routed refusal evidence. |

The `cascade-teams-code` node `element.code.teams.board-scan` links this gate
to Board's `element.code.board.physical-scan`, whose `cascade-board-code` path
reaches the parser and immediate-parent validator. It reads the prospective Git
merge candidate but does not prove terminal-history preservation or supply an
unobserved split root. Its failure prevents validator execution and push;
it does not repair or select among conflicting records.

`REQ-REVIEW-EXTERNAL-SOURCE-001`: An externally merged original review may
retain a publication source pin that differs from the forge's merged source.
The evidence producer captures forge and Git facts before registry locking and
passes an explicit `external_source` object to
`record_feature_review_evidence`. Under the registry fence the writer rechecks
the original URL, forge, source/target route, generation and source pin plus the
observed merged source and merge SHA. The append-only row contains those fields,
the actual first-parent and tree SHAs, positive source-lineage and target-
reachability proofs, up to twenty 512-byte evidence references, observation
time, and a SHA-256 digest. All five Git identities are lowercase full 40-hex
SHAs and the normalized row is at most 32 KiB. Identical concurrent replay
coalesces by digest; a moved owner identity, route, generation, pin, lineage,
merge identity or content refuses without rewriting historical rows. This
observation records evidence. Approval,
architecture promotion and accepted-delivery gates remain independent.
Acceptance resolves the observed source only through the matching append-only
row, then re-reads the actual merge object's first parent and tree and proves the
merge reachable from the freshly observed target. The exact-candidate receipt,
current revision-bound approval and accepted architecture
tuple are separate prerequisites. The original source pin and review generation
remain unchanged; a missing or changed prerequisite leaves both the observation
and any unexecuted disposition intact.

`DEC-REVIEW-LIFECYCLE-SOURCE-001`: An ordinary generation-zero native merge
whose source advancement is exclusively Cascade's Feature completion move is
not changed implementation or changed plan content. The [source-equivalence
proof](review.py) re-reads the original and accepted Git objects, requires
ancestry, exactly one regular Feature document removed from `2_active` and
added at the same name in `3_completed`, the exact direct Epic route and
Feature identity, and byte-for-byte content equality except for the
frontmatter status transition. Other code, documents, modes, metadata,
body changes, or a generation requiring an exact candidate proof do not
qualify. The ordinary reviewed merge policy (including exact native merge
identity, independent target inclusion and existing lifecycle
review gates) applies; no additional approval of identical source content or
new accepted architecture tuple is inferred or manufactured. Genuine
externally changed implementation retains the stricter approval and
architecture requirements above. A local Epic head ahead of the freshly
observed forge target qualifies only if that target and the accepted merge
are both on its ancestry; ordinary target publication then preserves the
local commits. The Epic closeout and queue-retention checks keep an external
review pending after generation acceptance until its current independent
integration and Feature completion evidence are recorded.

Verification: [native lifecycle source delta cases](../tests/feature/test_review_generations.py)
and [independent postcheck](../tests/watchdog/test_parent_lifecycle_postcheck.py).


```mermaid
flowchart TD
    Owner[Owner publication request] --> Owned[Registered checkout and conflict-path checkpoint]
    Owned -->|dirty / stale / unauthorized| Preserve
    Owned --> Generation[Refresh review, source, target and profile]
    Generation --> Candidate[Materialize exact source and target in private Git checkout]
    Candidate -->|missing / unknown / conflict| Preserve[Preserve shared state and return finite owner action]
    Candidate -->|commit and tree| Board[Parse physical candidate lifecycle documents]
    Board -->|malformed / duplicate| Preserve
    Board -->|valid| History[Prove pinned accepted terminal history]
    History -->|changed or unavailable| Preserve
    History -->|valid| Task{Accepted Feature Task for a mandatory check?}
    Task -->|yes| Delivered[Bind delivery and exact candidate fingerprint]
    Delivered --> Recheck
    Task -->|no| Receipt{Exact local validation receipt?}
    Receipt -->|matching green| Recheck[Refresh every material and authority field]
    Receipt -->|deterministic red| Preserve
    Receipt -->|absent or changed| Budget[Reserve cumulative allowance under live claim]
    Budget -->|permit| Checks[Run approved argv with fresh imports and dependency identity]
    Budget -->|pending / exhausted / owner decision| Pending[Retain pending or refusal]
    Checks --> Settle[Settle exact receipt]
    Settle -->|red / timeout / interrupted| Preserve
    Settle -->|green| Recheck
    Recheck -->|match| Authority[Refresh registered owner and original remote heads]
    Authority -->|current| Push[Checkpoint and push the candidate under lease]
    Authority -->|changed| Preserve
    Recheck -->|drift| Preserve
    Push --> Proof[Match observed head and bind proof to review generation]
    Proof -->|mandatory check| Fresh[Watchdog requires a distinct passing run on this head]
    Proof --> Accept{Fresh actual forge merge identity?}
    Accept -->|missing / changed| Preserve
    Accept -->|complete| Verify[Re-match receipt in independent postcheck]
```

The action ledger and review registry survive restart. A reserved operation whose
owner disappears remains charged and cannot be replayed as a fresh permit. An
interruption after a remote effect requires independent remote-SHA observation
before another execution. A matching settled green receipt and observed exact
source tip containing both original heads with unchanged target returns
`remote_publication_observed` without another attempt or budget charge; the
action remains nonterminal pending owner reconciliation. Publication evidence alone does not close the original
delivery obligation.
For split product/tracking roots, planning readiness and completed-child identity
come from the tracking owner, while immutable source history, validation, remote
leases and pushes remain product-worktree operations. Board cache invalidation
expires both repository-role projections so a newly minted or moved tracking
document is immediately visible to product-side dispatch and recovery.
The [Watchdog postcheck](watchdog/DESIGN.md#recovery-admission-and-active-path-authority)
owns that distinction. [The real publication journey](../tests/test_review_recovery_journey.py)
exercises timeout, restart, exhausted decisions and immutable publication.

### Historical review reconciliation and queue retention

**REQ-REVIEW-ACCEPTED-INVENTORY**. [The completion sweep](review.py)
joins the canonical Feature owner to each registered original review, including
a closed row. It reads forge snapshots with at most four threads and applies
them in Feature ID order under the tracking lifecycle lock. A changed registry
row discards the observation. Only reads run concurrently. The initial review
URL, generation and source route remain the identity. A native stack retarget
retains the original target alongside the live Epic target. An earlier merge or
source pin that conflicts with the current identity blocks acceptance.

[Exact acceptance](review.py) joins the actual accepted source, merge and
observed target to green results for that merge under the observed policy.
A stale observation records a retry prerequisite on the closed generation.
The delivery projection withholds integration until the [Boss replay
gate](boss/DESIGN.md#child-completion-evidence) resolves it. Registry state
and the physical integration tree survive a process restart. The forge and
Git reads grant no new repair or publication authority.

Requirement: pruning a terminal Epic's queue must not trigger replay of all its
closed Feature reviews. Queue absence is not evidence that accepted work needs
another closeout authorization. Reconciliation reads one operator-trunk board
snapshot and treats a closed review as historical when its Feature and target
Epic are both in `3_completed` with completed status and the Feature's parent
matches that target. It skips event replay in that case; it does not synthesize
new completion events or bypass a gate for unfinished work.

Stacked integration-gap checks and repair of an incomplete registered Epic-target
copy retain priority over this fast path. Active parents, incomplete Features,
and mismatched parent relationships retain normal replay and all authorization
checks. This prevents an endless prune/replay cycle from performing full semantic
gate scans under the global lifecycle lock and starving War Room reads. No lock
is removed and no snapshot survives the reconciliation call.

`REQ-REVIEW-CLOSED-TARGET-001`: A closed review's target lifecycle check
distinguishes a completed canonical Feature from a lagging active path in the
registered Epic checkout. It uses the original review identity and canonical
lifecycle evidence before replaying target finalization. A conflicting pair
holds reconciliation with an inspectable prerequisite; a stale path alone does
not erase accepted merge evidence or authorize another completion event.

`DEC-REVIEW-CLOSED-TARGET-001`: Keep this check inside the existing guarded
completion sweep. [`_closed_review_has_incomplete_target`](review.py) reads the
registered Epic checkout. On duplicate paths, [`_review_target_doc`](review.py)
requires the accepted merge in Epic history, completed and active copies from
its first and second parents respectively, and matching content apart from
status and path. Both committed and working copies must match those blobs.
The lifecycle lock protects removal of the verified stale path in a scoped
commit so board readers see a single Feature on restart. Divergence holds replay at `resolve_conflicting_feature_documents` until a
fresh observation and checkout agree. [`_apply_review_observations`](review.py)
owns the replay decision under the lifecycle lock. The review registry remains
the durable original review identity; no duplicate-path status store is added.
The native `cascade-boss-code` view links these functions to
[`reconcile_feature_review_completions`](review.py). The [review journey](../tests/test_late_repair_convergence.py)
and [review generation tests](../tests/feature/test_review_generations.py) are inspectable
verification paths.

```mermaid
flowchart LR
    Observe[Refresh original closed review] --> Canonical{Canonical Feature and target copy}
    Canonical -->|completed with stale active path| Receipt[Retain existing completion receipt]
    Canonical -->|incomplete target| Finalize[Guarded target reconciliation]
    Canonical -->|contradictory or unavailable| Wait[Retain review and prerequisite]
    Finalize --> Receipt[Existing completion receipt]
    Wait --> Observe
```

Regression coverage: `tests/test_feature_closeout_flow.py` exercises absent parent
feeds, active and incomplete documents, parent mismatches, and target repair.

Legacy accepted Features can retain their completed document only in a source
worktree after a squash merge; source-tip ancestry is not a reliable acceptance
check for those records. When a closed Feature review's document is absent from
operator trunk, reconciliation may also skip historical replay if its canonical,
non-pointer terminal Epic explicitly lists that child and the merged board has a
completed child copy with the matching parent. Missing children, active copies,
unlisted children, parent mismatches, and trunk pointer Epics do not qualify.
This is only a no-op for historical replay: no completion event or lifecycle
transition is synthesized. Target-copy repair and stacked-gap checks still run
first. The source board is acquired lazily once per reconciliation call.

## Architecture navigation

Start in `cascade-context` and follow containers → components → Code. The
[C4 guide](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/README.md#reading-the-implementation)
describes the levels and declaration labels. The designs below document the
behavior and verification behind each Code view.

| Container | Component | Code view | Design |
|---|---|---|---|
| Operator CLI | Workspace commands | `cascade-workspace-commands-code` | [Cascade package](DESIGN.md), [Workspace](workspace/DESIGN.md) |
| Operator CLI | Repository diagnostics | `cascade-diagnostics-code` | [Probe](probe/DESIGN.md) |
| War Room | HTTP and operator identity | `cascade-war-room-http-code` | [War Room](war_room/DESIGN.md) |
| War Room | Architecture browser | `cascade-architecture-browser-code` | [Source inspection](war_room/DESIGN.md#integrated-c4-exploration-and-source-inspection) |
| War Room | Diagram comparison | `cascade-diagram-review-code` | [Plan preview](war_room/DESIGN.md#committed-planning-comparisons-and-project-previews) |
| War Room | Dashboard and audit reads | `cascade-dashboard-code` | [Focused board and refresh](war_room/DESIGN.md#refresh-latency-and-coherent-read-projections), [Audit HTTP](war_room/DESIGN.md#health-audit-http-consumer), [recovery and transcripts](war_room/DESIGN.md#recovery-summaries-and-planning-transcripts) |
| Service | Approval authority | `cascade-approval-code` | [Approval authority](#feature-approval-authority) |
| Service | Board | `cascade-board-code` | [Board](board/DESIGN.md) |
| Service | Agent runtime | `cascade-agent-code` | [Agent](agent/DESIGN.md) |
| Service | Tier teams | `cascade-teams-code` | [Team execution](#team-execution) |
| Service | Epic team | `cascade-epic-code` | [Epic](epic/DESIGN.md#implementation-and-navigation) |
| Service | Feature team | `cascade-feature-code` | [Feature](feature/DESIGN.md#implementation-and-navigation) |
| Service | Task team | `cascade-task-code` | [Task](task/DESIGN.md#implementation-and-navigation) |
| Service | Watchdog | `cascade-watchdog-code` | [Watchdog](watchdog/DESIGN.md) |
| Service | Boss | `cascade-boss-code` | [Boss](boss/DESIGN.md) |
| Service | Workspace | `cascade-workspace-code`, `cascade-comparison-render-code` | [Workspace](workspace/DESIGN.md#c4-code-model-and-rendering-contract) |
| Service | Comments and amendments | `cascade-collaboration-code` | [Comments](comments/DESIGN.md), [Amendments](amendments/DESIGN.md) |

Current recovery progress crosses the Task, Watchdog and Dashboard boundaries:
Task retains authoritative transition receipts, Watchdog joins exact live and
postcheck evidence into immutable work-addressed pages, and Dashboard owns the
safe versioned presentation contract. The producer and restart/failure flow is
owned by the [Recovery progress design](recovery_progress/DESIGN.md); the
[Watchdog summary](watchdog/DESIGN.md#current-recovery-progress-publication)
describes its supervisor integration without duplicating that ownership.

## Team execution

A team is a persisted graph plus scoped tools, role configuration, and an owned
work context. It is not a collection of permanently running independent agents.
Ordinary Epic and Feature planning sequences two roles. [Feature reviews](feature/DESIGN.md#turn-lifecycle)
route directly to the responsible role. A Task runs at most one SWE turn per
invocation. Repeated invocations continue a work item's checkpointed state.
Activation saves the accepted provider selection before work starts.
New children copy the parent's current selection. After
[operator recovery](#provider-selection-recovery), each tier validates its
updated record before seeding a checkpoint. The
[integrated lifecycle scenario](../tests/watchdog/test_accepted_selection_lifecycle.py)
exercises the cross-team path and restart refusal boundary. This data flow stays
inside the existing supervisor and repository containers.

```mermaid
flowchart TD
    Input["Human message or durable queue event"] --> Kickoff["workspace/kickoff.py"]
    Watchdog["watchdog: eligible work and recovery"] --> Kickoff
    Kickoff --> Epic["epic/graph.py: ingest → manager → architect"]
    Kickoff --> Feature["feature/graph.py routes the input"]
    Kickoff --> Task["task/graph.py checks the execution phase"]
    Epic --> Runtime["agent/graph_turn.py and task SWE runtime"]
    Feature -->|planning| Both[Lead then Architect]
    Feature -->|Task review| Architect[Architect]
    Feature -->|integration or authorized bounded repair| Lead[Lead]
    Both --> Runtime
    Architect --> Runtime
    Lead --> Runtime
    Task -->|actionable work| Runtime
    Task -->|late message during review or merge| Saved[Keep context without a provider call]
    Skills["watchdog/role_skills.py: role playbooks"] --> Runtime
    Runtime --> Tools["Scoped registry and tool host"]
    Runtime --> Provider["Configured model provider"]
    Tools --> Evidence["Board, worktree, review and action evidence"]
    Epic <--> State["Per-work SQLite checkpoints"]
    Feature <--> State
    Task <--> State
    Evidence --> Gates["Review, validation and integration gates"]
    Gates --> Next["Subsequent eligible work or completion"]
```

The graph's END is an invocation boundary. It does not replace lifecycle gates.
Work creation tools establish the Epic → Feature → Task hierarchy; parent roles
coordinate children through canonical artifacts and events, rather than calling
a child graph as a nested function.

```mermaid
sequenceDiagram
    participant Q as Durable queue / operator
    participant K as Kickoff and supervision
    participant G as Owning team graph
    participant P as Provider and scoped tools
    participant C as Checkpoint / action evidence
    Q->>K: Work-scoped event
    K->>G: Admit bounded invocation
    G->>C: Load checkpoint and queue cursor
    G->>P: Execute configured role turn
    alt Successful role/tool result
        P-->>G: Result and evidence
        G->>C: Save state
        G-->>K: Invocation ends
    else Interrupted or failed operation
        P-->>K: Failure or interruption
        K->>C: Preserve recovery evidence
        Q->>K: Recovery or later event
        K->>C: Inspect checkpoint, receipts and worktree
        K->>G: Resume eligible work
    end
```

Recovery must distinguish a completed external action from a failed invocation;
blindly repeating a Git publication or lifecycle transition is unsafe.
[Team supervision](team_supervision.py), [branch action recovery](team_branch_recovery.py),
and [review recovery](team_review_recovery.py) own the shared recovery boundaries.
Per-tier designs link the graph, state, checkpoint, registry and wiring modules.
The [Workspace invocation boundary](workspace/DESIGN.md#graph-invocation-and-transcript-handoff)
owns process-local turn evidence; the [Task action ledger](task/DESIGN.md#action-evidence-and-transcript-boundary)
owns durable claims and attempts plus the exact executor-entry projection.
Invocation and executor tokens are short-lived observations bound to the current
worker process generation; queue ownership, PID existence, a legacy owner, or an
inaccessible process cannot establish execution and the observations never grant
repair authority. The [War Room transcript](war_room/DESIGN.md#recovery-summaries-and-planning-transcripts)
records presentable replies after invocation return and receipt-keyed recovery
milestones. Its historical HTTP surface reads only writer-published immutable
pages and bounded oversized-message chunks; authoritative JSONL and the writer
index are not GET surfaces. These separate facts do not establish independently
verified recovery completion.

## Team libraries, wiring, and isolation

The team implementation uses Python, LangGraph's `StateGraph` for role sequencing,
and `langgraph-checkpoint-sqlite`'s `SqliteSaver` for resumable state. Dependency
constraints live in [pyproject.toml](../pyproject.toml). Graph compilation and
checkpoint caching happen in each tier's `graph.py` and `checkpoint.py`.
The graph invokes roles sequentially; parallel work comes from separately
admitted work items, not parallel nodes within one team invocation.

[Planning turns](agent/graph_turn.py) load role playbooks, construct the scoped
prompt, and delegate to [provider execution](agent/planning_turn.py).
[Task wiring](task/wiring.py) creates the worktree, loads SWE playbooks into
checkpoint state, and installs lifecycle hooks. [SWE turns](task/swe_turn.py)
construct a `RoleTurn` and expose the [SWE MCP tools](task/swe_mcp.py).
Registries bind work IDs and repository roots to the permitted tools; provider
adapters translate the turn into the configured SDK or CLI invocation.

```mermaid
flowchart TD
    Graph["LangGraph StateGraph"] --> Prompt["RoleTurn: prompt, model, permissions"]
    Skills["RoleSkillDefaults → playbook text"] --> Prompt
    Prompt --> Provider["Provider SDK or CLI adapter"]
    Provider --> MCP["Per-turn MCP tool host"]
    MCP --> Guard["Work-ID and path guards"]
    Guard --> Tree["Owned Git worktree / canonical work artifacts"]
    Graph <--> SQLite["SqliteSaver: per-work checkpoints"]
    Provider --> Native["Provider-native tools, subject to provider permissions"]
```

Isolation has several distinct boundaries:

| Boundary | What it guarantees and what it does not |
|---|---|
| [Planning scratch directory](agent/planning_sandbox.py) | Materializes planning context into a temporary working directory. This is context isolation, not an OS security sandbox. |
| [Task worktree](task/worktree.py) | Separates Git changes for a Task. A worktree does not isolate the host filesystem, processes, or network. |
| [Task tool guard](task/guard.py) | Checks reads/writes through Cascade tools, rejects paths escaping the worktree and symlink bypasses, and restricts lifecycle document access. It does not mediate every provider-native shell operation. |
| [Epic guard](epic/guard.py) / [Feature guard](feature/guard.py) | Restricts planning tool access to the owning work scope and permitted related documents. |
| [Codex adapter](agent/codex_cli.py) | SWE uses `workspace-write` unless permission mode is `yolo`; `yolo` explicitly bypasses approvals and sandboxing. |
| [Claude adapter](agent/claude_cli.py) | Supplies scoped MCP configuration and, in `yolo` mode, requests permission bypass. It does not establish a universal Cascade OS sandbox. |
| [Preflight](agent/execution_preflight.py) | Checks provider capabilities before execution. It does not prove that every provider implements identical isolation. |

Do not infer container-level isolation from a C4 container, a planning scratch
directory, or a Task worktree. Actual native-tool restrictions depend on the
selected provider and permission configuration. Supervised validation and
delivery gates are correctness controls, separate from process isolation.

Integrated Structurizr fourth-level views: `cascade-teams-code`, `cascade-epic-code`, `cascade-feature-code`, and `cascade-task-code`. Explore the corresponding component directly to inspect its functions/types, wiring, checkpoint library, tool guards, and provider adapter; select a node to open pinned source.


## Architecture contract ownership

The [War Room](war_room/DESIGN.md#integrated-c4-exploration-and-source-inspection)
owns fourth-level navigation, pinned source previews and browser interaction.
[Workspace](workspace/DESIGN.md#c4-code-model-and-rendering-contract) owns
semantic scope, validation, bounded rendering and historical snapshot identity.
The plan page's [single-diagram comparison](war_room/DESIGN.md#single-diagram-architecture-differences)
uses Workspace's [derived comparison artifacts](workspace/DESIGN.md#derived-comparison-rendering);
these display changes across two pinned revisions without replacing either
revision's authored model or its acceptance evidence.
[Watchdog role skills](watchdog/DESIGN.md#architecture-authoring-skill-delivery)
provide the authoring contract to planning, implementation and completion-review
roles. These are linked requirements, not duplicate ownership declarations.

## Delivery and review boundaries

The [operator checkout application](workspace/DESIGN.md#authorized-checkout-application)
records a local outcome on the original decision action. Moving the local
checkout, saving an answer and retaining a compatible correction confer no
publication or acceptance authority. A correction can enter a review only
under independent approval and the applicable owned review route, with the
existing exact source and target, validation and publication safeguards.
Product checkout evidence and the canonical tracking board keep their
respective owners in split projects. [Boss remote acceptance](boss/DESIGN.md#epic-remote-acceptance)
owns remote PR preparation and registered merge reconciliation.

`REQ-REVIEW-EVIDENCE-001`: [merge_request_snapshot](tracking.py) preserves the
original forge review identity while reporting the observed URL and route, exact
source and target heads, mergeability, human approval or actionable feedback,
and required-check policy and results. For open reviews, effective requirements
are the union of known target forge obligations and the exact
`automation.mandatory_review_checks` names from trunk configuration; provenance
retains known-required, known-empty or unknown forge policy and the project
configuration identity. The optional declaration defaults to an empty list,
not to all reported checks. An empty check listing is not an empty policy;
unknown forge policy and malformed project declarations cannot establish green.
Policy, target-head, result and feedback failures
remain explicit unavailable evidence. GitHub CLI commit lists can stop at 100 rows;
at that boundary the adapter reads the PR resource's authoritative head SHA,
checks the same source/target route and merged identity, and refuses unavailable
or inconsistent evidence rather than treating the last listed commit as the tip.
Open observations confirm the review URL, refs and both heads after bounded
result reads. GitHub uses the PR resource and current branch; GitLab uses the
MR resource and current branch.

`REQ-REVIEW-EVIDENCE-002`: Check results retain their forge check-run or pipeline
generation, producer and explicit source binding. GitHub uses the latest-only
check-run result and exact check-run ID or status ID and producer; GitLab uses
the MR head pipeline and exact pipeline/job ID, or an unambiguous single
source pipeline. For project-mandatory restoration, persisted results carry explicit actual-pass
evidence from the forge alongside normalized health. GitHub
[`_github_check_results`](tracking.py) collects run or status evidence and uses
[`_check_state`](tracking.py) for normalized health. For open reviews, GitHub completed runs and commit statuses and GitLab
[`_add_gitlab_review_evidence`](tracking.py) pipelines and jobs carry a boolean
`actual_pass`. [`record_feature_review_evidence`](review.py) persists only literal
true as proof and includes the current run in the material generation.
A normalized green result
alone cannot prove an actual pass. Optional and forge-only checks retain their
effective-policy semantics. See [Watchdog restoration](watchdog/DESIGN.md#owner-handoff-restart-and-verification).
Qualified forge app constraints are retained. An ambiguous
duplicate, malformed identity, stale source, or incomplete bounded result page
cannot authorize repair or health. A source-only result does not establish a
merge candidate pair; a moved target requires proven pair evidence or a newly
published source generation. The current adapter does not establish synthetic
merge-result pair identity. Classification distinguishes
failed, pending, missing, stale, green, approval-only wait, actionable human
feedback, conflicting or moving heads, transient unavailable evidence and terminal
review disposition. Forge response text is data and is never used as a shell or
validation command.

`DEC-REVIEW-EVIDENCE-001`: Keep forge normalization at the existing scripted
Runner boundary in `cascade.tracking`. Fixed `gh api` and `glab api` argument
vectors make production adapters replaceable by deterministic tests without a
second forge client, credential store, scheduler or persistence boundary.

The common periodic observation contract supports
[REQ-ROOT-CHECK-001 and DEC-ROOT-CHECK-001](../DESIGN.md#periodic-delivery-checks).
[`record_feature_review_evidence`](review.py) persists the typed observation
with the effective policy, bounded check results and observation-time schedule
configuration in the existing registry. [`feature_review_views`](review.py)
shares that stored evidence with the board, room and open-review consumers; the
[War Room check interface](war_room/DESIGN.md#accountable-open-review-projection)
owns presentation and scoped local recheck under [local operator authority](war_room/DESIGN.md#local-operator-authority). Recheck delegates to
[`reconcile_open_review_health`](review_health.py), not a direct repair or
provider operation. The independent restoration receipt in the existing action
ledger does not substitute for the delivery acceptance and integration proof
described below.

`REQ-REVIEW-EVIDENCE-003` follows [Epic integration CI](../DESIGN.md#scripted-feature-delivery).
Every review retains its source validation, forge-accepted merge identity and
observed target SHA. Feature merges into Epic or predecessor branches use
these facts to prove integration. The adapters skip merge-commit check reads
for those routes. The Epic PR tests the integrated change and is available
to reviewers immediately. If a GitHub Actions push job shares a PR job name,
one bounded lookup can identify the PR suite for the same commit, workflow,
producer and review. Reopening the PR can create multiple matching suites.
[Tracking](tracking.py) compares workflow run numbers and attempts within
one producer and workflow, with consistent execution IDs. Ambiguous
duplicates and unrelated successful jobs cannot establish a pass.

After the Epic merges to product trunk, GitHub checks and statuses or GitLab
pipelines and jobs are read through every result page for the exact accepted
merge. Only the newest required results on that commit can prove success.
Unknown policy, offline transport, incomplete pagination, missing identity
or a changed route leaves the check status unresolved. This cannot reopen a delivered Epic.

`REQ-REVIEW-EVIDENCE-004`: The review registry normalizes these dimensions to
bounded rows and text, writes them atomically into the current generation, and
increments an evidence revision under the registry lock. The common periodic-check record includes check ID, review work/owner, material
generation, observation and freshness/cadence timestamps, outcome, evidence
reference and independent success predicate. Its typed contract lives in
[periodic_checks.py](periodic_checks.py) and is shared with the Watchdog
[periodic observation contract](watchdog/DESIGN.md#open-review-observation).
Timestamp and diagnostic changes alone are not material generation changes.
The [review scheduler](automation.py) uses publications, accepted merges and
one batched Git branch comparison to select which reviews need fresh forge
evidence. Health, lifecycle and completion share this selection. A branch
change alone cannot start a repair or prove acceptance. A reserved Task can
[continue its original failed job](feature/repair.py) across a target advance
while publication still needs current validation.

When a forge merge restores active copies of completed sibling Features,
[_retire_reintroduced_feature_copies](review.py) checks the accepted merge in a
temporary Git index. It removes duplicate active plans only when that produces
the exact validated tree and both copies remain untouched in the checkout.
The scoped commit preserves later unrelated edits. Reconciliation can replay
this step after restart. [Regression coverage](../tests/feature/test_review_generations.py)
includes multiple siblings, a changed tree, local edits and replay.
The generation, URL,
route, source and target-head fence is rechecked under that same lock for the
final acceptance write. A proof resolved for an older generation or evidence
revision returns a rejected update instead of closing the current row. Advancing
a generation clears its compatibility projection without rewriting the retained
historical row.

`REQ-REVIEW-EVIDENCE-005` separates Epic completion from diagnostic evidence.
[Boss publication](boss/DESIGN.md#epic-remote-acceptance) checks children
and the physical board before publishing. For an existing Epic PR,
[`merge_request_snapshot`](tracking.py) supports a single state and route
lookup without check, branch or history reads. The registered URL and
branches must match the merged observation. The registry compares the
current generation and route under its write lock, then saves completion.
After notification, [Workspace synchronization](workspace/DESIGN.md#remote-trunk-inspection-and-synchronization)
checks the local checkout and records its own result. Watchdog keeps accepted red,
pending and unavailable work in
its bounded producer lane. Open work uses its current Feature repair owner;
closed work retains its accepted lineage and reports the human-approved
corrective-scope capability gate instead of reopening or enqueueing an action
that Feature cannot execute. Read-only projections do not gain mutation
authority from these receipts.

```mermaid
flowchart LR
    Review[Original review identity] --> Snapshot[merge_request_snapshot]
    Snapshot --> Heads[Exact source and target heads]
    Snapshot --> Policy[Authoritative target policy]
    Snapshot --> Results[Head-bound check generations]
    Snapshot --> Feedback[Approval and actionable feedback]
    Heads --> Health[_review_health]
    Policy --> Health
    Results --> Health
    Feedback --> Health
    Policy -. unavailable .-> Unknown[Typed transient prerequisite]
    Results -. missing or stale .-> Blocked[Typed non-green evidence]
```

```mermaid
flowchart TD
    Accepted[Fresh accepted merge identity] -->|Feature| Integration[Verify intended Epic integration and record completion]
    Integration --> PR[Open Epic PR for review and CI when ready]
    PR -->|failure| Owner[Epic team handles follow-up]
    Accepted -->|Epic merged to trunk| Pages[Read every exact-SHA result page]
    Pages -->|complete| Latest[Select newest generation per check identity]
    Pages -->|offline / incomplete| Unknown[Persist post-merge CI unknown]
    Latest --> Policy{Current target policy known?}
    Policy -->|no| Unknown
    Policy -->|yes, red or pending| NonGreen[Persist exact red or pending]
    Policy -->|all required exact-SHA green| Green[Persist exact green]
    Green --> Fence{Generation, URL, route and source still current?}
    NonGreen --> Fence
    Unknown --> Fence
    Fence -->|yes| Registry[Atomic bounded generation receipt]
    Fence -->|no| Preserve[Preserve newer evidence]
    Accepted -->|Epic| Closeout{Registered review merged on original route?}
    Closeout -->|yes| Verified[Close Epic and emit event]
    Verified --> Cleanup[Attempt safe local synchronization]
    Closeout -->|no| Actionable[Retain owner and exact prerequisite]
```

Normal evidence flow is exercised by the GitHub and GitLab scripted transport
cases in [tracking adapter tests](../tests/test_tracking_find.py), including a
confirmed empty target policy with project obligations, exact-merge pagination,
producer constraints, ambiguous names, incomplete transport, missing and stale
source evidence; review-generation tests cover compound
forge identity, atomic persistence and stale-generation replay. The integrated Watchdog Code view is
[`cascade-watchdog-code`](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and its source contract pins both normalization and classification symbols.
The [Watchdog open-review contract](watchdog/DESIGN.md#open-review-observation)
owns the next boundary: actionable normalized Feature evidence joins one Feature repair
generation. Confirmed Epic conflicts follow the registered Epic team on the
product trunk route across target advances. Pending, missing, stale, approval-only and unavailable evidence
remains a non-provider wait. The resolution-action ledger, existing team adapter and Feature action ledger
own their respective admission and restart deduplication; this package boundary adds no scheduler,
CI runner, provider launcher or merge authority.
Watchdog bounds each current normalized observation and persists it in the
canonical review registry before classification can route work. The
[War Room projection contract](war_room/DESIGN.md#accountable-open-review-projection)
defines the lossless check-name, generation and serialized-size limits. Persistence failure remains
a typed evidence-unavailable wait, so War Room and delivery projections never
derive repair authority from an observation they cannot inspect after restart.
The shared [`feature_review_views`](review.py) reader applies the same lossless
name, generation and normalized-payload bounds to current rows and to legacy,
repair-request and verification-postcheck fallbacks. It returns at most twenty
sorted checks plus an omitted count. Current open observations retain mandatory
blocker rows ahead of optional rows within that bound; an unrepresentable
mandatory blocker refuses admission. An invalid fallback cannot retain green,
verified or fresh presentation and instead names `refresh_review_observation`;
Board, Feature/Epic-room and HTTP consumers receive that same result without a forge,
provider, lifecycle or ledger write.
The same bulk review reader includes Epic-to-trunk rows, joins the exact
generation and remote pair to the Epic-owned action, and keeps operator-local
trunk synchronization separate from MR recovery. The
[War Room projection contract](war_room/DESIGN.md#accountable-open-review-projection)
owns the presentation; no runtime boundary or recovery authority is added.
Affected queued Task actions in same-Epic dependent Features retain the upstream
blocker, exact review route and material evidence generation through the
[Task delivery fence](task/DESIGN.md#durable-delivery-collaborators).
Watchdog observes evidence, Task owns retry charging, and the independent repair
postcheck remains the only release evidence.

After restart the registry and action ledger remain the only inputs to this
passive path. [`_review_health`](tracking.py) requires the exact review identity,
head pair and a non-boolean generation-bearing result for every required check;
[`_route_actionable_review_health`](review_health.py) binds those facts to the owning Epic resolution action or Feature
repair generation. [`_required_checks`](watchdog/incident_postcheck.py) repeats
the exact-head and generation checks against fresh forge evidence, and
[`mark_feature_repair_verified`](feature/repair.py) accepts only its matching
independent receipt. Display row omission never changes those authoritative
comparisons.

`REQ-CASCADE-RECOVERY-001`: Scoped parent supervision verifies the direct-child
relationship before delegating recovery. Durable attempts, acknowledgements and
verified lifecycle results are distinct evidence.
`REQ-REVIEW-REPAIR-001`: Review acceptance is evidence about a forge review and
its observed revisions; publication uses the guarded review workflow. Each
Feature registry entry retains immutable generation rows and one current
compatibility projection. Only a callback matching the current generation,
URL and source/target route can satisfy closeout; historical acceptance remains
inspectable but cannot approve later repair code.
`REQ-REVIEW-REPAIR-002`: Repair publication observes the recorded review at the
forge before selecting a route. A scoped open-review repair can refresh only its
admitted original URL, forge and source/target route; its observed generation and
heads must match before the first push, and replay joins the checkpointed action.
Merged, closed, missing or changed original reviews fail closed without creating
a follow-up. Legacy accepted-review follow-up remains a distinct route and cannot
be selected by this scoped action. Reconciliation binds callbacks to their
immutable generation and exact accepted source/target heads, while independent
target integration remains a separate closeout obligation.
Independent repair verification obtains policy and check results from the same
fresh normalized snapshot as the observed original review. Registry-cached check
facts and a prior verified phase cannot satisfy Boss closeout; the accepted merge
remains on the fresh intended Epic target.
Both Feature review polling and completion reconciliation persist
`observed_review_state` when the forge reports a merge or closure. The writer
checks the queried review URL and target, rejects conflicting source identity,
and compares the generation, route, recorded source head, closure flag and
previous disposition before updating the registry. A reopened review clears
its disposition. A replacement review or a change of route starts with a fresh
observation. A matching route can establish that the review merged even when
the recorded source head differs from the merged source. Acceptance still
requires the exact current generation, revisions and CI evidence.

`REQ-REVIEW-DELIVERY-001`: [feature_delivery_view](review.py) and its bulk form
derive a Feature's delivery phase from the canonical board row, current immutable
review generation, admitted repair action, completion event, and local
intended-target ancestry. The projection retains the accountable Feature team and
original review URL while evidence is nonterminal. `generation` includes the
admitted obligation; nullable `published_generation` identifies the independently
persisted review receipt (including generation zero), so delivery does not mistake
a pending repair for a published review. Missing, legacy, stale, or
closed-unmerged evidence cannot create accepted heads or report verified
integration. Review-disabled delivery uses the same completion-event and local
ancestry proof. These reads do not poll the forge, publish a review, admit repair,
or mutate lifecycle stores.

`DEC-REVIEW-DELIVERY-001`: Integration-required execution consumers use
[`feature_delivery_satisfies_integration`](review.py) over one current projection
per decision. Watchdog Task dispatch, Feature recovery dispatch, Boss Task
visibility and serial Feature dispatch wait on every nonterminal delivery phase.
The separate lifecycle dependency evaluator remains a planning-readiness
projection. Explicit stacked Feature dispatch may execute from its selected
predecessor branch while the predecessor is not yet integrated into the Epic;
no other consumer treats that exception as verified target delivery.

Verification for `REQ-REVIEW-DELIVERY-001` is in the
[review-generation tests](../tests/feature/test_review_generations.py), including
missing and closed-unmerged evidence, active versus published generations,
intended-target ancestry and read-only projection behavior.
The real-Git [delivery consumer tests](../tests/test_feature_delivery_consumer_gates.py)
verify Watchdog, recovery, Boss and serial/stacked Feature decisions against the
same current evidence.

```mermaid
flowchart TD
    Read[Read board, review generation, repair, event and Git evidence] --> Current{Exact current generation?}
    Current -->|open| Pending[review_pending; retain owner and URL]
    Current -->|accepted| Target{Accepted object on intended Epic target?}
    Target -->|yes, completion recorded| Verified[verified_integrated]
    Target -->|no| Verify[merge_verification_pending]
    Current -->|missing, stale or legacy| Blocked[Nonterminal explicit blocker]
    Read -->|admitted repair| Repair[repair_requested or repair_in_progress]
```

A completed direct Feature keeps its delivery receipt after the owner checkout
retires. The receipt must still match the accepted review generation, original
source, merge and intended Epic. A repaired Feature also needs its matching
verified action. When the Epic tip advances, reconciliation can refresh the
observed tip and clear obsolete publication waits after confirming the same
merge on that tip. Later configuration edits and expired open-PR polls do not
reopen a delivered Feature. A new repair, a reopened lifecycle document or
a contradictory merge observation still requires reconciliation. Stacked
delivery continues to verify its predecessor.
The [repair journey](../tests/test_late_repair_convergence.py) exercises
retirement, configuration drift, replay and a changed merge with real Git.

If a process stops after pushing and opening a review but before storing its
generation, recovery may reuse the discovered review only after a fresh forge
snapshot reports the exact source and target refs and heads for the prepared
publication and an open state. Missing or changed authoritative evidence keeps
the generation unpublished; a route-shaped review alone is not a receipt.
`DEC-CASCADE-RECOVERY-001`: Preserve a single local lifecycle authority across
team adapters, watchdog claims and Boss delivery, with repository-specific state
resolved through Workspace.

Lifecycle callers use Workspace's exact mutation-owner contract before changing
planning documents. The merged board remains suitable for status projection and
selection display, but its preferred row cannot authorize a write; ambiguity or
changed registry/branch identity fails closed with a recovery action.

Parent-checkout retirement uses that same owner contract to enumerate terminal
descendants. For a Feature it first consumes the shared delivery projection and
requires verified current-generation intended-Epic integration or an explicit
supported terminal disposition. Only then may it verify descendant Task delivery
or Feature completion evidence, persist absent Markdown records to the authorized
parent destination, and re-read them before removal. Boss remains the lifecycle
caller; Workspace owns the proof and existing board, execution, review, Git and
registry artifacts remain the only durable state. Refusal preserves the source
branch, checkout and registry.

[team_supervision.py::supervise_child](team_supervision.py) delegates Task
recovery to [Feature recovery](feature/recovery.py). A queued Task merge refused
with `not_active` while its Feature is completed is a
`parent_lifecycle_mismatch`, not a transient merge. The original action retains
its validation pair, refusal and attempts; its canonical generation binds exact
owner/status, delivery and repair identities, tested heads, review obligation,
approval/comment/dependency gates, and execution lease. An unchanged supervisor
sweep observes that generation without claiming another merge attempt. Feature
recovery passes the exact generation through the existing `feature_repair`
inspect/admit/resume operation and reports request, acknowledgement, execution,
refusal and authoritative verification as separate fields.
A dirty or staged owning Feature checkout (`local_changes` or `dirty_index`)
is a resumable delivery wait. `DEC-CASCADE-DELIVERY-DIRTY-TARGET-001`: the
[queued delivery retry](task_rollup.py) checks the actual target before claiming
an attempt, preserves the validated head pair and pending queue, and reports
the Feature-owner prerequisite. If dirtiness arrives after preflight, the
guarded merge refusal remains retryable. Neither path discards edits or
spends repeated merge attempts while the target is unchanged and dirty.
[Legacy terminal recovery](task/action_recovery.py) rearms the same original
action only after a clean target preflight and matching current source/target
validation and refusal identities. The normal merge and lifecycle gates still
apply; changed heads require fresh Task validation. A completed owned Task
also clears its legacy unkeyed `merge_blocked` monitoring cause through the
standard direct-report reconciliation; sibling and manual blockers remain.

Verification: [delivery blocker validation](../tests/task/test_delivery_blocker_validation.py)
covers staged/untracked parent edits, preserved work, exact validation, repeated
polls and resumption without replaying successful delivery.

Feature-child recovery otherwise inspects incidents and queues a deduplicated
team wakeup.
[epic/recovery.py::recover_feature](epic/recovery.py) exposes that immediate-parent
adapter. An exact open-review request is routed through
[request_feature_review_repair](team_supervision.py), which admits the shared
Feature action before asking Workspace to deliver its stable queue event. Direct
Epic authority must match the Feature parent; authenticated-human authority must
be minted by the human boundary. The projection keeps requested, admitted,
acknowledged, executing/executed, waiting/refused and verification
pending/verified states distinct and binds the action ID and generation. Queue
acknowledgement never claims execution or verification. Epic supervision also
verifies the registered Feature owner and direct Task relationship, then invokes
the same generation-bound Feature repair adapter;
other incidents retain the deduplicated handoff path. Audit recovery resolves a
`feature.feature_repair` capability for the exact Task/Feature pair, reserves and
accepts one claim, and only then invokes that adapter. Missing capability creates
one bounded investigation handoff when an eligible planning owner exists, or
retains the probe's exact operator prerequisite. A wakeup, message, or accepted
claim does not by itself perform or verify a completed-to-active transaction.
The Watchdog-owned postcheck rereads canonical owner, board, action, execution,
review and worktree registries and changes only the exact deferred incident to
verified history after every owed generation fact is proven. Projection
publication and War Room GET consume that result; neither performs the postcheck
or schedules recovery.
[review.py::ensure_feature_review](review.py) and
[reconcile_feature_review_completions](review.py) persist review state and consume
forge acceptance. Generation rows bind the repair action, forge identity,
source/target refs and observed heads, accepted merge SHA, publication action and
reconciliation status. Legacy rows are represented as generation zero; absent
accepted heads remain unknown rather than being inferred from completed board
position or a historical URL. GitHub observations request the CLI-supported
`commits` field and pin the source revision to the final commit OID; an empty or
malformed commit list is unavailable evidence. Repair publication also requires
that observed OID to equal the generation's recorded source head, so a moving
source branch is refused before publication.
Late delivery can carry a superseded completed Feature path back onto the source
branch. Review preparation restores only the exact active path named by the
durable repair receipt before pinning the tested publication SHA. The
[Feature delivery contract](feature/DESIGN.md#delivered-repair-and-publication-recovery)
joins the late-admitted original queued request across tracking authority and
product merge evidence before Boss can select publication. After forge
acceptance, target closeout mutates the Epic checkout directly; an accepted
stacked-review projection cannot bypass that target postcondition. Boss consumes
the same delivery projection before its completed-document fast path: only exact
current-generation acceptance whose merge is reachable from the intended Epic
target can emit normal completion or release retirement. Callback flags, green
checks, closed-unmerged rows and stale source/target heads remain nonterminal.
For an admitted open-review repair, Watchdog additionally binds the original
review identity, current corrected source head, authoritative normalized required
check policy/results and Epic-target integration before Boss may record the
generation verified or retire its owner checkout. Unavailable policy, check or
forge evidence remains a typed prerequisite in the existing repair action.
For a native stack move, [reconciliation](stacked_dispatch.py) follows the
same open PR to its accountable Epic. The requested route in `review_identity`
can still name the predecessor. The PR and branch APIs can also disagree about
the base commit. For a reported conflict, a material advance on the same
target can refresh the repair pin when it descends from the old pin and
matches the clean registered checkout. This lets the existing [Feature repair](feature/repair.py)
validate and publish the combined tree on the same PR. Check results for
the previous pair cannot certify it. When repair cannot start, the
[review worker](review_health.py) notifies the [Feature Lead](feature/DESIGN.md#owned-review-conflict-resolution).
An unadmitted stale wait may be replaced by changed material; previously issued
authority and incident-budget ownership are not replaced by that observation.

Under [REQ-ROOT-CHECK-001 and DEC-ROOT-CHECK-001](../DESIGN.md#periodic-delivery-checks),
the [periodic check contract](periodic_checks.py) carries a
`MandatoryReviewRequest` with the original obligation and producer/run identity,
policy provenance, exact review generation and head pair, bounded evidence
reference, next evidence step, approved scope and success predicate. The
[Watchdog owner handoff](watchdog/DESIGN.md#owner-handoff-restart-and-verification)
creates this request only from a persisted fresh failure. A check repair uses
the existing Epic resolution or Feature scoped-child path; neither the
observation nor its receipt expands team or Git authority. Independent check
restoration is a separate receipt in the same action store, not merge or
delivery acceptance. A current passing run while approval waits is evidence of
restoration only. The ordinary delivery, dependency and closeout gates remain
in force.

Implementation ownership and integrated Code views are in
[Workspace](workspace/DESIGN.md#work-ownership-and-retirement),
[Boss](boss/DESIGN.md#delivery-and-closeout),
[Watchdog](watchdog/DESIGN.md#recovery-admission-and-active-path-authority),
[Feature](feature/DESIGN.md), [Epic](epic/DESIGN.md) and [Task](task/DESIGN.md).
The authoritative [model](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
keeps these in the existing supervisor and repository containers; Python modules
are not separately deployed services. Guarded tools constrain agent operations;
repository locks serialize mutations, without claiming OS filesystem isolation.
Verification: [supervision tests](../tests/test_planning_manifest_and_team_controls.py),
[review health](../tests/test_review_health.py), and
[tracking adapter](../tests/test_tracking_find.py). The real-repository
[late-repair convergence test](../tests/test_late_repair_convergence.py) injects
the post-push/pre-receipt stop and checks unavailable, changed and exact replay
evidence across colocated and split roots.

## Owned review conflict resolution

`REQ-REVIEW-OWNER-001`: The registered Epic or Feature owner may start a
local merge through [resolve_owned_review_conflict](team_review_recovery.py).
The Epic assignment follows the original PR, owner and branches for both
conflicts and failed checks. A clean local CI correction can span several
commits descending from the leased source. Polling can continue it once the
team stops writing. [Publication](team_review_recovery.py) validates one
candidate at a time and retries a target race once within the turn. Further
movement returns to observation. A live writer or a human decision takes
precedence over resumption. The initial
observations remain in the action ledger. Each attempt uses the latest confirmed
descendant of the target and the unchanged remote source lease. The owner can
refresh the target directly between polls. When the target advances during
validation, the team retains its work and tests the updated candidate under
the same recovery budget. A changed source or rewritten target requires
reconciliation before publication.
Canonical ownership, active lifecycle and approval, original review URL and refs,
clean checkout and observed remote heads precede a private merge preview.
Owners can update product documentation and C4 during conflict resolution,
including files that Git merged cleanly. For a monitored
Feature PR conflict, the controller defaults to Git’s conflicting paths for the
pinned pair when there is one merge base and no explicit scope. The
lifecycle lock serializes the start. Each merge checkpoint records its
parents and conflict paths. Cascade checks saved resolutions against a private
merge preview, including two-parent resolutions made directly with Git.
It can merge a clean target advance on top. New conflicts go to the same owner. Restart preserves dirty and unresolved edits.
Readiness requires clean ancestry of both observed heads and, for checkpointed
merges, a fresh preview comparison. The Feature Lead can record related
implementation paths and the reason during the repair. Explicit implementation
limits and lifecycle ownership still apply. Publication and verification are separate.

[registered_review_checkouts](review.py) resolves the source and actual target
using the canonical checkout registry and persisted predecessor selection.
[clean_review_pins](review.py) checks tracked and untracked material and
[coordination_descendant](review.py) verifies Git ancestry and content.
An exact shared blob already present on the observed opposite side (including
inherited role playbooks) or an exact active-to-completed document move with
unchanged body and approval is eligible coordination evidence. A divergent
or unique material change waits for the owner. These functions serve both
Watchdog observation and Feature admission under
[REQ-REVIEW-DELIVERY-001](#delivery-and-review-boundaries); the actual
predecessor target does not establish intended Epic integration. A malformed or
unreadable canonical checkout registry yields an actionable
`review_checkout_registry_unavailable` refusal; its bytes are retained. The
[private merge material inspection](review_rebase.py) captures all merge bases,
source and target trees, clean merge tree and unresolved paths in a disposable
clone. An ambiguous base requires an owner decision. The Feature admission
[selects a lane](feature/DESIGN.md#generation-bound-late-repair) using those facts
and current scope; the owned merge tool refuses a competing Feature repair
reservation. The `cascade-teams-code` view links the checkout resolver and content proof
to the exact-pin capture. The registry writer compares the observation
revision and review generation, retaining original pins and accepted history.

```mermaid
flowchart TD
  A[Registered owner and original review] --> B{Current authority and clean source?}
  B -->|no| W[Preserve and wait]
  B -->|yes| C[Private exact merge preview]
  C -->|unauthorized| W
  C -->|authorized| D[Persist checkpoint and merge exact target]
  D -->|conflict| E[Owner semantic decision]
  E -->|restart or dirty| W
  E -->|committed| F[Recheck authority, ancestry and paths]
  D -->|clean merge| F
  F -->|current| G[Local readiness only]
  F -->|drift| W
```

The [Epic](epic/DESIGN.md#owned-review-conflict-resolution) and
[Feature](feature/DESIGN.md#owned-review-conflict-resolution) tools delegate to
the same shared function; [preview_owned_merge](review_rebase.py) uses a
temporary clone, not the owner's index. No new runtime or persistence
boundary is introduced. The existing exact-candidate board/history and lease
checks remain independent publication prerequisites.

### Accepted conflict resolution release

[Boss](boss/epic_complete.py) closes a resolved Epic PR when the forge
confirms its merge on the registered route. Publication has already checked
the resolution. Checkout maintenance follows completion and preserves local
work on refusal. Feature release still consumes Watchdog's
generation-bound original-review postcheck and target ancestry proof.

```mermaid
flowchart TD
    Publication[Settled original-source publication] --> Observe[Fresh original review]
    Observe --> Feature{Feature repair?}
    Feature -->|yes| Watchdog[Current action, owner, PR checks and Epic target]
    Feature -->|no| History{Registered Epic review merged?}
    History -->|yes| Done[Record completion and emit EpicCompleted]
    Done --> CI[Report post-merge checks independently]
    Done --> Sync[Attempt safe local sync]
    Sync --> Retirement[Verify checkout and descendants before removal]
    Watchdog --> Fence{Current evidence?}
    Fence -->|yes| Release[Feature closeout]
    Release --> Retirement
    Fence -->|no| Retain[Retain checkout and action]
    History -->|no| Retain
```

### Two-tier review recovery verification

The mandatory-review handoff is inspectable through the [native team and
supervisor Code views](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
[Watchdog](watchdog/DESIGN.md#owner-handoff-restart-and-verification) owns
observation and restoration; Tier teams retain the compare-and-set Epic
publication receipt, and Agent and Task own the metered launch checks.
[War Room](war_room/DESIGN.md) consumes persisted policy and check evidence;
its explicit token-bound recheck reaches the same deterministic observer.
No additional persistence destination or provider authority is implied.

Both admission and the final ownership check use
[`registered_review_id`](resolution_actions.py) in `cascade-teams-code`.
Some Epic reviews store only the forge URL. In that case the final path
segment supplies the number. An explicit number takes precedence and the
original URL, branches, leased source, checkout and approval must still
match. [Target refresh](review_rebase.py) accepts a proven forward advance.
A stale success cannot authorize publication on the changed pair.

The [real Git review-health scenarios](../tests/test_review_health.py)
exercise exact original-review identity, mandatory policy provenance,
owner admission, conflict and current-run restoration. The
[Feature repair delivery journey](../tests/test_late_repair_convergence.py)
crosses durable queue delivery, reserved Task validation and guarded original
review publication. [Publication safeguards](../tests/test_review_publication_safeguards.py)
and the [independent postcheck](../tests/watchdog/test_parent_lifecycle_postcheck.py)
verify that a green source run is distinct from the accepted merge, target
integration and retirement proof. [Bounded validator restart tests](../tests/test_review_recovery_journey.py)
verify failed and interrupted publication without resetting allowance.
The [native architecture browsing journey](../tests/war_room/test_architecture_browsing_browser_journey.py)
exercises the integrated model and pinned source resources.

The second adapter in [Watchdog](watchdog/DESIGN.md#periodic-team-delivery-observation)
uses the same `CheckObservation` and `CheckRequest` for unfinished owner
delivery. The existing action ledger retains the obligation independently of
the provider's result. Both planning tiers converge through
[run_planning_role_turn](agent/graph_turn.py), which binds the durable owner
event to the original metered incident (also linked from `cascade-teams-code`).
No new roster, scheduler, approval or mutation capability is introduced.

## Child cancellation and parent feedback

The [Board cancellation contract](board/DESIGN.md#child-cancellation-and-parent-feedback)
owns the checkpointed lifecycle state and parent feedback rules. Its native
`cascade-board-code` view links cancellation, feedback and disposition to their
source entry points. Workspace owns artifact teardown and checkout authority;
War Room and tier teams consume the resulting state through their existing
boundaries.

The shared lifecycle contract owns the automatic review-limit replacement proof;
Boss closeout and Feature publication consume it at the same pinned Feature-owner
revision. The route is accepted only when the cancelled Task names the exact minted
replacement and the append-only review trail contains the limit-reaching request,
replacement review, and structurally matching Git merge receipt. The pinned
Feature-owner history retains either that merge or one normalized first-parent
Task commit with the same stable patch identity for the deliverable.
Publication can include board updates in the last commit. The patch comparison
excludes the publisher's lifecycle paths on both sides. A three-way reverse
of the reviewed transition must still affect the pinned tree. The proof rereads the cancelled and completed replacement cards from
that same commit, and publication omits only the cancelled original while still
requiring the replacement's Task commit.
All other cancellations remain governed by the Board's authenticated operator
feedback contract. A Feature containing both kinds reconciles each cancelled
Task through its own route; neither proof substitutes for the other.

## From a stalled team to an operator decision

The reason a team is waiting determines who can advance it. For an unapproved
Epic, the [periodic delivery observer](watchdog/team_delivery.py) checks
[Epic readiness](epic/plan_readiness.py) before evaluating child handoffs.
A current plan and architecture with one missing role receipt can establish
an internal planning obligation after the inactivity threshold. Two current
receipts leave the plan waiting for explicit human approval. A drained queue
is one input to the observation and the existing queue and budget fences govern
execution.

The existing action store, graph checkpoint and Git repository retain different
parts of the recovery evidence. The following interfaces identify where to check
each fact when an operator sees a stalled team.

| Question | Evidence and owner |
|---|---|
| Which role still owes a sign-off? | Epic computes readiness against the plan revision and published architecture. Its sign-off writer checks the acting role and persists a matching receipt. See the [Epic implementation](epic/planning_signoffs.py) and `cascade-epic-code`. |
| Has an owner decision already been recorded? | Task stores the decision and resolution on the original action under the lifecycle lock. Reusing the same identity with changed details fails. See the [decision store](task/action_recovery.py) and `cascade-task-code`. |
| Has the team received the work? | Workspace compares durable queue input with the checkpoint cursor and rejoins eligible work under the graph lock. Watchdog independently checks the original obligation. See [periodic delivery observation](watchdog/DESIGN.md#periodic-team-delivery-observation). |
| Can the operator checkout advance? | Workspace inspects local and fetched heads, working bytes and staged object identities. Boss consumes the synchronization and physical-history proofs at closeout. See [operator checkout evidence](workspace/DESIGN.md#operator-checkout-evidence). |
| Can another child run after cancellation? | Dispatch checks recorded parent feedback. Verification of a particular cancelled child also needs its cleanup and matching disposition in the surviving parent. See [Board](board/DESIGN.md#child-cancellation-and-parent-feedback). |

The [native views](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
place observation, receipts, synchronization and lifecycle feedback under the
Service container. War Room reads stored team observations. Its authenticated
recheck uses the displayed token to refresh the observation. Periodic admission
owns queue authority for a role inquiry.

## Branch and stacked-review recovery boundaries

`REQ-CASCADE-GIT-RECOVERY-001`: An integration-branch retry belongs to the team
named by its original action. [The team retry entry point](team_branch_recovery.py)
checks the action kind, owner and affected work ID before recording a decision
and resuming the original action. [Workspace's guarded update](workspace/branch_synchronization.py)
rechecks the selected base, checkout, active owner, dirty state and concurrent
writer under its lifecycle lock. A refusal retains the action and reports its
reason and conflict paths; it does not grant a new branch writer.

`DEC-CASCADE-GIT-RECOVERY-001`: Keep the Task action ledger as the restart and
idempotency boundary for an owned branch retry. The team wrapper delegates Git
mutation to Workspace instead of maintaining a second branch state store. Git
refs and the registered checkout remain the physical history authority.

An accepted dependent review on a completed predecessor has a distinct route.
[Stacked gap classification](stacked_review_recovery.py) binds the original
review and intended Epic to one durable Epic decision action. Its completion
blocker prevents generic rollup from treating acceptance on the predecessor as
integration into the Epic. [Boss's delivery gate](boss/DESIGN.md#child-completion-evidence)
still requires current merge and intended-target proof. The original review
identity remains the reference for subsequent observation.

`REQ-STACK-RECOVERY-001`: Recovery of an accepted dependent review retains its
original URL, source branch and exact source commit, original target, accepted
merge commit and review generation. A fresh observation of that same forge
review must agree with those pins before a native target move can be admitted.
The observed target commit, current required-check identity and exact accepted
merge result are separate evidence. A deleted predecessor ref does not erase an
accepted merge; immutable Git objects and the retained receipt can establish
ancestry when the ref is absent. Missing objects, a contradictory receipt or an
unavailable forge observation hold the original action with a typed prerequisite.

`DEC-STACK-RECOVERY-001`: Keep original identity and acceptance in the review
registry, target selection in the existing dispatch record, and Git objects as
physical ancestry evidence. Recovery creates no replacement predecessor ref or
second review. [Boss](boss/DESIGN.md#delivery-and-closeout) owns release only
after canonical Feature completion and intended-Epic integration are proven;
[Workspace](workspace/DESIGN.md#req-workspace-stack-002) supplies physical Git
evidence. This keeps a locally lagging completion document from becoming an
unverified acceptance shortcut.

If both [stacked reviews](boss/DESIGN.md#stacked-review-closeout) merge
before polling, the parent's forge receipt can establish
the deleted branch tip before parent closeout. On a route allowing operator
delivery, a registered sibling merge accounts for an advanced parent source
only when both published parents and the child's entire tree match. Required
reviews still apply. After proven Epic integration, closeout can carry the
local Feature's exact completion move onto an unchanged active Epic card.

The native `cascade-teams-code` view links
[`review_target_branch`](stacked_dispatch.py) and
[`reconcile_stacked_native_retargeting`](stacked_dispatch.py) to selection and
replay. [`_verified_unpublished_target`](stacked_dispatch.py) checks the Epic head and
repeats the predecessor observation before saving. The dispatch record pins
the accepted merge and both observed heads. [`ensure_feature_review`](review.py)
checks these pins again after publication preparation. A changed head or route
requires another observation before either branch can be pushed. Native moves preserve
`original_target_branch` in the registry before clearing the dispatch dependency.
A retry after an interrupted dispatch write rechecks the same review.

```mermaid
flowchart LR
    Review --> Route{Current source and base?}
    Route -->|native Epic| Registry[Guard registry update] --> Dispatch[Mirror base]
    Route -->|merged on predecessor| Objects[Verify stack commits] --> Receipt[Pin acceptance]
    Route -->|changed| Wait[Refresh identity] --> Review
    Objects -->|unavailable| Wait
    Receipt --> Integration[Verify predecessor and Epic before closeout]
```

The [C4 model](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
place the route comparison in `cascade-boss-code` and the forge observation in
`cascade-watchdog-code`. [Stacked recovery tests](../tests/test_stacked_review_recovery.py)
and [review generation tests](../tests/feature/test_review_generations.py) are
the inspectable behavior references.

```mermaid
sequenceDiagram
    participant Team as Owning team
    participant Action as Durable action ledger
    participant Git as Workspace guarded update
    Team->>Action: Load original action and check owner
    Team->>Git: Retry selected branch update
    alt Exact base and clean owner checkout
        Git-->>Action: Verified merge SHA or no-op
        Action-->>Team: Completed original action
    else Conflict, writer or changed authority
        Git-->>Action: Reason and affected paths
        Action-->>Team: Await owner decision on same action
    end
```

The [native Teams Code view](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
includes both entry points. The branch retry invokes the Workspace update.
The stacked-gap classifier persists the Epic decision through the action ledger.
Their source ownership is recorded in the [C4 model](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [source contract](../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json).
Verification: [branch synchronization](../tests/workspace/test_branch_synchronization.py),
[stacked review recovery](../tests/test_stacked_review_recovery.py), and the
[scripted delivery journey](../tests/lifecycle/test_approval_to_rollup_scenario.py).

## Unpublished stacked review selection

**REQ-STACK-ORDER-001**. [First publication](feature/publication_stack.py)
follows the open PR chain starting at the owning Epic. The next ready Feature
integrates the last published source revision and targets its branch. Neither
the Feature index nor an unpushed working branch determines publication order.
First publication uses a nonblocking workspace file lock from
selection through PR registration. Concurrent finishers retry on rollup,
leaving other teams free to work. Execution continues to follow the
declared dependencies. Existing reviews keep their recorded route until the
forge retargets them. Existing forks retain the prior multi-head dispatch
behavior until they drain.

**DEC-STACK-ORDER-001**. Ordering starts at publication so the controller
does not maintain a chain of empty draft reviews. Clean integration uses the
pinned published commit. A conflict wakes the Lead with `FeatureStackConflict`
and reuses the [owner repair turn](feature/review_recovery.py). On retry the
controller checks the merge parents and paths and reselects the tip before
opening a PR. The [publication tests](../tests/feature/test_publication.py)
exercise private predecessor changes, repeated attempts and conflict resolution.

**REQ-STACK-REVIEW-001** keeps the selected predecessor for active reviews
and delegates their target changes to native retarget reconciliation. For an
unpublished dependent with a predecessor targeting the Epic, the
[selection service](stacked_dispatch.py) checks the configured forge before
branch update or initial publication. Require the original source and intended
Epic, accepted merge, source ancestry of the merge
and merge ancestry of both observed targets. The local Epic commit must have
one canonical completed predecessor document owned by this Epic. Read
matching planning files at that same commit and exclude only [recognized
prose evidence](board/parse.py) from the count. A misplaced card bearing
frontmatter still prevents a target change.

Stacked dispatch permits independent siblings to run in parallel. For a
reopened predecessor the document stays active through merge. A same-Epic
dependent can start once the registered review and its repair publication
receipt agree on the action, generation and both commits. A local merge or
earlier publication cannot release that dependency. Serial mode still waits
for sibling completion and integration.

**REQ-STACK-COVER-001** requires [plan_feature_dispatch](stacked_dispatch.py)
to let an approved dependent start with open prerequisite PRs when stacking
is enabled. Prefer a single declared branch that covers the open predecessors
and, for mixed stacks, the Epic head. Otherwise pin the Epic and each open
review's published commit on its original same-Epic branch. Missing inputs
or conflicts keep the Feature queued. Preserve the normal merge requirement
when stacking is disabled.

For a join with published review revisions, compare those commits and fork
at the single covering commit when one exists. Each revision must still be
reachable from its registered branch. Local closeout commits can diverge
after publication, and an unpublished merge can make two independent PRs
look related. Neither changes coverage. Keep the local heads for the
synchronization race checks. Only older reviews without any published pins
use local ancestry and verified relocation history.

**DEC-STACK-COVER-001**. A PR can target only one branch. For parallel reviews,
[_combine_stack_heads](stacked_dispatch.py) starts a detached checkout at the
Epic revision and merges published inputs in Feature ID order. This leaves
each predecessor's checkout and review intact and excludes later private work.
Recheck the selection before saving the inputs. Use the combined commit as
the dependent checkout base and the Epic as its PR target. The PR lists the
inputs to explain its cumulative diff. For a single selected predecessor,
[Workspace](workspace/DESIGN.md#req-workspace-stack-001) still verifies
coverage before lifecycle synchronization. See `cascade-teams-code` and
[dispatch through review creation](../tests/test_stacked_dispatch_integration.py).
The [browser test](../tests/war_room/test_late_mint_feature_approval_e2e.py)
follows one approval through a queued wait and a single team kickoff.

A stale open registry entry can lag a native merge. For the initial ordinary
generation, verify an advanced source from the original pin, the second parent
of the actual merge, and the observed target's ancestry. This evidence changes only the dependent's target.
Scoped repairs retain their own exact candidate requirements.

**DEC-STACK-REVIEW-001** performs network observation outside the selection
write and rechecks the dispatch choice, review state and local head under the
lifecycle lock. Only the dependent selection moves. The predecessor registry
and original receipts remain intact. [Review publication](review.py) checks
the advertised predecessor head against the local branch when the review
still targets a Feature. The dependent may push its own source. It cannot
create a missing predecessor branch or record the Epic SHA as the stack head.

Two independent siblings can acquire a review order during publication.
[Stack reconciliation](review.py) and [gap detection](stacked_review_recovery.py)
recognize that order using the persisted predecessor, destination and
publication base. The base must match the child review's target revision
and be an ancestor of the published child source. Both Features must belong
to the same Epic. Their planning dependencies stay unchanged.

If GitHub reports the intermediate branch missing after merge, the accepted
parent review can establish its final source only when that source is exactly
the child's merge commit. Keep all original review identity, integration
and completion checks. A lookup timeout or an unrelated parent revision
leaves the child waiting. See the [stack replay tests](../tests/test_stacked_review_recovery.py).

**REQ-STACK-REVIEW-002** requires a dependent with one selected predecessor
to target its published revision while that PR remains open. Changes confined to the
predecessor's local checkout must stay private and cannot prevent publication.

**DEC-STACK-REVIEW-002**. [_stacked_target_matches](review.py) verifies the
selected branch and the advertised revision against the open review.
Changes after the fork stay on the predecessor. For shared history ahead of
the PR, [_completion_delta](review.py) recognizes the completion move and
optional removal of the dependent backlog card. If the registered fork also
inherited private documentation, [publication](feature/DESIGN.md#stacked-publication-history)
rebuilds the dependent directly on the advertised commit. The publisher
rechecks the open review, local branch and advertised head before pushing
the dependent. The predecessor checkout, remote and review stay unchanged. [Scripted retry coverage](../tests/lifecycle/README.md#interrupted-stacked-publication)
exercises the refusal and recovery paths.

**REQ-STACK-REVIEW-003**. When publication frees the active Feature slot,
an eligible approved sibling must start once, even if a dependent branch
still carries an active copy of a completed predecessor.

**DEC-STACK-REVIEW-003**. Reuse [board selection](workspace/DESIGN.md#work-ownership-and-retirement)
and ordinary approval reconciliation. The declared dependencies determine
the stack base. Two siblings can target the same open predecessor PR.
Finishing the first sibling frees the slot without adding a dependency or
requiring another approval.

```mermaid
sequenceDiagram
    participant A as Automation
    participant S as Stack selection
    participant F as Forge
    participant G as Local Git
    A->>S: Recheck refused dependency set
    S->>G: Resolve refs and independent heads
    alt Missing published inputs
        S-->>A: Keep queued and identify missing revisions
    else Unique covering head
        S-->>A: Use the covering branch
    else Parallel reviews
        S->>G: Combine published commits on a detached Epic checkout
        alt Clean combination and stable inputs
            S-->>A: Start from combined commit and target Epic
        else Conflict
            S-->>A: Keep queued and report paths
        end
    end
    A->>S: Prepare dependent with one selected predecessor
    S->>F: Observe predecessor review and exact checks
    S->>G: Check merge ancestry and completed document
    alt Verified direct Epic integration
        S-->>A: Store Epic target with predecessor receipt
    else Open predecessor with private changes
        S->>G: Verify shared history and advertised ancestry
        opt Fork inherited unpublished documentation
            S->>G: Remove inherited notes from each Task tree in a private index
            G-->>S: Return reversible candidate or report conflict
        end
        S->>F: Check open review identity and current source
        alt Evidence matches and heads remain stable
            S-->>A: Publish dependent against advertised head
            A->>G: Read current plans from owning checkouts after closeout
            A->>S: Reconcile approved siblings using declared dependencies
        else Evidence unavailable or changed
            S-->>A: Retain active Feature for retry
        end
    else Missing or conflicting evidence
        S-->>A: Preserve selection and report prerequisite
    end
```

## Stack publication recovery

The [Feature publisher](feature/DESIGN.md#stack-publication-recovery) binds [Task validation](task/DESIGN.md#stack-publication-recovery) to Git recovery refs. [Watchdog](watchdog/DESIGN.md#stack-publication-recovery) observes the registered checkout while the review owner retains push authority.

The producer calls [wake_selected_review](automation.py) with the owner ID, registered row captured before observation (including generation) and normalized host snapshot with URL and both branches. Registry equality fences superseded responses. Only merged observations enter [completion](completion_reconcile.py).
