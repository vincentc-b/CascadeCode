# Work navigation and plan experience

## Brief and evidence provenance

Task 001 owns the board, shell, chat, and plan hosts in Feature 067-004. The confirmed
audience is engineering operators and maintainers. Operate mode, existing fixed
dark board and system-themed plan, native decision controls, exact revision and
authority evidence, and local presentation state guide the refinement. The
primary flow is locate work, inspect evidence, choose an authorized action, and
follow pending/result/recovery. The accepted brief includes narrow and desktop
layouts, visible keyboard continuity and meaningful status. No new dependencies,
provider setup, production requests, or CSS ownership changes.

Effective provider codex (assigned gpt-6.2-sol, medium); degraded single-context
critique and audit by the implementer. Independent verification belongs to
Task 005. Applied the assigned frugal engineering, software developer, reviewer,
design and UI adapter playbooks. The baseline checkout was
1231e0807978a7a71314ae58612746081040f45b; git diff against 99fb7d8c over static
and template inputs was empty. Read the qualified
[baseline](../../feat_067_003/source-baseline/REPORT.md),
[browser](../../feat_067_003/browser/REPORT.md) and
[independent](../../feat_067_003/independent/REPORT.md) reports and retained
screenshots. Fresh baseline desktop screenshots are in screenshots/before-*.
The initial full replay hit a detached dependency panel during its screenshot.
The second targeted baseline reached board/provider/plan error states at 1440px.
A later pristine-byte replay failed the provider return-focus assertion at
1440px after a successful mutation fixture. Fresh narrow baseline loading and
error captures at 390px in both plan themes are in [before-narrow.json](before-narrow.json).
The same chat-history fixture ran on pristine HEAD bytes at both widths
([before-chat.json](before-chat.json)); polling left focus on BODY in both.
These before runs copied the tracked assets and templates from HEAD into an
external temporary directory and used the production render functions with
those template paths; per-input digests record the exact baseline bytes.
Remaining before states use the qualified baseline with identical product bytes.

Explicit visual context uses [PRODUCT.md](../../../../PRODUCT.md),
[UI-DESIGN.md](../../../../cascade/war_room/UI-DESIGN.md), the War Room template
and war_room.css / plan_viewer.css tokens. Adapter 1.0.0, SHA-256
dbd184f3ff571db7bdf9990aea2776a1e5f5d4ced8f7d7e9594aaee38115b4d3.
Product SHA-256 a640fbfd359b4c2acb4126ab287977b8a41353cb2417a8d71284ac7737dc3c76;
visual SHA-256 5b35ad6390243e3f2d4e17e554ffa0ba668e370984a374f19b30751d948333a2.
Native archive and executable verified at the registered Epic-local dependency
location. Archive SHA-256 58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73;
engine SHA-256 0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8.
ENGINE_VERSION 0.1.51, executable 0.1.51+engine, archived skill 4.13.16,
commit cd6468b3fa292d0c1625ebf275e0221d14858b77. Informational package-review
acquisition remains incomplete as recorded in the approved manifest.

Archive members read in place (under .agents/skills/impeccable), SHA-256:

| Member | Hash |
|---|---|
| SKILL.md | 13a9adb502237d409e1341df034d020df6206bd44f6879d80b4ded48d751d20b |
| reference/shape.md | e037e5165c316255fde107dadfbdd34aaf9064941c751a066bf57014d48e2317 |
| reference/operate.md | 66db3c97508195074f8dbaee1bf964dc69424c99d3d0ac2b65bc8ceac966e37f |
| reference/critique.md | c2701c41d54fe44de34d0abf083a34695e587a14ac74111f4bd3ef48ab883aa1 |
| reference/critique-rubric.md | ba070404e3f61c62b40c25a5d096b803825408de12a0fbb559b1587c89692866 |
| reference/audit.md | 1e62235cf69a81b2e759b0e9c225d593045b49d43a08d1c20e0099a47f0ddaf9 |
| reference/polish.md | e5f14064b59379f7c1fe1939485806342108b055f79c1fd1eda49516f8f4389c |
| reference/clarify.md | 173dd66abe65633910dcb04a51f40d6ff2a793f87088f022a02fc4cad24dd133 |
| reference/harden.md | 4167eb7fc456cdfe09ff0ac2dbcb5e59cee57e590137aab6cc8ec08aafb6d775 |
| reference/craft-floor.md | af89bf8e7209a4b35dec426ccab416cab543bd84740b729c42c10e309a6999bc |

