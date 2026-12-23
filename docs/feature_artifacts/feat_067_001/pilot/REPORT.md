# Dependency review visual-context pilot

## Result and provenance

The pilot recommends **private copy-based staging with explicit input and
destination validation**. Conventional upstream resolution can load hierarchical
architecture as visual guidance in a colocated checkout. In a split checkout it
can silently omit the intended visual input. The same copied visual input works
in both layouts. A native sidecar stamping limitation remains open.

Source revision `07b7dad8897406f2ee09a16b0961399a6f315c45`, feature plan
`349a31602e533fa48259cd6257566d1c7c66f63c`, task plan
`589e992fff2ef5279ff3722cfb51ff4dd23ee850`. The pilot is an evidence-only
change; it does not implement the adapter or amend the product UI.

The approved Epic worktree's archive and executable were read in place. SHA-256
matches the [approved dependency evidence](../../../epics/2_active/_dependency_evidence/epic_067.json):

| Input | Version | SHA-256 |
| --- | --- | --- |
| impeccable-source.tar.gz | 4.13.16, cd6468b3fa292d0c1625ebf275e0221d14858b77 | 58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73 |
| impeccable | 0.1.51+engine (actual --version) | 0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8 |

The archive's package.json and ENGINE_VERSION confirm 4.13.16 and 0.1.51.
The [native evidence](evidence/native.json) records per-member hashes for
context.rs, context_cli.rs, design_lookup.rs and all seven requested reference
playbooks, source hashes, exact arguments, working directories, exit status,
stdout and stderr. Temporary absolute prefixes are represented by
`<fixture>` and `<engine>`. The [browser evidence](evidence/browser.json)
contains computed dimensions, colors, visible text, controls, action payloads,
page errors and intercepted request paths. Chromium 156.0.8078.4, Playwright
1.64.0, pytest 9.0.3, Node 20.20.2 are existing installations. No install,
hook, live server, account or remote API was used. Shell execution launched
successfully in the task worktree despite earlier provider admission failures.

## Reproduction

From this repository's root, with the approved Epic-local inputs already
available, run the following commands. The output directory can be an external
temporary directory for comparison instead of replacing committed evidence.

```sh
python docs/feature_artifacts/feat_067_001/pilot/render.py /tmp/pilot-evidence
python docs/feature_artifacts/feat_067_001/pilot/context_probe.py ../epic_epic_067/.cascade/dependencies/epic_067 /tmp/pilot-evidence
pytest -q tests/war_room/test_dependency_review_ui.py
```

Use the source revision above for comparison, or check the source hashes when
replaying on the deliverable revision. The Python scripts live in this work
record. The context probe uses a temporary directory, private home/config/cache,
explicit offline, no-telemetry and no-update flags with a 30-second timeout per
native command. No native context invocation ran in the actual target checkout.
The browser uses Playwright request interception for every request, including
the actual static files and HTML templates, and never launches an HTTP service.
The board and plan API return synthetic projections; unrelated API responses
are empty fixture objects. No credentials, live board records, or real
verification actions are involved. Pending requests are resolved with a
synthetic blocked response before close. Both browser and temporary directory
close on completion. Browser-generated timestamps, request IDs, scroll position
and platform font rasterization can vary between runs.

## Rendered review in Operate mode

The relevant product task is an operator reviewing a precise installation
binding and informational package metadata before deciding whether to approve
or retry verification. The critique uses the incumbent UI as evidence and
does not infer a new aesthetic direction. The production board render path is
`war_room.js` → `DependencyReviewUi.appendPanel` → `renderInto`.
The plan path is `plan_viewer.js::initDependencyReviewChrome` → `renderInto`.
The template and styles load normally through intercepted requests. Both paths
use production JS, CSS, and markup, including the shared page styles, with the
same synthetic package, failure, and binding data.

| Board state | Desktop 1440 × 900 panel | Narrow 390 × 900 panel |
| --- | --- | --- |
| Populated / blocked | [673 × 789](evidence/board-populated-1440-dark.png) | [311 × 1241](evidence/board-populated-390-dark.png) |
| Incomplete / declaration missing | [673 × 209](evidence/board-incomplete-1440-dark.png) | [311 × 310](evidence/board-incomplete-390-dark.png) |
| Retry pending | [673 × 811](evidence/board-pending-1440-dark.png) | [311 × 1278](evidence/board-pending-390-dark.png) |

