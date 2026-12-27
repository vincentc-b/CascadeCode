---
id: feat_055_003
title: Expose truthful upgrade state and prove end-to-end process convergence
tier: feature
status: completed
parent: epic_055
children:
- task_055_003_001
- task_055_003_002
- task_055_003_003
- task_055_003_004
depends_on:
- feat_055_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 6bcbbb27b2e4160f214d16ffd6ef583aa68d1557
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
approved_at: '2026-11-29T07:14:44.425992+00:00'
---
# Expose truthful upgrade state and prove end-to-end process convergence

## Parent Epic

epic_055

## Scope

## Intent

Give operators an accurate bounded view of upgrades and prove the complete lifecycle through actual supported process interfaces.

## Scope and acceptance

- Extend existing health, degraded responder and War Room supervisor banner with current/candidate launcher and worker identities, compatibility, PID/start, capability generation, drain/activation stage, expected outage, remaining budget and next safe action. Distinguish readiness from independently verified completion and ordinary unverified local startup.
- All GET/projection/UI reads are bounded and nonmutating. No installation, Git/forge/provider mutation, repair, authority creation, secret/raw receipt output or unbounded stderr. Explicitly test stale and unknown stage/schema presentation.
- Document supported prepare/upgrade/recovery operator commands and exact authority prerequisites in README.md; deeper current architecture stays in owning DESIGN.md.
- Complete the Epic acceptance matrix using real launcher/worker processes, isolated Git repositories and actual public startup/upgrade interfaces. Reuse preceding feature integration tests and existing subprocess helpers rather than duplicate mock-heavy suites.
- Demonstrate old-launcher/new-worker mismatch reproduction, compatible worker-only reload, protocol-changing pair replacement, ordinary local startup, editable and externally prepared package candidates, graceful drain and independently verified exact runtime.
- Interrupt/replay every stage; submit same/conflicting concurrent requests; test dirty source, failed import/readiness, unknown/oversized protocol, stale/invalid/mixed-root/old-generation authority, missing rollback authority and same-port exclusion. Observe actual process termination and bounded unchanged-evidence retries.
- Seed Task delivery/checkpoint, review/action claim and incident state; compare durable ownership/cursors after success and failure. Verify split target/tracking roles, no lost/duplicated ownership, no unintended product changes and health/board convergence.

## Design and architecture Task criteria

Own cascade/war_room/DESIGN.md projection/UI behavior and README operation; reconcile workspace/Watchdog and root/package interfaces against the final integrated diff. Review cascade-context/cascade-containers/cascade-war-room-components; update integrated cascade-war-room-http-code/cascade-dashboard-code for actual HTTP/projection/banner symbols with correct declaration kind and cascade.parent/sourcePath/sourceSymbol. Confirm lifecycle code views delivered by predecessors remain connected. Synchronize native model and contract; do not substitute prose for integrated Code views or modify accepted snapshots.

Task acceptance requires source-contract validation, pinned local render, actual context → container → component → Code traversal, Level up, deep-link restoration and representative pinned-source opening. Test renamed/deleted symbols and component ownership for stale links. Trace normal/failure/isolation behavior against source. Verify warm navigation reuses artifacts and rendering stays batched/bounded; record measurements, not universal latency claims.

Closeout lists each affected view/design, exact implementation diff and verification, justified unchanged levels and any material gap. Designs state current behavior without delivery history. Missing implementation/architecture evidence blocks completion.

## Constraints

No live deployment, package installation, credential change, rollback of unreviewed code or new supervisor/ledger. Consume canonical lifecycle evidence from feat_055_002. New test software requires a revised dependency declaration and separate current human installation authority if absent.

## Data structures

The existing `SupervisorStatus` remains an expendable status snapshot; the versioned `TransitionRecord` remains the serialized upgrade authority. `TransitionProjection` supplies bounded request identity, current/candidate digests, stage, compatibility, remaining starts, outage state and safe next step without receipts, authority references, recipe paths or writer fences. The operator projection joins this with live launcher/worker process identity, observed capability generation and verification/admission state. Unknown or stale process/journal evidence is displayed as unknown or unavailable, never as successful completion. Any new field has a finite string/collection bound and one documented owner.

