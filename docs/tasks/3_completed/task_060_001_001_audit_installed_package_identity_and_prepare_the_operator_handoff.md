---
id: task_060_001_001
title: Audit installed-package identity and prepare the operator handoff
tier: task
status: completed
parent: feat_060_001
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 115ff8c369dec2d0ba280a5c1a8326800f48b367
created: '2026-11-30'
updated: '2026-11-30'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Audit installed-package identity and prepare the operator handoff

## Parent Feature

[feat_060_001](../../features/2_active/feat_060_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Purpose
Produce a read-only readiness record for the externally installed Cascade 0.0.1 bundle. This is evidence preparation, not package acceptance or live execution.

## Acceptance
1. Run the exact `docs/epic_artifacts/epic_060_verify_dependencies.py` checker with `/tmp/cascade-epic55-distribution.OtOQh5ND/venv/bin/python -I -B`. Record command, exit result, inventory digest and measured wheel/interpreter/distribution/import origins. Compare all 42 pinned resolved dependencies and installed bytes without rewriting the inventory. Explain inherited `/opt/conda` packages and the duplicate visible Cascade distribution using actual selected import origins.
2. Inspect the current protected-handoff availability without reading or copying secrets into board artifacts. Name the still-needed receipt/key references, signed schema-3 activation and distinct retained recovery target, accepted PR #303 and clean reviewed/integrated checkout paths, isolated workspace/listener, exact commands, cleanup owner and retained artifacts. Record absent items as acceptance gates; software declaration is already ready.
3. Review `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md` and the pinned model/views/source contract for the existing receipt, preparation, transition, observer and admission boundaries. Create a compact diagram-impact inventory for `cascade-landscape`, `cascade-context`, `cascade-containers`, `cascade-cli-components`, `cascade-supervisor-components`, `cascade-workspace-commands-code`, `cascade-workspace-code`, `cascade-watchdog-code` and Workspace behavior diagrams. Give a specific unchanged reason at each level, or route any actual final-operator-diff change to the implementation owner. Record reviewed paths, link/source-contract checks and gaps in the work record, not in DESIGN.md.
4. Deliver a sanitized readiness/evidence handoff for the dependent live verification task. No installation, credentials, service startup, runtime changes, synthetic receipts, snapshot rewrites or acceptance claim.

## Verification boundary
Use the existing pinned inventory and source contract. A checker pass proves software readiness only. Preserve the externally owned venv, wheel, reviewed checkout and host dependencies.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