Dimensions are rounded CSS pixels from the actual rendered locator. Screenshot
captures the complete panel, including content below the viewport. The
[desktop viewport](evidence/board-viewport.png) shows its real placement in the
three-column dashboard. The plan surface is substantially wider at desktop
([1400 × 790](evidence/plan-populated-1440-dark.png)),
and stacks at narrow width ([350 × 1468](evidence/plan-populated-390-dark.png)).
All measured document widths match their viewport, and panel scroll widths fit.
The board remains dark under [light system preference](evidence/board-populated-390-light.png);
the [plan in light preference](evidence/plan-populated-390-light.png) changes
palette. No browser page errors were recorded in these ten cases. The keyboard
test closes and reopens the initially expanded binding summary using Enter;
the evidence records the visible focus style. Retry click produces one
intercepted payload and disables that button while the connection is pending.
The sibling approve action remains enabled.

### Critique (agent assessment applying critique.md and critique-rubric.md)

Method is visual judgement using browser screenshots, semantic DOM, keyboard
and pending interaction, followed by integration with the bounded deterministic
scan. The same agent exercised both assessments, and the scan outputs were
available during the review; independent blinded assessment was not performed.
No native critique command or injected overlay was invoked. Scores apply to
the sampled dependency review surface only.

Design specificity passes. The exact binding, actual status and separation of
distribution metadata, approval, and verification are domain-specific. Familiar
native disclosure, restrained neutral surfaces, system sans, monospaced
operations, compact state badges and visible border are intentional Operate
conventions. They help review dense technical facts. Keep the clear
informational-metadata disclaimer and explicit declaration-missing message.

| Heuristic | Score / 4 | Evidence and next point |
| --- | ---: | --- |
| Visibility of status | 3 | Pending text and readiness are explicit; F2 brings the result closer to the action. |
| Match to real world | 3 | Exact binding is familiar to operators; F4 clarifies prerequisite wording. |
| User control | 3 | Selection/disclosure available; F3 makes selection safer during pending. |
| Consistency | 3 | Both hosts share implementation; F5 checks focus consistency across host schemes. |
| Error prevention | 2 | Explicit approval and visible binding, selected by default; F3 improves decision safety. |
| Recognition over recall | 3 | Facts are grouped; F2 reduces scrolling between decision and status. |
| Flexibility/efficiency | 2 | Keyboard disclosure works; F1 enlarges compact affordances. |
| Aesthetic/minimalist | 3 | Dense fields are necessary; F2 improves hierarchy without hiding exact evidence. |
| Error recovery | 3 | Retry and failure guidance present; F2 makes feedback easier to locate. |
| Help/documentation | 3 | Useful scope disclaimer; F4 makes tool instructions more actionable. |
| **Total** | **28/40** | Good baseline with concrete improvement areas. |

Cognitive load is moderate. Single task focus, grouping, progressive
disclosure, low choice count and recognition are present. Hierarchy and
chunking are weaker: the populated panel starts with seven package facts and
then nine binding facts, and the one-decision-at-a-time guideline is strained
by parallel retry and approval actions. Narrow height is ~57% greater than
desktop even with verification details collapsed. The user must scroll to
reach controls, but no horizontal overflow was observed. An expert reviewer can
use the precise values; a rushed operator may overlook which binding is
selected; a keyboard or low-vision operator encounters the compact summary
and focus ring. Physical touch and screen reader personas remain untested.

| Finding | Severity | Location, impact, disposition |
| --- | --- | --- |
| F1 Compact disclosure targets | P2 | `dependency_review.css` summary text has no padding; measured board summary 15px high, plan ~20px. Buttons ~26.6px high. Improve target spacing and focus in later UI work; preserve density. Actual WCAG target-spacing exception not evaluated. |
| F2 Priority/feedback distance | P2 | Populated board screenshot places approval and retry below binding and package metadata, with readiness at bottom and pending feedback at top. At narrow width ~1241px tall. Consider co-locating decision and relevant status while keeping exact facts accessible. |
| F3 Approval decision while retry pending | P2 | `dependency_review_ui.js::runAction` disables only the invoked button. Selection is initially checked. Separate actions may be appropriate but UI should make concurrent intent explicit; downstream review authorization semantics before changing it. Server concurrency safety was not evaluated. |
| F4 Missing-declaration language | P3 | Incomplete screenshot includes internal tool names and long instructions. Experienced operators need the terms; consider a short first action followed by detail. |
| F5 UA focus color discrepancy | P3 | Board stays dark but summary outline computes to rgb(16,16,16) auto 1px when OS preference is light, against rgb(26,29,36). The actual light-preference screenshot shows a bright outer outline. Preserve this visible native focus and verify other controls before inferring a defect from the computed color alone. |