## Operator projection v1 contract

Task 1 defines one allowlisted `operator_upgrade` object for serving and degraded health JSON. It contains `version: 1`, `state: available|unavailable`, a typed `reason`, UTC `observed_at`, journal `sequence`, request ID, stage, compatibility decision, remaining activation starts, expected outage (`none|bounded_service_interruption|unknown`), safe next step, and separate `current`/`candidate` launcher and worker slots. Each slot carries only exact source or candidate digest, PID, boot ID, process-start identity, exec challenge/generation, protocol or capability generation, and `transport_ready`, `host_observed`, `deployment_verified`, `work_admitted` booleans when independently supported. Candidate slots stay absent until observed; a prepared digest is not a running process. The journal's retained working-recipe digest is an identifier, not live proof.

The join is the exact tuple of journal request ID, candidate digest, sequence/writer generation, launcher incarnation and exec challenge, host boot ID, launcher and worker PID/start, and protocol/capability generation in a fresh producer observation. A new observation must bind the same tuple before a verified or admitted claim is shown. Same-PID `execve` changes its exec challenge; stale status, a previous verified receipt or a mixed-generation partial read cannot complete the tuple. The launcher/worker transition and admission owners publish fresh generation-bound observations through the existing status/gate path after their process checks and periodically while serving (target every 3 seconds). Health reads consume that bounded snapshot; they neither start the independent observer nor hash a package/import tree. Task 1 must confirm the actual producer hook and use an explicit unavailable reason if no safely reusable hook exists.

Input and output budgets: journal <=64 KiB (existing `MAX_JOURNAL_BYTES`), supervisor status <=64 KiB, JSON nesting <=8, request ID <=128 ASCII bytes, digest exactly 64 lowercase hex characters, generation/boot/start/challenge fields <=128 ASCII bytes, diagnostic/next-step display <=256 UTF-8 bytes, at most 8 display diagnostics, and entire health JSON <=16 KiB. Reject malformed or oversized identity and schema fields rather than truncating them into valid-looking identities. Clip only display diagnostics. Bound encoding before the response is sent; overflow yields a constant-size unavailable payload. The projection read budget is 100 ms for local files/locks and never waits for process observation; an observation older than 10 seconds, or a receipt past its own expiry, is stale. File errors, missing journal/status, malformed/unsupported schema or stage, invalid checksum, partial tuple, and changed generation map to `state: unavailable` with a stable reason and safe inspect/resume prerequisite, never a saved completed/verified flag. An ordinary local start can be transport-ready, host-observed and work-admitted while deployment-verified remains false.

`GET /api/health` remains HTTP 200 when the current worker serves, including an unavailable upgrade subprojection; the launcher degraded responder returns HTTP 503 with the same bounded schema. The outer payload is allowlisted too: no wholesale `SupervisorStatus` copy, raw receipts, writer fence, authority/key/recipe path, stderr, environment or arbitrary recovery row. A missing transition may mean `state: unavailable, reason: no_transition`; it never implies an upgrade completed. Board GET remains readable during closed admission and has no upgrade control side effect.

Browser health polling keeps a 10-second request deadline and 3-second visible-tab cadence. Each request carries a local monotonically increasing poll token; only the newest response may replace the banner. A failed poll immediately shows an unavailable banner, and local success expires after 10 seconds even if no later poll finishes. Hiding a tab invalidates displayed freshness; showing it triggers an immediate health poll and shows unavailable until it returns. Render only allowlisted text nodes. Board inspection can continue while upgrade admission is closed.

## API contracts

`GET /api/health` and the launcher's degraded responder share one bounded, read-only presentation contract. The War Room banner consumes only safe fields from that response and escapes data through text nodes. Status distinguishes transport readiness, host observation, deployment verification and work admission; a ready HTTP listener alone cannot imply verified completion. Invalid or unsupported stage/schema has a typed unavailable display and a safe next action. GET, projection and UI refresh never invoke transition control, install, Git, forge, provider, repair or authority creation. The operator CLI remains `cascade upgrade prepare|activate|resume|recover` with exact externally supplied candidate and authority prerequisites.

## Logic flow

