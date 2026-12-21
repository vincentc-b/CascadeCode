# Visual context implementation evidence

Task `task_067_001_002`; base `74d2e4745120a5ce5681264c3afbf6aad30517cb`,
Feature proposal `349a31602e533fa48259cd6257566d1c7c66f63c`.
The committed pilot at `3abc5de64023295185f75f9660008842b4722c75`
([report](pilot/REPORT.md), [native evidence](pilot/evidence/native.json))
established that --design-path is ignored, conventional name lookup can select
architecture, and external scratch context works with existing copied target
and document-relative tokens. This implementation chooses the private-copy
route. There is no Epic contract amendment prerequisite for markdown-only
candidate review.

## Delivered scope and decisions

- [PRODUCT.md](../../../PRODUCT.md) uses the pinned product schema marker
  and platform heading. The audience, voice and identity observations are
  derived from the approved intent and rendered incumbent UI; inferred facts
  are identified in the documents. The
  [War Room visual specification](../../../cascade/war_room/UI-DESIGN.md)
  uses the canonical document frontmatter groups and headings from the pinned
  skill. Tokens are existing CSS values; component guidance is scoped to the
  shared dependency review panel and host styles. Pilot findings F1–F5 remain
  advisory input for later UI work.
- [visual_context.py](../../../cascade/workspace/visual_context.py) implements
  the proposed three entry points. VisualContext carries ProjectContext and
  the exact absolute document and source paths; StagedVisualContext exposes
  private cwd, relative target and conventional document paths. Token inputs
  are explicit and restricted to files beneath the visual document directory.
  They are copied at both product-relative and document-relative locations.
  No source tree, sidecar, hook configuration, or architecture document is
  imported implicitly. Resolve requires an existing root PRODUCT.md and
  explicit UI-DESIGN.md. Creation of missing context and full project
  staging are unsupported by this adapter.
- Fixed visual and product names, reserved architecture paths and repository
  root checks make architecture mapping lookup unnecessary. No call to
  resolve_design_ownership is added to the visual adapter; its existing
  dependency on ProjectContext.design_path is retained in the model. The
  fixture setup uses real resolve_design_ownership mappings, including split
  tracking. Context validation refuses path aliases, including hard links and
  case-ambiguous path components, even when the engine would pick a candidate
  by precedence. Overlapping repositories are outside the proven layout.
