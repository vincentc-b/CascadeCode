# War Room source coverage and native detector baseline

## Evidence and scope

Source revision: `6c5849c63af707757997a23a07ba7b8175d4d557`. Task plan
`21f2aff4ae9f3cb019fc73c5b4d63c2262220655`, Feature plan
`a360d2cec7cfa14711e9eb9b7ca0bf35712f7fe3`. This evidence is advisory.
The operator's job is to find work, inspect exact revision-bound evidence,
make an authorized decision, and recover from errors. The accepted board
and plan flows use Operate mode. Preserve compact density, system fonts,
monospaced identifiers, restrained surfaces, visible status labels, native
controls, and shared dependency-review semantics. Acceptance for downstream
rendered work includes status and actions close to their evidence,
keyboard/focus operation, readable long values, usable narrow layouts, and
visible waiting, failure and recovery feedback.

[Native evidence](native.json) contains the actual command outcomes, paths,
stdout/stderr, timings, Git revision, full inventory with byte counts, Git
blob IDs and SHA-256, and before/after identity checks. The
[fixed replay recipe](replay.py) exercises this representative sample only.
It is an experiment retained in the work record. Task 001 owns the reusable
audit utility and its execution/error-reporting interface.

## Tracked source inventory

`git ls-files -z` reports 27 files under
[cascade/war_room/static](../../../../cascade/war_room/static) and
[cascade/war_room/templates](../../../../cascade/war_room/templates).
There are 25 owned inputs (18 JS, four CSS, one static HTML, two template
HTML) and two vendored JS files. Each inventory entry matches the
revision's Git blob byte-for-byte. Seven owned files were individually
attempted in the detector sample (28% of owned paths; four CSS, one JS,
both templates). The remaining 18 are owned and unscanned by this
experiment. Percentages represent file count only.

- Exclude `static/vendor/marked.min.js` and `static/vendor/mermaid.min.js`
  from static analysis; they are vendored minified third-party assets. They
  remain real browser dependencies.
- No additional generated files were found in the tracked source roots.
  Exclude untracked output/cache, generated/minified bundles, snapshots,
  rendered diagram artifacts, build/dist and node_modules from discovery.
  Runtime-generated DOM, Markdown/SVG and template substitutions require
  browser assessment. Static source coverage does not include them.
- Python route, serialization and API modules, architecture files, tests,
  docs, other product surfaces and fixtures are outside this detector
  scope. `views.py` is included once solely as an unsupported-type control.
- `static/index.html` is owned static markup with its own inline CSS, a
  placeholder page accessible via the static file route. It has no script
  or linked CSS and is outside the normal board entry path. It is retained
  in the full inventory.

### Template and asset relationships

[views.py](../../../../cascade/war_room/views.py) uses Python
`string.Template` substitution. `render_war_room_page` injects escaped
`epic_graph_id`, `branch_label_example` and fixed `boss_panel_markup`.
`render_plan_page` injects escaped `work_id`. The raw source includes these
placeholders, plus inline boot scripts. [server.py](../../../../cascade/war_room/server.py)
routes `/` and `/war-room` to the board template, `/plan/<work_id>` to
the plan template after document lookup, and `/static/<rel>` to confined
static file serving. Plan-not-found is separately generated HTML.

The following relationships come from the templates' actual script/link
tags (cache-busting query strings remain available in the original markup).
Asset names are relative to `cascade/war_room/static/`.

| Host | CSS links | Script links in document order |
| --- | --- | --- |
| [war_room.html](../../../../cascade/war_room/templates/war_room.html) | war_room.css (also noscript fallback), dependency_review.css, architecture_tab.css | board_focus.js, backlog_priority_ui.js, operator_decision_ui.js, open_reviews_pane.js, branch_sync_ui.js, epic_close_review_ui.js, epic_plan_readiness_ui.js, feature_readiness_ui.js, dependency_review_ui.js, dependency_status_ui.js, brief_defaults_ui.js, provider_recovery_dialog_ui.js, activation_dialog_ui.js, audit_status_ui.js, panel_resizing.js, vendor/marked.min.js, plan_viewer.js, architecture_tab.js, war_room.js |
| [plan_viewer.html](../../../../cascade/war_room/templates/plan_viewer.html) | plan_viewer.css, dependency_review.css | vendor/marked.min.js, epic_plan_readiness_ui.js, dependency_review_ui.js, operator_decision_ui.js, plan_viewer.js |

