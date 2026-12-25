---
id: task_052_003_001
title: Persist accepted selection atomically before activation side effects
tier: task
status: completed
parent: feat_052_003
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 2e50959eb55206b7a139b2e5537cab7a6bc938f4
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Persist accepted selection atomically before activation side effects

## Parent Feature

[feat_052_003](../../features/2_active/feat_052_003.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope

Implement the accepted concrete provider/model/reasoning/Flex selection as canonical live-team state at the activation boundary. Extend the existing Epic activation/checkpoint/document serialization path so validation, persistence, and activation authorization are one fail-closed transaction: stale document or inventory revisions, incomplete role coverage, unavailable/capability-incompatible models, unsupported reasoning/Flex, and legacy-provider mismatch must leave no activation event, worktree, queue, or provider-launch side effect.

## Acceptance criteria

- Accepted selection is persisted before existing activation side effects and is the sole authorized input to that activation run.
- Persistence is revision/fingerprint aware and idempotent; retries cannot duplicate activation state or events.
- Legacy concrete fields remain readable; an unavailable legacy provider requires explicit replacement and never silently falls back.
- Typed readiness/refusal results distinguish stale, unavailable, malformed, and capability-incompatible selections.
- Focused tests cover success, each refusal class, atomic no-side-effect failure, retry/idempotence, and legacy compatibility.
- Update the owning current design/source links for changed activation, checkpoint, selection-admission, and serialization symbols; include normal and failure traces and a concrete context/container/component/Code impact note.

## Likely ownership

cascade/epic/activation.py, cascade/epic/checkpoint.py, cascade/agent/selection_admission.py, relevant board/document serialization, and existing activation tests. Do not broaden into provider discovery UI or downstream runtime migration.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