Question for later UI work: how much exact installation detail must remain
visible before the first explicit selection? Keep required approval facts visible
or accessible in the same decision context. Findings are advisory input for the
visual-contract and later UI audit work. No changes to product UI were made.

### Technical audit (agent assessment applying audit.md)

Implementation integrity passes for the sampled surface: repeated component
structure, domain-specific semantics, production shared renderer and
meaningful state affordances. The detector alone cannot certify it.

| Dimension | Score / 4 | Observations |
| --- | ---: | --- |
| Accessibility | 2 | Native buttons/details, label-wrapped checkbox, region name and role=status feedback. Compact F1 targets and limited keyboard-path coverage. F5 computed focus signal was visually checked. |
| Performance | 3 | Small local DOM-only renderer; no animation or images needed. Replaces panel children on projection updates, which may reset focus. No measured timing benchmark. |
| Theming | 3 | Shared host variables and system fonts, semantically colored states. Hardcoded status border colors and preference-dependent UA focus warrant theme consistency checks. |
| Responsive design | 3 | Stacked fields under 42rem, wrapped URLs/hashes, no horizontal overflow at 390px; small summaries and long vertical decision path (F1/F2). |
| Implementation integrity | 3 | Shared renderer, no synthetic anti-pattern defect confirmed within the panel; F3 interaction ambiguity. |
| **Total** | **14/20** | Good, address weak dimensions. |

Measured contrast using WCAG relative luminance for normal text: board text
`#e8eaed` on `#1a1d24` 13.99:1, warning `#fbbf24` on same 10.10:1,
muted `#9aa0a6` 6.39:1; plan dark text `#e8e8e8` on `#2a2a2e`
11.67:1; plan light warning `#92400e` on `#f4f4f5` 6.45:1.
The computed focus color in F5 is 1.13:1 against the board panel; the actual
light-preference screenshot shows a bright UA outer outline. Computed outline
color alone would incorrectly flag this summary as invisible. No complete WCAG conformance
claim. Tab order beyond the tested disclosure, touch gestures, zoom, screen
reader announcements, cross-browser behavior, reduced motion outside this panel,
and end-to-end backend safety/performance remain untested. No images or animated
panel transitions to audit. Priority count across critique and audit is
0 P0, 0 P1, 3 P2, 2 P3 (same shared findings and observations). Suggested later work is
accessibility/hardening first, then hierarchy refinement and polish with a
fresh browser pass. The Feature's scope reserves actual UI fixes for later work.

### Deterministic detector

Actual commands are `impeccable detect --json --no-config <relative-path>`
in a scratch copy of six relevant owned files. Individual static files
and a combined markup invocation are recorded in native.json. Run bounded
per-file to identify a failed input separately. The detector has no arbitrary
UI-quality guarantee.

| Input | Exit | Primary findings / limitations |
| --- | ---: | --- |
| dependency_review.css | 0 | JSON [] |
| dependency_review_ui.js | 0 | JSON []; no demonstrated JS DOM execution or rule coverage |
| war_room.css | 0 | JSON [] |
| plan_viewer.css | 2 | Two side-tab warnings at lines 573 and 795 |
| war_room.html | 0 | JSON []; stderr linked architecture_tab.css unreadable, color/custom-property analysis incomplete |
| plan_viewer.html | 0 | JSON [] |
| combined templates | 0 | JSON []; same missing unrelated architecture stylesheet diagnostic |

Both side-tab findings are valid pattern detections in plan chrome outside
the dependency panel (paired C4 review thread and inline comment compose).
They visually mark review context intentionally; defer any evaluation to that
surface owner. No detector finding in the scoped panel was independently
confirmed as a defect. The main rendered issues (F1–F5) require semantic and
interaction assessment. These are static copies with no injected detector
overlay, not a native rendered URL scan. The browser and detector used no
network service. Static root-relative stylesheet resolution is incomplete where
reported; production browser requests nevertheless load all actual local
stylesheets from the repository. No ignore rules were authored, and no
automatic fixes ran. No critique/audit snapshot storage or remote report
commands were run; this work record preserves the actual assessments.

## Context resolution and generation exercise

