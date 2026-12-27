---
id: feat_052_002
title: Activation inventory, mapping, and confirmation
tier: feature
status: completed
parent: epic_052
children:
- task_052_002_001
- task_052_002_002
- task_052_002_003
depends_on:
- feat_052_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: c36b04d973a1935b6ea09a613c4eea3b893a497e
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  feature_lead: codex-auto-review
  feature_architect: codex-auto-review
  swe: gpt-5.6-sol
approved_at: '2026-12-01T02:25:00.678460+00:00'
---
# Activation inventory, mapping, and confirmation

## Parent Epic

[epic_052](../../epics/2_active/epic_052.md)

This feature implements REQ-MODEL-003/007 within the existing local provider discovery, selection-admission, and Epic activation boundaries. Provider-neutral brief preferences remain authoring data; concrete provider/model values are admitted only at activation confirmation.

## Scope

In scope:

- a bounded, read-only inventory snapshot with sanitized provider availability, model IDs, explicit model size, reasoning capability, Flex capability, freshness, and stable inventory identity;
- deterministic mapping from the configured provider/role/size table, with one selected provider and complete role coverage;
- an explicit confirmation payload carrying document revision, inventory identity, configuration identity, provider, role-to-model selections, reasoning, and team-wide Flex;
- server-side revalidation immediately before the existing Epic activation transaction;
- typed fail-closed refusals, explicit legacy-provider replacement, retry/reopen behavior, and evidence that refusals reach no activation or provider side effect.

Out of scope:

- brief authoring or provider-neutral preference persistence;
- runtime model handoff after Epic activation;
- new provider backends, credential storage, or a second activation transaction;
- final integrated Structurizr reconciliation owned by Feature 4 beyond source-linked updates required by changed symbols.

## Data structures

The canonical implementation contracts are:

- ProviderInventoryResult in cascade/agent/discovery/inventory.py contains bounded available providers, sanitized failures, and InventoryFreshness. Each ProviderInventoryItem carries provider ID, model records, explicit size/reasoning fields, and provider Flex capability. Inventory identity is computed by inventory_identity in cascade/agent/activation_readiness.py from normalized non-secret evidence.
- ActivationSelection in [activation_readiness.py](../../cascade/agent/activation_readiness.py) is the complete confirmation candidate: one provider, concrete model IDs for every canonical role (`epic_manager`, `epic_architect`, `feature_lead`, `feature_architect`, `swe`), role-keyed reasoning, team-wide Flex, inventory identity, and configuration identity. The selection is complete for the Epic activation scope even when a role graph starts later.
- [ModelsTable.size_roles](../../cascade/watchdog/config.py) is the only mapping source. A role/size miss is a readiness failure; model names are never parsed to infer size.
- The submitted document revision is the immutable Epic work-document SHA. [configuration_identity](../../cascade/agent/activation_readiness.py) computes the configuration identity.

No inventory or refusal payload includes credentials, raw provider diagnostics, or upstream secret material.

## API contracts

### Read/defaults boundary

The activation dialog reads the existing bounded inventory route [GET /api/brief/inventory](../../cascade/war_room/brief_inventory_routes.py) through `handle_get_brief_inventory` and may request [POST /api/brief/inventory/refresh](../../cascade/war_room/brief_inventory_routes.py) through `handle_post_brief_inventory_refresh` to obtain a fresh snapshot. The response must expose only sanitized inventory, freshness, configured mapping/defaults, capability controls, and opaque identity evidence. Inventory reads and mapping are side-effect free.

Defaults are derived from provider-neutral model_preferences through the configured provider/role/size table. A legacy document's concrete provider, models, reasoning, and flex_mode seed defaults only. If that saved provider is unavailable, the dialog must require an explicit replacement; it must not silently substitute a provider or model.

### Confirmation boundary

The confirmation request must include:

~~~json
{
  "work_id": "epic_052",
  "document_revision": "<work-document-sha>",
  "inventory_identity": "sha256:<opaque>",
  "configuration_identity": "sha256:<opaque>",
  "provider": "<one-provider>",
  "models": {"epic_manager": "<model>", "epic_architect": "<model>", "feature_lead": "<model>", "feature_architect": "<model>", "swe": "<model>"},
  "reasoning": {"epic_manager": "<supported-value>", "epic_architect": "<supported-value>", "feature_lead": "<supported-value>", "feature_architect": "<supported-value>", "swe": "<supported-value>"},
  "flex_mode": false
}
~~~