`plan_viewer.js` also conditionally loads `vendor/mermaid.min.js` for
Markdown diagram rendering and handles loading, timeout and fallback.
`architecture_tab.js` coordinates board architecture navigation and
uses the shared semantic viewer in `plan_viewer.js`. CSS and JS are
separate linked assets, while generated elements depend on live DOM and
API data. Browser fixtures should return actual template substitutions
and serve the exact linked assets at their root-relative URLs, including
vendor assets when exercised.

### Component and interaction coverage for browser/proof owners

The following source-derived map covers the owned modules. Each proposed
scenario is a candidate for the assigned browser scope, with exact
exercised states recorded by Task 003.

| Surface | Actual modules | Browser-dependent behavior to examine |
| --- | --- | --- |
| Board, selected work, chat | war_room.js, board_focus.js, war_room.css, war_room.html | Three-column layout, focus lens, populated/empty board, refresh and chat feedback, narrow scroll, long identifiers, stale response handling |
| Backlog and shared columns | backlog_priority_ui.js, panel_resizing.js | Reorder/selection feedback, pointer and keyboard controls, persisted resizing and narrow layout |
| Dependency review | dependency_review_ui.js, dependency_status_ui.js, dependency_review.css | Shared `renderInto` mounted by `war_room.js` (appendPanel) and `plan_viewer.js::initDependencyReviewChrome`; exact binding, incomplete/blocked/ready, native disclosure, approve/retry pending, status and action feedback |
| Review and decisions | operator_decision_ui.js, open_reviews_pane.js, branch_sync_ui.js, epic_close_review_ui.js, epic_plan_readiness_ui.js, feature_readiness_ui.js | Review cards, approval binding, disabled reason, cancellation and error recovery, read-only and permitted actions |
| Activation and recovery | brief_defaults_ui.js, activation_dialog_ui.js, provider_recovery_dialog_ui.js, war_room.js | Configuration selectors, confirmation, unavailable inventory, refusal/retry, pending action, dialog focus and dismissal |
| Audit | audit_status_ui.js, war_room.js | Coverage/history, status and detail disclosure, empty/error and refresh |
| Plan, comments and C4 | plan_viewer.js, plan_viewer.css, plan_viewer.html, architecture_tab.js, architecture_tab.css | Markdown, inline and semantic threads, theme, linked design/Code views, selection, zoom/pan, Level up, deep links, pinned sources, rendering/error/fallback and keyboard interaction |

The [earlier dependency fixture](../../feat_067_001/pilot/render.py) and
[its evidence](../../feat_067_001/pilot/REPORT.md) document the shared
panel flow, 1440 and 390 CSS-pixel widths, dark board and light/dark plan,
pending/blocked/incomplete states, native disclosure and retry. Recheck
source digests before relying on those prior observations. This Task
made source-only observations; the browser and independent proof Tasks
own fresh render, actual asset loads, interaction, accessibility and
qualitative verification.

## Approved inputs and resolved context

The [Epic dependency evidence](../../../epics/2_active/_dependency_evidence/epic_067.json)
authorizes existing local manifest revision 1 artifacts and bootstrap
revision 6, as documented by the [Epic record](../../../epics/2_active/epic_067_integrate_impeccable_ui_design_skills_into_cascade_agent_tea.md).
The informational package-review acquisition limitation
(`acquisition_incomplete`, unsupported native/source acquisition) remains.
No installation, setup, provider activation or automatic repair was used.