```mermaid
flowchart TD
  Journal[Bounded transition journal] --> Project[Sanitize and join live process evidence]
  Status[Supervisor status and readiness] --> Project
  Project --> Health[GET health or degraded JSON]
  Health --> Banner[War Room text-only banner]
  Project --> Unknown{Stage, schema or identity stale?}
  Unknown -->|yes| Unavailable[Unavailable state and safe prerequisite]
  Unknown -->|no| Distinct[Ready, observed, verified and admitted remain distinct]
  CLI[Public prepare, activate, resume, recover] --> Lifecycle[Existing serialized transition owner]
  Lifecycle --> Journal
```

## Task breakdown
- task_055_003_004
- task_055_003_003
- task_055_003_002
- task_055_003_001

The four listed Tasks are already minted in dependency order. Their acceptance criteria include the shared projection contract and scenario matrix above; Task owners should copy the exact applicable limits and evidence rows into their Task closeout.

1. **Bounded operator projection and presentation.** Join canonical transition, process and readiness evidence into `GET /api/health` and degraded responses; show the same safe state in the War Room banner. Handle unknown/stale schema and stage, clipped diagnostics, no secrets, and read-only behavior. Update README commands and authority prerequisites. Own War Room design and actual HTTP/dashboard Code nodes and contracts; test normal and degraded reads.
2. **Real-process successful transition journey.** Reuse the subprocess harness and preceding feature tests to exercise ordinary local startup, old-launcher/new-worker incompatibility, compatible worker reload, editable and externally prepared package candidates, full-pair replacement, graceful drain, same-port exclusion and independent exact process verification through public interfaces.
3. **Real-process refusal, interruption and replay.** Extend the same harness for interruption at preparation, drain, activation and readiness; same/conflicting concurrent requests; dirty source, import/readiness/protocol/authority/rollback refusals; fixed restart budget and unchanged-evidence retries. Assert real child termination, process generations and read-only health throughout.
4. **Durable ownership and final architecture acceptance.** Seed Task checkpoint/delivery, review/action claims and incident records across successful and failed upgrades, including split target/tracking roots. Compare cursors, claims, reservations, Git trees, board and health before/after; prove no duplicate/lost ownership. Reconcile root/package/workspace/Watchdog/War Room interfaces and all affected C4 levels against final diff, run pinned render and UI navigation, and record exact evidence and gaps.

## Diagram impact and planning review

| Level and view | Owner and source anchors | Required update and verification |
|---|---|---|
| Context `cascade-context` and landscape | Root `DESIGN.md`, `cascade/DESIGN.md`; operator, external installation authority | Review final diff; retain only if actors and authority boundaries are unchanged. Verify context navigation. |
| Containers `cascade-containers` | Root/package/workspace designs; `up`, `run_launcher_loop`, `run_worker` | Review launcher/worker, listener and repository boundaries. Update only if communication or persistence boundaries change; do not imply process isolation. |
| Components `cascade-war-room-components`, `cascade-supervisor-components` | `cascade/war_room/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`; health route, transition projection, independent observer | Update War Room producer/consumer links for the actual projection and review supervisor/Watchdog interfaces against the final diff. |
| Code `cascade-war-room-http-code`, `cascade-dashboard-code` | `health_routes.handle_get_health`, `supervisor_readiness.supervisor_health_http_payload`, `static/war_room.js` banner functions | Task 1 adds or updates real source symbols and declaration kinds with `cascade.codeComponent`, `cascade.parent`, `cascade.sourcePath`, `cascade.sourceSymbol`; synchronize model and source contract. |
| Code `cascade-workspace-commands-code`, `cascade-watchdog-code`, `cascade-workspace-code` | `supervisor_transition.transition_projection`, launcher/worker/observer, Watchdog postcheck and queue owners | Tasks 2–4 inspect predecessor views and update only where this feature changes symbols or relationships; verify Explore/Level up and pinned source for representative nodes. |
| Behavior in owning designs | Health join, drain/activation, restart/replay, postcheck | Task 1 documents safe projection; Tasks 2–4 trace normal, failure, isolation and resume behavior against process evidence. |

