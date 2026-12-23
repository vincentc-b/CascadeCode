⚠️ DEGRADED: single-context (assigned independent verification under the scoped Task; preceding delivery evidence is visible). Questions skipped: confirmed parent brief and delegated verification.

# Independent Board lens verification

## Outcome and exact candidate

**K1 (material P2, Feature dec_008) passes independent targeted acceptance.**
Feature-wide acceptance remains open for the separately owned gaps below.

The admitted Task HEAD is `ed2e94f1ab9edf70e000c768f17f6ab5ead75158`, directly
after the integrated Feature candidate
`15268d159dac34fcaeb06a91b1a2e9668a28374c`. Repair merge `f7cef9cba` and
implementation `06891a081` are ancestors. The intervening admission changes
only the Task record; a Git diff restricted to product, tests, model and skills
is empty. [Provenance](evidence/provenance.json) binds full SHA-256 and Git blob
identities to the candidate and prior independent candidate
`e8bcdfafbe5caf65aea29a2ada98067b7e03f6b7`. The affected product inputs are
`war_room.js` (94f6001b…f8a33), `war_room.css` (a2c1e948…e9) and War Room
DESIGN (e9bae176…f3); the regression test is new. The model, visual specification,
root design, Board focus helper, priority controller, routes, templates and
other styles match the prior candidate.

The original [Task 005 independent report](../independent/REPORT.md) and
[Task 006 repair report](../keyboard-lens/REPORT.md) retain their separate
revision-specific evidence. This report reflects fresh independent browser,
source, context and targeted tests. No product, test or architecture artifact
owned by another Task was edited.

## Operate experience and rendered checks

The engineering operator inspects Epic children and Feature Tasks while
retaining the attached room. The native Show features / Show tasks control
makes the read-only lens discoverable beside the established actions. Its
accessible name includes the work ID and its pressed state conveys selection.
Selected text uses the existing accent and weight. Keyboard users can traverse
cards, open completed lanes, choose a lens, read child work and clear the lens.
Pointer users retain row-title activation. Action labels and the compact
operational layout preserve the current visual specification.

Fresh [production-template Chromium probe](probe.py), Chromium 156.0.8078.4,
at 1440×900 and 390×900, supplies synthetic projections by actual URL query.
For the prior candidate, the fixture serves the JS and CSS directly from
the exact Git revision; Git confirms all other static/template bytes equal.
The original qualified baseline 99fb7d8c also contains the analogous
click-only handlers (source inspected; original Task 005 and Task 006
retain prior baseline proof).

| Check | Fresh result at both widths |
|---|---|
| K1 reproduction | Backlog Feature has a nonfocusable DIV and View plan as its sole button/link, reached by Tab. No named lens button on Epic or Feature. Pointer title click exposes Task. |
| All six lane/state controls | Backlog, active, completed Epic and Feature each respond to native Enter/Space and pointer title/button activation, including pointer and keyboard deselection. Accessible names queried by exact button role/name, pressed state read from actual DOM. |
| Synchronous and asynchronous focus | Actual Shift+Tab then Tab returns to the named button, activation replaces row and restores focus, held GET replaces the DOM node and retains focus by work ID. All six post-GET controls have focus-visible and 2px solid outline at both widths. |
| Projection and attachment | Scoped GET query checked on each selection/deselection. Epic children and selected Feature Task appear, cleared Tasks disappear. The only POST in each lens run is the explicit Open team attachment to feat_922, which stays attached through all lens interactions. 35 board reads per viewport including periodic reads. |
| Nested actions | Native dependency evidence summary toggles by Enter inside the selected Epic, retains the pressed lens and issues no selection read. Open team acts independently and updates attachment once. |
| Obsolete / failed response | First Feature read held during pointerdown on second Feature; distinct obsolete title and Task never appear, second selection remains pressed and focused after 503; last-loaded Board stays visible. Retry by Enter fetches current scope, renders the correct Task and focuses heading. |
| Removal | Both selected Feature and Epic disappearing on the focused response fall back to the Board heading with the room unchanged. |
| Reorder | Separate production fixture with two backlog peers per tier, real drag from hint to target then keyboard Move up reverses order. Four exact token-bound reorder POSTs per width, correct displayed order and move-focus fallback, no lens activation or unrelated mutation. |
| Geometry | 32 CSS px minimum lens height and document width equal to viewport in all 25 observations per candidate width. Visible focus ring after async response and wrapped action group on narrow screen. |