Shape follows the approved brief; critique evaluated keyboard operator and
experienced maintainer walkthroughs before the post-change detector synthesis
(prior F/D findings were known). Harden/clarify applied to observable read errors,
empty state and focus losses, polish reviewed consistent controls and copy.
Craft-floor read before edits. No native critique/audit verb or upstream
installation, interview, session storage or generation. The Workspace native
runner performs resolve/stage with byte comparison, private scratch HOME/config/
cache, offline flags, bounded context and lookup. See [native before](native-before.json)
and [native final](native-final.json) for exact argv/cwd, exit, SHA-256, results
and diagnostics. Both returned complete, 25/25 valid results with the panel
lookup `--panel: #1a1d24`. RESOLVED_CONTEXT identified targetExists true,
the staged template, PRODUCT.md, DESIGN.md and Cascade War Room marker. The
expected design-md-dead-path arises from the unstaged architecture link.
The implementation-directory heuristic reports false. The source detector
returned only the two existing plan side-tab warnings; it has limited coverage
of dynamic JS DOM code. Source-level guidance and rendered browser observations
are separate evidence.

## Coverage and findings

All files in the assigned surface group are covered below. Measurements use
production template renderers and static assets in qualified offline Playwright
interception; browser width 1440 or 390, height 900. JSON contains each request
and observation, delivery source hashes, screenshot hashes and elapsed time.
The fixture rejects external destinations and unscripted mutations.
Baseline comparisons and focused existing tests supplement sampled states.

