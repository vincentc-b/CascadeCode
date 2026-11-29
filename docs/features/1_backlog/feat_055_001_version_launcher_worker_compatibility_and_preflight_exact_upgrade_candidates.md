---
id: feat_055_001
title: Version launcher-worker compatibility and preflight exact upgrade candidates
tier: feature
status: backlog
parent: epic_055
children: []
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  feature_lead: high
  feature_architect: high
  swe: medium
approved_at: '2026-11-29T07:14:43.655041+00:00'
---
# Version launcher-worker compatibility and preflight exact upgrade candidates

## Parent Epic

epic_055

## Scope

## Intent

Prevent a candidate worker from reaching a launcher that cannot understand its protocol, while preserving ordinary explicitly unverified local startup.

## Scope and acceptance

- Version startup/readiness, health and inherited listener/lock/authority envelopes. Define bounded schemas, supported-version rules and generation compatibility; return sanitized typed prerequisites for unknown, malformed, oversized or unsupported inputs.
- Provide the candidate/admission portion of the supported operator upgrade interface. Bind request ID, exact executable/environment, source or externally prepared package artifact, reviewed/integrated authority where required, workspace/target/tracking roots, host/port and approved configuration.
- Preflight syntax, imports, declared dependencies and protocol in a bounded separate process without installation, binding the serving socket or admitting work. Recheck candidate bytes before activation; dirty or moving evidence refuses.
- Prove positive worker-only compatibility. Retain plain/local startup as unverified; compatibility is not deployment authority.
- Reproduce the historical old-launcher/new-worker readiness mismatch with real local processes and isolated Git roots through supported startup interfaces. Demonstrate the upgraded compatibility gate and ordinary local startup, using existing subprocess harnesses rather than mocked successful readiness.

## Ownership and interfaces

Own CLI admission and workspace launcher/worker handshake/preflight. Publish exact typed candidate and compatibility contracts for the successor activation feature. Preserve REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001 in cascade/workspace/DESIGN.md. No package installation, credential creation, production upgrade or parallel supervisor is authorized.

## Required Task criteria and architecture

Reconcile cascade/workspace/DESIGN.md and affected parent interfaces against implemented code. Review cascade-landscape/cascade-context external boundaries; update cascade-containers/cascade-cli-components if the implementation changes their relationships. Update native cascade-workspace-commands-code plus model/contract for actual handshake/preflight symbols, accurate declaration kinds, cascade.parent/sourcePath/sourceSymbol and relationships. Planned symbols must not masquerade as current source. Preserve semantic IDs and revision-pinned publication.

Task closeout must include source-contract validation, bounded pinned local render, source/design-link checks, actual context-to-Code/Level up/deep-link navigation and representative pinned-source opening, normal/refusal tracing, and concrete reasons for unchanged levels. Keep current designs free of delivery history; record exact verification and remaining gaps in work records. Carry these requirements into every affected Task.

## Dependencies and gates

Use the Epic's canonical software manifest; do not install dependencies. Epic Architect must resolve admission/protocol boundaries before implementation planning is signed off. The successor owns coordinated activation and replay, not this feature.

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

None.

## Decision log

None yet.
