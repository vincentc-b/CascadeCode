---
id: epic_060
title: Verify activation from an externally installed Cascade package
tier: epic
status: backlog
parent: null
children: []
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-11-30'
updated: '2026-11-30'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6-astra
  epic_architect: gpt-6-astra
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  epic_manager: high
  epic_architect: high
  feature_lead: high
  feature_architect: high
  swe: medium
plan_approved_at: '2026-11-30T03:10:00.342308+00:00'
---
# Verify activation from an externally installed Cascade package

## Intent

Complete Epic 55’s deferred installed-package demonstration in an isolated workspace. The Epic 55 Manager owns acceptance and coordinates with the external installation actor and an independent reviewer. Current status is unverified. Historical scope and deferral are recorded in Epic 55 and GitHub issue #293.

### Success criteria

- Identify the pre-existing environment root, interpreter, launch entry point, artifact path and SHA-256. Independently recompute installed-file digests, import closure and dependency inventory from the actual installed bytes. Bind the evidence to the accepted review and clean reviewed and integrated revisions.
- Verify the current externally signed package receipt using protected receipt and verification-key references. Confirm that it permits the exact activation target and retained recovery target.
- Run public prepare, activate and resume with real launcher and worker processes on an isolated listener. Independently verify both live processes against the same transition and their fresh exec generations before claiming verified deployment or work admission.
- Record reproducible commands, exact artifact and environment identities, revisions, bounded results, recovery authority and clean shutdown. Have an independent reviewer examine the evidence and the Epic 55 Manager record the acceptance decision.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

The external installation actor supplies separately authorized material. If preparation or installation is needed, obtain current human authorization for the exact artifact or dependency, source, version, environment and install scope. Keep credentials out of the brief and evidence. Declare finite timeouts, workspace and listener isolation, and ownership of process and artifact cleanup before execution. Source copies, synthetic receipts, versions, RECORD metadata, healthy endpoints and source-only runs cannot establish installed-package acceptance. Reuse the existing Epic 55 interfaces and source/refusal coverage. Epic 55 remains closed.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-11-30 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
