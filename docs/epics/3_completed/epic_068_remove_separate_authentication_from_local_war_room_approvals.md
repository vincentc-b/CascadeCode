---
id: epic_068
title: Remove separate authentication from local War Room approvals
tier: epic
status: completed
parent: null
children:
- feat_068_001
- feat_068_002
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-21'
updated: '2027-01-02'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6.2-astra
  epic_architect: gpt-6.2-astra
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  epic_manager: medium
  epic_architect: high
  feature_lead: high
  feature_architect: medium
  swe: medium
model_preferences:
  epic_manager:
    size: large
    reasoning: high
  epic_architect:
    size: large
    reasoning: high
  feature_lead:
    size: medium
    reasoning: medium
  feature_architect:
    size: large
    reasoning: high
  swe:
    size: medium
    reasoning: medium
flex_preference: true
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: b93d74668353cbdbe4b93ac9c72ded91beaa5964
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:25c76bd1fde381099d2120844bb90f4bbf1df58e8c2c2c6ba7e8baf0af6ab5bf
plan_approved_at: '2027-01-01T21:15:19.539866+00:00'
---
# Remove separate authentication from local War Room approvals

## Intent

Make Cascade's local War Room behave like a normal local operator application. An operator should be able to open the ordinary War Room address, inspect an approval request and explicitly approve it with a single action. Remove the separate local-human authentication session, token-bearing launch URL and browser cookie prerequisite for approvals. The local operator already controls the host and can perform dependency installations directly. Cascade should record and act on the operator's explicit approval within its existing local application trust model.

The regression case is Epic 067. On 2026-12-21 the operator selected both pinned Impeccable dependencies and clicked Approve selected installations twice. Both POSTs returned HTTP 401, no approvals were persisted, and the Epic stayed blocked. The ordinary SSH-forwarded War Room page offered no discoverable way to authenticate. Reproduce this journey and remove the extra authentication requirement.

### Success criteria

1. **Make dependency approval a straightforward operator action.** From the normal loopback or SSH-forwarded War Room URL in a fresh browser, open a blocked Epic's Dependencies panel, inspect the exact dependency bindings, select the desired installations and approve them. The explicit click records the approval and triggers the existing bounded installation, verification and planning continuation. Exercise the same behaviour for feasibility/bootstrap review and retry verification. Prove the Epic 067 authentication regression through the production browser and HTTP paths with deterministic dependency fixtures. Show approval persistence, successful verification and resumed planning, including clear pending, accepted and failed status in the panel.
2. **Remove separate browser authentication throughout the local War Room operator workflow.** Inventory the local-human session verifier's callers and consolidate local operator POST admission consistently, including installation approvals, bootstrap scope review, verification retry, operator decision answers, review repair/recheck, manual audit and Feature attention acknowledgement. Each action must work from the ordinary local/forwarded page without a token, special URL, cookie, login, or a substitute identity challenge. Remove the token launch URL, session establishment route, browser token handling and associated runtime code/configuration once their consumers are migrated. Eliminate authentication-dependent action availability in the UI. Retain the established loopback-only War Room application model. Provider credentials and GitHub/GitLab authentication are independent service integrations and remain governed by their existing contracts.
3. **Preserve explicit approval and meaningful evidence.** Keep the existing explicit review and confirmation for actions requiring operator consent. Retain exact current dependency binding, scope, manifest revision, version, source, integrity, destination, operation and cleanup validation; approvals must remain scoped, durable and auditable. Use honest server-derived attribution for a local operator decision, rather than claiming an authenticated personal identity. Maintain compatibility with existing approvals, bootstrap/check histories and decision records. Preserve current role/tool restrictions on agents, ownership and lifecycle gates, state validation, action idempotency and existing operation policies. Read-only checking and ordinary page loads must never grant installation approval. A stale, malformed or incomplete approval still receives a concrete refusal.
4. **Verify the normal workflow and compatibility.** Exercise a fresh browser without any legacy session, the ordinary SSH-forwarded access pattern, restart and existing browser state, both accepted and rejected approval paths, and repeat submission or lost acknowledgement. Cover applicable local operator actions previously guarded by the token session as well as agent-facing approval restrictions. Prove that an ordinary explicit dependency approval completes setup and automatically resumes planning without a second operator action. Remove obsolete authentication-only tests and documentation, update affected regression coverage, and reconcile the owning design documents and relevant C4 views through the existing plan and closeout workflow.

## Macro-architecture

The browser displays the canonical projection. The operator selects reviewed bindings. HTTP passes the selection and revision to the Epic service, which compares them under the dependency-state lock and appends the approvals. On this path the controller returns readiness to HTTP, and the handler requests the next planning turn through Workspace. The controller's coordinated retry has its own dispatch path. Observe the actual next planning turn in both cases. See [local operator authority](../../../cascade/war_room/DESIGN.md#local-operator-authority) and [bootstrap lifecycle](../../../cascade/epic/DESIGN.md#software-dependency-verification-and-bootstrap).

