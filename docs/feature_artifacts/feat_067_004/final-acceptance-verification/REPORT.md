# Independent final integrated acceptance verification

## Candidate and disposition

Admitted clean Task revision `95236e124e31432a811e1f96415f06c92b9c5366`
contains integration merge 012
`9198bcbc185f441f26750df6b58ee8fca979e14b` (reviewed parent
`427d5d8f6fe31de6aa2220fd01b239978e386e0d`) and integration merge 011
`5e88a5cdafae7acda4e0c935a300477c02cc5744` (reviewed parent
`fae6c3370341ffb586483219a8ae64824be02635`). The Feature tip before Task
admission is `268c944dfd4c73fe5da459cdcdaf90d28ae01c60`.
The 012 implementation `960fd1795` and 011 implementation `96c15fcd3`
have matching changed blobs in this checkout.

All 27 original acceptance cases, both repaired exact nodes, and the current
Context wrap, lazy disclosure, K1 smoke and native Code journeys passed fresh
checks. The offline automated Epic promotion finding reported by 011 remains
open with the Feature Lead and Epic owner. Feature acceptance and issue
dispositions remain with those owners.

[Git and source provenance](evidence/provenance.json) binds 926 tracked
production, test, skill, design, model and guidance paths to Git object
identities and SHA256, verifies both merge ancestries and 83 historical
provenance rows, and confirms unchanged prior Feature artifact directories.
Relative to completed Task 010 merge `c9ea9cef79d63ba5d4a5ef34d90a8de37495ac28`,
the substantive diff is exactly these four paths.

- `tests/lifecycle/test_approval_to_rollup_scenario.py`
- `tests/watchdog/test_provider_dispatch_preflight.py`
- `tests/war_room/test_responsive_layout.py`
- `cascade/war_room/static/war_room.css`

All other changes are new repair work records and ordinary planning/lifecycle
records. The 001–009 completed records are intact; 010 moved to completed
with its normal lifecycle metadata. The existing Feature decisions dec_009
and dec_010, original Task 001–010 evidence, PR359 merge ancestry, prior
independent 005/007/010 reports, and historical immutable artifacts remain
inspectable. This Task changes only this verification directory.

## Original and additional lifecycle contracts

The [original assertion comparison](provenance.py) confirms all 37 original
rollup test-body assertions are present in order (40 current assertions),
with additional helper assertions for each Feature. Read the complete
011 diff and actual [delivery projection](../../../../cascade/review.py),
[rollup](../../../../cascade/boss/rollup.py),
[dispatch](../../../../cascade/watchdog/dispatch.py),
[approval](../../../../cascade/approvals.py), and
[completion reconciliation](../../../../cascade/completion_reconcile.py).
The disposable scenario uses a real detached Git merge, actual generation
writers, and synthetic forge observation at the review boundary. Epic
publication uses a disposable local bare remote and independent reviewer
checkout. Provider selection and compatibility are deterministic isolated
test inputs.

The [fresh exact two-node run](evidence/exact.log) passed in 78.33s. The
[observer](lifecycle_observer.py) forwards original calls and records their
actual return values and persisted reads. No test or production function
outcome is substituted. [Rollup evidence](evidence/lifecycle/rollup.json)
shows for each Feature:

- Closed-only generation zero refuses with accepted_current_generation_missing.
- Delayed generation 1 and mismatched generation 2 identity both refuse
  acceptance, preserving the current record; no completion or gated dispatch.
- Actual current generation 2 acceptance succeeds, yet canonical rollup still
  refuses intended_target_not_verified until target ancestry is observed.
- The accepted merge and source are ancestors of both the intended Epic
  branch and main. Feature 090 accepted merge
  `41e8a111a586eb9542a12d350249286c8b524df0`, Feature 091
  `a400284f081a01efa8ae18703091bfd22985e807`. Actual Epic merged closure
  `86ede512fcb95b7b0d465da75c0d1409f39aaade` is the observed main head.
