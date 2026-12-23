---
id: task_055_003_003
title: Prove upgrade refusal, interruption and bounded replay with real processes
tier: task
status: completed
parent: feat_055_003
children: []
depends_on:
- task_055_003_002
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
# Prove upgrade refusal, interruption and bounded replay with real processes

## Parent Feature

[feat_055_003](../../features/2_active/feat_055_003.md)

## Depends on

- task_055_003_002

## Acceptance criteria

- Interrupt and resume preparation, drain, activation and readiness. Submit concurrent same-content/same-ID and conflicting requests; prove exact rejoin or typed refusal without a second owner or duplicated process.
- Exercise dirty or moved source, import failure, failed or oversized readiness, unsupported/oversized protocol, stale/invalid/mixed-root/old-generation authority and missing rollback authority. Preserve exact refusal reason and next prerequisite without exposing raw receipt, recipe path, key or unbounded stderr.
- Observe actual process termination, lock/listener ownership, worker/launcher PID/start and capability generation across restarts. Prove fixed activation budget and bounded unchanged-evidence retries; recovery only when retained bytes and exact current authority permit it.
- Check health and board at each gate, including degraded responses, unknown stage/schema and process evidence. Reads must be bounded and nonmutating and must never admit work early.
- Reconcile changed lifecycle/Watchdog source, owning designs and native model/contract Code nodes only where behavior changes. Trace normal, failure, isolation and restart paths. Run focused subprocess tests, source-contract validation and pinned render; verify context → container → component → Code, Level up, deep link and pinned source, stale symbols/ownership and warm artifact reuse. Record finite timeouts, exact results and design gaps.

## Exact integrated acceptance

Use real `cascade up` and public `upgrade prepare|activate|resume|recover` commands with finite deadlines and owned process cleanup. Interrupt at each persisted stage: prepared, draining, drained, activating, ready and verified. After restart, assert the same journal identity, retained charges and no admission until a fresh independent pair verdict. Exercise duplicate exact requests, conflicting ID/content, same-port/flock exclusion, lost/changed boot-pinned observer, same-PID exec challenge change and a dead or stale verified process receipt. Assert actual child termination and no second owner.

Drive invalid source/import, malformed/oversized/unknown readiness and protocol, stale/invalid/mixed-root/old-generation authority, unavailable observer and missing recovery permission through public interfaces. Capture bounded typed refusal and exact safe prerequisite, excluding secrets, raw receipts, recipe paths and stderr. Repeat unchanged-evidence resume across launcher restarts until the persisted three-start budget is exhausted; a saved `verified` stage is not fresh proof. Read health and board throughout, including degraded 503 and closed admission, and assert reads do not dispatch or mutate state.

Retain `test_supervisor_transition.py::test_real_process_crash_preserves_charge_for_explicit_resume`, `test_upgrade_observer.py::test_observer_rejects_pid_only_old_exec_and_mixed_roots` and `test_transition_control.py::test_running_launcher_requires_retained_authority_for_explicit_recovery` as prior focused coverage; record current revision and new public-interface results separately. Reconcile changed Workspace/Watchdog source and C4 code view ownership, source contract, pinned render and actual Code navigation.

## Files likely touched

The source, tests, design and architecture files named in the acceptance criteria; keep the diff limited to the observed behavior.

## Implementation notes

Extend the shared real-process harness to make refusal and replay observable through supported startup and upgrade commands. Keep each case bounded and reuse the success journey fixtures.

## Skills

_(none)_

## Test plan

Run the focused scenarios and architecture checks listed above with finite timeouts. Record exact commands, results, process observations, reviewed design paths and any unresolved gap in the Task closeout.

## Out of scope

Live deployment, package installation, credential changes, source reset, unreviewed rollback, new supervisor or ledger, and edits to accepted architecture snapshots.