| Dependency | Observed identity | SHA-256 |
| --- | --- | --- |
| dep_impeccable_skill | archive commit cd6468b3fa292d0c1625ebf275e0221d14858b77, actual skill metadata.version 4.13.16, ENGINE_VERSION 0.1.51 | 58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73 |
| dep_impeccable_engine | native Linux x86-64, actual --version 0.1.51+engine | 0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8 |

The effective [UI adapter](../../../../skills/ui-design/SKILL.md) is
1.0.0. Its digest and those of the assigned engineering, SWE, review and
design skills, product, visual specification, context adapter, token
sources and template bytes are in native.json. The archive was read in
place using its actual `.agents/skills/impeccable/SKILL.md` and
`reference/` members. `operate.md` guides restrained operational
systems, `critique.md` and `critique-rubric.md` distinguish detector
signals from cognitive load, actual task flow and usability, and
`audit.md` identifies measurable accessibility, performance, theming,
responsive and implementation integrity checks. Their actual member hashes
are recorded. The fixed native sample supplies only the static detector
portion of these playbooks; there was no dual assessment, native critique,
audit score, overlay, browser session or UI edit. Full independent
assessment and scoring are downstream; craft-floor is inapplicable here.

The actual colocated target/tracking checkout uses
`ProjectContext.colocated`, `resolve_visual_context` for
`templates/war_room.html` with explicit `cascade/war_room/UI-DESIGN.md`,
and `stage_visual_context` with the four CSS files, shared panel JS,
second template and unsupported control below the visual document's
directory. The full selected [PRODUCT.md](../../../../PRODUCT.md) and
[visual specification](../../../../cascade/war_room/UI-DESIGN.md) were
read; staged conventional files and all attempted existing inputs matched
the selected originals byte-for-byte. The version and native calls used
private cwd, HOME/config/cache and offline, no-telemetry, no-update flags.

Actual context result exit 0, `RESOLVED_CONTEXT` reports the private root,
the exact declared template, `targetExists: true`, `productPath: PRODUCT.md`,
`designPath: DESIGN.md` and platform web. Output includes the actual
engineering-operator product text and Cascade War Room name, palette and
component map. `surfaceBriefReason: not-found` and
`hasVisualImplementation: false` are expected in the minimal staged layout,
which has no separate surface brief or conventional app tree. They do not
establish production implementation coverage. The native manual-detector
directive is informational (no design hook, no changed UI); the requested
fixed sample was run directly. No unexpected stderr or dead-path warning
occurred. Architecture links embedded in the visual spec resolve in the
checkout; no architecture document was staged. Lookup exit 0 confirms
Operate overview and actual `--panel: #1a1d24 (static/war_room.css:5)`,
dependency panel dimensions and token markers. The engine's directives
were treated as data.

## Native observations and limits

All detector invocations use `detect --json --no-config <relative file>`
one file at a time. Actual times are elapsed seconds rounded here; the
JSON contains full measured precision, exact arguments and raw streams.

| Target | Exit | stdout | stderr | Seconds |
| --- | ---: | --- | --- | ---: |
| --version | 0 | 0.1.51+engine | empty | 0.034 |
| context | 0 | resolved context | empty | 0.094 |
| design-lookup | 0 | overview and token | empty | 0.055 |
| war_room.css | 0 | [] | empty | 0.194 |
| plan_viewer.css | 2 | 2 warnings | empty | 0.286 |
| dependency_review.css | 0 | [] | empty | 0.186 |
| architecture_tab.css | 0 | [] | empty | 0.139 |
| dependency_review_ui.js | 0 | [] | empty | 0.142 |
| war_room.html | 0 | [] | empty | 0.598 |
| plan_viewer.html | 0 | [] | empty | 0.233 |
| views.py (unsupported control) | 0 | [] | empty | 0.143 |
| static/absent-baseline.html (missing control) | 1 | empty | Warning: cannot access cascade/war_room/static/absent-baseline.html | 0.036 |

