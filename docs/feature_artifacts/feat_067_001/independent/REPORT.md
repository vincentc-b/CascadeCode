# Independent visual-context and architecture verification

Task task_067_001_003 checks the delivered product context, local compatibility
adapter and revision-pinned navigation at
`e09eb910c78e234ddc85ba9d1ed52aa622d71a1f`. The adapter implementation
originates at `ed0917d741787d72c442346317f0675cb951ce82`. The Feature plan
is `349a31602e533fa48259cd6257566d1c7c66f63c`. This work adds evidence and
focused regression cases; product code and authoritative architecture files
are byte-identical to the delivered revision.

## Inputs and reproduction

The registered Epic-local read-only inputs matched the approved SHA-256 pins.

| Dependency | Version | Digest |
| --- | --- | --- |
| Skill archive | 4.13.16 / cd6468b3fa292d0c1625ebf275e0221d14858b77 | 58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73 |
| Engine | 0.1.51+engine | 0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8 |

Existing Python pytest 9.0.3, Playwright 1.64.0, Chromium 156.0.8078.4,
Node 20.20.2 and Docker 28.0.0 were used. No installations or updates.
The pinned archive's actual critique, critique-rubric, audit, init, document,
polish and operate references were read. The per-member digests and version
metadata in [native.json](native.json) matched the pilot. Commands below
were executed from the task checkout. Outputs from independent reruns are
committed alongside this report. Absolute temporary paths in adapter.json
identify disposable directories which no longer exist.

```sh
PYTHONPATH=. python docs/feature_artifacts/feat_067_001/independent/adapter_probe.py \
  ../epic_epic_067/.cascade/dependencies/epic_067/impeccable /tmp/visual-independent/adapter.json
python docs/feature_artifacts/feat_067_001/pilot/render.py /tmp/visual-independent/visual
python docs/feature_artifacts/feat_067_001/pilot/context_probe.py \
  ../epic_epic_067/.cascade/dependencies/epic_067 /tmp/visual-independent/visual
CASCADE_VISUAL_ENGINE=../epic_epic_067/.cascade/dependencies/epic_067/impeccable \
  pytest -q tests/workspace/test_visual_context.py tests/workspace/test_c4_source.py \
  tests/war_room/test_dependency_review_ui.py
CASCADE_BRANCH_BROWSER_EVIDENCE_DIR=/tmp/visual-independent \
  pytest -q -s tests/war_room/test_architecture_browsing_browser_journey.py -k visual-context
pytest -q tests/workspace/test_c4_render.py
```

## Context selection, generation and refusal

[Adapter probe](adapter_probe.py) runs the implemented entry points directly
against the actual product checkout and two disposable Git repositories with
real ProjectContext mappings. [Adapter results](adapter.json) retain input
digests, command argv/cwd/exit/stdout/stderr, candidate hashes, individual
refusal reasons and separate before/after path-to-digest tables. The script
compares exact byte maps before computing the displayed SHA-256 digests.

| Layout | Architecture files checked | Context result |
| --- | ---: | --- |
| Real checkout | 81 | Exact copied root PRODUCT and War Room UI-DESIGN; all 81 absolute and relative architecture destinations refused. |
| Colocated | 3 | ROOT/child DESIGN and ownership mapping unchanged; product and visual candidates applied through the explicit destination validator. |
| Split | 4 | Tracking root/child DESIGN, ownership mapping and separate target DESIGN unchanged; both candidates applied only in target. |

Every native context invocation for critique, audit, init, document and polish
was from a fresh private cwd with the actual copied surface and token paths,
private HOME/config/cache, offline/no-telemetry/no-update flags and a 30s
timeout. All 15 returned the expected projectRoot, productPath, designPath,
targetPath and targetExists. Both fixture documents had independent product,
visual and architecture markers. The real product summary contained the actual
audience, and the visual map identified Cascade War Room and its tokens.
The content and paths for the copied documents matched the originals.
Lookup returned the actual visual overview and --panel #1a1d24 on real
inputs, and VISUAL_MARKER plus --marker-token #e8eaed in both fixtures.
No architecture sentinel appeared in the tool-selected context. The initial
real-context assertion incorrectly required the full overview in boot's
summary; the corrected check verifies the visual map plus the distinct
Mode: **Operate** in actual lookup and the exact staged bytes.