- Both FeatureCompleted events, both FeatureReadyToPlan events, both
  TaskDispatched events, one EpicCompleted event and the verified completed
  Epic receipt agree with the original dependency release, terminal rollup
  and restart assertions. No duplicate completion/dispatch or ready-to-close
  prompt occurred.

[Dispatch evidence](evidence/lifecycle/dispatch.json) records human and Boss
Feature stale-scope refusals as not_approved, with no preflight. After renewed
approval, withdrawn offered-model inventory produces provider_preflight_blocked
and model_not_offered for both actors. The role order, provider, selected
model and matching fingerprints are checked; no lifecycle event, checkpoint
or worktree is created by the refusals. Restoring offered inventory permits
Feature dispatch. The human/Boss Task branches then refuse the unavailable
SWE model with matching fingerprints and no Task side effects. Task dispatch
has its own readiness/preflight path and does not use the Feature scope
approval gate. The test exercises the stale receipt specifically at the
Feature gate, as required by the current source. Approval, activation and
boot/restart negative checks supplement these exact nodes.

**Open finding, offline automated Epic promotion (owner disposition
required).** 011's [report](../final-fixture-repair/REPORT.md) retains the
disposable no-forge failure at pytest-94, Epic commit 3281669/main 3c19c43.
Source inspection independently confirms that
`_finish_epic_completion_result` in
[epic_complete.py](../../../../cascade/boss/epic_complete.py) calls
move_doc(completed) before promote_epic_to_trunk in the automated offline
branch. The latter calls
`preflight_epic_trunk_promotion` in
[branch_synchronization.py](../../../../cascade/workspace/branch_synchronization.py),
which returns not_active for a completed document. The actual current
configured-forge fixture completes and verifies retirement; the offline
sequence has separate behavior. No fresh offline mutation/reproduction was
performed in this replay. The independently traced finding remains open.
Durable handoff `task_067_004_013:task013-offline-promotion-open` enqueued to
Feature Lead; preserve earlier 011 request and Epic disposition. No production
repair is within this Task.

## Independent rendered review

Degraded single-context (the assigned independent Task can see earlier SWE
evidence). The existing Operate surface serves maintainers checking pending
or blocked Epic close, identifying exact accountability/flight evidence and
choosing the explicit Finish close action. The brief and visual system remain
PRODUCT.md and cascade/war_room/UI-DESIGN.md. Read actual source
and original product/visual inputs plus archived Impeccable main, Operate,
critique/rubric and audit. Refinement/craft-floor and destination application
are inapplicable to this evidence-only Task. Questions skipped: delegated
read-only run with confirmed brief.

The actual lifecycle fixture's pending, restarted-pending and blocked phases
were observed with Chromium 156.0.8078.4 and unchanged original Node
assertions. [Current geometry](evidence/layout/3-blocked_finish.json), plus
[pending](evidence/layout/1-pending.json) and
[restarted pending](evidence/layout/2-pending.json), establish 17 cases at
1440×900, 720×900 and 390×900. CSS pixels. All document widths equal the
viewport; each local evidence root has scrollWidth at most clientWidth +1,
with zero out-of-root text fragments. Exact text and links for all 34
evidence roots match the repair writer's delivered after evidence. The long
synthetic overlap and branch/path content comes from replacing only the
flight endpoint response in the stress case; real production renderer
creates the DOM. Native range selection returns the complete exact path.
Three empty states render Nothing in flight. Native keyboard Home on the
Context separator and subsequent narrow resize preserve containment. In
blocked state the Finish close button is reachable by Shift+Tab/Tab, enabled,
visible, focus-visible and hit-testable at all widths; pending exposes no
Finish close. The review link href and blocker copy remain exact. Original
Node assertions execute the real fixture server refresh/navigation and
finish-close POST with exact Epic ID and synthetic completion response.
Chromium does not execute that mutation.

