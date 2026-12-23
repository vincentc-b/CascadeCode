# Independent scoped UI workflow proof

Task task_067_002_003 reviewed candidate `e7a58ec8960dcad19e92ceccfba558c75a006c52`
against Feature plan `acf01bc38420a02b04ce6831a80694808ff16e79`,
architecture proposal `e7098d2831e9e3bbb1db00ba5d6a4ee856a97723` and
implementation `219f424effd8d18a839f9b89258544d245680b2d`.
The proof adds tests and work evidence. The candidate product, skill,
design and architecture bytes are preserved.

## Disposition for the Feature team

The source-level wiring, independent guarded tool transport, branch-local
dispatch and checkpoint restart regressions, local visual adapter and
revision-pinned browser navigation passed in the scopes described below.
The real Codex workflow reached Epic planning and minted a Feature with
explicit UI implementation and independent review requirements. It stopped
at the normal Epic planning gate at the end of a bounded provider execution.
The required actual provider-facing Task mint, two Task assignments and
dispatches, SWE execution/self-review, provider-backed restart, delivery and
Boss closeout remain **unverified**. Acceptance criteria 2 and 5 of the Feature
still require this evidence. Route the outstanding proof to the Feature team;
the observed evidence does not justify marking the workflow complete.

## Provider discovery and real lifecycle

[Provider inventory](provider.json) was refreshed using
`probe_providers`, `refresh_provider_inventory`,
`probe_provider_compatibility` and `preflight_provider_capability`.
The accepted provider is Codex. The candidate project configuration retains
Cursor as the default, Codex role-size mappings and Claude launch settings.

| Provider | Observation and disposition |
| --- | --- |
| Codex | Installed, authenticated via environment, required CLI/tool-host compatibility observed. gpt-6.2-sol is offered and the Feature and SWE medium reasoning selections pass capability preflight. gpt-5.6-sol is also offered. Actual gpt-6.2-sol/medium manager process and guarded tools exercised in isolated fixture. |
| Cursor | SDK installed and compatible, inventory reports not_authenticated. Configured Cursor defaults therefore fail availability preflight. No actual turn. |
| Claude | CLI absent, authentication missing, no configured tier models. No actual turn. |

The [local probe](local_workflow_probe.py) initialized a distinct local Git
project with the candidate's repository playbooks and provider mapping.
Automation uses the existing disabled/local mode so the fixture requires no
external forge or publication. Architecture evidence remains required. The
human-authored initial backlog brief is fixture input. The production
selection admission, activation, boot, kickoff, graph and MCP tool path
performed the following real operations. No mocked transport, synthetic
sign-off, Task frontmatter edit or direct Task mint was used.

- Fixture initial product commit `2b506ef51f38f95354c37fdaa9d4d83ed39ed127`.
  The initial brief is separately committed by the normal document store.
  Selection confirms all five roles as Codex / gpt-6.2-sol / medium, flex off.
- EpicActivated run `5ccd5da4c76346df8cb0dc1ed4aa9da3` is present in
  the real SQLite checkpoint, with actual read_doc, list_children and
  mint_feature tool messages. [Initial checkpoint](workflow-checkpoint.json)
  captures the earlier pending manager checkpoint and message digests.
- Provider execution created dependency manifest, review and bootstrap
  revision 1 and ran seven read-only verification operations for the approved
  local engine, archive, Chromium and existing Python dependencies. All
  seven completed successfully in [the actual attempt ledger](provider-dependency-evidence.json).
- Real mint_feature committed the [fixture Feature](provider-minted-feature.md)
  at `a4fc4a6`, with accepted provider/model metadata and the explicit
  requirement to mint both child Tasks with the UI adapter via skills metadata.
  The Feature remains backlog. Its initial plan reports an import failure
  for cascade.workspace.visual_context in its planning executor. This is
  provider-reported evidence requiring recheck in the eventual SWE checkout;
  the independent local adapter runs below succeeded.
- The native local shell returned 143 while the bounded child process
  was still running. The child completed additional guarded tools and
  terminated at the 240-second bound. A normal resume_inflight invocation
  returned without advancing the pending manager checkpoint at that time.
  Final read-only [plan readiness and checkpoint](provider-final-state.json)
  showed architecture_proposal_missing and both Epic role sign-offs missing.
  The pending graph node is manager, with no completed role-turn receipt.
  The fixture has no Tasks. The approval gate therefore prevents normal
  Feature dispatch. No lifecycle evidence was fabricated to progress past it.

A real continuation requires completing Epic planning/architecture sign-off
on the existing normal path before approval and Feature dispatch. The probe
records the concrete missing gates; invocation availability alone does not
establish completed execution. The fixture does not demonstrate branch-local
provider mint/reload, full UI review or final Boss delivery.

## Local adapter and rendered UI review

