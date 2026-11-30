---
id: task_055_002_003
title: Bind external authority and independently verify both process generations
tier: task
status: completed
parent: feat_055_002
children: []
depends_on:
- task_055_002_001
owners:
- swe
skills: []
parent_rev: 26f8a6989916f3470e81ed210341570ac1b8c7ff
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Bind external authority and independently verify both process generations

## Parent Feature

[feat_055_002](../../features/2_active/feat_055_002.md)

## Depends on

- task_055_002_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Purpose
Provide the independent runtime evidence and authority gate consumed by both activation paths.

## Acceptance
- Implement a retained pinned observer from trusted bytes, in a separate bounded process with no listener, lock, journal-write or admission authority. Its 64 KiB one-use exchange and 30-second deadline bind a fresh exec challenge to live launcher and worker reports, host process identities, executable, loaded import closure, roots, approved recipe, signed authority, candidate/protocol/capability generation and exact live facts. PID alone or self-report cannot prove a new launcher generation. Missing observer/bytes, stale verdict, unverifiable closure, dirty or mixed roots refuse. Replay requires new live inspection.
- Accept editable sources and exact already prepared package environments. Bind interpreter/entry, measured installed files/import closure, artifact/dependency inventory, reviewed/integrated lineage and explicit activation/recovery targets to current signed external evidence. Version/RECORD or source-only authority is insufficient. The current package receipt parser lacks reviewed/integrated lineage and explicit recovery target fields, and only its parser test exists. Close these authority and acceptance-evidence gaps through the approved boundary or surface the exact Epic amendment prerequisite before package activation is accepted. Do not install, copy, extract, issue credentials or reset source.
- Retain a last-working recipe only with independently checked bytes. Recovery requires current explicit authority for those exact bytes; missing rollback authority yields a typed prerequisite. Transport readiness, host observation, deployment verification, admission and product/incident postchecks remain separate. Ordinary local startup stays deployment-unverified.
- Focused tests include changed source, package provenance, stale/absent authority, PID-preserving exec and mixed roots, with a real-process verifier path.
- Reconcile Workspace and Watchdog DESIGN.md authority/postcheck interface, implementation symbols and affected context/container/component/Code model and contract. Validate source contract, pinned bounded render, context→Code/Level up/deep-link/pinned-source, source/design links, normal/refusal traces and measured performance; record gaps in closeout.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
