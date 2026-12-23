# Isolated provider fixture repair

## Scope and baseline

Task 008, Feature decision dec_011, issues #360 and #362. Admitted source
revision `6a36b8f33f93946e6b28c6c1b7627300fb41076b`; accepted PR #359
merge `de7da6d13eaf8626f064c46c4b0dd915876e3c36` is an ancestor
(`git merge-base --is-ancestor` exited 0). Preserve prior K1, responsive,
architecture and independent evidence.

The first exact priority command (`python -m pytest -q tests/war_room/test_backlog_priority_api.py`)
returned **11 errors in 4.64s**. The first approval in every fixture raised
`ApprovalSelectionError: Agent configuration is missing` before the HTTP
server started. To capture the actual typed details without changing source,
the [observation-only pytest plugin](baseline_refusal_probe.py) called the
original `_activate_epic` and logged its returned refusal on the exact
nodes; the setup hook captured the approval exception's `to_dict()`.
The combined baseline priority and four browser-node run returned
**15 errors in 4.03s**. The [structured results](baseline-refusals.json)
include the complete first priority refusal, the other ten priority
results with role-level evidence, and the complete activation
preflight/selection for each browser node. The evidence contains synthetic
document identities, non-secret provider/model resolution, and freshness
metadata. It excludes host credential data and provider diagnostic logs.

| Node(s) | Actual action and refusal | Root cause |
|---|---|---|
| All eleven priority nodes | feature_approval, provider_preflight_blocked, missing_configuration in feature_lead, feature_architect, swe | No cascade.toml provider table or model selection. Default cursor had no concrete role model. The first approve_board_feature call failed before receipt writes. |
| test_branch_sync_lifecycle_browser_flow | epic_activation, provider_preflight_blocked, missing_configuration in all five roles | _active_stack used a cascade.toml containing only task_parallelism; project-default cursor had no model. The actual activate_epic returned ok=False. |
| test_branch_sync_browser_flow_busy_disabled | Same distinct activation result and five checks | Same shared _active_stack setup. No branch or busy-state assertion had run. |
| test_open_reviews_lifecycle_browser_flow | epic_activation, provider_preflight_blocked, missing_configuration in all five roles | Shared scenario wrote automation-only configuration. Actual activate_epic returned ok=False before the feature approvals or review server. |
| test_epic_close_review_controls_survive_refresh_navigation_and_restart | Same distinct activation result and five checks | Shared scenario had no provider/models before activation. No persisted close-review snapshot or restart assertion had run. |

Baseline replay command (the plugin directory can be the artifact directory
on a checkout of the baseline, or a copied scratch path) follows. Each
browser node is explicit.

```bash
python -m pytest -q -s -p baseline_refusal_probe \
  tests/war_room/test_backlog_priority_api.py \
  tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_lifecycle_browser_flow \
  tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_browser_flow_busy_disabled \
  tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow \
  tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart
```

## Fixture change and source review

- `tests/support.py` adds matching test-only codex/accepted-model defaults
  to the fresh fixture's existing configuration and uses
  `accepted_activation_selection` for immutable inventory and compatibility
  evidence. The Board serializer receives that same inventory via its
  imported alias. Automation and parallelism settings survive. No real
  provider boot, acquisition or credential mutation occurs. The two
  existing cancellation helper callers were exercised.
- `tests/war_room/test_backlog_priority_api.py` configures before real
  approval. After admission, the first test's full readiness comparison
  exposed a difference only in explanation.evaluated_at. The fixture
  freezes the serializer's local datetime at one timestamp. Its complete
  equality assertion, dispatchability, token, membership, atomicity and
  HTTP assertions remain.
- `tests/war_room/test_branch_sync_api.py` installs configuration/evidence
  before _active_stack activation and uses fixture-local boot/kickoff
  suppression. Both its API fixture and
  `tests/war_room/test_branch_sync_browser_flow.py` pass monkeypatch through
  that entry point. Real activation, approval, dispatch, Git and HTTP
  endpoints remain in use.
