---
id: task_055_003_002
title: Prove successful upgrade journeys with real launcher and worker processes
tier: task
status: completed
parent: feat_055_003
children: []
depends_on:
- task_055_003_001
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
# Prove successful upgrade journeys with real launcher and worker processes

## Parent Feature

[feat_055_003](../../features/2_active/feat_055_003.md)

## Depends on

- task_055_003_001

## Acceptance criteria

- Reproduce old-launcher/new-worker mismatch; prove a compatible worker-only reload, ordinary local startup, an editable-source candidate, an externally prepared package candidate and a protocol-changing full-pair replacement through `cascade up` and `cascade upgrade prepare|activate`. Do not create/install package bytes as part of a verification-only check.
- Observe real graceful drain/termination, listener and lock retention, process PID/start and capability generation, one owner for the same port, independent exact launcher/worker observation and admission only after the generation-bound gate. Confirm local startup remains deployment-unverified.
- Read health and board before, during and after; assert truthful stage/outage/budget/action fields, no secret or receipt output, successful convergence and no unintended product Git changes. Reuse focused existing tests instead of duplicating cases.
- Review the implemented diff against `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md` and the parent design interfaces. Update any lifecycle Code node/source contract that this task actually changes, retaining real source symbols and accurate declaration kinds; record justified unchanged C4 levels.
- Run focused process tests, source-contract validation and pinned local rendering. Exercise context → container → component → Code, Level up, deep-link restoration and pinned-source opening for lifecycle nodes; check stale symbol/ownership references and warm artifact reuse. Record finite timeout and measured results in closeout.

## Exact integrated acceptance

Use the supported `cascade up`, `cascade upgrade prepare --root --request-id --recipe` and `cascade upgrade activate --root --candidate --authority` commands. The CLI's `accepted` return is request delivery only: assert live termination/readiness and a new independent launcher/worker postcheck with PID, boot/start, exec challenge, protocol/capability generation and exact source/import bytes. Read health and board before, during and after, including closed admission with read-only board access. Compare product Git trees. Use isolated roots/loopback ports, finite deadlines and owned process cleanup.

Retain `test_upgrade_candidate.py::test_prepare_source_candidate_in_separate_process_and_recheck`, `test_worker_activation.py::test_real_worker_only_activation_requires_fresh_proof_on_retained_listener` and `test_full_pair_activation.py::test_real_full_pair_exec_adopts_same_listener_and_admits_verified_worker` as predecessor coverage; record current revision and fresh Task test results separately. Reproduce legacy old-launcher/new-worker mismatch and its explicit full-restart prerequisite; prove ordinary local startup is work-admitted but deployment-unverified. Prove compatible worker-only reload and coordinated protocol-changing pair replacement, graceful drain, same-port/flock exclusion and expected bounded outage without a zero-downtime claim.

Package success requires a named already prepared external package environment and artifact, current signed external package receipt/key and exact activation/recovery targets. No such acceptance material is identified in the feature checkout. The existing tests copy source and fabricate an artifact; they do not satisfy this row. Do not install, copy or extract a package to manufacture acceptance. Report the exact unmet prerequisite to the Feature/Epic owner and leave the package success row open if it remains unavailable.

## Files likely touched

The source, tests, design and architecture files named in the acceptance criteria; keep the diff limited to the observed behavior.

## Implementation notes

Build one public-interface subprocess journey using `tests/harness/cascade_up_subprocess.py` and the preceding feature integration fixtures. Use isolated Git roots and real launcher/worker processes; fake provider/forge transport is allowed, mocked process start/stop/readiness is not.

## Skills

_(none)_

## Test plan

Run the focused scenarios and architecture checks listed above with finite timeouts. Record exact commands, results, process observations, reviewed design paths and any unresolved gap in the Task closeout.

## Out of scope

Live deployment, package installation, credential changes, source reset, unreviewed rollback, new supervisor or ledger, and edits to accepted architecture snapshots.