The inspected pinned source is decisive about resolution:
- `context.rs::resolve_context` selects conventional case variants via
  first-existing precedence, project ancestors and fallback directories
  (.agents/context, docs). It consults IMPECCABLE_CONTEXT_DIR only when both
  product and design paths are absent. `load_context` reads actual text bytes.
- `context_cli.rs::run_with_hook_repair` emits RESOLVED_CONTEXT and
  targetExists, may repair enabled hook wiring and emits other directives.
  Context boot has side effects beyond reading files in some configurations.
- `design_lookup.rs::run` resolves the same context and reads its design;
  `lookup` searches frontmatter, sections, .impeccable/design.json, compacted
  archive when indicated, and relative referenced token files beside the
  selected design. Lookup output is bounded. It does not enforce Cascade
  ownership.

The probe uses real native calls with two Git-boundary-shaped disposable
layouts, root and child architecture sentinels, a separately named visual
input, a PRODUCT.md with schema marker, individual source/sidecar markers,
and a split-layout extra target architecture sentinel. These are fixtures
for file resolution, not actual Cascade registration or a production adapter.
The report contains their individual before/after digests including the
tracking files and the real checkout's tracked architecture file hashes.

| Invocation / decision | Colocated | Split |
| --- | --- | --- |
| context + lookup at root | DESIGN.md / ROOT_ARCH_MARKER | PRODUCT.md only / no DESIGN.md |
| target ui/index.html | ui/DESIGN.md / CHILD_ARCH_MARKER; inherits root PRODUCT.md | PRODUCT.md only |
| target ui/UI-DESIGN.md | Child architecture again | No visual input |
| --design-path ui/UI-DESIGN.md | Exit 0, ignored; child architecture | Exit 0, ignored; no design |
| IMPECCABLE_CONTEXT_DIR with project product present | Child architecture again | Product only |
| Same environment fallback in empty cwd | Both staged paths; projectRoot still empty cwd | Same |
| External staged target via --target from fixture checkout | Both private files; visual + sidecar markers | Same |
| cwd stage + target ui/index.html | Both staged conventional files and visual marker | Same |
| Missing target | Exit 0, targetExists false; lookup still reads stage | Same |
| Ambiguous DESIGN.md/design.md | Exit 0; first variant wins | Same |

The private cwd with an existing copied target produces the clearest path
contract. Staging only docs caused token file lookup to miss the relative
source. Copying the referenced styles/tokens.css under the selected
DESIGN.md's directory produces the actual `--marker-token: #e8eaed
(styles/tokens.css:1)` and `SIDECAR_MARKER` lookup lines. A separate
real-panel context invocation uses copies of production CSS/JS/templates and a
synthetic visual marker referring to cascade/war_room/static/war_room.css;
lookup returns `--panel: #1a1d24` with the original source-relative path.
Boot reports no visual implementation in the tiny synthetic fixture despite
HTML being present; the engine's bounded conventional source-directory search
does not establish the maturity of this product. Browser evidence supplies
that fact.

**Agent generation/refinement destination exercise.** The upstream playbooks
are agent instructions rather than executable authoring commands. The pilot
uses synthetic fixture facts only. Init selects the stage's PRODUCT.md on
missing-product boot, creates a minimal schema-marked product record, and
reopens it. No actual new product decisions or interview answers were
invented: the fixture role and intent are explicitly synthetic. Document scan
mode uses the fixture token and incumbent markup, adds an observed panel
component note to the staged DESIGN.md (simulated authorization for a fixture
refresh), and attempts the actual sidecar stamp. Polish reads the resulting
staged visual context and creates a short refined candidate preserving the
fixture text. The agent applies the Feature's explicit visual-destination
allowlist in the experimental script, copying the candidate to only
ui/UI-DESIGN.md. Attempts at DESIGN.md, ui/DESIGN.md (mapped architecture
in split), a symlink to architecture, traversal to tracking, an absolute path,
and an unsupported undeclared destination all refuse. Missing/ambiguous
visual context and missing target exercise native permissive resolution followed
by the agent's refusal. This is a destination-selection experiment with
concrete writes and hashes, not a tested general-purpose validator.

Actual init/document/polish context commands, post-generation lookup, and the
two fixture digest comparisons are in native.json. The reference init confines
product generation to resolved PRODUCT.md; document requires conventional
DESIGN.md and a sidecar and requires consent to refresh existing docs.
Polish reads resolved visual guidance and prioritizes preserving incumbent
behavior. Direct document generation in an actual product checkout is unsafe.
The upstream reference asks for a sidecar stamp; the binary returns exit 1
"Unknown command: design-sidecar" in both disposable layouts even though the
pinned archive router contains it. No fabricated fingerprint, upgrade, or
repair was attempted. Sidecar lookup still reads synthetic component text
without successful stamping and context reports stale sidecar. Treat write
support for sidecars as unproved with the approved binary. Scope the adapter
to validated markdown context and copied token inputs; do not promise stamped
sidecars or compacted archive operation. If upstream depends on them for a
future operation, refuse that operation or seek an Epic amendment.