- `tests/lifecycle/scenario.py`, `conftest.py`, and `test_scenario_setup.py`
  pass fixture-local monkeypatch through the seed, preserve the automation
  config and quiet boot behavior, commit the Epic brief before activation,
  then seed the gate Feature in its live Epic checkout and its Task in
  its live Feature checkout. Follow-up planning occurs in the Epic
  owner after gate dispatch. Earlier attempts exposed actual
  MutationOwnerError from activation's child scrub, then SchemaError
  from a sibling's inherited stale plan, then hierarchy admission refusal
  from an inherited orphan Task. The resulting placement follows the
  current owner/branch model. The setup-only release helper explicitly
  checks that completed source alone cannot unblock dispatch, then models
  a terminal review disposition using the existing synthetic
  review registry writer. The real reconcile path releases the follow-up.
  It does not claim a successful merge or verified integration.
- `tests/test_approval_selection_gate.py` changes only two regression
  fixtures from non-Git to disposable Git repositories. Both standalone
  baseline regressions returned ApprovalSelectionError model_not_offered
  on repeated approval (2 failed in 2.31s). The initial approval receipt
  existed with matching approved_at and scope revision. Turning on
  automation switches read_doc to projected_doc_filesystem_root, whose
  git_root_for_path cannot identify a Git owner in the no-Git fixture.
  approval_evidence therefore becomes unknown and a repeated approval
  triggers the selection gate again. Git-backed fixtures retain the
  original refusal, saved approval, dispatch-pending and timestamp
  assertions. This adjustment exercises the supported automated owner
  path; there is no production authority or receipt change.

Source trace: approve_feature → _require_approval_selections →
evaluate_work_selection → _set_feature_approved → write_approval_evidence
writes the timestamp and scope-bound receipt. Failure before the first
write is typed and deterministic. Dispatch.activate_epic calls
_provider_preflight_refusal with current resolved selections and
inventory, then materializes the real checkout and event, and dispatch
calls use the same evidence. These legacy board fixtures use the
project-default selection route; they do not emulate a persisted accepted
selection. The dedicated
`tests/watchdog/test_accepted_selection_lifecycle.py` uses explicit
ActivationSelection and real persistence, checks descendant inheritance
and boot/restart reuse, and asserts drift refusal. _activate_epic's
accepted-selection path admits the selection before
_persist_activation_selection; resolve_accepted_backend checks fingerprint,
configuration and inventory identity on restart. The tests exercise real
receipt and event boundaries with provider execution disabled.

## Validation

Node v20.20.2. The exact requested after priority command and the
supervised clean-tree validation are recorded in the execution record.
The combined precommit command below ran **56 passed, 1 failed in
128.32s**. All fifteen required cases and all planned regression cases
passed; extra direct caller and its disposition follow. No skips or
xfails. A subsequent focused run of the eleven priority cases plus the
updated serial gate setup case returned **12 passed in 17.56s**.

```bash
python -m pytest -q \
  tests/war_room/test_backlog_priority_api.py \
  tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_lifecycle_browser_flow \
  tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_browser_flow_busy_disabled \
  tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow \
  tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart \
  tests/war_room/test_branch_sync_api.py \
  tests/lifecycle/test_scenario_setup.py \
  tests/test_approval_selection_gate.py \
  tests/watchdog/test_accepted_selection_lifecycle.py \
  tests/test_cancellation_cleanup.py \
  tests/test_cancellation_feedback.py \
  tests/lifecycle/test_approval_to_rollup_scenario.py
```

The final supervised gate uses the same command without the additional
full-rollup scenario, whose independent legacy fixture gap requires owner
disposition. The shared approval selection and cancellation regressions
are included.

### Additional direct caller gap

`tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario`
now passes setup, exact TaskDispatched and FeatureReadyToPlan counts,
live board GET, actual task merge, open review and pre-close blocking.
The test fails at its existing gate_rollup["features"] equality
(line 83), expected ['feat_090'] and actual []. Its synthetic forge closure
writes only closed=true. Actual feature_delivery_view evidence is
phase=merge_verification_pending, blocker=accepted_current_generation_missing,
evidence_status=legacy_unverified,
next_prerequisite=restore_review_evidence_or_record_terminal_disposition.
The current generation/target and completion gates require more than this
legacy flag. The scenario's later actual forge rollup and Epic completion
assertions remain unexecuted. This extra test extends beyond the scoped
provider fixture and named browser flows. No assertion, production gate
or forge acceptance evidence was altered to force passage. Routed to
Feature Lead via task message
`task_067_004_008:task_067_004_008-rollup-fixture-gap` (enqueued).
The owner must disposition the extra scenario's current acceptance and
integration fixture evidence. This is an explicitly outstanding regression
check, separate from the green scoped gate.

