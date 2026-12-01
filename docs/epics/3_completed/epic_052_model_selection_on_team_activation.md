---
id: epic_052
title: model selection on team activation
tier: epic
status: completed
parent: null
children:
- feat_052_001
- feat_052_002
- feat_052_003
- feat_052_004
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-11-25'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  epic_manager: codex-auto-review
  epic_architect: codex-auto-review
  feature_lead: codex-auto-review
  feature_architect: codex-auto-review
  swe: gpt-5.6-sol
plan_approved_at: '2026-12-01T02:25:03.175081+00:00'
---
provider: codex
flex_mode: false
models:
  epic_manager: codex-auto-review
  epic_architect: codex-auto-review
  feature_lead: codex-auto-review
  feature_architect: codex-auto-review
  swe: gpt-5.6-sol
---
# model selection on team activation

## Intent

Briefs can remain in a backlog while providers, model catalogs, and account capabilities change. Brief authoring therefore records provider-neutral guidance; activation resolves that guidance against the provider and model inventory available at that time.

The brief records a preferred model size for each existing team role, reasoning effort guidance, and a Flex preference. Activation opens a capability-aware dialog where the operator selects the provider and concrete models. Defaults come from the brief preferences and configured provider mapping. The accepted selection becomes the reviewed runtime selection for the activated team and its descendants.

## Success criteria

- New briefs have no provider selector and do not require concrete model IDs.
- New briefs request model-size and reasoning-effort guidance per role, plus Flex preference defaulting on where applicable.
- Activation opens a selection dialog before activation events, worktree creation, or provider turns.
- The dialog lists available providers/models, derives defaults from preferences and mapping, and allows supported reasoning/Flex choices.
- Stale, unavailable, malformed, or capability-incompatible selections fail closed without activation side effects.
- The accepted provider/model/reasoning/Flex selection is persisted and used by Epic, Feature, and Task runtime resolution.
- Existing backlog documents with legacy concrete fields remain readable, editable, and activatable through an explicit compatibility path.
- Selection fingerprints and provider-readiness checks continue to detect changes between review, activation, and execution.

## Non-goals

- Automatic provider setup, credentials, dependency installation, or remote catalog synchronization.
- Choosing a globally best model.
- Changes to provider isolation, token accounting, Flex recovery semantics, or automatic activation.

## Requirements

- REQ-MODEL-001 — New briefs store provider-neutral, role-keyed model-size and optional reasoning guidance for epic manager, epic architect, feature lead, feature architect, and SWE. Concrete provider/model IDs are not required for new authoring.
- REQ-MODEL-002 — Brief validation accepts only supported size/reasoning values and rejects malformed role maps before writing.
- REQ-MODEL-003 — Activation resolves preferences against a fresh provider inventory and configured mapping, then requires explicit human confirmation.
- REQ-MODEL-004 — Selection validation, persistence, and activation authorization are one transactional boundary; failure commits no activation side effect.
- REQ-MODEL-005 — Runtime consumers use the accepted activation selection consistently for all roles and descendants.
- REQ-MODEL-006 — Legacy documents remain readable and can preserve or explicitly replace their concrete selection at activation.
- REQ-MODEL-007 — Provider/model capability mismatches, unavailable providers, unsupported reasoning, and unsupported Flex are typed readiness failures with no provider launch.

## Macro-architecture

Existing War Room, board, provider discovery, selection-admission, and Epic activation boundaries remain. The concrete selection boundary moves from brief creation to activation.

~~~mermaid
flowchart LR
  B[Brief form] --> P[Provider-neutral preferences]
  P --> D[Backlog document]
  D --> A[Human activates]
  A --> I[Fresh inventory]
  A --> M[Configured mapping]
  I --> S[Selection dialog]
  M --> S
  S --> V[Admission and capability validation]
  V -->|refused| W[Typed error; no side effect]
  V -->|confirmed| R[Persist accepted selection]
  R --> X[Existing activation transaction]
  X --> T[Runtime resolution]
~~~

### Component responsibilities