Init guidance updates the resolved product record while retaining its schema
marker. Document uses existing token/source facts under the canonical visual
headings. For each layout, the probe made reviewed scratch Markdown candidates;
the two fixtures applied them through the returned authorized destination,
while the real context candidates were inspected and discarded. Polish guidance
first reads the system and then refines a local defect. The sample candidate
adds a named main landmark to a fixture surface, preserving its displayed
text. This is a staged exercise without a production UI edit. Critique and
audit use the separately reproduced rendered evidence below. These five verbs
are agent playbooks; their native context commands prepare input for the
agent's assessment or edit.

Both fixture layouts refused traversal, absolute architecture paths, reserved
architecture names, symlink aliases, a case-ambiguous product and a missing
visual declaration. The existing focused tests additionally check hard links,
empty/missing documents, wrong surface, token traversal, symlink substitution
during an open stage, and overlapping roots. The probe also refused overlap,
invoked a missing executable inside a stage after writing abandoned candidate
bytes, confirmed FileNotFoundError and scratch removal, then changed both
product and visual inputs, resolved afresh and verified the fresh native
context and lookup markers. Normal and exceptional cleanup preserve exact
architecture bytes in both repository roots. Abrupt process kill cleanup
is outside this proof; the design explicitly permits abandoned scratch with
no authority for future operations.

The actual document-sidecar stamp returned exit 1, unknown command, in all
three contexts. This reproduces the approved pilot's unsupported operation.
The engine's summary, dead-path diagnostic for copied architecture links,
hasVisualImplementation=false and permissive fallback on missing target
are also reproduced. These require caller verification and real rendered
evidence. Creation of missing product/visual documents, live hook repair,
sidecar stamping and full project runtime staging are outside the supported
adapter path. No full Impeccable workflow success or setup repair is asserted.
The captured output includes untrusted upstream directives; they were
recorded as diagnostics and no automatic migration was applied.

## Independent rendered and detector replay

Replay used the actual shared HTML, CSS and JS with intercepted synthetic
responses, no live operator records, secrets or real actions. Production
source digests matched the first pilot. [Browser measurements](browser.json)
and fresh screenshots reproduce ten board/plan state and viewport cases.
All measurements, focus, error counts, request paths and stable action fields
matched the pilot. Only generated pending request IDs varied. Document width
matched the viewport and panel content stayed within its horizontal width.
No page error was recorded in the ten cases.

| Board state | Desktop 1440×900 | Narrow 390×900 |
| --- | --- | --- |
| Populated/blocked | [673×789](board-populated-1440-dark.png) | [311×1241](board-populated-390-dark.png) |
| Declaration missing | [673×209](board-incomplete-1440-dark.png) | [311×310](board-incomplete-390-dark.png) |
| Retry pending | [673×811](board-pending-1440-dark.png) | [311×1278](board-pending-390-dark.png) |

The [desktop placement](board-viewport.png) and
[light plan](plan-populated-390-light.png) confirm the incumbent Operate
identity and host-specific theme. In the narrow populated case, the exact
binding remains readable and long identifiers wrap. Incomplete guidance
gives a specific prerequisite and separates installation approval. The
selected checkbox, disclosure, action labels, pending status and metadata
disclaimer provide domain-specific decision affordances. The actual keyboard
disclosure closes and reopens with Enter and remains visibly focused.

Independent visual and technical assessment applied the pinned critique
rubric and audit dimensions to the sampled panel. The specificity and
implementation integrity verdicts are consistent with the pilot. The
recorded material findings and dispositions remain supported.

