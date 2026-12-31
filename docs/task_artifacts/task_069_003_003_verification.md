# Independent C4 review

Integrated checkout 4ff563dbcc2707d982ad0aa8f64e6d6135b5430e. Backend tip db923ec200179555dc2383689846ef4da7ad4668, UI tip a5941f1d8dd84e66c879f6f1f4a4638d7d080f64, merged at 5bc11153a609be1edc3453bfa3b0665ca8df020a. The two subsequent commits are work records. Reviewed both completed Task plans and the supplied Feature contract. Verification only.

## Measurements

Linux local Git, Python 3.12, Chromium headless build 1248, loopback plan server, synthetic Feature with one Work heading. DOMContentLoaded navigation start through visible #plan-body (host monotonic ms), first navigation then two repeat navigations with a fresh document and retained context, in inventory-held, empty and HTTP 409 order:

|viewport|light|dark|
|---|---|---|
|390×844|363 / 274 / 303|319 / 422 / 248|
|1440×900|334 / 374 / 308|274 / 251 / 369|

Separate test_progressive_plan_resources run with one held comment, performance.now() ms at anchored Markdown / visible thread, first load then reload with changed SHA. Light 1103/1249 → 284/339, dark 312/371 → 254/308. Zero diagram requests before tab activation. Readiness refused during failures. Work and thread stayed reachable. These include automation and fixture delivery.

In test_preview_inventory_and_pinned_selection a temporary wrapper around draft_diagrams measured elapsed perf_counter and len(json.dumps(result).encode()) on successful returns. One real Git worktree proposal, one view, unchanged architecture across code commits, then removal of that view. Values are handler ms / JSON bytes before HTTP compression.

|pair|inventory admission or resume|ready inventory|selected pending|verified selection|
|---|---|---|---|---|
|equal, queue saturated first|799.6 / 1126 refused, 927.5 / 1068 resumed|702.4 / 1364|623.6 / 10774|546.1 / 38536 after restart|
|removed, injected failure|1098.2 / 1053 failed, 430 / 1070 retry|162.4 / 1333|205.2 / 6180|417 / 29479|

The second row changes input size. Both verified reads use warm artifacts. The equal pair made one model submission, zero semantic diffs on the equal resource branch and one comparison submission total through workerless restart. Removed inventory exposes only current membership. Only selected detail contains the verified union SVG. Empty after fast-forward took 985.3 ms / 1145 bytes. Whole test 112.16 s includes Git setup, cold batch waits, failure and recovery. Renderer submissions count logical jobs. Child process totals and isolated cold batch duration were unmeasured. Warm browser re-selection issued zero extra requests. Multi-view process reuse relies on scheduler and layout tests.

## Browser observations

Ran python -m pytest -q tests/war_room/test_plan_viewer.py -k 'selected_c4 or direct_code or progressive_plan' (8 passed), plus the pinned test above (1 passed). Production JS/CSS with routed responses. Four size/theme combinations cover inventory hold, empty and conflict (409 body Conflict, Retry architecture), pinned newer pair, pending layout, 503 and keyboard retry, ready empty overlay and long selector. The separate initial 409 path uses Retry architecture. My initial probes waiting for a Work heading, Retry inventory or Reconcile timed out. Rechecking the actual body, error and retry control located the rendered states. Other reads intentionally returned 503 in this matrix. The progressive fixture separately exercises comments and review controls.

ArrowDown retained focus and Enter retried B at its original pair. Releasing A last and then releasing the obsolete pair during refresh preserved B and the new loading state respectively. The 80-character option stayed inside the viewport. Phone captures show wrapping tabs, visible outlines and text status above thread controls. Long keys require opening the selector to distinguish clipped tails (minor usability risk). Direct Code reload fetched inventory and implementation only. Enter opened inspection and popup reads returned base alone on removal and base/head on change. Level up requested components. These two source cases use default desktop viewport and synthetic source URLs. Screenshot archive c4-evidence.zip (32 PNGs, SHA256 4632e5ef8a6b5b6f21ac03b7eb83d155ae2444c3b224badd9479968eab2efa72) accompanies handoff. Selected fixture light0/dark0 are narrow, light1/dark1 wide. Additional states used test_plan_viewer.war_room_server, content feat_001, held POST plan-preview or empty views or 409, fresh page per size/theme.