[Identity record](pins.json) confirms adapter 1.0.0, archive 4.13.16 /
cd6468b3fa292d0c1625ebf275e0221d14858b77, engine 0.1.51 and archive/executable
SHA-256 equal to approved manifest revision 1. Inspected the pinned actual
SKILL.md and portions of Operate, critique, critique-rubric, audit, polish and
craft-floor references; recorded their member digests. No upstream launcher
or additional setup. The package review acquisition limitation remains
informational.

Reused the independently authored adapter probe against this candidate.
[Actual adapter output](adapter.json) records native command arguments,
private staged path, exit status, diagnostics and resolved context with
product/visual/source digests. Fifteen supported context/lookup pairs across
real, colocated and split layouts matched declared input paths and markers.
All architecture bytes compared equal before and after (81 real, three
colocated, four split). The two fixture layouts applied reviewed scratch
candidates to validated explicit destinations. Missing inputs, path escape,
aliases, reserved architecture names and overlapping roots were refused.
The missing-engine exercise discarded scratch, and fresh resolution after
changing product and visual inputs returned the new context. Native
design-sidecar stamp returned unknown command; the supported guidance route
uses context and design-lookup with agent references. The deliberately
[unavailable browser](browser-refusal.json) failed to launch as expected
and supplies no rendered evidence for that one attempt.

Replayed the existing actual War Room HTML/CSS/JS with synthetic intercepted
records, rather than relying on preserved screenshots. [Browser measurements](visual/browser.json)
cover 10 populated, missing and retry-pending states across 1440 and 390px,
including light plan and dark board. Fresh [desktop](visual/board-populated-1440-dark.png),
[narrow](visual/board-populated-390-dark.png), [missing](visual/board-incomplete-390-dark.png),
[pending](visual/board-pending-390-dark.png) and [light plan](visual/plan-populated-390-light.png)
images show the incumbent Operate hierarchy. The narrow populated panel is
311×1241px; document width stays 390px, long bindings wrap, and the keyboard
disclosure has visible focus. The 15px disclosure and 26.59px buttons,
long narrow decision path and sibling approval remaining enabled during
retry reproduce the earlier F1–F3 advisory findings. Keep the established
density and exact binding access while routing those findings to the later
UI work. No UI changes or new audit automation were made. This is a bounded
single-context independent source/render replay, with no blinded critique
or full accessibility certification. These are existing product fixtures;
they are distinct from the unfinished real provider-generated UI Task.

## Independent source and architecture reconciliation

Reviewed [root](../../../DESIGN.md), [package](../../../cascade/DESIGN.md),
[Workspace](../../../cascade/workspace/DESIGN.md),
[War Room](../../../cascade/war_room/DESIGN.md),
[Feature](../../../cascade/feature/DESIGN.md), [Task](../../../cascade/task/DESIGN.md),
[Watchdog](../../../cascade/watchdog/DESIGN.md),
[Agent](../../../cascade/agent/DESIGN.md), [Boss](../../../cascade/boss/DESIGN.md)
and [Epic](../../../cascade/epic/DESIGN.md) against proposal and delivery diffs.
The root visual ownership IDs, Workspace visual contract and Watchdog skill
requirement/decision each have one owning declaration. Cross-links, current
rule wording and affected normal/refusal/restart flows agree with the source.
Existing upstream guidance and Task role text are conditional. No new
architecture publication or accepted snapshot edit was necessary for this
evidence-only change.

| Level/view | Reconciliation and verification |
| --- | --- |
| cascade-landscape, cascade-context | Operator, existing providers, local tools and forge retain their roles. Adapter adds no external system or service. |
| cascade-containers | Existing board/metadata, scoped Git trees and SQLite checkpoints retain persistence responsibility. Private visual scratch uses explicit cooperating caller ownership. |
| cascade-team-components, cascade-supervisor-components | Existing Feature, Agent, Watchdog, Task and Workspace boundaries cover mint, validation, load and invocation. No deployment change. |
| cascade-feature-code | mint_task and _validate_skills validate in the Feature product checkout, preserve future paths, deduplicate and persist metadata. |
| cascade-agent-code | run_planning_role_turn, mcp_tool_catalog and build_planning_custom_tools use scoped prompt source and shared optional string-array schema through guarded tool dispatch. |
| cascade-watchdog-code | dispatch_task, _dispatch_task, resolve_effective_skills, effective_skill_paths, planning_skill_root check admitted path and role defaults. Missing context handling limitation below. |
| cascade-task-code | boot_task_wired, refresh_task_playbooks, load_skills_context, apply_skill_playbooks, restore_active_task_runs and augment_swe_prompt_with_skill_paths load current Task text under existing fences and checkpoint in supervisor root. |
| cascade-teams-code | load_role_skills_context, shared planning and SWE prompt entries cover the common resolution and routing behavior. |
| cascade-workspace-code | _invoke_role_turn refreshes coding/testing runs prior to invocation under the graph lock. Existing visual context API remains the caller contract. |
| cascade-boss-code, cascade-epic-code, cascade-war-room-components | Existing role prompt, closeout and visual product contract remain applicable. No runtime edit to these components. |
| Supplementary behavior | Task diagram accurately shows normal boot, eligible retry and restart, live lease/integration skips and failure before continuation. Workspace staging/refusal/cleanup contract reproduced. |

