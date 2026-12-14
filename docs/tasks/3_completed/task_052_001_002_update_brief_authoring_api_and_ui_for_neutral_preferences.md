---
id: task_052_001_002
title: Update brief authoring API and UI for neutral preferences
tier: task
status: completed
parent: feat_052_001
children: []
depends_on:
- task_052_001_001
owners:
- swe
skills: []
parent_rev: 8db9cdbe3dccd030326da524c72579ac41a458b1
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Update brief authoring API and UI for neutral preferences

## Parent Feature

[feat_052_001](../../features/2_active/feat_052_001.md)

## Depends on

- task_052_001_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement new-brief authoring for REQ-MODEL-001/002 using the schema from task_052_001_001.

Scope:
- Update cascade/briefs.py and cascade/brief_stack.py defaults/parsing/validation so new briefs collect role-keyed size and optional reasoning guidance plus the team-wide Flex preference.
- Update the existing brief template/create/edit API and War Room authoring UI to remove the new-brief provider/model selector and present the bounded preference controls for all five roles.
- Keep API payloads safe and provider-neutral; do not expose credentials or provider diagnostics.
- Revalidate edit payloads against the durable schema before writing and preserve the explicit legacy compatibility path.
- Add one high-signal API/browser authoring flow covering defaults, valid edits, invalid role/value rejection, and absence of required concrete IDs. Reuse existing fixtures and avoid brittle component-only tests.

Acceptance criteria:
- New create/edit responses and persisted documents use provider-neutral preferences.
- Validation rejects unsupported sizes/reasoning, malformed role maps, and invalid Flex values before any write.
- Existing legacy documents remain editable without forcing provider-neutral migration.
- UI behavior is accessible and communicates validation failures.
- Focused API/browser tests pass with no live provider discovery or model turn.
- Update affected brief/board/agent design statements and source links only as needed to describe current behavior; leave detailed verification evidence to the closeout task.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