## Recommendation and closeout

For Task 002, use existing ProjectContext target ownership and
resolve_design_ownership for architecture mapping. Require an explicit
product-relative surface, PRODUCT.md and UI-DESIGN.md path; reject missing,
ambiguous, traversal/absolute, symlink/architecture aliases, unsupported
layouts and non-existing targets. Prepare a private conventional context
directory with copies (no architecture files, no links to real files), restore
only needed relative token/source paths with provenance, and run the pinned
engine with private cwd, target and offline flags. Verify actual resolved
product/design paths and content/digests, target existence, and lookup outputs
before allowing agents to use results. Inspect generated candidate and recheck
the exact visual destination on authorized application. Retain source revision
and relevant digests and delete staging even on refusal; retry from current
inputs. The native engine is permissive, so a successful return code is
insufficient. Private staging demonstrated the safe input route and a
markdown-only generation destination; a production guard including path races,
real registration, retry and source refresh remains Task 002/003 work.
This is an ownership boundary for cooperating code, not an OS sandbox.
The native binary's sidecar-write limitation and static detector limits are
explicit downstream constraints.

Architecture review against the pinned root `0e0435fa1db2f3086f5755d2021ebe10e94cba07`
and Workspace `9010e5c840f15f241ded17dad073ba8e11b01e1d` design sections,
current War Room design and the feature-pinned model at
`349a31602e533fa48259cd6257566d1c7c66f63c` confirms the relevant ownership
contracts (REQ-ROOT-VISUAL-CONTEXT-001, DEC-ROOT-VISUAL-CONTEXT-001,
REQ-WORKSPACE-VISUAL-001, DEC-WORKSPACE-VISUAL-001). The
[War Room visual specification section](../../../../cascade/war_room/DESIGN.md#visual-specification)
links to the future product-side file, whose implementation is Task 002.
The [Workspace design](../../../../cascade/workspace/DESIGN.md#visual-context-ownership)
describes staging, check, refusal and cleanup.

| C4 impact | Evidence and disposition |
| --- | --- |
| cascade-landscape / cascade-context | No new actor or external service; local read-only pilot. |
| cascade-containers | No new deployed container or persistent store; disposable fixture data only. |
| cascade-supervisor-components / cascade-team-components | No adapter implementation or role execution change; ownership proposal remains with Workspace. |
| cascade-war-room-components | Existing Dashboard UI mounted through the production board and plan paths, no code change. |
| cascade-workspace-code | Model contains actual `resolve_design_ownership` and `ProjectContext.design_path` Function and Method nodes; no new production symbols. Task 002 reconciles implementation and contract. |
| cascade-agent-code / cascade-task-code / cascade-watchdog-code | No role wiring modified; downstream Feature owns those consumers. |
| cascade-dashboard-code / cascade-war-room-http-code / cascade-architecture-browser-code / cascade-diagram-review-code | Real frontend assets captured with mocked transport; no HTTP or architecture browsing behavior changed. |
| Supplementary behavior | Workspace staging/refusal proposal holds for the experimental normal and missing/ambiguous inputs. No lifecycle design edit needed; actual adapter recovery verification remains Task 003. |

Reviewed designs and links above against the artifact-only diff; no
requirement/decision moved, no architecture ownership or source contract
changed. No integrated Code navigation/rendering or source pin publication was
attempted because this Task changes evidence only and independent architecture
proof is specifically assigned to Task 003. The referenced model view source
and existing source entry points were inspected. No delivery chronology was
added to design documents. Fixture architecture hashes match before/after in
both layouts, including tracking sentinels. Real checkout architecture files
were read-only; native probe verifies their byte digests before/after. The
focused existing dependency review UI test passed (1 test). Initial browser
replay assumption about the already-open binding was corrected to assert close
then reopen; the first successful screenshot pass emitted an asynchronous
cancellation diagnostic on closing an intercepted pending request. The final
replay resolves the synthetic request before closing and exits 0 with no page
errors. See committed evidence and subsequent supervised validation for
delivery status.
