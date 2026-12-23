# Scoped UI guidance delivery

Task `task_067_002_001`, based on checkout
`9f69c6f1f7d9f5c71dbbf04abb03653dd7934efe` and the pinned Feature plan.
The supervised validation receipt binds the final committed tree.

## Guidance and input review

The [UI adapter](../../skills/ui-design/SKILL.md) version 1.0.0 uses the
Epic-local verified archive and native executable named in
[manifest revision 1](../epics/2_active/_dependency_manifests/epic_067.json)
and [verification evidence](../epics/2_active/_dependency_evidence/epic_067.json).
A read-only SHA-256 check in the registered Epic worktree returned:

| Artifact | Observed SHA-256 |
|---|---|
| impeccable-source.tar.gz | 58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73 |
| impeccable | 0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8 |

Inspected the actual commit-prefixed archive's ENGINE_VERSION (0.1.51),
.agents/skills/impeccable/SKILL.md (4.13.16), and reference members operate,
mode-operate, shape, critique, critique-rubric, audit, craft-floor, polish,
layout, harden, adapt, clarify, init, document and new-work. The verified
executable reported `0.1.51+engine` from a temporary cwd with private
HOME/config/cache and offline/no-telemetry/no-update flags. No acquisition,
installation, provider activation, hook or repair ran.

The [pilot](../feature_artifacts/feat_067_001/pilot/REPORT.md) and
[independent visual-context proof](../feature_artifacts/feat_067_001/independent/REPORT.md)
established private context staging, actual context/lookup output, preserved
architecture bytes in both layouts and bounded real rendered evidence on the
dependency review panel. Reused their documented limitations (unsupported
native sidecar stamping, summaries, unresolved scratch architecture links,
partial detector and browser coverage). The package-review acquisition
limitation remains informational per the Epic's approved dependency record.
This Task did not repeat those runs or claim their execution at this revision.

Updated the existing Product Manager, Design, SWE, Code Reviewer and
Engineering Manager guidance for conditional planning, explicit Task skill
assignment, implementation, self-review and independent review. The ordinary
role defaults and authority boundaries remain intact. README documents
initialization, explicit repository-local upgrades and provider-neutral
fallback. The installer already recursively copies Markdown. Added the
missing package-data pattern for the new directory and exercised actual
wheel content and fresh initialization, including additive SWE assignment.

## Design and model review

Reviewed [root DESIGN.md](../../DESIGN.md) (REQ/DEC-ROOT-VISUAL-CONTEXT-001
and DEC-ROOT-009), [package design](../../cascade/DESIGN.md),
[Workspace](../../cascade/workspace/DESIGN.md#visual-context-ownership)
(including repository initialization), [War Room](../../cascade/war_room/DESIGN.md#visual-specification),
[Watchdog](../../cascade/watchdog/DESIGN.md#architecture-authoring-skill-delivery),
[Task](../../cascade/task/DESIGN.md#scoped-playbooks-at-boot),
[Agent](../../cascade/agent/DESIGN.md#scoped-skill-and-tool-delivery),
[Feature](../../cascade/feature/DESIGN.md#scoped-task-skill-assignment),
[Boss](../../cascade/boss/DESIGN.md) and [Epic](../../cascade/epic/DESIGN.md).
Existing owners cover the explicit visual inputs, role defaults, metadata,
checkpoint and tool authority. Workspace initialization already describes
packaging the skills tree and exclusive creation of missing files. The
new package-data pattern brings the new Markdown file into that contract.
No design requirement, decision, architecture link or behavior needs a
second owner. The changed guidance describes current rules without delivery
attribution.

Reconciled the Feature inventory against this guidance-only implementation
and checked the [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [view declarations](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
No architecture or source-level change is needed for the following reasons.

| Level/view | Reviewed owner and concrete reason |
|---|---|
| cascade-landscape, cascade-context | Existing operator, provider and local tooling responsibilities apply. The adapter introduces no system, service or new authority. |
| cascade-containers | Existing repository skills and graph checkpoints remain the state boundaries. Private staging is the existing temporary filesystem operation. |
| cascade-team-components, cascade-supervisor-components | Feature, Watchdog, Task, Agent and Workspace retain their current collaboration. Guidance requests assignment through existing metadata and renders no new runtime boundary. |
| cascade-feature-code | `mint_task` / `_validate_skills` in feature/mint.py are unchanged. |
| cascade-agent-code | `run_planning_role_turn`, `mcp_tool_catalog`, `build_planning_custom_tools` are unchanged. The known provider schema omission is the wiring Task's work. |
| cascade-watchdog-code | `_dispatch_task`, `resolve_effective_skills`, `effective_skill_paths` retain their present code and validation behavior. The scoped-root correction is the wiring Task's work. |
| cascade-task-code, cascade-teams-code | `boot_task_wired`, `restore_active_task_runs`, `load_skills_context`, `apply_skill_playbooks`, `augment_swe_prompt_with_skill_paths` and `load_role_skills_context` remain unchanged. The adapter supplies Markdown content only. Restart refresh is assigned to the wiring Task. |
| cascade-boss-code, cascade-epic-code | Existing prompt and closeout ownership. Conditional role guidance requires evidence in normal artifacts, without modifying lifecycle tools. |
| cascade-workspace-code, cascade-war-room-components and architecture browser views | `resolve_visual_context`, `stage_visual_context`, `validate_visual_destination` and product render paths are unchanged. Existing visual contract and source nodes explain the operation. |
| Supplementary behavior | Workspace's existing normal/refusal/cleanup flow is reflected in the adapter. The Task assignment/boot/restart sequence is unchanged by this diff; wiring Task owns its implementation and design reconciliation. |

Reviewed normal resolution into private copies and refusal for missing,
aliased or reserved paths against workspace/visual_context.py, including the
fresh-input recheck and exception cleanup. Existing source anchors and new
local Markdown links resolve. No architecture artifact or architecture
publication revision was edited. New C4 render/navigation runs and actual
provider lifecycle/restart proof are the independent proof Task's work, after
the wiring change. Neither is claimed here.

## Verification

Ran the focused suite with the existing Python environment:

```sh
python -m pytest -q tests/workspace/test_init.py tests/watchdog/test_role_skills.py tests/workspace/test_distribution_contents.py
```

The initial run passed 22 tests and failed four parametrized planning-role
assertions on inherited wording. The current directive (changed by
`fb8d30e428c81bfcdd05aeddbab6d1551fad34e0`) uses native Structurizr Code views
and named Tasks with their acceptance criteria. The assertions now check
those current phrases while retaining the historical-attribution, sign-off
and default-skill checks. No prompt runtime was changed.

The repeated native run passed all 26 tests in 11.30 seconds, including
the existing wheel byte-comparison regression, and the new-project
initialization/explicit-assignment check. README and skill relative
Markdown links resolved. `git diff --check` passed. The same scoped suite
is the supervised clean-commit validation command.
