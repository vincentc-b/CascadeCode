# Shared War Room visuals and architecture integration

## Scope, brief and provenance

Operate mode for engineering operators and maintainers. The surface is the
incumbent War Room board, plan, and architecture browser, using dark board
and system-themed plan palettes. Operators need exact evidence, visible
status and recovery, clear independent actions and continuity of keyboard
focus while projections refresh. The accepted brief and group ownership are
in the Feature plan. Reviewed the qualified F3 source baseline, browser and
independent reports at 99fb7d8c and the three final group reports in this
directory's siblings. Actual integrated source baseline is f7ac5df4 (including
the lazy board integration). The changes are confined to four owned CSS
files, the explicit visual document, owning architecture and this record.

Assigned UI adapter 1.0.0, SHA-256
dbd184f3ff571db7bdf9990aea2776a1e5f5d4ced8f7d7e9594aaee38115b4d3.
Role and design skill identities match the assigned frugal, software developer,
reviewer and design files (c8c4c01c, 8489b86e, 5cb37b69, dda709ad respectively).
Approved dependency manifest revision 1, informational package-review
acquisition limitation retained. Archive 4.13.16 at cd6468b3fa292d0c1625ebf275e0221d14858b77
and native 0.1.51+engine verified, with SHA-256
58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73 and
0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8.
Read the archived SKILL, shape, operate, critique/rubric, audit, craft-floor,
polish, layout, adapt and harden guidance. Shape uses the already confirmed
brief; layout and polish address hierarchy, reading and controls; adapt addresses
narrow and enlarged text; harden addresses visibility of feedback and focus.
Codex applies these references in a single context, with separate independent
verification assigned to 005. No native critique or audit verb, overlay,
external provider setup or live mutation.

[Native final](native-final.json) is the bounded Workspace runner on the
declared War Room template, product and explicit visual document with all four
actual styles as tokens. It records complete 25/25 valid scans in 13.53s,
one vendor directory exclusion, no findings or errors. The actual commands
include private staged cwd, offline env, context and lookup exit 0, staged
targetExists=true, marker Cascade War Room and lookup --panel #1a1d24.
Expected scratch-only design-md-dead-path diagnostic is recorded. The
visual-context application used actual colocated ProjectContext, byte-matched
staging, scratch candidate diff, and immediate validate_visual_destination.
Product SHA a640fbfd359b4c2acb4126ab287977b8a41353cb2417a8d71284ac7737dc3c76;
visual before 5b35ad6390243e3f2d4e17e554ffa0ba668e370984a374f19b30751d948333a2,
candidate and destination 88fc9cd742986333e736c3f751411d8b3a8e188c7f07a679ce119eec01daab50.
Root DESIGN, War Room DESIGN and the four model/contract files were hash
checked before and after the visual application; all matched. The separate
authorized architecture change followed. Source hashes for browser replay
and native scans identify the exact edited bytes; candidate commit adds the
work record. The intermediate native.json records the prior styling iteration.

## Coverage and dispositions

F1–F7 severity and D1/D2 warning references follow F3 and the group reports.
The following rows include all 25 owned static/template inputs; groups'
before/after state and functional evidence remains linked in their
[work-navigation](../work-navigation/REPORT.md),
[operator-panels](../operator-panels/REPORT.md), and
[architecture-browser](../architecture-browser/REPORT.md) reports. Direct
shared visual observations are from the JSON files in this record. The
preceding groups retain JS/markup ownership. Unchanged behaviors inherit the
scoped common style refinements.