| Finding | Independent observation and disposition |
| --- | --- |
| F1 P2 | Summary 15px and action buttons 26.59px high in board; confirm compact-target concern. Preserve density and assess target spacing later. |
| F2 P2 | Narrow populated height 1240.58px. Approve and retry follow detailed metadata, readiness at bottom, pending feedback at top. Confirm hierarchy/feedback concern; later UI work should retain access to exact facts. |
| F3 P2 | Retry emits one synthetic intercepted request and disables only retry; prior checkbox remains selected and sibling approve enabled. Confirm interaction ambiguity. Server concurrency and authorization semantics require separate evidence before a change. |
| F4 P3 | Missing declaration explains internal tool names read_dependency_manifest and write_dependency_manifest; message wraps, remains readable. Later copy refinement may foreground first action. |
| F5 P3 | Light preference board has dark theme, computed dark UA outline but screenshot shows a bright outline; plan light shows a dark focus ring. Confirm cautious disposition; no invisible-focus defect established. |

The heuristic review supports the pilot 28/40 and audit 14/20 as scoped
baseline judgements. The evidence supports clear state, domain language and
grouped details, with weaker target size, decision priority and concurrent
intent. For accessibility, semantic buttons, native details and visible
focus are present; actual pointer spacing exceptions and screen readers
are untested. Performance evidence is limited to local DOM rendering and
page error observations; no latency benchmark. Responsive evidence is
limited to the sampled widths. Static theme/token checks and the two
rendered schemes support the existing visual guidance.

The actual detector ran separately on the same six source files with
`detect --json --no-config <relative-path>` and on the combined templates.
It reproduced exactly the two plan-viewer CSS side-tab warnings at lines
573 and 795, outside the panel, and the missing linked architecture_tab.css
diagnostic on the staged template. The four other individual inputs had no
findings; the plan CSS exit was 2 and remaining exits 0. Nothing in the
detector establishes the rendered interaction findings. See native.json
for full output and the original [pilot dispositions](../pilot/REPORT.md).
No auto-fix or ignore rule, browser injection, URL detector scan, alignment
overlay, snapshot persistence, live setup, independent blinded assessment,
physical touch/zoom or complete accessibility certification was performed.
The degraded single-context assessment uses actual static detector and
intercepted Chromium evidence; full upstream two-agent orchestration was unexecuted.
Questions skipped: delegated run.

## Architectural review and pinned navigation

Read current root [DESIGN.md](../../../../DESIGN.md),
[Workspace](../../../../cascade/workspace/DESIGN.md),
[War Room](../../../../cascade/war_room/DESIGN.md),
[Agent](../../../../cascade/agent/DESIGN.md) and
[Task](../../../../cascade/task/DESIGN.md) designs against the delivered
implementation and the pinned Feature plan. Root design bytes match Epic
pin `0e0435fa1db2f3086f5755d2021ebe10e94cba07`; Workspace design and all
four architecture files match the Feature's artifact pin
`eb4fd1e41ce08eb02358b7756738810d39b9ab9c`. The current root and Workspace
each own their scoped visual requirement and decision once. War Room links
the root IDs and local visual file. Workspace links ProjectContext,
resolve_design_ownership, the real adapter and the native view. Agent/Task
playbook entry points are unchanged for this Feature; no visual adapter
wiring has been added to role boot. No delivery IDs, chronology or duplicate
requirement declarations were found in the scoped visual design sections.
Existing separate bounded-prompt changes in Agent/Workspace are inherited
and outside the visual diff. All relevant linked files and local headings
were inspected.