Visual review before inspecting detector output: status text and the link
make the recovery path recognizable, and In flight groups related operational
paths below the current review evidence. The desktop path wrapping leaves
clear space between Context and Board accountability. At narrow width text
wraps within the inset card; long stress identifiers naturally expand the
vertical region. A keyboard operator can locate the review link and
Finish close with visible focus; the power user can identify exact evidence
without reconstructing obscured identifier endings. The visual density is
inherited and consistent with the Operate brief. No changed visual hierarchy,
color semantics, action grouping or authority. Scope-specific technical audit
checks keyboard/focus, text containment, hit-testing, resized and empty
states, and the retained source token definitions. These observations do
not establish broader accessibility scores or performance claims.

[Desktop](evidence/layout/3-blocked_finish-1440-actual.png),
[tablet](evidence/layout/3-blocked_finish-720-actual.png),
[narrow](evidence/layout/3-blocked_finish-390-actual.png),
[narrow stress](evidence/layout/390-stress.png),
[narrow action](evidence/layout/3-390-action.png).
All original CSS consumers retain the same selectors except the two Context
IDs, whose new min-width and inherited overflow-wrap:anywhere apply only to
the local review and flight roots, including .flight-path-list descendants.
The actual source template declares those IDs; war_room.js
appendAccountableReviewState and renderFlightReport/refreshFlightReport
continue to populate the corresponding evidence from canonical GETs.
No script, template, HTTP or token changes.

Six production-host [lazy disclosure cases](evidence/disclosure/browser.json)
pass pointer and native Enter at all three widths, zero initial review GETs,
one successful GET on opening, a second on explicit Refresh, Tab reaches
enabled Refresh and expanded layout remains bounded. [K1 smoke](evidence/k1/browser.json)
passes both widths, Shift+Tab/Tab, native Enter/Space selection and
deselection, visible Task and focus restoration, zero POST. Original 6
responsive tests, 3 new Context geometry cases and 2 original K1 tests pass
([11 tests](evidence/responsive.log)). Preserve Task 005 broader F3,
Plan/Board parity, both Plan themes and 25-input surface matrix, Task 007
full K1 interaction/obsolete/failed-read/drag evidence, and dec_010 accepted
PR359 responsive replay. These are current targeted repeat checks.

## Pinned UI context and advisory audit

[Context capture](evidence/context.json) binds adapter 1.0.0 and loaded
skill/source hashes, actual declared HTML target, product and explicit
visual document. Approved Epic-local manifest revision 1 source archive
SHA256 58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73,
engine SHA256 0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8.
Archive ENGINE_VERSION 0.1.51, upstream metadata 4.13.16, executable
0.1.51+engine. Source commit cd6468b3fa292d0c1625ebf275e0221d14858b77.
Actual Workspace staged byte comparison and context/lookup succeeded with
private offline home/config/cache. RESOLVED_CONTEXT projectRoot equals
scratch cwd, actual targetPath cascade/war_room/templates/war_room.html,
targetExists=true, productPath PRODUCT.md, designPath DESIGN.md, Cascade
War Room and --panel #1a1d24. Only expected scratch architecture-link
diagnostic; original link resolves. No upstream launcher/install/update,
native critique/audit verb, overlay or migration. Informational acquisition
review limitation persists.

Actual [advisory static audit](evidence/audit.json) completed 2/2 selected
files, no findings/errors or incomplete coverage. All four referenced
stylesheets staged for template links. Detector covers only the CSS and
template scope; dynamic DOM evidence is independent browser observation.
Single-context critique uses the archived agent guidance and the actual
rendered images. No full WCAG conformance, physical touch, screen-reader
speech, alternate browser, broader configured-provider execution or live
forge mutation established. Simulated service/forge evidence and real
browser interactions remain distinct. Prior original limitations retained.

## Historical and C4 reconciliation