| File and flow | Initial finding and severity | Disposition and evidence |
|---|---|---|
| war_room.js / templates/war_room.html, board initial load, empty, error and retry (F7) | P2 blank lanes could mean loading or empty; prior failure toast persisted without actionable retry | Explicit initial status, failure with last-loaded qualifier, retry shares in-flight GET, actual empty state and focus to board heading on recovery. Both viewport widths, 503 then 200, Enter key, no board rows. No document horizontal overflow. |
| war_room.js / board_focus.js, backlog/active/merged/attention/filter/focus | P2 periodic DOM replacement loses action focus; raw machine lane labels | Restore a uniquely matching focused row action when the previous DOM node disappears. Existing specialized operator request/backlog restoration takes precedence. Existing lens/collapse/priority semantics and attention meaning retained. Browser provider return-focus and existing board focus/refresh-race checks; full populated all-lanes keyboard traversal remains for integrated proof. Shared label request below. |
| backlog_priority_ui.js, reorder | No material scoped logic gap identified in pinned source | Existing mouse reorder and Move up/Move down alternatives, authoritative projection and pending handling preserved; targeted responsive and UI render case suites. Shared target dimensions remain with stylesheet owner. |
| panel_resizing.js / shell markup | P2 density on narrow screens; existing layout collapses and keyboard separators | Retain settings, stored sizes and resizer behavior; existing responsive browser and panel interaction cases. No change to gesture semantics. Physical touch and interrupted gestures unverified in this replay. |
| war_room.js / war_room.html, live/historical chat | P2 polling rebuild loses focused message and jumps history to bottom | Identity-based focus restoration, retain history scroll except latest load or at-bottom unfocused history, empty history status, persistent accessible compose name. Actual 15 long synthetic messages plus poll append in both widths; focus on message 0 and scrollTop 0 remained, disabled compose observed. Existing chat poll routing covers stale graph response. Live attach/send and older-history mutation not exercised in this offline replay. |
| war_room.js / war_room.html provider host (F5) | P2 refresh and submit displaced focus to BODY, Close computed outline none | Focus current status during pending, restore exact role/kind selects and remedy by label when reconstructed, return to retry/submit on result or refusal and originating board action on success. Offline 503, inventory retry, 409 then success; identical provider/model/reasoning/Flex payload twice and confirmed Escape cannot dismiss pending. Both viewport widths. Close outline is still absent, routed below. |
| war_room.html shell brief/settings/toasts | P3 brief dialog lacked accessible name, toast announcements absent | Name/describe brief dialog, announce toast additions, retain settings and action wiring. Existing brief flex browser flow, render and recovery tests. Synthetic chat fixture displays settings and long paths; settings write and actual toast announcement not measured. |
| plan_viewer.js / templates/plan_viewer.html, load/retry (F6) | P2 missing plan 404 gave no explicit retry and heading appeared pending | Alert message names error and retry, header identifies unavailable plan, Retry plan reloads same URL. Full-page reload disposes partial bootstrap and preserves existing request and comparison context. Enter retry 404→200 with actual markdown rendered at both widths/themes. |
| plan_viewer.js / template, plan markdown/threads/approval | D2 P3 line-anchored compose has 3px side accent; no material interaction gap in sampled current compose | Actual inline textarea and Cancel at both widths/themes retain exact section and lines. Existing inline, plan viewer, readiness and approval integration cases cover authority. No action payload or comment scope changes. |
| plan_viewer.js paired document/C4 | D1 P3 current semantic thread side accent; P1 dark outdated text contrast | Current and outdated threads rendered with explicit open/blocking/freshness, exact revision, original source/diff and outdated blocking explanation. At 390 width current/outdated cards are 316px, scrollWidth 311; compose 322/318. Preserve semantic selection and saved viewport code and paired comparison tests; real pinned artifact navigation and review approval not exercised by this synthetic empty-view fixture. Shared visual change needed below. |
| static/index.html | Legacy placeholder is not the server-rendered /war-room entry point; no scoped user flow | No change; /war-room is rendered via views.render_war_room_page and actual assets; no new fallback entry point. |

The before board loading capture displays only lanes and help, while the final
capture displays Loading board… in the panel, then error/retry and true empty
state. The final board/provider/error replay [browser.json](browser.json) completed
eight cases with 30 screenshot hashes in 37.1 seconds. The chat replay
[chat.json](chat.json) completed two cases in 16.2 seconds. The populated
plan review replay initially timed out waiting for a line-comment control in
one narrow case; separate complete [desktop](review-desktop.json) and
[narrow](review-narrow.json) reruns reproduced both themes. All final capture
source digests match the delivered product bytes. The plan reload naturally
returns focus to BODY as a new page. The after provider pending focus is the named status element (auto 1px
outline), refusal focus is btn-submit-provider-recovery (auto 1px), and ready
focus returns to Refresh provider inventory. Plan missing error has Retry plan,
and retry success renders the markdown. Chat retains the visible 2px focus ring
and long evidence. All sampled document widths equal viewport width. Plan
side-tab accents are specific review grouping with explicit text; no detector
suppression. Outdated state is newly rendered here and has a concrete contrast
issue. Qualitative review priorities are status visibility, error recovery,
keyboard continuity, and readable hierarchy. Cognitive load remains moderate
for long technical evidence, use disclosure and contextual labels. The shared
dependency panel and operator widgets have their own owners. The technical
review is partial accessibility evidence with actual keyboard, computed focus,
dimensions and no overflow, no screen reader, physical touch, 200% zoom,
motion/contrast coverage of every state, real service transport, or live
mutations. Network/projection stubs and placeholder panel states do not
establish production availability.

