# War Room browser review and advisory audit

⚠️ DEGRADED: single-context (delegated evidence Task; independent verification belongs to task_067_003_004).

## Surface and qualitative review

Operate mode, for engineering operators and maintainers monitoring work, inspecting exact evidence, and deciding whether to retry or authorize an action. The accepted flow is board → dependency evidence → retry, or plan → evidence/review threads, and board → provider diagnostics → inventory refresh → submit/refusal/retry. The shared dependency renderer and host palettes are the incumbent system. Acceptance is readable status and exact values, usable decision controls, explicit pending/error/recovery feedback, keyboard operation and visibility, and access at desktop and narrow widths.

The qualitative assessment was formed from production source, independent of the new runner's per-file detector findings, using the rendered screenshots and DOM/ARIA measurements before inspecting those findings. The prior side-tab warnings were already known from the Feature brief, so this is not a blinded assessment. The archived critique, rubric, audit and operate references are applied by the agent. The Task writes Git evidence and uses isolated Playwright interception; no upstream launcher, storage service, browser overlay, or automatic repair. Questions skipped: delegated evidence-only Task with UI changes owned by the dependent Feature.

**Specificity verdict:** passes for the sample. Precise bindings, revision references, role-specific model selection and status copy suit an engineering operator. The board's dark palette and the plan's system scheme match the declared visual conventions. Native summary and dialog controls are familiar, and a failed request's explanation remains visible. The major opportunity is making the decision and its feedback accessible within the same visual and keyboard context. A long evidence panel requires scrolling even on desktop; pending feedback appears at its top while actions sit near its end.

| Heuristic | Score / 4 | Evidence / next point |
|---|---:|---|
| Visibility of status | 3 | Explicit loading, pending and refusal copy; F2 and F6 improve proximity and continuity. |
| Match to real world | 3 | Exact bindings and readiness are meaningful to maintainers; F4 clarifies first action. |
| User control | 3 | Disclosure, Cancel, Escape and recovery retry work; F3 checks concurrent intent. |
| Consistency | 3 | Both hosts reuse shared renderer; F5 improves focus treatment. |
| Error prevention | 2 | Provider submit disabled while loading/pending; F3 addresses separate concurrent approval action. |
| Recognition rather than recall | 3 | Explicit source, revision, selected roles and binding; F2 reduces scrolling. |
| Efficiency | 2 | Keyboard disclosure and named controls work; F1 and F5 improve small-target and keyboard paths. |
| Aesthetic/minimalist | 3 | Quiet borders and compact domain-specific facts; F2 improves hierarchy. |
| Error recognition/recovery | 3 | Refusal preserved, retry succeeds with feedback; F6 clarifies missing-plan recovery. |
| Help/documentation | 3 | Scope/approval information helps; F4 improves first-action instructions. |
| **Total** | **28/40** | Good, with concrete improvements to the sampled flows. |

Cognitive load is moderate (three rubric failures: chunking, immediate hierarchy, one decision at a time). Seven package facts and nine binding facts require attention, some grouped by disclosure. Retry and approval remain simultaneously available until one action is invoked. Grouping, contextual labels, progressive disclosure and familiar controls support recognition. The pending and refusal steps communicate progress and restore an available retry, which reassures the operator. Switching to another action or locating status after scrolling adds friction in the narrow flow.

Persona walkthroughs: an experienced operator (Alex) can inspect and retry without onboarding but must traverse a long panel; Sam's keyboard path can open/close exact binding and focus the line comment, but focus moves to body when the retry button disables and the recovery dialog's close control lacks a computed outline. A maintainer verifying a precise dependency binding has status and exact version/hash beside the decision evidence, but must consider separate approval and verification intents even when retry is pending. No actual screen reader or physical touch device was exercised.

### Qualitative findings before current detector synthesis