Each affected Task validates the source contract and local pinned render, navigates context → container → component → Code with Explore, Level up, deep link and representative pinned-source opening, and checks renamed/deleted symbols and changed component ownership. Reuse warm artifacts and measure navigation/render cost without promising a universal latency. No accepted snapshot is edited.

Planning review inspected `cascade/war_room/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/DESIGN.md`, root `DESIGN.md`, the current source/model/views, README and subprocess harness. The current designs accurately describe existing interfaces; no proposed state is inserted into them before implementation. The current War Room Code view lacks the new health/banner anchors, so Task 1 owns its update. Existing lifecycle Code nodes are present and need final source/link verification. The design review must be repeated against the implemented diff at closeout.

## Scenario-to-evidence matrix and Task assignment

Retained predecessor code is pinned in this checkout at `3e1e521a05cdbc1bb1dcfc3eb7ea423b03c46fd2`; producer commits include `9c489101` (journal), `cacf9fc5` (observer/authority), `2fd3f125` (worker activation), `8cd46419` (full pair), and `7bde1872` (lifecycle matrix). The named tests are prior coverage to inspect/re-run, not evidence that this feature's new integration has passed. Each row needs a new bounded public-interface check in an isolated repository with finite timeout, real process stop/readiness, and owned cleanup; fake provider/forge transport may be used. A CLI `accepted` result or journal terminal field is never independent pair proof.

| Epic scenario / owner | Retained predecessor evidence | Missing integrated check |
|---|---|---|
| Local start, legacy mismatch, explicit full restart; Task 2 | `test_upgrade_candidate.py::test_prepare_source_candidate_in_separate_process_and_recheck`; `test_full_pair_activation.py::test_real_full_pair_exec_adopts_same_listener_and_admits_verified_worker` | Start old launcher/new worker, observe protocol refusal, use documented full restart prerequisite, compare separate live launcher/worker generations and unverified local-start claim. |
| Compatible reload, editable source, drain and same-port/flock; Task 2 | `test_worker_activation.py::test_real_worker_only_activation_requires_fresh_proof_on_retained_listener`; `test_real_uncooperative_process_group_is_escalated_and_reaped` | Run public prepare/activate, observe old child exit and new admission, stable listener/lock, no second owner, exact host observations and truthful health/board during outage. |
| Coordinated protocol change and package candidate; Task 2 | `test_full_pair_activation.py::test_real_full_pair_exec_adopts_same_listener_and_admits_verified_worker`; `test_upgrade_candidate.py::test_external_package_receipt_binds_existing_bytes_and_target` | Prove public full-pair command, independent fresh postcheck and package success using a named externally prepared environment plus current signed authority. Existing package tests synthesize/copied bytes and do not satisfy the package success row. |
| Interruption at prepared, draining, drained, activating, ready, verified; Task 3 | `test_supervisor_transition.py::test_resume_adopts_fresh_fence_invalidates_observation_and_keeps_budget`, `test_real_process_crash_preserves_charge_for_explicit_resume` | Kill real process at every persisted stage; public resume rechecks evidence, terminates orphan child, preserves charges across restart, and never admits from a stale verified receipt. |
| Duplicate/conflicting requests, same-port and observer loss; Task 3 | `test_supervisor_transition.py::test_real_process_requests_serialize_same_and_conflicting_ids`; `test_full_pair_activation.py::test_boot_pinned_observer_refuses_before_real_worker_drain` | Race public requests against running process/lock; remove or change pinned observer, change same-PID exec challenge, kill a verified process; assert typed refusal and no second admission. |
| Dirty/moved source, failed import/readiness, unknown/oversized protocol, invalid/mixed-root/old-generation authority, missing recovery permission; Task 3 | `test_upgrade_observer.py::test_observer_rejects_pid_only_old_exec_and_mixed_roots`; `test_transition_control.py::test_running_launcher_requires_retained_authority_for_explicit_recovery` | Drive each fault through public commands with bounded stderr/response and exact safe prerequisite; retries with unchanged evidence stop at the persisted three-start limit across launcher restart. |
| Durable delivery, queue cursor/checkpoint, review/action claim, incident, split roots; Task 4 | Existing Workspace/Watchdog owner and postcheck tests are retained gates | Seed real records, compare durable identities, cursors, claims and reservations before/after success, refusal and replay; compare product Git trees, health/board and independent pair facts. Watchdog incident and product postchecks remain separate gates. |

