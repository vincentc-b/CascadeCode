# Progressive review measurements and browser handoff

Product revisions are **f85d9dfa92abb12df9b7962546dfd27eb34f4149** (planning baseline) and **0b7ab031281adbd5819427309bfe950d40264b95** (pre-integration product). The single child delivery commit owns this evidence, fixture, CI and architecture. Neither product checkout was changed for measurement. Use the reported product SHA and the artifact's Git tree to identify the trial, including when the delivery commit is amended. [Input identities](inputs.sha256) bind the exercised surface and the delivery test to file bytes.

## Integration boundary

Feature 003 is active in the Task checkout. The matched visits below predate
its final integration. Replay both products with the same probe after the
Feature lead supplies the merged revision. Separate forwarded access from
direct loopback. Keep the original measurements and their original probe
hashes. The [corrected control trace](controls.log) uses the seeded thread and
post-transfer gate described in the lifecycle README. Local Chromium checks
on e7a0d96198536979c0f68f2ad2728b922a403421 used the working test changes,
PLAN_SOURCE at the Task root, both documented tiers and PLAN_C4 unset.
The times below and historical rows use older clocks. Their comment measurements
cannot establish readable content. The integrated replay needs the merged
product SHA and refreshed parent requested from the Feature lead. Diagram stages print scheduler operation
IDs, status and attempts alongside cumulative process counts when admission
is observed. Ledger output on a final integrated renderer remains outstanding.

The local Epic probe smoke run on 3cd6a4dc35e6f94a15aab5f8f4b43c4073bdf437
with revised instrumentation observed plan/comments at 520/596 ms cold and
336/442 ms warm. [Probe output](probe.log) includes the disposable pins.
The [browser trace](pins.log) records Design current/proposed and matching
fixture C4 current/proposed at initial selection, retry after advance and
explicit browser reload. That historical fixture used commit strings as snapshot IDs.
The corrected trace in controls.log checks independent fixture IDs against
registered Git pairs. The original page selects another file and view before
the commit and releases both replies after it while the same comparison
elements remain connected. A stale append would add an extra Design change,
and a stale diagram replacement would remove the Services revision label.
The real reload then exercises current review, failure, retry and reload.
The original page stays pinned until navigation. Chromium self-review used
the existing fallback because the approved archive search returned no match.
Root DESIGN.md REQ-LIFECYCLE-009 and cascade-delivery-code retain the same
browser function, server and lifecycle ownership. Probe and fixture internals
add no entry point or runtime boundary. Independent navigation and renderer
acceptance remain open.
Run the progressive lifecycle case with pytest -s to capture these rows.
The test uses the existing delivery Code node and serving fixture. Reload
discards browser handlers and reads the committed plan again. No new source
node, durable state or renderer recovery path is involved.

## Matched visits

These are individual wall-clock observations in milliseconds. The four paired datasets use the same machine, loopback server, default browser compression, Chromium 1280×720, cold then warm. Each pair includes one simultaneous GET /api/board per visit with ordinary readiness, comment and review requests. No generated traffic loop, external team provider or timer-based simulation. The scripted team edits Git in the separate lifecycle run.

| Trial | Plan | Comments | Anchor y | Design list | Open file | Git to initial / list / file |
|---|---:|---:|---:|---:|---:|---|
| Epic baseline cold | 3345 | 5390 | 1804 | 987 | 90 | 75 / 87 / 87 |
| Epic baseline warm | 2305 | 4158 | 1804 | 925 | 129 | 76 / 87 / 87 |
| Epic candidate cold | 668 | 890 | 242 | 1027 | 585 | 57 / 86 / 108 |
| Epic candidate warm | 532 | 718 | 242 | 2044 | 383 | 42 / 90 / 105 |
| Feature baseline cold | 4558 | 4660 | 1656 | 884 | 62 | 322 / 336 / 336 |
| Feature baseline warm | 4340 | 4572 | 1656 | 951 | 105 | 320 / 336 / 336 |
| Feature candidate cold | 620 | 753 | 242 | 2216 | 512 | 33 / 85 / 109 |
| Feature candidate warm | 334 | 583 | 242 | 1344 | 337 | 33 / 75 / 97 |