| ID / severity | Location and evidence | Impact and disposition |
|---|---|---|
| F1 P2 | `dependency_review.css`, summary controls in dependency panel; pilot compact targets reproduced, ~15px board summary / ~20px plan, ~27px action buttons. | Small targets slow narrow interaction. Later UI Feature should review target spacing (`adapt`); no spacing-exception WCAG determination. Density is intentional, but the sizing observation remains open. |
| F2 P2 | `dependency_review_ui.js::renderInto`, feedback, package facts and controls; board ~1244px, plan ~1468px populated at 390px. | Status and action may be separated by more than a viewport. Later UI Feature should bring relevant feedback nearer the action (`layout`), retaining exact evidence. |
| F3 P2 | `dependency_review_ui.js::runAction`, Retry verification pending while Approve selected installations enabled, selection checked. | Concurrent intent is ambiguous. Route to dependent UI Feature and authority owner for semantics review (`harden`); server concurrency safety untested and independent actions may be intentional. |
| F4 P3 | `dependency_review_ui.js`, missing declaration warning and technical instructions. | First-action clarity for less experienced operators can improve (`clarify`); domain vocabulary is appropriate for maintainers. Pilot finding remains open. |
| F5 P2 | `dependency_review_ui.js::runAction`, `war_room.js::changeProviderRecovery` / `updateProviderRecoveryDialogState`. Summary focus outline visible; retry/pending focus falls to BODY; recovery initial Close computes outline none, dialog refresh recreates controls and focus moves to BODY; successful close restores Change provider. | Keyboard users may lose their location or visual indication. Review focus styles and deliberate focus restoration in dependent UI Feature (`harden`). Computed outline alone does not establish all visible indicators; no screen reader claim. |
| F6 P2 | `plan_viewer.js::bootstrapPlanViewer/showError`, 404 plan response shows “Failed to load plan (404)” with Back to War Room, no explicit retry on error. | User can return or reload but the error gives little recovery guidance. Later UI Feature can review retry affordance (`clarify`); no live route or service failure asserted. |
| F7 P2 | `war_room.js::reportBoardLoadFailure`, empty board after automatic retry; initial held board has headings but no explicit board-specific loading message in sampled panel. | It may be hard to distinguish pending from a genuinely empty backlog. Board failure message and subsequent polling work; improve status and empty-state orientation in the dependent UI Feature (`harden`). Other panel placeholders are fixture-limited. |

No reproduced P0 or P1 in these sampled synthetic flows. The side accents encode specific review content, with thin borders and explicit headings/state labels. Both have intact wrapping and named controls in the sampled plan. They do not compete with the work's main decision.

## Current detector synthesis and technical audit

The delivered Workspace runner returned **complete** advisory evidence in 5.084 seconds. [Native evidence](native.json) includes each executed argv and cwd, source and context SHA-256, output and exit status, duration and scope. The scope reconciles exactly with Git's 25 owned tracked files (18 JavaScript, 4 CSS, static index HTML, and 2 server templates). All 25 attempted, all 25 valid native results. The 24 files with exit 0 and empty findings establish only the exercised detector response. The single exit 2 (`plan_viewer.css`) returned two valid warnings. No unsupported/refused file was encountered in this declared scope. `static/vendor/` is one excluded directory covering two tracked vendored JS files, marked and Mermaid. No generated outputs were present in this scope. Python server/route/view source is outside the HTML/CSS/JS scope. The source-baseline Task's separate unsupported Python/missing-path probes are in its [report](../source-baseline/REPORT.md).

| Finding | Native severity / disposition | Contextual evidence |
|---|---|---|
| D1 `plan_viewer.css:573`, `.paired-c4-thread` | warning / P3 scoped exception | 4px blue side border on requirement semantic review card; [narrow dark](screenshots/plan-populated-390-dark-semantic-thread.png), [desktop light](screenshots/plan-populated-1440-light-semantic-thread.png), [narrow light](screenshots/plan-populated-390-light-semantic-thread.png). Text explicitly supplies “open · blocking · current”, source and revision. The existing product-specific discussion grouping uses a quiet neutral surface with a leading cue, and the border is not the only state signal. Preserve this isolated accent for this scope. The outdated amber variant is source-inspected only and is not covered by this exception. |
| D2 `plan_viewer.css:795`, `.plan-inline-comment-compose` | warning / P3 scoped exception | 3px LinkText side border distinguishes a line-anchored compose form from neighboring plan content. [Desktop dark](screenshots/plan-populated-1440-dark-inline-comment.png), [narrow dark](screenshots/plan-populated-390-dark-inline-comment.png), [narrow light](screenshots/plan-populated-390-light-inline-comment.png). Named form, exact line range and focused textarea provide semantic orientation. Preserve this existing limited review affordance; no blanket side-tab allowance. |