The current historical tests verify declared revision/blob paths, original
51 output identities and review-unit registry, and current contract owner
feat_067_002 with matching fragment, view and parent/child linkage. Historical
epic_064 owner at pinned revision stays distinct. The 83 rows are
independently recomputed against Git objects without replacement. Four
declared input digests mismatch the historical lineage label
50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a; all five generation input digests
match actual producing revision 01ad07aaf5f2895e3538aedfdb85b77dfb4e9357
and contemporaneous inventory 199e82ae54873b8b2b083066360a5153c3b6d938.
Historical source-label deficiency and 2,021 unresolved entries remain
explicit, along with staged pending evidence and missing receipts. See
[original provenance repair](../reconstruction-repair/REPORT.md) and
[Task 010](../acceptance-repair-verification/REPORT.md). No historical
snapshot or published model rewrite.

Reviewed root DESIGN, cascade/DESIGN (REQ-REVIEW-DELIVERY-001,
DEC-REVIEW-DELIVERY-001), Feature DESIGN (REQ-FEATURE-APPROVAL-001,
DEC-FEATURE-APPROVAL-001), Watchdog DESIGN (REQ-WATCHDOG-MODEL-001),
Boss DESIGN (REQ-BOSS-CLOSEOUT-001/002), War Room DESIGN
(REQ-WARROOM-PRESENTATION-001, REFRESH-002, C4-001–003), explicit UI-DESIGN and
Workspace DESIGN (REQ-WORKSPACE-C4-001–004). The current visual typography
rule already requires long evidence wrap and exact copied identifiers.
Design prose and interface ownership describe current behavior without any
delivery attribution added here. All design/model/contract bytes match
the previous integrated candidate. Inventory against actual final diff:

| Level/view | Source and rationale for unchanged model/design |
|---|---|
| cascade-landscape / cascade-context | Actors (operator, Cascade, Git, forge/provider) and responsibility boundaries identical. Isolated fixture observation adds no external actor. |
| cascade-containers | Same Supervisor, War Room browser/HTTP and Git/checkpoint/render storage. Temporary forge/fixture state belongs to tests, CSS introduces no persisted or runtime boundary. |
| cascade-supervisor-components / cascade-team-components | Approval, review/delivery, Watchdog dispatch and Boss closeout retain ownership. Actual persisted generation, receipt and restart gates exercised. |
| cascade-war-room-components | Dashboard owns Context layout and exact read/presentation. HTTP serves canonical evidence; no collaborators or new state. |
| cascade-approval-code / cascade-watchdog-code / cascade-feature-code / cascade-teams-code / cascade-boss-code | approve_feature, _require_approval_selections, dispatch_feature, dispatch_task, approval_evidence, feature_delivery_view, _accept_current_review_generation, reconcile_completion_with_prompts, current_feature_obligation and record_upstream_review_observation retain declarations and contracts. Genuine guard calls and persisted evidence exercised, including denial preceding lifecycle side effects. Offline promotion finding remains open. |
| cascade-dashboard-code / cascade-war-room-http-code / cascade-architecture-browser-code / cascade-workspace-code | Existing loadBoardView, refreshBoard, reportBoardLoadFailure, create_snapshot, snapshot_projection, resource_bytes and validate_c4_workspace anchors remain applicable. Local layout only; renderFlightReport and appendAccountableReviewState remain existing local collaborators. |
| Supplementary behavior | Existing approval/delivery, restart/recovery, presentation and source-closure flows still describe normal and refusal paths. No new authority or domain transitions. Offline failure traced separately for owner. |