[Baseline desktop](evidence/lens/baseline-1440.png),
[baseline narrow](evidence/lens/baseline-390.png),
[desktop Epic](evidence/lens/epic-1440.png),
[narrow Epic](evidence/lens/epic-390.png),
[desktop Feature](evidence/lens/feature-1440.png),
[narrow Feature](evidence/lens/feature-390.png),
[desktop refusal](evidence/lens/failure-1440.png),
[narrow refusal](evidence/lens/failure-390.png),
[narrow ordering](evidence/reorder/reorder-390.png).
Full [lens observations](evidence/lens/browser.json) and
[reorder observations](evidence/reorder/browser.json) include request,
state, geometry, accessibility and screenshot identities. Both runs returned
zero browser page errors. The first longer replay encountered an already
pending periodic GET at the start of the obsolete-read case; the probe now
settles earlier scopes to let the production host issue the next GET. This
uses the existing serialized read path. The final replay passed all four
baseline/candidate cases including both removal cases.

Qualitative review (Operate/critique rubric, prior K1 and independent
rendering) finds the explicit control usable, with clear selected and
focus states, no new disruptive mode switch or authorization ambiguity.
The narrow viewport retains text/action wrapping and keyboard focus.
The compact 32px controls match the shared visual spec and measured
24px minimum target size; physical touch comfort at a 44px target is untested.
The synthetic read refusal provides actionable retry and preserves the
last-good evidence. The more extensive operational, contrast, F3 overlap,
Plan and accessibility coverage remains the separate Task 005 evidence.
Physical touch, screen-reader speech, alternative browsers, full conformance,
live provider execution and live lifecycle mutation remain unverified by
this targeted replay. No new material K1 finding.

## Tool and visual context provenance

Effective Task UI skill `skills/ui-design/SKILL.md` adapter 1.0.0, assigned
Codex / gpt-6.2-sol / medium. Loaded role and adapter identities recorded
in [provenance](evidence/provenance.json). Approved Epic manifest revision 1
archive and engine digests both match. Archive ENGINE_VERSION 0.1.51, skill
4.13.16 at cd6468b3fa292d0c1625ebf275e0221d14858b77, executable version
0.1.51+engine. The prior informational acquisition-review limitation remains.
Read archived main skill, Operate, critique, critique rubric and audit,
and applied qualitative/technical checks to the scoped rendered states.
No UI edits, so refinement/craft-floor and visual destination application
are inapplicable. Single-context review uses the assigned independent Task
and archived agent playbooks; no native critique/audit verb or overlay
execution asserted.

Fresh [advisory native evidence](evidence/native.json) uses the actual
colocated ProjectContext, explicit `cascade/war_room/templates/war_room.html`,
`PRODUCT.md`, `cascade/war_room/UI-DESIGN.md` and four actual stylesheet
tokens. Workspace runner verifies selected/staged bytes, approved pins and
native context with private scratch and offline environment. Exit 0,
RESOLVED_CONTEXT matches scratch root and explicit target/product/design,
targetExists true, Cascade War Room marker and lookup `--panel: #1a1d24`.
Expected scratch-only design-md-dead-path diagnostic for architecture link
retained; original link resolves. Full original product and visual text
inspected. Three selected source files, three valid results, zero findings,
zero errors; static detector coverage cannot certify dynamically created
DOM or interactions. Command argv, cwd, output, diagnostics and source hashes
are in the evidence. The actual native provider-neutral route and Playwright
are used; no alternate provider, upstream launcher, acquisition or setup.

## Architecture and source contract reconciliation