## Scoped UI evidence

Assigned adapter 1.0.0 with the supplied engineering, reviewer and design
playbooks, Codex gpt-6.2-sol medium. Operate mode applies to existing Board
branch sync and review controls for engineering operators inspecting
current state and choosing explicit actions. The scoped acceptance is
readable status and evidence, enabled/disabled state, refresh and restart
continuity, and real HTTP behavior. No visual refinement was requested.

The [visual context evidence](visual-context.json) records loaded skill and
input identities, the verified prior Epic-local archive/executable digests,
archive ENGINE_VERSION 0.1.51, skill 4.13.16 and engine 0.1.51+engine.
Applied archived main, Operate, critique/rubric and audit guidance; review
is single-context. Actual repository ProjectContext.colocated resolved
cascade/war_room/templates/war_room.html with PRODUCT.md and explicit
cascade/war_room/UI-DESIGN.md. Staged bytes matched; private HOME/XDG
directories and offline/no telemetry/no update flags used. Context
and lookup exited 0, RESOLVED_CONTEXT targetExists=true and explicit
paths agree, Cascade War Room marker and --panel #1a1d24 match.
Expected scratch-only design-md-dead-path diagnostic retained; original
architecture link resolves. Prior informational acquisition review limitation
remains. No upstream launcher, repair, install, native critique/audit verb
or visual-document application. Craft-floor and refinement are inapplicable.
The existing tests use actual JS modules on lightweight Node DOM objects
and live fixture HTTP/Git. They execute every existing phase including
behind, dirty/busy disabled, update success, conflict and retry actions,
empty/open/closed review refresh, pending/blocked Epic close, restart and
finish-close test handler. The finish-close handler and forge review
registry are synthetic by existing test design.

The additional [Chromium phase probe](browser_probe.py) observes the
same live fixture server before the original Node phase runs, without
replacing the original assertions. It navigates production HTML/CSS/JS,
restricts network to the loopback server and supplies fixture-local
provider status/inventory for incidental provider reads. No Board or
review response interception. It tests both 1440×900 and 390×900:
enabled and focused branch action while behind, disabled during dirty
index and busy; keyboard opening and Refresh with live 200 GETs for
empty/open/closed Open Reviews; pending review link, absence of Finish
close until blocked, blocker literal text, enabled Finish close,
reload and newly started server. Synthetic content and review links only.

**Actual Chromium result:** 4 passed in 58.10s (Chromium 156.0.8078.4).
All 18 observations had document width equal to viewport width and a
successful live Board GET; the Open Reviews observations also made
successful initial and explicit refresh GETs. [Observations and
screenshot hashes](browser.json) include all 18 states and ten retained
screenshots. Representative evidence includes
[branch behind desktop](screenshots/00-behind-1440.png),
[branch behind narrow](screenshots/01-behind-390.png),
[busy narrow](screenshots/05-disabled-390.png),
[open review narrow](screenshots/09-open-390.png),
[restarted Epic close pending narrow](screenshots/15-pending-390.png), and
[blocked Epic close desktop](screenshots/16-blocked_finish-1440.png).
The initial auxiliary probe raced the first Board read while the review
pane was already ready (2 passed, 1 failed at the probe-only Board-response
assertion). The probe now awaits the actual Board response; the final
four-node run above is green. Initial branch probes and separate review
retry also reproduced the respective states.

```bash
# From the admitted checkout, using an empty scratch evidence directory.
TASK008_BROWSER_OUT=/tmp/task008-browser-final \
PYTHONPATH="docs/feature_artifacts/feat_067_004/provider-fixture-repair:${PYTHONPATH:-}" \
python -m pytest -q -p browser_probe \
  tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_lifecycle_browser_flow \
  tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_browser_flow_busy_disabled \
  tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow \
  tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart
```

The exact after priority command `python -m pytest -q tests/war_room/test_backlog_priority_api.py`
returned **11 passed in 16.02s**.

