# Independent Design review verification

Candidate d75d30caf397561d5a11cc91cdd327d5743d5a50, integrated through c864eb471. Reviewed completed records 004 and 005 including the mapping encoding, mode proof and brief refresh feedback. Verification changes only. Reproduce with pytest -qs and the test selectors below. The supervised delivery result belongs to the task validation record.

## Work measured

tests/war_room/test_http_read.py::test_initial_work_reads_skip_design_and_render, localhost production handler, one registered epic, one modified DESIGN.md (# Baseline to # Proposed), single sequential sample per request. Milliseconds include client and JSON decoding. Bytes from Content-Length. Git counts cover plan_comparison._bounded_git only, excluding board and registration plumbing. Repeat uses the same server process.

| GET | ms | bytes | bounded Git | Design blob reads | line diffs | renderer |
|---|---:|---:|---:|---:|---:|---:|
| content |203.28|672|0|0|0|0|
| inventory first |261.60|1130|5|0|0|0|
| inventory repeat |334.65|1130|5|0|0|0|
| selected first |503.22|1213|8|2|1|0|
| selected repeat |490.89|1213|5|0|0|0|

Three rev-parse and two ls-tree calls recur for authorization. Only the cold selection adds two cat-file and one diff. Work and review probes also stayed clear of legacy reads and rendering. The repeat inventory was slower in this run. No load or forwarded latency inference.

tests/war_room/test_plan_comparison.py covers registered multi-commit base, exact move into whitespace/Unicode, edited and duplicate removal/addition, unchanged, executable, empty and missing sides, binary and repetitive/oversize refusals. Added equal-object 100644 → 120000 coverage. Split target-key confinement and review proof mutations exercise warm authorization. In plan_comparison.py _authorized_inventory resolves ownership and mapped pins before entry membership and _selected_text (eight LRU entries keyed by repository, signed comparison, side tuples and envelope size). Two MiB combined, 100000 LF and ten-second bounded Git checks gate text and line work. Cache clear plus branch advance reconstructs original text. Lost signing key rejects identity. WarRoomRequestHandler._handle_design_resource returns unavailable and directs inventory refresh. Cache clear simulates restart. No process-kill or forced timeout measurement.

## Chromium

Operator review on /plan/epic_001. tests/war_room/test_plan_viewer.py::test_progressive_plan_resources runs real shipped JS/CSS with intercepted secondary responses, 1440×900 and 390×844, light and dark. Screenshots in pytest tmp_path per theme include inventory, file-error, design and Work. The narrow dark capture showed a visible focus outline on core, stacked proposed change with text count and the global thread below. Long Unicode paths fit the page. Enter and retry restore tree focus, Next focuses the added heading, proposed-only hides current. Loading uses status text. Empty inventory, oversized retry, late selection, refresh and both brief completion orders exercise generation guards. C4 delay and 503 leave the selection usable. Approval is independently checked through pending, authorized and stale review. test_design_tree_browser.py exercises original line navigation and test_active_plan_anchor_across_commit checks actual comment anchors. Real Git advance and browser response ordering use separate fixtures. Synthetic truth limits end-to-end timing and simultaneous anchor coverage. No material issue observed in these checks. Route any selection or focus regression to 005 and pin or authority regressions to 004 via Feature review.

Applied supplied engineering and reviewer roles and skills/design/SKILL.md (d35ede50c5568956143c3271031b2c3c112d4a2246206ed708b37e936864aa63). Operate fallback under skills/ui-design/SKILL.md 1.0.0 dbd184f3ff571db7bdf9990aea2776a1e5f5d4ced8f7d7e9594aaee38115b4d3. Checkout API resolve_visual_context and stage_visual_context with ProjectContext.colocated verified staged bytes for PRODUCT.md a640fbfd359b4c2acb4126ab287977b8a41353cb2417a8d71284ac7737dc3c76 and cascade/war_room/UI-DESIGN.md 83c0d85de8015374665163d828c84c0e3ae8857a3c17c9b299d2d474fc1e5ac6. Surface cascade/war_room/static/plan_viewer.js 3f76c4dbd9f6a27abb2f94de6770238ad0fdd26d6472606c7178c92b9f555f56 and adjacent plan_viewer.css adc9be0a24083dbb6662fb73746a22ebac0be7b771efd84126f5a6b05658713e. Undeclared Impeccable 4.13.16 archive and 0.1.51 engine unavailable. Direct product and visual review only. Native lookup, detector and upstream guides unavailable.

## Architecture

Reviewed diff from 07e0b5533 with DESIGN.md REQ-ROOT-011, cascade/workspace/DESIGN.md mapping and render boundaries and cascade/war_room/DESIGN.md REQ-WARROOM-COMPARE-006 and DEC-WARROOM-PLAN-READ-002. Landscape/context actors, containers and supervisor/workspace mapping ownership are stable. Selection stays inside War Room with disposable process memory. Comparison render and architecture browser retain scheduler and artifact bounds. Verification adds no runtime edge or design change.

validate_c4_workspace on architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 checked model, views and contract (741 elements, 1029 relationships, 27 views). tests/war_room/test_architecture_browsing_browser_journey.py -k progressive-plan passed pinned Structurizr/Chromium at fixture commit 307cb6e57183b546811728491dc3eca2eca7dc36 copied from candidate. Cold 115.50 s, warm traversal 33.35 s, one operation and one attempt including reloads. cascade-context → cascade-containers → cascade-war-room-components → cascade-dashboard-code, cascade-war-room-http-code and cascade-diagram-review-code. Deep-link reload, pinned source and return to parent covered bootstrapPlanViewer, mountDesignBrowser, _handle_plan_resource, brief_comparison, comparison_context, plan_comparison, compare_document, design_inventory, _authorized_inventory, design_comparison and _selected_text. Model inspection also places WarRoomRequestHandler._handle_design_resource as Method under war-room-http and mountPlanResources as Function under dashboard. Negative source mutations in tests/workspace/test_c4_source.py use representative ownership and stale symbols. No separate publication or accepted snapshot change.

## Integrated follow-up at c9ab7a6e4702b4b219412638580b99d387c040df

Focused invocation (3 passed in 12.18 s)

    pytest -q tests/war_room/test_plan_comparison.py::test_tracking_design_inventory_is_confined_to_target_key tests/war_room/test_plan_viewer.py::test_registered_design_race_with_comment

Chromium opened /plan/epic_001#plan-comments against the production server. Both runs fetched real A before delaying delivery. One released HTTP 200, the other injected a 503 on first selection and released the retried A as 503. After B loaded and a Design-only commit advanced Git, B stayed pressed with Original B and Proposed B highlighted at source line 1 on each side and the original proposal hash displayed. Work opened and the global comment request carried epic_001, the unchanged displayed document SHA, general section and null anchor. Returning to Design preserved B without retry controls. Explicit refresh returned the advanced commit and selecting B showed Advanced B. This checks submission identity through the browser, excluding downstream comment processing.

The tracking fixture installed ProjectContext.split and saved the real integration registry. HTTP inventory reported distinct product and tracking bases and tips from the promotion journal, with only the mapped target DESIGN.md. Its selected text matched the target key. The sibling path's actual Git object and mode yielded an unavailable selection with no proposed text. Both scenarios passed without product repairs. Earlier fixture attempts omitted the initial project context and matched the plural comments read URL for submission. The corrected test observes POST /api/comment. Existing architecture and visual evidence applies because only verification fixtures and this record changed.

## Validation retry

The supervised run on 5f16fb988 passed 99 of 100 tests. The representative Code loop overwrote the semantic workspace Path with a string, blocking the operator-answer relationship check. Naming the loop value code_suffix preserves the pinned workspace for that check. The retry uses the same browser journey and assertions. This fixture-only correction leaves the reviewed model, designs and runtime behavior intact.