The slowest matched candidate comment observation leaves **1,110 ms** to the two-second target and **9,110 ms** to the ten-second regression reference. The document request has its own deadline. These end-to-end measurements include navigation and client work. Baseline comment sections became visible in the DOM **below the viewport**. Their anchor-in-viewport time is unknown. The slowest candidate Design inventory took 2.216 s. The old click was cheaper because all file comparisons were already in the initial document.

- Epic document cold transfer/decoded fell from 2,408/24,747 to 724/724 bytes. Feature fell from 7,203/541,993 to 801/801. The candidate retained separate readiness and comment requests. Cold Feature inventory was 9,806/60,623, with 702/5,247 for the selected comparison. Metadata carried identities rather than Markdown bodies.
- Each baseline initial visit opened 8 or 256 design blobs and computed 5 or 129 comparisons respectively (including the original brief). Both candidate tiers showed zero design opens, line calculations and renderer submissions through the inventory. Cold selection opened two sides and computed one diff, warm repeated selection used zero. HTTP authorization still runs. The Git totals include overlapping board and comment traffic. They do not imply each process read a design.
- Under heavier shared-host contention the candidate also **missed the ten-second reference**. [Concurrent Feature trace](concurrent-feature.log) records 10,590 / 15,359 ms with overlapping fixture builds, four browser jobs and a live model render. No design work on that initial load. This resource-contention finding was sent to the Feature lead for reproduction by the initial-content owner. The independent reviewer should repeat both profiles. No universal performance claim follows from one cold and one warm visit.

## Diagrams

Real preview, full 27-view model, unchanged DSL between base and proposal, real Docker runtime. [Raw trials](measurements.jsonl) include every observed preview response, including pending polls. Inventory measures C4 tab → visible selector. Selected latency starts at that boundary and ends at the first combined SVG or selected empty state. The default view may start loading while the selector mounts. These are consecutive user-visible intervals, not separate server execution times.

| Trial | Inventory ms | First selection ms | Total Git through selection | Scheduler admissions / actual submit / Docker commands |
|---|---:|---:|---:|---|
| Epic cold | 95,286 | 105,936 | 1,810 | 2 / 2 / 10 |
| Epic warm | 1,010 | 1,861 | 177 | 0 / 0 / 0 |
| Feature cold | 146,097 | 108,610 | 1,841 | 2 / 2 / 10 |
| Feature warm | 2,972 | 837 | 255 | 0 / 0 / 0 |

The unchanged model shared one input render across both snapshots. One bounded comparison submission served the selection. Warm requests reused the same snapshots. Epic ready responses measured 4,949/22,059 bytes for inventory and 8,078/81,498 for the view (wire/decoded). No renderer submissions at the Work or Design stage. Docker counts are host CLI process starts including verification, not in-container JVM process counts. The handler instrumentation does not observe child processes inside a container. Worker recovery, queue bounds and failure behavior have separate tests.

The two legacy probes recorded first status only. The old panel displayed pending at 3,446 ms Epic and 7,189 ms Feature. The early warm navigation retained the document, so those warm baseline entries are excluded. A stricter [ready rerun](legacy-ready.log) on Epic waited 300 s for the selector. The durable operation failed in the bindings stage with a 180 s renderer deadline while other render jobs overlapped. Baseline ready and repeat-view latency remain unknown. The program requires the selector on reproduction. It never promotes pending to ready. Review cold layout contention with the diagram owner before interpreting relative performance.

## Replay and attribution