The server validates the shape and complete required role set at [WarRoomRequestHandler._handle_activate_epic](../../cascade/war_room/server.py), then [resolve_activation_selection](../../cascade/agent/activation_readiness.py) rechecks freshness, inventory identity, configuration identity, provider availability, deterministic mapping/selection admission, reasoning, Flex, and the Epic document revision. [ActivationReadinessError](../../cascade/agent/activation_readiness.py) is the credential-free typed refusal model.

High-value refusal codes are:

- inventory_stale, stale_inventory_identity, and stale_configuration_identity;
- provider_unavailable, legacy_provider_replacement_required, and missing_mapping;
- malformed_selection and selection_not_admitted (including unavailable models, unsupported reasoning, unsupported Flex, incomplete roles, or invalid capability evidence).

A refusal is fail closed: it returns an actionable code/message, creates no activation event, worktree, persistence, queue authorization, or provider launch. Accepted concrete selection is handed only to the existing activation transaction; runtime handoff remains the next feature's boundary.

## Logic flow

~~~mermaid
sequenceDiagram
    participant UI as Activation dialog
    participant Read as GET/refresh inventory
    participant Map as resolve_activation_selection
    participant Gate as activate_epic server boundary
    participant Tx as existing Epic activation transaction
    participant Provider as provider/runtime handoff

    UI->>Read: request bounded fresh inventory/defaults
    Read-->>UI: sanitized evidence + identities
    UI->>UI: render mapped roles, reasoning, Flex; require explicit confirm
    UI->>Gate: document revision + inventory/config identities + complete selection
    Gate->>Map: re-read and validate all evidence
    alt stale, unavailable, incomplete, unmapped, or unsupported
        Map-->>Gate: ActivationReadinessError
        Gate-->>UI: typed refusal; reopen/refresh
        Note over Gate,Provider: no event, worktree, persistence, or provider launch
    else accepted
        Map-->>Gate: ActivationSelection
        Gate->>Tx: commit existing activation authorization/checkout boundary
        Tx-->>UI: activation accepted
        Tx->>Provider: later runtime handoff (next feature)
    end
~~~

Retry/resume is explicit: a stale or capability refusal preserves no partial activation state; the UI refreshes/reopens, obtains new evidence, and resubmits once. A repeated identical submission is idempotent at the existing activation transaction and must not duplicate authorization or worktree creation.

## Task breakdown

1. task_052_002_001 — Define inventory, explicit capability evidence, deterministic mapping, identity functions, and typed readiness contracts. Delivered symbols are [resolve_activation_selection](../../cascade/agent/activation_readiness.py), [inventory_identity](../../cascade/agent/activation_readiness.py), [configuration_identity](../../cascade/agent/activation_readiness.py), and [ActivationReadinessError](../../cascade/agent/activation_readiness.py).
2. task_052_002_002 — Extend [register_brief_inventory_routes](../../cascade/war_room/brief_inventory_routes.py) consumers and [war_room.js](../../cascade/war_room/static/war_room.js) with the activation dialog: render the five-role mapping, reasoning and team-wide Flex; submit the complete confirmation payload; and reopen on typed refusal without invoking activation. Verify normal rendering, stale inventory/document retry, capability mismatch, legacy-provider replacement, and no-side-effect refusal. It depends on Task 001.
3. task_052_002_003 — Update [WarRoomRequestHandler._handle_activate_epic](../../cascade/war_room/server.py) to validate and revalidate the complete payload through [resolve_activation_selection](../../cascade/agent/activation_readiness.py) immediately before the existing [activate_epic](../../cascade/watchdog/dispatch.py) transaction. Verify accepted handoff, stale/capability/legacy refusals, idempotent retry, and that no event, worktree, persistence, queue authorization, or provider launch occurs before acceptance. It depends on Task 002.

## Design-impact inventory

| Level | Owner/design | Required update and verification |
|---|---|---|
| System context | Root design; no boundary change | No new external system or deployment boundary. Verify existing local provider/forge context remains accurate. |
| Containers | cascade/DESIGN.md and agent boundary | Record the existing provider discovery → selection admission → activation transaction boundary only if final source crosses it; verify no new runtime/container is introduced. |
| Components | cascade/agent/DESIGN.md, cascade/war_room/DESIGN.md, cascade/epic/DESIGN.md | Agent design already links readiness symbols and normal/failure mapping flow. Task 002 owns route/dialog states and source links. Task 003 owns activation transaction and no-side-effect flow in Epic/War Room designs. |
| Integrated Code/source contract | Feature 4 owns final Structurizr/source-contract reconciliation | Tasks must provide real source symbols, native Code-view ownership updates when symbols are added/changed, and report any render/navigation gap rather than inventing a verified artifact. |
| Supplementary behavior | Agent/War Room/Epic designs | Trace normal confirmation, stale inventory, capability mismatch, unavailable legacy provider, and refresh/retry. Verification must include one normal and one refused activation with provider launch and side-effect assertions. |