- cascade/briefs.py and cascade/brief_stack.py own provider-neutral parsing/defaults/validation.
- cascade/board/types.py, parse.py, and serde.py own durable preference and accepted-selection serialization.
- cascade/agent/discovery/* owns bounded provider/model availability and capabilities; inventory metadata must support size mapping and reasoning/Flex validation.
- A shared selection-mapping boundary deterministically maps size/role preferences to concrete models and fails closed when no mapping exists.
- cascade/war_room/* owns the read-only inventory API and activation dialog.
- cascade/war_room/server.py and activation command revalidate the submitted document revision, inventory identity, credentials/capabilities, complete role coverage, reasoning, and Flex before calling activation.
- cascade/epic/activation.py performs existing side effects only after selection acceptance.
- cascade/epic/boot.py, cascade/feature/boot.py, cascade/task/boot.py, and cascade/watchdog/model_resolve.py consume accepted selections and preserve current fingerprint/revision checks.
- cascade/agent/selection_admission.py remains the common fail-closed gate; activation adds human confirmation and does not bypass it.

### Durable data contract

The document distinguishes:

1. model_preferences: role-keyed provider-neutral size and optional reasoning guidance.
2. provider, models, reasoning, and flex_mode: accepted concrete selection, written at activation for the live team and inherited through existing child handoff.
3. selection fingerprint and inventory/config revisions: derived evidence, not brief-authored fields.

Legacy provider/models fields remain readable and are shown as saved defaults only for old documents; new authoring does not emit them.

### Activation and recovery

The server obtains bounded fresh inventory, computes defaults, displays choices, and validates the confirmed selection against current document revision and inventory identity. Only then does it persist the accepted selection and run the existing activation transaction. A stale submission is refused and reopened. Restart and child handoff reload accepted selection from canonical documents. Post-activation provider recovery may change selection only through existing recovery authorization and fingerprint rules.

## Cross-module constraints

- Discovery is bounded and read-only for dialog population.
- Credentials and provider diagnostics stay out of brief documents and UI payloads.
- Model size is explicit inventory/config metadata, never inferred from model names.
- Missing mappings never silently fall back after confirmation.
- Activation remains idempotent and retries do not duplicate events/worktrees.
- No new runtime dependency is required.

## Core dependencies

- Existing provider inventory/capability, board schema/revision, activation transaction, selection-admission, recovery, fingerprint, War Room API, and browser test boundaries.
- Existing provider/model configuration in cascade.toml, extended only if needed for stable size/role defaults.
- pyproject.toml prerequisites remain unchanged. The declared verification recipes are satisfied in the target environment; no installation or upgrade is required or authorized.

## Diagram-impact inventory

| Level | Impact and ownership |
|---|---|
| Landscape / system context | No boundary change; verify the existing context view unchanged. |
| Containers | War Room-to-activation and runtime-to-provider data flow changes; activation/War Room feature updates and verifies affected container relationships. |
| Components | Brief authoring, inventory/mapping, activation transaction, and model resolution change; feature plans assign source-linked ownership and design updates. |
| Integrated Structurizr Code views | Update cascade-war-room-http-code and cascade-architecture-browser-code, cascade-epic-code, cascade-agent-code, and cascade-watchdog-code only for changed symbols; verify Explore, Level up, deep links, and pinned source. Feature 4 owns source-contract/model reconciliation; representative symbols include brief parsing/serialization, inventory and mapping, activation admission/persistence, runtime resolution, and the War Room activation route. |
| Supplementary behavior | Add a normal/failure/resume activation sequence covering stale inventory, capability mismatch, retry, restart, and legacy activation. |

Planning does not claim product-design or model changes are already implemented. Feature 1 must reconcile the root DESIGN.md statement that brief creation captures provider/model choices with the provider-neutral brief contract, plus cascade/board and cascade/agent designs. Feature 2 must reconcile cascade/war_room and cascade/epic designs for inventory, confirmation, and transactional activation. Feature 3 must reconcile cascade/epic, cascade/feature, cascade/task, cascade/watchdog, and cascade/agent designs for persistence, handoff, recovery, and restart. Feature 4 must reconcile the root and affected child designs against the implemented diff and pinned Structurizr model/source contract, including a concrete no-change rationale for any unchanged landscape level. Each feature must record reviewed design paths, source symbols, normal and failure/resume traces, verification commands/results, and unresolved gaps in its work closeout.

## Feature breakdown
- feat_052_004
- feat_052_003
- feat_052_002
- feat_052_001

Dependency verification is satisfied. Child Features are minted in the sequence below, with later runtime handoff depending on the earlier preference and activation contracts.

1. Brief-neutral preference contract and authoring: replace new brief selectors with role-keyed size/reasoning/Flex guidance; extend board serialization and validation; preserve legacy reads; update API/UI and focused tests; reconcile brief/board/agent design coverage.
2. Activation inventory, mapping, and confirmation: add inventory/mapping API and dialog; define deterministic role/size mapping; expose capability-aware controls; enforce revision/inventory checks and typed refusals; update War Room/Epic design and flow evidence.
3. Accepted-selection persistence and runtime handoff: persist accepted selection before activation side effects; migrate Epic/Feature/Task boot, dispatch, recovery, and child handoff; preserve fingerprints, idempotence, restart behavior, and legacy compatibility; add integration tests.
4. Architecture reconciliation and end-to-end verification: reconcile root and affected DESIGN.md files and pinned Structurizr source contracts; verify normal and failure/resume paths; run focused and architecture/source-link checks, including context→container→component→Code navigation, Level up, deep links, pinned source, renamed/deleted symbol checks, and warm-navigation/render-bound checks; record bounded gaps.

## Open questions

None. The planning choices below close the previously open items.

### Resolved planning choices

- Supported preference sizes are small, medium, and large; provider default is not a stored preference value.
- Deterministic size-to-model mapping is configured per provider and role, while discovered inventory supplies availability and capability evidence.
- One provider serves the activated team; each role may select a different model from that provider.
- Flex remains a team-wide boolean, consistent with the existing runtime contract.
- An unavailable legacy provider requires explicit replacement during activation; no silent fallback is permitted.

## Decision log

- 2026-11-25 · Human · Brief approved through merge request review.
- 2026-11-30 · Epic Architect · Concrete provider/model selection moves to activation; briefs store provider-neutral role preferences.
- 2026-11-30 · Epic Architect · Activation is a server-validated transactional boundary; no side effect or provider launch precedes confirmed capability admission.
- 2026-11-30 · Epic Architect · Legacy concrete fields remain readable, while new authoring emits preferences and activation writes accepted concrete selection.

- `dec_001` · 2026-11-30 · Epic Architect · **Decision log**
  Chose Concrete provider/model selection moves to activation; briefs store provider-neutral role preferences..
  Rationale: Backlog briefs can outlive provider catalogs and account capabilities, so concrete IDs must be resolved at the human activation boundary.
  Honors: REQ-MODEL-001, REQ-MODEL-003.

- `dec_002` · 2026-11-30 · Epic Architect · **Decision log**
  Chose Activation is a server-validated transactional boundary; no activation side effect or provider launch precedes confirmed capability admission..
  Rationale: A stale or unsupported selection must not create partial lifecycle state or invoke a provider.
  Honors: REQ-MODEL-004, REQ-MODEL-007.

- `dec_003` · 2026-11-30 · Epic Architect · **Decision log**
  Chose Legacy concrete selection fields remain readable, while new authoring emits provider-neutral preferences and activation writes the accepted concrete selection..
  Rationale: Existing backlog documents must remain operable while new documents stop pinning volatile provider/model identifiers.
  Honors: REQ-MODEL-005, REQ-MODEL-006.

- `dec_004` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Supported preference sizes are small, medium, and large; provider default is not a stored preference value..
  Rationale: A bounded vocabulary keeps brief validation provider-neutral and makes mapping deterministic.
  Honors: REQ-MODEL-001, REQ-MODEL-002.

- `dec_005` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Size-to-model mapping is configured per provider and role; discovered inventory supplies availability and capability evidence..
  Rationale: Configuration owns stable role intent while fresh discovery owns current readiness; neither source silently substitutes for the other.
  Honors: REQ-MODEL-003, REQ-MODEL-007.

- `dec_006` · 2026-12-01 · Epic Manager · **Decision log**
  Chose One provider serves the activated team, with a distinct model allowed per role within that provider..
  Rationale: This preserves the existing team-level provider boundary while allowing role-specific model selection.
  Honors: REQ-MODEL-003, REQ-MODEL-005.

- `dec_007` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Flex remains a team-wide boolean..
  Rationale: The change does not expand the existing Flex contract to per-role state.
  Honors: REQ-MODEL-001, REQ-MODEL-005.

- `dec_008` · 2026-12-01 · Epic Manager · **Decision log**
  Chose An unavailable legacy provider requires explicit replacement during activation; no silent fallback is permitted..
  Rationale: Legacy readability is preserved without allowing stale concrete identifiers to bypass current readiness checks.
  Honors: REQ-MODEL-006, REQ-MODEL-007.

- `dec_009` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep Feature 4 active and enforce the staged gate: Task 001 reconciliation must be integrated and revalidated; Task 002 must then produce the exact pinned 25-view artifact and report hash; only that accepted artifact may unblock Task 003 navigation/recovery checks and final publication review..
  Rationale: The current bounded validation passes the source-contract portion and fails only the delegated reconstruction safeguards. Accepting the partial four-view export, substituting a newer artifact, or running downstream navigation against an unaccepted artifact would violate exact lineage, delegated ownership, and the publication boundary.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4's exact-lineage contract, and the design verification/closeout requirements..

- `dec_010` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep Feature 4 active; accept Task 002 as the prerequisite for Task 003, but withhold architecture publication and Epic completion until Task 003's downstream evidence passes and the supervisor integrates and reruns the bounded Epic-side gate..
  Rationale: Feature 4 reports the exact bounded source/reconstruction gate passing with 21 tests after Task 002 integration. Task 003 is therefore unblocked, but its required navigation, Level-up/deep-link, pinned-source, normal/failure-resume, stale-link, warm-navigation, and render-bound evidence remains outstanding. The Epic integration checkout is still at the pre-Task-002 revision and independently fails the old 3 safeguards, so no parent-side publication claim is warranted.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4's exact-lineage acceptance sequence, and the design verification/closeout requirements..

- `dec_011` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and withhold publication and completion until supervisor integration brings the accepted Feature 4 Task 002/003 lineage into the Epic checkout, then rerun the parent-side bounded gate. Treat the current root-design Evidence gap and all remaining exact-lineage artifact failures as open until the rerun passes..
  Rationale: The parent checkout at de5c531c independently reports 17 passed and 3 failed: the captured export contains 4 of 25 contract views, the root-covered cascade design lacks the required Evidence heading, and architecture/review-units.json does not match the pinned report hash. Feature 4 reports newer Task 002/003 progress, but those artifacts are not present in the Epic checkout and cannot support publication until supervisor integration and fresh parent-side verification.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage acceptance sequencing, and design verification/closeout requirements..

- `dec_012` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and withhold architecture publication and completion. Require supervisor integration of the accepted Feature 4 Task 002/003 lineage, then rerun the complete parent-side architecture gate before any sign-off..
  Rationale: On clean Epic HEAD 7608b87a, the bounded suite `python -m pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py tests/workspace/test_c4_review.py tests/architecture/test_final_reconstruction_validation.py` produced 37 passed and 3 failed in 147.31s. The failures are the captured export containing only 4 of 25 contract views, missing literal Evidence: coverage in an included design, and architecture/review-units.json SHA b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da versus the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature-side reports are not parent evidence until integrated and freshly revalidated; the live navigation journey also reported a 503/timeout before navigation, so no completion claim is warranted.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage acceptance sequencing, and the design verification/closeout requirements..

- `dec_013` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require Feature 4 to revalidate Task 003's supported context-discovery/browser journey against the accepted Task 002 artifact in a responsive environment before any navigation, pinned-source, recovery/resume, warm-navigation, or completion claim..
  Rationale: The authoritative Feature 4 handoff reports that Task 003's bounded source/render/review/reconstruction and focused stale-owner/hash/cache/bounds checks passed, but the supported live journey failed closed before navigation: GET /api/architecture/contexts exceeded the 10-second handler deadline, returned 503, and #architecture-ready timed out after 210 seconds. The recovery projection reports no safe automatic action. Parent-side publication therefore remains unsupported; supervisor integration and a fresh responsive run are required.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4's exact-lineage publication gate, delegated Task 003 ownership, failed-closed verification, and the design verification/closeout requirements..

- `dec_014` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; treat the current parent checkout as non-evidence for Feature 4 completion, and await the Feature-owned Task 003 responsive rerun plus supervisor integration before another bounded parent gate..
  Rationale: The owned checkout is clean at 87e96253 and still predates the accepted Feature 4 artifact. The parent-side bounded command did not complete in this environment and was stopped after exceeding the practical bounded wait; no pass is inferred. Supervision reports Task 003's integration-branch update deferred as busy/awaiting owner decision. The prior supported live journey failed closed before navigation with /api/architecture/contexts returning 503 after the 10-second deadline. No navigation, source, recovery, warm-navigation, or publication success can be inferred.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage sequencing, delegated ownership, failed-closed verification, and design review/closeout requirements..

- `dec_015` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; treat the bounded parent-side architecture run as inconclusive after timeout, and await supervisor-integrated Feature 4 Task 003 responsive-environment evidence before rerunning the parent gate..
  Rationale: On the clean Epic checkout, the complete architecture command was stopped after 129.94 seconds with 14 tests passed and no completed result; the interruption occurred while the run was still active. Child supervision shows Feature 4 remains active, with its integration-branch update recovered as a no-op, but no parent-visible accepted Task 003 navigation/source/recovery/warm-bound evidence is available. A partial test count is not a publication or completion signal.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage sequencing, delegated ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_016` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; treat the latest Task 003 responsive rerun as failed-closed and require a current owner delivery with concrete live navigation/recovery evidence before supervisor integration and a fresh parent-side gate..
  Rationale: Feature 4 reports the accepted Task 002 artifact and a clean 41-test scoped suite, but the supported live journey still exceeds the 10-second context-discovery deadline, returns HTTP 503, and times out readiness after 210 seconds. No context-to-Code navigation, Level up, deep-link, pinned-source, stale-link, normal/failure-resume, warm-reuse, or render-bound success is observed. Supervision shows the integration-branch recovery completed as a no-op, so there is no new parent-integrated evidence to accept. The Epic must not infer completion from bounded child tests or a failed-closed live run.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage sequencing, delegated Task 003 ownership, failed-closed verification, and the design verification/closeout requirements..

- `dec_017` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supervisor integration of the current Task 003 delivery, then rerun the complete Epic-side architecture gate before any publication or completion decision..
  Rationale: The authoritative Feature 4 record reports Task 003 has consumed contract 99b4f276514af874e9ebc43b7d083edf0d4737f7a2ecdb987b1fa1709e63e440 and has a current queued delivery 1efb086bddd3a18a4634499b9843c2b2fd9d2550 based on Feature revision b4b85090b25eb8a38a604ac9f67df35879e6c79f. Its prior supported live journey failed closed before navigation because GET /api/architecture/contexts exceeded the 10-second deadline, returned HTTP 503, and readiness timed out after 210 seconds. No context-to-Code navigation, Level up, deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, or render-bound success is established. Parent publication requires integrated current evidence and a fresh bounded gate.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, accepted Task 002 artifact, Task 003 acceptance criteria, delegated ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_018` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supervisor integration of Task 003's current delivery, preservation of its failed-closed live-journey limitation unless superseded by fresh evidence, and a fresh parent-side bounded gate before any architecture publication or completion claim..
  Rationale: The actual Epic checkout is clean at 8ffd2e94 and the bounded command `python -m pytest -q tests/workspace/test_c4_source.py tests/architecture/test_final_reconstruction_validation.py` reports 17 passed and 3 failed: the captured export has 4 of 25 contract views, the covered cascade/DESIGN.md lacks Evidence:, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature 4 reports a current Task 003 delivery, but it is queued and the authoritative live journey failed before navigation because GET /api/architecture/contexts exceeded the 10-second deadline and returned 503. No child-reported or queued result substitutes for supervisor-integrated parent evidence.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage acceptance sequencing, delegated ownership, and the design verification/closeout contract..

- `dec_019` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supervisor integration of the current Task 003 delivery 1efb086bddd3a18a4634499b9843c2b2fd9d2550, preserve the failed-closed live-journey limitation unless superseded by fresh evidence, and rerun the complete Epic-side architecture gate before publication or completion..
  Rationale: Feature 4 reports the accepted Task 002 artifact and a current Task 003 delivery, but the latest supported journey only reached context discovery: GET /api/architecture/contexts returned 200 in 8.304 seconds, the snapshot request returned 202, then snapshot-status exceeded the 10-second handler deadline and returned 503; readiness timed out after 210 seconds, with no receipt paths. Therefore context-to-Code navigation, Level up, deep links, pinned source, stale-link rejection, recovery/resume, warm navigation, and render-bound success remain unobserved. Queued child evidence cannot substitute for supervisor-integrated parent evidence.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage sequencing, delegated Task 003 ownership, failed-closed verification, and the design verification/closeout requirements..

- `dec_020` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supervisor integration of current Task 003 delivery 1efb086bddd3a18a4634499b9843c2b2fd9d2550, preserve its failed-closed live-journey limitation unless superseded by integrated evidence, and rerun the complete Epic-side architecture gate before publication or completion..
  Rationale: The owned Epic checkout remains clean at 54f70afd and does not contain the current Feature 4 delivery. The latest supported Task 003 run reached context discovery (HTTP 200 in 8.304s) and snapshot submission (202), but snapshot-status polling exceeded the 10-second handler deadline and returned 503; readiness timed out after 210 seconds with no receipt paths. Therefore context-to-Code navigation, Level up, deep links, pinned source, stale-link rejection, recovery/resume, warm navigation, and render-bound success remain unobserved. The supervisor inspection shows the previous integration-branch recovery completed as a no-op, so no parent evidence can be inferred.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, accepted Task 002 artifact, Task 003 acceptance criteria, delegated ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_021` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supervisor integration of the current Task 003 delivery 1efb086bddd3a18a4634499b9843c2b2fd9d2550, preserve the failed-closed live-journey limitation unless superseded by integrated evidence, and rerun the complete Epic-side architecture gate before publication or completion..
  Rationale: The Epic worktree remains clean at 240c3625 and contains no current Feature 4 delivery. Feature 4's latest supported run reached context discovery in 8.304 seconds and snapshot submission (202), but snapshot-status polling exceeded the 10-second handler deadline and returned 503; readiness timed out after 210 seconds with no receipt paths. Supervision shows the integration-branch recovery completed as a no-op. Therefore no context-to-Code navigation, Level up, deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, or render-bound success is parent evidence.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, accepted Task 002 artifact, Task 003 acceptance criteria, delegated ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_022` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the no-op Task 003 recovery result as non-evidence, and require supervisor integration of a current Task 003 delivery followed by a complete parent-side gate before publication or completion..
  Rationale: The owned checkout is clean at 0ee848bb. The bounded parent command reports 17 passed and 3 failed: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md lacks the literal Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da rather than the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Supervisor inspection shows Task 003 recovery completed as a no-op and supplies no new integrated delivery. Child-reported live evidence remains failed-closed at snapshot-status polling, so navigation, source, recovery, warm-navigation, render-bound, publication, and completion claims remain unsupported.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, Feature 4 sequencing, delegated ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_023` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the failed-closed Task 003 live-journey result, await a valid current delivery through the supported lifecycle, then rerun the complete parent-side architecture gate before publication or completion..
  Rationale: Authoritative Feature 4 supervision still shows Task 003 active under the consumed contract, while the queued delivery is non-current and the prior integration recovery completed as a no-op. The supported run reached context discovery and snapshot submission but snapshot-status polling exceeded the 10-second handler deadline and returned 503; readiness timed out with no receipt paths. No context-to-Code navigation, Level up, deep link, pinned source, stale-link rejection, recovery/resume, warm-navigation, or render-bound success is established. The Epic checkout therefore has no accepted current Task 003 evidence, and no parent-side publication or completion claim is supportable.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage sequencing, delegated ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_024` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the current failed parent-side gate, and require a supervisor-integrated current Task 003 delivery plus complete parent rerun before publication or completion..
  Rationale: The owned checkout is clean at bc7f3e83. The bounded suite reports 17 passed and 3 failed: the pinned export contains only 4 of 25 contract views, the covered cascade/DESIGN.md leaf is missing the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Authoritative supervision shows Task 003 remains active and its latest recovery was a no-op; no accepted current Task 003 evidence is integrated. Therefore navigation, Level up, deep links, pinned source, stale-link rejection, recovery/resume, warm navigation, render bounds, publication, and completion remain unverified.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_025` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-gated; preserve Task 003's failed-closed live limitation, treat the completed recovery as a no-op, and await a current valid Task 003 delivery before any parent-side gate or publication decision..
  Rationale: Authoritative Feature 4 supervision shows the integration-branch recovery completed with no_op=true and merge_sha e927e6ebc0d6cae06520010c7874109f08ee4f5d, but it does not provide a valid Task 003 delivery. The latest supported journey reached context discovery and snapshot submission, then snapshot-status polling exceeded the 10-second handler deadline and returned HTTP 503; readiness timed out after 210 seconds with no receipt paths. Therefore context-to-Code, Level up, deep-link, pinned-source, stale-link, normal/failure-resume, warm-navigation, and render-bound success remain unverified. The next accepted step is the original execution path producing current evidence, followed by supervisor integration and a complete Epic-side bounded rerun.
  Honors: Epic 052 exact-lineage publication gate, accepted Task 002 artifact, Task 003 acceptance criteria, failed-closed verification, delegated ownership, and design review/closeout requirements..

- `dec_026` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the current parent-side three-failure gate and await supervisor-integrated Task 003 evidence before rerunning or publishing..
  Rationale: On clean Epic HEAD d9f4a96b, the bounded command `python -m pytest -q tests/workspace/test_c4_source.py tests/architecture/test_final_reconstruction_validation.py` completed with 17 passed and 3 failed. The captured export contains 4 of 25 contract views, the included cascade/DESIGN.md lacks the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da rather than the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature 4 remains active; supervision records Task 003 recovery as a no-op and does not provide accepted parent-integrated navigation, source, recovery, warm-navigation, or render-bound evidence. No completion or publication claim is supported.
  Honors: The exact pinned architecture lineage, the Epic diagram-impact inventory, delegated Feature 4 ownership, Task 003 acceptance criteria, and the design verification/closeout contract..

- `dec_027` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve Task 003's failed-closed live limitation and await a current valid delivery through the original execution path before any integration or downstream gate..
  Rationale: The authoritative Feature 4 supervision inspection shows Task 003 recovery completed as a no-op and supplies no valid current delivery. The clean Epic checkout is ahead of origin but unchanged locally; the bounded parent suite completed with 17 passed and 3 failed. The failures are the captured export containing only 4 of 25 contract views, missing literal Evidence: coverage in an included cascade/DESIGN.md, and architecture/review-units.json actual SHA b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da versus pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. The latest live journey remains failed-closed at snapshot-status polling (HTTP 503 after the 10-second deadline, readiness timeout, no receipt paths), so no navigation, Level-up/deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, or render-bound success is established. No publication or completion claim is supportable.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 ownership, Task 003 acceptance criteria, failed-closed verification, and the design verification/closeout requirements..

- `dec_028` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the three parent-side failures and await supervisor integration of a current valid Feature 4 Task 003 delivery before rerunning or publishing..
  Rationale: The clean Epic checkout at 3dda45ea reports 17 passed and 3 failed: the captured export contains only 4 of 25 contract views, the included cascade/DESIGN.md lacks the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature supervision reports Task 003 recovery as a no-op and supplies no accepted current parent-integrated delivery. No navigation, pinned-source, recovery, warm-navigation, render-bound, publication, or completion claim is supported.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 ownership, Task 003 acceptance criteria, and the design verification/closeout requirements..

- `dec_029` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the current three parent-gate failures and await a supervisor-integrated, current Task 003 delivery before rerunning or publishing..
  Rationale: On clean Epic HEAD 97780432, `pytest -q tests/workspace/test_c4_source.py tests/architecture/test_final_reconstruction_validation.py` completed with 17 passed and 3 failed. The captured export contains 4 of 25 contract views; the included cascade/DESIGN.md lacks the required Evidence: heading; and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature 4's last authoritative live journey remains failed-closed at snapshot-status polling and readiness timeout, so navigation, source, recovery, warm-navigation, and render-bound success remain unverified. No completion or publication claim is supportable.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 ownership, Task 003 acceptance criteria, failed-closed verification, and design verification/closeout requirements..

- `dec_030` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the three parent-side failures and await a valid supervisor-integrated Task 003 delivery before rerunning or publishing..
  Rationale: The clean Epic checkout at d4f4203c reproduces 17 passed and 3 failed in the bounded architecture gate: the captured export contains 4 of 25 contract views, the included cascade/DESIGN.md lacks the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature 4 supervision reports Task 003 recovery as a no-op and supplies no accepted current delivery; its last live run remains failed-closed at snapshot-status polling and readiness timeout. Navigation, pinned source, recovery/resume, warm navigation, render bounds, publication, and completion remain unverified.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4/Task 003 ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_031` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the current three parent-side failures and wait for a valid current Task 003 delivery through the original execution path before any integration, rerun, publication, or completion decision..
  Rationale: The clean Epic checkout at 26c46601 reproduces 17 passed and 3 failed in the bounded architecture gate: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md lacks the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature 4's authoritative record still reports Task 003 delivery_invalidated_revalidation_pending with an unsafe non-retryable incident and no safe recovery action; its live run failed at snapshot-status polling with HTTP 503 and readiness timeout, so navigation, pinned source, stale-link, recovery/resume, warm-navigation, and render-bound evidence remain unverified. Delegated implementation and artifacts remain outside Epic ownership.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and design review/closeout requirements..

- `dec_032` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the three parent-gate failures and await supervisor integration of a current valid Task 003 delivery before rerunning or publishing..
  Rationale: The clean Epic checkout reproduces 17 passed and 3 failed. The captured export contains 4 of 25 contract views, the reconstruction evidence covers cascade plus nine child DESIGN.md owners without a literal Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da rather than the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Task 003's prior live journey remains failed-closed, and delegated implementation and artifacts are outside Epic ownership.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and the design review/closeout requirements..

- `dec_033` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; route the current Task 003 delivery 4888662f7cbf2c58dc4c3773a46805f1b1345525 through supervisor integration, then rerun the complete parent-side gate before any publication or completion decision..
  Rationale: The clean Epic checkout independently reproduces 17 passed and 3 failed: the captured export has 4 of 25 contract views, an included cascade/DESIGN.md lacks the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da rather than the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature 4 reports a current queued delivery, but it is not parent-integrated. Its latest live run also failed closed during snapshot-status polling with HTTP 503 after the handler deadline and readiness timeout, so navigation, pinned source, recovery/resume, warm navigation, and render-bound success remain unverified.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, accepted Task 002 artifact, Task 003 acceptance criteria, delegated ownership, failed-closed verification, and design review/closeout requirements..

- `dec_034` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the three parent-gate failures and await a valid supervisor-integrated Task 003 delivery before rerunning or publishing..
  Rationale: On clean Epic HEAD 82fc0afc, `python -m pytest -q tests/workspace/test_c4_source.py tests/architecture/test_final_reconstruction_validation.py` completed with 17 passed and 3 failed. The captured export contains 4 of 25 contract views, the included cascade/DESIGN.md lacks the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature supervision reports the prior Task 003 integration recovery as a no-op and supplies no accepted parent-integrated navigation, source, recovery, warm-navigation, or render-bound evidence. No publication or completion claim is supported.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and the design verification/closeout requirements..

- `dec_035` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supervisor integration of Feature 4 delivery 4888662f7cbf2c58dc4c3773a46805f1b1345525 through the supported lifecycle, then rerun the complete parent-side architecture gate before publication or completion..
  Rationale: The latest Feature 4 handoff reports the exact scoped source/render/review/reconstruction suite passing 41 tests on clean revision 18c0ca42 and confirms root cascade/DESIGN.md now contains Evidence:. However, Task 003 is not parent-integrated and has no accepted live context-to-Code, Level-up/deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, or render-bound evidence. The prior supported run failed closed at snapshot-status polling with HTTP 503 after the handler deadline and readiness timeout with no receipt paths. Child evidence cannot substitute for supervisor-integrated parent evidence, so publication and completion remain withheld.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage sequencing, delegated Task 003 ownership, failed-closed verification, and the design verification/closeout requirements..

- `dec_036` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the current parent-side three-failure gate and await supervisor integration of a valid current Task 003 delivery before rerunning or publishing..
  Rationale: The clean Epic checkout reproduces 17 passed and 3 failed in the bounded architecture gate: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md leaf lacks the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da rather than the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Supervisor inspection shows the prior Task 003 integration recovery completed as a no-op, so the child-reported queued delivery is not parent-integrated evidence. No navigation, Level-up/deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, or render-bound success is established.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_037` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; route Task 003 delivery 1dae428af618612efac92e695a449cf38557f95a through supervisor integration, then rerun the complete parent-side architecture gate before any publication or completion decision..
  Rationale: The current Epic worktree is clean at 0a6bd864. The bounded parent command `python -m pytest -q tests/workspace/test_c4_source.py tests/architecture/test_final_reconstruction_validation.py` completed with 17 passed and 3 failed: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md lacks the required literal Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature 4 reports current queued Task 003 delivery 1dae428af618612efac92e695a449cf38557f95a based on clean feature revision 4123e2644263a8ad0b6f8292cf8ebcc2a2a00128, but it is not parent-integrated. The latest live run failed closed during snapshot-status polling with HTTP 503 after the 10-second deadline and readiness timeout with no receipt paths, so navigation, pinned source, recovery/resume, warm navigation, and render-bound success remain unverified. No completion or publication claim is supportable.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, accepted Task 002 artifact, Task 003 acceptance criteria, delegated ownership, failed-closed verification, and design review/closeout requirements..

- `dec_038` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; preserve the parent-side three-failure gate and await supervisor integration of the current Task 003 delivery 1dae428af618612efac92e695a449cf38557f95a before rerunning or publishing..
  Rationale: The clean Epic checkout reproduces 17 passed and 3 failed: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md lacks the required literal Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da rather than the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Feature 4 supervision reports Task 003 awaiting_merge with current queued delivery 1dae428af618612efac92e695a449cf38557f95a based on clean Feature revision 4123e2644263a8ad0b6f8292cf8ebcc2a2a00128, but it is not parent-integrated. Its latest supported live run failed closed during snapshot-status polling with HTTP 503 after the handler deadline and readiness timeout with no receipt paths; context-to-Code, Level up, deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, and render-bound success remain unverified. No publication or completion claim is supportable.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, accepted Task 002 artifact, Task 003 acceptance criteria, delegated ownership, failed-closed verification, and design review/closeout requirements..

- `dec_039` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; route the current Task 003 delivery 1dae428af618612efac92e695a449cf38557f95a through supervisor integration, then rerun the complete parent-side architecture gate before publication or completion..
  Rationale: Feature 4 reports a clean current queued delivery based on Feature revision 4123e2644263a8ad0b6f8292cf8ebcc2a2a00128, but authoritative supervision shows no parent-integrated delivery. The parent checkout remains gated by the known three failures: 4 of 25 exported views, missing Evidence: coverage in an included cascade/DESIGN.md, and review-units.json hash mismatch. The latest supported live run failed closed at snapshot-status polling with HTTP 503 after the 10-second deadline and readiness timeout with no receipt paths; therefore navigation, Level-up/deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, and render-bound success remain unverified.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, accepted Task 002 artifact, Task 003 acceptance criteria, delegated ownership, failed-closed verification, and design review/closeout requirements..

- `dec_040` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; do not sign off or publish until a supported current Feature 4 delivery is supervisor-integrated and the complete Epic-side gate passes..
  Rationale: The fresh clean Epic checkout remains pre-integration and the bounded architecture suite reports 36 passed and 4 failed: pinned renderer error, exported views 4/25, missing Evidence heading in an included design, and review-units.json SHA mismatch. Feature-side reports and queued task deliveries cannot substitute for parent-integrated evidence. The direct-child supervision record also shows the task integration recovery ended as a no-op.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact-lineage acceptance sequencing, and design verification/closeout requirements..

- `dec_041` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; do not integrate stale Task 003 deliveries or rerun the parent gate until the original Task 003 execution path produces a current valid delivery..
  Rationale: Authoritative supervision of feat_052_004 reports task_052_004_003 recovery completed as a no-op after the integration-branch update incident, with no current accepted delivery. The latest supported live run remains failed-closed: context discovery returned 200 in 8.304s, snapshot submission returned 202, snapshot-status polling exceeded the 10-second handler deadline and returned 503, readiness timed out after 210 seconds, and receipt paths were empty. Therefore context-to-Code navigation, Level-up/deep-link restoration, pinned-source opening, stale-link handling, normal/failure-resume recovery, warm-navigation reuse, render-bound checks, publication, and completion remain unverified. The Epic checkout is clean at cc71a199d44bcec1abc7fa3cf55d9f90aed7fead; no Epic-owned implementation files changed.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact-lineage acceptance sequencing, delegated Feature 4/Task 003 ownership, failed-closed verification, and the design verification/closeout requirements..

- `dec_042` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; do not integrate stale Task 003 deliveries or publish until the original Task 003 execution path produces a current valid delivery and the complete parent-side gate passes..
  Rationale: The authoritative direct-child supervision inspection shows Feature 4 active and Task 003 recovery completed as a no-op, with no accepted current delivery. On clean Epic HEAD 28bf470dc0443c91c5298fd1f8788537993368ef, the bounded parent gate completed with 17 passed and 3 failed: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md leaf lacks the required Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. The latest supported Task 003 live run remains failed-closed at snapshot-status HTTP 503/readiness timeout with no receipt paths, so context-to-Code navigation, Level-up/deep-link restoration, pinned source, stale-link handling, normal/failure-resume recovery, warm-navigation reuse, and render-bound success remain unverified.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and the design verification/closeout requirements..

- `dec_043` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; do not integrate stale Task 003 deliveries or rerun the parent gate until the original Task 003 execution path produces a current valid responsive delivery..
  Rationale: Authoritative supervision of Feature 4 still reports Task 003 as delivery_invalidated_revalidation_pending with an unsafe, non-retryable incident, no mutation, and no safe recovery action. The latest supported run reached context discovery in 8.304 seconds and snapshot submission with 202, then snapshot-status polling exceeded the 10-second handler deadline and returned 503; readiness timed out after 210 seconds with no receipt paths. The Epic-side gate also remains failed on renderer/export, Evidence coverage, and review-units SHA. Navigation, source, recovery/resume, warm-navigation, render-bound, publication, and completion evidence are therefore unverified.
  Honors: REQ-MODEL-004, the exact pinned architecture lineage and diagram-impact inventory, delegated Feature 4/Task 003 ownership, failed-closed verification, and design review/closeout requirements..

- `dec_044` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; accept no stale Task 003 delivery and require a current supervisor-integrated delivery followed by a fresh complete parent gate..
  Rationale: The bounded parent validation on the clean Epic checkout produced 3 passed and 3 failed tests. The pinned export contains only 4 views while the contract requires additional views, an included cascade/DESIGN.md lacks the required Evidence: heading, and architecture/review-units.json does not match the pinned report hash (actual b4f85efb… versus expected 92644ea8…). Authoritative Feature 4 reporting still preserves the failed-closed Task 003 live run at snapshot-status HTTP 503 and readiness timeout with no receipt paths, and supervision has not produced a valid current integrated delivery. Therefore navigation, source, recovery/resume, warm-navigation, render-bound, publication, and completion claims remain unsupported.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage contract, delegated ownership, and the design verification/closeout requirements..

- `dec_045` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; accept no stale Task 003 delivery and require a current delivery from the original execution path, supervisor integration, and a fresh complete parent-side gate before sign-off or publication..
  Rationale: Authoritative supervision of feat_052_004 shows the prior integration-branch recovery completed as a no-op and does not provide a current accepted Task 003 delivery. The clean Epic checkout is ae79ead63a579acc3d0af9560b5657b3938e68d2; the pinned architecture evidence remains incomplete, including only 4 of 25 exported views, missing Evidence coverage in an included design, and review-units.json SHA b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da versus pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. The latest supported live run also failed closed at snapshot-status HTTP 503/readiness timeout with no receipt paths, so navigation, source, recovery/resume, warm-navigation, render-bound, publication, and completion claims remain unverified.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_046` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; accept the supervisor-merged Task 003 closeout as Feature evidence only, require supervisor integration into the Epic checkout, then rerun the complete parent-side architecture gate before sign-off or publication..
  Rationale: Feature 4 reports Task 003 merged at a6d4326b43d70ade1bdafbf003f57a7db9a61e60 with scoped artifact/source checks passing, but the exact-artifact live rerun failed closed: GET /api/architecture/contexts took 11.060 seconds, exceeded the 10-second handler deadline, returned HTTP 503, readiness timed out after 210 seconds, and produced zero paths. Context-to-Code navigation, Level up, deep-link restoration, pinned-source opening, stale-link handling, recovery/resume, warm-navigation, and render-bound success remain unverified. The Epic checkout is still clean and has not integrated the Feature delivery; parent-side export/hash/design Evidence gaps therefore remain open. No publication or completion claim is supported.
  Honors: REQ-MODEL-004, the exact pinned architecture lineage and diagram-impact inventory, delegated Feature 4/Task 003 ownership, failed-closed verification, and design review/closeout requirements..

- `dec_047` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supervisor integration of the merged Feature 4 / Task 003 lineage, then rerun the complete parent-side architecture gate before sign-off or publication..
  Rationale: On clean Epic HEAD 83d6f2b, the bounded parent gate completed with 17 passed and 3 failed: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md owner lacks the literal Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Authoritative supervision reports the prior Task 003 integration recovery completed as a no-op, so the merged closeout is not parent-integrated evidence. The live Task 003 journey remains failed-closed at context discovery with HTTP 503/readiness timeout and zero paths; no navigation, source, recovery, warm-navigation, or render-bound success is inferred.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and the design verification/closeout requirements..

- `dec_048` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supported supervisor integration of the merged Feature 4 / Task 003 lineage, then rerun the complete parent-side architecture gate before sign-off or publication..
  Rationale: Authoritative supervision confirms the prior integration recovery completed as a no-op and provides no parent-integrated delivery. Feature 4's merged Task 003 closeout remains Feature evidence only: the exact-artifact live rerun failed closed at context discovery with HTTP 503 after 11.060 seconds, readiness timed out after 210 seconds, and zero paths completed. The parent export/view, design Evidence, and review-units hash gaps also remain unresolved. Therefore context-to-Code navigation, Level-up/deep-link restoration, pinned-source, stale-link, recovery/resume, warm-navigation, render-bound, publication, and completion claims remain unsupported.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and design review/closeout requirements..

- `dec_049` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supported supervisor integration of Task 003 merged lineage a6d4326b43d70ade1bdafbf003f57a7db9a61e60, reconcile the Feature lifecycle mismatch, then rerun the complete parent-side architecture gate before sign-off or publication..
  Rationale: The clean Epic checkout at 41834f82 reproduced 37 passing and 3 failing checks: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md lacks the literal Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da instead of the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Authoritative Feature evidence reports Task 003 merged, but its exact-artifact live rerun failed closed at context discovery with HTTP 503 after 11.060 seconds, readiness timed out after 210 seconds, and zero paths completed. Supervision shows the Feature recovery action completed as a no-op, while the Feature document body is active and derived metadata reports completed; this requires supported lifecycle reconciliation. No navigation, Level-up/deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, render-bound, publication, or completion claim is supported.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_050` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; require supported supervisor integration of Task 003 merged lineage a6d4326b43d70ade1bdafbf003f57a7db9a61e60, reconcile the Feature lifecycle metadata mismatch, then rerun the complete parent-side architecture gate before sign-off or publication..
  Rationale: Feature 4's authoritative closeout reports the exact-artifact live rerun failed closed because GET /api/architecture/contexts took 11.060 seconds, exceeded the 10-second handler deadline, and returned HTTP 503; readiness timed out after 210 seconds with zero paths. Context-to-Code, Level-up/deep-link restoration, pinned-source, stale-link, recovery/resume, warm-navigation, and render-bound evidence remain unverified. The Epic-side gate also remains unresolved: only 4 of 25 required views are exported, an included cascade/DESIGN.md lacks the required literal Evidence: heading, and architecture/review-units.json does not match the pinned hash. Child closeout evidence is not parent-integrated evidence, so publication and completion remain withheld.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_051` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; do not sign off or publish until a current supported Task 003 delivery is parent-integrated and the complete parent-side architecture gate passes..
  Rationale: On clean Epic HEAD 4bf0785c, the bounded parent gate reproduced 17 passed and 3 failed: the captured export contains 4 of 25 contract views, an included cascade/DESIGN.md lacks the literal Evidence: heading, and architecture/review-units.json hashes to b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da rather than the pinned 92644ea8e65e2c7741b10d35d77792df918cb6b01ecc4031a7b1f9525968c805. Authoritative supervision reports Feature 4 recovery completed as a no-op, so no new parent-integrated Task 003 evidence exists. The latest exact-artifact live run remains failed-closed at context discovery with HTTP 503 after 11.060 seconds, readiness timeout, and zero paths; navigation, pinned source, recovery/resume, warm-navigation, and render-bound success remain unverified.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, exact pinned architecture lineage, delegated Feature 4 and Task 003 ownership, failed-closed verification, and design verification/closeout requirements..

- `dec_052` · 2026-12-01 · Epic Manager · **Decision log**
  Chose Keep epic_052 active and publication-blocked; accept the integrated Feature 4 artifact gate as bounded-green, but withhold publication and completion until the required live architecture journey is responsive and its context-to-Code, Level-up, deep-link, pinned-source, stale-link, recovery/resume, warm-navigation, and render-bound evidence is concretely verified..
  Rationale: The integrated Epic checkout is clean at HEAD ea995b4c and the exact bounded parent command `python -m pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py tests/workspace/test_c4_review.py tests/architecture/test_final_reconstruction_validation.py` passes 41 tests in 70.87 seconds. However, the authoritative Task 003 closeout reports the exact-artifact live rerun failed closed: GET /api/architecture/contexts took 11.060 seconds, exceeded the 10-second handler deadline, returned HTTP 503, readiness timed out after 210 seconds, and produced zero paths. Therefore the live journey acceptance criteria remain unmet despite the bounded artifact gate passing. No publication or completion claim is supported.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage acceptance criteria, failed-closed verification, delegated ownership, and the design review/closeout contract..

- `dec_053` · 2026-12-01 · Epic Architect · **Decision log**
  Chose Keep epic_052 active and publication-blocked; accept the integrated Feature 4 bounded architecture gate as independently revalidated, but withhold sign-off and publication until the exact-artifact live journey completes..
  Rationale: The clean Epic checkout at HEAD ea995b4c independently passes the exact bounded command `python -m pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py tests/workspace/test_c4_review.py tests/architecture/test_final_reconstruction_validation.py` with 41 passed in 64.82 seconds. The integrated Task 003 closeout remains failed-closed: exact-artifact context discovery took 11.060 seconds, exceeded the 10-second handler deadline, returned HTTP 503, and readiness timed out after 210 seconds with zero paths. Therefore context-to-Code navigation, Level up, deep-link restoration, pinned-source opening, and the dependent recovery/resume, warm-navigation, and render-bound journey evidence are not observed. The bounded reduced-fixture browser mechanism is explicitly non-substitutive. No architecture model or DESIGN.md change is warranted because the integrated diff changes no boundary, component ownership, source symbol, persistence contract, or isolation boundary.
  Honors: REQ-MODEL-004, the Epic diagram-impact inventory, Feature 4 exact-lineage acceptance criteria, delegated ownership, failed-closed verification, and the design review/closeout contract..
## Current execution status

- Feature 4 is completed in the board projection and its merged lineage is present in the Epic checkout at HEAD `ea995b4c`.
- The exact bounded parent architecture command `python -m pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py tests/workspace/test_c4_review.py tests/architecture/test_final_reconstruction_validation.py` passes 41 tests in 70.87 seconds.
- The integrated Task 003 closeout remains failed-closed for the live journey: exact-artifact context discovery took 11.060 seconds, exceeded the 10-second handler deadline, returned HTTP 503, readiness timed out after 210 seconds, and produced zero paths.
- Context→container→component→Code navigation, Level up, deep-link restoration, pinned-source opening, stale-link rejection, normal/failure-resume, warm-navigation reuse, and render-bound success remain unverified.
- Publication and Epic completion remain withheld; do not infer live acceptance from the bounded artifact suite.

## Amendment log

_(none)_