Both warnings match the prior [pilot](../../feat_067_001/pilot/REPORT.md) and source-baseline findings by file, line and rule. Neither observed accent creates horizontal overflow or obscures the controls in the captured state. Operate mode values familiar technical review groupings and restrained accents. The scoped exceptions describe these two current rendered instances only; any new occurrence or changed state needs examination. This is a disposition for advisory review, not a suppressed detector rule or a gate change. The motion, contrast, complete DOM semantics and use of styles elsewhere need their own evidence.

| Audit dimension | Score / 4 | Evidence / limitation |
|---|---:|---|
| Accessibility | 2 | Named region/buttons, native summary/checkbox, dialog, role=status and labelled comments, and actual Enter, Tab and Escape interactions. F1/F5 remain. ARIA snapshots and computed focus are available; spacing exceptions, computed contrast against every background, reduced-motion behavior, screen reader announcements and 200% zoom remain unverified. |
| Performance | 3 | Fixture run uses local static loads and modest DOM updates in ~33s including deliberate pending/polling and screenshot cost. Production bundle size/network latency, frame timing and slow-device performance unmeasured. |
| Theming | 3 | Fixed dark board and dark/light plan match source. Both side accents computed in actual theme states, plus text status. Full palette contrast and other states unverified. |
| Responsive design | 3 | 56 captured locator states have document width matching viewport and locator scrollWidth ≤ clientWidth. Long identifiers wrap. F1/F2 compact targets and vertical burden remain; physical touch, custom resizing gesture, text scaling and RTL untested. |
| Implementation integrity | 3 | Shared renderer and specific operational language. Two warnings reviewed in genuine markup with scoped rationale. F3/F5 explain weaknesses not detected by the scanner. No native JS DOM rule coverage demonstrated. |
| **Total** | **14/20** | Good for sampled states with identified weak dimensions. |

Technical audit integrity passes for the selected scenarios. The observations are advisory. Findings F1–F7 remain routed to the later scoped UI improvement Feature, and independent verification must reproduce evidence against the delivered revision. D1–D2 are the only warning-level native findings; F1–F7 are human severity assessments. No product changes were made.

## Reproduction and provenance

From repository root, run with the already approved Epic-local artifacts and existing Python/Chromium installation. Use new output destinations. Both invocations below use actual local source; no network or live service is required.

```sh
AUDIT_DEPS="$(realpath ../epic_epic_067/.cascade/dependencies/epic_067)"
python -m cascade.workspace.ui_audit \
  --target-root "$PWD" --tracking-root "$PWD" \
  --surface cascade/war_room/templates/war_room.html \
  --visual-path cascade/war_room/UI-DESIGN.md \
  --token cascade/war_room/static/war_room.css \
  --token cascade/war_room/static/plan_viewer.css \
  --token cascade/war_room/static/dependency_review.css \
  --token cascade/war_room/static/architecture_tab.css \
  --context-marker 'Cascade War Room' \
  --lookup-term=--panel --lookup-expected='--panel: #1a1d24' \
  --scan cascade/war_room/templates --scan cascade/war_room/static \
  --exclude cascade/war_room/static/vendor \
  --archive "$AUDIT_DEPS/impeccable-source.tar.gz" \
  --engine "$AUDIT_DEPS/impeccable" --output /tmp/war-room-audit-003-replay.json
PYTHONPATH=. python docs/feature_artifacts/feat_067_003/browser/replay.py \
  /tmp/war-room-browser-003-replay
```

Recorded runs used `/tmp/war-room-audit-003.json` and `/tmp/war-room-browser-003-final`. Source HEAD for both is `c91aca1136e838c69a6406763bc0bbe79ba83bf6`; the fixture was a working-tree addition at capture time and its exact hash is in browser.json. The delivered revision adds the fixture/evidence only. All input/source hashes including runner, adapter, both templates, JS/CSS, product and visual document were reconciled to checkout bytes. Native selected sources equal the tracked owned-source inventory; browser source hashes and native context input hashes match. The browser rechecks identities at exit; the native runner rechecks identity/revision and pins and writes atomic evidence. Only a fresh browser output directory can be used, and its completion JSON is published after all assertions. Failed replays before completion retained separate temporary directories without completion JSON. Initial replay used empty model selections; corrected to realistic saved epic roles. The next was missing the projected architecture comparison marker; corrected to use the documented synthetic comparison envelope. The final replay also supplies a representative boss view, checks request payloads and focus return. No previous successful JSON was overwritten. Staged native context was cleaned automatically; Playwright pages and Chromium closed on exit.