### Diagram impact inventory

| C4 level and views | Feature assignment and acceptance |
| --- | --- |
| Landscape and system context, `cascade-landscape` and `cascade-context` | The people, product, forge and providers are the same. The Local operator admission Task records the local trust assumption and checks that external credentials retain their own boundaries. |
| Containers, `cascade-containers` | The same War Room serves the ordinary and forwarded pages. The Local operator admission Task verifies the bound address of the standalone and launcher-owned listeners. Existing journals and the planning dispatcher retain their owners. |
| Components, `cascade-war-room-components` and `cascade-supervisor-components` | Dashboard owns selection, HTTP owns the incoming browser action, and Epic owns the approval journal and verification state. Trace the call and return across both boundaries. The change adds no component. |
| HTTP and Epic Code, `cascade-war-room-http-code` and `cascade-epic-code` | The Local operator admission Task reconciles `serve`, `WarRoomRequestHandler`, `handle_installation_approval`, `approve_dependency_installations` and `resume_dependency_bootstrap` with delivered declarations. Include the actual owner of any new admission symbol, remove retired source links and edges, and retain the contract's fragment owners. Trace bootstrap, retry, and each local action covered by criterion 2, including any additional verifier consumers discovered during the inventory. |
| Dashboard Code, `cascade-dashboard-code` | The Operator controls Task owns `renderInto`, selection, availability and response feedback across the board and plan. Reconcile names, source links and references to the ordinary entry point at delivery. |
| Behavior and navigation | The Independent verification Task follows context → container → component → Code, opens pinned source, reloads a deep link and uses Level up. Check source declarations, component ownership, retired links and warm artifact reuse against the delivered revision. Follow the installation sequence in the War Room design for partial approval, the last blocker and recovery. |

The Feature team assigns these Task responsibilities during its planning turn. The UI implementation and independent UI verification Tasks carry the scoped UI-design skill.

### Architecture review evidence