| View | Independent impact reconciliation |
| --- | --- |
| cascade-landscape, cascade-context | Existing external systems, operators and providers unchanged; the engine is explicitly local caller tooling. |
| cascade-containers | Existing target/tracking and supervisor boundaries. No runtime service or persistent store introduced; private scratch is a filesystem ownership boundary. |
| cascade-supervisor-components, cascade-team-components | Workspace owns explicit visual resolution; existing ownership flow via ProjectContext.design_path remains. |
| cascade-war-room-components | Existing Dashboard shared panel and renderer; visual design link gives guidance with no product UI change. |
| cascade-workspace-code | Six native custom Code elements, correct component owner, source path/symbol, declaration kinds, includes, mapped relationships and contract entries. |
| cascade-agent-code, cascade-task-code, cascade-watchdog-code | Existing planning turn, boot and playbook-loading interfaces unchanged by the adapter. |
| cascade-dashboard-code, cascade-war-room-http-code, cascade-architecture-browser-code, cascade-diagram-review-code | Existing source, render and browse entry points used directly; no new runtime behavior needed. |
| Supplementary behavior | Workspace flow matches resolve, current byte reopening, copy/verify, candidate/destination check, cleanup and fresh retry. Unavailable engine is a caller-side refusal. |

All six model declarations were checked against parsed source and contract
element identities. In `cascade/workspace/visual_context.py`, VisualContext
(line 21) and StagedVisualContext (29) are dataclasses, VisualContextError
(16) is a class, resolve_visual_context (85), validate_visual_destination
(77) and stage_visual_context (107) are functions. The code elements use
the correct element.component.workspace parent, and the custom view
cascade-workspace-code includes each. Actual caller and return edges agree
with source. The native model fragments and contract are in
`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5`.
No diagram edit was needed for evidence-only work. The parent and child
interfaces agree, including the cooperating-filesystem isolation caveat.

Extended the existing real-browser journey with the visual-context family.
It uses the complete authored model and actual cascade source copied into
a disposable Git repo and committed together at fixture revision
`564ec4014887eed2486dd49a4db56f3afac1034b`. Production/model bytes were taken
from the delivered task revision above. This isolates the run from live
review state. Chromium followed context → Cascade → containers → supervisor
→ components → Workspace → native Code. It selected each adapter function,
reloaded its deep link, confirmed the selected node and unchanged URL,
opened pinned source containing the symbol in the preview and confirmed the
fixture revision in provenance, then used Level up to return to components.

Pinned-source screenshots:
[resolve](resolve_visual_context-pinned-source.png),
[stage](stage_visual_context-pinned-source.png),
[destination](validate_visual_destination-pinned-source.png).
[Navigation measurements](visual-context-navigation.json) show one ready
render operation with one attempt for the entire journey, including all
reloads. The cold snapshot took 91.37s and warm traversal including three
reloads, pinned-source reads and browser interactions took 87.49s. This
measured artifact reuse on this host. The renderer
ran with the existing pinned Structurizr image and 180s timeout, 1536m
memory, 2 CPUs, 256 PIDs and 512m tmpfs. Each Code view remained reachable.
The real browser journey passed (1 passed, 10 deselected, 186.49s). The
server logged incidental fixture endpoints returning 503/404 and broken
pipes during reload; the architecture snapshot and resource reads
completed and the assertions passed.

Source-contract regressions now include changed component ownership for
the actual adapter node and renamed/deleted versions of each representative
source symbol. These use the existing validator and pinned-source declaration
gate. They refused the mutations. The focused native/source/UI command
with CASCADE_VISUAL_ENGINE set passed 113 tests in 19.72s. The dedicated
renderer suite passed 7 tests in 96.10s, including the real pinned render,
binding manifest, cached artifact reuse, corruption and stale-provenance
refusals, immutable offline container contract, source drift and cancellation.

## Disposition

The demonstrated scope is suitable for the Feature owner's compatibility
decision: selected existing product/visual documents, explicitly copied
sources, offline native context and lookup, bounded candidate generation,
refusal and replay, and revision-pinned local architecture navigation.
No material architecture or context ownership defect was found in that
scope. The unsupported sidecar stamp, initial context creation, optional
live workflow and full critique orchestration remain explicit limitations
for the Feature owner and downstream workflow work. Any expectation for
those operations requires a separate owner decision; the existing supported
markdown path does not require a new dependency or product change.
F1–F5 remain advisory findings for later UI audit work. No Feature lifecycle
mutation or production implementation correction was made.
