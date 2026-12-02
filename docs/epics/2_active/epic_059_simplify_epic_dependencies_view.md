---
id: epic_059
title: Simplify epic dependencies view
tier: epic
status: active
parent: null
children:
- feat_059_001
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-11-27'
updated: '2026-12-02'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6.2-sol
  epic_architect: gpt-6.2-sol
  feature_lead: gpt-6.1-sol
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
  epic_manager: high
  epic_architect: high
  feature_lead: medium
  feature_architect: medium
  swe: low
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-sol
    epic_architect: gpt-6.2-sol
    feature_lead: gpt-6.1-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: low
  flex_mode: false
  document_revision: e73bc04e38860a5ec888795e2f0e70b8f2906e55
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:910fecfb255a4719a9918f56d4d7e8ebfbc9edeff0b6a5afa70dd99c309cdd4d
  selection_fingerprint: sha256:a1220c23ad7cdb21572c0c6b3b4fde2249a5f55539d25c12629556caa81f5ac2
---
# Simplify epic dependencies view

## Intent

Currently, when an epic is planned it seems to show all dependencies and lots of details for each. I would like to re-work this and simplify such that only newly-required dependencies are displayed, the package licence(s), any associated datasets - basically a legal and security overview of that dependency.

### Success criteria

-An epic that needs no new dependencies doesn't display any
-new dependencies only are shown, and their dependencies they pull in (basically delta of fully resolved requirements.txt for python)
-each package licenses are listed

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

To be refined by the Epic Team during planning.

## Core dependencies

To be identified during epic planning.

## Feature breakdown
- feat_059_001

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-11-27 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