Task 1 owns `cascade-war-room-http-code`/`cascade-dashboard-code`, `cascade/war_room/DESIGN.md`, the projection/read-side tests and README. Tasks 2 and 3 own the corresponding real-process matrix rows and reconcile changed Workspace/Watchdog symbols. Task 4 owns final root/package/workspace/watchdog/War Room review and the scenario-to-result ledger. At closeout, map each matrix row to exact command, result, source revision and retained predecessor test; record every reviewed design and view key, source-contract/render/browser evidence and remaining gaps. No baseline test pass is inherited as new behavior.

Prepared package prerequisite: this checkout names no pre-existing package environment, artifact, current external signed package receipt/key or exact activation/recovery target suitable for a public successful activation. `tests/workspace/test_upgrade_candidate.py` and `test_worker_activation.py` create copied source trees and synthetic package artifacts under test temporary directories. Those are parser/refusal fixtures, not externally prepared acceptance material. Dependency readiness and installed distribution RECORD metadata do not authorize preparation, copying, extraction or installation. The epic owner must supply or identify the exact already prepared environment and external authority evidence, or use the epic amendment process for a contract change. Keep the success row open until that prerequisite and a real public-interface check exist.

## Risks & upward questions

The feature depends on predecessor transition interfaces remaining available in the integrated branch. Missing exact package authority or rollback permission is a refusal case, not a test installation. Browser navigation and pinned rendering are acceptance evidence still to be gathered after implementation.

## Decision log

- `dec_001` · 2026-11-29 · Feature Lead · **Operator projection ownership and acceptance slices**
  Chose Use the existing transition journal as lifecycle authority and expose only bounded receipt-free status joined with live process/readiness evidence. Split verification into one operator-read task and three real-process acceptance tasks..
  Rationale: The journal already serializes upgrade stages and has a sanitized projection; health and War Room can consume it without another state store. Separate journeys keep each process-level failure and durable-ownership assertion reviewable while reusing one subprocess harness.
  Honors: Feature scope, Epic one-owner and independent-verification gates, read-only GET contract, economical integration testing, and no new supervisor or ledger..

- `dec_002` · 2026-11-29 · Feature Lead · **Operator projection and freshness**
  Chose Use one version-1 allowlisted operator_upgrade projection, capped at 16 KiB, from bounded journal/status input and fresh generation-bound producer observations. Serving GET uses HTTP 200; degraded response uses HTTP 503. Missing, stale, mixed or malformed evidence is unavailable. Browser errors and hidden-tab resume invalidate prior success..
  Rationale: The existing status reader accepts unbounded JSON, the health projection copies the status wholesale, and the browser ignores failed polls. A bounded fresh join prevents saved completion, a reachable listener, or an old process receipt from appearing current without granting read paths transition authority.
  Honors: Epic read-only health and War Room contract, independent pair verification, finite observation budget, and Task 1 source/C4 ownership..

- `dec_003` · 2026-11-29 · Feature Lead · **Prepared package acceptance evidence**
  Chose Keep successful externally prepared package activation as an open acceptance row until an exact already prepared environment, artifact and current signed package authority with activation/recovery targets are identified and a public real-process check passes. Route missing material to the epic owner; do not turn copied-source or synthetic package fixtures into acceptance evidence..
  Rationale: The checkout contains package parser and activation fixtures that copy source bytes and synthesize an artifact, but no named external prepared environment or authority artifact. Dependency readiness grants no package preparation or installation authority.
  Honors: Approved epic package-success scope, separate installation authority, independent pair verification and explicit completeness gates..

## Closeout

Completed child work: `task_055_003_001` (Project bounded upgrade state in health, degraded response and War Room), `task_055_003_002` (Prove successful upgrade journeys with real launcher and worker processes), `task_055_003_003` (Prove upgrade refusal, interruption and bounded replay with real processes), `task_055_003_004` (Verify durable work ownership and final architecture after upgrade).
