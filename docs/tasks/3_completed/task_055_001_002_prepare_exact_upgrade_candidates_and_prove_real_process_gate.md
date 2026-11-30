---
id: task_055_001_002
title: Prepare exact upgrade candidates and prove real-process gate
tier: task
status: completed
parent: feat_055_001
children: []
depends_on:
- task_055_001_001
owners:
- swe
skills: []
parent_rev: 09607af6150d7ee56a97b3b8a5d5da7c4409dab4
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Prepare exact upgrade candidates and prove real-process gate

## Parent Feature

[feat_055_001](../../features/2_active/feat_055_001.md)

## Depends on

- task_055_001_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Goal

Prepare exact source or externally prepared package candidates through a supported operator interface, implement generation-bound admission acknowledgement and the closed worker gate, and prove the gate against real processes.

## Depends on

task_055_001_001

## Acceptance criteria

- Implement `cascade upgrade prepare --root ROOT --request-id ID --recipe FILE` as a bounded, read-only candidate preparation interface. Return a versioned `PreparedCandidate` or stable typed prerequisite. Bind canonical workspace/target/tracking roots, host/port, approved configuration digest, exact executable and environment, clean source revision/source bytes or existing package environment/artifact/import closure, candidate offer, and review/integration/authority evidence when claiming verified deployment.
- Extend external authenticated receipt parsing with discriminated source/package environment binding. Existing source-only receipts retain existing claims but cannot authorize package activation or rollback. Package evidence names exact external prepared environment, interpreter, entry point, installed-byte/dependency inventory and permitted activation target. Do not create a credential, install/copy/extract a package, modify source, or infer authority from version/RECORD alone.
- Run syntax, entry imports, declared dependency and protocol checks in a separate bounded process using the prepared executable and environment. It inherits no serving listener/lock, starts no worker/graph and binds no port. Use a 30-second wall deadline, bounded output and sanitized failure. Dirty or changing Git, mismatched installed bytes, invalid authority, unsupported protocol and missing exact environment fail before drain. Expose an explicit exact-byte/config/authority recheck callable for the successor activation owner.
- Implement bounded versioned `AdmissionRequest`/`AdmissionAck` parsing and emission on the inherited control channel. Bind request ID, exact candidate digest, worker generation/process identity, boot-measured launcher generation, protocol version, owner verdict and absolute expiry. The worker starts with a process-local closed gate and accepts one current-owner positive acknowledgement only after host observation. Timeout, EOF, explicit refusal, malformed input, stale/replayed acknowledgement, wrong candidate or worker generation and wrong launcher generation stay closed with a sanitized typed prerequisite. The coordinated transition's independent pair-verification and release decision remain with feat_055_002; ordinary local startup can receive an exact host-observed acknowledgement while deployment-unverified.
- Enforce the gate at mutating HTTP, startup repair, audit recovery, graph resume and Watchdog dispatch before any work is admitted. Bounded read-only health and board inspection remain possible. Health distinguishes transport-ready, host-observed, deployment-verified and work-admitted; a status file or restart never restores admission. Prove each closed path under withheld/refused acknowledgement and the corresponding admitted path where applicable.
- Reproduce the old-launcher/new-worker readiness mismatch using isolated Git roots and actual local launcher/worker processes through supported startup interfaces. Show the new gate yields a typed full-restart or incompatibility prerequisite before candidate worker admission, ordinary local-unverified startup, and an actual compatible worker reload: the prepared `worker_only` classification alone is insufficient; a new worker PID/generation must be host-observed and receive the exact current-owner acknowledgement before any mutating work. Assert real process readiness/termination, refusal/timeout closure and no repeated unchanged incompatibility loop. Reuse `tests/harness/cascade_up_subprocess.py`; no mocked successful readiness. Keep local ports and processes test-owned and cleaned up.
- Reconcile `cascade/workspace/DESIGN.md` and affected `cascade/DESIGN.md` CLI interface with implemented source, including the candidate/preflight normal and refusal flows, persistence and restart boundary. Review `cascade-landscape`, `cascade-context`, `cascade-containers`, `cascade-cli-components`, `cascade-supervisor-components`; update changed relationships only. Update native `cascade-workspace-commands-code`, model and source contract for actual CLI/preflight/authority/recheck, acknowledgement parser/emitter and gate symbols and relationships with correct declaration kinds and `cascade.parent/sourcePath/sourceSymbol`.
- Closeout records the final diagram-impact inventory at every level, reviewed designs, source-contract validation, bounded pinned local render, source/design-link checks, actual context → container → component → Code navigation, Level up, deep-link restoration, representative pinned-source opening, warm artifact reuse, one normal and one refusal trace, and concrete reasons for unchanged levels. Preserve revision-pinned publication and current-state design prose.

## Handoff

Publish the exact prepared-candidate, compatibility decision, admission request/acknowledgement and activation-recheck API contract for feat_055_002. The task implements local host-observed admission and the closed gate; feat_055_002 owns the coordinated transition's independent pair-verification verdict and release decision. This task does not drain, exec, replay, install or roll back.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
