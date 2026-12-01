# Architecture contract inventory

This work record is the authoritative implementation/design baseline for the
dependent reconstruction and end-to-end verification tasks. It changes no
product implementation, accepted snapshot, or publication state.

## Completed Task contract

Acceptance requires this committed record to inventory the root and affected
child designs, all 25 contract view keys, supplementary normal/failure-resume
flows, sole requirement/decision ownership, the exact pinned inputs and hashes,
and the commands needed for reconstruction. It also requires the root and child
prose, source links, evidence, and known gaps to be reviewed without delivery
chronology; the four-view capture to be marked failed/stale; publication to
remain blocked pending exact reconstruction; and product source, accepted
snapshots, reconstructed exports, and publication state to remain unchanged.

The authorized files are `DESIGN.md`, the affected child `DESIGN.md` files
inventoried below, and this work record. The active Task plan is lifecycle-managed
and cannot be changed by the Task commit guard. Product
implementation, model edits, accepted snapshot changes, reconstructed artifact
publication, review units/receipts, and the end-to-end work owned by Tasks 002
and 003 are out of scope.

The focused test command is `pytest -q tests/workspace/test_c4_source.py`. The
dependent check is `pytest -q tests/architecture/test_reconstructed_design.py`;
its known historical Epic 034 fixture mismatch must remain recorded rather than
rewriting an accepted snapshot. Task 002 must additionally run the offline
digest-pinned Structurizr `validate` and JSON `export` commands recorded below,
then compare all 25 view keys and the expected semantic SHA-256.

## Pinned lineage and expected artifact

The lineage is pinned Feature plan `cb146d35765bc3fdb5a7cb7361bcaad191f431cf`, pinned Epic plan
`c36b04d973a1935b6ea09a613c4eea3b893a497e`, and byte-identical living-design
and model baseline `01ad07aaf5f2895e3538aedfdb85b77dfb4e9357`.
Implementation accumulated through `9609cc3a`, `58f82eff`, `05fa9083`
(neutral authoring); `cb24e45d`, `eb2c7cc8`, `ab6dd0fd` (inventory and
transactional confirmation); and `48eed643`, `082a3f62`, `01ad07aa`
(persistence, runtime handoff, and lifecycle proof).

Exact inputs under
`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/` are:

| Input | Git blob | SHA-256 |
|---|---|---|
| `README.md` | `23d728ee8dbbee9ef4b098073b0cea6b06d63987` | `0ac0888615baff8afb964291cb091f31079ef2533c2652cbf07eff28d9b59cc2` |
| `workspace.dsl` | `2a86af083fd44ed2dc1749ef5d9a46b430b3cf72` | `5cdaa7d2e5447b2977cdba5bf754df3c9a5ac17a0831fa5d83eb2c26c5e10d5a` |
| `model.dsl` | `771b22b1df40dd455887d7c3795cdf64dafb9f75` | `e6af8579faf2bc96b377cd1138a413d9d0da2c9b35e41397a98b10d8c469f8cf` |
| `views.dsl` | `70629c4da770aab67417b4199ffccbb4a7fab7ed` | `07f78e79a4e44546bc97cbdd7f972686e01e4930d76855979cd27fe3f68aaae2` |
| `workspace.contract.json` | `634247d8d9061ae1dbd035839a1320d8afa0cd3e` | `5113e608441e2ef0318da874e030984daaeb83c4569e2ce91fd23d51f33998a5` |

Use renderer
`structurizr/structurizr@sha256:c89b54231c42da90484e6bf4e398f36a40123cb4b12c9d5f09c27eef3dc9644c`
with networking disabled. The checked-in historical export belongs to artifact
revision `50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a`, has SHA-256
`00fe63b83dd6a9da44bfe67667223b8beea9afe66a0ae6c419ad984a9cf962b0`,
and exports only four views. It is stale evidence and must not be silently
reused or overwritten. A clean temporary export from the exact inputs above has
expected semantic JSON SHA-256
`6cb46f4c41d2b9945a2fbb6bf36a50d0b83d805354986e17ceb056cf43ab1b88`
and 25 views.

## Design ownership reconciliation

