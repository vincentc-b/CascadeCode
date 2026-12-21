---
id: feat_067_003
title: Deliver reproducible advisory UI audits and browser evidence
tier: feature
status: backlog
parent: epic_067
children: []
depends_on:
- feat_067_001
- feat_067_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-12-21'
updated: '2026-12-21'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: medium
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: medium
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 19927cccee3db76b8a47edb5361e3645138a8cd3
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:6d09391492b92743be1046da0675561ea4725ef4b2edf6cbb73508ffe2011007
approved_at: '2026-12-21T22:23:34.146862+00:00'
---
# Deliver reproducible advisory UI audits and browser evidence

## Parent Epic

epic_067

## Scope

## Intent
Provide an economical, reproducible verification path using the accepted context adapter and delivered skills. Own success criterion 3.

## Scope
Use the pinned engine and selected upstream skills to run detector, critique and audit against owned HTML/CSS/JavaScript/server-rendered templates and representative rendered states. Store bounded evidence in existing work artifacts. Findings begin advisory.

## Planned Task ownership
- T-audit-runner: pinned invocation, source selection, exit/result interpretation, bounded output and observable failure. Exact location and entry points selected in Feature plan.
- T-browser-evidence: representative local fixtures, desktop/narrow viewports, keyboard/focus, accessibility and loading/empty/error/recovery state evidence.
- T-verification-proof: independent reproducibility, failure/resume and artifact-to-source checks; native Code reconciliation for new audit entry points.

## Acceptance criteria
1. Resolve approved dependency paths without downloading tools per Task. Record pin/version, source revision, resolved visual context, source scope, fixture/state/viewport, command and findings.
2. Scan actual owned sources and rendered templates; exclude generated/vendor assets explicitly. Report unsupported inputs and scan coverage so an empty report cannot imply full coverage.
3. Findings identify component/source, severity, baseline comparison, intentional conventions, material disposition and scoped exception rationale. Contrast detector limitations with critique, audit and real browser coverage.
4. Demonstrate missing tool/context/browser, failed scan, unsupported input, bounded timeout/output and interrupted run. Preserve prior evidence distinctly and rerun against current source; stale or partial evidence cannot become success.
5. No advisory result becomes a delivery gate implicitly. Any promotion uses existing validation configuration and a documented Epic decision; preserve existing functional tests, publication safeguards and authority.
6. Independent reproduction verifies useful artifact/source references. T-verification-proof updates native Code/source contract for significant new implementation, checks navigation/Level up/deep links/pinned source, and traces a normal and failure/restart case.
7. Document setup, execution cost, limitations, rerun and update procedure for managed projects; local Linux pilot is not a downstream platform claim.

## Architecture and validation
Owning design follows actual runner placement; evaluate cascade/workspace/DESIGN.md for tooling/validation, cascade/task/DESIGN.md for execution and cascade/war_room/DESIGN.md for rendered surfaces. Existing validation interfaces and provider wiring remain authoritative. Feature Architect must name the owning component, exact planned runner entry points and native Code view before sign-off; do not create a C4 deployment container for a helper script. Use focused CLI/integration and browser scenarios, not exhaustive synthetic detector tests.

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
