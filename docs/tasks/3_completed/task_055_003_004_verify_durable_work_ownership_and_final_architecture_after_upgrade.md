---
id: task_055_003_004
title: Verify durable work ownership and final architecture after upgrade
tier: task
status: completed
parent: feat_055_003
children: []
depends_on:
- task_055_003_003
owners:
- swe
skills: []
parent_rev: ec2a6b576ae7bb7246dfa7b08258c3785eb3ff3c
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Verify durable work ownership and final architecture after upgrade

## Parent Feature

[feat_055_003](../../features/2_active/feat_055_003.md)

## Depends on

- task_055_003_003

## Acceptance criteria

- Seed a pending Task delivery and graph checkpoint, a review/action claim and an incident before successful and refused upgrades. Compare durable IDs, cursor positions, claims, reservations and ownership after drain, activation, replay and restart. No loss, duplication or unauthorized dispatch.
- Exercise split target/tracking roots; verify source/process evidence binds the target while board/queue/checkpoint ownership remains in the configured tracking root. Compare product Git trees and show no unintended source changes.
- Inspect health and board through verified completion and failure; distinguish transport-ready, host-observed, deployment-verified and work-admitted state. Recheck the exact running launcher and worker independently, including process start and capability generation. Verify no same-port second owner and bounded unchanged-evidence retries.
- Reconcile final diff with root `DESIGN.md`, `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/war_room/DESIGN.md` and README. Keep current design matter-of-fact with source-linked modules, inputs/outputs, persisted state and normal/failure/resume flow. Identify one owner per requirement/decision and valid cross-links.
- Inventory `cascade-context`, `cascade-containers`, `cascade-war-room-components`, `cascade-supervisor-components`, `cascade-war-room-http-code`, `cascade-dashboard-code` and predecessor lifecycle Code views. Update native model, views and source contract for every changed symbol/relationship; justify unchanged levels from exact diff. Do not edit accepted snapshots.
- Run source-contract validation, supported pinned local render and UI traversal: context → container → component → Code Explore, Level up, deep-link restoration and representative pinned-source opening. Check stale renamed/deleted symbols and component ownership; verify warm navigation artifact reuse and batched render bounds with actual measurements. Record reviewed designs, commands, results, gaps and closeout evidence in this Task work record.

## Final evidence ledger and architecture gate

Map every Feature scenario row to a current source revision, exact command, finite timeout, process observation, board/health result and retained predecessor test. A CLI success return or terminal journal field is not pair verification. Seed actual Task queue event/cursor and graph checkpoint, review/action claim and incident reservation before both success and refusal/replay; compare durable IDs, ownership, cursor movement, claims and reservations after restart, including split target/tracking roots and product Git tree equality. Keep Watchdog incident/product postchecks as separate gates. Preserve read-only board inspection while work admission is closed.

Review final diff against root `DESIGN.md`, `cascade/DESIGN.md`, `cascade/war_room/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md` and README. Reconcile landscape/context `cascade-context`, containers `cascade-containers`, `cascade-cli-components`, `cascade-supervisor-components`, `cascade-war-room-components`, Code `cascade-war-room-http-code`, `cascade-dashboard-code`, `cascade-workspace-commands-code`, `cascade-workspace-code`, `cascade-watchdog-code`, and normal/outage/stale/replay behavior. For each unchanged level, give a diff-grounded reason. Verify native model/source contract and pinned bounded local render, actual Context → Containers → Components → Code, Level up, deep link and pinned source; check renamed/deleted symbols and component ownership and measure warm artifact reuse. Designs state current source-linked behavior, persistence and restart paths without delivery history. Record reviewed paths, exact checks, limitations and unresolved gaps in this Task work record.

The successful prepared-package row remains material. If no named pre-existing environment and current external signed authority are supplied, report that gap and do not claim complete Feature acceptance or substitute synthetic package fixtures.

## Files likely touched

The source, tests, design and architecture files named in the acceptance criteria; keep the diff limited to the observed behavior.

## Implementation notes

Complete the integrated acceptance matrix with real process transitions, existing durable records and split repository roles. Reuse the prior subprocess journeys and existing queue/review/incident fixtures.

## Skills

_(none)_

## Test plan

Run the focused scenarios and architecture checks listed above with finite timeouts. Record exact commands, results, process observations, reviewed design paths and any unresolved gap in the Task closeout.

## Out of scope

Live deployment, package installation, credential changes, source reset, unreviewed rollback, new supervisor or ledger, and edits to accepted architecture snapshots.