Effective UI adapter `skills/ui-design/SKILL.md` 1.0.0 SHA-256 `dbd184f3ff571db7bdf9990aea2776a1e5f5d4ced8f7d7e9594aaee38115b4d3`; assigned through Task metadata. Product `PRODUCT.md` SHA-256 `a640fbfd359b4c2acb4126ab287977b8a41353cb2417a8d71284ac7737dc3c76`; visual `cascade/war_room/UI-DESIGN.md` SHA-256 `5b35ad6390243e3f2d4e17e554ffa0ba668e370984a374f19b30751d948333a2`. Exact approved pins and archive metadata match dependency manifest revision 1:

- Archive commit `cd6468b3fa292d0c1625ebf275e0221d14858b77`, metadata.version 4.13.16, hash `58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73`.
- Linux x86-64 engine version `0.1.51+engine` verified by executable, archived ENGINE_VERSION `0.1.51`, hash `0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8`.
- Archive read in place, relative to `impeccable-cd6468b3fa292d0c1625ebf275e0221d14858b77/.agents/skills/impeccable/`.

| Actual member | SHA-256 |
|---|---|
| SKILL.md | 13a9adb502237d409e1341df034d020df6206bd44f6879d80b4ded48d751d20b |
| reference/critique.md | c2701c41d54fe44de34d0abf083a34695e587a14ac74111f4bd3ef48ab883aa1 |
| reference/critique-rubric.md | ba070404e3f61c62b40c25a5d096b803825408de12a0fbb559b1587c89692866 |
| reference/audit.md | 1e62235cf69a81b2e759b0e9c225d593045b49d43a08d1c20e0099a47f0ddaf9 |
| reference/operate.md | 66db3c97508195074f8dbaee1bf964dc69424c99d3d0ac2b65bc8ceac966e37f |

The runner exercised Workspace resolve/stage APIs for the actual colocated ProjectContext, with staged product and visual bytes compared to originals. Its native context command selected critique, exit 0. RESOLVED_CONTEXT projectRoot `/tmp/cascade-visual-11obs1gh`, targetPath `cascade/war_room/templates/war_room.html`, targetExists true, productPath PRODUCT.md, designPath DESIGN.md, web, marker Cascade War Room. `design-lookup` returned `--panel: #1a1d24 (static/war_room.css:5)` and the actual component/token text. The diagnostic `design-md-dead-path` for DESIGN.md is the expected unavailable architectural reference in scratch; architecture remains in checkout. `hasVisualImplementation: false` is the native conventional-directory heuristic and does not describe the actual browser evidence. All approved host stylesheet tokens staged, no unexpected diagnostics or stderr. Private HOME/config/cache and offline/no telemetry/no update environment are provided by the runner. Limits 30s/process, 180s attempt and 32KiB/stream, with 512 entries, 128 sources, 512KiB/file and 16MiB total source bytes. No bound exhausted. The informational package review remains `acquisition_incomplete` for unsupported native/source acquisition. No new installation or provider activation, no native critique/audit verb, overlay, slug/trend or upstream snapshot storage used. Work record is the persistence destination.

## Browser evidence

[Replay](replay.py) calls `views.render_war_room_page` with only default epic selection patched and `views.render_plan_page` with synthetic work ID. Route paths mirror `server.py::do_GET` (`/war-room`, `/plan/<work_id>`, `/static/`). Playwright fulfills actual assets directly from checkout, including both vendor files, never from a copied mock stylesheet. The browser intercepts all requests on a reserved synthetic hostname, refuses external destinations and unscripted mutations, and blocks service workers. Actual server transport/auth, backend projections, live data and API mutation are unavailable in this read-only synthetic fixture. Auxiliary GET paths are explicitly flagged fallback empty objects in browser.json; their placeholder messages and loading states are not assessed as product defects. Board recovery projection is representative, provider state is stale, and role choices are synthetic. The C4 tab uses actual plan bootstrap and plan-preview POST routing with a synthetic empty-view review and semantic thread. No real diagram artifact or pinned-source navigation is evaluated here (assigned to proof Task).

[Browser JSON](browser.json) records exact requests including query, method, response status and synthetic POST payload, source SHA-256, selector-specific bounded DOM/ARIA observations, focus, computed styles, control bounds, panel/document width and elapsed per case. 14 fresh pages, 56 locator states, 58 generated screenshots, 400 request records (222 static asset loads), no page errors, Chromium 156.0.8078.4 and Playwright 1.64.0; elapsed 32.79s. Screenshots are cropped to target locators except two board viewport captures. The [screenshots directory](screenshots/) keeps 24 representative images; the JSON contains hashes for all 58 generated images and observations for all captured states. Timing, poll request counts, generated request IDs and rasterization can vary. The browser uses a fresh context per page and a bounded 8-second locator/screenshot timeout (10s board recovery wait), with 120s test subprocess timeout.