| File(s) under cascade/war_room | Scenario / initial finding | Integrated disposition and evidence |
|---|---|---|
| static/war_room.css | P2 F5, F7; compact targets, muted failure and lost Close focus; raw board column codes | 32px shared control minimum, focus ring, semantic failure, readable labels, wrapped heading/actions; navigation-before/after, scale-after. |
| static/plan_viewer.css | P1 dark error and outdated warning contrast, P2 F6 retry, D1/D2 | Theme semantic colors, retry dimensions, focus, full borders for explicit review state and line-group cues; navigation-before/after and review-after. |
| static/dependency_review.css | P2 F1/F2 dense small text, summary, distant result | 14px body from 12.48px, 16px heading, 32px controls/disclosures, label target, 8px action gap, adjacent outlined feedback; panels-before/after and overlap-after. |
| static/architecture_tab.css | P2 long option overflow, target buttons and focus | Wrap toolbar/hint, constrain native selects and text, 32px controls; architecture-before/after. |
| static/war_room.js, static/index.html, templates/war_room.html | F5 provider, F7 board, shell, chat, settings | 001's current explicit pending/empty/error, focus and restore; shared styles used by ordinary page fixture. No host logic changes; index redirect unchanged. |
| static/plan_viewer.js, templates/plan_viewer.html | F6 missing Plan; paired review, approval and comparison | 001's retry/canonical mount retained, current and outdated thread states captured, compose/cancel exercised in both schemes. |
| static/board_focus.js, static/panel_resizing.js, static/backlog_priority_ui.js | Collapse, reorder, resize, focus | Existing behavior and control identity retained, common button size and enlarged reflow; focused responsive checks (exception below), inherited 001 keyboard/render evidence. |
| static/dependency_review_ui.js, static/dependency_status_ui.js | F1/F2/F3/F4; blocked, approval, retry, declaration | 002 prerequisite-first, adjacent status, current canonical read after overlap and exact submitted retry ID; shared sizes/focus; panels and overlap replay, dependency UI and API checks. |
| static/provider_recovery_dialog_ui.js, static/activation_dialog_ui.js, static/brief_defaults_ui.js | P2 inventory offline/loading and role selections | Real provider recovery dialog with focus, offline/ready/pending/refusal/success, shared controls/grid; scoped extended activation/settings and enlargement. |
| static/operator_decision_ui.js, static/open_reviews_pane.js, static/epic_close_review_ui.js | Exact authority, pending/read refusal and cancellation | 002 preserves authority and pending/disabled/feedback conventions. Review result focus and action dimensions captured in panels replay; other action checks from 002. |
| static/epic_plan_readiness_ui.js, static/feature_readiness_ui.js, static/audit_status_ui.js, static/branch_sync_ui.js | Readiness/read-only refresh, explicit audit, branch state | Extended replay includes readiness/health pending/admitted and activation refusal; common sizing and wrap; existing projections retained. |
| static/architecture_tab.js | P2 source, invalid link, branch/context, loading/refusal | 003 actual generation and link recovery; narrow synthetic source/pending/ready/refused and invalid-link, server-pinned journey evidence below. |
| static/vendor/marked.min.js, static/vendor/mermaid.min.js | Vendor exclusion | Unchanged Git bytes; rendered consumers in actual plan review and existing browser tests. |

The group fixtures take actual JS, CSS, templates and representative synthetic
data. In the navigation, review, architecture and extended runs source hashes
were checked against final source. The panel and overlap fixtures only use
plan/dependency styles and associated module files, unchanged since those
runs. All recorded screenshot hashes are retained in the JSON; selected images
are in screenshots/ with run prefix. The full original F3 browser fixture
was attempted and timed out at Exact installation binding in the integration;
it predates the changed shared renderer and canonical Plan field. Targeted
navigation, modular and expanded architecture fixtures completed; the ordinary
Plan GET contract is additionally covered by tests/war_room/test_plan_viewer.py.
Synthetic requests preserve the exercised payloads and no live authority or
provider behavior is inferred.

## Rendered assessment and measurements

Representative actual 1440×900 and 390×900 states were inspected before
and after; plan cases include both schemes. The review follows the baseline
rubric: explicit statuses and exact labels support recognition and control;
prerequisites, the separate approval/retry operations and adjacent result
reduce traversal. Long evidence remains necessarily dense. The larger
readable text and spacing increase vertical extent, with disclosures and
bounded output preserving access. Keyboard continuity, status visibility,
error recovery, hierarchy and theme consistency improved in the exercised
paths. The extended panel is still long on narrow displays; physical touch,
screen-reader speech, complete contrast across all states, live provider
concurrency and performance on slow devices remain outside the measurements.