Reviewed root DESIGN, War Room DESIGN (REQ-WARROOM-REFRESH-002,
REQ-WARROOM-PRESENTATION-001, DEC-WARROOM-PRESENTATION-001), UI-DESIGN,
Workspace visual-context contract and model/view/source contract. The
War Room DESIGN addition describes current native controls, local pressed
state, buildRow/renderBoard, keyed focus fallback and attached identity.
No delivery chronology or duplicate owner. UI-DESIGN already owns the
shared 2rem height, accent/focus behavior, dark palette and wrapping;
the actual CSS uses these existing tokens. Source links and the model
path resolve in checkout. The root/model artifacts are unchanged from
Task 005.

| C4 level / view | Review against candidate |
|---|---|
| cascade-landscape / cascade-context | Same engineering operator, Cascade and external systems. The change is local presentation, so actors and system boundaries remain valid. |
| cascade-containers | Browser, War Room API, Git/artifact storage and canonical room ownership unchanged. No new persistent state, library, runtime or isolation boundary. |
| cascade-war-room-components | Dashboard continues to own local rendering and focused read; HTTP owns projection. No component ownership change. |
| cascade-dashboard-code | Actual Function declarations refreshBoard, loadBoardView, boardScopeQuery, scheduleBoardPoll, reportBoardLoaded and reportBoardLoadFailure remain in Dashboard, valid source paths and ownership. buildRow/selectLens is a local closure and renderBoard a presentation renderer; existing integrated view describes the read/recovery collaboration. |
| Other native Code views | Architecture browser, diagram review and HTTP source and model bytes identical; prior pinned journeys remain applicable. |
| Normal / failure flow | buildRow selects local BoardFocus, clears obsolete deferred view, renderBoard retains focus, refreshBoard/loadBoardView/boardScopeQuery issue passive focused GET, renderLoadedBoard and reportBoardLoaded update presentation. In-flight scope mismatch refuses old projection, pointer deferral cleared on lens selection, failure calls reportBoardLoadFailure retaining last good, retry rereads current scope. Removal fallback is heading. Actual production interaction and source path agree. |

Fresh [source-contract checks](source_checks.py) and
[results](evidence/source.json) validate 591 elements, 810 relationships and
25 views, six Board Function source anchors, and nine refusals for renamed,
deleted and moved-component anchors in scratch (refreshBoard, loadBoardView,
reportBoardLoadFailure). The actual pinned-source/browser
[Dashboard Code journey](code_replay.py) uses production code and the
identical model copied into a disposable Git fixture commit
330267924315ac519562d9d92d611eb990dae197. Context → containers → War Room
components → Dashboard Code, Level up, deep-link reload and Open pinned
source for refreshBoard, loadBoardView, reportBoardLoadFailure passed.
[Actual rendered evidence](evidence/code/browser.json) includes fixture
revision, source/model hashes and one bounded render operation. Cold
104.73s, warm traversal including reload and three previews 29.88s. One
attempt, CPU 2, memory 1536m, PID 256, tmpfs 512m, timeout 180s and the
same pinned Structurizr digest as Task 005. These are measured local
timings. Transient 503/BrokenPipe and teardown cache-file errors occurred
in the disposable server log; navigation, pinned reads and operation
assertions succeeded, no persistent snapshot touched. Previous Task 005
broad Code/navigation/ownership/publication and failure/isolation evidence
remains pinned, including all four Code views. No material architecture
gap newly introduced by the repair or design contract drift observed.

## Retained owner dispositions and Feature acceptance