| Owning design | Durable ownership result |
|---|---|
| `DESIGN.md` | Owns `REQ-ROOT-010` and inspectable implementation architecture; `Verification Evidence` links durable evidence without delivery chronology. |
| `cascade/agent/DESIGN.md` | Sole owner of `REQ-AGENT-MODEL-001..003` and `DEC-AGENT-MODEL-001`: mapping, readiness, admission, fingerprinting, and concrete runtime authority. |
| `cascade/board/DESIGN.md` | Sole owner of `REQ-BOARD-PREFERENCE-001` and `DEC-BOARD-PREFERENCE-001`: neutral preferences and lossless legacy/concrete serialization. |
| `cascade/war_room/DESIGN.md` | Sole owner of `REQ-WARROOM-BRIEF-001..002`, `REQ-WARROOM-ACTIVATION-001..002`, and `DEC-WARROOM-BRIEF-001`: authoring, inventory, confirmation, and typed refusals. |
| `cascade/epic/DESIGN.md` | Owns `REQ-EPIC-ACTIVATION-001` and persistence before checkout, checkpoint, event, boot, or launch. |
| `cascade/feature/DESIGN.md` | Owns Feature inheritance and boot consumption without redefining admission. |
| `cascade/task/DESIGN.md` | Owns Task/SWE inheritance and boot consumption without redefining admission. |
| `cascade/watchdog/DESIGN.md` | Sole owner of `REQ-WATCHDOG-MODEL-001` and runtime, restart, recovery, and dispatch fences. |
| `cascade/DESIGN.md` | Owns package composition and cross-package navigation without duplicating leaf requirements. |
| `cascade/workspace/DESIGN.md` | Owns revision-pinned architecture closure, reconstruction, validation, and source inspection contracts. |
| `cascade/boss/DESIGN.md` | Owns integration and closeout gates; it does not acquire architecture-source ownership. |
| `cascade/comments/DESIGN.md` | Owns durable review routing and acknowledgement state. |
| `cascade/amendments/DESIGN.md` | Owns section-scoped ancestor contract changes. |
| `cascade/probe/DESIGN.md` | Owns read-only lifecycle diagnostics used by the bounded handoff checks. |
| `cascade/recovery_progress/DESIGN.md` | Owns durable recovery-progress projection and evidence boundaries. |

`cascade/DESIGN.md` remains the package navigation owner; its context-to-Code
index already names every affected owner. The reviewed designs contain no
duplicate model-selection requirement/decision owner or delivery attribution.

For each affected child, the named sections below supply purpose, inspectable
evidence, and the current gap without adding duplicate headings or owners:

| Child design | Purpose coverage | Evidence coverage | Known gap |
|---|---|---|---|
| `cascade/agent/DESIGN.md` | `Activation inventory and mapping` | `Implementation and navigation`; `State, failure and isolation` | Activation-selection declarations are absent from the pinned Code contract. |
| `cascade/board/DESIGN.md` | `Provider-neutral model preferences` | Source and tests linked in that section | Preference declarations are absent from the pinned Code contract. |
| `cascade/war_room/DESIGN.md` | `Provider-neutral brief authoring`; `Capability-aware activation confirmation` | `Integrated C4 exploration and source inspection` plus section-local source/test links | Brief, HTTP, and dialog declarations are absent from the pinned Code contract. |
| `cascade/epic/DESIGN.md` | `Initial activation checkout preparation` | `Implementation and navigation`; `Turn lifecycle` | Persistence and activation declarations are absent from the pinned Code contract. |
| `cascade/feature/DESIGN.md` | `Turn lifecycle`; `Child admission and recovery` | `Implementation and navigation`; `Approval evidence and readiness` | Minting and boot entry points require pinned-symbol validation. |
| `cascade/task/DESIGN.md` | `Turn lifecycle`; `Durable delivery collaborators` | `Implementation and navigation` | Minting and boot entry points require pinned-symbol validation. |
| `cascade/watchdog/DESIGN.md` | `Accepted-selection runtime fence` | `Recovery admission and active-path authority` plus section-local source/test links | Runtime resolution, restart, and recovery symbols require pinned-symbol validation. |

## Diagram-impact inventory

| Level | View keys and disposition |
|---|---|
| Landscape / context | `cascade-landscape`, `cascade-context`: unchanged; no person, external system, or responsibility boundary was added. |
| Containers | `cascade-containers`: unchanged; War Room, supervisor, repository, and provider runtime/data boundaries remain. |
| Components | `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components`: responsibilities change within existing components; no deployment boundary is added. |
| Integrated Code | `cascade-board-code`, `cascade-agent-code`, `cascade-watchdog-code`, `cascade-war-room-http-code`, `cascade-dashboard-code`, `cascade-epic-code`, `cascade-feature-code`, and `cascade-task-code` must export and remain reachable. `cascade-architecture-browser-code` owns drill, Level up, deep-link, and pinned-source verification. |
| Supplementary behavior | Existing Agent mapping, War Room confirmation, Epic persistence, and lifecycle diagrams cover normal confirmation plus refusal, retry, legacy replacement, handoff, restart, and readiness drift. |