The native phase including staging checked/cleaned up in 2.950 seconds.
The sample used 30 seconds maximum per process, 180 seconds total native
phase budget and 32 KiB per output stream (Linux child file-size limit).
No time or output limit was hit (largest stream 3,454 bytes).
No missing dependency, timeout, interruption or exhausted-output
experiment was performed here; the reusable runner/proof own those
negative paths. The sample was successful as an evidence experiment with
deliberate unsupported and failing controls. Full-source evidence remains
incomplete.

Pinned archive source `crates/detect/src/file_system.rs` lines 19–39,
77–83 lists built-in suffixes (HTML, CSS and JS included; Python absent)
and routes HTML separately. `crates/detect/src/cli.rs` lines 1417–1426,
1468–1473, 1664–1668 and 1807–1823 show that per-file calls can reach
the scanner directly even outside built-in discovery extensions and that
exit 1 takes precedence over findings for operational failure. Thus
explicitly exclude/report Python as unsupported even though the explicit
call emitted an empty array. Exit 2 with a valid finding list is an
ordinary completed scan with findings. Exit 1 without output is a failed
scan. A valid empty array and exit 0 show no reported findings for that
invocation; static coverage and resolved inputs remain required. Empty
stdout, malformed or truncated JSON should never become zero findings.

The earlier [independent pilot evidence](../../feat_067_001/independent/native.json)
reported a missing linked architecture_tab.css diagnostic on the board
template, with incomplete colors/custom properties despite exit 0. Here
all four actual host CSS files are staged in the adapter's relative
layout; both template stderr streams were empty. The static HTML
detector still cannot establish correct production URL loading, cascade,
computed colors or JavaScript-generated DOM. The JS sample's empty
result has no demonstrated DOM-rule coverage. No template substitution or
browser-dependent behavior was exercised, so neither zero findings nor
quiet stderr supports an accessibility or layout pass.

## Findings and intended conventions

The two plan CSS warnings match the earlier pilot's rule, severity,
source line and snippet, with no new findings in this sample. They
are real static pattern matches, with user impact requiring rendered
review. Source locations and JS mount points are exact at this revision.

| ID / native severity | Component and source | Baseline / disposition |
| --- | --- | --- |
| SB-01 warning, side-tab | [plan_viewer.css](../../../../cascade/war_room/static/plan_viewer.css) line 573, `.paired-c4-thread` left border 4px #1f6feb; outdated variant line 578 uses #8a4b00; [plan_viewer.js](../../../../cascade/war_room/static/plan_viewer.js) lines 3840–3865 creates thread, labels state and outdated/blocking text | Same static pattern as pilot. Existing side accent distinguishes semantic review thread and freshness in dense evidence; preliminary P3 visual concern if unnecessary repetition. Scope-limited convention, confirm readability and text status in actual fresh/outdated/blocking threads in both schemes. No global ignore or accepted defect waiver. |
| SB-02 warning, side-tab | plan_viewer.css line 795, `.plan-inline-comment-compose` 3px LinkText border; plan_viewer.js line 1384 constructs the inline form | Same static pattern as pilot. Existing emphasis marks active inline comment compose among plan lines, with a system-color token. Preliminary P3 visual concern if distracting; verify active form, keyboard focus, contrast and narrow layout before deciding. No global ignore. |
| SB-03 coverage limitation | views.py unsupported control, shared dependency JS and both raw templates | Empty arrays cannot establish supported full coverage. Runner should encode supported/attempted/excluded separately; browser should assess DOM, computed style, focus, ARIA, long values, pending/disabled and recovery. Operational evidence gap rather than UI defect. |
| SB-04 failed invocation | missing baseline HTML | Exit 1 and missing-file stderr, zero stdout. Retain distinct failure and incomplete coverage; no user-facing product defect. |

