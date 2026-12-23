⚠️ DEGRADED: single-context (scoped SWE self-review with prior independent findings visible, followed by separately assigned Task 007). Questions skipped: confirmed scope and existing operator brief.

# Board keyboard lens repair

## Scope and evidence

Task 006, Feature dec_008, closes the Task 005 K1 P2 finding on the Board's
read-only selection path. Base revision 44c75ff16512369557925e3ec1da1e2b0bdcf287.
The audience is an engineering operator using the existing dark Operate Board
to inspect Epic children and then Feature tasks while working in an attached
room. The states are unselected, selected, collapsed completed lane, pending
read, failed/stale read, and removed row. Acceptance is a named native control
in ordinary keyboard order, visible focus during selection and replacement,
the same projection for pointer and keyboard, an independently usable action
area, bounded geometry at 1440×900 and 390×900 and a read-only lens request.

[Before](before/browser.json) reruns the Task 005 production-template fixture
against the admitted base. At both widths, the backlog Feature row was a DIV
with tabIndex -1, row focus failed, and View plan was the only action.
Pointer title selection exposed Tasks. Document widths were 1440 and 390.
Screenshots [desktop](before/lens-1440.png) and [narrow](before/lens-390.png)
retain the selected card using the original interaction.

The repair adds native Show features and Show tasks toggles in the existing
card action group, named for their work item. Pressed state follows the
existing lens selection and is visually marked with the existing accent and
weight. The row title remains a pointer/drag surface. Both paths invoke
the same local selection closure. Nested buttons, links, inputs and
disclosures keep their independent interaction. Selection discards any older
projection deferred during a pointer gesture, then requests the existing
focused read. The renderer restores lens focus by work identity after row
replacement and chooses the Board heading if the card disappears. Keyboard
focus can scroll into view when the row moves, while pointer focus preserves
scroll position.

## Provenance and playbooks

[Provenance](provenance.json) records the assigned skill paths and hashes,
candidate source bytes, actual base revision, model identities, pinned archive
members and verified binary hashes. Provider Codex, gpt-6.2-sol, medium
reasoning. Adapter 1.0.0 and approved Epic manifest revision 1 artifacts:
Impeccable 4.13.16 at cd6468b3fa292d0c1625ebf275e0221d14858b77,
native engine 0.1.51+engine. Archive ENGINE_VERSION and skill metadata agree.
The earlier package-review acquisition limitation is informational. Read
the archived main skill, operate, critique/rubric, audit, polish, harden and
craft-floor guidance. The narrow refinement applies familiar native controls,
stable accessible names/state, local focus continuity, independent actions,
error/retry, responsive wrapping and the incumbent shared control tokens.

The explicit Workspace project is colocated target/tracking, with
cascade/war_room/templates/war_room.html as the surface,
PRODUCT.md and cascade/war_room/UI-DESIGN.md as the selected inputs, and the
four host styles as tokens. Staged bytes match the originals. The approved
offline native context and design lookup ran in private scratch with the
expected staged root, targetExists=true, PRODUCT.md, DESIGN.md, Cascade War
Room marker and --panel #1a1d24. The scratch-only design-md-dead-path
diagnostic is expected for the architecture link. [Before native scan](native-before.json)
returned incomplete template coverage due to missing linked CSS with the
single-token input. [After native scan](native-after.json) included all four
actual stylesheet inputs. All three selected source files (host JS, CSS and
template) had valid results, zero findings and zero errors. Exact argv,
cwd, exit status, source hashes and diagnostics are retained in both JSON files.
JS DOM behavior and rendered accessibility require the browser checks below.
Native provider-specific critique/audit, live overlay and alternate provider
execution were outside this scoped provider-neutral repair.

## Rendered and interaction self-review

[Desktop observations](after/observations-1440.json) and
[narrow observations](after/observations-390.json) accompany the production
Chromium 156.0.8078.4 regression in
[tests/war_room/test_board_lens_keyboard.py](../../../../tests/war_room/test_board_lens_keyboard.py).
Run from the checkout with pytest and installed Chromium. The fixture renders
the real template, loads production assets and supplies focused synthetic
responses, including independently expandable dependency evidence, three lanes
of Epics and Features and task children. Screenshots capture the
[desktop Epic](after/epic-1440.png), [narrow Epic](after/epic-390.png),
[desktop Feature](after/feature-1440.png), [narrow Feature](after/feature-390.png),
[desktop failure focus](after/failure-1440.png), [narrow failure focus](after/failure-390.png),
[desktop failure status](after/status-1440.png) and [narrow status](after/status-390.png).

| Check | Actual result at both sizes |
|---|---|
| Keyboard reachability and state | Shift+Tab then Tab reaches the native button in each lane. Enter on Epic and Space on Feature select, with accessible pressed state. Deselect through keyboard and pointer. |
| Child projection | Selecting each Epic exposes its matching Features. Each Feature reveals its own Tasks on the scoped response. Deselect clears the corresponding lens. |
| Focus continuity | Synchronous replacement and delayed GET replacement preserve the lens button. A removed selected Feature falls back to the Board heading. |
| Pointer and nested actions | Row title and button toggle the same state. Dependency evidence disclosure does not select the Epic. Explicit Open team attaches once. All 21 Board reads per viewport are GET and retain room_feature after attachment, with zero lens mutation. |
| Obsolete and failed reads | Old read arrives during pointerdown on a second Feature, remains deferred, and cannot replace the later lens. 503 retains the last good board and focus. Retry is keyboard-operable and restores the current child projection with heading focus. |
| Geometry and focus | Selected Epic buttons 114×32 CSS px, Feature buttons 93×32 CSS px. Feature focus-visible true, 2px solid ring. Document width equals the viewport at both sizes. |