[Native source closure](evidence/source.json) validates 591 elements,
810 relationships, 25 views, six Dashboard function anchors and nine
renamed/deleted/moved-component negative source checks. Current
[source-linked browser replay](evidence/code/browser.json) exercised
context → containers → War Room components → Dashboard Code, Level up,
deep-link reload, and actual Open pinned source for refreshBoard,
loadBoardView and reportBoardLoadFailure. Disposable Git fixture revision
9d29fbd63b0b8292f16dbab13235776b8ec55725 uses current production/model
bytes; screenshots retain source and revision. Cold snapshot 133.41s,
warm traversal including reload and three previews 43.73s; one successful
render operation at CPU 2, 1536m memory, PID 256, tmpfs 512m and 180s
renderer deadline with pinned image sha256:c89b54231c42da90484e6bf4e398f36a40123cb4b12c9d5f09c27eef3dc9644c.
Observed timing under concurrent local checks, no universal latency claim.
Transient HTTP 503, broken-pipe and connection deadline diagnostics recorded
in replay log; final browser assertions and exit succeeded. Prior 005/007/010
broader Code journeys, failure/isolation, resource tamper and warm-cache
evidence remain pinned. No model edit or accepted snapshot rewrite warranted.

## Independent baseline comparison and final dispositions

Fresh baseline replay served the exact CSS Git blob from Task 010 merge
`c9ea9cef79d63ba5d4a5ef34d90a8de37495ac28` at the same current live fixture,
blocked phase only. [Baseline ranges](evidence/baseline/3-blocked_finish.json)
and [current ranges](evidence/layout/3-blocked_finish.json) have identical
text and links at all three widths.

| Original observation | Fresh baseline | Fresh candidate |
|---|---|---|
| P2 desktop path collision | 51.22px beyond Context, 35.22px into Board, 81.22px beyond local flight body, two adjacent accountability text fragments intersect | Zero outside-local fragments, document 1440px |
| Desktop next prerequisite | 19.20px beyond Context, 3.20px into Board | Zero outside-local fragments |
| Tablet 720 | Actual evidence fits | All actual and stress evidence contained, document 720px |
| P3 narrow gutter spill | 5.22px beyond Context, 35.22px beyond local flight body | Zero outside-local fragments, document 390px |

The prior original P2/P3 findings reproduce with the old bytes and are
independently verified resolved on the delivered CSS. The exact original
lifecycle node passed both the baseline and current browser observations,
including the Node action flow. No clipping, horizontal overflow or action
reachability regression observed in the measured states.

| Finding | Independent disposition for Feature Lead |
|---|---|
| #360, priority API | 11/11 original pass. |
| #362, browser lifecycle | 4/4 exact original pass, including current actual blocked/pending Chromium observation. |
| #361, historical reconstruction and owner | 7+5 original pass and five provenance negatives pass. Source-label deficiency and original unresolved historical entries retained. |
| Lifecycle rollup and Watchdog fixture follow-ups | Both exact repaired nodes pass with original assertions, refusal branches and persisted target/receipt evidence. |
| Context P2/P3 | Reproduced baseline, resolved on all current measured viewports. |
| K1 and PR359 | Existing dec_009/010 accepted evidence retained, affected smoke, six original responsive tests and six live disclosure cases pass. |
| Offline automated Epic promotion | Open production finding; Feature/Epic owner disposition required (durable handoff above). |

No issue closure, acceptance decision, external action or repair was performed
by this independent Task. The owner can consume this scoped evidence through
normal supervised review.

## Reproduction and commands

Native command groups, all from the admitted worktree on 2026-12-23 UTC.
See [commands.json](commands.json) for the complete supervised pytest argv,
and [evidence](evidence/) for actual output and observations.

| Native group | Outcome |
|---|---:|
| Priority API | 11 passed, 28.90s |
| Final reconstruction, reconstructed design, provenance negatives | 17 passed, 31.64s |
| Two branch-sync exact nodes and Open Reviews lifecycle | 3 passed, 46.62s |
| Epic-close exact node with current Chromium layout observer | 1 passed, 54.17s |
| Epic-close exact node with old-CSS baseline blocked observer | 1 passed, 33.04s |
| Exact rollup and dispatch nodes with observer | 2 passed, 78.33s |
| Responsive and K1 tests | 11 passed, 51.34s |
| Scenario setup, approval gate, accepted-selection lifecycle, activation transaction, complete provider preflight suite | 31 passed, 82.76s |
| Review generations, Feature delivery consumer gates, cancellation cleanup/feedback | 56 passed, 91.84s |
| Workspace source/closure/historical reconciliation | 151 passed, 72.37s |
| Branch-sync API and architecture HTTP/tab UI | 11 passed, 84.08s |