## Architecture and remaining evidence

Reviewed root REQ-ROOT-011 and cascade/DESIGN.md delegation, cascade/war_room/DESIGN.md comparison sequence and cascade/workspace/DESIGN.md preview and derived rendering against target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}. validate_c4_workspace accepted all 27 views. Context and containers retain the same operator, local server and renderer. War Room and supervisor components keep selection and durable scheduling separate. In cascade-diagram-review-code and cascade-dashboard-code, initPairedC4Review and createC4Selection own request generation and tab lifetime. cascade-war-room-http-code dispatches WarRoomRequestHandler._handle_plan_preview. cascade-architecture-browser-code projects pinned membership through _snapshot_projection. cascade-comparison-render-code connects preview_fingerprint, compute_c4_semantic_diff, comparison_source and C4RenderScheduler. Checked function, method and class declarations at these anchors. No ownership or history conflict found in reviewed changes. No model edits required for evidence alone.

draft_diagrams checks pair and membership before selected projection. Shared render identity bypasses diff and retains separate revision links. Changed inputs compare both graphs before filtering. Queue rejection re-enters admission with original pins, failed operation retries once per ID and verified reads survive scheduler restart. Preview reads use derived snapshots and ledger. Publication and approval mutation were not independently instrumented.

Operate fallback, skills/ui-design/SKILL.md 1.0.0 SHA256 dbd184f3ff571db7bdf9990aea2776a1e5f5d4ced8f7d7e9594aaee38115b4d3. Search under /home/ubuntu found neither approved archive nor engine. Refused native context, lookup and detector. Upstream references unavailable. Direct inputs at candidate (SHA256 prefixes) PRODUCT.md a640fbfd359b, cascade/war_room/UI-DESIGN.md 83c0d85de801, static/plan_viewer.js 4e6c325d92f0 and CSS 5adcc22229d4 under War Room. Manual single-context review.

Initial coverage before live follow-up: the pinned Git, semantic unit and scripted browser fixtures exercise separate boundaries. Full real-model Explore through Code with actual pinned links, an edited shared relationship through the whole HTTP path, exhaustive symbol/kind inspection, the complete removed/changed matrix and same-pair repair after corrupting an actual combined overlay remain unverified. Treat these as open evidence gaps. No delegated product edits.

## Follow-up on the integrated tree

Compared the integrated checkout with d85e61328. Only this report and the Task record differ. Used tests.support.make_repo and the registry setup from test_preview_inventory_and_pinned_selection with copies of architecture/, cascade/ and root DESIGN.md, an epic_001 integration worktree and a committed DSL edit. Ran cascade.war_room.server.serve on loopback with headless Playwright Chromium against /plan/epic_001. All HTTP resources were live. The two runs used separate disposable Git repositories and cold caches on the same host, with overlapping renderer work. Measurements include local contention and polling.

For the single-edge fixture, operator_uses_war_room went from Uses to Inspects. The raw workspace export places relationship 30 in cascade-containers alone. Inventory reported exactly that view changed, with changes below on context. Initial POST took 5.222 s, ready inventory 0.991 s and 21,946 bytes after about 226 s including both model builds and polling. First context admission took 4.527 s and returned 25,803 bytes pending. Sizes here are Playwright response body lengths.

Source regression command was python -m pytest -q tests/workspace/test_c4_source.py -k 'symbol_rejects_stale or changed_component_owner' (133 passed, 63 deselected in 30.70 s). test_pinned_team_delivery_symbol_rejects_stale_source checks actual Python and JS declarations before deletion or rename and requires refusal after mutation. test_mandatory_code_view_refuses_changed_component_owner checks ownership against the workspace contract. test_direct_code_review covers removed-side-only versus changed two-sided popup routing with scripted responses. test_preview_inventory_and_pinned_selection covers a removed Git view. These checks have different scopes from the live source reads.

Navigation Git pins ad8db3e0470517d98ebc7a4bf6fdaeb17736e88e → 8fd57a85c012df7930dce591943b5ad13c5552b1