K1 P2 disposition: repaired. The controls give keyboard and pointer operators
the same discoverable read-only path with text and accessible pressed state.
The expert operator retains the compact card grouping and separate room and
lifecycle actions. The keyboard operator can traverse completed disclosures,
toggle the lens and retain work identity after refresh. Delayed and refused
reads retain truthful last-loaded evidence and the existing board retry.
The narrow control group wraps without document overflow. The existing
shared minimum height and focus tokens apply, so no new visual token or
UI-DESIGN contract is needed. The browser exercise uses synthetic responses
and Chromium desktop/narrow emulation. Physical touch, assistive technology
speech, other engines and live lifecycle authority are unverified by this run.

## Design and model reconciliation

Reviewed root DESIGN, War Room DESIGN and UI-DESIGN, Workspace visual-context
contract, model/view fragments and source contract. REQ-WARROOM-REFRESH-002 and
REQ-WARROOM-PRESENTATION-001 retain ownership of read-only scope, keyboard
focus and refresh continuity. The War Room design now describes the native
toggle and keyed restoration at the actual buildRow/renderBoard entry points.
The visual specification's existing native controls, shared min height and
focus tokens describe the observed CSS. No delivery chronology added to the
design. Root and visual documents are byte-identical to the base. Model,
views, workspace and contract remain byte-identical to the base.

| View or behavior | Disposition and source verification |
|---|---|
| cascade-landscape / cascade-context | Existing operator, Cascade, repository and provider boundaries cover local Board selection. No changed external dependency or actor. |
| cascade-containers | Same browser, War Room API, persistent room and Git/artifact storage. Local Board focus and temporary deferred projection require no new persistence or deployment. |
| cascade-war-room-components | Dashboard continues to own local presentation and focused reads, HTTP remains the owner of response projection. No relationship or component changes. |
| cascade-dashboard-code | Existing board-refresh-host (refreshBoard), board-refresh (loadBoardView), scope-query (boardScopeQuery), board-poll (scheduleBoardPoll), board-load-success (reportBoardLoaded), board-load-failure (reportBoardLoadFailure) accurately describe the read lifecycle. The selectLens closure belongs to buildRow and changes local UI only, with renderBoard using existing replacement/fallback behavior. No new significant component or independent implementation entry point. Six source-backed Function declarations, owning component and view inclusion verified using current contract and pinned-source symbol checker. |
| cascade-architecture-browser-code / cascade-diagram-review-code / cascade-war-room-http-code | No changes to navigation, diagram, source-preview, routes or authoritative lifecycle. Existing links and code views retain their scope. |
| Supplementary behavior | Normal: native click or card click → toggleEpicSelection/toggleFeatureSelection → renderBoard with pressed state → refreshBoard → loadBoardView → boardScopeQuery → focused GET → renderLoadedBoard/renderBoard → reportBoardLoaded. Failure: loadBoardView refuses superseded scope, local selectLens clears deferred prior-lens view, refreshBoard catches rejection and reportBoardLoadFailure retains the last good board and retry. Retry reads current scope; missing focused row uses Board heading. Node helpers and real browser assertions trace both flows. |

Validated current source contract (591 elements, 810 relationships, 25 views),
six representative Dashboard source anchors and unchanged model bytes in
provenance. The independently rendered Task 005 evidence already covers
context→container→component→Code, Level up, restored deep link, pinned source,
stale anchor refusal, warm render reuse and render bounds (see
[Task 005 report](../independent/REPORT.md#architecture-review-and-exact-source-verification)).
This repair does not change the architecture browser or integrated view model.
A fresh native render/navigation journey against the delivered revision is
left to the assigned independent Task 007. No accepted snapshots changed.

## Validation and handoff

Before final validation, the expanded focused native pytest command yielded
47 passed and 11 setup errors in 54.34s. All 11 errors are from
test_backlog_priority_api.py, whose fixture calls approve_board_feature and
fails in _require_approval_selections with ApprovalSelectionError: Agent
configuration is missing. No assertion in the Board implementation was
reached in those cases. Provider setup is outside the assigned scope.
The existing Epic priority API and real browser drag case, pure backlog
priority, Board focus, completed/ focused projection, Board/Feature readiness
and host race, drag and cancellation checks passed. The final keyboard
regression rerun after extending pointerdown and retry checks returned 2 passed
in 11.40s. The supervised final scoped command includes these directly relevant
checks and leaves the provider-dependent Feature priority API setup gap
recorded for the owning Feature. No Open Reviews correction or broad independent
evidence was edited. The supervised validation receipt binds the clean commit.
Task 007 owns independent acceptance of the repaired candidate.

The first supervised run on the delivery merge 4ec49ed98e807a8b02d9785a0acae0280411ecc9
returned 179 passed and one failure in 67.47s. The additional historical
test_reconstructed_design.py::test_current_c4_contract_retains_required_base_views
passed its required view check but expected contract.owner == "epic_064".
The actual owner is "feat_067_002". Git comparison against the admitted base
44c75ff16512369557925e3ec1da1e2b0bdcf287 is empty for the architecture
directory and that test, confirming the owner expectation is pre-existing.
This historical assertion is outside the Task repair. Current source-contract
tests and all scoped Board, Chromium and reorder tests passed in the same
supervised attempt. Final scoped validation omits the historical owner
assertion and retains the current source-contract suite, with the mismatch
recorded for the Feature owner.
