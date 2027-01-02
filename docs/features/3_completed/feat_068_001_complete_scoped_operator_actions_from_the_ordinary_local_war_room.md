---
id: feat_068_001
title: Complete scoped operator actions from the ordinary local War Room
tier: feature
status: completed
parent: epic_068
children:
- task_068_001_001
- task_068_001_002
- task_068_001_003
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: d1250135ebd7bc9c4132117663d61e7b7f46c968
created: '2027-01-01'
updated: '2027-01-01'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: high
  feature_architect: medium
  swe: medium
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
approved_at: '2027-01-01T21:15:17.569309+00:00'
---
# Complete scoped operator actions from the ordinary local War Room

## Parent Epic

epic_068

## Scope

Own all four parent success criteria as one end-to-end change. Deliver ordinary loopback and SSH-forwarded approvals with explicit consent to the displayed current binding, local-operator attribution and the existing bounded controller. Cover every consumer named in criterion 2, existing records, restart and lost acknowledgement. Preserve operation policies, agent restrictions, ownership, lifecycle checks and provider/forge authentication. Verify the one-remaining and two-remaining blocker scenarios in the parent plan through the production UI, HTTP and planning controller.

Plan named Tasks for local operator admission and its native HTTP Code view, Dependencies and affected action controls, and independent browser verification on the delivered candidate revision. Assign skills/ui-design/SKILL.md in guarded Task metadata for UI implementation and independent verification. Use existing panel controls and tokens, keyboard and focus feedback, desktop and narrow widths. Capture direct and SSH-forwarded journeys, stale and duplicate submissions, explicit selection, existing browser state, truthful audit attribution and agent boundary checks. Reconcile README, owning designs, navigable Code views and source contract with final source. Record material findings and dispositions.

## Data structures

Use the current manifest revision and selected full installation bindings. The Epic journal owns approval and attempt history. Preserve historical principals and request identities. Browser selection is transient. A retry with an uncertain outcome retains its request identity under DEC-WARROOM-DEPENDENCY-001.

## API contracts

Use ordinary loopback POST routes and server-derived local attribution. Retire /api/local_human_session and launch credentials. Preserve listener checks, work admission, route policies and concrete stale-scope refusals. Reads grant no approval.

## Logic flow

Follow [local operator authority](../../../cascade/war_room/DESIGN.md#local-operator-authority) and [bounded recovery](../../../cascade/epic/DESIGN.md#software-dependency-verification-and-bootstrap). Refresh after a lost response from the journal. Show saved consent separately from failed checks. Reinspect interrupted targets before replay.

## Architecture and verification plan

### Diagram impact inventory

Proposal 318cffed2 extends cascade/war_room/DESIGN.md and architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}. Source validation passed for 27 views and git diff --check passed. Final rendering and journeys belong to 003.

| Level | Owner and evidence |
|---|---|
| cascade-landscape, cascade-context | 001 checks the same operator and service actors. SSH forwarding reaches the existing local listener. |
| cascade-containers | 001 checks standalone and inherited listeners. The same browser, HTTP and journal boundaries carry actions. |
| cascade-war-room-components | 001 checks HTTP policy and 002 checks dashboard projection within existing components. Reconcile descriptions with credential removal. |
| cascade-war-room-http-code | 001 follows server.py WarRoomRequestHandler._do_post through handle_installation_approval to approve_dependency_installations, retires both verifier nodes and reconciles new authority symbols and edges. |
| cascade-dashboard-code | 002 traces dependency_review_ui.js renderInto through submission and recovery, checks changed controls and source declarations. |
| cascade-epic-code | 003 traces REQ-EPIC-SOFTWARE-001 through inspection and kickoff_turn. Existing controller and storage own restart and continuation. |
| Behavior | 003 follows DEC-WARROOM-LOCAL-001 through partial, final, stale and interrupted approvals. Verify pinned source, ownership, Explore, Level up, deep links and warm reuse on the candidate. |

### Experience acceptance

Operators use existing Dependencies controls and shared tokens in Operate mode. Verify keyboard focus, readable exact scope, pending feedback, saved approval and actionable failure at 1280 and 390 CSS px. Capture direct and forwarded evidence with candidate SHA and disposition of findings.

## Task breakdown

- task_068_001_001 owns server migration and HTTP Code.
- task_068_001_002 follows server delivery with browser migration and dashboard Code.
- task_068_001_003 independently checks both deliveries against the combined revision.

## Risks & upward questions

A lost response can hide a successful append. Check durable state and setup counts before retry. Prove the last blocker starts planning without another request and partial consent leaves planning paused.

## Decision log

See parent dec_001.

## Closeout

Completed child work: `task_068_001_001` (Admit scoped local operator actions through the loopback server), `task_068_001_002` (Complete Dependencies and local action controls from the ordinary page), `task_068_001_003` (Independently verify local and SSH-forwarded operator journeys on the integrated revision).
