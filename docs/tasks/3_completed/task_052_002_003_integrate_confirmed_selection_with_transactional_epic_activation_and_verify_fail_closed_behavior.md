---
id: task_052_002_003
title: Integrate confirmed selection with transactional Epic activation and verify fail-closed behavior
tier: task
status: completed
parent: feat_052_002
children: []
depends_on:
- task_052_002_002
owners:
- swe
skills: []
parent_rev: 91c49799f9b41782ceb9c7c23e947d14e87d56ce
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Integrate confirmed selection with transactional Epic activation and verify fail-closed behavior

## Parent Feature

[feat_052_002](../../features/2_active/feat_052_002.md)

## Depends on

- task_052_002_002

## Acceptance criteria

- Extend `WarRoomRequestHandler._handle_activate_epic` in `cascade/war_room/server.py` as the sole confirmation-to-activation boundary.
- Accept only the complete five-role confirmation payload: `document_revision`, `inventory_identity`, `configuration_identity`, one `provider`, all canonical role-to-model selections, all canonical role-to-reasoning values, and team-wide `flex_mode`.
- Revalidate immediately before the existing `cascade/watchdog/dispatch.py::activate_epic` transaction via `cascade/agent/activation_readiness.py::resolve_activation_selection`; check document revision, inventory/configuration identities, provider/model availability, complete roles, reasoning, Flex, mapping/selection admission, and credential readiness.
- Project failures as sanitized typed refusals, including stale document/inventory/configuration, unavailable provider/model, legacy-provider replacement required, missing mapping, malformed/incomplete selection, unsupported reasoning/Flex, and unavailable capability evidence.
- On any refusal, prove that no activation event, worktree, persistence, queue authorization, partial selection state, or provider launch is created or reached.
- On acceptance, hand off exactly once to the existing activation transaction; do not add runtime model handoff or a second activation transaction.
- Preserve legacy concrete values only as defaults; an unavailable legacy provider requires explicit replacement.
- Repeated accepted submission remains idempotent at the existing activation transaction and does not duplicate authorization or worktree creation.

## Files likely touched

- `cascade/war_room/server.py` — confirmation payload decoding, typed refusal projection, and immediate revalidation at `WarRoomRequestHandler._handle_activate_epic`.
- `cascade/agent/activation_readiness.py` — only if integration exposes a missing boundary adapter; reuse existing readiness symbols rather than duplicating validation.
- `cascade/watchdog/dispatch.py` — only to preserve or expose the existing activation transaction seam; no new side-effect path.
- `tests/war_room/` and/or `tests/test_activation_selection_gate.py` — focused accepted/refused activation integration tests and side-effect fences.
- `cascade/epic/DESIGN.md`, `cascade/war_room/DESIGN.md` — current source-linked activation flow, failure/retry traces, and verification evidence if implementation changes require it.

## Implementation notes

Keep the side-effect fence before the existing activation transaction. The readiness result must be the only input that permits activation. Do not infer model size from names, silently substitute providers/models, expose credentials or raw diagnostics, or move runtime handoff into this task. Preserve the Feature contract’s one-provider-per-team and complete five-role selection requirements.

## Skills

_(none)_

## Test plan

- Normal confirmation reaches the existing activation transaction with the complete five-role selection and produces the expected accepted response.
- Stale document revision, stale inventory identity, stale configuration identity, unavailable provider/model, missing mapping, incomplete/malformed roles, unsupported reasoning, unsupported Flex, and unavailable capability evidence each return their typed refusal.
- Legacy concrete values seed defaults; an unavailable legacy provider returns explicit replacement-required refusal and does not silently switch.
- For representative refusal cases, assert no activation event, worktree, persistence, queue authorization, partial selection state, or provider launch occurs.
- Submit the same accepted confirmation twice and assert idempotent activation behavior.
- Run focused tests covering the changed server/readiness/activation paths plus the relevant War Room design/source-link checks.

## Out of scope

- Brief authoring or provider-neutral preference storage.
- New provider backends, credential storage, inventory discovery redesign, or model-size inference.
- Runtime model handoff after Epic activation.
- A second activation transaction, broad activation refactor, or unrelated War Room/UI work.
- Final integrated Structurizr/source-contract reconciliation owned by Feature 4; record any remaining model/render/navigation gap for that owner.
