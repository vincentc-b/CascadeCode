---
id: feat_052_001
title: Brief-neutral preference contract and authoring
tier: feature
status: completed
parent: epic_052
children:
- task_052_001_001
- task_052_001_002
- task_052_001_003
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: c36b04d973a1935b6ea09a613c4eea3b893a497e
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  feature_lead: codex-auto-review
  feature_architect: codex-auto-review
  swe: gpt-5.6-sol
approved_at: '2026-12-01T02:24:59.658672+00:00'
---
# Brief-neutral preference contract and authoring

## Parent Epic

epic_052

## Scope

Implement REQ-MODEL-001/002/006 for provider-neutral role-keyed size, reasoning, and Flex preferences. Update brief parsing, board types/serialization, API/UI authoring, validation, legacy reads, and focused integration tests. Reconcile affected brief, board, and agent DESIGN.md coverage and source-linked verification.

## Data structures

New authoring stores `model_preferences` as a mapping with exactly these roles:

- `epic_manager`
- `epic_architect`
- `feature_lead`
- `feature_architect`
- `swe`

Each role contains a required `size` value (`small`, `medium`, or `large`) and an optional bounded reasoning guidance value (`low`, `medium`, `high`, `xhigh`, `max`, or `ultra`). Team-wide Flex remains the existing boolean `flex_mode`. New preference data is independent from legacy concrete `provider`, `models`, and per-role `reasoning` fields; parsing legacy documents does not synthesize new preferences.

## API contracts

The board parser and serializer round-trip `model_preferences` deterministically. Missing or extra roles, malformed role entries, unsupported fields, unsupported sizes, and unsupported reasoning guidance are rejected before persistence. Existing concrete provider/model/reasoning fields remain readable and editable through their existing compatibility path.

## Logic flow

```mermaid
flowchart TD
  A[Brief input] --> B{New preference map}
  B -->|valid five roles and bounded values| C[Serialize model_preferences and Flex]
  B -->|malformed or unsupported| D[Validation error before write]
  E[Legacy concrete fields] --> F[Parse without conversion]
  C --> G[Board document]
  F --> G
```

## Task breakdown

- task_052_001_003
- task_052_001_002
- task_052_001_001

## Risks & upward questions

Activation-time provider/model mapping and runtime handoff remain owned by later features. No provider inventory or provider call is introduced at the board boundary.

## Decision log

- Provider-neutral preferences are stored separately from legacy concrete selection so backlog documents remain readable without pinning volatile provider/model identifiers.
- The preference role set is exact and bounded; missing or extra roles fail closed before persistence.
- Flex remains one team-wide boolean and is not expanded to per-role state.

- `dec_001` · 2026-12-01 · Feature Lead · **Decision log**
  Chose Store new brief guidance in an exact five-role model_preferences map with bounded size/reasoning values, while preserving legacy concrete selection fields separately; keep Flex team-wide..
  Rationale: Backlog documents must remain provider-neutral and stable while existing concrete documents remain readable and editable without silent conversion.
  Honors: REQ-MODEL-001, REQ-MODEL-002, REQ-MODEL-006.
## Verification evidence

- Source symbols: `cascade.board.types.WorkMeta`, `cascade.board.parse.render_doc`, `cascade.board.parse._optional_model_preferences`, `cascade.board.serde.work_meta_from_dict`, and `cascade.board.validate.validate_doc`.
- Focused command: `pytest -q tests/test_model_preferences.py tests/board/test_parse.py tests/board/test_serde.py tests/board/test_validate.py tests/board/test_types.py --tb=short` — 31 passed.
- `git diff --check` — passed.
- Normal trace: valid five-role preferences serialize and parse without provider/models.
- Failure trace: incomplete role maps and unsupported sizes fail with `SchemaError` before persistence.
- Legacy trace: concrete provider/models remain parseable with `model_preferences is None`.

## Closeout

Completed child work: `task_052_001_001` (Define provider-neutral preference schema and board serialization), `task_052_001_002` (Update brief authoring API and UI for neutral preferences), `task_052_001_003` (Prove legacy compatibility and reconcile brief authoring design coverage).