Use [the runbook](../../../tests/lifecycle/README.md#measure-plan-review) with the same probe on both revisions. For the legacy revision create a disposable local clone, check out the baseline above and copy the probe alone into tests/lifecycle. Start a new interpreter from each checkout. Pass the same absolute PLAN_SOURCE to both. Products load their own server and asset code, while the board sandbox takes the same source, tests, root design and model. The small Epic has 939 tracked files with four changed designs. The Feature has 1,063 files with 128 changed designs. Both have trunk and one registered planning checkout. Each changed file replaces the heading on an 80-line sample. The plan and design revisions are real commits. The C4 fixture includes the delivery Code declaration in the proposal model. Git commits vary with timestamps and file hashes. Keep the generated base and proposal pins in each run. No trunk mutation or inherited runtime ledger.

The first page has fresh product caches and a disposable renderer root. OS, image, repository page caches and host load are uncontrolled. Warm navigation reuses the interpreter, checkout and server. The paired rows use fresh pages. Earlier C4 samples used the same page and a fresh navigation. Responses are shown only where observed. Only the C4 runs enabled PLAN_C4. The probe evolved during collection to reset page state, read comments independently, filter polling and tighten the ready selector. A cross-navigation body read failed in a pilot. Fresh browser pages removed that ambiguity. The two C4 candidate traces used simultaneous or overlapping local work. Legacy timings from the pending-state probe cannot stand in for SVG measurements.

Each cold JSONL record identifies the full product SHA, repository base/proposal and file count. The following warm record inherits those pins. The `final-*` rows form the matched comparison. `current-render` and `new-feature` are candidate Epic and Feature render trials. `legacy-*` refer to the early status probes. Navigation timing begins before the board read and goto. Plan timing observes rendered scope. Comments require a visible region, completed HTTP read and cleared status. Anchor is the top in CSS pixels. Inventory, selection and diagram times start at the corresponding click or previous stage boundary. HTTP figures are [route, status, encoded body bytes, decoded bytes], excluding headers. Counts reset at navigation and accumulate per journey. Sizes cover captured API responses, with repeated comment polls suppressed. The Git counter observes process starts throughout the server process. Blob counts cover design git-show and SHA-bound cat-file reads. Diffs count baseline compare_document calls or candidate no-index line comparisons. The legacy count includes the brief. Comparison pair pins come from the authorized server envelope. Zero explicitly means no observed event in scope. Missing data remain unknown.

## Browser review

The [scripted case](../../../tests/lifecycle/test_approval_to_rollup_scenario.py) runs through the normal loopback server, registered Epic branch, approval projection, real comments, design HTTP authorization, Chromium and production assets. The architecture preview fixture supplies the preview result keyed by checkout commits because this lifecycle sandbox has no model. The benchmark separately exercises the production preview path. The browser delays real replies, removes cancellation for the two obsolete comparisons, and injects a 503 on each selected resource. To keep old browser promises deliverable across a commit, the test remounts the fetched production body and its production script in the same document. A full navigation would discard the old handlers. It checks the actual committed document SHA during readiness, HTTP 409 on approval, one HTTP 202 comment and a single visible thread. Both retries use Enter. Old responses are released after the current selections and two animation frames precede the final identity checks. The review remains blocked on the unready proposal. No positive live approval is claimed for that fixture.

Chromium 1280×720, default light, Operate mode. [Selection retry](design-retry.png) and [diagram retry](diagram-retry.png) show panel-local textual feedback and visible focus on the selected tab. [Current plan](current-plan.png) shows the Work tab after late replies. No blocking usability issue observed there. Synthetic view data, an empty diagram result and same-document remount limit the race's scope. This is developer review. Independent handoff covers forwarded access, other viewports and themes, full architecture interaction and separate acceptance.

Read the assigned role briefs, design contract and UI adapter 1.0.0. [File fingerprints](inputs.sha256) identify the local roles, product and visual inputs, template, script, styles and model. Epic dependency manifest and registered dependency locations had no approved Impeccable archive or engine. No acquisition, native context, lookup, audit detector or archive playbook invocation. Used the direct PRODUCT.md and War Room UI-DESIGN.md fallback and real browser. No product styling edits.

## Architecture and verification

Reviewed root DESIGN.md, cascade/war_room/DESIGN.md and cascade/workspace/DESIGN.md. The root owns REQ-LIFECYCLE-009 and the browser failure sequence. Context and container views retain the operator, loopback HTTP process, local Git and scheduler. War Room HTTP, plan viewer, comparison and workspace Code responsibilities remain with predecessor modules. The scheduler ledger owns interrupted render recovery. The disposable Git checkout and renderer bounds do not establish a new sandbox.

The tracked architecture target is the one resolved from this checkout. Its delivery components view retains the scenario and HTTP ownership. The delivery Code view links the actual browser function to the serving fixture. Model, custom view and contract agree on declaration type, scope, path and symbol. The benchmark is an opt-in measurement harness outside delivery orchestration. The source validator and pinned offline render passed. The pinned handoff verified source declarations, graph coverage and cache replay. The original delivery/restart suite and the browser, HTTP, selection, late-response and scheduler checks passed together (15). The scheduler restart, stale source, changed owner, failed output and comparison checks passed (138). Pinned render, view scope and selected-work checks passed (3). First developer runs exposed script-only timing and locator mistakes, including automatic tab reload and cancelled held routes. The delayed real fetch and live review handshake address those failures. CI runs the lifecycle module in the recovery workflow.

### Delivery source navigation

Ran the real navigation fixture in a disposable copy of the existing
lifecycle-delivery parameterization. Reproduction: copy
`tests/war_room/test_architecture_browsing_browser_journey.py` to a temporary
Python file. Set its ROOT to Path.cwd() in the Task checkout. Prepend
`("delivery-scenario", "delivery", "delivery.browser", "test_progressive_plan_during_delivery")`
to the lifecycle-delivery node tuple and run that family alone with the repository
on PYTHONPATH. No tracked navigation tests or accepted artifacts are replaced.

The first shared-host render expired at its configured 180 s deadline and
Chromium timed out awaiting readiness. A fresh isolated checkout with unchanged
settings passed at fixture revision `4867e2814f00caba0474de8dde370f2327e4de4e`.
One ledger operation and one attempt. Cold 114.85 s, warm traversal 15.84 s.
The real browser followed context → containers → delivery components → delivery
Code, selected the browser Function, reloaded the deep link, opened its pinned
Python file at the declared symbol, checked provenance, and used Level up.
The same fixture visited the three existing delivery targets. Full system
context and container memberships stayed fixed. The fixture revision is local
to the source-only model checkout. Use the source hashes to reproduce it.

### Focused commands

From the candidate with this evidence applied, the main regression command was

```bash
python -m pytest -q tests/lifecycle/test_approval_to_rollup_scenario.py \
  tests/war_room/test_http_read.py::test_plan_content_is_independent \
  tests/war_room/test_plan_comparison.py::test_pinned_inventory_and_selected_work \
  tests/war_room/test_plan_viewer.py::test_registered_design_race_with_comment \
  tests/war_room/test_plan_viewer.py::test_direct_code_review \
  tests/workspace/test_c4_source.py::test_code_views_are_native_custom_views_with_component_scope \
  tests/workspace/test_c4_comparison.py::test_scheduler_serves_one_validated_combined_svg \
  tests/workspace/test_c4_scheduler.py::test_scheduler_bounds_active_plus_pending_and_retry_keeps_identity
```

Additional probes used the pinned render case in test_c4_render.py, the selected
preview case in test_plan_comparison.py, and the restart, ownership and stale
source groups in test_c4_scheduler.py and test_c4_source.py. One mistyped
scheduler selector collected no tests. The corrected command above exercised
the case. The supervised validation receipt binds the exact delivery revision.
No replay ledger, review evidence or published architecture snapshot was edited.

### Navigation and evidence boundaries

[Navigation log](navigation.log) retains the isolated pass and resource reads.
The lifecycle family asserts the revision and the presence of each requested
symbol in the pinned file. It does not assert line-level highlighting. The
architecture checkout is disposable. A new operation in that checkout is
independent of the failed operation in the first checkout. The restart tests
exercise ledger recovery separately.

The renderer failure ledger for the legacy ready run recorded
`timeout / bindings / Structurizr render exceeded its deadline`. The first
navigation run recorded the same deadline class. Under ordinary use the
current C4 cold path warrants an explicit wait budget and independent
confirmation by the diagram team. Route the initial-content outlier to the
initial-read team. The two-second target is scoped to the plan and comments.
A full Feature close decision and the forwarded/mobile checks belong to the
subsequent independent verification.

The first supervised run after the Feature documentation merge passed 14 cases
and failed the pre-existing 503 design race. On the first retry, the loading
label could appear before route.fetch returned. Switching files then cancelled
the old request, leaving the delayed response list empty. The test now signals
capture after verifying the real first body and waits for that event before
switching files. Both 200 and 503 cases and the lifecycle browser passed
together in the focused rerun (3 in 47.83 s). The product path and comparison
assertions are unchanged. This test synchronization change is confined to
tests/war_room/test_plan_viewer.py.