- Engine invocation and actual context verification remain the caller's
  responsibility, as does the authorized edit after reviewing a private
  candidate and rechecking the selected destination. The
  [README guide](../../../README.md#visual-context-for-ui-work) specifies the
  local commands, checks, pins, source refresh and failure handling. Stage
  cleanup covers normal exit and exceptions; a killed process may leave
  temporary scratch, which cannot authorize a later edit. This boundary
  assumes cooperating filesystem users. No shell sandbox, provider wiring,
  dependency installation, persistent state, or UI behavior change.

## Actual engine verification

Approved executable SHA-256
`0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8`
was checked before execution. `--version` returned `0.1.51+engine`.
Skill archive 4.13.16 at `cd6468b3fa292d0c1625ebf275e0221d14858b77`
and archive SHA-256 `58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73`
are bound by the pilot. No installation or update.

```sh
CASCADE_VISUAL_ENGINE=../epic_epic_067/.cascade/dependencies/epic_067/impeccable \
  pytest -q -s tests/workspace/test_visual_context.py
```

Seven passed including both native engine cases. Both fixture layouts used
`context --target ui/index.html --command document` and
`design-lookup --target ui/index.html overview marker-token` from a fresh
private cwd with private HOME/config/cache, offline/no-telemetry/no-update
flags and a 30-second bound. Both returned success, reported
`productPath=PRODUCT.md`, `designPath=DESIGN.md`, `targetExists=true`,
and the actual private projectRoot and target. Lookup returned
`VISUAL_MARKER (DESIGN.md:3)` and
`--marker-token: #e8eaed (styles/tokens.css:1)`. No architecture sentinel
appeared in context. Fixture root and child architecture SHA-256 values
before and after matched respectively
`c8d608bfd5f27c90b02579c39cb950a6a9dd7ce0e902eec2d549b58368b6a232`
and `fef469f5a2f6221a1dc68c3c1c350827454493fbf907014f3eac4bac8b32161f`;
each fixture also compared its exact mapping index digest. Tests simulate
candidate edits, exception cleanup, reopening changed source bytes, and a
changed destination alias during an open stage.

The README example was exercised with the actual candidate War Room source
and visual documents. Exact commands from a private scratch cwd:

```text
impeccable --version
impeccable context --target cascade/war_room/templates/war_room.html --command critique
impeccable design-lookup --target cascade/war_room/templates/war_room.html overview --panel
```

All three exited 0 with empty stderr. Context reported
`{"targetPath":"cascade/war_room/templates/war_room.html","targetExists":true,"projectRoot":"<private-stage>","productPath":"PRODUCT.md","designPath":"DESIGN.md","surfaceBriefReason":"not-found","hasVisualImplementation":false,"platform":"web"}`.
Staged product and design bytes matched the originals. Context showed
`Name: Cascade War Room` and the actual inferred audience. Lookup returned
`Mode: **Operate**`, `colors.board-panel: #1a1d24 (DESIGN.md frontmatter)`
and `--panel: #1a1d24 (static/war_room.css:5)`.
The actual source SHA-256 values were:

| Source | Digest |
|---|---|
| PRODUCT.md | a640fbfd359b4c2acb4126ab287977b8a41353cb2417a8d71284ac7737dc3c76 |
| cascade/war_room/UI-DESIGN.md | 5b35ad6390243e3f2d4e17e554ffa0ba668e370984a374f19b30751d948333a2 |
| cascade/war_room/templates/war_room.html | 1742a575cf0c98ca0f7d6165ba3ffa93c109cc3552aff5ba145f5507da3d956d |
| cascade/war_room/static/war_room.css | 02d6837bbd3da0c38a8629d843527fced9971bdbb4942209d2e9b20c709e999c |
| cascade/war_room/static/plan_viewer.css | 1fc7b9598cf09a9b2402643d4f0e3a40fb1a49e6d3b9ac8bd7ca07e1830ffd7b |
| cascade/war_room/static/dependency_review.css | 89bd182a7fa9e70f2c6ae6a0a1652fb3e6a4bc9e77e3f3d85333188b50816740 |

All 81 tracked architecture paths (hierarchical DESIGN.md and architecture/
files) were hashed before/after the real-context invocation with equality
asserted; SHA-256 of the sorted JSON path-to-digest map on both reads was
`895e47224bfd5ef30f6f510770e7ef9b17c83740a3e771fd974d143546f06ac4`.
These digests describe the task candidate at execution.

The longer documents trigger context's summary mode, so comparing the full
output to complete document text initially failed. The rerun compared the
actual staged bytes, resolved paths and distinctive visual/product markers.
The engine also emits `CONTEXT_STALE` (`design-md-dead-path`) because
architecture links are purposefully unstaged. The README records this expected
diagnostic, requires using full staged documents and prohibits automatic
repairs from tool output. The native boot's hasVisualImplementation=false
reflects its limited conventional source search; the real rendered pilot
establishes interface maturity. The earlier native sidecar stamp failure
(unknown command) remains an explicit limitation; direct document generation
in the product checkout is unsafe. Markdown candidate editing in the private
stage works, while native sidecar stamping and live setup are unsupported.
Critique and audit remain agent playbooks, with rendered evidence from the
pilot. No new assessment, UI changes, or automatic gate is claimed here.

## Design review and model reconciliation

Root `DESIGN.md` compared with pinned
`0e0435fa1db2f3086f5755d2021ebe10e94cba07`: the visual context requirement
and decision already establish product ownership and architecture review.
Workspace `DESIGN.md` compared with pinned
`9010e5c840f15f241ded17dad073ba8e11b01e1d`, and War Room `DESIGN.md`
reviewed against the existing visual section and final implementation.
Workspace retains REQ-WORKSPACE-VISUAL-001 / DEC-WORKSPACE-VISUAL-001
with concrete interfaces, source links, normal/failure/reopen flow and
verification references. War Room links actual product/visual docs and root
requirement; the prior architecture contract stays intact. The relevant
Agent/Task consumer boundary remains the existing scoped playbook entry and
has no new call path. Links resolve in the checkout. Changed design sections
contain current contracts and rationale with delivery attribution retained here.

| View | Final reconciliation |
|---|---|
| cascade-landscape, cascade-context | Same operators, external systems, model providers and authority; local explicit authoring tool, no new service. |
| cascade-containers | Existing runtime and repositories. Private filesystem scratch is local to the operation and persists no authoritative state. |
| cascade-supervisor-components, cascade-team-components | Workspace component description includes explicit visual context; same owner and existing wiring. |
| cascade-war-room-components | Existing Dashboard and renderer; War Room design links visual guidance, no UI behavior change. |
| cascade-workspace-code | Six native custom code elements scoped to Workspace: VisualContext (Dataclass), StagedVisualContext (Dataclass), VisualContextError (Class), resolve_visual_context, validate_visual_destination, stage_visual_context (Functions). Model, view includes and workspace.contract.json contain matching semantic IDs. Relationships represent actual validation, context consumption, result and refusal. Existing ownership / design_path edge retained. |
| cascade-agent-code, cascade-task-code, cascade-watchdog-code | No role resolution, runtime boot or provider wiring change. |
| cascade-dashboard-code, cascade-war-room-http-code, cascade-architecture-browser-code, cascade-diagram-review-code | Existing rendering and browsing entry points remain unchanged; proof uses production source. |
| Supplementary behavior | Workspace flow now describes current-source reopening, scratch staging, actual context check, explicit destination check, refusal and cleanup; interruption has no durable authority. |

Source-contract validation through `tests/workspace/test_c4_source.py`
passed; all six new symbols were checked with the repository's
`_require_pinned_source_symbol` against actual source bytes and declaration
kinds inspected. Workspace fragment and contract differences against the
Feature pin are scoped to added code elements/edges/view includes and the
component description. The pinned workspace.dsl and ancestor snapshots are
unchanged. Real pinned source publication and browser Explore / Level up /
deep-link, stale-source and warm-navigation proof belong to the independent
successor Task; they are not claimed here.

Focused preliminary command
`pytest -q tests/workspace/test_visual_context.py tests/workspace/test_c4_source.py tests/war_room/test_dependency_review_ui.py`
returned 104 passed, 2 skipped (optional native tests without explicit engine
path); native tests were separately enabled as above. Supervised validation
on the clean deliverable commit is the final Task gate.

The local pinned renderer check
`pytest -q tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache`
passed in 90.28 seconds. It validates the candidate model, all rendered views
and binding manifest, cache reuse, unchanged semantic comparison, and corrupt
artifact refusal. This is candidate render evidence, not the independent
revision-pinned browser navigation proof.
