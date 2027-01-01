---
id: epic_068
title: Remove separate authentication from local War Room approvals
tier: epic
status: active
parent: null
children:
- feat_068_001
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-21'
updated: '2027-01-01'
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

The browser displays the canonical projection. The loopback HTTP handler receives the reviewed action and passes it to the owning service for current-scope validation and durable attribution. The Epic controller owns setup, verification, reconciliation after interruption and the decision to resume planning. See [local operator authority](../../../cascade/war_room/DESIGN.md#local-operator-authority) and [bootstrap lifecycle](../../../cascade/epic/DESIGN.md#software-dependency-verification-and-bootstrap).

### Diagram impact inventory

| Views | Owner and verification |
| --- | --- |
| `cascade-landscape`, `cascade-context`, `cascade-containers` | The operator, SSH transport, loopback server, stores and external providers keep their existing boundaries. Review both standalone and launcher-owned listeners. |
| `cascade-war-room-components` | Dashboard owns selection and HTTP owns admission. The same components serve all local actions. Trace the Dependencies panel into HTTP and back to the canonical projection. |
| `cascade-war-room-http-code` | The Feature’s local operator admission Task owns the handler, `serve`, all session-verifier consumers and retired identity nodes. Reconcile source metadata, relationships and contract against delivered symbols. Cover installation, bootstrap, retry, decisions, repair/recheck, audit and acknowledgement. |
| `cascade-dashboard-code`, `cascade-epic-code` | The UI Task owns `renderInto` and action availability. The controller retains `resume_dependency_bootstrap`, persisted attempts and dispatch. Trace partial approval, the final blocker and recovery through actual controller entry. |
| Behavior and navigation | Independent verification follows context → container → component → Code, pinned source, Level up and restored deep link. Check removed symbols, warm reuse and render bounds. Record findings on the exact candidate. |

Proposal commit `298973855` updates the War Room design and Structurizr model and views. Source-contract validation and whitespace checks passed. The Epic dependency design continues to own reconciliation and dispatch. Candidate rendering, browser navigation, SSH-forwarded acceptance and independent verification are outstanding.

## Cross-module constraints

Use the existing local loopback/SSH-forwarded deployment model. Reuse canonical approval records, dependency bootstrap, verification and agent dispatch mechanisms. Avoid introducing a new authentication mechanism, mandatory session, or additional confirmation stage for normal local operator approvals. Retain explicit operator action and precise action-specific approval bindings. Keep existing provider/forge authentication, remote service credentials, lifecycle gates, role ownership and scoped operation validation. Keep the implementation focused on removing the redundant local operator authentication layer and its associated UI friction. Correct existing documentation and tests that require the removed session. This brief authorizes planning review.

## Core dependencies

Manifest revision 1 covers 14 prerequisites. All have current verification evidence, including the two approved Impeccable artifacts. Bootstrap revision 6 is ready. Package review reports incomplete acquisition evidence for an unsupported source. The readiness projection lists no dependency blockers.

## Feature breakdown
- feat_068_001

One Feature owns all four success criteria across the ordinary page, operator actions and controller recovery. Its UI implementation and independent verification Tasks require the scoped UI-design skill. Verify the delivered candidate on desktop and narrow viewports with keyboard focus, visible selection, pending feedback and actionable refusals.

## Open questions

Resolved by the epic owner in `dec_001`. Access through the existing loopback-only War Room, including the normal SSH-forwarded page, is sufficient authority for now. Each decision requires an explicit action on the exact reviewed scope and is attributed to the local operator.

## Verification plan for the Dependencies panel

Use two fresh-browser cases on the ordinary War Room page. In the first, two required installations are missing and neither has prior approval. Inspect both bindings, select one and submit once. Verify that exactly that binding gains a durable approval, receives bounded setup and passes verification. The panel must still show the other installation as blocked, with no approval or setup for it. Planning stays paused.

In the second case, only one required installation is missing and all other prerequisites are ready. Start before the operator's click and follow the production browser and HTTP path through persisted approval, setup, verification and the next planning turn. Observe the controller dispatch and the panel update without sending a retry or a planning ping. Exercise keyboard selection and the pending, accepted and failed states with the appropriate fixtures.

Change the manifest after selection and before submission. Verify that the panel identifies the stale selection and allows review of the current binding. After a lost acknowledgement or server restart, reopen the panel and reconcile it with the durable record. Repeating the action must not duplicate setup. Use a separate failure fixture to check that retrying verification cannot authorize an installation.

Baseline review: [Epic bootstrap design](../../../cascade/epic/DESIGN.md#software-dependency-verification-and-bootstrap) and [War Room retry contract](../../../cascade/war_room/DESIGN.md#software-dependency-retry). The existing `resume_dependency_bootstrap` controller inspects blocked entries, reconciles interrupted attempts and dispatches planning when bootstrap is ready. The [controller tests](../../../tests/epic/test_dependency_resume.py) and [HTTP action tests](../../../tests/war_room/test_dependency_actions_api.py) passed (8 tests). The planned browser and SSH-forwarded journeys still need delivery evidence.

## Decision log

- 2026-12-21 · Human · Brief approved through merge request review.

- `dec_001` · 2027-01-01 · Epic Architect · **Operator authority**
  Chose The epic owner decided that access to the existing loopback-only War Room, including its ordinary SSH-forwarded page, is sufficient operator authority for now. Each approval requires the operator’s explicit action on the exact reviewed scope. Attribute it to the local operator without asserting a verified personal identity..
  Rationale: The operator controls the local deployment and should be able to complete the reviewed action from its ordinary page without a separate identity challenge or session.
  Honors: Success criterion 2 and the existing cross-module constraints as written, including operation policies, agent restrictions, validation, durable audit records and provider/forge authentication..
## Amendment log

_(none)_