## Risks & upward questions

- [WarRoomRequestHandler._handle_activate_epic](../../cascade/war_room/server.py) is the existing side-effect boundary; Task 003 must not duplicate or bypass its transaction.
- Existing selection admission has broader reason codes than the feature-level refusal model. The API must preserve the detailed admission evidence while projecting only sanitized, typed reasons.
- If implementation changes cross the current component/source contract, tasks must update the owning designs and leave Feature 4 a precise reconciliation note.

## Verification evidence

- Agent mapping/readiness: [tests/agent/test_activation_readiness.py](../../tests/agent/test_activation_readiness.py), including normal five-role mapping, missing mapping, stale identity, capability mismatch, and legacy replacement.
- Inventory route contract: [tests/war_room/test_brief_inventory_api.py](../../tests/war_room/test_brief_inventory_api.py) plus Task 002 API/browser cases for the dialog and reopen states.
- Activation side-effect fence: Task 003 integration coverage around [_handle_activate_epic](../../cascade/war_room/server.py), the existing activation transaction, event/worktree persistence, queue authorization, and provider launch; refusal assertions must prove all remain untouched.
- Design verification: source links above must resolve; task closeout must record normal and refusal/retry traces plus any Structurizr/source-contract gap.

## Decision log

- dec_001 · 2026-12-01 · Feature Architect · Decision log
  Reuse the existing provider-inventory, selection-admission, War Room confirmation, and Epic activation seams. Keep concrete selections distinct from provider-neutral preferences and require revalidation immediately before activation.
  Rationale: This preserves the existing runtime handoff boundary, prevents silent fallback, and keeps refusals before all activation/provider side effects.
  Honors: REQ-MODEL-003/007 and the Epic handoff constraints.

- `dec_002` · 2026-12-01 · Feature Architect · **API contracts and logic flow**
  Chose Lock the activation contract around sanitized inventory identities, deterministic configured role/size mapping, explicit confirmation, and immediate server-side revalidation through resolve_activation_selection before the existing Epic activation transaction..
  Rationale: This keeps provider-neutral preferences separate from executable selections, requires explicit legacy-provider replacement, and ensures stale, unavailable, malformed, incomplete, or capability-incompatible submissions fail before any activation event, worktree, persistence, or provider launch.
  Honors: REQ-MODEL-003/007; one-provider-per-team mapping; bounded inventory; typed fail-closed refusal; existing runtime handoff boundary..

- `dec_003` · 2026-12-01 · Feature Lead · **Task breakdown and verification**
  Chose Route Task 003 through the existing activation transaction and replace its backlog TBD contract with exact server-side revalidation, side-effect-fence, idempotence, and design-evidence criteria; send the equivalent owned contract to active Task 002 without changing its implementation scope..
  Rationale: The persisted Feature contract already identifies the correct readiness and activation seams. Concrete task records are required for dispatch and review, while active Task 002 must retain ownership of its own record. This keeps one activation authority, prevents silent fallback, and makes refusal behavior testable before any side effect.
  Honors: REQ-MODEL-003/007; one-provider-per-team mapping; immediate revalidation; typed fail-closed refusal; existing Epic activation and runtime-handoff boundaries..

- `dec_004` · 2026-12-01 · Feature Architect · **Architecture impact and source-contract reconciliation**
  Chose Treat the activation inventory/confirmation implementation as a component and integrated Code-view change: retain existing system/container boundaries, preserve the War Room ownership of the HTTP/dialog boundary, and require the queued implementation’s pinned model/design/source symbols to be reviewed before final architecture publication..
  Rationale: The delivered Task 002 diff adds activation route functions, dialog assets, a War Room design section, and native Structurizr Code elements/relationships. The earlier no-diagram-change review predates those committed changes and cannot authorize the changed model. Feature 4 remains responsible for final integrated Structurizr/source-contract reconciliation; until the delivery is merged and its exact artifact tuple is available, publication must not claim the old no-change decision covers the implementation.
  Honors: REQ-MODEL-003/007; design implementation-depth contract; one-provider-per-team activation boundary; Feature 4 ownership of final integrated Structurizr/source-contract reconciliation.

## Closeout

Completed child work: `task_052_002_001` (Define fresh provider inventory, deterministic role/size mapping, and typed readiness contracts), `task_052_002_002` (Build the capability-aware activation inventory API and confirmation dialog), `task_052_002_003` (Integrate confirmed selection with transactional Epic activation and verify fail-closed behavior).
