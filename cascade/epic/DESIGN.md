# Epic team design

Purpose: run the persistent strategic team that owns Epic planning, decisions, approvals, and Feature coordination. Interfaces are Epic graph/boot/wiring, guarded tools, approvals, briefing/checkpoint state, and amendment reads. Owns `REQ-EPIC-001` (strategic context persists) and `DEC-EPIC-001` (Epic tools are scope-guarded).

Evidence: source and test references are linked from the implementation, navigation, activation, and turn-lifecycle sections below.

Known gaps: persistence and activation declarations require validation against the reconstructed pinned Code contract.



## Integration review

Under [REQ-EPIC-INTEGRATION-CI-001](../../DESIGN.md#scripted-feature-delivery),
the Epic team owns integration checks on the open Epic PR. Once the Features
are delivered, [Boss](../boss/DESIGN.md#epic-remote-acceptance) publishes the
review against the configured remote trunk. The operator can review while
checks run. In CascadeCode the required GitHub check runs full pytest
discovery, including browser and diagram journeys, before merge. The
product push runs a small board and rollup check while Cascade tracks
the landed revision. The monitor closes the Epic when the forge reports the
registered PR merged on its original route. It then attempts a safe local fast-forward. [Watchdog](../review_health.py) sends a confirmed failure to the
Epic team with the original review and failing check. The team chooses a
scoped correction or plans a follow-up Feature when the work needs its own
scope. Completed Feature reviews stay closed. Normal scope limits and repair
budgets still apply.

## Initial activation checkout preparation

`REQ-EPIC-ACTIVATION-001`: An approved brief can share its remote base tree
with historical Feature and Task records. [Checkout preparation](activation.py)
preserves committed history and the automated board's pending assignments.
A manual board keeps pending work on trunk. If a completed Task still
references a pending Feature, retain its parent plan alongside it in the
Epic checkout. Split projects keep the tracking
checkout as the board owner. Invalid duplicate IDs fail before activation.
Fix the source and refresh to retry, including after interrupted provisioning.

**DEC-EPIC-ACTIVATION-HISTORY**. Both [checkout preparation](activation.py)
and [Feature relocation](../watchdog/dispatch.py) use `completed_task_parents`
to avoid orphaning a completed Task in the base for the next Feature.
[Workspace selection](../workspace/DESIGN.md#work-ownership-and-retirement)
gives the active checkout priority over the preserved plan.

The [Watchdog activation contract](../watchdog/DESIGN.md#interrupted-epic-provisioning)
controls reuse of a previously provisioned checkout. Only after live Epic
materialization does normal activation write the authorization event and begin the
planning run; preparation is not an execution authorization.

The [War Room confirmation boundary](../war_room/DESIGN.md#capability-aware-activation-confirmation)
revalidates the complete five-role selection and its document, inventory, and
configuration identities immediately before calling the Watchdog transaction.
Inside the lifecycle lock, [`_activate_epic`](../watchdog/dispatch.py) admits the
exact candidate against fresh capability evidence. For automated colocated
activation, [`activate_epic_on_worktree`](activation.py) materializes the
accepted provider, model and reasoning maps, and Flex value in the registered
Epic checkout, from the exact committed brief or snapshot. For manual or split
tracking activation, [`_persist_activation_selection`](../watchdog/dispatch.py)
persists the selection in the applicable document owner. Both precede
checkpoint rotation, activation event, boot, and provider launch. See
[Workspace writer destinations](../workspace/DESIGN.md#lifecycle-and-mutable-architecture-evidence-destinations).
The
persisted concrete fields and their versioned `accepted_selection` record are
the sole activation authority for that run;
provider-neutral preferences remain authoring input. Legacy concrete fields use
the same representation and an unavailable legacy provider requires an explicit
replacement.

The source document revision and canonical selection fingerprint fence the
write. A revision mismatch refuses unless the exact fingerprint is already
persisted, making persistence retries idempotent without accepting a different
selection. Typed stale, malformed, unavailable, and capability refusals reach no
activation side effect. Once persistence succeeds,
[`begin_activation_run`](checkpoint.py) rotates the prior checkpoint only after
the document move/worktree materialization and immediately before the unique
`EpicActivated` event.

The [integrated lifecycle scenario](../../tests/watchdog/test_accepted_selection_lifecycle.py)
checks the persisted record before observing that event, then follows the same
record through descendant creation and restart boot.

```mermaid
sequenceDiagram
    participant HTTP as Confirmation route
    participant Admission as Selection admission
    participant Store as Canonical Epic document
    participant Lifecycle as Epic activation
    participant Checkpoint as Epic checkpoint
    HTTP->>Admission: Candidate + document/inventory/config identities
    alt stale, malformed, unavailable, or incompatible
        Admission-->>HTTP: Typed refusal
    else accepted
        Admission->>Store: Compare revision/fingerprint; materialize and commit in owner
        Store->>Lifecycle: Read persisted authority
        Lifecycle->>Checkpoint: Begin a fresh run
        Lifecycle-->>HTTP: One EpicActivated result
    end
```

## Readiness projection versus authorization

The board API calls `project_epic_plan_readiness` with its coherent response board
snapshot. This avoids one complete registered-worktree scan per visible unapproved
Epic. The public compute/require paths used for action authorization continue to
refresh dependencies and do not trust that UI snapshot, even when a caller supplies
a cached board. Both paths share the same readiness calculation and explanations;
only their evidence acquisition differs.

Both planning roles and the approval service use
[`epic_feature_plan_ids`](planning_signoffs.py) to find non-cancelled Feature
records whose parent is the Epic. A written breakdown or a child ID in the
Epic alone cannot establish scope. If this set is empty, the sign-off tool
returns `missing_feature_plans` with instructions to list the children and
mint missing Features before reviewing the updated revision. The refusal
writes no evidence or receipt. A signed plan that loses its last Feature
also returns to planning on the board. The team checks the breakdown against
the actual records because the number of intended Features depends on scope.

For the return-to-backlog control, `return_graph.load_snapshot` reads execution
views for all Task members in one batch. Each member’s quiescence check uses
that snapshot to identify queued or running Tasks alongside live graph turns.
An Epic with no Task members skips the execution-ledger read.


## Software dependency verification and bootstrap

`REQ-EPIC-SOFTWARE-001`: Existing installations must be checked in their
declared execution environment without installation approval. Only a current,
independently authorized installation binding and execution policy may admit
setup mutation. The evidence gate requires matching environment, version,
integrity binding and expected verification output. For a displayed selection, [the approval journal](dependency_approvals.py) reuses current-schema approvals for matching bindings under the dependency lock. This preserves the original actor and verification request across retries and restarts. Separate feasibility
requirements and their evidence remain distinct from ordinary version checks.

`DEC-EPIC-SOFTWARE-001`: The bounded local executor distinguishes the repository
identity from the execution worktree. When a declared target matches the
registered owning Epic checkout of the configured local repository, resolve
that checkout from the canonical ownership registry, not from a caller-supplied
path, and execute there. Keep the configured executor for other targets;
mismatched environments fail closed. This preserves split product/tracking
repository isolation and avoids false missing-installation results.

`DEC-EPIC-SOFTWARE-002`: A read-only check binds the manifest's selected version
and evidence digest; local manifest/lock provenance does not have to be an
installation distribution checksum. Setup continues to require immutable
installation integrity, exact binding and current independent authority.
Manifest authoring specifies an expected literal output substring (or
`success` when the recipe asserts the result) and leaves both feasibility
lists empty when no separate proof is needed.

`DEC-EPIC-SOFTWARE-003` — The first declaration requests optional
[project tool paths](../workspace/DESIGN.md#advisory-ui-verification) from
Workspace. The planner can read the local guide without acquiring external
software. Shared files survive Epic cleanup so a later Epic can verify them
in place. An absent or mismatched file leaves the new Epic blocked until its
own checks pass. Existing manifests retain their original destinations.

The policy check distinguishes a trailing exclusion of global skill
installation on a local archive from an affirmative global scope. It checks
the destination separately and refuses an explicit `--global` operation
under the default policy. The reviewed scope remains intact in the journal.

| Implementation | Responsibility |
|---|---|
| [authoring_context](dependency_declaration.py) | Describes the observed execution identity and verification contract. |
| [resume_dependency_bootstrap](dependency_resume.py) | Serializes same-Epic inspection, authorized setup and verification; records durable attempts and resumes planning only when ready. For installation approvals, replay of completed verification calls [submit_dependency_planning](../workspace/kickoff.py) without repeating setup until the [graph worker](../workspace/kickoff.py) records a handoff under `.cascade/dependency_operation_locks` keyed by action. A crash after graph acceptance but before receipt persistence can resubmit the same message ID. |
| [run_dependency_operation](dependency_runner.py) | Applies the exact operation, evidence and mutation-authority gates. |
| [_require_policy_allows](dependency_evidence.py) | Checks scope, destination and operation independently of the installation approval. |
| [for_epic_environment](local_dependency_executor.py) and [LocalBoundedDependencyExecutor](local_dependency_executor.py) | Resolve the trusted local checkout, enforce environment matching and execute with bounded time/output. |

```mermaid
flowchart TD
    Resume[Resume / team check] --> Inspect[Read-only verification in trusted target]
    Inspect --> Ready{Current evidence ready?}
    Ready -->|Yes| Continue[Resume planning]
    Ready -->|No| Authority{Current installation approval and policy?}
    Authority -->|No| Block[Persist actionable blocker]
    Authority -->|Yes| Setup[Exact bounded setup]
    Setup --> Verify[Recheck]
    Verify -->|Ready| Continue
    Verify -->|Blocked| Block
```

The [War Room retry contract](../war_room/DESIGN.md#software-dependency-retry)
owns browser delivery identity, not installation authority. The existing
`cascade-epic-code` view links the runner to policy and execution.
The [dependency check workflow](../../tests/epic/test_dependency_check_workflow.py),
[operation authority](../../tests/epic/test_dependency_operation_authority.py),
[runner](../../tests/epic/test_dependency_runner.py),
[local executor](../../tests/epic/test_local_dependency_executor.py) and
[resume](../../tests/epic/test_dependency_resume.py) tests cover reuse,
refusal and recovery.

## Resolved dependency review evidence

`REQ-EPIC-REVIEW-001`: The informational companion implements the Epic-local
evidence boundary of [REQ-ROOT-DEPENDENCY-001](../../DESIGN.md#software-dependency-review-and-approval).
A schema-1 snapshot binds the canonical manifest revision and content digest,
target identity, pinned input revisions and artefacts, and selected extras and
constraints. Only matching complete closures support a deterministic package
delta. Missing or ambiguous closures do not establish an empty review. Metadata
distinguishes known, evidenced none, unknown and not assessed; licence facts
retain their individual provenance. No review row is an installation binding.

`DEC-EPIC-REVIEW-001`: Keep normalized review evidence in the owning planning
repository's `docs/epics/2_active/_dependency_reviews/{epic_id}.json`, separate
from canonical declarations, verification and approvals. Reuse the dependency
state lock, optimistic revisions, atomic replacement and scoped Git commits.
In split storage the target repository supplies the registered Epic base
revision and the tracking repository owns the snapshot. Artefacts may name
only configured repository identities and pinned regular Git files, verified
against their SHA-256 digest; reject escaping or symlink paths. Limit input
and persisted data to 8 MiB, each closure to 4096 packages, text to 4096
characters and diagnostics to 32. Redact credentials before persistence.
The companion records evidence rather than executing packages. Normal owned
[manifest authoring](dependency_manifest_authoring.py) invokes
[acquire_dependency_review](dependency_review_acquisition.py) after durable
declaration and before verification. Acquisition reads static pinned project
inputs from the registered target base and proposed revision, uses matching
report evidence or the trusted local Python wheel-only dry-run resolver, and
normalizes selected marker/extra edges. Resolution runs outside the state lock;
publication rechecks context and manifest identity. Unsupported inputs or
failed resolution produce incomplete diagnostics without undoing the declaration.
Retries reuse the retained baseline, not installed software. Explicit context
changes require reviewed recapture; prior provenance remains in Git.

| Implementation | Responsibility |
|---|---|
| [acquire_dependency_review](dependency_review_acquisition.py) | Pinned input discovery, bounded resolution, normalization and guarded publication before verification. |
| [ReviewSnapshot, ResolutionEvidence, ResolvedPackage](dependency_review.py) | Schema-1 normalized records, attributable metadata and context identities. |
| [read_dependency_review](dependency_review.py) | Bounded read of the registered planning owner; absent is distinct from invalid; no repair or creation. |
| [write_dependency_review](dependency_review.py) | Validate revision, canonical manifest, target, registered base and pinned artefacts under the shared state lock. |
| [recapture_dependency_review](dependency_review.py) | Explicit changed-context publication; immutable prior baseline retained in Git history. |
| [calculate_package_delta](dependency_review.py) | Pure selected-closure comparison by normalized ecosystem/name, exact version and distribution identity; merge shared incoming attribution. |
| [project_package_review](dependency_review.py) | Bounded informational read model, checking manifest and persisted target/base identities without executing resolution. |
| [project_dependency_status](dependency_status.py) | Attach review to every canonical status result without changing readiness, bindings or diagnostic authority. |

```mermaid
flowchart TD
    Input[Normalized evidence] --> Lock[Dependency state lock]
    Lock --> Match{Manifest, context and pinned inputs match?}
    Match -->|No| Reject[Reject current publication]
    Match -->|Yes| Baseline{Baseline unchanged or explicit context recapture?}
    Baseline -->|No| Reject
    Baseline -->|Yes| Save[Atomic companion and scoped commit]
    Save --> Reload[Read same baseline after restart]
    Reload --> Delta{Matching complete closures?}
    Delta -->|Yes| Rows[New and replacement packages only]
    Delta -->|No| Incomplete[Incomplete or stale evidence]
```

A changed manifest may retain the prior baseline as historical evidence in a
stale or incomplete snapshot. Deliberate recapture requires a changed base,
target or selection and a Git-backed owner; ordinary proposed-evidence updates
cannot replace the baseline. The pure calculator rejects unresolved selected
edges and ambiguous duplicate distribution identities. Resolver-specific marker
and closure completeness are acquisition evidence, not inferred from the installed
environment. The canonical verification/bootstrap flow above remains independent.

Status readers compare persisted manifest revision and digest, target identity,
registered target repository and Epic base, and validated closure input/selection
identities. They do not re-resolve pinned inputs or consult Git. Explicit
`none_required` and matching complete empty deltas are distinct from missing,
invalid, incomplete or stale evidence. The package overview is limited to 200
whole rows and 1 MiB of JSON; total and omitted counts and an incomplete
diagnostic expose any omission. Licence absence is unknown, not clearance.
The persisted snapshot remains available for inspection across reloads.

The [integrated team model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
include the evidence collaborators in `cascade-epic-code`: authoring, acquisition,
companion reads/writes and recapture, delta and status projection alongside the
independent execution and verification collaborators.
Verification: [resolved dependency review fixtures](../../tests/epic/test_dependency_review.py)
cover delta, shared attribution, errors, owned persistence and reload, recapture
and split repository provenance. [Status projection fixtures](../../tests/epic/test_dependency_status.py) cover the shared canonical read model and review bounds.

## Implementation and navigation

[Plan readiness](plan_readiness.py) calls
[`current_valid_sign_offs`](planning_signoffs.py) to determine which roles owe
a receipt. [`canonical_plan_revision`](planning_signoffs.py) resolves the last
commit touching the plan document when the caller supplies no revision. The
reader accepts the signed revision or the same regular Git blob at the same
plan path across histories, checks dependency evidence,
and filters by the current architecture
unit when the caller supplies it. Restart preserves the original role, revision and time.
Changed or unreadable blobs leave the affected role owing a signature. The owning role writes its
receipt through [`sign_off_epic_plan`](planning_signoffs.py). The [approval
service](../approvals.py) checks readiness again when the operator approves.

The [native C4 views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
show the receipt reader and canonical plan revision resolver in
`cascade-epic-code`. The
[sign-off tests](../../tests/epic/test_planning_signoffs.py) exercise receipt
invalidation and the approval boundary.

The [C4 team view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) has key
`cascade-team-components`; the parent view is `cascade-supervisor-components`.
See the [cross-team execution diagram](../DESIGN.md#team-execution).
This team is a checkpointed LangGraph, not a separate operating-system service.
The manager and architect execute within the supervisor's bounded turn lifecycle.

```mermaid
flowchart LR
    Boot["boot.py: activation"] --> Graph["graph.py: ensure_epic_graph"]
    Wiring["wiring.py: role execution"] --> Graph
    Graph --> State["state.py: graph state"]
    Graph --> Registry["registry.py: scoped tools"]
    Graph <--> Checkpoint["checkpoint.py: SQLite saver"]
    Graph --> Runtime["agent runtime / provider turn"]
```

| Implementation | Responsibility |
|---|---|
| [boot_epic](boot.py) | Validates accepted authority before seeding activation context and role selections; refusal leaves the graph unseeded and launches no provider. |
| [graph.py](graph.py) | Compiles the graph, ingests events, executes role turns, and assigns each authored manager/architect reply a durable ID before checkpoint persistence. |
| [state.py](state.py) | Defines checkpointed role, message, and queue state. |
| [checkpoint.py](checkpoint.py) | SQLite state under `.cascade/checkpoints/<work-id>.sqlite`; thread ID is the work ID. |
| [`_activate_epic` / `_persist_activation_selection`](../watchdog/dispatch.py) | Revalidate, fingerprint, and commit accepted concrete authority before this team's checkout, checkpoint, event, or boot is authorized. |
| [mint_feature](mint.py) | Commits each backlog Feature spec in the parent Epic's registered checkout, or in the tracking repository when product and tracking are split. Copies the complete accepted selection and updates the Epic's Feature breakdown. See the [Feature plan template](#feature-plan-template). |
| [epic_write_doc](scoped_docs.py) | Checks parent ownership and backlog placement for Feature writes. |
| [registry.py](registry.py) and [wiring.py](wiring.py) | Scoped tool registration and execution wiring. |
| [role skills](../watchdog/role_skills.py) | Resolves the default playbooks, including design authoring/review. |

## Feature plan template

`REQ-EPIC-FEATURE-TEMPLATE-001` — A newly minted Feature must give the team a
place to record affected diagrams without changing the operator-approved
scope. Scope and acceptance criteria must remain outside delegated sections.

`DEC-EPIC-FEATURE-TEMPLATE-001` — [`_feature_body`](mint.py) places
`### Diagram impact inventory` inside `## Architecture and verification plan`
before `## Task breakdown`. This keeps diagram work within an existing planning
section even when the team fills it in after Epic approval. The
[Feature reader](../feature/DESIGN.md#approval-evidence-and-readiness) handles
standalone headings in existing plans.

The [minting tests](../../tests/epic/test_mint.py) check the heading hierarchy.
The [`cascade-epic-code` view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
traces `mint_feature` through `_mint_feature` to the template.

## Turn lifecycle

```mermaid
flowchart LR
    Start --> Ingest
    Ingest --> Manager
    Manager --> Architect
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
An incident-related manager or architect turn carries the original incident,
claim and unique provider-operation identity through the shared Agent runner;
missing or refused Task-owned budget admission launches no provider.
An Epic recovery assignment is limited to the registered Epic capability and
its declared evidence inputs. Missing registration or policy authority remains a
named wait or one deduplicated handoff. Epic acknowledgement and publication are
durable owner results, not authority to resolve the original incident.

Verification: [graph and lifecycle tests](../../tests/epic/).

The two roles run sequentially within each invocation. Their durable context survives child work turnover; the graph does not spawn a parallel role process for each node.

Libraries, provider/MCP wiring, and the precise sandbox boundaries are described in [Team libraries, wiring, and isolation](../DESIGN.md#team-libraries-wiring-and-isolation).

The integrated Structurizr code view is `cascade-epic-code`. From the supervisor components view, Explore **Epic team**; select a code node for its pinned source. This view is the navigable implementation structure; the diagrams above supplement it with lifecycle context.

## Owned mandatory review resolution

`REQ-EPIC-REVIEW-CHECK-001`: The Epic owner may resolve a confirmed mandatory
red on its original open implementation review through
[`publish_review_resolution`](review_recovery.py). The
[shared resolution admission](../resolution_actions.py) binds the material
initial check generation to the registered PR, branches and owner. A
cleanly mergeable source with a failing job still needs a correction.
The same team investigates any conflict introduced while integrating the
latest target. [Publication](../team_review_recovery.py) preserves committed
work and repeats validation when the candidate changes. An unchanged
source is not a corrected publication. The owner may be a completed document
staged in its registered Epic review worktree, with approved plan and an
unverified open implementation review; that staging is not final closure.

The Epic team owns failures on its integration PR after a Feature merges
and its team retires. It may correct delivered code and tests within the
approved repair scope, run focused checks, commit on the registered Epic
branch and publish through the original action. Additional scope belongs in
a new Feature. The owner checks the publication result and reports any
remaining prerequisite.

[`local_review_resolution_ready`](../team_review_recovery.py) and
[`publish_team_review_resolution`](../team_review_recovery.py) retain the
clean-checkout, source ancestry, target integration, exact candidate,
bounded validator and lease gates. If the admitted pair merges cleanly, the
supervisor can continue the original action without an owner turn. An exact
conflict leaves the registered checkout for the scoped owner. The stable owner
inquiry uses the Task-owned allowance and normal role tools. The
[shared publication safeguards](../DESIGN.md#review-publication-safeguards)
govern recovery from an interrupted push. The next original-review observation
can settle the existing action and advance the review registry. Watchdog owns check restoration
and Boss owns acceptance and target integration; see
[owner handoff](../watchdog/DESIGN.md#owner-handoff-restart-and-verification).
The [Epic Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
`cascade-epic-code` links the owner admission to the Watchdog mandatory route
and the Agent metered turn. Verification: [real-Git Epic review health scenarios](../../tests/test_review_health.py).

## Immediate-child recovery

`cascade-epic-code` links the scoped registry to
[recover_feature](recovery.py) and
[supervise_child](../team_supervision.py). The adapter requires the immediate
parent relationship and returns an already-running outcome for a live team.
Before [sending a message or requesting recovery](../team_supervision.py),
`_require_feature_recipient` checks whether a completed Feature can still
receive work. A pending recovery or retained delivery keeps the team eligible.
A closed review with a matching completion receipt and no checkout has
retired even if an older poll still reports an acceptance wait. A pending
recovery takes precedence. A rejected handoff directs the Epic to repair
its own PR and leaves the child queue untouched. Inspection remains available.
The [team control tests](../../tests/test_planning_manifest_and_team_controls.py)
cover both paths in `cascade-epic-code`.

For an explicit open-review fix request,
[request_feature_review_repair](../team_supervision.py) accepts the exact request
identity and observation without requiring a Task mismatch. It accepts only the
current direct Epic parent or an `AuthenticatedHuman` from the human boundary,
delegates admission to Feature's content-addressed action, and wakes the queue
only after that receipt and stable event exist. A live graph owner is joined or
deferred without a competing kickoff. Its result exposes the accountable owner,
selected operation, action/generation, request, admission, acknowledgement,
execution, wait/refusal and verification states separately. The parent request
pins the original review and approved scope reference. The Feature owner
continues the admitted lane, including a single bounded semantic owner session
or distinct implementation and verification Task assignments. Feature and
Watchdog recheck the saved scope approval independently of the Epic request.
For ordinary recovery of a completed Feature with a registered open review,
`supervise_child` also reads the canonical owner document and invokes the
shared [review-health observation](../watchdog/DESIGN.md#owner-handoff-restart-and-verification).
Current actionable evidence reaches the same durable admission and queue
adapter; a healthy or unavailable review returns the observed outcome and
prerequisite. This preserves the accepted Feature and Task history.
For a direct Feature owning a completed-parent Task mismatch,
[_recover_feature_lifecycle_mismatch](../team_supervision.py) verifies the exact
registered owner, direct Task relationship, and current durable generation,
then calls Feature `recover_task`. That call selects the same `feature_repair`
inspect/admit/resume operation used by Feature self-recovery. Its result keeps
request, acknowledgement, execution, verification, refusal, and next
prerequisite separate. A live Feature graph remains an expected wait and does
not enqueue or claim repair.
Epic supervision supplies no independent completion assertion: the shared
Watchdog postcheck consumes the same exact Feature repair/review generation and
immediate-parent integration evidence before the incident becomes verified.

[dispose_unexecuted_feature_review_repair](../team_supervision.py) is the
separate parent/human adapter for a never-authorized request. It proves the same
direct-parent or authenticated-human boundary, then delegates the complete
expected-action snapshot and bounded evidence references to Feature's lifecycle
transaction. It never calls queue kickoff and returns admission, execution and
verification as false. A successful disposition directs the caller to reconcile
the original review; it is not an accepted-delivery or closeout result. The Epic
tool registry exposes this adapter with the invoking Epic and repository root
bound by the graph dispatcher; callers cannot supply a different parent, human
authority, or root.

For other Feature incidents, supervision queues a generation-keyed message and
wakeup. [The package contract](../DESIGN.md#delivery-and-review-boundaries)
distinguishes that coordination acknowledgement from executable lifecycle
repair. Durable Feature-repair actions and queued delivery attempts survive
restart; replay rechecks the same owner and generation before mutation.

```mermaid
sequenceDiagram
    participant Epic as recover_feature
    participant Supervision as supervise_child
    participant Adapter as request_feature_review_repair
    participant Feature as recover_task
    participant Repair as feature_repair
    Epic->>Supervision: direct Feature + recover
    alt exact open-review request
        Supervision->>Adapter: direct-parent authority + exact observation
        Adapter->>Repair: persist admission and stable event
        Adapter-->>Epic: acknowledged; execution and verification remain false
    else never-authorized request disposition
        Supervision->>Repair: exact action/generation + absence references
        Repair-->>Epic: superseded_unexecuted; no queue authority or acceptance
    else live Feature owner
        Supervision-->>Epic: expected wait
    else exact mismatch
        Supervision->>Supervision: verify owner, Task parent, generation
        Supervision->>Feature: expected mismatch generation
        Feature->>Repair: inspect then admit/resume
        Repair-->>Epic: executed/refused; verified remains separate
    else other incident
        Supervision-->>Epic: durable handoff acknowledgement
    end
```

Verification: [immediate parent recovery](../../tests/epic/test_parent_lifecycle_recovery.py).

## Owned review conflict resolution

The registered Epic entry point [publish_review_resolution](review_recovery.py)
accepts an explicit conflict-path list to start a local merge rather than publish.
The shared [owner-resolution contract](../DESIGN.md#owned-review-conflict-resolution)
checks current ownership, approval and the original PR route. A completed
document staged in the registered Epic checkout still belongs to the team
while its implementation PR is open. This applies to conflicts and CI repairs.
The Epic team
investigates both changes, resolves any semantic conflict and retries with the
same action ID as the target advances. A clean continuation retains the saved
merge. A new conflict returns its paths for the team to inspect. Restart
preserves the in-progress merge. The native `cascade-epic-code`
view links the actual entry point. See [real Git tests](../../tests/test_review_rebase.py).

The same [Boss closeout rule](../boss/DESIGN.md#epic-remote-acceptance)
applies after conflict resolution. The team publishes the checked resolution
to the existing PR. Its confirmed merge closes the Epic even if the source
branch has already been deleted or local checkout maintenance must wait.

## Periodic delivery handoff

The [Watchdog observation](../watchdog/DESIGN.md#periodic-team-delivery-observation)
uses [compute_epic_plan_readiness](plan_readiness.py) for the registered
unapproved Epic. Readiness carries the verified architecture unit and calls
[current_valid_sign_offs](planning_signoffs.py) for the canonical revision and
current dependency evidence. When one role owes a receipt, the exact request
selects that role through [the Epic graph's input fence](graph.py).
[sign_off_epic_plan](planning_signoffs.py) checks the caller and persists the
role's own plan, architecture and dependency-bound receipt. Ordinary graph
input uses both roles. The scoped inquiry uses the shared provider meter.

`REQ-EPIC-PLANNING-HANDOFF-001` — When the Architect signs after
the Manager, the next event tick must check whether the Manager still owes
a turn. The handoff cannot supply the Manager's signature.
[Planning recovery tests](../../tests/watchdog/test_epic_planning_recovery.py)
cover this ordering.

`DEC-EPIC-PLANNING-HANDOFF-001` — The [Architect node](graph.py) compares stored receipt identities before and
after its turn following the Manager. Exactly one new Architect snapshot
creates a checkpoint hint in [EpicGraphState](state.py). The Manager's next
turn clears it. This makes an interrupted handoff recoverable without parsing
chat or allowing one role to sign for the other. Older checkpoints retain
the periodic fallback.

```mermaid
sequenceDiagram
    participant Watchdog
    participant Queue as Owner queue and checkpoint
    participant Manager as Owed Epic role
    participant Epic as Plan readiness and receipts
    participant Human
    Watchdog->>Epic: Read canonical plan, architecture and current roles
    alt New Architect receipt after Manager turn
        Watchdog->>Queue: Route one immediate Manager inquiry
    else Idle recovery
        Watchdog->>Queue: Route one overdue missing-role inquiry
    end
    Queue->>Manager: Recheck and stage exact role input
    Manager->>Epic: Sign current revision with role authority
    Epic-->>Human: Approve plan is ready
    alt Watchdog observes first
        Watchdog->>Epic: Verify both current role receipts
        Human->>Epic: Explicitly approve the current child set
    else Human approves first
        Human->>Epic: Explicitly approve the current child set
        Watchdog->>Epic: Prove the approval-only transition and verify both original role receipts
    end
```

If the writer restarts after enqueue or checkpoint staging, queue identity and
the incident allowance survive. A changed canonical plan prevents the old
inquiry from supplying authority. A reply without a current receipt leaves the
original obligation unresolved. The recovery result releases no Feature
dispatch gate. The [approval service](../approvals.py) authorizes the child set
when the human approves it. Readiness omits approved Epics.
[`current_valid_sign_offs`](planning_signoffs.py) accepts an explicit revision
and architecture unit for a caller that has independently established the
original plan's identity. It checks each role's dependency snapshot against
current evidence. `cascade-epic-code` includes the exact role fence,
sign-off writer, receipt reader and readiness function. Verification uses the
[registered Epic recovery journey](../../tests/watchdog/test_epic_planning_recovery.py)
and [approval preflight and read models](../../tests/epic/test_plan_readiness.py).

For delivery closeout, Watchdog uses the Epic's consumed FeatureCompleted events
and current independently verified child delivery to identify a missing
reconciliation receipt. An open review or an unverified merge keeps the Epic open. Local
synchronization can defer checkout removal after remote completion.

## Direct Feature supersession

The Epic planning registry binds [`supersede_feature`](registry.py) to the
invoking Epic and workspace. The adapter submits a direct Feature, exact parent
revision, reason and authenticated decision reference to the
[Board admission contract](../board/DESIGN.md#direct-child-supersession-admission).
An approved backlog Feature remains eligible if the canonical owner and
unstarted state are proved. The Board outcome reports the dispatch fence and
cleanup separately. The [native Epic Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-epic-code`) connects the registry to the adapter.
[Integration tests](../../tests/board/test_child_supersession.py) cover a retained
backlog Epic copy, authenticated decision validation and admitted replay.