| Case at both 1440×900 and 390×900 | Actual checks |
|---|---|
| Board populated, dark | Dependency summary focused, Enter close/reopen confirmed; retry POST pending disables retry while approval remains enabled; 409 refusal, retry enabled; repeated same request ID and empty approval references, 200 synthetic blocked continuation visible. |
| Board missing declaration, dark | Missing manifest and incomplete package evidence; warning and blocked readiness visible. |
| Board empty, dark | Held first board GET, 503 “Fixture board offline”, automatic polling returns 200 empty; error disappears and zero rows asserted. |
| Board provider recovery, dark | Named dialog, held inventory GET, loading submit disabled, 503 inventory offline; refresh POST 200; Tab from Close stays in dialog; submit pending disabled and Escape cannot dismiss; 409 refusal then second POST 200, exact roles/provider/reasoning/Flex payload and restored trigger focus asserted. |
| Plan populated, dark and light | Same dependency sequence; actual line-comment gutter button opens named inline compose, textarea focused, Cancel closes; click C4 diagrams, synthetic plan-preview request 200 and semantic discussion card rendered. Captured both side borders. |
| Plan missing, dark | Held doc GET, “Loading plan…” then 404 “Failed to load plan (404)”; no retry action exercised on this missing doc. |

All screenshots and DOM captures reported fitting document and measured locator widths. Populated dependency panels compare with the pilot (rounded): board desktop 673×789 and narrow 311×1244 (pilot 311×1241), plan desktop 1400×790 and narrow 350×1468. Missing board 673×209 / 311×310 matches pilot. The narrow provider recovery dialog is 352×807 when populated, with controls stacked; desktop is 760×571. Pending and refused screenshots expose longer vertical status flows. The pilot also checked board light preference; this run samples fixed-dark board and system light/dark plan. Unexercised: physical mobile input, actual screen reader and whole-page automated accessibility/contrast, reduced motion, zoom, keyboard-only end-to-end flow, older browser support, large board population, comments posting, approval action, real graph/architecture resources, successful dependency continuation, all unrelated fallback API surfaces, and live mutations. No comprehensive conformance claim.

## Self-review and architecture closeout

Reviewed root DESIGN.md (REQ/DEC-ROOT-VISUAL-CONTEXT-001), Workspace DESIGN.md (REQ/DEC-WORKSPACE-UI-AUDIT-001, staged/normal/refusal flow), Task DESIGN.md (scoped playbooks), War Room DESIGN.md (dependency renderer, provider diagnostics, plan review and visual specification), and the Feature proposal at `46949e989af2356f2f9b828a4e2a2268658434ee` against the artifact-only implementation. The pinned Epic model/views/contract at `0e0435fa1db2f3086f5755d2021ebe10e94cba07` retain existing deployment and product boundaries.

| Architecture level | Review disposition |
|---|---|
| Landscape/context | No new actor, external service or repository role; local synthetic read-only fixture. |
| Containers | No deployed container, persistent application state or isolation claim; browser and native scratch are disposable local processes. |
| Supervisor/team components | Existing Workspace runner invoked by assigned Task; no new caller/wiring or delivery gate. |
| War Room components and Dashboard/HTTP/architecture-browser Code | Actual renderer and static resources exercised by the fixture; no production symbols altered. |
| Workspace Code and Task Code | Existing delivered runner and adapter entry points exercised. New native Code anchors, contract integration, navigation and pinned-source proof belong to Task 004. |
| Supplementary behavior | Existing normal staged scan and refusal/retry browser paths match source. Fixture refusal and replay do not constitute a backend lifecycle mutation or restart proof. |

No architecture requirement or model change needed for this artifact-only diff. Ownership links and actual source entry points reviewed; source/digest reconciliation was successful. Independent architecture navigation/render/source-contract verification remains assigned to Task 004. The source baseline is separately owned and untouched. Final supervised validation uses the explicit browser replay test plus existing focused dependency, provider recovery, plan UI, and Workspace runner checks. Self-review remains advisory; proof Task must independently reproduce the delivered evidence.