| Observation | Before | Candidate |
|---|---|---|
| Plan 390 dark error body color on #121212 | #b00020, 2.56:1 | #ffb4a8, 11.01:1 |
| Plan light error on white | #b00020, 7.33:1 | same |
| Outdated warning dark on #121212 | #8a4b00, 2.75:1 | #fbbf24, 11.22:1; light #8a4b00 on white 6.80:1 |
| Retry Plan width × height | 76.75 × 21px | 104.98 × 37.19px |
| Retry Board height | 19px | 32px |
| Provider Close at 390 | 21.8 × 92px; no outline | ~32 × 32px; 2px #6ea8fe outline |
| Dependency disclosure / Retry | 19.97px / 26.59px | 32px / 32.59px; 8px action gap |
| Dependency body / checkbox | 12.48px / 13px | 14px / 18px, enclosing 32px selection label |
| Dependency focused result | native 1px focus | 2px visible host focus, bordered adjacent feedback |
| Architecture expanded options width at 390 | 422px document | 390px document for all ten narrow observations |
| 200% root text enlargement, provider dialog | 1440 document 1640px and dialog content 1062/758px; narrow dialog 535/318px | 1440 and 390 document widths; dialog content 758/758 and 318/318px |
| Reduced motion | comment gutter transition 120ms in source | 0s computed at both sizes/themes; toggle transitions disabled by CSS |
| 200% root text enlargement, missing Plan and successful retry | baseline density | both widths and themes fit, retry keyboard operable and gutter focus accessible |

Contrast calculated using relative luminance of recorded rendered foreground
and backgrounds; limited to named instances. Focus colors on dark board
panel and white measure 6.98:1 and 4.63:1. Compact 32px controls improve target
size while preserving density; no target-size exception or conformance
determination is claimed. Root font doubling is an actual rendered CSS text
enlargement probe, not a full browser chrome zoom or OS text setting. A first
enlargement replay exposed overflow; wrapping dialog headings/actions, bounding
role selectors, and a container-query reflow for the board resolved the
measured overflow. The first probe generated Playwright cancellation diagnostics
on held inventory when closing; [final probe](scale-final.json) releases the
read before Escape and reproduced the same fitted widths without diagnostics.
D1 semantic thread and D2 compose were inspected in current/outdated and
both palettes. Full 1px theme focus/warning borders keep the distinct labels
and anchor while eliminating isolated accents; no rule suppression. The
audit's zero findings are an advisory detector result with limited raw
template and JS-created DOM coverage.

## Architecture reconciliation and review

Reviewed root DESIGN at 0e0435fa1, owning War Room DESIGN at proposal
203a0387 and actual candidate, explicit UI-DESIGN, model/views and source
contract. Updated REQ-WARROOM-PRESENTATION-001's linked implementation and
DEC-WARROOM-PRESENTATION-001's flow without delivery attribution in designs.
Parent boundaries and mappings are consistent. No new data store,
deployment, runtime isolation or authorization.

