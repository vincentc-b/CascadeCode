---
id: task_052_001_001
title: Define provider-neutral preference schema and board serialization
tier: task
status: completed
parent: feat_052_001
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: b28bedcedba3469cb713f095587db1465cff97d5
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Define provider-neutral preference schema and board serialization

## Parent Feature

[feat_052_001](../../features/2_active/feat_052_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the durable contract for REQ-MODEL-001/002/006 at the brief/board boundary.

Scope:
- Define the role-keyed preference shape for epic_manager, epic_architect, feature_lead, feature_architect, and swe.
- Support bounded size values small/medium/large, optional reasoning guidance, and team-wide Flex preference without requiring concrete provider/model IDs for newly authored briefs.
- Update cascade/board/types.py, parse.py, and serde.py (or the existing owning modules) so valid preferences round-trip deterministically and malformed maps/unsupported values are rejected before persistence.
- Preserve readable legacy concrete provider/models/reasoning/flex fields without silently converting them into new-authoring output.
- Add focused schema/round-trip/invalid-input tests at the lowest stable boundary; avoid duplicating higher-level API tests.

Acceptance criteria:
- New preference documents serialize and parse with no provider selector or required concrete model IDs.
- All five role keys are covered and missing/extra/malformed role entries fail with actionable validation.
- Supported size/reasoning vocabulary is enforced; Flex remains a boolean.
- Legacy concrete fields remain parseable and distinguishable from new preference data.
- Focused tests pass and identify the relevant source symbols for later design reconciliation.
- No dependency changes or provider calls are introduced.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