## Shared stylesheet and modular handoff (004 and 002)

- P1 plan dark error contrast: `.plan-error` currently #b00020 on Canvas dark
  (screenshot plan-missing-390-dark-error). Use a light semantic error color
  in the dark theme, retain light theme contrast and visible border. Apply
  `#plan-retry` existing plan button conventions with minimum 24px height
  (observed 21px), focus indicator and spacing.
- P1 `.paired-c4-thread-outdated` renders #8a4b00 text in dark Canvas
  (review-plan-populated-390-dark-outdated.png). Use readable dark warning
  token for text/state, including `.paired-c4-thread-outdated-blocking`.
  Current and outdated text explicitly identify state; a semantically
  equivalent full border or restrained tint can replace the two isolated side
  accents if shared visual owner verifies both themes and actual anchors.
  D2 inline compose accent also has an explicit line label; full border or
  neutral group treatment is suitable if rendered and focus checked.
- P2 `#board-load-status.load-deadline` is muted by .status-line; give error
  visible semantic color and clear spacing. `#btn-retry-board` height 19px,
  increase to shared minimum; style `#board-load-feedback` as a compact
  adjacent status/action group. Empty and loading remain textual.
- P2 `#btn-close-provider-recovery:focus-visible` computed outline none at
  both sizes. Provide shared visible outline, and polish target sizing of
  dialog close, remedy and action controls. Host focus transitions now
  explicit; Task 002 owns selector details and action eligibility.
- P3 `.board-column[data-column="1_backlog"]::before` and
  `.board-column[data-column="2_active"]::before` display raw "1_backlog"
  and "2_active". Use human-readable Backlog and Active with existing
  selectors, while keeping the actual data-column contract, and check count/
  collapsed group hierarchy. Compact control height (Expand observed ~19px)
  belongs to shared style sizing.

These are concrete owner handoffs; no style or other group product changes.
The two dark contrast findings and close/target states require 004/005
verification before integrated Feature acceptance.

## Architecture impact and handoff to sole model writer

Reviewed pinned root design at 0e0435fa1, War Room design/model/view proposal
203a0387 and exact affected source. Presentation requirement
REQ-WARROOM-PRESENTATION-001 and decision DEC-WARROOM-PRESENTATION-001 govern.
No durable contracts, HTTP handlers, provider/retry dedup, stored data,
publication or isolation changes. The board reuses GET /api/board and existing
poll, abort deadlines, forced post-action refetch and pointer deferral.
Plan retries same plan URL and GET /api/doc/{work_id}; reload clears the
partial client state and mounts the existing readiness/comments/comparison
entry points. Provider refresh uses existing GET /api/brief/inventory or
POST /api/brief/inventory/refresh; provider change uses exact current
/api/provider-recovery/{work_id}/change payload. No additional write route.
Chat continues existing exact graph/incarnation and cursor reads; focus is
local state and does not affect messages or authority.