Qualitative/technical review: branch status and disabled actions are
recognizable; the review card retains title, identity, direct review link
and current status; keyboard disclosure and Refresh work, and pending/
blocked close states present separate status and action text. Long
evidence wraps within the narrow review card. Advisory finding: long
context evidence in the desktop Epic blocked screenshot crosses the
local column boundary, despite no overall page-width overflow. Routed
to the Feature owner with the above message, since the repair owns test
fixtures rather than visual code. The live fixture lacks background
supervisor/recovery audit and brief cancellation services (the latter
returns 503); it exposes safe pending/unavailable indications. The
provider inventory is simulated. Node DOM tests do not measure focus or
layout; the Chromium probe measures the listed rendered interactions
only. Real forge/provider execution, full accessibility conformance,
physical touch, screen readers, other browsers and post-finish UI
rendering in Chromium remain outside this replay. The independently
assigned Task 010 must verify the integrated revision and disposition
remaining findings.

## Design and C4 closeout

Reviewed root `DESIGN.md` (visual context, workflow and C4 ownership),
`cascade/DESIGN.md` (Feature approval authority and lifecycle),
`cascade/feature/DESIGN.md` (DEC-FEATURE-APPROVAL-001 and current
readiness), `cascade/watchdog/DESIGN.md` (REQ-WATCHDOG-MODEL-001 and
dispatch ownership), `cascade/workspace/DESIGN.md`
(REQ-WORKSPACE-OWNER-001/002 and staging), `cascade/war_room/DESIGN.md`
(REQ-WARROOM-REFRESH-002, REQ-WARROOM-PRESENTATION-001 and review refresh)
and explicit UI-DESIGN.md. The owning design rules cover the fixture
changes; no delivery history belongs in the design prose. Reviewed
current model, views, workspace contract and source anchors against
the diff. `git diff --name-only -- cascade architecture DESIGN.md PRODUCT.md`
was empty and `git diff --check` passed.

| Level/view | Reconciliation |
|---|---|
| cascade-landscape / cascade-context | Same operator, Cascade, Git and provider responsibilities. Fixture inventory substitutes discovery evidence only within pytest, adding no actual external actor. |
| cascade-containers | Same supervisor, War Room HTTP and browser, Git worktree, event/receipt storage. Temporary repository configuration and mock evidence are test input; deployment, storage and isolation boundaries have no change. |
| cascade-supervisor-components / cascade-team-components | Approval, Watchdog and Feature responsibility and real dispatch entry points are exercised. Child specs now follow the existing canonical owner/activation scrub invariant. No component is introduced or moved. |
| cascade-war-room-components | Real Server/HTTP serialization and Dashboard consume the existing branch, review and readiness projections. Only the test fixture and local timestamp input change. |
| cascade-approval-code / cascade-watchdog-code / cascade-feature-code / cascade-teams-code | Valid representative current declarations approve_feature, _activate_epic, approval_evidence. Source paths, types and ownership are retained. Actual _require_approval_selections and _persist_activation_selection are traced above. No runtime declarations or library/tool wiring changed. |
| cascade-war-room-http-code / cascade-dashboard-code | Existing handle_get_open_reviews and refreshBoard, branch_sync_ui.js, open_reviews_pane.js, epic_close_review_ui.js and production host buildRow retain the same callers and authority. buildRow is a local renderer covered by the Dashboard view; no new code nodes are needed for the fixture. |
| cascade-workspace-code / cascade-architecture-browser-code | Canonical owner projection and Git-backed physical inventory are exercised by real dispatch and setup negatives. No new symbol or view, snapshot, stale-source rule, renderer, navigation path or render bound is introduced. |
| Supplementary behavior | Approval refusal before mutation, accepted receipt, activation/worktree ownership, restart preflight and review refresh remain the current flows. Source-only completion remains blocked until terminal disposition evidence. The extra legacy forge acceptance fixture gap is explicit above. No owning flow diagram changes are required. |

Ran `cascade.workspace.validate_c4_workspace` on the local
architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 model,
591 elements, 810 relationships, 25 views. Pinned-source declaration
checks used `_require_pinned_source_symbol` on current file bytes for
approve_feature, _activate_epic, approval_evidence, refreshBoard and
buildRow, all resolved. The first four have actual model source anchors;
buildRow's collaboration is covered by the existing Dashboard read path.
Source, designs, model and accepted artifacts are byte-identical to the
admitted revision. Existing pinned context→container→component→Code,
Level up, deep-link, stale-source and warm-reuse proof from Tasks 005/007
remains applicable. No new C4 navigation or render run was required for
the fixture-only diff; current integrated independent verification belongs
to Task 010. No accepted snapshot or publication receipt was rewritten.
