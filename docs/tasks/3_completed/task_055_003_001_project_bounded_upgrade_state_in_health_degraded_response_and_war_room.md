---
id: task_055_003_001
title: Project bounded upgrade state in health, degraded response and War Room
tier: task
status: completed
parent: feat_055_003
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 65688630ff946cd1bb0ca2bde02a1ff5216c242a
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Project bounded upgrade state in health, degraded response and War Room

## Parent Feature

[feat_055_003](../../features/2_active/feat_055_003.md)

## Depends on

None.

## Acceptance criteria

- Extend `cascade/workspace/supervisor_readiness.py`, `degraded_responder.py` and `cascade/war_room/health_routes.py` as needed so serving and degraded `GET /api/health` expose safe current/candidate launcher and worker identity, PID/start and capability generation, compatibility, stage/outage, remaining starts and next safe action. Keep ready, host-observed, deployment-verified and admitted states distinct; ordinary local startup stays deployment-unverified.
- Reject or display unknown/stale stage, schema and process evidence as unavailable; cap file reads, strings, arrays and stderr; never expose authority/recipe paths, secrets, raw receipts or writer fences. GET and UI polling cause no journal write, Git/forge/provider call, repair, installation or authority creation.
- Update `cascade/war_room/static/war_room.js` and template/CSS only as needed for a text-only banner covering active transition, refusal and degraded/unverified states. Document `prepare|activate|resume|recover` and exact authority prerequisites in `README.md`.
- Reconcile `cascade/war_room/DESIGN.md` with the actual producer/consumer contract, normal and unknown/failure flow, source links, current verification and no delivery history. Review workspace/Watchdog/root/package interfaces for accurate local implications.
- Update `cascade-war-room-http-code` and `cascade-dashboard-code` in the native model, views and source contract for actual symbols, correct declaration kind and `cascade.parent/sourcePath/sourceSymbol`. Check context/container/component boundaries and keep predecessor lifecycle Code views connected.
- Run focused health/degraded/UI tests, source-contract validation and pinned local render. Verify actual context → container → component → Code Explore, Level up, deep-link restoration, representative pinned-source opening, stale symbol/ownership detection, and warm artifact reuse with measured bounded render/navigation cost. Record exact commands/results and gaps in Task closeout.

## Files likely touched

The source, tests, design and architecture files named in the acceptance criteria; keep the diff limited to the observed behavior.

## Implementation notes

Implement one bounded, read-only operator status path over the existing journal and supervisor evidence.

## Skills

_(none)_

## Test plan

Run the focused scenarios and architecture checks listed above with finite timeouts. Record exact commands, results, process observations, reviewed design paths and any unresolved gap in the Task closeout.

## Out of scope

Live deployment, package installation, credential changes, source reset, unreviewed rollback, new supervisor or ledger, and edits to accepted architecture snapshots.