| View / ownership | Actual anchors and required reconciliation |
|---|---|
| cascade-landscape / cascade-context, root DESIGN | Existing people, external provider, repository and Cascade boundaries; no new collaboration. |
| cascade-containers | Same browser UI/API/service and Git/persistent state; new feedback and focus are local DOM only. |
| cascade-war-room-components | Dashboard and Diagram review component responsibilities unchanged. Existing HTTP and architecture browser components unchanged by this scope. |
| cascade-dashboard-code | All below are Function declarations in cascade/war_room/static/war_room.js unless marked plan_viewer.js. Retain existing semantic IDs and parent element.component.dashboard. |
| Board read | `loadBoardView(forceFresh)` shares pending reads, defers row replacement and calls new `reportBoardLoaded(view)` on success. Add Function code_dashboard_board_load_success, semantic element.code.dashboard.board-load-success, sourceSymbol reportBoardLoaded; relation from code_dashboard_board_refresh to it. Add `refreshBoard(options)` Function code_dashboard_board_refresh_host (element.code.dashboard.board-refresh-host); calls loadBoardView and on rejection reportBoardLoadFailure. Correct proposal relation code_dashboard_board_refresh -> code_dashboard_board_load_failure to actual wrapper call via refreshBoard, synchronize semantic ID and contract. reportBoardLoadFailure remains Function, displays last-good/unavailable state and retry. Retry button handler calls refreshBoard with forceFresh false and no related refresh; revives existing polling read, does not start a mutation. Include both new nodes in dashboard view/contract with native Function declaration metadata. |
| Plan bootstrap | `bootstrapPlanViewer` Function in plan_viewer.js retains tier/readiness-gated relationships to initEpicPlanReadinessChrome and initFeaturePlanApprovalChrome. Its nested showError displays failure and reload action; no new significant component anchor needed. Describe initial and partial failure, retry full page. |
| Provider host | `changeProviderRecovery` async Function captures original action, shows dialog, loads exact inventory via loadProviderRecoveryInventory; `updateProviderRecoveryDialogState` Function supplies disabled/pending/valid and remedies. Existing relation is correct. If modeling deeper pending transitions, add Function `retryProviderRecoveryInventory` and `submitProviderRecovery` in same component, relations to `updateProviderRecoveryDialogState` and refreshBoard, respectively; source path same. Describe status focus during pending and replacement/control restoration on refusal/reload. No route changes. |
| Chat | Existing code_dashboard_transcript_ui anchor renderChatMessages remains Function, retain source path/symbol and relationship. Describe identity focus and retained scroll across append/older-history; exact graph and incarnation fences prior to render unchanged. |
| cascade-diagram-review-code (element.component.diagram-review) | All existing Function declarations in cascade/war_room/static/plan_viewer.js: initPairedC4Review invokes createPairedNavigation and createSemanticC4Viewer (code_review_pair -> code_review_navigation, code_review_svg); renderDocumentComparison and document resource/selection behavior unchanged. Existing source contract, view keys and saved viewport relationship retained. Bootstrap still invokes pair initializer for inline/projected payload, after resource success or error envelope; retry via existing refreshPayload. No new Code anchors required within diagram review. |
| Supplementary execution, War Room DESIGN | Canonical read→presentation→explicit action→pending→result or refusal→re-read; local status, focus and view state after refresh; distinguish read failure last known board and plan bootstrap retry. Existing authority/persistence rules unchanged. |

The owning design, model and source contract belong to 004. Forward the exact
Function metadata and relationships above for integration. No edits to accepted
snapshots, designs, route code or model. Full actual Code navigation, source
pin validation, Level up, deep-link, renamed/deleted symbol rejection, render
bounds and warm reuse remain 004/005 verification. Source inspection and
existing paired C4 tests establish the current UI paths; this replay does not
render a genuine architecture artifact. No architectural runtime boundary
change. Design closeout reviewed changed host behavior against the pinned War
Room and root design, with current ownership and no delivery history inserted
in durable design prose.

## Reproduction

From this checkout with the registered dependencies and existing Chromium:

```sh
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/work-navigation/replay.py /tmp/work-nav-replay
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/work-navigation/replay.py /tmp/work-nav-chat --chat-only
PYTHONPATH=. python docs/feature_artifacts/feat_067_004/work-navigation/replay.py /tmp/work-nav-review --review-only
```

Use fresh directories. Each JSON includes original qualified fixture hashes,
production input bytes, request traces, observations and screenshot hashes;
retained representative screenshots are prefixed by capture group. Native
reproduction argv and output are retained directly in native-final.json.
Precommit test suite initially found two DOM fixture integration failures in
the new focus/status wiring. Fixed by placing retry wiring outside extracted
sections, resolving optionally absent fixture DOM elements and retaining the
existing production handlers. Both affected Node tests passed in isolation.
The focused precommit pytest run passed 100 tests in 116.07 seconds, covering
responsive layout, board focus, chat polling, plan viewer/render/inline threads,
paired C4 review, brief/provider browser flows, UI render including refresh races
and backlog priority, completed epic board and board recovery cost.
The replay script SHA-256 is
5df3a7591836a49cf69f3d3fd74aee437021d865f9c36fd85aef4207947973dd.
Supervised clean-commit pytest is the delivery validation.