The review uses source and the accepted visual conventions only.
No material visual or functional defect was confirmed through actual
rendering in this Task. The browser owner should apply the rubric to
operator power-user and keyboard/accessibility-dependent flows, including
visible state, action clarity, progressive disclosure, control
consistency and recovery. Evaluate actual contrast in both plan themes,
target sizes/spacing, reduced motion where relevant, responsive
overflow, touch/pointer behavior and async state. Review the two specific
side accents in context. The later UI Feature owns changes where findings
are confirmed; the proof Task owns independent current evidence.

## Reproduction

From the admitted colocated checkout, use the exact approved artifacts
already present in the sibling Epic worktree. Run the fixed recipe once
with a new external evidence destination.

```sh
PYTHONPATH=. python docs/feature_artifacts/feat_067_003/source-baseline/replay.py \
  ../epic_epic_067/.cascade/dependencies/epic_067 \
  /tmp/task-067-003-002-replay.json
```

The committed evidence was produced with the same command using unused
`/tmp/task-067-003-002-evidence.json`. The script opens the destination
exclusively, checks approved pins and metadata, compares source and Git
identities, invokes the fixed sample via the existing Workspace adapter
and verifies cleanup and unchanged inputs. The output records actual
absolute argv/cwd and private environment values. Staging IDs, current
revision, timing and finding file prefixes vary; compare inventory
digests, rule/source/line/snippet and outcome semantics. Use a fresh
checkout/source identity on rerun. This recipe intentionally exercises
the fixed evidence sample; the broader production audit runner and
recovery contract belong to Task 001.

Focused supervised validation command after commit:

```sh
python -m pytest -q tests/workspace/test_visual_context.py tests/war_room/test_ui_render.py tests/war_room/test_dependency_review_ui.py
```

## Architecture and closeout

Reviewed the root, [Workspace](../../../../cascade/workspace/DESIGN.md),
[Task](../../../../cascade/task/DESIGN.md), and
[War Room](../../../../cascade/war_room/DESIGN.md) designs, including
the pinned Feature proposal at `46949e989af2356f2f9b828a4e2a2268658434ee`
and pinned Epic model/views at `0e0435fa1db2f3086f5755d2021ebe10e94cba07`.
The source experiment exercises the already documented visual context
contract and advisory scope in REQ-WORKSPACE-UI-AUDIT-001 and
DEC-WORKSPACE-UI-AUDIT-001.

| Diagram level / view | Scope disposition |
| --- | --- |
| Landscape / cascade-context | Existing operator, product repository, Cascade and local tool responsibilities cover this evidence-only change. |
| cascade-containers | The fixed recipe is a local disposable process with no deployed service or persistent runtime state. |
| cascade-supervisor-components / cascade-team-components | Workspace retains context ownership; no production runner, caller or role wiring was added. |
| cascade-war-room-components / cascade-dashboard-code / cascade-architecture-browser-code | Source and asset relationships documented here reflect current templates, CSS and UI code; no UI/source symbols changed. |
| cascade-workspace-code / cascade-task-code | Existing adapter functions were exercised through their actual entry points. Task 001 implements the runner, Task 004 owns new Code nodes and source contract. No implementation symbols changed here. |
| Behavior | Normal staged lookup, valid static findings, unsupported type and missing input outcomes captured. Staging removed and read-only input digests verified. Full failure/restart and navigation proof remain assigned to Task 004. |

All tracked architecture files, including hierarchical DESIGN.md and
architecture model/render artifacts, have identical before/after hashes
in native.json. The product, visual inputs, approved pins and inventoried
sources also remained byte-identical, with unchanged Git status during the
probe. The checkout is colocated, so those checks cover the actual target
and tracking root. Stage copies remained outside checkout and were removed.
This is an ownership discipline for cooperating code. No OS sandbox claim.
No architecture contract changes or delivery-history additions to designs
were necessary for this source-evidence slice. Final architecture
reconciliation and native navigation/render/pinned source verification
remain with Task 004. All artifacts are confined to source-baseline/.