The complete expected export is `cascade-agent-code`, `cascade-approval-code`,
`cascade-architecture-browser-code`, `cascade-board-code`, `cascade-boss-code`,
`cascade-cli-components`, `cascade-collaboration-code`,
`cascade-comparison-render-code`, `cascade-containers`, `cascade-context`,
`cascade-dashboard-code`, `cascade-diagnostics-code`,
`cascade-diagram-review-code`, `cascade-epic-code`, `cascade-feature-code`,
`cascade-landscape`, `cascade-supervisor-components`, `cascade-task-code`,
`cascade-team-components`, `cascade-teams-code`, `cascade-war-room-components`,
`cascade-war-room-http-code`, `cascade-watchdog-code`,
`cascade-workspace-code`, and `cascade-workspace-commands-code`.

Every contract key has one documentation owner below. “No design edit” means
the current design and pinned source agree; “Task 002” is a routed generated-
artifact gap, not an incomplete Task 001 documentation change.

| Contract view key | Sole owner | Representative source symbol(s) | Required update | Verification result |
|---|---|---|---|---|
| `cascade-landscape` | root `DESIGN.md` | `cascade` system boundary | No design edit | Connected in source; external boundary unchanged. |
| `cascade-context` | root `DESIGN.md` | `cascade`, developer, provider | No design edit | Connected in source and present in captured export. |
| `cascade-containers` | `cascade/DESIGN.md` | CLI, supervisor, War Room, repository | No design edit | Connected in source and present in captured export. |
| `cascade-supervisor-components` | `cascade/watchdog/DESIGN.md` | `Watchdog`, `WorkspaceSupervisor` | No design edit | Present in captured export; responsibilities current. |
| `cascade-team-components` | `cascade/DESIGN.md` | Epic, Feature, Task teams | No design edit | Present in captured export; responsibilities current. |
| `cascade-war-room-components` | `cascade/war_room/DESIGN.md` | `WarRoomRequestHandler` | Task 002 export | Source-valid; missing from four-view capture. |
| `cascade-cli-components` | `cascade/DESIGN.md` | CLI commands, `run_swe_turn` | Task 002 export | Source-valid; missing from four-view capture. |
| `cascade-approval-code` | `cascade/feature/DESIGN.md` | approval/readiness functions | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-epic-code` | `cascade/epic/DESIGN.md` | `activate_epic`, `begin_activation_run` | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-feature-code` | `cascade/feature/DESIGN.md` | `ensure_feature_graph`, `FeatureGraphState` | Task 002 export | Both pinned declarations resolve; view missing from capture. |
| `cascade-task-code` | `cascade/task/DESIGN.md` | `run_swe_turn` | Task 002 export | Pinned declaration resolves; view missing from capture. |
| `cascade-teams-code` | `cascade/DESIGN.md` | Epic/Feature/Task graph entry points | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-diagram-review-code` | `cascade/war_room/DESIGN.md` | `initPairedC4Review`, `createPairedNavigation` | Task 002 export | Both pinned declarations resolve; view missing from capture. |
| `cascade-comparison-render-code` | `cascade/war_room/DESIGN.md` | comparison render functions | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-board-code` | `cascade/board/DESIGN.md` | `parse_model_preferences`, `render_doc` | Task 002 export | Pinned declarations resolve; view missing from capture. |
| `cascade-agent-code` | `cascade/agent/DESIGN.md` | `resolve_activation_selection`, `admit_work_selection` | Task 002 export | Source-valid; missing from capture. |
| `cascade-watchdog-code` | `cascade/watchdog/DESIGN.md` | recovery/dispatch fences | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-boss-code` | `cascade/boss/DESIGN.md` | integration and closeout gates | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-collaboration-code` | `cascade/comments/DESIGN.md` | comment and team-message routing | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-war-room-http-code` | `cascade/war_room/DESIGN.md` | `WarRoomRequestHandler._handle_activate_epic` | Task 002 export | Pinned declaration resolves; view missing from capture. |
| `cascade-architecture-browser-code` | `cascade/war_room/DESIGN.md` | `createPairedNavigation`, source-opening handlers | Task 002 export | Source-valid; missing from capture; UI check is Task 003. |
| `cascade-dashboard-code` | `cascade/war_room/DESIGN.md` | dashboard render/refresh functions | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-workspace-commands-code` | `cascade/workspace/DESIGN.md` | workspace command handlers | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-diagnostics-code` | `cascade/probe/DESIGN.md` | lifecycle probe commands | Task 002 export | Contracted Code view; missing from capture. |
| `cascade-workspace-code` | `cascade/workspace/DESIGN.md` | `C4RenderScheduler` | Task 002 export | Pinned declaration resolves; view missing from capture. |

## Source and flow inventory

The reconstruction must resolve these declarations with the correct kind and
owning `cascade.codeComponent`. Symbols absent from the current model are
concrete Code-view gaps, not coverage supplied by a design link:

- Board: `WorkMeta`, `ModelPreference`, `parse_model_preferences`, `render_doc`;
- Agent: `ActivationSelection`, `resolve_activation_selection`,
  `activation_selection_fingerprint`, `admit_work_selection`;
- War Room: `brief_template`, `load_brief_edit`, `validate_brief_edit`,
  `handle_get_brief_inventory`, `WarRoomRequestHandler._handle_activate_epic`,
  and activation dialog `mount`/nested `open` and submission handlers;
- transaction: `activate_epic`, `_activate_epic`,
  `_persist_activation_selection`, `_meta_with_activation_selection`, and
  `begin_activation_run`;
- runtime: `resolve_accepted_backend`, `resolve_effective_selections`, tier boot
  entry points, and Feature/Task minting entry points.

The cross-cutting pinned representatives are
`cascade.feature.graph.ensure_feature_graph`,
`cascade.feature.state.FeatureGraphState`,
`cascade.task.swe_turn.run_swe_turn`,
`cascade.war_room.static.plan_viewer.initPairedC4Review`,
`cascade.war_room.static.plan_viewer.createPairedNavigation`,
`cascade.workspace.c4_scheduler.C4RenderScheduler`, and
`cascade.board.parse.parse_model_preferences`. Their native function/class
kinds and the contract metadata `cascade.codeComponent`, `cascade.parent`,
`cascade.sourcePath`, and `cascade.sourceSymbol` are mandatory; a matching
display label alone is not acceptance evidence.

Validation must reject renamed/deleted symbols, a changed `cascade.parent`, or
source outside the pinned revision. Normal flow is neutral preference -> fresh
inventory/mapping -> confirmation -> locked revalidation -> persisted selection
-> Epic event -> child handoff/boot. Failure/resume is stale identity or
capability refusal with no write/event/launch -> refresh -> exact idempotent
retry -> restart from the persisted fingerprint; unavailable legacy providers
require explicit replacement.

## Verification and handoff

Reviewed root, package, Workspace, Agent, Board, Boss, Comments, Amendments,
Probe, Recovery Progress, Epic, Feature, Task, War Room, and Watchdog designs
against the final implementation and five-file source closure. Child prose,
IDs, links, and flows are current. The root evidence-heading capitalization and
package-level literal Evidence coverage required correction.

`validate_c4_workspace` passed with 390 elements, 493 relationships, and 25
views. Pinned offline Structurizr `validate` and temporary JSON `export` passed
and produced the expected hash. `tests/workspace/test_c4_source.py` passes. The
combined historical `tests/architecture/test_reconstructed_design.py` check
still fails its existing Epic 034 assertion because living child designs do not
embed historical baseline `d932f487...`; that legacy fixture is outside this
Task and is not current-design evidence.

The bounded Task 002 gate is
`python -m pytest -q tests/workspace/test_c4_source.py tests/architecture/test_final_reconstruction_validation.py`.
Before this reconciliation its captured-artifact result was 17 passed and 3
failed: the export had only four non-Code keys, the package design lacked
literal Evidence coverage, and one `final-validation-report.json` artifact hash
did not match current bytes. After the package-design correction, the bounded
gate is 18 passed and 2 failed. The remaining report expects
`architecture/review-units.json` SHA-256
`92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805`,
while the pinned checkout contains
`b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da`.
Export reconstruction and report-hash repair remain Task 002 work.

Next-task commands are the focused C4 source and final-reconstruction suites;
activation readiness, inventory, confirmation, transaction, lifecycle, and
runtime suites; `python -m cascade.probe lifecycle --root .`; and pinned offline
`validate -workspace workspace.dsl` plus
`export -workspace workspace.dsl -format json -output json` in a private copy.
End-to-end checks must traverse context -> container -> component -> affected
Code, Level up, restore a deep link, open representative pinned source, refuse a
renamed/deleted symbol, and prove warm artifact reuse without per-view startup.

Publication is explicitly blocked: the captured artifact at revision
`50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a` exposes only the four non-Code
views `cascade-context`, `cascade-containers`, `cascade-supervisor-components`,
and `cascade-team-components`. It cannot satisfy the 25-key contract. Task 002
must reconstruct the five exact inputs in a private directory, reproduce
`6cb46f4c41d2b9945a2fbb6bf36a50d0b83d805354986e17ceb056cf43ab1b88`,
and retain all 25 keys before Task 003 or any publication gate can pass.

Product behavior, model edits, reconstructed exports, snapshots, review units,
receipts, and publication remain out of scope.