## Recovery completion focus follow-up

The merged Task baseline `b05a73f7` retained the action-return behavior when
provider recovery left the originating control eligible. Review identified a
P2 keyboard continuity gap when the refreshed board removes that action after
success. The production browser replay reproduced focus on BODY at both
1440×900 and 390×900. `restoreProviderRecoveryFocus` now verifies that the
original or replacement button actually receives focus before returning. If
recovery removes or disables it, focus moves to the existing Board heading.
The heading is programmatically focusable and its rendered outline is visible.

| Surface / file | Scenario | Measured before | Measured after |
|---|---|---|---|
| Provider recovery host / `static/war_room.js` | Enter opens modal, inventory loads, Enter submits, projection removes action, modal closes | BODY, outline none, both widths | `#board-heading`, 1px automatic outline, both widths |
| Same host | Mutation and reconciliation | One successful exact-selection POST, refreshed board | Same payload, count and route, refreshed board |

The new `--recovery-complete-only` replay option exercises this case using
production template and JS bytes. See [before](recovery-completion-before.json)
and [after](recovery-completion-after.json) for requests, measurements, source
hashes and retained screenshot identities. The full existing board, provider
refusal/retry and plan error replay also passed on the updated bytes
([browser-resume.json](browser-resume.json), eight cases, both widths and both
plan themes). The older chat and populated-review records remain evidence of
the preceding implementation, whose respective code paths were untouched by
this follow-up. The follow-up uses synthetic fixture traffic and browser
keyboard events, with no live service mutation.

Reconfirmed the approved archive and executable digests, reread craft-floor,
and reran the explicit Workspace context and bounded static audit
([native-resume.json](native-resume.json)). All 25 owned inputs were scanned
successfully; the same two advisory side-accent findings remain, with the
existing scratch architecture-link diagnostic and matching panel token.
No new visual or style ownership changes. The shared style and independent
review handoffs above remain applicable.

Architecture reconciliation for 004: `restoreProviderRecoveryFocus` is a
Function in `cascade/war_room/static/war_room.js`, invoked by the native dialog
close event registered by the Dashboard host. `submitProviderRecovery` closes
the modal after the existing action and board reread; `closeProviderRecoveryDialog`
closes it on dismissal. The existing anchors and relationships remain valid.
This small local focus fallback does not require a separate significant Code
node; describe the outcome in the Dashboard recovery behavior and retain the
existing model proposal and requirements. No HTTP, persistence, permission,
retry, or runtime boundary change. Reviewed the prior pinned design handoff
against the final scope; 004 remains the sole model and design writer.

Follow-up replay script SHA-256
`d09d97ab817929bd493019a2e6572849cd3dcc15111aa3418caa3f4f31a1890e`.
The full follow-up replay completed eight cases with 30 screenshot hashes in
11.99 seconds. The original report's final-capture and replay hash statements
refer to the preceding recorded implementation; the follow-up source and
capture identities are in the new JSON files. Supervised validation is run
again on the clean follow-up commit.

## Board polling focus follow-up

On resumed revision 9827d670, the regular board poll still left keyboard
focus on BODY if a fresh canonical projection removed the focused action
outside a modal. The existing replacement matching worked when the action
remained available. This is a P2 continuity issue in the board host
(`static/war_room.js`, `renderBoard`). When the original row control is
detached, the existing specialized and unique replacement restoration runs
first. If focus is still on BODY, focus the existing Board heading, allowing
the browser to scroll to it.