The [War Room design](../../../cascade/war_room/DESIGN.md#local-operator-authority) owns `DEC-WARROOM-LOCAL-001`. The [Epic design](../../../cascade/epic/DESIGN.md#software-dependency-verification-and-bootstrap) already covers bounded setup, persisted attempts and inspection on resume under `REQ-EPIC-SOFTWARE-001`. The [model and navigation guide](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/README.md#following-planning-and-admission-in-the-code-views) links to the sequence. Proposal revision `347a7e086` adds the source-linked journal function, connects the HTTP handler to the journal and corrects the planning handoff. Source-contract validation covered all 27 views. Six affected declarations and the design's local links resolved. The bounded Structurizr render completed in 125.7 seconds. Chromium navigated from context to the HTTP, dashboard and Epic Code views, opened the pinned sources for the approval handler, panel, journal and controller, restored each deep link after reload and returned to its component view. The isolated fixture at `1fafec73f` used one render attempt across four warm journeys (21.6 seconds total after a 138.8-second cold load). Scratch checks refused a renamed or deleted journal declaration and a mismatched component owner. The Feature must reconcile the session-dependent source nodes and descriptions throughout the designs, Code views and operating guide as their consumers change.

The operator decision defines the trust placed in access to the local listener. An audit entry identifies a local operator action. It cannot identify a person or distinguish arbitrary host processes by their loopback address. Verify role/tool refusals at the actual agent boundary and distinguish their coverage from process isolation. Exercise ordinary same-origin interaction and verify an unrelated browser origin cannot record consent. Keep passive reads, verification retry and externally authenticated service operations separate in the evidence.

UI planning used the repository adapter and the pinned Shape and Operate guidance for the existing Dependencies panel. The offline native context resolved the staged product brief, visual guide and `static/dependency_review_ui.js`; token lookup returned the board's `--panel` value `#1a1d24`. Use the shared board and plan controls, keep the selected binding readable at narrow widths and announce the result next to the action. The Feature owns rendered approval acceptance.

## Cross-module constraints

Use the existing local loopback/SSH-forwarded deployment model. Reuse canonical approval records, dependency bootstrap, verification and agent dispatch mechanisms. Avoid introducing a new authentication mechanism, mandatory session, or additional confirmation stage for normal local operator approvals. Retain explicit operator action and precise action-specific approval bindings. Keep existing provider/forge authentication, remote service credentials, lifecycle gates, role ownership and scoped operation validation. Keep the implementation focused on removing the redundant local operator authentication layer and its associated UI friction. Correct existing documentation and tests that require the removed session. This brief authorizes planning review.

## Core dependencies

Manifest revision 1 covers 14 prerequisites. All have current verification evidence, including the two approved Impeccable artifacts. Bootstrap revision 6 is ready. Package review reports incomplete acquisition evidence for an unsupported source. The readiness projection lists no dependency blockers.

## Feature breakdown
- feat_068_002
- feat_068_001

The original Feature covers all four success criteria across the ordinary page, operator actions and controller recovery. Its UI implementation and independent verification Tasks require the scoped UI-design skill. Verify the delivered candidate on desktop and narrow viewports with keyboard focus, visible selection, pending feedback and actionable refusals.

## Open questions

Resolved by the epic owner in `dec_001`. Access through the existing loopback-only War Room, including the normal SSH-forwarded page, is sufficient authority for now. Each decision requires an explicit action on the exact reviewed scope and is attributed to the local operator.

## Verification plan for the Dependencies panel

Use two fresh-browser cases on the ordinary War Room page. In the first, two required installations are missing and neither has prior approval. Inspect both bindings, select one and submit once. Verify that exactly that binding gains a durable approval, receives bounded setup and passes verification. The panel must still show the other installation as blocked, with no approval or setup for it. Planning stays paused.

In the second case, only one required installation is missing and all other prerequisites are ready. Start before the operator's click and follow the production browser and HTTP path through persisted approval, setup, verification and the next planning turn. Observe the planning turn and the panel update without sending a retry or a planning ping. Exercise keyboard selection and the pending, accepted and failed states with the appropriate fixtures.

Change the manifest after selection and before submission. Verify that the panel identifies the stale selection and allows review of the current binding. After a lost acknowledgement or server restart, reopen the panel and reconcile it with the durable record. Repeating the action must not duplicate setup. Use a separate failure fixture to check that retrying verification cannot authorize an installation.

The [controller tests](../../../tests/epic/test_dependency_resume.py), [HTTP action tests](../../../tests/war_room/test_dependency_actions_api.py) and two [listener tests](../../../tests/war_room/test_http_read.py) passed (10 tests). They exercise existing admission, bounded verification, stale bindings, concurrent retry and restart. The fresh-browser approval and ordinary SSH-forwarded journeys require independent evidence against the delivered implementation.

## Integration review

PR #424 delivered feat_068_001 to the Epic branch. At c4b4ba145 the product, tests and architecture matched the independently tested 0ce6a1a89 tree. The [verification report](../../feature_artifacts/feat_068_001/verification.md) records the direct and SSH-forwarded Chromium flows, the two-installation case and receipt recovery. Both successful last-installation journeys reached the Manager and Architect through the real planning graph using a simulated executor and provider. The Epic reran the approval, dependency resume, HTTP action and C4 source-contract suites on the integration checkout. All 250 checks passed.

One interrupted handoff still needs clearer operator feedback. The HTTP drain case in [the action tests](../../../tests/war_room/test_dependency_actions_api.py) verifies zero planning calls after successful setup and returns `planning_status=retry_required`. In a scratch run using the repository DOM fixture, [the shared panel](../../../cascade/war_room/static/dependency_review_ui.js) displayed “Installation approval saved. Dependencies verified. Planning can continue.” for both that result and a queued turn. The HTTP test recovers by resubmitting the POST. Recovery through the ordinary page after drain still needs verification.

Reviewed the root, War Room, Epic and Workspace designs, the Watchdog manual-audit description and the target model, views and source contract against the delivered path. The War Room sequence and Epic and Workspace recovery text describe the controller requesting planning and the worker recording handoff. The repair section still names a removed verifier. Operator-answer, recheck and manual-audit descriptions and diagram labels also retain session-based wording. The native Code model covers the approval journal and controller but does not show the controller's call to the Workspace submission and receipt owner. The existing people, deployment, listener and storage boundaries cover this repair.

Cascade reports the original Feature team has disbanded. [Corrective Feature feat_068_002](../../features/1_backlog/feat_068_002_show_how_to_resume_planning_when_verified_setup_cannot_start_a_turn.md) owns the recovery feedback, ordinary-page verification and architecture reconciliation. Epic merge acceptance remains open.

## Decision log

- 2026-12-21 · Human · Brief approved through merge request review.

- `dec_001` · 2027-01-01 · Epic Architect · **Operator authority**
  Chose The epic owner decided that access to the existing loopback-only War Room, including its ordinary SSH-forwarded page, is sufficient operator authority for now. Each approval requires the operator’s explicit action on the exact reviewed scope. Attribute it to the local operator without asserting a verified personal identity..
  Rationale: The operator controls the local deployment and should be able to complete the reviewed action from its ordinary page without a separate identity challenge or session.
  Honors: Success criterion 2 and the existing cross-module constraints as written, including operation policies, agent restrictions, validation, durable audit records and provider/forge authentication..
## Amendment log

_(none)_