Snapshot pair architecture-snapshot-96ddd59b9b77cf261c8119fd061fab08d9509266087b485f5ff8ae4ba3761fec → architecture-snapshot-9787ae4eced692d2a27e94be4dd768143d2e2818939f98af6f250babc57f1ac9

Scheduler relationships Git pins b8374070e35df5bc18bffd971b96ca02f20e6f0f → 7d3202119e825c30ff5d052b9611b217904f90e7

Snapshot pair architecture-snapshot-a5d44ea72050e6441a6ec718393f92caa56ce48f4dcfca463b2572535943f54e → architecture-snapshot-781f55c2bd10e8a225bee42d47432dd88f8ffd2653c4cf8af90c499574cdcf14

### Live Chromium navigation

The first automation deadline of 160 seconds expired during cold layout. Closing Chromium interrupted the server process and caused disconnected comment requests. A fresh server reclaimed the existing operation (two attempts, one recovery, both independent model jobs stayed at one attempt). A second harness waited for Explore after the SVG click had already navigated. Following the selected option and rendered target list instead produced this path.

|Selected view|HTTP handler seconds|body bytes|
|---|---:|---:|
|cascade-context|6.344|81,578|
|cascade-containers|1.807|193,765|
|cascade-war-room-components|2.338|159,867|
|cascade-diagram-review-code|2.680|171,435|
|same Code after reload|2.797|171,435|
|Level up to components|1.695|159,867|

Activated SVG targets element.system.cascade, element.container.war-room and element.component.diagram-review. The URL retained both snapshot IDs through reload. The two Open pinned source links for element.code.code-review-brief (brief_comparison) opened distinct /api/architecture/resources paths under the exact current and proposed snapshot IDs. Both returned HTTP 200 and displayed the plan_comparison.py module header. Only the model differed between commits. Four viewport captures accompany the handoff. The ordinary path resolved directly without needing a chooser.

### Shared relationship oracle

Changed both occurrences of “Schedules a bounded render” to “Queues a bounded render” in model.dsl. Independent oracle walked each side's output/json/workspace.json model by structurizr.dsl.identifier, then joined the relationship IDs to each exported view's relationships. workspace_store_to_scheduler belongs to cascade-comparison-render-code and cascade-workspace-code on both sides. workspace_publish_to_scheduler belongs only to cascade-workspace-code. The 27 rendered options marked exactly that union changed. Context, containers, supervisor and team components indicated changes below. The chosen comparison Code response contained a single view and one XML SVG root. Only relationship.code-workspace-store-to-scheduler was changed in its combined targets, matching its membership. Both side revisions matched Git.

First cold inventory POST took 7.414 s. Ready inventory took 1.073 s and 21,990 bytes, about 370 s from the first POST start. First context view request took 2.629 s (39,134 bytes pending). Selected Code returned 135,868 bytes in 0.614 s about 96 s after that first pending response. Python subprocess.Popen instrumentation counted 12 docker run and three docker image invocations across three durable operations (two model builds and one combined batch), four runs per job. Counts exclude container-internal children. The overlapping browser selections shared one comparison operation. Only the selected Code SVG was observed ready on this run. Cold work and warm selected response cost differ substantially.

### Damaged combined output and restart

After shutting down the shared fixture, replaced the first combined bound SVG with invalid bytes inside the disposable cache. On a new server, POST resource=view at the recorded pair, key and level returned HTTP 200 with render_failed, a manifest byte mismatch and no combined SVG (4.259 s). Explicit retry=true returned pending in 0.780 s. The ledger advanced from attempt one to two. Pending polls carried no combined layout. The same pair and operation returned ready after about 96 seconds (135,868 bytes, 0.622 s). A further fresh server read without retry returned ready on attempt two, 135,907 bytes in 4.807 s. Parsed the combined SVG again and asserted both pins, operation and single view. Both independent model operations remained at one attempt.

Operation c4-render-a784e7209e788ab34c5d5d90f777ed338bf5c88ce1cf5684cd53d6cae9631a68.

No material product failure reproduced in these follow-ups. No product, design or model changes. The original native advisory limitation remains. The live paths used direct drill and ordinary reload. The scripted checks retain ownership of the removed-side popup case. The run did not instrument publication writes or exhaust every theme and data combination.