| Scenario (production fixture) | 1440×900 and 390×900 before | Both widths after |
|---|---|---|
| Regular poll, provider action remains eligible | Focus on replacement Change provider button, 2px outline | Same |
| Subsequent regular poll, action disappears | BODY, no outline | Board heading, 1px visible outline |
| Document overflow | Document width equals viewport width | Same |
| HTTP trace | Read-only fixture requests | Read-only fixture requests |

Fresh [before](board-poll-before.json) and [after](board-poll-after.json)
captures contain source identities, locator measurements, complete synthetic
request traces and hashes for four screenshots per run. The removed-action
screenshots are retained in screenshots/poll-*. The replay took 16.91 and
16.28 seconds respectively; its new `--board-poll-focus-only` option exercises
the actual three-second idle board poll. The script SHA-256 is
c3dcf1438424c19ae01f0e6ab3fc53aa8a13321596b7ce03138485d06cfca537.
No action was submitted in this scenario. The existing recovery, board error,
chat and plan evidence remains applicable to their unchanged code paths.

Reconfirmed the archive and engine digests and inspected craft-floor and the
original product and visual context. The private explicit Workspace context
and lookup succeeded before and after, with the expected scratch
architecture-link diagnostic and panel token. The new
[native audit](native-board-poll.json) scanned 25/25 inputs with the same two
plan side-accent warnings, still assigned to the visual owner. The browser
result establishes a local keyboard continuity improvement in Operate mode;
single-context critique, synthetic data and detector limitations still apply.

Reviewed the root design (0e0435fa1) and War Room operational presentation
proposal (203a0387) against the diff. REQ-WARROOM-PRESENTATION-001 already
requires visible focus and continuity. The `renderBoard` Function in
`cascade/war_room/static/war_room.js` is called through `renderLoadedBoard`
from `loadBoardView` and through local board rerenders. Its existing
presentation boundary now includes fallback when a row action disappears.
The proposed Dashboard Code anchor and prior reconciliation requests remain
valid; this local focus branch requires no additional significant Code node
or relationship. Task 004 should include the fallback in the local
presentation refresh behavior. Landscape, context, containers, components,
Diagram review and HTTP views remain applicable because these four JS lines
only restore DOM focus. No additional persistence, HTTP, authority,
isolation or publication changes. Prior shared stylesheet handoffs and
independent Task 005 verification remain open.

Supervised final validation covers the same scoped test suite on the
committed revision.

## Canonical Plan software projection follow-up

Feature coordination identified an existing P2 functional experience defect in
ordinary Plan bootstrap at `1aff02c7`: the active Epic document GET returns
`meta.software_dependency_status` via `work_meta_to_dict`, but the host
looked for `meta.dependency_status`. The latter name belongs to the Board's
work-item prerequisite projection (and separately to software action response
envelopes). The Plan host now checks and passes the canonical software field
only, retaining the tier guard, readiness mount and onProjection callback.

| File / scenario | Before | After |
|---|---|---|
| `static/plan_viewer.js`, active Epic ordinary `/plan/epic_001` with a manifest entry | Both browser cases failed to locate the software review region despite a real 200 document response containing the entry. | Both cases locate the named region and exact version 1.2.3. Approval remains disabled with the canonical reason. |
| Same host, retry and updated planning readiness | Missing panel prevents this interaction. | Enter on Retry verification delivers one intercepted request with the correct Epic, nonempty request identity and empty approval references for the unapproved entry. Returned software projection updates the mounted approval reason; approval remains disabled. |
| Same host, backlog Epic without software projection | Hidden host. | Real document GET omits the projection; Plan renders and host stays hidden. |