[Source anchors](source-anchors.json) checks 20 actual model nodes against
AST declaration kind, source path/symbol, contract semantic identity and
native custom view includes. The source-contract test extends changed-owner
and renamed/deleted symbol refusal coverage to six representative nodes.
The actual browser journey traversed context → Cascade → containers →
supervisor → component → Code → selected node → pinned source, reloaded
each deep link and returned via Level up. All six changed or shared views
passed in fixture revision `b81bf638ccf5d8b2391a1351ba652dd18a252a63`,
committed from the actual candidate source/model bytes in a disposable
repository. The native renderer used the pinned image, 180s timeout, 2 CPUs,
1536m memory, 256 PIDs and 512m tmpfs. [Structured navigation](navigation/scoped-skills-navigation.json)
records 95.41s cold and 177.54s warm navigation including six reloads and
source previews, with one ready operation/one attempt. Screenshots show
[Feature](navigation/_validate_skills-pinned-source.png),
[Agent](navigation/mcp_tool_catalog-pinned-source.png),
[Watchdog](navigation/_dispatch_task-pinned-source.png),
[Task](navigation/restore_active_task_runs-pinned-source.png),
[Teams](navigation/load_role_skills_context-pinned-source.png) and
[Workspace](navigation/_invoke_role_turn-pinned-source.png).
No per-view renderer start or unbounded render was observed.

Normal dispatch validates in the Feature checkout before cutting the Task;
boot resolves defaults plus assignments before coding; retry and restoration
refresh before invocation and preserve checkpoint fields. Existing integrated
tests prove changed/missing/invalid UTF-8/escaping assignments, live lease and
merge-ready skip, and branch-local playbook loading before trunk merge.
They use real Git worktrees and checkpoint storage with deterministic
provider seams. The real stdio test verifies mint metadata and the equivalent
Cursor custom tool schema. These remain integration/compatibility evidence.

One source-level concern for Feature ownership: planning_skill_root returns
the product root when no matching registry entry is found. Strict registry
read and document ownership checks apply when an entry exists. An active
scoped work item lacking its registry entry may therefore receive trunk
guidance if a caller reaches resolution before its other admission gates.
Existing unregistered local legacy projects need compatibility, but the
Feature's fail-visible missing-context requirement warrants a focused
active/missing-registry reproduction by the wiring owner. This review does
not claim that an ordinary admitted lifecycle reaches that state, and does
not change delegated source. The real fixture was registered.

## Reproduction and test evidence

Run from the candidate checkout with the existing environment:

```sh
PYTHONPATH=. timeout 240s python -u docs/feature_artifacts/feat_067_002/local_workflow_probe.py /tmp/new-isolated-ui-proof
PYTHONPATH=. python docs/feature_artifacts/feat_067_001/independent/adapter_probe.py ../epic_epic_067/.cascade/dependencies/epic_067/impeccable /tmp/adapter.json
python docs/feature_artifacts/feat_067_001/pilot/render.py /tmp/visual-proof
CASCADE_BRANCH_BROWSER_EVIDENCE_DIR=/tmp/code-proof python -m pytest -q -s tests/war_room/test_architecture_browsing_browser_journey.py -k scoped-skills
```

Observed native results:

- Production browser family: 1 passed, 11 deselected, 278.97s.
- Focused source contract, roles, skills, SWE, stdio, CLI, Boss and visual
  context suite: 191 passed, 2 skipped, 36.23s. The two engine-env tests
  skipped because CASCADE_VISUAL_ENGINE was not set in this run; the
  actual separate adapter probe exercised the engine.
- Selected branch-local restart, unchanged restart, live lease and
  merge-ready restart tests: 7 passed, 38 deselected, 30.36s.
- Selected skill-path mint tests: 3 passed, 18 deselected, 3.62s.
- Renderer contract, staging, drift and cancellation tests: 6 passed,
  1 deselected, 6.43s. The standalone real renderer/cache test was
  deselected because the actual six-view browser journey already ran the
  production renderer at the candidate revision.
- Initial wider focused run interrupted after 41 tests with exit 143;
  its incomplete output is not a passing suite. No whole-repository run.

The final supervised validation receipt binds the committed evidence and
focused test scope. A green test result does not resolve the incomplete
real-provider acceptance evidence above.