No skips or xfails in completed runs. The first combined native command was
terminated (exit 143) after partial progress, with no completed pytest
summary. Its partial [log](evidence/suite.log) is retained; grouped reruns
above executed the complete requested scope with passing summaries.
The final supervised clean committed-tree validation command uses the same
scoped test selection, including both branch-sync nodes in their complete
two-test module, both exact repaired nodes (full Watchdog module), all
27 original cases, 64 fixture/shared cases from 011, responsive/K1 and
source/HTTP/negative regressions from earlier verification. The Task runner
records its actual final_validation receipt separately from this native work
record.

Replay commands below use unchanged prior fixture/probe code, with new
evidence destinations. Run from the admitted root with the existing Python,
Node, Playwright Chromium and approved Epic-local tooling.

```sh
P=docs/feature_artifacts/feat_067_004
R="$P/final-acceptance-verification"
python "$R/provenance.py" > /tmp/new-provenance.json
mkdir /tmp/new-rollup-observation
TASK013_LIFECYCLE_OUT=/tmp/new-rollup-observation PYTHONPATH="$R:." \
  python -m pytest -q -ra -p lifecycle_observer \
  tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario \
  tests/watchdog/test_provider_dispatch_preflight.py::test_feature_and_task_dispatch_reject_before_transition
TASK012_OUT=/tmp/new-context-layout TASK012_REQUIRE_WRAP=1 PYTHONPATH="$P/context-wrapping-repair:." \
  python -m pytest -q -ra -p layout_probe \
  tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart
TASK012_OUT=/tmp/new-context-baseline TASK012_BLOCKED_ONLY=1 TASK012_BASELINE_REV=c9ea9cef79d63ba5d4a5ef34d90a8de37495ac28 \
  PYTHONPATH="$P/context-wrapping-repair:." python -m pytest -q -ra -p layout_probe \
  tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart
PYTHONPATH=. python "$P/responsive-acceptance/disclosure_replay.py" /tmp/new-disclosure
PYTHONPATH=. python "$P/acceptance-repair-verification/k1_smoke.py" /tmp/new-k1
PYTHONPATH=. python "$P/context-wrapping-repair/context_probe.py" /tmp/new-context
PYTHONPATH=. python "$P/keyboard-lens-verification/source_checks.py" /tmp/new-source.json
PYTHONPATH=. python "$P/keyboard-lens-verification/code_replay.py" /tmp/new-code
```

The pinned static audit's actual argv, shell-independent cwd and result are
in audit.json. Its explicit target/tracking root, four CSS tokens and selected
CSS/template paths match the native context and current tracked bytes.

## Supervised delivery follow-up

The initial report commit was 522b41787e7f7372f1a8ca4ba88c091bdef67759.
The first supervised scoped run returned stale final validation evidence
after the Task branch incorporated the Feature admission record (merge
3c44cd073119f9adefa0b55a4354515f58579735). The second supervised run passed
**293 tests in 187.18s** but returned delivery_ready=false and
final_validation_required after the Feature writer review was incorporated
(merge 7863e99ffc9e1b9c2a5063214a44a6a224ea4216) while its Architect review
advanced the target again to 5d6a43f56b36e58f7bf97ffe783c10807c8e654d.
The intervening integrated differences are the Task admission record and
the Feature planning review, with identical substantive product, tests,
design, model, skills and original evidence bytes. The integrated writer
review documents Epic dec_013 and corrected dec_014 assigning the pre-existing
automated no-forge promotion gap to Epic Manager. Its exact source comparison
and continued separate production disposition agree with this independent
trace. Additional durable request task_067_004_013:task013-validation-quiet-window
asks the Feature Lead to hold edits until the supervised gate completes.
The clean-tree supervised scope must be rerun against the stable branch pair.