Regression `tests/war_room/test_plan_viewer.py::test_plan_bootstrap_mounts_canonical_software_dependency_review`
uses the actual War Room HTTP server with a temporary synthetic repository
and production template/static files. Both 1440×900 dark and 390×900 light
failed the expected panel visibility assertion before the fix (2 failures in
21.18s) and passed after (2 passed in 5.61s). Only the action response is
intercepted, with a synthetic updated canonical blocked readiness explanation.
The test performs no live dependency check, approval, installation, or
production write. The fixture's unrelated architecture review GET returns
503 because it has no published architecture; Plan content and controls load.

Actual viewport captures:
- Desktop [before](screenshots/plan-software-before-1440-dark.png),
  [after](screenshots/plan-software-after-1440-dark.png),
  [refreshed](screenshots/plan-software-refreshed-1440-dark.png).
- Narrow [before](screenshots/plan-software-before-390-light.png),
  [after](screenshots/plan-software-after-390-light.png),
  [refreshed](screenshots/plan-software-refreshed-390-light.png).

The visible panel uses the incumbent shared review rendering and narrow
stacked evidence layout. The earlier target size, density and focus handoffs
to Tasks 002/004 still apply; Task 005 should repeat this ordinary route with
their integrated widgets and styles. Browser evidence is scoped to these two
viewport/theme combinations; the preceding Plan coverage includes both
themes at both sizes. Screen reader, physical touch and live installation
are outside this replay.

Rechecked the pinned archive/engine SHA-256 and craft-floor, reread the
explicit product and visual inputs, and ran the Workspace audit with the
actual Plan template as the surface (see [native-plan-projection.json](native-plan-projection.json)).
The runner verified archive metadata and explicit private context, scanned
25/25 owned inputs with the same two plan side-tab warnings, and reported the
expected unstaged architecture-link diagnostic. Context and panel lookup
matched. The audit records source revision and actual scanned file digests;
the changed plan_viewer.js SHA-256 is
`48e514efc1c5b2c974072737dd3d1d45c5a8b95ff5f95aa87424bfda544d65ff`.
The previous single-context critique limitations still apply.

Reviewed the pinned root and War Room designs (0e0435fa1 and 203a0387).
REQ-WARROOM-DEPENDENCY-001 and DEC-WARROOM-DEPENDENCY-001 already own the
canonical dependency presentation and retry identity contract.
REQ-WARROOM-PRESENTATION-001 owns feedback and readable evidence.
Task 004 should clarify that both Board and ordinary Plan mount
`software_dependency_status` from their read projection while action results
carry `dependency_status`. The following exact Dashboard Code view and
contract reconciliation is requested:

- Retain `code_dashboard_plan_bootstrap` (Function
  `bootstrapPlanViewer`, `cascade/war_room/static/plan_viewer.js`).
  It fetches /api/doc/{id}, renders the document, initializes Epic readiness
  if present, then mounts software review if the active Epic metadata
  provides the software projection. A failed read follows the existing
  error and whole-page retry path.
- Add a Function anchor for `initDependencyReviewChrome` in the same file
  with Dashboard parent and source metadata. Include it in
  `cascade-dashboard-code`; add the bootstrap-to-mount relationship
  conditioned on Epic tier and supplied software projection, plus the
  mount-to-existing `code_dashboard_dependency_retry` (`renderInto`)
  relationship. The host's existing onProjection callback passes returned
  planning readiness to Function `applyReadinessToPlanBar` in
  `cascade/war_room/static/epic_plan_readiness_ui.js`; include that anchor
  and callback relationship to explain the read-to-action-to-reconcile flow.
  Update the workspace contract declarations for any added anchors and
  relationships with stable semantic identifiers.
- No landscape/context, container or component boundary changes. The HTTP
  Code view's established read and action contracts remain applicable.
  Diagram review Code, paired navigation, pinned source handling, persistence
  and isolation are unaffected by these two changed field references.
  Current published snapshots remain owned by the normal publication flow.

Task 002 was coordinated through Feature messaging about the regression path
in `test_plan_viewer.py`; their modular widget test ownership is respected.
The full scoped supervised validation is repeated after commit.