| Level / view | Actual source / disposition |
|---|---|
| cascade-landscape, cascade-context | Same people, Cascade, repository and providers. No boundary change. |
| cascade-containers | Same browser/API, service and Git/render storage. No new process or persistent state. |
| cascade-war-room-components | Dashboard, architecture browser, diagram review and HTTP remain their existing component owners. |
| cascade-dashboard-code | Existing loadBoardView, reportBoardLoadFailure, bootstrapPlanViewer, changeProviderRecovery, updateProviderRecoveryDialogState, renderInto and runAction; add reportBoardLoaded, refreshBoard, initDependencyReviewChrome, applyReadinessToPlanBar, settleAction, reconcile, readProjection, retireRequestId, WarRoomRequestHandler._handle_doc_with_snapshot and work_doc_to_dict. All native Function/Method metadata, path, source symbol and parent checked. Relationships trace wrapper failure/success, shared mount and readiness callback, canonical GET/router/metadata, settle/reconcile/read, acknowledged exact retry retirement. |
| cascade-architecture-browser-code | createController, loadSnapshot, renderTargetDetail, openDocumentResource; describe context generation/focus and requested-link retention; add snapshot-load → snapshot_projection. Retain pinned resource_bytes collaboration. |
| cascade-diagram-review-code | initPairedC4Review, createPairedNavigation, createSemanticC4Viewer anchor comparison/navigation and viewport ownership; same source and caller relationships. |
| cascade-war-room-http-code | handle_ping_team, handle_installation_approval in dependency_routes.py still enforce exact request identity and independent receipt/continuation; review/action route anchors retained. No changes to authority. |
| Supplementary behavior | Owning DESIGN now explains single result, pending overlapping actions, read-only canonical reconciliation after all settle, host-generation/attachment discard, failed read and retry, exact submitted key/ID retirement, Plan/Board shared serialization, linked architecture retry and preview focus. |

Source contract validates 582 elements, 796 relationships, 25 views. Bounded
offline Structurizr validate exited 0. Existing supported local full renderer
and source contract tests passed (133 checks in 119.24s); these verify rendered
native Code coverage through each owner, actual declaration kinds, immutable
bounds, stale source/changed owner rejection and warm cache reuse. No accepted
snapshot modified. [Actual Code replay](code-after.json) ran the production server and Chromium
against the full candidate model and source copied to a temporary repository,
at pinned fixture revision 876b728c280636dd5cbbf359f1ba5d301d065d96. Cold snapshot readiness
112.00s; warm traversal 44.29s including
preview reads, reload, and Level up. Context → containers → War Room
components → Code reached all four affected views, opened seven pinned source
declarations and restored the reconcile deep link across reload. One render
operation, one attempt, original renderer settings. The first probe used an
incorrect comparison semantic ID and timed out after successfully reaching
Dashboard and Architecture Browser; corrected to element.code.code-review-pair
and repeated with a fresh fixture. The final model hashes match the candidate.
The successful fixture emitted unrelated room-settings/transcript/cancellation
read failures and transient architecture context 503/BrokenPipe during navigation;
asserted source previews, round trips and one-operation ledger still passed.
Independent 005 should repeat this proof, failure/refusal and split-layout
checks on the delivered revision.

## Test and reproduction record

Preliminary focused Plan/dependency/provider/responsive suite returned
22 passed and one pre-existing narrow-shell failure. The test asserts Refresh
is visible within a closed Open Reviews disclosure on the lazy-board merged
baseline. All its geometry assertions pass. Reproduced in isolation; the
baseline HTML and CSS explicitly hide collapsed children. Routed to Feature
owner with durable request task_067_004_004:responsive-lazy-open-reviews for the
test/host owner. Remaining responsive tests passed (5). [Disclosure replay](disclosure.json)
confirmed the baseline Refresh is hidden until its summary is opened, and
current keyboard Enter opens it at 720px without document overflow. Scope cannot change
another group's template/test. Earlier group broad provider-preflight errors
and timeout remain recorded in their reports; no claim of broad suite success.

Reproduction uses fresh output directories and existing approved tools:

```sh
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/work-navigation/replay.py /tmp/shared-navigation
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/work-navigation/replay.py /tmp/shared-review --review-only
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/operator-panels/replay.py working /tmp/shared-panels
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/operator-panels/extended.py working /tmp/shared-extended
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/operator-panels/f3_replay.py working /tmp/shared-overlap
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/architecture-browser/replay.py /tmp/shared-architecture --after
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/shared-visuals/scale_replay.py /tmp/shared-scale
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/shared-visuals/code_replay.py /tmp/shared-actual-code
```

Native replay command, scope, hashes, cwd and all outputs are captured in
native-final.json. The final supervised scoped validation runs on the committed
tree; its result is recorded by the Task lifecycle.