| Finding | Evidence status and owner |
|---|---|
| K1 P2 keyboard lens | Reproduced and verified repaired on exact candidate at both sizes. Feature Lead can accept dec_008 on this independent evidence. |
| F3 P2, canonical Plan/Board parity and other F1–F7 / D1–D2 findings | Preserve [original independent dispositions](../independent/REPORT.md), including both overlap delivery orders, same-revision evidence, exact payloads and canonical reread. Affected Board read path freshly checked here; unrelated modular and Plan flows retain Task 005 evidence. |
| PR #359 / Open Reviews responsive assertion | Forge query returned OPEN, mergeCommit null, head fix/lazy-open-reviews-responsive-test; responsive test bytes unchanged from prior candidate and baseline. The original failing assertion expects Refresh visible while disclosure is closed. Preserve prior actual lazy-fetch keyboard opening, one GET, visible Refresh and geometry at both widths. Conditional six-test rerun and fresh production disclosure check await normally accepted integration. Existing owner handoff unresolved. |
| Eleven Feature backlog-priority API setup errors | Task 005/006 observed ApprovalSelectionError: Agent configuration is missing before API assertions. Baseline test bytes unchanged; Epic runtime/test owner handoff ade7ecb7c retained. Fresh synthetic full-host reorder and focused provider-independent priority checks establish the exercised UI paths; provider fixture acceptance remains unresolved. |
| Four lifecycle provider setup errors | Original Task 005 authority.log: 82 passed, four setup errors in branch sync lifecycle/busy (provider_preflight_blocked) and Open Reviews/epic-close lifecycle activation (scenario.py:121). Existing Epic/runtime/test owner handoff retained; configured-provider success remains unverified. |
| Three historical reconstruction comparisons | Original Task 005 final reconstruction failures compare historical exports/manifest/review units to mutable model bytes. Baseline mismatch confirmed by Feature owner; Epic owner disposition pending. No snapshot rewrite. |
| Historical base-view owner assertion | Task 006 and Feature owner reproduced test_reconstructed_design.py::test_current_c4_contract_retains_required_base_views expecting epic_064, actual feat_067_002, including admitted base and 99fb7d8c. Current source contract and exact native navigation pass; historical assertion remains routed to Epic. |

All material broad evidence gaps retain their existing Feature/Epic owner
handoffs. The original broad acceptance remains open pending accepted
disposition/integration and applicable independent reruns. No provider
setup, responsive correction or product implementation is within this
verification Task's assignment.

## Reproduction and validation

Run from the admitted root with installed Python, Node, Chromium and approved
Epic-local pins (no added dependencies). Each replay uses a fresh destination.

```sh
PROOF=docs/feature_artifacts/feat_067_004/keyboard-lens-verification
PYTHONPATH=. python "$PROOF/probe.py" /tmp/new-lens-proof
PYTHONPATH=. python "$PROOF/probe.py" /tmp/new-reorder-proof --reorder
PYTHONPATH=. python "$PROOF/source_checks.py" /tmp/new-source-proof.json
PYTHONPATH=. python "$PROOF/code_replay.py" /tmp/new-code-proof
```

Native context command and exact arguments are captured in native.json.
The scoped existing test command covers the repair regression, Board focus
and projections, readiness, priority, refresh races, cancellation, on-demand
reads, feature drag and C4 source contracts. Known provider-setup and historical
assertions and the conditional responsive correction have separate ownership
as recorded above. The same scoped native pytest command passed **177 tests in 83.55s**
([log](evidence/focused-tests.log)). The final supervised validation is bound
to the clean report commit by the Task lifecycle.

```sh
pytest -q tests/war_room/test_board_lens_keyboard.py \
  tests/war_room/test_board_focus.py \
  tests/war_room/test_completed_epic_board.py \
  tests/war_room/test_board_feature_readiness.py \
  tests/war_room/test_backlog_priority.py \
  tests/war_room/test_backlog_epic_priority_api.py \
  tests/war_room/test_ui_render.py::test_war_room_refresh_races \
  tests/war_room/test_ui_render.py::test_backlog_priority_browser_cases \
  tests/war_room/test_ui_render.py::test_backlog_cancellation_row_behavior \
  tests/war_room/test_ui_render.py::test_board_loads_task_details_and_optional_reviews_on_demand \
  tests/war_room/test_responsive_layout.py::test_backlog_feature_drag_handle_submits_reorder_in_browser \
  tests/workspace/test_c4_source.py
```
