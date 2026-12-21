# Planning scope and architecture handoff

Owner: Epic Manager. Work record for epic_067; this is not a published
architecture proposal or current architecture documentation.

## Scope and sequencing

Cascade minted four backlog Features after successful dependency admission:

| Feature | Dependencies | Outcome |
|---|---|---|
| feat_067_001 | None | Rendered pilot and proven visual context/architecture compatibility |
| feat_067_002 | feat_067_001 | Scoped role guidance, Task skills and provider execution/fallback |
| feat_067_003 | feat_067_001, feat_067_002 | Reproducible advisory audits and browser evidence |
| feat_067_004 | All three above | Substantive verified improvements across the UI inventory |

Feature stubs name implementation and independent proof Task responsibilities.
These are planning allocations, not minted Task IDs. The late Feature gives
shared styles one owner and divides navigation, operator panels and architecture
UI into bounded groups. Implementation remains delegated to Feature/Task teams.

## Diagram-impact inventory

Starting model sources are `workspace.dsl`, `model.dsl`, `views.dsl` and
`workspace.contract.json` under
`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`.
`architecture/design-mappings.json` records owning designs. View keys below
were checked against declarations; navigation has not been verified.

| Level and view keys | Owner | Required review/update and verification |
|---|---|---|
| Landscape/context: cascade-landscape, cascade-context | Root and cascade/DESIGN.md | Inspect pinned upstream tooling relationships. People and approval responsibility stay unchanged: no new role, hosted service or authority is proposed. Architect decides whether dependency relationships need edits. |
| Containers: cascade-containers | Root and cascade/DESIGN.md | Preserve supervisor/provider/UI/repository and tracking persistence boundaries. No new deployment boundary; helper scripts are not separate containers. Show explicit local tool/context relationships if absent. Verify both documentation layouts. |
| Components: cascade-team-components, cascade-supervisor-components | Agent, Watchdog, Feature, Task, Boss and Workspace designs | Trace planning/assignment/loading/provider/evidence/review through actual collaborators and existing gates. No new dispatcher is proposed. |
| UI components: cascade-war-room-components | War Room design | Cover shared styles and real surface/state inputs. Preserve server/API responsibilities. Style-only edits may leave static components unchanged, with a diff-grounded closeout reason. |
| Code: cascade-agent-code, cascade-watchdog-code, cascade-feature-code, cascade-task-code, cascade-boss-code | Respective child designs | Feature 2 T-skill-wiring implements demonstrated gaps; T-provider-proof checks actual final symbols, native Code/source contract and navigation. |
| Code: cascade-workspace-code, cascade-workspace-commands-code | Workspace design, subject to actual runner placement | Feature 1 T-context-proof and Feature 3 T-verification-proof own exact new adapter/audit symbol coverage. Architect selects the owner and intended entry points before publication; do not add fictional implemented symbols to the current source contract. |
| Code: cascade-war-room-http-code, cascade-architecture-browser-code, cascade-dashboard-code, cascade-comparison-render-code, cascade-diagram-review-code | War Room; Workspace for rendering | Feature 4 T-independent-ui-proof reconciles affected entry points, ownership, renamed/deleted symbols and pinned source links. Unchanged views need concrete final-diff reasons. |
| Supplementary behavior | Agent/Task/Workspace/War Room by behavior owner | Diagram normal context selection/audit/review plus ambiguity, missing capability, interruption and restart. Distinguish current-source evidence from retained stale results. |

Epic Architect owns committed DESIGN/model/source-contract proposal changes and
revision-pinned publication with exact plan/design/C4 references. Feature
Architects must name exact intended adapter/runner entry points and assign
native Code/source-link acceptance to implementation Tasks before sign-off.
New tooling placement remains a proposal choice, not an implemented subsystem.

## Inspected source anchors and lifecycle

- `cascade/watchdog/role_skills.py::resolve_effective_skills` merges role/SWE
  skills, deduplicates and validates; `load_role_skills_context` loads text.
- `cascade/watchdog/skills.py::effective_skill_paths` rejects absolute,
  traversal, symlink-escape and missing paths. This is not OS isolation.
- `cascade/task/skills_context.py::load_skills_context` reads validated files;
  `apply_skill_playbooks` seeds/updates graph skill_playbooks using existing
  checkpoint and queue-cursor mechanisms.
- Existing assignment/prompt anchors are
  `cascade/feature/mint.py::mint_task` / `_validate_skills` and
  `cascade/agent/graph_turn.py::format_role_skills_block`,
  `prepend_role_skills`, `format_turn_prompt`. Provider execution cannot be
  inferred from prompt assembly alone.
- Scan real `cascade/war_room/static/` and `templates/` inputs; explicitly
  exclude vendor/generated assets and verify actual rendered templates/states.

Normal proposed flow: UI plan -> scoped Task skill -> explicit visual context ->
pinned analysis/browser evidence -> owned improvements -> independent proof ->
normal review/integration/closeout. Task metadata/checkpoints retain assignment
and playbooks; existing work artifacts retain findings and source revisions.
No new store is proposed. Restart reloads scoped context and reruns current
source checks. Earlier evidence remains historical. Missing/ambiguous context,
unsupported input and unavailable tools/browser must be visible failures or
limitations. Pilot tests both documentation layouts and protects architecture
documents from visual selection and writes.

## Checks and explicit handoff gaps

Required delivery evidence: source-contract validation, supported local render,
design/source link resolution, actual context -> container -> component -> Code
navigation, Level up, deep-link restoration and pinned source opening. Trace
normal and failure/restart scenarios against code, test stale renamed/deleted
symbols, warm artifact reuse and render bounds; report measured performance.
A render alone is insufficient.

Located regression anchors include tests/watchdog/test_role_skills.py,
tests/watchdog/test_skills.py, tests/task/test_skills_context.py and
tests/war_room/test_architecture_browsing_browser_journey.py. They were not run
in this planning-only turn. No product behavior or dependency setup changed.

Manager inspection covered the root design and relevant Agent, Task, Watchdog,
Workspace and War Room ownership/lifecycle sections, the source anchors above
and view declarations. No DESIGN/model edits were made: full proposal authoring
is handed to Epic Architect, and the pilot has not selected a proven adapter.
This is an incomplete proposal handoff, not a no-change architecture decision.
Full design reconciliation, rendering, native Code navigation and publication
remain unverified. Neither role is signed off. After publication, both roles
must review the final revision before independent sign-off.

Actual checks: canonical dependency refresh returned satisfied; all four mint
operations passed admission. Feature edges, named proof ownership and success
criteria coverage were reviewed. Spec changes and decisions persisted through
Cascade. Remaining architecture gaps are prerequisites for plan sign-off.
