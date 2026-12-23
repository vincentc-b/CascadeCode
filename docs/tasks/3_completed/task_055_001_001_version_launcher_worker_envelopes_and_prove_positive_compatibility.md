---
id: task_055_001_001
title: Version launcher-worker envelopes and prove positive compatibility
tier: task
status: completed
parent: feat_055_001
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 0a7b2b1507f563e6146c66023e7d8774452cdf46
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Version launcher-worker envelopes and prove positive compatibility

## Parent Feature

[feat_055_001](../../features/2_active/feat_055_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Goal

Establish a versioned, bounded launcher/worker protocol and positive worker-only compatibility check before any source update can spawn a candidate worker.

## Acceptance criteria

- Capture the running launcher's protocol offer and measured import/source identity before watching mutable source. Version readiness, health summary and inherited listener/lock/authority descriptor envelopes with documented supported-version/generation rules. An unknown legacy boot offer requires a full-launcher restart prerequisite.
- Bound each wire envelope to 64 KiB and an absolute startup deadline; reject malformed, oversized, unsupported and unknown critical fields with typed, sanitized prerequisites. Deterministic incompatibility fails once without the five-attempt parse loop. No raw receipt, token or unbounded parser exception is exposed.
- Preserve ordinary explicit local-unverified startup and distinguish it from deployment verification. A compatible worker-only decision requires a positive boot-offer/candidate-offer intersection; neither readiness nor compatibility grants work admission.
- Add focused tests for version negotiation, malformed/slow/oversized input, legacy refusal and plain local startup, including a real-process compatible readiness path where practical. Use existing subprocess harnesses; do not mock successful readiness.
- Reconcile `cascade/workspace/DESIGN.md` and `cascade/DESIGN.md` interfaces against the code. Review `cascade-landscape`, `cascade-context`, `cascade-containers`, `cascade-cli-components`, `cascade-supervisor-components`; update affected relationships. Update native `cascade-workspace-commands-code` and model/contract for actual launcher/worker/parser symbols, accurate declaration kinds, semantic IDs and `cascade.parent/sourcePath/sourceSymbol`.
- Closeout records the diagram-impact result for each level, reviewed design paths, source-contract validation, bounded pinned local render, source/design-link resolution, normal and refusal tracing, actual context-to-Code/Level up/deep-link navigation and representative pinned-source opening. If a level is unchanged, give a concrete diff-based reason. Preserve revision-pinned publication and keep design prose current-state only.

## Boundaries

No package install, credential creation, full launcher activation, durable replay, rollback or new supervisor. Preserve REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001. Epic Architect admission gates apply.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
