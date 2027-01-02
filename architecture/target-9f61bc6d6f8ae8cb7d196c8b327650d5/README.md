# Cascade C4 source contract

`workspace.dsl` is the versioned Structurizr entry point. Its complete local
include closure and ownership are declared in `workspace.contract.json` and
validated with `validate_c4_workspace()` before rendering.

Every reviewable element and explicit relationship has a workspace-unique
`cascade.semanticId` property and a matching contract row. Every view has an
explicit unique key. Numeric IDs, SVG node IDs, coordinates, labels, and source
order are export-local data and never provide semantic identity. Renames retain
continuity only through a nonempty, reviewed `renames` row.

Only confined local `.dsl` includes are accepted. Remote references, plugins,
scripts, workspace extension, unassigned or derived relationships, and dynamic
views fail validation. Dynamic views can be enabled only after their occurrences
have deterministic source/view/occurrence identities in this contract.

## Scripted Feature delivery

From `cascade-context`, open Cascade in `cascade-containers` and choose
**Delivery verification (test only)**. In `cascade-delivery-components`,
open **Scripted Feature delivery** for `cascade-delivery-code`. Select a
function to inspect its pinned source. The [design](../../DESIGN.md#scripted-feature-delivery)
explains the test boundary, expected transitions and failure cases.

## Following planning and admission in the Code views

| Operator question | View keys | Behavioral contract |
| --- | --- | --- |
| What does an installation approval record, and who resumes planning? | `cascade-war-room-http-code`, `cascade-dashboard-code`, `cascade-epic-code` | [Local operator authority and the approval sequence](../../cascade/war_room/DESIGN.md#local-operator-authority) |
| When can an Epic reuse a UI tool without another installation? | `cascade-epic-code`, `cascade-workspace-code` | [Verification and setup policy](../../cascade/epic/DESIGN.md#software-dependency-verification-and-bootstrap) and [project tool selection](../../cascade/workspace/DESIGN.md#advisory-ui-verification) |
| Who owes the next planning turn after a signature or restart? | `cascade-epic-code`, `cascade-workspace-code` | [Role handoff](../../cascade/epic/DESIGN.md#periodic-delivery-handoff) and [checkpoint recovery](../../cascade/workspace/DESIGN.md#queue-eligibility-and-restart) |
| How do plan changes, Task review and replacement work? | `cascade-epic-code`, `cascade-feature-code` | [Template hierarchy](../../cascade/epic/DESIGN.md#feature-plan-template) and [Feature phases and review](../../cascade/feature/DESIGN.md#approval-evidence-and-readiness) |
| Which Tasks change when I replace a Feature’s SWE model? | `cascade-dashboard-code`, `cascade-agent-code`, `cascade-approval-code` | [Selection scope and recovery](../../cascade/DESIGN.md#provider-selection-recovery) and [approval feedback](../../cascade/war_room/DESIGN.md#provider-recovery-and-approval-feedback) |
| Why is approval current while publication is pending? | `cascade-dashboard-code`, `cascade-workspace-code` | [Shared scope checks and separate review evidence](../../cascade/war_room/DESIGN.md#refresh-latency-and-coherent-read-projections) |
| Why does a card highlight this stage or disable a plan or review action? | `cascade-dashboard-code` | [Epic and Feature cards](../../cascade/war_room/DESIGN.md#epic-and-feature-cards) |
| When can a dependent Feature start after a card moves? | `cascade-watchdog-code` | [Stack coverage and relocation evidence](../../cascade/watchdog/DESIGN.md#dependent-feature-retries) |
| Can an accepted CI repair publish after the budget runs out? | `cascade-feature-code`, `cascade-boss-code`, `cascade-watchdog-code` | [Delivery and push recovery](../../cascade/feature/DESIGN.md#delivered-repair-and-publication-recovery) and [fresh check evidence](../../cascade/watchdog/DESIGN.md#owner-handoff-restart-and-verification) |
| Who fixes Epic CI after a Feature team retires? | `cascade-epic-code`, `cascade-watchdog-code`, `cascade-agent-code` | [Retired recipients](../../cascade/epic/DESIGN.md#immediate-child-recovery), [one idle reminder](../../cascade/watchdog/DESIGN.md#owner-handoff-restart-and-verification) and [owner turns](../../cascade/agent/DESIGN.md#mandatory-review-owner-turns) |
| How does Cascade confirm an interrupted push? | `cascade-teams-code`, `cascade-task-code` | [Review identity](../../cascade/DESIGN.md#two-tier-review-recovery-verification) and [saved completion](../../cascade/task/DESIGN.md#interrupted-review-publication-attempts) |
| How often does Cascade check open PRs? | `cascade-watchdog-code` | [Review schedule](../../cascade/watchdog/DESIGN.md#open-review-observation) |
| Why did an approved Task remain in backlog? | `cascade-watchdog-code`, `cascade-board-code`, `cascade-workspace-code` | [Admission and checkout refusal](../../cascade/watchdog/DESIGN.md#task-planning-evidence-recovery) and [card classification](../../cascade/board/DESIGN.md#lifecycle-mutation-owner-interface) |

## Derived render artifact contract

The renderer accepts a `C4SourceClosure` only when its repository keys, role,
architecture root, revision, owners, repository paths, and per-file SHA-256
values recompute to the recorded closure digest. Immediately before cache
lookup it rejects changed, missing, extra, symlink, or special input files and
copies the verified bytes to a private snapshot. Every Structurizr stage mounts
that snapshot read-only, so later changes to the materialized directory cannot
change a render already in progress.

The immutable cache key covers artifact schema version 5, closure digest, the
pinned Structurizr image digest, and bounded render settings. `manifest.json`
records those values plus the source entry point, full source-file provenance,
view inventory, source-diff reference, binding and SVG paths, and an
`artifact_sha256` map for every regular file under `output/`. Cache reuse
requires an exact source-provenance match, exact output inventory and hashes,
valid semantic/static JSON, matching view inventories, a complete hit-target
manifest, and sanitized SVG attributes. Missing, extra, changed, symlinked, or
unparseable output is `invalid_artifact`; it is never a cache hit.

Successful artifacts have `ready` or `empty` status. A ready artifact provides
the semantic workspace JSON and its verified SHA-256, embedded workspace JSON,
static export, sanitized bound SVGs, hit-target manifest, view keys, and source
diff reference. `binding_error` is explicitly noninteractive and retains the
source diff. Other structured failures distinguish unavailable pinned images,
validation, export, timeout, cancellation, invalid source/cache artifacts, and
internal errors. No failed operation publishes a partial success.

Semantic diff consumes only a ready workspace whose bytes still match the
verified render digest. It resolves model-scoped view fields
(`softwareSystemId`, `containerId`, and `elementId`) through exporter IDs to
semantic identities and rejects broken references; Structurizr's
`deploymentEnvironmentId` is a nonempty environment name. Layout, coordinates,
source order, and exporter IDs are excluded from semantic comparison. Labels
are excluded from identity matching; changed names and descriptions are
compared as semantic properties.

Published reviews persist pinned render, binding, source-diff, and semantic-diff
references as evidence. Failed bindings remain noninteractive. The plan page
renders one derived comparison graph from the union of authorized current and
proposed projections, keeping removed targets and old connections visible.
Interaction attaches only to verified targets; pending/failed rendering is
explicit. The branch Architecture tab continues to display a single pinned
revision. Neither consumer mutates accepted artifacts, matches identity by labels
or geometry, or treats an unverified cache directory as model authority.

The comparison graph is a presentation artifact with its own bounded source
closure, native render, cache identity and verified target mapping. It does not
replace either revision's authored model. The rendering and identity contract is
owned by [Workspace](../../cascade/workspace/DESIGN.md#derived-comparison-rendering);
colors, inspection, navigation and viewport preservation are owned by
[War Room](../../cascade/war_room/DESIGN.md#single-diagram-architecture-differences).

## Historical evidence

`historical-evidence-inventory.json` is the immutable Task 001 pin.
`replay-ledger.json` preserves all 2,023 G row IDs and accounts once for each of
the 16 accepted integration/delta revisions. Every row carries row-specific
rationale, exact current-code/test references, affected architecture IDs, and
explicit unresolved materiality. Canonical work, commit, and review keys remain
many-to-many references rather than duplicated evidence.
`reconciliation-report.json` preserves the original G pin and the separately
accepted Epic pair, records the balanced coverage, and reuses the existing
owner-scoped staged design/C4 review units. The accepted deltas require no new
semantic proposal. Task 003 does not claim final reconstruction closeout while
exact-revision owner review or any material gap is pending.

`final-validation-report.json` is the Task 003 `AcceptanceSummary`. It refreshes
the colocated accepted Epic pair, accounts for every later accepted delta,
rechecks F/G reachability, binds each input artifact by revision and digest, and
records the real pinned Structurizr validation/export/render outputs under
`final-validation/`. It also preserves exact staged review-unit IDs, failed
receipt-validator outcomes, and historical missing receipts. A successful
render is evidence about the authored model bytes; it does not clear pending
owner review, missing receipts, or material provenance gaps.

## Reading the implementation

| Level | View and scope |
|---|---|
| L1 System context | `cascade-context` shows the operator, Cascade, Git forge, model provider and local Structurizr tooling. |
| L2 Containers | `cascade-containers` shows the Operator CLI, War Room, Service, repository artifacts and direct external dependencies. The CLI supervises the worker. The HTTP server and watchdog share the worker process. Repository artifacts are the Git-backed data store. |
| L3 Components | `cascade-cli-components`, `cascade-war-room-components` and `cascade-supervisor-components` expand the application boundaries. `cascade-team-components` focuses on the tier graphs and their collaborators. |
| L4 Code | Every modeled Cascade component has a scoped Code view. Use [the component index](../../cascade/DESIGN.md#architecture-navigation) to find each view and its owning design. |

The War Room starts at system context. Select Cascade, then an application
container, then a component to reach its code. **Level up** retraces that
path and stops at context. `cascade-landscape` is available in the view selector.
The owning designs' Mermaid diagrams supplement the structural views with
execution, persistence and recovery flows.

The War Room component view leads to `cascade-war-room-http-code` for
negotiated JSON responses and `cascade-dashboard-code` for the initial load,
focused board request, single-flight admission, scoped projection and the
board event stream. Follow `cascade-agent-code` from provider registration
to command events, then `cascade-dashboard-code` from board projection to
the [review clocks](../../cascade/war_room/DESIGN.md#live-task-review).
The [Feature phase diagram](../../cascade/feature/DESIGN.md#approval-evidence-and-readiness)
covers revision, PR preparation, monitoring and closeout. Follow
`cascade-feature-code` from `feature_turn_events` through `_first_feature_role`
to the Architect for Task review or the Lead for integration. The Lead route
ends at `_after_feature_lead` before automatic PR preparation.

For [model recovery](../../cascade/DESIGN.md#provider-selection-recovery),
open `cascade-agent-code`. Follow `configure_backlog_feature_command` for
a queued Feature or `recover_active_item_provider_command` for an active
team. Both reach `apply_provider_selection` for role validation and writes
to the owning checkout. Only active recovery resumes a team. The approval
service checks the saved Feature and its unfinished Tasks separately.

For [assignment changes](../../cascade/feature/DESIGN.md#writing-and-clarifying-assignments),
open `revise_task` in `cascade-feature-code` to see the lease check and board
write. In `cascade-task-code`, follow `_swe_role_content` to the execution
phase check and `run_swe_turn` to `augment_swe_prompt_with_work_context`.
The [Task handoff](../../cascade/task/DESIGN.md#feature-review) explains why
a late message can wait and which plan the next coding turn receives.

In `cascade-teams-code`, follow `plan_feature_dispatch` to `_combine_stack_heads`
for [parallel dependencies](../../cascade/DESIGN.md#unpublished-stacked-review-selection).
The dependent checkout starts with the published commits from every open
prerequisite. Its review targets the Epic.

Follow `prepare_feature_publication` to `_exclude_predecessor_notes` and
`adopt_feature_publication` for [stacked PR publication](../../cascade/feature/DESIGN.md#stacked-publication-history).
The Boss view links the advertised predecessor check to the publisher.
For [stacked closeout](../../cascade/boss/DESIGN.md#stacked-review-closeout),
follow `_reconcile_stacked_acceptance` in `cascade-boss-code`. The acceptance
path checks the sibling merge. The finalization path checks whether an active
Epic card can receive the local completion move.
For [Feature approval](../../cascade/DESIGN.md#feature-approval-authority),
follow `approve_feature` to `_set_feature_approved` in `cascade-approval-code`.
In Workspace, follow `merged_board` to `_meta_preference`. The selected
Feature owns its approval timestamp even when another branch retains an
older copy. In Watchdog, `_dispatch_task` reuses the original admission. Watchdog's `_try_revert` passes the inspected path to the
Board's `move_doc` so a stale plan cannot move a different copy.
Follow `watchdog_tick` to `prune_completed_work_queues` for retention of
dispatch evidence until checkout retirement.
The [refresh sequence](../../cascade/war_room/DESIGN.md#refresh-latency-and-coherent-read-projections)
shows admission and busy-response behavior. The Service component view leads
to `cascade-workspace-code` for queue-size checks, batched retained-Feature
eligibility and restart recovery. The
[queue eligibility flow](../../cascade/workspace/DESIGN.md#queue-eligibility-and-restart)
shows when a persisted graph checkpoint is needed. These views describe the
same local worker and repository boundaries as the container diagram.

## Integrated code level

Read the kind label under a code box's name. It comes from the second quoted
field of the Structurizr `element` declaration, exported as `metadata`. The
War Room also shows that kind in the selected node's details and in the
comparison's before/after **type** field. [Structurizr element syntax](https://docs.structurizr.com/dsl/language#element)

| Label | How to recognize it in source | Example |
|---|---|---|
| Function | Python `def` or `async def`, or a JavaScript `function` declaration | [`ensure_epic_graph`](../../cascade/epic/graph.py) |
| Method | Function declared on a class, written as `ClassName.method` in the source symbol | [`WarRoomRequestHandler.do_GET`](../../cascade/war_room/server.py) |
| Class | Concrete class declaration | [`C4RenderScheduler`](../../cascade/workspace/c4_scheduler.py) |
| Dataclass | Python class decorated with `@dataclass` | [`BoardIndex`](../../cascade/board/types.py) |
| TypedDict | Python class declaring the keys and value types of a dictionary | [`EpicGraphState`](../../cascade/epic/state.py) |
| Interface | A structural contract declared with Python's `Protocol` | [`BoundedOperationExecutor`](../../cascade/epic/dependency_runner.py) |

Each code view declares `cascade.codeComponent` with the owning component's
semantic ID. Code elements declare `cascade.parent` with the same component ID,
plus a confined repository-relative `cascade.sourcePath` and a concrete
`cascade.sourceSymbol`. Use the description for the declaration's responsibility,
framework or return value. Select a box and choose **Open pinned source** in
the Architecture tab to read its file at the snapshot's code revision. Follow
the displayed symbol to find the declaration.

The source contract checks component references and path confinement. The
[renderer integration test](../../tests/workspace/test_c4_render.py)
checks that each component has a Code view, that Code nodes belong to their
view's component, and that every authored kind and symbol matches the source.
The renderer verifies semantic hit targets and the HTTP API serves plain-text
source through snapshot-authorized resource IDs.

Interactive rendering performs validation, JSON/static export, and a single
trusted batch capture of all bound SVGs. One Docker/Java/browser session captures
all views; the redundant stock SVG export is omitted. Artifact schema version 5
binds the adapter format and bytes into the cache key and manifest. Per-file
hashes, semantic bindings, bounded execution, cancellation, and fail-closed
publication remain in force.

Completed scheduler operations retain their renderer identity inputs. Reads verify
those pinned inputs and published source provenance rather than recomputing with
today's adapter bytes. The known schema-3 adapter remains readable through an
explicit legacy identity check; its provenance manifest is mandatory. A pending
operation admitted for another renderer fails with a refresh instruction instead
of publishing new adapter output under its old identity.
