# Original-review recovery: planning architecture proposal

Current review status: the synchronization reconciliation at the end of this
record supersedes earlier readiness and baseline statements. Earlier publication
tuples, measurements and decisions remain historical evidence. Current Architect
publication and both current-role sign-offs are pending for the expanded plan.

This is a proposal and review record for epic_065, not an accepted design or
implementation receipt. The owning Epic specification retains success criteria,
decisions and delivery state. Feature plans retain Task scope and acceptance.

## Baseline and authority

Reviewed baseline: `02034de84afa3f0b790102acfd9fbdad97524532`.
The authoritative C4 entry point is
[workspace.dsl](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.dsl),
with [model](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl),
[views](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and [source contract](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json).
This proposal does not change accepted artifacts, snapshots, ownership or receipts.
The source contract identifies epic_064 as workspace/fragment owner. The reviewed
planning decision keeps the accepted C4 closure unchanged, so no fragment-owner
amendment is requested and that identifier must not be rewritten locally.

## Proposed responsibility boundaries

The existing local supervisor observes the forge deterministically. The
accountable Epic or Feature owns semantic repair. The direct Epic parent owns
Feature scope authority, while the registered review route identifies the actual
merge target. Those identities must be resolved independently for stacked reviews.
The trusted publisher validates the exact candidate and leases only its original
source branch. Independent supervision verifies the new forge head and checks;
human review/merge and accepted-target closeout remain distinct gates.

No new service, scheduler, provider, persistence store, credential store or target
branch writer is proposed. Existing implementation modules remain components of
the current local runtime; they are not separate deployments.

```mermaid
flowchart LR
    Operator[Operator: scope, permission and merge] --> Room[Existing War Room]
    Forge[GitHub original PR and exact check runs] --> Observer[Bounded review observer]
    Observer --> Admission[Current owner, scope and actual review route]
    Admission --> Team[Retained Epic or Feature owner]
    Team --> Repair[Owned Git repair and delivered Task evidence]
    Repair --> Candidate[Exact candidate and history validator]
    Candidate --> Publisher[Trusted original-source lease publisher]
    Publisher --> Forge
    Forge --> Verify[Independent exact-head and accepted-merge postchecks]
    Verify --> Room
```

## Implementation and state

| Responsibility | Existing entry points to inspect/update | Persistent evidence / restart rule |
|---|---|---|
| Observation and routing | [review_health.py](../../../../cascade/review_health.py): `reconcile_open_review_health`, `_mandatory_request`, `_route_actionable_review_health` | Registered original review, source/target/check identities and action ledger; unchanged/passive evidence cannot create a provider turn. |
| Feature repair authority | [repair.py](../../../../cascade/feature/repair.py): `_prepare_open_review_action`, `_open_review_admission_gates`, `_admit_or_resume` | Original request, generation, direct parent authority, approval/scope, child reservation and incident claim. Refresh never edits approval. Resume/join the live writer. |
| Task delivery continuation | [task_rollup.py](../../../../cascade/task_rollup.py): `_feature_repair_delivery_link`, `queued_delivery_evidence`, `delivery_evidence_is_current`; [repair.py](../../../../cascade/feature/repair.py): `mark_feature_repair_delivery_pending` | Task queue/action evidence and repair ledger are separate facts. An empty scheduling index must not erase the delivered obligation or allocate another Task. |
| History preparation | [publication.py](../../../../cascade/feature/publication.py): `prepare_feature_publication`, `_build_publication_tail`, `validate_feature_publication` | Source Git history, completed Task records, original remote lease and recovery ref. Retain repair authority, resolution and exact target merge proof through shaping. |
| Exact validation | [review_validation.py](../../../../cascade/review_validation.py): `materialize_exact_merge_candidate`, `prove_accepted_terminal_history`, `validate_exact_merge_candidate` | Exact material fingerprint and metered validation receipt. Changed target/head/authority invalidates reuse; failed validation preserves the source. |
| Owner publication | [team_review_recovery.py](../../../../cascade/team_review_recovery.py): `resolve_owned_review_conflict`, `local_review_resolution_ready`, `publish_team_review_resolution`; [Epic wrapper](../../../../cascade/epic/review_recovery.py) and [Feature wrapper](../../../../cascade/feature/review_recovery.py): `publish_review_resolution` | Original review/action, owned checkout and exact lease. Observe a prior successful push before attempting another mutation; owner evidence cannot independently certify itself. |
| Effective runtime authority | [mcp_wrappers.py](../../../../cascade/agent/mcp_wrappers.py), [planning_sandbox.py](../../../../cascade/agent/planning_sandbox.py), [capability_contract.py](../../../../cascade/agent/capability_contract.py), [codex_cli.py](../../../../cascade/agent/codex_cli.py), [cli_common.py](../../../../cascade/agent/cli_common.py) | Real role/tool admission and provider sandbox; transport capability is not GitHub credential or branch/workflow permission. Retained owners must use the ordinary launch path. |
| Independent verification | [incident_postcheck.py](../../../../cascade/watchdog/incident_postcheck.py): `reconcile_epic_check_publication`, `record_mandatory_check_restoration`; [repair.py](../../../../cascade/feature/repair.py): `mark_feature_repair_verified`; [epic_complete.py](../../../../cascade/boss/epic_complete.py) | Fresh original PR/head, current checks, accepted-merge SHA and intended-target proof. Re-read after restart and before release; stale green and publication alone never close the action. |
| Closeout and presentation | [rollup.py](../../../../cascade/boss/rollup.py): `current_feature_obligation`; [review.py](../../../../cascade/review.py): `feature_delivery_view`; [War Room design](../../../../cascade/war_room/DESIGN.md#accountable-open-review-projection) | Existing projections show accountable owner, stage, last check and actionable prerequisite without creating authority from UI state. |

Source review confirms a current limitation: `_open_review_admission_gates`
requires the target ref to equal the direct parent Epic integration branch and
uses the parent checkout for its target-head comparison. The proposed repair
separates target resolution from parent authority, with fresh generation-bound
evidence. It must retain rejection of dirty, material or unrelated divergence.

The history-preparation and delivery-pending paths are implicated by the brief;
their precise failure mechanism still needs the full isolated regression. This
proposal does not claim that a source inspection proves the PR #342 root cause.

## Principal execution and interruption flow

```mermaid
sequenceDiagram
    participant O as Deterministic observer
    participant A as Action / claim / budget
    participant T as Retained owner
    participant G as Owned Git and Task delivery
    participant P as Validator / scoped publisher
    participant F as Original forge review
    O->>F: Read original route, heads and current checks
    O->>A: Persist one material request, or join current action
    A->>T: Admit current authority and actual target
    T->>G: Resolve, validate and deliver original repair
    G->>A: Reconcile durable delivery, including empty queue
    T->>P: Prepare exact candidate and history proof
    P->>A: Recheck scope, generation, claim and allowance
    P->>F: Recheck pair; push exact head with source lease
    Note over P,F: Crash after push: observe exact remote effect before retry
    O->>F: Independently read published head and current checks
    O->>A: Record exact verification, or typed wait
    Note over O,A: Human merge then requires accepted-merge CI and intended target
```

```mermaid
stateDiagram-v2
    [*] --> Observed
    Observed --> Passive: healthy / pending / unknown / unchanged
    Observed --> Requested: material supported failure
    Requested --> Waiting: stale route / missing authority / writer / external wait
    Waiting --> Requested: fresh evidence and reassessment
    Requested --> Admitted: current scope, route and claim
    Admitted --> Delivered: same reserved repair validated and integrated
    Delivered --> Validated: exact candidate and history proof
    Validated --> Waiting: head movement / red check / lease refusal
    Validated --> Published: exact original source lease
    Published --> Published: restart independently observes successful push
    Published --> Verified: exact new head, clean mergeability, current green checks
    Verified --> CloseoutPending: human merge
    CloseoutPending --> Complete: exact accepted CI and intended-target integration
```

These are proposed logical stages, not new enum values or an independent ledger.
Tasks must map them to current durable phases and retain interrupted-operation
accounting. A failure or denied authority preserves Git work, accepted history,
action identity, child reservation and original budgets.

## Diagram-impact inventory and named Task ownership

All entries below require Epic Architect review before publication. Feature
planners must turn the named boundaries into actual Task records with these
acceptance criteria before dispatch. New symbols must receive exact source links
when implemented; existing anchors must be verified rather than copied blindly.

| Level / exact views | Owning designs | Proposal and owner | Verification |
|---|---|---|---|
| Landscape / context: `cascade-landscape`, `cascade-context` | [root](../../../../DESIGN.md), [package](../../../../cascade/DESIGN.md) | Proposed unchanged: same operator, local Cascade, provider and Git forge. Both owner types already communicate with these systems; target selection changes no system boundary. Architect must confirm labels still describe scoped publication and human merge. | Compare baseline and proposal relationships; trace one Feature CI repair and one Epic conflict through forge and owner. |
| Containers: `cascade-containers` | [package](../../../../cascade/DESIGN.md), [workspace](../../../../cascade/workspace/DESIGN.md) | Proposed unchanged: existing runtime, Git repository, checkpoint/action state and trusted service operations. No new daemon/store or credential exposure. | Trace persistence and restart against actual modules; verify no module is depicted as a separate deployment. |
| Components: `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components` | [watchdog](../../../../cascade/watchdog/DESIGN.md), [Feature](../../../../cascade/feature/DESIGN.md), [Epic](../../../../cascade/epic/DESIGN.md), [Boss](../../../../cascade/boss/DESIGN.md), [War Room](../../../../cascade/war_room/DESIGN.md) | Admission Task in feat_065_001 and continuation Task in feat_065_002 reconcile observer → owner → Task delivery → publisher → independent postcheck relationships. Retain current component ownership; update descriptions/edges where they obscure actual-target resolution, continuation or the evidence projected to operators. | Source trace ordinary, retained-owner and stacked/retargeted routes; confirm ownership and failure fences on both sides and that presentation does not create authority. |
| Code: `cascade-feature-code`, `cascade-watchdog-code`, `cascade-teams-code` | Feature, Watchdog and package designs | feat_065_001 route/generation Task owns admission/refresh target anchors and shared registry evidence persistence in `cascade/review.py::record_feature_review_evidence` and `_observe_external_merge`; its real-Git contract Task owns stacked, local/published descendant and restart proof. | Native custom views, real declaration kinds, current source paths/symbols, current-generation rejection and the reported three-review open-source drift scenario. |
| Code: `cascade-task-code`, `cascade-feature-code`, `cascade-boss-code`, `cascade-teams-code` | Task, Feature, Boss and package designs | feat_065_002 continuation Task owns delivered/empty-queue and obligation links; history Task owns preparation, validation, target ancestry and terminal-history links. | PR #342 exact journey with completed Task records/unrelated tree assertions; interruption before and after normalization and receipt persistence. |
| Code: `cascade-agent-code`, `cascade-epic-code`, `cascade-feature-code`, `cascade-teams-code` | Agent, Epic, Feature and package designs | feat_065_003 effective-runtime Task owns role/tool/sandbox wiring; leased-publisher Task owns merge/validation/push/reconciliation links and concurrent-Epic normal/control/failure flows. | Actual ordinary launch/tool path, exact source lease, moved target and competing writer; sanitized disposable GitHub permission proof via production credential path. |
| Code: `cascade-watchdog-code`, `cascade-boss-code`, `cascade-dashboard-code` | Watchdog, Boss and War Room designs | feat_065_004 postcheck/operator-evidence Task owns exact-head, accepted-merge and actionable projection links. Audit Task reconciles every changed native Code view. | Stale green, current required Recovery contract, accepted merge versus source CI, retained ownership and concrete permission response links. |
| Supplementary behavior | Feature, package, Watchdog and affected child designs | Promote reconciled versions of the proposed sequences/state transitions above into the one owning DESIGN per contract. Keep delivery IDs and review chronology here. | Trace one normal and one failure/restart path per significant component; map diagram states to real persisted fields. |

The root design needs no new requirement copy: REQ-ROOT-009 already owns the
forge boundary, and the shared REQ-REVIEW-OWNER-001 owns scoped conflict repair.
The current root, package, Agent, Epic, Feature, Task, Watchdog, Boss and War Room
designs already describe the existing observation, owner handoff, durable action,
exact candidate, scoped publication, independent postcheck and restart contracts.
Changing them during planning would describe unimplemented behavior as current.
The same is true of the native model: its landscape, context, container,
supervisor/team component and affected Code views already explain the present
boundaries and source entry points. Each implementation Feature must reconcile
its owning designs, model, source contract and native Code views against the real
symbols and relationships it changes before delivery. This is the separate
DESIGN.md no-change reason and the full-stack C4 no-diagram-change rationale for
the Epic planning proposal.

## Evidence and outstanding publication work

- Dependency manifest revision 1 declares twelve exact existing software
  prerequisites on the identified Linux x86_64 host. All twelve bounded checks
  succeeded. No install/upgrade was authorized or executed. Package-review closure
  is incomplete with `acquisition_incomplete: unsupported prerequisite source`;
  its PyPI-only prerequisite lane cannot represent the declared native tools and
  pinned renderer. This remains an explicit evidence gap, despite canonical
  runtime prerequisites being ready.
- Current-source architecture validation succeeded: all five checks in
  `tests/architecture/test_reconstructed_design.py` passed, including design
  ownership, stable design IDs/evidence, required base views and mandatory-review
  Code-node ownership. This proves source/contract consistency only.
- Proposal verification resolved all 33 local links, all 13 referenced view keys
  against the source contract, and all 28 named source declarations against the
  Python AST. No speculative source anchor was accepted as implemented code.
- `timeout --kill-after=10s 120s python -m pytest -q
  tests/test_late_repair_convergence.py --tb=short` reported two passing tests
  before exit 124. The suite did not pass; no failing-test root cause or complete
  PR regression result was established. Use the documented eight-minute Recovery
  contract bound at delivery, with the focused acceptance additions.
- Reviewed source/design boundaries: root and package review contracts;
  Feature generation-bound repair/publication; Watchdog observation/postcheck;
  Agent sandbox/tool admission; Workspace architecture source/publication;
  Epic sign-off and Boss Feature obligation/closeout interfaces.
- The final-reconstruction snapshot suite is not current acceptance evidence:
  three of seven checks in `tests/architecture/test_final_reconstruction_validation.py`
  fail because captured semantic IDs and artifact hashes do not match the current
  model/contract bytes. Those historical snapshots were not rewritten.
- The actual Chromium navigation journey now passes. The isolated
  `mandatory-review` case in
  `test_mandatory_review_code_navigation_uses_actual_model_and_sources` completed
  one bounded render attempt for all 25 native views, reached ready in 124.64
  seconds, and traversed the warm artifact in 152.52 seconds. The browser proved
  context → container → component → Code, Level up, deep-link restoration,
  pinned-source opening and reuse without another render. The complete test
  passed in 282.22 seconds. These are measured results from the loaded host, not
  universal latency promises.
- Live GitHub credential/ruleset/workflow permission and disposable-review push
  proof remain release acceptance prerequisites. No live refs were mutated.
- The browser navigation blocker is resolved. Architecture publication must now
  bind this committed no-diagram-change proposal to the exact current plan and
  DESIGN.md evidence. The Manager must then re-read that final revision. Both
  planning-role receipts must bind the same current revision/evidence.

## Manager review handoff

Reviewed plan revision `6b5fba9a55aeca463b81350052e30f2b33f5166e`
against this proposal, including the four sequential Feature boundaries and
their native Code/source/navigation acceptance assignments. Rechecked root,
package, Feature, Watchdog and Workspace design references for the existing
publication, durable delivery, independent verification and restart boundaries.
No implementation or accepted architecture artifact changes are proposed by
this review; the per-level inventory and separate design no-change rationale
above remain applicable.

Repeated `python -m pytest -q tests/architecture/test_reconstructed_design.py`:
5 passed. The subsequently repeated isolated `mandatory-review` Chromium journey
also passed in 282.22 seconds, with cold readiness measured at 124.64 seconds and
warm traversal at 152.52 seconds. This does not validate the historical
reconstruction snapshots. Manager sign-off remains withheld until the Architect
publishes the exact architecture tuple and the final plan can be reviewed against
it.

Next owner handoff: publish the exact no-diagram-change architecture tuple and
route the resulting plan revision to the Manager for final review. Supervisor
relay is still needed for Epic 070's shared concurrent-Epic acceptance interface.
Package-review closure remains a separate unsupported-source evidence gap.
Neither queued Feature scope nor this review authorizes execution, installation
or live writes.

## Published-descendant regression handoff

The human's 19:03 UTC Epic 067 report adds a concrete case to existing
feat_065_001 scope: open reviews #352/#354/#357 have green published sources
equal to local Feature refs, while registry source pins remain older and guarded
recheck reports `review_evidence_persistence_failed/evidence_unavailable`. This
is supplied production evidence, not a live check performed by this team. The
Epic and Feature board records preserve exact abbreviated heads and acceptance.

Source inspection confirms `record_feature_review_evidence` rejects differing
open source revisions at `expected_route`; `_observe_external_merge` does not
establish open-review descendant reconciliation. The route/generation Task owns
that shared registry boundary; its existing regression Task must prove legitimate
published descendants using ancestry/content, immutable original observations,
unchanged approvals and repair identity, independent exact-candidate checks, and
repeat/restart deduplication. Healthy reconciliation allocates no repair Task.
Material divergence, dirty work, changed review identity and lost authority remain
failure gates. Use isolated worktrees; leave Epic 067 and its active Feature 4
untouched. Full publication/postcheck remains in the assigned downstream scope.

This case retains landscape/context systems and container/state boundaries.
Component review must trace observer → shared registry → Feature admission; the
Code inventory above explicitly includes the shared registry owner. Existing
DESIGN.md and accepted model remain current-behavior documents; implementing
Tasks reconcile actual changed symbols and normal/failure/restart diagrams before
delivery. No speculative current-design edits or snapshot rewrite is proposed.
Architecture publication must bind the updated plan and proposal; the passing
browser evidence remains separate from this unimplemented regression.

## Current Architect publication handoff

Reviewed plan revision `0fefa7d1f2569ca143cfbc0248f9f7e87603cd70`,
including the published-descendant regression and the Architect's resolved
no-diagram-change decision. The added case changes the implementation acceptance
for the existing observer → shared registry → Feature admission boundary; it does
not add a person, system, container, store, component owner or implemented code
relationship. The current model's `record_feature_review_evidence` node describes
only the existing merged-source proof, so the proposal does not misrepresent the
open-review descendant behavior as implemented.

Publication pins [the package design](../../../../cascade/DESIGN.md), which owns
`REQ-REVIEW-OWNER-001`, while citing root `REQ-ROOT-009` and every affected view
listed above. The separate DESIGN.md no-change reason is that the current root,
package and child designs already describe today's observation, owner handoff,
durable action, exact publication, independent postcheck and restart contracts;
the implementing Features must reconcile changed symbols and behavior before
delivery. The full-stack no-diagram-change reason is that landscape/context
actors, container/state boundaries and component ownership remain the same, and
the 13 affected native Code views already expose the current entry points without
claiming the proposed behavior.

The current-source architecture suite passes (5 tests). A fresh proposal check
resolves 33 local links, 13 view keys and 28 Python declarations. The recorded
bounded Chromium journey proves context → container → component → Code, Level up,
deep-link restoration, pinned source opening and warm reuse. Historical snapshot
failures, package-review source coverage and live GitHub permission/end-to-end
proof remain explicit downstream gaps; they do not establish current design and
are not rewritten or claimed by this publication.

## Current artifact reconciliation

The accepted mainline update at `ded46146cd300968c52fbc1d40c1365403bc466f`
changed the root, package, War Room, Watchdog and Workspace designs together with
the target model, views and source contract after the preceding publication.
Those changes document focused War Room board reads, bounded/compressed HTTP
responses, on-demand utility panels, and queue eligibility before checkpoint
access. They are current implemented behavior and remain intact; this proposal
does not claim ownership of them or roll them back.

The full-stack impact review preserves the Epic planning disposition:

- Landscape and context retain the same operator, Cascade system, provider and
  Git forge. No external responsibility or trust boundary used by original-review
  recovery changed.
- Containers retain the same War Room, Service, repositories and durable action,
  queue and checkpoint stores. Focused reads and early queue filtering add no
  process, store or credential path.
- Component descriptions now make the Dashboard, HTTP and Workspace behavior
  more precise. Watchdog observation/postcheck, Feature and Epic owner admission,
  Task delivery, Teams publication and Boss closeout ownership remains unchanged.
- Native Code additions are confined to the already-cited War Room HTTP,
  Dashboard and Workspace read/restart paths. The existing recovery nodes and
  source anchors cited by this proposal retain their semantic identities,
  declaration kinds, source paths and component ownership. The merged additions
  do not implement actual-target admission, open-review descendant reconciliation,
  delivered-repair continuation or original-source publication.
- The updated supplementary design flows describe focused board reads and queue
  restart eligibility. They do not supersede this proposal's owner-repair and
  publication normal/failure/restart flow.

Fresh verification on the merged checkout passed all five checks in
`tests/architecture/test_reconstructed_design.py`. The current-model isolated
`mandatory-review` Chromium journey passed in 230.52 seconds and again proved
context → container → component → Code navigation, Level up, deep-link
restoration, pinned-source opening and warm reuse. After pytest reported success,
server teardown logged one concurrent HTTP 503 and a client-disconnect
`BrokenPipeError`; this did not fail the journey but remains a recorded runtime
limitation. The historical snapshots remain untouched.

Fresh publication must pin the unchanged canonical plan revision
`0fefa7d1f2569ca143cfbc0248f9f7e87603cd70` and the committed current package
design bytes. The separate DESIGN.md no-change reason remains that Epic 065
proposes behavior not yet implemented, while the current designs accurately
describe both the pre-existing recovery boundaries and the subsequently merged
War Room/Workspace behavior. The no-diagram-change rationale remains that the
proposal adds no actor, container, store or component owner and its named Tasks
must reconcile native Code views only when their implementation symbols change.

## Synchronization reconciliation: expanded accepted scope

Manager review baseline: main `0b7d43119`, included by integration `bd543c5f2`.
Current canonical plan after MCP reconciliation and `dec_008`:
`64f1646b761593f6e61b8d438713bfc7d36bafc0`.
The four existing backlog Feature identities/dependencies are preserved. Previous
review units and measurements above are historical; they are not current
publication or approval. No duplicate branch synchronization was performed.

The accepted brief amendments add mechanical versus semantic classification,
a bounded owner repair action without mandatory Task/merge ceremony,
receipt-driven progression and all-child accepted-review closeout. Current main
already contains same-generation publisher continuation and never-authorized
repair disposition. Feature teams must reproduce these and retain working fixes,
then implement only remaining demonstrated gaps. The prior Task-only sequence
above is supplemented by mechanical and owner-action lanes:

```mermaid
flowchart TD
    O[Exact review observation and existing scope] --> C{Git/content and acceptance classification}
    C -->|clean merge or proved equivalence| M[Existing guarded mechanical action: zero model turns]
    C -->|bounded semantic conflict| S[One accountable owner session: exclusive checkout]
    C -->|substantial implementation| T[Supported Task execution and delivery]
    C -->|material authority change| H[Normal human approval]
    M --> V[Exact candidate and relevant evidence matcher]
    S --> V
    T --> V
    V --> I{Required independent acceptance current?}
    I -->|missing or changed| R[Supported separate verifier assignment and scoped review]
    R --> V
    I -->|proven| P[Original source lease publication]
    P --> F[Independent exact-head checks and human review/merge]
    F --> A[Bounded complete-child accepted-review reconciliation]
    A -->|all prerequisites proven| E[Same authorized Epic close intent: one Epic review]
    A -->|missing evidence or live writer| B[Exact child, owner and next prerequisite]
```

Persistent state remains the existing action/claim/budget, review registry,
validation/candidate/acceptance receipts and lifecycle/checkpoint boundaries.
Feature 004's closeout Task must define the durable authorized close-intent
binding in that existing state, not add another ledger. Restart must reuse it,
observe any prior publication before retry, and recheck authorization and material
inputs. Child delivery, review acceptance, independent product acceptance,
post-merge CI, intended-target integration and retirement remain separate facts.

### Updated full-stack impact and named ownership

| Level/views | Current source/design assessment and proposed change | Named owner and acceptance |
|---|---|---|
| Landscape/context: `cascade-landscape`, `cascade-context` | Same people, forge, provider and local product. No new external system or authority; streamlined repair changes internal orchestration only. Proposed unchanged, subject to Architect confirmation of labels. Root `DESIGN.md` retains REQ-ROOT-009/010; no duplicate requirement. | Architect traces mechanical, owner and material lanes; Feature 004 audit confirms human approval/merge remains. |
| Containers: `cascade-containers` | Existing supervisor/runtime, Git, checkpoint and action records suffice. No new process, database, credentials or deployment boundary; exclusive Git checkout is not OS/provider isolation. Proposed unchanged. Shared and Workspace designs own those boundaries. | Architect checks persistence/restart and Feature 003 runtime tests prove effective authority. |
| Components: `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components` | Admission now selects mechanical, owner-session or Task route; postcheck/closeout must consume complete child evidence and resume an authorized intent; War Room continues to project evidence without creating authority. Current component owners remain, but relationships/descriptions must be reconciled when implemented. | Feature 001 classification, Feature 002 continuation, Feature 003 runtime/assignment/publisher and Feature 004 closeout/operator-evidence Tasks each reconcile their edges with actual code. |
| Code: `cascade-feature-code`, `cascade-watchdog-code`, `cascade-teams-code` | `feature/repair.py::inspect_open_review_repair`, `admit_open_review_repair`, `_open_review_admission_gates`; `review_health.py::_route_actionable_review_health`; `team_review_recovery.py::resolve_owned_review_conflict`. Actual-target/parent separation, canonical pins, lane classification, three-review descendant proof and owner admission. Shared/Feature/Watchdog designs. | Feature 001 route/generation, classification and real-Git contract Tasks: clean/equivalent zero-turn control, bounded semantic and material controls, dirty/ambiguous/stale/restart refusal. |
| Code: `cascade-feature-code`, `cascade-task-code`, `cascade-boss-code`, `cascade-teams-code` | Existing continuation/history anchors above remain. Same-generation receipt-driven advancement must support owner-action and Task-shaped repair. Preserve mixed-checkpoint history and exact-input matcher constraints; implementation must identify actual poller symbol. Shared/Feature/Task/Boss designs. | Feature 002 delivered-action continuation and history Tasks: delivered/empty queue, early generation binding, candidate-proof replay, mixed checkpoint positives/negatives, no extra push or budget reset. |
| Code: `cascade-agent-code`, `cascade-epic-code`, `cascade-feature-code`, `cascade-task-code`, `cascade-teams-code` | Ordinary retained-owner tool/sandbox wiring, `feature/repair.py::reserve_repair_child`, tier publisher wrappers and shared publisher. Add supported verifier assignment without replacing immutable implementation reservation; preserve required skill/role gates and exact-candidate linkage. Agent/tier/Task/shared designs. | Feature 003 effective-runtime/assignment and leased-publisher Tasks: one bounded owner session, material Task control, independent verifier admission and failure/restart, exact lease and authorized disposable push. |
| Code: `cascade-watchdog-code`, `cascade-boss-code`, `cascade-feature-code`, `cascade-teams-code` | `review_health.py::_reconcile_accepted_review_health`, `watchdog/incident_postcheck.py::reconcile_open_review_repair`, `feature/repair.py::supersede_unexecuted_feature_repair`, `boss/epic_complete.py::confirm_epic_complete_result`, `_incomplete_epic_review_children`, `_child_feature_satisfies_closeout`. Complete inventory, accepted identities/CI, absence proof and lifecycle boundaries. Shared/Watchdog/Boss/Feature designs. | Feature 004 accepted-child reconciliation/closeout Task: four-child real-Git incident, open and registry-closed reviews, retarget, missing provenance/CI/acceptance, live repair, repeated requests/concurrent sweeps and interruption; one durable intent and publication. |
| Code/UI: `cascade-dashboard-code`, plus `cascade-war-room-http-code` if response shape changes | Existing War Room components/tokens remain. Show actual next operation, actor, freshness and elapsed wait; do not derive authority from display. War Room design owns presentation; shared evidence owners own semantics. | Feature 004 operator-evidence Task and separate independent UI verification Task with UI adapter in persisted metadata. Current rendered Operate states, keyboard response links, narrow/desktop viewports, no color-only status; UI inputs and unavailable evidence recorded explicitly. |
| Supplementary behavior | Above lane/closeout flow supplements prior Task-shaped flow. Current design diagrams describe implemented behavior; planned changes stay here until reconciled against code. | Each implementing Task traces normal and failure/restart, durable inputs/outputs and next-stage gates; Feature 004 audit measures version-pinned turns/Tasks/validator counts and stage latency. |

All native Code changes require matching model/contract declarations, actual
source symbols/declaration kinds and component ownership, including renamed or
deleted anchors. Feature plans require current context-to-container-to-component-
to-Code navigation, Level up, deep-link restore, pinned-source opening, warm reuse
and unchanged render bounds. The Architect must publish the exact current tuple;
a passing contract suite alone is insufficient.

### Current design review and bounded verification

Reviewed root, shared `cascade/DESIGN.md`, Feature, Epic, Task, Agent, Watchdog,
Boss, War Room and Workspace designs against current source and the changed
planning diff. Shared design describes exact material/runtime receipt reuse,
leased publication and separate forge acceptance. Feature design describes
Task-shaped repair, early generation continuation and guarded unexecuted
disposition. Source confirms accepted-review health already observes accepted
identity/CI, while Boss `_epic_close_blocker` returns the first child repair gate;
that alone is not a complete-child deterministic closeout pass. Existing local
postcheck rechecks generation/claim/target under the lifecycle lock. These are
current implementation facts, not evidence that the new acceptance journeys pass.

Manager proposes no current DESIGN.md/model edit: no implementation changed in
this turn; declaring the new owner-action/closeout behavior implemented would be
speculative. This is a separate design no-change reason. The C4 static system and
container boundaries remain unchanged for the reasons per level above; component
and Code updates are explicitly budgeted to named implementation Tasks. The
Architect must confirm or correct this proposal against current owned pins and
route any ownership gap through the guarded architecture workflow. Current
contract identifies `feat_067_002` as workspace/fragment owner, superseding the
historical owner references above; it was not rewritten here.

Actual bounded verification at synchronized baseline:
`/opt/conda/bin/python3.12 -m pytest -q tests/architecture/test_reconstructed_design.py`
reported **5 passed in 2.04s**. Current symbol/view/link checks and final
`git diff --check` are recorded in the Manager review. No current browser run,
new live GitHub push, performance improvement or end-to-end repair success is
claimed. Prior render/navigation proof stays preserved but requires current
Architect freshness assessment. Existing declared dependencies are ready with
zero canonical dependency blockers; package-review unsupported-source evidence
remains informational and incomplete. No new dependency/install authority exists.

Next handoff: Architect assesses expanded source/design/C4 impact, publishes
current evidence and signs the exact canonical plan. Manager then reviews that
publication, rereads and signs that same revision and verifies readiness. Human
Epic approval still precedes any implementation dispatch. Epic 061/066/070
coordination uses authorized owning channels; no cross-Epic execution dependency
or live-ref permission is inferred.

## Expanded-scope Architect reconciliation

Architect review pins canonical plan
`18a6e09e585644f90bcc5ba6b29b57a0dc891bf0`, including `dec_009` and the
`dec_010` War Room component-view inventory correction, against
the synchronized source and architecture inherited through main `0b7d43119`.
The four Feature identities and sequential dependencies remain unchanged. The
review covers the root, shared package, Feature, Epic, Task, Agent, Watchdog,
Boss, War Room and Workspace designs; the landscape/context, container,
supervisor/team/War Room component and 15 cited views; and the current source
anchors named in the updated impact inventory.

The architecture impact remains **no diagram change**. Landscape and context
retain the operator, Cascade, provider and forge. Containers retain the local
runtime, repositories, action/checkpoint state and trusted service boundary.
The plan changes in-process lane selection, receipt progression, verifier
assignment and accepted-child closeout without adding a process, store,
credential path or component owner. Component relationships and native Code
nodes must change only when implementing Tasks introduce or alter real source
relationships. Those Tasks own synchronized DESIGN.md, model, contract, source
link and navigation reconciliation before delivery.

The separate DESIGN.md no-change reason is that current designs accurately
describe implemented observation, owner repair, exact validation and lease
publication, independent acceptance, accepted-review evidence, guarded closeout
and restart behavior. Mechanical/owner-action classification, supported verifier
assignment and complete-child deterministic continuation are proposed behavior.
Writing them into current-behavior designs before implementation would be
speculative and would duplicate the work-record contract.

Current verification:

- `tests/architecture/test_reconstructed_design.py`: **5 passed in 1.99s**.
- Proposal check: all **33** local links and **15** cited view keys resolve; all
  newly named source entry points exist with the declared function kind.
- Exact current-model browser case
  `test_mandatory_review_code_navigation_uses_actual_model_and_sources[mandatory-review]`:
  **1 passed in 216.02s**. It exercised context → container → component →
  native Code, Level up, deep-link restoration, pinned-source opening and warm
  artifact reuse under the repository render bound.
- After pytest success, a concurrent HTTP request logged a 503 and
  `BrokenPipeError` during teardown. It did not fail navigation, but remains a
  measured runtime limitation rather than a universal latency/reliability claim.
- `git diff --check` passes. Historical snapshots, live credential/ruleset proof,
  disposable publication and the four end-to-end recovery journeys remain
  downstream acceptance evidence and are not claimed by planning.

Publication must bind this committed proposal, the exact current plan revision,
and the committed current `cascade/DESIGN.md` bytes. Earlier architecture review
units and browser measurements remain preserved historical evidence. Manager
review and sign-off must follow the fresh publication on the same plan revision;
human Epic approval still controls implementation dispatch.
