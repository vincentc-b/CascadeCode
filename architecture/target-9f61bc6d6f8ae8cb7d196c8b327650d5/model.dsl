operator = person "Operator" "Plans, reviews, and approves repository-local delivery." {
    properties {
        "cascade.semanticId" "element.person.operator"
    }
}

cascade = softwareSystem "Cascade" "Coordinates artifact-driven delivery in a Git repository." {
    properties {
        "cascade.semanticId" "element.system.cascade"
    }

    war_room = container "War Room" "Loopback operator UI and HTTP API with focused board reads and on-demand utility panels." "Python HTTP" {
        properties {
            "cascade.semanticId" "element.container.war-room"
        }

        diagram_review = component "Diagram comparison" "Owns pinned document and view inventories, selected comparisons, semantic navigation and explicit preview refresh." "Python / JavaScript" {
            properties {
                "cascade.semanticId" "element.component.diagram-review"
                "cascade.designPath" "cascade/war_room/DESIGN.md"
            }
        }

        war_room_http = component "HTTP and operator identity" "Serves the loopback UI, dispatches bounded API requests with local identity checks, and negotiates compressed JSON." "cascade.war_room.server" {
            properties {
                "cascade.semanticId" "element.component.war-room-http"
                "cascade.designPath" "cascade/war_room/DESIGN.md"
            }
        }

        architecture_browser = component "Architecture browser" "Browses revision-pinned branch diagrams, designs, and source." "cascade.war_room.architecture_routes / JavaScript" {
            properties {
                "cascade.semanticId" "element.component.architecture-browser"
            }
        }

        dashboard = component "Dashboard and audit reads" "Projects visible work and on-demand utilities, global attention and recovery notifications, immediate lifecycle feedback, Task review progress, accountable reviews, team obligations, operator evidence and published transcripts." "cascade.war_room" {
            properties {
                "cascade.semanticId" "element.component.dashboard"
                "cascade.designPath" "cascade/war_room/DESIGN.md"
            }
        }
    }

    supervisor = container "Service" "Runs lifecycle, teams, automation, and integration." "Python" {
        properties {
            "cascade.semanticId" "element.container.supervisor"
        }

        approval_component = component "Approval authority" "Records authorization for Feature launch and delegates dispatch reconciliation. Active teams submit later plan changes in the Feature PR." "cascade.approvals" {
            properties {
                "cascade.semanticId" "element.component.approval"
                "cascade.designPath" "cascade/DESIGN.md"
            }
        }
        board_component = component "Board" "Owns Markdown lifecycle transitions, direct-child supersession admission, cancellation checkpoints and parent feedback." "cascade.board" {
            properties {
                "cascade.semanticId" "element.component.board"
                "cascade.designPath" "cascade/board/DESIGN.md"
            }
        }
        agent_component = component "Agent runtime" "Normalizes provider turns, checks capabilities, applies model recovery to affected work and exposes live review timing." "cascade.agent" {
            properties {
                "cascade.designPath" "cascade/agent/DESIGN.md"
                "cascade.semanticId" "element.component.agent"
            }
        }
        team_component = component "Tier teams" "Runs persistent Epic/Feature and bounded Task graphs, exact candidate validation, proof binding and leased review publication." "cascade.epic/feature/task" {
            properties {
                "cascade.designPath" "cascade/DESIGN.md"
                "cascade.semanticId" "element.component.teams"
            }
        }
        epic_team = component "Epic team" "Owns revision-bound planning sign-offs, exact-role recovery turns, plan readiness and software prerequisite evidence." "cascade.epic.graph" {
            properties {
                "cascade.semanticId" "element.component.epic-team"
                "cascade.designPath" "cascade/epic/DESIGN.md"
            }
        }
        feature_team = component "Feature team" "The Lead and Architect clarify assignments. The Architect reviews Tasks and the Lead reviews integrated behavior." "cascade.feature.graph" {
            properties {
                "cascade.semanticId" "element.component.feature-team"
                "cascade.designPath" "cascade/feature/DESIGN.md"
            }
        }
        task_team = component "Task team" "Bounded SWE turns with scoped tools, retained action-transition receipts, and exact executor live identity." "cascade.task.graph" {
            properties {
                "cascade.semanticId" "element.component.task-team"
                "cascade.designPath" "cascade/task/DESIGN.md"
            }
        }
        watchdog_component = component "Watchdog" "Admits ready work, records Task planning evidence refusals, routes generation-bound Feature recovery, and materializes bounded current progress." "cascade.watchdog / cascade.recovery_progress" {
            properties {
                "cascade.semanticId" "element.component.watchdog"
                "cascade.designPath" "cascade/watchdog/DESIGN.md"
            }
        }
        boss_component = component "Boss" "Selects work, excluding Tasks under closed Features. Owns review acceptance, rollup after Lead review and completion." "cascade.boss" {
            properties {
                "cascade.semanticId" "element.component.boss"
                "cascade.designPath" "cascade/boss/DESIGN.md"
            }
        }
        workspace_component = component "Workspace" "Resolves lifecycle owners, fences operator trunk synchronization, filters queue and restart candidates before graph access, resolves explicit visual context, owns scoped advisory UI verification tooling and serves revision-pinned architecture." "cascade.workspace" {
            properties {
                "cascade.semanticId" "element.component.workspace"
                "cascade.designPath" "cascade/workspace/DESIGN.md"
            }
        }
        collaboration_component = component "Comments and amendments" "Persists review routing and upward negotiation." "cascade.comments/amendments" {
            properties {
                "cascade.semanticId" "element.component.collaboration"
            }
        }
    }

    cli = container "Operator CLI" "Starts the workspace, prepares exact read-only upgrade candidates, and runs repository commands and diagnostics." "Python CLI" {
        properties {
            "cascade.semanticId" "element.container.cli"
        }

            workspace_commands = component "Workspace commands" "Dispatches exact candidate preparation and owns bounded, generation-admitted launcher/worker startup." "cascade.cli / cascade.workspace" {
                properties {
                    "cascade.designPath" "cascade/workspace/DESIGN.md"
                    "cascade.semanticId" "element.component.workspace-commands"
                }
            }

            diagnostics = component "Repository diagnostics" "Runs operator-requested probes, including lifecycle checks in an isolated fixture." "cascade.probe" {
                properties {
                    "cascade.semanticId" "element.component.diagnostics"
                }
            }
    }

    delivery_tests = container "Delivery verification (test only)" "Feature PRs run affected tests including dispatch, repair publication and open review journeys. Recomputes scope on base changes. Epic PRs and PRs targeting main run the full suite. Merges to main run smoke tests." "pytest + Git" {
        properties {
            "cascade.semanticId" "element.container.delivery-tests"
        }

        delivery_scenario = component "Scripted Feature delivery" "Exercises dependent Features from approved plan through Epic merge and replay." "tests/lifecycle" {
            properties {
                "cascade.semanticId" "element.component.delivery-scenario"
                "cascade.designPath" "DESIGN.md"
            }
        }
    }

    repository = container "Repository artifacts" "Git-backed board, designs, queues, and evidence." "Git + Markdown/JSON/DSL" {
        properties {
            "cascade.semanticId" "element.container.repository"
        }
    }
}

forge = softwareSystem "Git forge" "Owns repository merge policy and reports the disposition of Feature and Epic reviews." {
    properties {
        "cascade.semanticId" "element.system.forge"
    }
}

model_provider = softwareSystem "Model provider" "Executes bounded planning and implementation turns." {
    properties {
        "cascade.semanticId" "element.system.model-provider"
    }
}

structurizr = softwareSystem "Structurizr" "Produces local model artifacts." {
    properties {
        "cascade.semanticId" "element.system.structurizr"
    }

    structurizr_cli = container "Service" "Validates and exports the model." "Structurizr CLI" {
        properties {
            "cascade.semanticId" "element.container.structurizr-cli"
        }
    }
}

operator_uses_war_room = operator -> war_room "Uses" {
    properties {
        "cascade.semanticId" "relationship.operator-uses-war-room"
    }
}
operator_reviews_on_forge = operator -> forge "Inspects the destination and merges an eligible review on the host" {
    properties {
        "cascade.semanticId" "relationship.operator-reviews-on-forge"
    }
}

war_room_calls_supervisor = war_room -> supervisor "Invokes authorized operations and reads live team activity in process" {
    properties {
        "cascade.semanticId" "relationship.war-room-calls-supervisor"
    }
}
supervisor_reads_repository = supervisor -> repository "Reads and commits canonical artifacts" {
    properties {
        "cascade.semanticId" "relationship.supervisor-reads-repository"
    }
}
agent_calls_provider = agent_component -> model_provider "Runs bounded turns" {
    properties {
        "cascade.semanticId" "relationship.agent-calls-provider"
    }
}
boss_uses_forge = boss_component -> forge "Publishes and observes reviews" {
    properties {
        "cascade.semanticId" "relationship.boss-uses-forge"
    }
}
workspace_calls_structurizr = workspace_component -> structurizr "Owns pinned model processing" {
    properties {
        "cascade.semanticId" "relationship.workspace-calls-structurizr"
    }
}
validates = supervisor -> structurizr_cli "Requests validation from" {
    properties {
        "cascade.semanticId" "relationship.supervisor-validates-with-cli"
    }
}
exports = supervisor -> structurizr_cli "Requests an isolated export from" {
    properties {
        "cascade.semanticId" "relationship.supervisor-exports-with-cli"
    }
}
watchdog_reads_board = watchdog_component -> board_component "Reads the durable direct-child dispatch fence, lifecycle state and current Feature delivery evidence. Proposed: also fence both dispatch tiers on admitted supersession and canonical disposition" {
    properties {
        "cascade.semanticId" "relationship.watchdog-reads-board"
    }
}
watchdog_dispatches_teams = watchdog_component -> team_component "Dispatches eligible work and routes generation-bound planning evidence refusals and confirmed failures to the accountable team" {
    properties {
        "cascade.semanticId" "relationship.watchdog-dispatches-teams"
    }
}

watchdog_uses_task_budget = watchdog_component -> task_team "Consumes the Task-owned incident operation gate after a distinct observation claim" {
    properties {
        "cascade.semanticId" "relationship.watchdog-uses-task-budget"
    }
}

watchdog_records_task_review_evidence = watchdog_component -> task_team "Records upstream PR health on queued dependent Tasks for diagnosis" {
    properties {
        "cascade.semanticId" "relationship.watchdog-records-task-review-evidence"
    }
}

teams_use_task_budget = team_component -> task_team "Reserves and settles cumulative allowance for each review validator operation" {
    properties {
        "cascade.semanticId" "relationship.teams-use-task-budget"
    }
}
teams_use_agent = team_component -> agent_component "Run role turns through" {
    properties {
        "cascade.semanticId" "relationship.teams-use-agent"
    }
}
teams_use_collaboration = team_component -> collaboration_component "Route comments and amendments through" {
    properties {
        "cascade.semanticId" "relationship.teams-use-collaboration"
    }
}
boss_reads_board = boss_component -> board_component "Checks current delivery and exact canonical cancellation evidence from" {
    properties {
        "cascade.semanticId" "relationship.boss-reads-board"
    }
}
teams_use_workspace = team_component -> workspace_component "Use worktrees and architecture contracts" {
    properties {
        "cascade.semanticId" "relationship.teams-use-workspace"
    }
}

teams_route_epic = team_component -> epic_team "Routes scoped work to" {
    properties {
        "cascade.semanticId" "relationship.teams-route-epic"
    }
}

epic_runs_agent = epic_team -> agent_component "Executes role turns through" {
    properties {
        "cascade.semanticId" "relationship.epic-runs-agent"
    }
}

epic_persists = epic_team -> repository "Persists checkpoints, work evidence and dependency review companions in" {
    properties {
        "cascade.semanticId" "relationship.epic-persists"
    }
}

teams_route_feature = team_component -> feature_team "Routes scoped work to" {
    properties {
        "cascade.semanticId" "relationship.teams-route-feature"
    }
}

feature_runs_agent = feature_team -> agent_component "Executes role turns through" {
    properties {
        "cascade.semanticId" "relationship.feature-runs-agent"
    }
}

feature_persists = feature_team -> repository "Persists checkpoints, work evidence and dependency review companions in" {
    properties {
        "cascade.semanticId" "relationship.feature-persists"
    }
}

teams_route_task = team_component -> task_team "Routes scoped work to" {
    properties {
        "cascade.semanticId" "relationship.teams-route-task"
    }
}

task_runs_agent = task_team -> agent_component "Executes role turns through" {
    properties {
        "cascade.semanticId" "relationship.task-runs-agent"
    }
}

agent_uses_task_budget = agent_component -> task_team "Reserves and settles incident-related provider operations through" {
    properties {
        "cascade.semanticId" "relationship.agent-uses-task-budget"
    }
}

task_persists = task_team -> repository "Persists checkpoints, action transitions and work evidence in" {
    properties {
        "cascade.semanticId" "relationship.task-persists"
    }
}

epic_coordinates_feature = epic_team -> feature_team "Plans and coordinates" {
    properties {
        "cascade.semanticId" "relationship.epic-coordinates-feature"
    }
}

feature_coordinates_task = feature_team -> task_team "Assigns outcomes, clarifies plans between turns and returns specific review feedback" {
    properties {
        "cascade.semanticId" "relationship.feature-coordinates-task"
    }
}

operator_uses_cascade = operator -> cascade "Plans, reviews and approves delivery" {
    properties {
        "cascade.semanticId" "relationship.operator-uses-cascade"
    }
}

cascade_uses_provider = cascade -> model_provider "Executes bounded role turns" {
    properties {
        "cascade.semanticId" "relationship.cascade-uses-provider"
    }
}

cascade_uses_forge = cascade -> forge "Publishes and observes code reviews" {
    properties {
        "cascade.semanticId" "relationship.cascade-uses-forge"
    }
}

cascade_uses_renderer = cascade -> structurizr "Validates and renders local architecture" {
    properties {
        "cascade.semanticId" "relationship.cascade-uses-renderer"
    }
}

code_epic_graph = element "epic: ensure_epic_graph" "Function" "Compiles role nodes with durable replies and a bounded semantic owner-only continuation." {
    properties {
        "cascade.semanticId" "element.code.epic.graph"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/graph.py"
        "cascade.sourceSymbol" "ensure_epic_graph"
    }
}

code_epic_boot = element "epic: boot_epic" "Function" "Validates accepted activation authority before checkpoint seeding." {
    properties {
        "cascade.semanticId" "element.code.epic.boot"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/boot.py"
        "cascade.sourceSymbol" "boot_epic"
    }
}

code_epic_architect_receipt = element "_architect_node" "Function" "Compares signed evidence snapshots across the Architect turn after the Manager. One new receipt supplies the checkpoint hint for a Manager follow-up." {
    properties {
        "cascade.semanticId" "element.code.epic.architect-receipt"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/graph.py"
        "cascade.sourceSymbol" "_architect_node"
    }
}

code_epic_state = element "epic: EpicGraphState" "TypedDict" "Messages, queue cursor, role configuration and the Architect receipt for Manager handoff survive turns." {
    properties {
        "cascade.semanticId" "element.code.epic.state"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/state.py"
        "cascade.sourceSymbol" "EpicGraphState"
    }
}

code_epic_checkpoint = element "epic: get_checkpointer" "Function" "langgraph-checkpoint-sqlite stores one SQLite file per work ID." {
    properties {
        "cascade.semanticId" "element.code.epic.checkpoint"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/checkpoint.py"
        "cascade.sourceSymbol" "get_checkpointer"
    }
}

code_epic_wiring = element "epic: load_epic_tools" "Function" "Registers scoped tools and lifecycle hooks." {
    properties {
        "cascade.semanticId" "element.code.epic.wiring"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/wiring.py"
        "cascade.sourceSymbol" "load_epic_tools"
    }
}

code_epic_registry = element "epic: epic_tools" "Function" "Maps approved tool names to work-scoped callables." {
    properties {
        "cascade.semanticId" "element.code.epic.registry"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/registry.py"
        "cascade.sourceSymbol" "epic_tools"
    }
}

code_epic_mint_plan = element "_mint_feature" "Function" "Creates the child document using the Feature template and records it on the Epic." {
    properties {
        "cascade.semanticId" "element.code.epic.mint-plan"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/mint.py"
        "cascade.sourceSymbol" "_mint_feature"
    }
}

code_epic_feature_body = element "_feature_body" "Function" "Nests the diagram impact inventory under Architecture and verification plan to separate planning from approved scope." {
    properties {
        "cascade.semanticId" "element.code.epic.feature-body"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/mint.py"
        "cascade.sourceSymbol" "_feature_body"
    }
}

code_epic_mint_feature = element "epic: mint_feature" "Function" "Creates backlog Feature specs with a nested diagram inventory in the Epic planning checkout and records the children on the Epic plan." {
    properties {
        "cascade.semanticId" "element.code.epic.mint-feature"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/mint.py"
        "cascade.sourceSymbol" "mint_feature"
    }
}

code_epic_guard = element "epic: tool_guard" "Function" "Checks Cascade tool paths and work scope; not an OS sandbox." {
    properties {
        "cascade.semanticId" "element.code.epic.guard"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/guard.py"
        "cascade.sourceSymbol" "tool_guard"
    }
}

code_epic_runtime = element "epic: run_planning_role_turn" "Function" "Builds scoped provider turns; incident recovery requires Task-budget admission before launch." {
    properties {
        "cascade.semanticId" "element.code.epic.runtime"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/agent/graph_turn.py"
        "cascade.sourceSymbol" "run_planning_role_turn"
    }
}

code_epic_provider = element "epic: build_codex_argv" "Function" "Planning uses provider-default permissions unless yolo bypasses sandboxing; other providers differ." {
    properties {
        "cascade.semanticId" "element.code.epic.provider"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/agent/codex_cli.py"
        "cascade.sourceSymbol" "build_codex_argv"
    }
}

code_epic_registry_to_mint_feature = code_epic_registry -> code_epic_mint_feature "Exposes scoped Feature creation" {
    properties {
        "cascade.semanticId" "relationship.code-epic-registry-to-mint-feature"
    }
}

code_epic_mint_feature_to_guard = code_epic_mint_feature -> code_epic_guard "Enforces parent scope and backlog placement through the Epic document tool" {
    properties {
        "cascade.semanticId" "relationship.code-epic-mint-feature-to-guard"
    }
}

code_epic_rel_29 = code_epic_graph -> code_epic_state "Uses typed state" {
    properties {
        "cascade.semanticId" "relationship.code-epic-graph-to-code-epic-state"
    }
}

code_epic_rel_30 = code_epic_graph -> code_epic_checkpoint "Compiles with persistent checkpointer" {
    properties {
        "cascade.semanticId" "relationship.code-epic-graph-to-code-epic-checkpoint"
    }
}

code_epic_rel_31 = code_epic_graph -> code_epic_runtime "Executes role turns sequentially" {
    properties {
        "cascade.semanticId" "relationship.code-epic-graph-to-code-epic-runtime"
    }
}

code_epic_rel_32 = code_epic_wiring -> code_epic_registry "Registers tools" {
    properties {
        "cascade.semanticId" "relationship.code-epic-wiring-to-code-epic-registry"
    }
}

code_epic_rel_33 = code_epic_runtime -> code_epic_registry "Exposes scoped tool calls" {
    properties {
        "cascade.semanticId" "relationship.code-epic-runtime-to-code-epic-registry"
    }
}

code_epic_rel_34 = code_epic_registry -> code_epic_guard "Tool implementations enforce scope" {
    properties {
        "cascade.semanticId" "relationship.code-epic-registry-to-code-epic-guard"
    }
}

code_epic_rel_35 = code_epic_runtime -> code_epic_provider "Dispatches through selected adapter" {
    properties {
        "cascade.semanticId" "relationship.code-epic-runtime-to-code-epic-provider"
    }
}

code_feature_graph = element "feature: ensure_feature_graph" "Function" "Compiles role nodes with durable replies and a bounded semantic owner-only continuation." {
    properties {
        "cascade.semanticId" "element.code.feature.graph"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/graph.py"
        "cascade.sourceSymbol" "ensure_feature_graph"
    }
}

code_feature_boot = element "feature: boot_feature" "Function" "Validates inherited accepted authority before checkpoint seeding." {
    properties {
        "cascade.semanticId" "element.code.feature.boot"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/boot.py"
        "cascade.sourceSymbol" "boot_feature"
    }
}

code_feature_state = element "feature: FeatureGraphState" "TypedDict" "Messages, queue cursor and role configuration survive turns." {
    properties {
        "cascade.semanticId" "element.code.feature.state"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/state.py"
        "cascade.sourceSymbol" "FeatureGraphState"
    }
}

code_feature_checkpoint = element "feature: get_checkpointer" "Function" "langgraph-checkpoint-sqlite stores one SQLite file per work ID." {
    properties {
        "cascade.semanticId" "element.code.feature.checkpoint"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/checkpoint.py"
        "cascade.sourceSymbol" "get_checkpointer"
    }
}

code_feature_wiring = element "feature: load_feature_tools" "Function" "Registers scoped tools and lifecycle hooks." {
    properties {
        "cascade.semanticId" "element.code.feature.wiring"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/wiring.py"
        "cascade.sourceSymbol" "load_feature_tools"
    }
}

code_feature_revise_task = element "revise_task" "Function" "Clarify a direct child between coding turns. Refresh its Feature pin and keep its identity and history." {
    properties {
        "cascade.semanticId" "element.code.feature.revise-task"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/recovery.py"
        "cascade.sourceSymbol" "revise_task"
    }
}

code_feature_request_review = element "request_task_review" "Function" "Request an Architect decision on a delivery or failure. Pause automatic review of unchanged evidence after feedback or replanning." {
    properties {
        "cascade.semanticId" "element.code.feature.request-review"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/task_review.py"
        "cascade.sourceSymbol" "request_task_review"
    }
}

code_feature_correction_pending = element "correction_pending" "Function" "Follow a sibling replacement and hold verification until its completed Task has a merge receipt in the Feature history." {
    properties {
        "cascade.semanticId" "element.code.feature.correction-pending"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/task_review.py"
        "cascade.sourceSymbol" "correction_pending"
    }
}

code_feature_replacement_context = element "replacement_context" "Function" "Tells both Feature roles which Tasks were replaced and whether delivery is complete under the running supervisor." {
    properties {
        "cascade.semanticId" "element.code.feature.replacement-context"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/task_review.py"
        "cascade.sourceSymbol" "replacement_context"
    }
}

code_feature_review_task = element "review_task" "Function" "Accept, return feedback, grant one focused correction at the positive limit, replace once or replan. Waiting for a sibling preserves the revision budget." {
    properties {
        "cascade.semanticId" "element.code.feature.review-task"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/task_review.py"
        "cascade.sourceSymbol" "review_task"
    }
}

code_feature_phase = element "feature_phase" "Function" "Derive the current Feature phase from children, pending reviews, publication and closeout." {
    properties {
        "cascade.semanticId" "element.code.feature.phase"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/phase.py"
        "cascade.sourceSymbol" "feature_phase"
    }
}

code_feature_registry = element "feature: feature_tools" "Function" "Maps approved tool names to work-scoped callables." {
    properties {
        "cascade.semanticId" "element.code.feature.registry"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/registry.py"
        "cascade.sourceSymbol" "feature_tools"
    }
}

code_feature_guard = element "feature: tool_guard" "Function" "Checks Cascade tool paths and work scope; not an OS sandbox." {
    properties {
        "cascade.semanticId" "element.code.feature.guard"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/guard.py"
        "cascade.sourceSymbol" "tool_guard"
    }
}

code_feature_runtime = element "feature: run_planning_role_turn" "Function" "Builds scoped provider turns; incident recovery requires Task-budget admission before launch." {
    properties {
        "cascade.semanticId" "element.code.feature.runtime"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/agent/graph_turn.py"
        "cascade.sourceSymbol" "run_planning_role_turn"
    }
}

code_feature_provider = element "feature: build_codex_argv" "Function" "Planning uses provider-default permissions unless yolo bypasses sandboxing; other providers differ." {
    properties {
        "cascade.semanticId" "element.code.feature.provider"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/agent/codex_cli.py"
        "cascade.sourceSymbol" "build_codex_argv"
    }
}

code_feature_rel_36 = code_feature_graph -> code_feature_state "Uses typed state" {
    properties {
        "cascade.semanticId" "relationship.code-feature-graph-to-code-feature-state"
    }
}

code_feature_rel_37 = code_feature_graph -> code_feature_checkpoint "Compiles with persistent checkpointer" {
    properties {
        "cascade.semanticId" "relationship.code-feature-graph-to-code-feature-checkpoint"
    }
}

code_feature_rel_38 = code_feature_graph -> code_feature_runtime "Executes role turns sequentially" {
    properties {
        "cascade.semanticId" "relationship.code-feature-graph-to-code-feature-runtime"
    }
}

code_feature_rel_39 = code_feature_wiring -> code_feature_registry "Registers tools" {
    properties {
        "cascade.semanticId" "relationship.code-feature-wiring-to-code-feature-registry"
    }
}

code_feature_rel_40 = code_feature_runtime -> code_feature_registry "Exposes scoped tool calls" {
    properties {
        "cascade.semanticId" "relationship.code-feature-runtime-to-code-feature-registry"
    }
}

code_feature_rel_41 = code_feature_registry -> code_feature_guard "Tool implementations enforce scope" {
    properties {
        "cascade.semanticId" "relationship.code-feature-registry-to-code-feature-guard"
    }
}

code_feature_rel_42 = code_feature_runtime -> code_feature_provider "Dispatches through selected adapter" {
    properties {
        "cascade.semanticId" "relationship.code-feature-runtime-to-code-feature-provider"
    }
}

code_task_swe_role = element "_swe_role_content" "Function" "Keep late team messages as context during review or merge. Start coding when the Task has work to do." {
    properties {
        "cascade.semanticId" "element.code.task.swe-role"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/graph.py"
        "cascade.sourceSymbol" "_swe_role_content"
    }
}

code_task_assignment = element "augment_swe_prompt_with_work_context" "Function" "Give the SWE the current Task and pinned Feature plan. Judge the full assignment and use focused supervised validation." {
    properties {
        "cascade.semanticId" "element.code.task.assignment"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/swe_turn.py"
        "cascade.sourceSymbol" "augment_swe_prompt_with_work_context"
    }
}

code_task_graph = element "task: ensure_task_graph" "Function" "Compiles sequential role nodes with LangGraph StateGraph." {
    properties {
        "cascade.semanticId" "element.code.task.graph"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/graph.py"
        "cascade.sourceSymbol" "ensure_task_graph"
    }
}

code_task_boot = element "task: boot_task" "Function" "Fences parent revision and accepted selection before SWE checkpoint seeding." {
    properties {
        "cascade.semanticId" "element.code.task.boot"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/boot.py"
        "cascade.sourceSymbol" "boot_task"
    }
}

code_task_state = element "task: TaskGraphState" "TypedDict" "Messages, queue cursor and role configuration survive turns." {
    properties {
        "cascade.semanticId" "element.code.task.state"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/state.py"
        "cascade.sourceSymbol" "TaskGraphState"
    }
}

code_task_checkpoint = element "task: get_checkpointer" "Function" "langgraph-checkpoint-sqlite stores one SQLite file per work ID." {
    properties {
        "cascade.semanticId" "element.code.task.checkpoint"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/checkpoint.py"
        "cascade.sourceSymbol" "get_checkpointer"
    }
}

code_task_boot_skills = element "boot_task_wired" "Function" "Prepare the Task worktree and resolve effective SWE playbooks before entering coding." {
    properties {
        "cascade.semanticId" "element.code.task.boot-skills"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/wiring.py"
        "cascade.sourceSymbol" "boot_task_wired"
    }
}

code_task_playbooks = element "apply_skill_playbooks" "Function" "Seed or update skill_playbooks in the Task graph checkpoint." {
    properties {
        "cascade.semanticId" "element.code.task.playbooks"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/skills_context.py"
        "cascade.sourceSymbol" "apply_skill_playbooks"
    }
}

code_task_wiring = element "task: load_task_wiring" "Function" "Registers scoped tools and lifecycle hooks." {
    properties {
        "cascade.semanticId" "element.code.task.wiring"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/wiring.py"
        "cascade.sourceSymbol" "load_task_wiring"
    }
}

code_task_retire_checkout = element "retire_task_checkout" "Function" "Remove a clean Task checkout and unregister it after Git succeeds. The local branch survives until Epic closure." {
    properties {
        "cascade.semanticId" "element.code.task.retire-checkout"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/worktree.py"
        "cascade.sourceSymbol" "retire_task_checkout"
    }
}

code_task_registry = element "task: task_tools" "Function" "Maps approved tool names to work-scoped callables." {
    properties {
        "cascade.semanticId" "element.code.task.registry"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/registry.py"
        "cascade.sourceSymbol" "task_tools"
    }
}

code_task_guard = element "task: task_tool_guard" "Function" "Checks Cascade tool paths and work scope; not an OS sandbox." {
    properties {
        "cascade.semanticId" "element.code.task.guard"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/guard.py"
        "cascade.sourceSymbol" "task_tool_guard"
    }
}

code_task_runtime = element "task: run_swe_turn" "Function" "Builds scoped provider turns. A refused repair launch records a blocker without requesting technical review." {
    properties {
        "cascade.semanticId" "element.code.task.runtime"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/swe_turn.py"
        "cascade.sourceSymbol" "run_swe_turn"
    }
}

code_task_provider = element "task: build_codex_argv" "Function" "SWE uses workspace-write unless yolo bypasses sandboxing; other providers differ." {
    properties {
        "cascade.semanticId" "element.code.task.provider"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/agent/codex_cli.py"
        "cascade.sourceSymbol" "build_codex_argv"
    }
}

code_task_refresh_playbooks = element "refresh_task_playbooks" "Function" "Loads the admitted Task worktree playbooks, fails closed on invalid input, and updates the supervisor-root checkpoint." {
    properties {
        "cascade.semanticId" "element.code.task.refresh-playbooks"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/wiring.py"
        "cascade.sourceSymbol" "refresh_task_playbooks"
    }
}

code_task_boot_load = code_task_boot_skills -> code_task_refresh_playbooks "Refreshes resolved playbooks before coding" {
    properties {
        "cascade.semanticId" "relationship.code-task-boot-load"
    }
}

code_task_playbooks_graph = code_task_playbooks -> code_task_graph "Opens the Task graph to update its checkpoint" {
    properties {
        "cascade.semanticId" "relationship.code-task-playbooks-graph"
    }
}

code_task_rel_43 = code_task_graph -> code_task_state "Uses typed state" {
    properties {
        "cascade.semanticId" "relationship.code-task-graph-to-code-task-state"
    }
}

code_task_rel_44 = code_task_graph -> code_task_checkpoint "Compiles with persistent checkpointer" {
    properties {
        "cascade.semanticId" "relationship.code-task-graph-to-code-task-checkpoint"
    }
}

code_task_rel_45 = code_task_graph -> code_task_runtime "Delegates implementation through the SWE node" {
    properties {
        "cascade.semanticId" "relationship.code-task-graph-to-code-task-runtime"
    }
}

code_task_rel_46 = code_task_wiring -> code_task_registry "Registers tools" {
    properties {
        "cascade.semanticId" "relationship.code-task-wiring-to-code-task-registry"
    }
}

code_task_rel_47 = code_task_runtime -> code_task_registry "Exposes scoped tool calls" {
    properties {
        "cascade.semanticId" "relationship.code-task-runtime-to-code-task-registry"
    }
}

code_task_rel_48 = code_task_registry -> code_task_guard "Tool implementations enforce scope" {
    properties {
        "cascade.semanticId" "relationship.code-task-registry-to-code-task-guard"
    }
}

code_task_rel_49 = code_task_runtime -> code_task_provider "Dispatches through selected adapter" {
    properties {
        "cascade.semanticId" "relationship.code-task-runtime-to-code-task-provider"
    }
}

code_teams_epic = element "teams: ensure_epic_graph" "Function" "Creates the Epic graph; role-reply IDs persist with its scoped SQLite checkpoint state." {
    properties {
        "cascade.semanticId" "element.code.teams.epic"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/epic/graph.py"
        "cascade.sourceSymbol" "ensure_epic_graph"
    }
}

code_teams_feature = element "teams: ensure_feature_graph" "Function" "Creates the Feature graph; role-reply IDs persist with its scoped SQLite checkpoint state." {
    properties {
        "cascade.semanticId" "element.code.teams.feature"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/feature/graph.py"
        "cascade.sourceSymbol" "ensure_feature_graph"
    }
}

code_teams_task = element "teams: ensure_task_graph" "Function" "Creates the task team graph with scoped state and SQLite checkpoints." {
    properties {
        "cascade.semanticId" "element.code.teams.task"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/task/graph.py"
        "cascade.sourceSymbol" "ensure_task_graph"
    }
}

code_teams_skills = element "teams: load_role_skills_context" "Function" "Loads role playbooks, including shared Feature planning guidance when present." {
    properties {
        "cascade.semanticId" "element.code.teams.skills"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/watchdog/role_skills.py"
        "cascade.sourceSymbol" "load_role_skills_context"
    }
}

code_teams_runtime = element "teams: run_planning_role_turn" "Function" "Builds role turns and routes provider execution through scoped tools and original incident budget." {
    properties {
        "cascade.semanticId" "element.code.teams.runtime"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/agent/graph_turn.py"
        "cascade.sourceSymbol" "run_planning_role_turn"
    }
}

code_teams_rel_50 = code_teams_epic -> code_teams_runtime "Executes planning role turns" {
    properties {
        "cascade.semanticId" "relationship.code-teams-epic-to-code-teams-runtime"
    }
}

code_teams_rel_51 = code_teams_feature -> code_teams_runtime "Executes planning role turns" {
    properties {
        "cascade.semanticId" "relationship.code-teams-feature-to-code-teams-runtime"
    }
}

code_teams_rel_52 = code_teams_runtime -> code_teams_skills "Loads current role playbooks" {
    properties {
        "cascade.semanticId" "relationship.code-teams-runtime-to-code-teams-skills"
    }
}

code_teams_swe = element "teams: run_swe_turn" "Function" "Runs bounded implementation turns with supervised validation and delivery." {
    properties {
        "cascade.semanticId" "element.code.teams.swe"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/task/swe_turn.py"
        "cascade.sourceSymbol" "run_swe_turn"
    }
}

code_teams_rel_53 = code_teams_task -> code_teams_swe "Executes SWE invocation" {
    properties {
        "cascade.semanticId" "relationship.code-teams-task-to-code-teams-swe"
    }
}

code_review_c4_selection = element "Selected diagram" "Function" "Caches verified members by work and snapshot pair and cancels superseded layout requests and polling." {
    properties {
        "cascade.semanticId" "element.code.review-selection"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "createC4Selection"
    }
}

code_review_pair = element "Comparison coordinator" "Function" "Owns design directory selection, single-view C4 navigation, selection details and saved viewports." {
    properties {
        "cascade.semanticId" "element.code.code-review-pair"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "initPairedC4Review"
    }
}

code_review_navigation = element "Semantic navigation" "Function" "Starts at context, resolves verified detail levels and selections, and keeps landscape optional." {
    properties {
        "cascade.semanticId" "element.code.code-review-navigation"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "createPairedNavigation"
    }
}

code_review_svg = element "Semantic SVG viewer" "Function" "Owns viewBox, zoom, pan, Fit and verified SVG target lifecycle." {
    properties {
        "cascade.semanticId" "element.code.code-review-svg"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "createSemanticC4Viewer"
    }
}

review_pair_selection = code_review_pair -> code_review_c4_selection "Loads the active inventory member" {
    properties {
        "cascade.semanticId" "relationship.review-pair-selection"
    }
}

review_pair_navigation = code_review_pair -> code_review_navigation "Resolves selected semantic identities" {
    properties {
        "cascade.semanticId" "relationship.review-pair-navigation"
    }
}

review_pair_svg = code_review_pair -> code_review_svg "Creates the verified comparison viewer and preserves its viewport" {
    properties {
        "cascade.semanticId" "relationship.review-pair-svg"
    }
}

review_svg_pair = code_review_svg -> code_review_pair "Emits semantic selection and drill events" {
    properties {
        "cascade.semanticId" "relationship.review-svg-pair"
    }
}

code_review_preview = element "Project comparison projection" "Function" "Pins the integrated snapshot pair, returns verified parents and side-local membership ordinals in compact inventory, and validates selected-view membership before detail reads." {
    properties {
        "cascade.semanticId" "element.code.code-review-preview"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "draft_diagrams"
    }
}

code_review_union = element "Combined semantic graph" "Function" "Reuses a bounded layout batch while returning only the selected verified union graph, bound to both snapshot IDs and view key." {
    properties {
        "cascade.semanticId" "element.code.code-review-union"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_comparison.py"
        "cascade.sourceSymbol" "attach_comparison"
    }
}

code_review_batch = element "Pinned layout bindings" "Function" "Looks up bounded per-view bindings by project ledger, work, snapshot pair and renderer settings after membership validation." {
    properties {
        "cascade.semanticId" "element.code.code-review-batch"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_comparison.py"
        "cascade.sourceSymbol" "comparison_batch"
    }
}

code_review_repair = element "Explicit cache repair" "Method" "Quarantines invalid derived output for an admitted retry before confined rendering from pinned source." {
    properties {
        "cascade.semanticId" "element.code.code-review-repair"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_render.py"
        "cascade.sourceSymbol" "C4ArtifactRenderer.prepare_retry"
    }
}

code_review_layout = element "Comparison source closure" "Function" "Builds a confined derived Structurizr custom-view source with per-view identity bindings." {
    properties {
        "cascade.semanticId" "element.code.code-review-layout"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_comparison.py"
        "cascade.sourceSymbol" "comparison_source"
    }
}

code_review_scheduler = element "Bounded render scheduler" "Class" "Caches and schedules derived renders, retains bounded verified-read evidence, and reclaims expired leases while processing queued work." {
    properties {
        "cascade.semanticId" "element.code.code-review-scheduler"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_scheduler.py"
        "cascade.sourceSymbol" "C4RenderScheduler"
    }
}

code_review_renderer = element "Verified artifact renderer" "Class" "Keys output by the exact source, image, adapter, schema and settings identity; verifies complete manifests and artifact bytes before reuse." {
    properties {
        "cascade.semanticId" "element.code.code-review-renderer"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_render.py"
        "cascade.sourceSymbol" "C4ArtifactRenderer"
    }
}

review_pair_preview = code_review_pair -> code_review_preview "Requests the semantic view inventory and selected overlay" {
    properties {
        "cascade.semanticId" "relationship.review-pair-preview"
    }
}

review_preview_union = code_review_preview -> code_review_union "Supplies authorized pinned semantic projections" {
    properties {
        "cascade.semanticId" "relationship.review-preview-union"
    }
}

review_union_batch = code_review_union -> code_review_batch "Resolves selected bindings" {
    properties {
        "cascade.semanticId" "relationship.review-union-batch"
    }
}

review_scheduler_repair = code_review_scheduler -> code_review_repair "Prepares admitted retry" {
    properties {
        "cascade.semanticId" "relationship.review-scheduler-repair"
    }
}

review_union_layout = code_review_union -> code_review_layout "Materializes comparison source" {
    properties {
        "cascade.semanticId" "relationship.review-union-layout"
    }
}

review_union_scheduler = code_review_union -> code_review_scheduler "Admits or reuses bounded render" {
    properties {
        "cascade.semanticId" "relationship.review-union-scheduler"
    }
}

review_scheduler_renderer = code_review_scheduler -> code_review_renderer "Runs or verifies the exact artifact identity" {
    properties {
        "cascade.semanticId" "relationship.review-scheduler-renderer"
    }
}

review_workspace = diagram_review -> workspace_component "Requests bounded comparison artifacts" {
    properties {
        "cascade.semanticId" "relationship.review-workspace"
    }
}

code_review_documents = element "Committed document comparison" "Function" "Builds the legacy full plan and design comparison at the registered pair." {
    properties {
        "cascade.semanticId" "element.code.code-review-documents"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "plan_comparison"
    }
}

code_review_document_body = element "Unified design diff" "Function" "Displays one Git patch with old and new line numbers and highlighted changes." {
    properties {
        "cascade.semanticId" "element.code.code-review-document-body"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "renderDesignDiff"
    }
}

code_review_design = element "renderInventory" "Function" "Requests each reselection for server authorization and gates replies by pair, entry and generation." {
    properties {
        "cascade.semanticId" "element.code.code-review-design"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "renderInventory"
    }
}

code_review_document_changes = element "Document change navigation" "Function" "Moves focus between design hunks or plan blocks and reports the current position." {
    properties {
        "cascade.semanticId" "element.code.code-review-document-changes"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "appendChangeNavigation"
    }
}

review_pair_document_body = code_review_pair -> code_review_document_body "Renders the selected changed design" {
    properties {
        "cascade.semanticId" "relationship.review-pair-document-body"
    }
}

review_document_changes = code_review_document_body -> code_review_document_changes "Installs navigation between patch hunks" {
    properties {
        "cascade.semanticId" "relationship.review-document-changes"
    }
}

// Runtime and component links used to drill through the container boundaries.

operator_to_cli = operator -> cli "Starts Cascade and runs repository commands" {
    properties {
        "cascade.semanticId" "relationship.operator-to-cli"
    }
}

cli_to_supervisor = cli -> supervisor "Launches and monitors the worker" {
    properties {
        "cascade.semanticId" "relationship.cli-to-supervisor"
    }
}

cli_to_repository = cli -> repository "Initializes, updates and probes the workspace" {
    properties {
        "cascade.semanticId" "relationship.cli-to-repository"
    }
}

war_room_to_repository = war_room -> repository "Reads work, design and audit evidence" {
    properties {
        "cascade.semanticId" "relationship.war-room-to-repository"
    }
}

supervisor_to_forge = supervisor -> forge "Synchronizes work and observes reviews. The merge proposal uses this same authenticated host adapter for submission." {
    properties {
        "cascade.semanticId" "relationship.supervisor-to-forge"
    }
}

supervisor_to_model_provider = supervisor -> model_provider "Executes configured provider turns" {
    properties {
        "cascade.semanticId" "relationship.supervisor-to-model-provider"
    }
}

supervisor_to_structurizr = supervisor -> structurizr "Runs local validation, export and rendering" {
    properties {
        "cascade.semanticId" "relationship.supervisor-to-structurizr"
    }
}

operator_to_war_room_http = operator -> war_room_http "Opens the loopback UI" {
    properties {
        "cascade.semanticId" "relationship.operator-to-war-room-http"
    }
}

operator_to_workspace_commands = operator -> workspace_commands "Runs local commands" {
    properties {
        "cascade.semanticId" "relationship.operator-to-workspace-commands"
    }
}

architecture_browser_to_supervisor = architecture_browser -> supervisor "Requests pinned architecture evidence" {
    properties {
        "cascade.semanticId" "relationship.architecture-browser-to-supervisor"
    }
}

diagram_review_to_supervisor = diagram_review -> supervisor "Requests review and comparison artifacts" {
    properties {
        "cascade.semanticId" "relationship.diagram-review-to-supervisor"
    }
}

war_room_http_to_architecture_browser = war_room_http -> architecture_browser "Dispatches branch and snapshot requests" {
    properties {
        "cascade.semanticId" "relationship.war-room-http-to-architecture-browser"
    }
}

war_room_http_to_diagram_review = war_room_http -> diagram_review "Dispatches plan comparison requests" {
    properties {
        "cascade.semanticId" "relationship.war-room-http-to-diagram-review"
    }
}

war_room_http_to_dashboard = war_room_http -> dashboard "Serves focused board and on-demand utility routes with session-specific attention, approval readiness and team closure evidence. Team actions have a separate acknowledgement deadline." {
    properties {
        "cascade.semanticId" "relationship.war-room-http-to-dashboard"
    }
}

architecture_browser_to_workspace_component = architecture_browser -> workspace_component "Resolves and renders pinned branch snapshots" {
    properties {
        "cascade.semanticId" "relationship.architecture-browser-to-workspace-component"
    }
}

dashboard_to_agent_review = dashboard -> agent_component "Reads live review activity by pending request ID" {
    properties {
        "cascade.semanticId" "relationship.dashboard-to-agent-review"
    }
}

dashboard_to_board_component = dashboard -> board_component "Reads canonical work state" {
    properties {
        "cascade.semanticId" "relationship.dashboard-to-board-component"
    }
}

dashboard_to_repository = dashboard -> repository "Reads published audit epochs and persisted package review through canonical status" {
    properties {
        "cascade.semanticId" "relationship.dashboard-to-repository"
    }
}

board_component_to_repository = board_component -> repository "Reads and validates Markdown lifecycle documents" {
    properties {
        "cascade.semanticId" "relationship.board-component-to-repository"
    }
}

watchdog_component_to_repository = watchdog_component -> repository "Records lifecycle events, retained transition evidence and audit epochs" {
    properties {
        "cascade.semanticId" "relationship.watchdog-component-to-repository"
    }
}

boss_component_to_repository = boss_component -> repository "Integrates worktree changes and records closeout" {
    properties {
        "cascade.semanticId" "relationship.boss-component-to-repository"
    }
}

collaboration_component_to_repository = collaboration_component -> repository "Persists comment threads, amendment sidecars and handoffs" {
    properties {
        "cascade.semanticId" "relationship.collaboration-component-to-repository"
    }
}

workspace_component_to_repository = workspace_component -> repository "Resolves worktrees and reads commit-pinned artifacts" {
    properties {
        "cascade.semanticId" "relationship.workspace-component-to-repository"
    }
}

workspace_commands_to_diagnostics = workspace_commands -> diagnostics "Dispatches probe subcommands" {
    properties {
        "cascade.semanticId" "relationship.workspace-commands-to-diagnostics"
    }
}

workspace_commands_to_supervisor = workspace_commands -> supervisor "Starts the supervised worker and invokes canonical Board cancellation" {
    properties {
        "cascade.semanticId" "relationship.workspace-commands-to-supervisor"
    }
}

workspace_commands_to_repository = workspace_commands -> repository "Initializes workspace state and reads exact candidate/configuration evidence" {
    properties {
        "cascade.semanticId" "relationship.workspace-commands-to-repository"
    }
}

diagnostics_to_repository = diagnostics -> repository "Examines repository and lifecycle evidence" {
    properties {
        "cascade.semanticId" "relationship.diagnostics-to-repository"
    }
}

// Board — implementation.

code_board_list = element "list_board" "Function" "Scans lifecycle directories and reuses unchanged frontmatter from a bounded 32,768-path metadata cache across worktrees." {
    properties {
        "cascade.semanticId" "element.code.board.list"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/store.py"
        "cascade.sourceSymbol" "list_board"
    }
}

code_board_index = element "BoardIndex" "Dataclass" "Holds work metadata indexed by unique work ID for one board projection." {
    properties {
        "cascade.semanticId" "element.code.board.index"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/types.py"
        "cascade.sourceSymbol" "BoardIndex"
    }
}

code_board_parse = element "parse_doc" "Function" "Parses Markdown and validates its filename, sharing decoded identical headers across physical worktree copies." {
    properties {
        "cascade.semanticId" "element.code.board.parse"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/parse.py"
        "cascade.sourceSymbol" "parse_doc"
    }
}

code_board_preferences = element "parse_model_preferences" "Function" "Validates the exact provider-neutral role map while leaving legacy concrete selections unchanged." {
    properties {
        "cascade.semanticId" "element.code.board.model-preferences"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/parse.py"
        "cascade.sourceSymbol" "parse_model_preferences"
    }
}

code_board_render = element "render_doc" "Function" "Serializes neutral preferences or legacy concrete selections deterministically without conversion." {
    properties {
        "cascade.semanticId" "element.code.board.render"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/parse.py"
        "cascade.sourceSymbol" "render_doc"
    }
}

code_board_move = element "move_doc" "Function" "Checks the expected path on revert and moves a work document between lifecycle columns through its mutation owner; an explicit physical-root mode synchronizes an intentional duplicate after the owner has moved." {
    properties {
        "cascade.semanticId" "element.code.board.move"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/store.py"
        "cascade.sourceSymbol" "move_doc"
    }
}

code_board_validate = element "validate_doc" "Function" "Checks identity, hierarchy and dependencies. Epic and Feature plans have required headings. Task prose is free-form." {
    properties {
        "cascade.semanticId" "element.code.board.validate"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/validate.py"
        "cascade.sourceSymbol" "validate_doc"
    }
}

code_board_evidence = element "is_board_evidence" "Function" "Distinguishes reserved planning prose and marked amendment diffs from cards. Pinned predecessor lookup uses the same paths and bytes." {
    properties {
        "cascade.semanticId" "element.code.board.evidence"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/parse.py"
        "cascade.sourceSymbol" "is_board_evidence"
    }
}

code_board_physical_scan = element "scan_physical_board" "Function" "Scans lifecycle documents in one checkout, recognizes Epic and Feature planning prose and marked amendment diffs as evidence and reports malformed cards, symlinks, duplicate IDs and physical identity defects with their paths." {
    properties {
        "cascade.semanticId" "element.code.board.physical-scan"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/store.py"
        "cascade.sourceSymbol" "scan_physical_board"
    }
}

code_board_physical_identity = element "validate_physical_identity" "Function" "Checks tier, filename, lifecycle column and immediate-parent identity for one parsed physical record." {
    properties {
        "cascade.semanticId" "element.code.board.physical-identity"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/validate.py"
        "cascade.sourceSymbol" "validate_physical_identity"
    }
}

board_list_to_parse = code_board_list -> code_board_parse "Reads Markdown metadata during scans" {
    properties {
        "cascade.semanticId" "relationship.board-list-to-parse"
    }
}

board_parse_to_preferences = code_board_parse -> code_board_preferences "Validates optional preference frontmatter" {
    properties {
        "cascade.semanticId" "relationship.code-board-parse-to-preferences"
    }
}

board_list_to_index = code_board_list -> code_board_index "Builds" {
    properties {
        "cascade.semanticId" "relationship.code-board-list-to-index"
    }
}

board_move_to_parse = code_board_move -> code_board_parse "Reads the current document" {
    properties {
        "cascade.semanticId" "relationship.code-board-move-to-parse"
    }
}

board_move_to_validate = code_board_move -> code_board_validate "Validates the proposed move before writing" {
    properties {
        "cascade.semanticId" "relationship.code-board-move-to-validate"
    }
}

board_validate_to_index = code_board_validate -> code_board_index "Checks parent and dependency metadata against" {
    properties {
        "cascade.semanticId" "relationship.code-board-validate-to-index"
    }
}

board_physical_scan_to_parse = code_board_physical_scan -> code_board_parse "Parses candidate cards after excluding reserved evidence" {
    properties {
        "cascade.semanticId" "relationship.code-board-physical-scan-to-parse"
    }
}

board_physical_scan_to_identity = code_board_physical_scan -> code_board_physical_identity "Checks every successfully parsed record and aggregates path-specific defects" {
    properties {
        "cascade.semanticId" "relationship.code-board-physical-scan-to-identity"
    }
}

board_physical_identity_to_index = code_board_physical_identity -> code_board_index "Resolves immediate parents only from the exact physical scan" {
    properties {
        "cascade.semanticId" "relationship.code-board-physical-identity-to-index"
    }
}


// Agent runtime — implementation.

code_agent_planning = element "run_planning_role_turn" "Function" "Check turn authorization and load role guidance. Give the admitted Epic owner responsibility for integration fixes and publication after Feature retirement." {
    properties {
        "cascade.semanticId" "element.code.agent.planning"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/graph_turn.py"
        "cascade.sourceSymbol" "run_planning_role_turn"
    }
}

code_agent_preflight = element "recheck_provider_capability" "Function" "Resolve the live document and refresh capabilities. Check the retained planning team for completed Feature reviews. Check the full selection during active work and record durable blockers." {
    properties {
        "cascade.semanticId" "element.code.agent.preflight"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/execution_preflight.py"
        "cascade.sourceSymbol" "recheck_provider_capability"
    }
}

code_agent_register = element "register_turn" "Function" "Times the Architect by pending Task review ID and the Lead by integrated Feature ID. Removes the observation on exit or cancellation." {
    properties {
        "cascade.semanticId" "element.code.agent.register"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/turn_registry.py"
        "cascade.sourceSymbol" "register_turn"
    }
}

code_agent_runner = element "run_role" "Function" "Dispatches a role turn through its selected provider." {
    properties {
        "cascade.semanticId" "element.code.agent.runner"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/adapter.py"
        "cascade.sourceSymbol" "run_role"
    }
}

code_agent_turn = element "RoleTurn" "Dataclass" "Carries model, working directory, tool and permission settings plus the Task review or integration Feature ID for observation." {
    properties {
        "cascade.semanticId" "element.code.agent.turn"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/types.py"
        "cascade.sourceSymbol" "RoleTurn"
    }
}

code_agent_backlog_selection = element "configure_backlog_feature_command" "Function" "Check the queued Feature and its active Epic against the open edit. Save without approval or kickoff." {
    properties {
        "cascade.semanticId" "element.code.agent.backlog-selection"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/provider_recovery_command.py"
        "cascade.sourceSymbol" "configure_backlog_feature_command"
    }
}

code_agent_apply_selection = element "apply_provider_selection" "Function" "Validate all role choices, update unfinished Tasks and save the owning document. Restore previous choices on write failure." {
    properties {
        "cascade.semanticId" "element.code.agent.apply-selection"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/provider_recovery.py"
        "cascade.sourceSymbol" "apply_provider_selection"
    }
}

code_agent_selection_change = element "recover_active_item_provider_command" "Function" "Quiesce the affected graphs and recheck ownership before changing provider selections. Resume only the requested team." {
    properties {
        "cascade.semanticId" "element.code.agent.selection-change"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/provider_recovery_command.py"
        "cascade.sourceSymbol" "recover_active_item_provider_command"
    }
}

code_agent_selection_recovery = element "recover_active_item_provider" "Function" "Hold the lifecycle lock while reconciling an active document and checkpoint." {
    properties {
        "cascade.semanticId" "element.code.agent.selection-recovery"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/provider_recovery.py"
        "cascade.sourceSymbol" "recover_active_item_provider"
    }
}

code_agent_affected_tasks = element "affected_feature_tasks" "Function" "Find every unfinished direct Task when the Feature SWE selection changes. Preserve completed and cancelled history." {
    properties {
        "cascade.semanticId" "element.code.agent.affected-tasks"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/provider_recovery.py"
        "cascade.sourceSymbol" "affected_feature_tasks"
    }
}

code_agent_recovery_store = element "RecoveryStore" "Interface" "Defines the read and write contract for persisted role pins." {
    properties {
        "cascade.semanticId" "element.code.agent.recovery-store"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/provider_recovery.py"
        "cascade.sourceSymbol" "RecoveryStore"
    }
}

code_agent_recovery = element "recover_active_provider_pins" "Function" "Validates replacement provider selections and reconciles durable pins." {
    properties {
        "cascade.semanticId" "element.code.agent.recovery"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/provider_recovery.py"
        "cascade.sourceSymbol" "recover_active_provider_pins"
    }
}

agent_planning_to_preflight = code_agent_planning -> code_agent_preflight "Rechecks the pinned selections before running a production turn" {
    properties {
        "cascade.semanticId" "relationship.code-agent-planning-to-preflight"
    }
}

agent_recovery_to_preflight = code_agent_recovery -> code_agent_preflight "Shares the provider capability contract" {
    properties {
        "cascade.semanticId" "relationship.agent-recovery-to-preflight"
    }
}

agent_recovery_to_store = code_agent_recovery -> code_agent_recovery_store "Reads and reconciles selection and checkpoint pins" {
    properties {
        "cascade.semanticId" "relationship.code-agent-recovery-to-store"
    }
}

agent_planning_to_runner = code_agent_planning -> code_agent_runner "Reaches through the scoped planning runner" {
    properties {
        "cascade.semanticId" "relationship.code-agent-planning-to-runner"
    }
}

agent_runner_to_turn = code_agent_runner -> code_agent_turn "Receives" {
    properties {
        "cascade.semanticId" "relationship.code-agent-runner-to-turn"
    }
}


// Watchdog — implementation.

code_watchdog_tick = element "watchdog_tick" "Function" "Dispatch eligible work, replay Task deliveries and revisit unpublished Features independently of scheduled forge observations." {
    properties {
        "cascade.semanticId" "element.code.watchdog.tick"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/loop.py"
        "cascade.sourceSymbol" "watchdog_tick"
    }
}

code_watchdog_dispatch = element "dispatch_task" "Function" "Checks the durable supersession fence under the lifecycle lock before Task dispatch." {
    properties {
        "cascade.semanticId" "element.code.watchdog.dispatch"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "dispatch_task"
    }
}

code_watchdog_accepted_selection = element "resolve_accepted_backend" "Function" "Validates durable accepted selection and readiness fingerprints without runtime default fallback." {
    properties {
        "cascade.semanticId" "element.code.watchdog.accepted-selection"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/model_resolve.py"
        "cascade.sourceSymbol" "resolve_accepted_backend"
    }
}

code_watchdog_dependency_delivery_gate = element "_dependency_review_pending" "Function" "Requires every Feature dependency to have current verified intended-target delivery before Task execution." {
    properties {
        "cascade.semanticId" "element.code.watchdog.dependency-delivery-gate"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "_dependency_review_pending"
    }
}

code_watchdog_dependencies_met = element "dependencies_met" "Function" "Use the same lifecycle and Feature delivery checks for Epic activation, Boss candidates and convergence diagnostics." {
    properties {
        "cascade.semanticId" "element.code.watchdog.dependencies-met"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "dependencies_met"
    }
}

code_watchdog_feature_relocations = element "_before_feature_relocations" "Function" "Checks each single-parent backlog deletion against the original card and registered sibling checkout in the same Epic. Stops at the first unverified commit." {
    properties {
        "cascade.semanticId" "element.code.watchdog.feature-relocations"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/stacked_dispatch.py"
        "cascade.sourceSymbol" "_before_feature_relocations"
    }
}

code_watchdog_stack_base = element "_covering_predecessor" "Function" "Finds one branch that covers the prerequisites if available. Discounts verified backlog relocations and checks Epic ancestry for mixed stacks." {
    properties {
        "cascade.semanticId" "element.code.watchdog.stack-base"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/stacked_dispatch.py"
        "cascade.sourceSymbol" "_covering_predecessor"
    }
}

code_teams_unpublished_target = element "_verified_unpublished_target" "Function" "Refreshes an unpublished selection after exact forge evidence, ancestry and completed Epic delivery agree." {
    properties {
        "cascade.semanticId" "element.code.teams.unpublished-target"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/stacked_dispatch.py"
        "cascade.sourceSymbol" "_verified_unpublished_target"
    }
}

code_watchdog_feature_dispatch_gate = element "feature_dispatch_blockers" "Function" "Applies current delivery evidence to serial Feature admission while preserving explicitly enabled stacked execution." {
    properties {
        "cascade.semanticId" "element.code.watchdog.feature-dispatch-gate"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/stacked_dispatch.py"
        "cascade.sourceSymbol" "feature_dispatch_blockers"
    }
}

code_watchdog_health = element "sweep_supervisor_health" "Function" "Check child lifecycle and revalidate incidents. Task recovery records the decision and queues the resumed agent in the background so the health pass can finish." {
    properties {
        "cascade.semanticId" "element.code.watchdog.health"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/health.py"
        "cascade.sourceSymbol" "sweep_supervisor_health"
    }
}

code_watchdog_audit_lane = element "HealthAuditLane" "Class" "Schedules bounded manual and periodic audit passes." {
    properties {
        "cascade.semanticId" "element.code.watchdog.audit-lane"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/audit_lane.py"
        "cascade.sourceSymbol" "HealthAuditLane"
    }
}

code_watchdog_publish = element "publish_audit_projection" "Function" "Publishes an immutable health audit epoch for dashboard reads." {
    properties {
        "cascade.semanticId" "element.code.watchdog.publish"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/audit_projection.py"
        "cascade.sourceSymbol" "publish_audit_projection"
    }
}

code_watchdog_progress_drain = element "drain_recovery_progress" "Function" "Copies each ledger under the lifecycle lock, then decodes and replays outside it. Shares one second across lock waits and SQLite work for up to 100 receipts and 100 dirty aliases." {
    properties {
        "cascade.semanticId" "element.code.watchdog.progress-drain"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/recovery_progress/publisher.py"
        "cascade.sourceSymbol" "drain_recovery_progress"
    }
}

code_watchdog_progress_publish = element "publish_committed_transition" "Function" "Carries one 250 ms deadline through recovery append, publisher locking, mapping and bounded immutable-page publication." {
    properties {
        "cascade.semanticId" "element.code.watchdog.progress-publish"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/recovery_progress/publisher.py"
        "cascade.sourceSymbol" "publish_committed_transition"
    }
}

code_watchdog_milestone_record = element "record_transcript_milestone" "Function" "Uses one 250 ms deadline to map a committed acknowledgement, refresh ordered entry references and publish dirty aliases." {
    properties {
        "cascade.semanticId" "element.code.watchdog.milestone-record"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/recovery_progress/publisher.py"
        "cascade.sourceSymbol" "record_transcript_milestone"
    }
}

code_watchdog_milestone_upsert = element "_record_transcript_milestone" "Function" "Fences current source routing through publisher commit within the caller's remaining deadline and rejects immutable identity conflicts." {
    properties {
        "cascade.semanticId" "element.code.watchdog.milestone-upsert"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/recovery_progress/publisher.py"
        "cascade.sourceSymbol" "_record_transcript_milestone"
    }
}

watchdog_tick_to_dispatch = code_watchdog_tick -> code_watchdog_dispatch "Advances eligible Tasks through automation" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-tick-to-dispatch"
    }
}

watchdog_tick_to_health = code_watchdog_tick -> code_watchdog_health "Checks health without waiting for resumed Task turns" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-tick-to-health"
    }
}

watchdog_audit_lane_to_publish = code_watchdog_audit_lane -> code_watchdog_publish "Publishes completed observation evidence" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-audit-lane-to-publish"
    }
}

watchdog_tick_to_progress_drain = code_watchdog_tick -> code_watchdog_progress_drain "Drains committed progress before slow watchdog work" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-tick-to-progress-drain"
    }
}

watchdog_progress_drain_to_publish = code_watchdog_progress_drain -> code_watchdog_progress_publish "Publishes each bounded dirty owner batch" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-progress-drain-to-publish"
    }
}


// Boss — implementation.

code_boss_queue = element "process_boss_queue" "Function" "Handles durable orders and persists the acknowledged queue cursor." {
    properties {
        "cascade.semanticId" "element.code.boss.queue"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/graph.py"
        "cascade.sourceSymbol" "process_boss_queue"
    }
}

code_boss_order = element "process_boss_event" "Function" "Route explicit orders to canonical dispatch or drain one Feature." {
    properties {
        "cascade.semanticId" "element.code.boss.order"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/orders.py"
        "cascade.sourceSymbol" "process_boss_event"
    }
}

code_boss_dispatch_children = element "dispatch_feature_tasks" "Function" "Use one scoped Boss view to dispatch eligible Tasks for the requested Feature. Recheck parent and capacity at admission." {
    properties {
        "cascade.semanticId" "element.code.boss.dispatch-children"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/orders.py"
        "cascade.sourceSymbol" "dispatch_feature_tasks"
    }
}

code_boss_merge = element "merge_task_branch" "Function" "Check the Architect decision and validated commit pair against the actual merge candidate. Preserve the exact merge identity on the queued action before completing an automated Task." {
    properties {
        "cascade.semanticId" "element.code.boss.merge"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/merge.py"
        "cascade.sourceSymbol" "merge_task_branch"
    }
}

code_boss_epic_promote = element "promote_epic_to_trunk" "Function" "Promotes an Epic only through the exact physical-board and accepted-history merge gate." {
    properties {
        "cascade.semanticId" "element.code.boss.epic-promote"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/merge.py"
        "cascade.sourceSymbol" "promote_epic_to_trunk"
    }
}

code_boss_feature = element "try_complete_feature" "Function" "Checks child delivery, unread merge events, admitted Lead turns and independent repair verification. Local delivery integrates the terminal Feature record into the Epic before announcing completion." {
    properties {
        "cascade.semanticId" "element.code.boss.feature"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/rollup.py"
        "cascade.sourceSymbol" "try_complete_feature"
    }
}

code_boss_repair_postcheck_gate = element "_current_open_review_postcheck_matches" "Function" "Check the verified action and corrected PR source, accepted merge and observed Epic target under the closeout lock." {
    properties {
        "cascade.semanticId" "element.code.boss.repair-postcheck-gate"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/rollup.py"
        "cascade.sourceSymbol" "_current_open_review_postcheck_matches"
    }
}

code_boss_finish_epic = element "_finish_epic_completion_result" "Function" "Routes published Epics directly to their original review. Checks child readiness before publication or local promotion." {
    properties {
        "cascade.semanticId" "element.code.boss.finish-epic"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_finish_epic_completion_result"
    }
}

code_boss_finish_retirement = element "_finish_epic_retirement" "Function" "Retries safe local fast-forward and worktree retirement for completed Epics with retained checkouts. Never reopens delivery." {
    properties {
        "cascade.semanticId" "element.code.boss.finish-retirement"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_finish_epic_retirement"
    }
}

code_boss_closed_cleanup = element "cleanup_closed_epics" "Function" "Run local branch maintenance after completion. Failures leave the Epic closed and can be retried in one batch." {
    properties {
        "cascade.semanticId" "element.code.boss.closed-cleanup"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "cleanup_closed_epics"
    }
}

code_boss_close_result = element "try_complete_epic_result" "Function" "Serialize Epic delivery and request local branch cleanup after successful closure." {
    properties {
        "cascade.semanticId" "element.code.boss.close-result"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "try_complete_epic_result"
    }
}

code_boss_emit_epic = element "_emit_epic_completed" "Function" "Publishes EpicCompleted to the War Room once for the delivered Epic." {
    properties {
        "cascade.semanticId" "element.code.boss.emit-epic"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_emit_epic_completed"
    }
}

code_workspace_pinned_trunk = element "create_pinned_trunk_workspace" "Function" "Fetches and pins the target in a detached checkout for remote merge verification without changing operator HEAD." {
    properties {
        "cascade.semanticId" "element.code.workspace.pinned-trunk"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/closeout.py"
        "cascade.sourceSymbol" "create_pinned_trunk_workspace"
    }
}

code_boss_epic = element "confirm_epic_complete_result" "Function" "Records a human request to prepare the Epic review and enters the same completion path as automation. A merged review needs no further approval." {
    properties {
        "cascade.semanticId" "element.code.boss.epic"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "confirm_epic_complete_result"
    }
}

code_boss_retry = element "retry_pending_task_merges" "Function" "Replay an interrupted parent notification without another Git merge. Check sibling waits before revalidating moved heads. Reconcile completed late deliveries after queue removal." {
    properties {
        "cascade.semanticId" "element.code.boss.retry"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "retry_pending_task_merges"
    }
}

boss_queue_to_order = code_boss_queue -> code_boss_order "Dispatches unread orders" {
    properties {
        "cascade.semanticId" "relationship.code-boss-queue-to-order"
    }
}

boss_retry_to_merge = code_boss_retry -> code_boss_merge "Replays pending Task integration" {
    properties {
        "cascade.semanticId" "relationship.code-boss-retry-to-merge"
    }
}

boss_merge_to_feature = code_boss_merge -> code_boss_feature "Successful delivery feeds Feature completion reconciliation" {
    properties {
        "cascade.semanticId" "relationship.code-boss-merge-to-feature"
    }
}

boss_feature_to_epic = code_boss_feature -> code_boss_epic "Supplies child completion evidence" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-to-epic"
    }
}


// Comments and amendments — implementation.

code_collaboration_comment = element "comment" "Function" "Records section-addressed feedback in a durable sidecar." {
    properties {
        "cascade.semanticId" "element.code.collaboration.comment"
        "cascade.parent" "element.component.collaboration"
        "cascade.sourcePath" "cascade/comments/store.py"
        "cascade.sourceSymbol" "comment"
    }
}

code_collaboration_preserve = element "preserve_comment_history" "Function" "Archives original thread IDs and copies comments and replies into the surviving owner's sidecar." {
    properties {
        "cascade.semanticId" "element.code.collaboration.preserve"
        "cascade.parent" "element.component.collaboration"
        "cascade.sourcePath" "cascade/comments/store.py"
        "cascade.sourceSymbol" "preserve_comment_history"
    }
}

code_collaboration_route = element "route_feature_comment" "Function" "Routes Feature feedback to the affected Task owner." {
    properties {
        "cascade.semanticId" "element.code.collaboration.route"
        "cascade.parent" "element.component.collaboration"
        "cascade.sourcePath" "cascade/comments/handoffs.py"
        "cascade.sourceSymbol" "route_feature_comment"
    }
}

code_collaboration_gate = element "blocking_threads_for" "Function" "Finds unresolved blocking threads that apply to a work item." {
    properties {
        "cascade.semanticId" "element.code.collaboration.gate"
        "cascade.parent" "element.component.collaboration"
        "cascade.sourcePath" "cascade/comments/gate.py"
        "cascade.sourceSymbol" "blocking_threads_for"
    }
}

code_collaboration_propose = element "propose_epic_amendment" "Function" "Proposes a Feature-to-Epic change to an owned section." {
    properties {
        "cascade.semanticId" "element.code.collaboration.propose"
        "cascade.parent" "element.component.collaboration"
        "cascade.sourcePath" "cascade/feature/amendments.py"
        "cascade.sourceSymbol" "propose_epic_amendment"
    }
}

code_collaboration_sidecar = element "write_sidecar" "Function" "Persists the amendment metadata and proposed diff." {
    properties {
        "cascade.semanticId" "element.code.collaboration.sidecar"
        "cascade.parent" "element.component.collaboration"
        "cascade.sourcePath" "cascade/amendments/store.py"
        "cascade.sourceSymbol" "write_sidecar"
    }
}

code_collaboration_resolve = element "resolve_amendment" "Function" "Resolves the workspace amendment under the Epic scope and updates the plan and Feature status in their owning checkouts." {
    properties {
        "cascade.semanticId" "element.code.collaboration.resolve"
        "cascade.parent" "element.component.collaboration"
        "cascade.sourcePath" "cascade/epic/amendments.py"
        "cascade.sourceSymbol" "resolve_amendment"
    }
}

collaboration_route_to_comment = code_collaboration_route -> code_collaboration_comment "Routes recorded feedback" {
    properties {
        "cascade.semanticId" "relationship.code-collaboration-route-to-comment"
    }
}

collaboration_gate_to_comment = code_collaboration_gate -> code_collaboration_comment "Evaluates recorded threads" {
    properties {
        "cascade.semanticId" "relationship.code-collaboration-gate-to-comment"
    }
}

collaboration_propose_to_sidecar = code_collaboration_propose -> code_collaboration_sidecar "Stores the proposal" {
    properties {
        "cascade.semanticId" "relationship.code-collaboration-propose-to-sidecar"
    }
}

collaboration_sidecar_to_resolve = code_collaboration_sidecar -> code_collaboration_resolve "Provides evidence for an Epic decision" {
    properties {
        "cascade.semanticId" "relationship.code-collaboration-sidecar-to-resolve"
    }
}


// HTTP and operator identity — implementation.

code_http_serve = element "serve" "Function" "Creates the loopback server and binds its request handler." {
    properties {
        "cascade.semanticId" "element.code.http.serve"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "serve"
    }
}

code_http_handler = element "WarRoomRequestHandler" "Class" "Dispatches API and page requests." {
    properties {
        "cascade.semanticId" "element.code.http.handler"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler"
    }
}

code_http_json_response = element "WarRoomRequestHandler._json_response_with_headers" "Method" "Serializes JSON, negotiates gzip for responses of at least 4096 bytes and sets the encoded length and Vary header." {
    properties {
        "cascade.semanticId" "element.code.http.json-response"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._json_response_with_headers"
    }
}

code_http_brief_template = element "brief_template" "Function" "Returns provider-neutral defaults and saved neutral or legacy brief selections without provider discovery." {
    properties {
        "cascade.semanticId" "element.code.http.brief-template"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/briefs.py"
        "cascade.sourceSymbol" "brief_template"
    }
}

code_http_activation_inventory = element "handle_get_brief_inventory" "Function" "Returns neutral inventory or work-scoped activation choices with verified snapshot revision and evidence identities. Offers standard-mode defaults when admission verifies the selected models can run without Flex." {
    properties {
        "cascade.semanticId" "element.code.http.activation-inventory"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/brief_inventory_routes.py"
        "cascade.sourceSymbol" "handle_get_brief_inventory"
    }
}

code_http_brief_load = element "load_brief_edit" "Function" "Loads a brief into its existing neutral or legacy edit representation without migration." {
    properties {
        "cascade.semanticId" "element.code.http.brief-load"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/brief_edit.py"
        "cascade.sourceSymbol" "load_brief_edit"
    }
}

code_http_brief_validate = element "validate_brief_edit" "Function" "Revalidates the existing representation before a review candidate can be persisted." {
    properties {
        "cascade.semanticId" "element.code.http.brief-validate"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/brief_edit.py"
        "cascade.sourceSymbol" "validate_brief_edit"
    }
}

code_http_post_dispatch = element "Operator POST dispatch" "Method" "Applies work admission and routes requests to action-specific policy checks." {
    properties {
        "cascade.semanticId" "element.code.http.post-dispatch"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._do_post"
    }
}

http_handler_to_dispatch = code_http_handler -> code_http_post_dispatch "Dispatches POST requests within deferred kickoffs" {
    properties {
        "cascade.semanticId" "relationship.http-handler-to-dispatch"
    }
}

code_http_review_repair = element "handle_post_review_repair" "Function" "Attributes one exact open-review repair request to the local operator, delegates to the durable adapter, and preserves its typed result." {
    properties {
        "cascade.semanticId" "element.code.http.review-repair"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/review_routes.py"
        "cascade.sourceSymbol" "handle_post_review_repair"
    }
}

code_http_review_resume = element "handle_post_review_resume" "Function" "Validates a request for the current Feature, action and reserved Task." {
    properties {
        "cascade.semanticId" "element.code.http.review-resume"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/review_routes.py"
        "cascade.sourceSymbol" "handle_post_review_resume"
    }
}

code_http_review_get = element "GET /api/open-reviews" "Function" "Returns row-capped read-only projections of open reviews, stored owner obligations and post-merge delivery evidence." {
    properties {
        "cascade.semanticId" "element.code.http.review-get"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/review_routes.py"
        "cascade.sourceSymbol" "handle_get_open_reviews"
    }
}

code_http_health = element "handle_get_health" "Function" "Returns the shared bounded supervisor, upgrade and admission projection without transition or external-system mutation." {
    properties {
        "cascade.semanticId" "element.code.http.health"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/health_routes.py"
        "cascade.sourceSymbol" "handle_get_health"
    }
}

code_http_health_projection = element "supervisor_health_http_payload" "Function" "Builds the 16 KiB operator_upgrade v1 allowlist from 64 KiB inputs and fails stale or incomplete pair evidence closed." {
    properties {
        "cascade.semanticId" "element.code.http.health-projection"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/workspace/supervisor_readiness.py"
        "cascade.sourceSymbol" "supervisor_health_http_payload"
    }
}

http_handler_to_json_response = code_http_handler -> code_http_json_response "Serializes negotiated JSON responses" {
    properties {
        "cascade.semanticId" "relationship.http-handler-to-json-response"
    }
}

http_serve_to_handler = code_http_serve -> code_http_handler "Installs" {
    properties {
        "cascade.semanticId" "relationship.code-http-serve-to-handler"
    }
}

http_handler_to_brief_template = code_http_handler -> code_http_brief_template "Serves brief defaults and saved selections" {
    properties {
        "cascade.semanticId" "relationship.code-http-handler-to-brief-template"
    }
}

http_handler_to_activation_inventory = code_http_handler -> code_http_activation_inventory "Serves fresh activation choices and defaults" {
    properties {
        "cascade.semanticId" "relationship.code-http-handler-to-activation-inventory"
    }
}

http_handler_to_brief_load = code_http_handler -> code_http_brief_load "Loads editable backlog briefs" {
    properties {
        "cascade.semanticId" "relationship.code-http-handler-to-brief-load"
    }
}

http_brief_load_to_validate = code_http_brief_load -> code_http_brief_validate "Preserves the selected edit representation" {
    properties {
        "cascade.semanticId" "relationship.code-http-brief-load-to-validate"
    }
}

http_brief_validate_to_render = code_http_brief_validate -> code_board_render "Builds a Board-owned persistence candidate" {
    properties {
        "cascade.semanticId" "relationship.code-http-brief-validate-to-render"
    }
}

http_health_to_projection = code_http_health -> code_http_health_projection "Requests the shared bounded read-only operator projection" {
    properties {
        "cascade.semanticId" "relationship.code-http-health-to-projection"
    }
}

// Architecture browser — implementation.

code_browse_controller = element "createController" "Function" "Manages context selection, linked navigation, generation reset and focus continuity." {
    properties {
        "cascade.semanticId" "element.code.browse.controller"
        "cascade.parent" "element.component.architecture-browser"
        "cascade.sourcePath" "cascade/war_room/static/architecture_tab.js"
        "cascade.sourceSymbol" "createController"
    }
}

code_browse_snapshot = element "create_snapshot" "Function" "Authorizes the selection and creates a pinned snapshot." {
    properties {
        "cascade.semanticId" "element.code.browse.snapshot"
        "cascade.parent" "element.component.architecture-browser"
        "cascade.sourcePath" "cascade/war_room/architecture_routes.py"
        "cascade.sourceSymbol" "create_snapshot"
    }
}

code_browse_projection = element "snapshot_projection" "Function" "Builds the verified diagram and navigation response." {
    properties {
        "cascade.semanticId" "element.code.browse.projection"
        "cascade.parent" "element.component.architecture-browser"
        "cascade.sourcePath" "cascade/war_room/architecture_routes.py"
        "cascade.sourceSymbol" "snapshot_projection"
    }
}

code_browse_resource = element "resource_bytes" "Function" "Serves approved resources from a pinned revision; refuses deleted or renamed source declarations." {
    properties {
        "cascade.semanticId" "element.code.browse.resource"
        "cascade.parent" "element.component.architecture-browser"
        "cascade.sourcePath" "cascade/war_room/architecture_routes.py"
        "cascade.sourceSymbol" "resource_bytes"
    }
}

browse_controller_to_snapshot = code_browse_controller -> code_browse_snapshot "Pins the selected branch over HTTP" {
    properties {
        "cascade.semanticId" "relationship.code-browse-controller-to-snapshot"
    }
}

browse_controller_to_projection = code_browse_controller -> code_browse_projection "Fetches verified view and target metadata" {
    properties {
        "cascade.semanticId" "relationship.code-browse-controller-to-projection"
    }
}

browse_controller_to_resource = code_browse_controller -> code_browse_resource "Opens pinned design and source resources" {
    properties {
        "cascade.semanticId" "relationship.code-browse-controller-to-resource"
    }
}


// Dashboard and audit reads — implementation.

code_dashboard_router = element "WarRoomRequestHandler.do_GET" "Method" "Routes loopback page and API reads." {
    properties {
        "cascade.semanticId" "element.code.dashboard.router"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler.do_GET"
    }
}

code_dashboard_changes = element "checkLocalChanges" "Function" "Subscribes visible tabs to board events and coalesces notifications through the ordinary board loader." {
    properties {
        "cascade.semanticId" "element.code.dashboard.changes"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "checkLocalChanges"
    }
}

code_dashboard_stream = element "WarRoomRequestHandler._handle_board_events" "Method" "Streams the current revision and active close receipt to bounded local subscribers." {
    properties {
        "cascade.semanticId" "element.code.dashboard.stream"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._handle_board_events"
    }
}

code_dashboard_notify = element "board_changed" "Function" "Wakes local subscribers after board, execution, review and team activity changes." {
    properties {
        "cascade.semanticId" "element.code.dashboard.notify"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/board_changes.py"
        "cascade.sourceSymbol" "board_changed"
    }
}

code_dashboard_revision = element "board_revision" "Function" "Fingerprints local ledger and directory metadata without contacting the forge or acquiring lifecycle locks." {
    properties {
        "cascade.semanticId" "element.code.dashboard.revision"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/local_changes.py"
        "cascade.sourceSymbol" "board_revision"
    }
}

code_dashboard_close_worker = element "WarRoomHTTPServer.start_close" "Method" "Joins repeated requests to one drain-tracked close worker. Only canonical lifecycle evidence authorizes completion." {
    properties {
        "cascade.semanticId" "element.code.dashboard.close-worker"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomHTTPServer.start_close"
    }
}

code_dashboard_lock_budget = element "bounded_projection" "Function" "Limits each protected read in the request context. Contention aborts the projection without holding the lifecycle lock across the response." {
    properties {
        "cascade.semanticId" "element.code.dashboard.lock-budget"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/board/lock.py"
        "cascade.sourceSymbol" "bounded_projection"
    }
}

code_dashboard_board_gate = element "WarRoomRequestHandler._handle_board" "Method" "Admits one board projection at a time. Bounds nested lifecycle, priority, registry and cache lock waits and returns 503 with Retry-After on contention. Keeps the slot through disconnect and response completion." {
    properties {
        "cascade.semanticId" "element.code.dashboard.board-gate"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._handle_board"
    }
}

code_dashboard_payload = element "WarRoomRequestHandler._board_payload" "Method" "Resolves the selected lens, priority order and operator-specific attention. A fresh retry bypasses the merged cache." {
    properties {
        "cascade.semanticId" "element.code.dashboard.payload"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._board_payload"
    }
}

code_dashboard_attempt_projection = element "project_attempt_evidence" "Function" "Bounds stage detail across five Task attempts. Exposes the current correction ID and review holds without private feedback." {
    properties {
        "cascade.semanticId" "element.code.dashboard.attempt-projection"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "project_attempt_evidence"
    }
}

code_dashboard_cohort_projection = element "task_cohort_projection" "Function" "Derives bounded sample size, missing counts, median, nearest-rank p95, variance, stage quality and overlap labels from one execution snapshot." {
    properties {
        "cascade.semanticId" "element.code.dashboard.cohort-projection"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "task_cohort_projection"
    }
}

code_dashboard_attempt_detail = element "attempt_evidence_detail" "Function" "Reads one immutable Task attempt identity and returns bounded available, missing, stale or error evidence without starting work." {
    properties {
        "cascade.semanticId" "element.code.dashboard.attempt-detail"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "attempt_evidence_detail"
    }
}

code_http_attempt_evidence = element "WarRoomRequestHandler._handle_task_attempt_evidence" "Method" "Validates an exact Task attempt selector and returns its read-only evidence state." {
    properties {
        "cascade.semanticId" "element.code.http.attempt-evidence"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._handle_task_attempt_evidence"
    }
}

code_dashboard_board_response = element "WarRoomRequestHandler._build_board_response" "Method" "Builds focused rows with priority and attention evidence from one snapshot. Rebuilds once with a fresh scan if a path disappears before the response is ready." {
    properties {
        "cascade.semanticId" "element.code.dashboard.board-response"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._build_board_response"
    }
}

code_dashboard_render = element "render_war_room_page" "Function" "Renders the dashboard shell with collapsed completed lanes and demand-loaded utility panels." {
    properties {
        "cascade.semanticId" "element.code.dashboard.render"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/views.py"
        "cascade.sourceSymbol" "render_war_room_page"
    }
}

code_dashboard_supervisor_banner = element "supervisorBannerText" "Function" "Distinguishes active upgrades and degraded service from a healthy local start. Keeps deployment verification separate from permission to work." {
    properties {
        "cascade.semanticId" "element.code.dashboard.supervisor-banner"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "supervisorBannerText"
    }
}

code_dashboard_health_poll = element "pollSupervisorHealth" "Function" "Polls health on a ten-second deadline, orders responses by token, and invalidates stale or hidden-tab evidence." {
    properties {
        "cascade.semanticId" "element.code.dashboard.health-poll"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "pollSupervisorHealth"
    }
}

code_dashboard_audit = element "handle_get_health_audit_page" "Function" "Validates audit pagination and requests a published epoch." {
    properties {
        "cascade.semanticId" "element.code.dashboard.audit"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/health_routes.py"
        "cascade.sourceSymbol" "handle_get_health_audit_page"
    }
}

code_dashboard_reader = element "read_audit_projection" "Function" "Reads a bounded immutable audit slice." {
    properties {
        "cascade.semanticId" "element.code.dashboard.reader"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/audit_projection_reader.py"
        "cascade.sourceSymbol" "read_audit_projection"
    }
}

code_dashboard_open_reviews = element "handle_get_open_reviews" "Function" "Reads accountable open reviews and team checks on demand under one request-local board scan snapshot. Excludes observed merged and closed reviews, including merges pending delivery verification." {
    properties {
        "cascade.semanticId" "element.code.dashboard.open-reviews"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/review_routes.py"
        "cascade.sourceSymbol" "handle_get_open_reviews"
    }
}

code_dashboard_task_status = element "taskExecutionStatus" "Function" "Distinguish a sibling wait, unavailable correction and unchanged evidence from queued and active review." {
    properties {
        "cascade.semanticId" "element.code.dashboard.task-status"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "taskExecutionStatus"
    }
}

code_dashboard_review_activity = element "appendReviewActivity" "Function" "Shows elapsed review or test time on Task and Feature cards. Advances the visible clock locally without requesting a new board." {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-activity"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "appendReviewActivity"
    }
}

code_dashboard_review_controls = element "appendReviewActions" "Function" "Shows the inspected destination and host capability, binds operator actions to the registered generation and retains confirmation while Cascade reconciles." {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-controls"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "appendReviewActions"
    }
}

code_dashboard_card = element "buildRow" "Function" "Show team activity and review evidence. Direct scoped Epic approvals to the plan viewer and reserve manual Task merge for projects with automation disabled." {
    properties {
        "cascade.semanticId" "element.code.dashboard.card"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "buildRow"
    }
}

code_dashboard_board_columns = element "board_view_from_index" "Function" "Batch delivery evidence for visible rows and active Epic children. Apply shared Epic delivery status, count integrated Features and flag approvals that require displayed context. Keep global recovery notifications." {
    properties {
        "cascade.semanticId" "element.code.dashboard.board-columns"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "board_view_from_index"
    }
}

code_dashboard_epic_snapshots = element "epic_review_snapshots" "Function" "Decodes all requested Epic review snapshots from one persisted registry revision for presentation and scope selection." {
    properties {
        "cascade.semanticId" "element.code.dashboard.epic-snapshots"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "epic_review_snapshots"
    }
}

code_dashboard_review_projection = element "feature_review_views" "Function" "Projects inspected merge tokens, host support and generation receipts for Feature and Epic board, room, and open-review projections with original identity, accountable owners, delivery phase, row-capped CI/feedback evidence, and typed prerequisites. Reports exhausted repair budgets separately from CI freshness." {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-projection"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "feature_review_views"
    }
}

code_dashboard_epic_recovery = element "_epic_recovery_projection" "Function" "Joins persisted Epic original route, exact heads and generation to its canonical owner action, distinguishing admission, execution and independent verification." {
    properties {
        "cascade.semanticId" "element.code.dashboard.epic-recovery"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_epic_recovery_projection"
    }
}

code_dashboard_delivery_projection = element "_post_merge_delivery_projection" "Function" "Projects bounded candidate fields and accepted Feature integration. Expiry of open review checks preserves verified delivery. Integration checks belong to the Epic PR." {
    properties {
        "cascade.semanticId" "element.code.dashboard.delivery-projection"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_post_merge_delivery_projection"
    }
}

code_dashboard_epic_delivery_projection = element "epic_review_snapshot_to_dict" "Function" "Shows a completed Epic from the merged review receipt independently of CI and local checkout diagnostics." {
    properties {
        "cascade.semanticId" "element.code.dashboard.epic-delivery-projection"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "epic_review_snapshot_to_dict"
    }
}

code_dashboard_epic_delivery_ui = element "append" "Function" "Shows Done after remote verification. Reports post-merge checks and deferred checkout maintenance independently." {
    properties {
        "cascade.semanticId" "element.code.dashboard.epic-delivery-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/epic_close_review_ui.js"
        "cascade.sourceSymbol" "append"
    }
}

code_dashboard_review_ui = element "createOpenReviewsPane" "Function" "Shows the blocked Task and finite grant, submits repair, resume or recheck, then refreshes the original review." {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/open_reviews_pane.js"
        "cascade.sourceSymbol" "createOpenReviewsPane"
    }
}

code_feature_latest_open_review_repair = element "latest_feature_repair_records" "Function" "Reads the canonical action ledger once and retains the latest waiting, active, refused, or verified open-review repair generation for presentation." {
    properties {
        "cascade.semanticId" "element.code.feature.latest-open-review-repair"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "latest_feature_repair_records"
    }
}

code_dashboard_progress_contract = element "_derive_entry" "Function" "Defines the versioned safe recovery states, ordering priority, freshness and sanitized presentation fields materialized for Dashboard consumers." {
    properties {
        "cascade.semanticId" "element.code.dashboard.progress-contract"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/recovery_progress/publisher.py"
        "cascade.sourceSymbol" "_derive_entry"
    }
}

code_dashboard_progress_ui = element "loadCurrentRecoveryProgress" "Function" "Reads and renders revision-bound safe recovery entries beside Historical while refusing stale graph or revision responses." {
    properties {
        "cascade.semanticId" "element.code.dashboard.progress-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "loadCurrentRecoveryProgress"
    }
}

code_dashboard_chat_compose = element "submitChatCompose" "Function" "Posts the draft to the attached team before refreshing Historical pages. Restores the draft after failure when the same composer is empty." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat-compose"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "submitChatCompose"
    }
}

code_dashboard_transcript_ui = element "pollChatSidecar" "Function" "Polls incarnation-bound Historical pages and current progress together while merging incremental messages by durable identity without mixing history." {
    properties {
        "cascade.semanticId" "element.code.dashboard.transcript-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "pollChatSidecar"
    }
}

code_dashboard_lifecycle_ui = element "lifecycleActionButton" "Function" "Shows pending and acknowledged Epic actions and row-local refusal reasons across row replacements; waits for canonical board confirmation." {
    properties {
        "cascade.semanticId" "element.code.dashboard.lifecycle-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "lifecycleActionButton"
    }
}

code_dashboard_scope_query = element "boardScopeQuery" "Function" "Specifies the selected Epic, selected Feature and attached Feature room for the focused board read." {
    properties {
        "cascade.semanticId" "element.code.dashboard.scope-query"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "boardScopeQuery"
    }
}

code_dashboard_bootstrap = element "bootstrapWarRoom" "Function" "Starts health and audit alongside board loading, defers expensive utility reads until expansion, and starts chat and recent toast polling after the board." {
    properties {
        "cascade.semanticId" "element.code.dashboard.bootstrap"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "bootstrapWarRoom"
    }
}

code_dashboard_board_poll = element "scheduleBoardPoll" "Function" "Refreshes external changes and missed events in visible tabs. Uses the server retry delay on busy reads and backs off to sixty seconds on other failures." {
    properties {
        "cascade.semanticId" "element.code.dashboard.board-poll"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "scheduleBoardPoll"
    }
}

code_dashboard_attempt_timing = element "appendTaskTiming" "Function" "Shows bounded current and retried attempt spans, stage quality and overlap labels without adding stages into elapsed time." {
    properties {
        "cascade.semanticId" "element.code.dashboard.attempt-timing"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "appendTaskTiming"
    }
}

code_dashboard_attempt_evidence_load = element "loadAttemptEvidence" "Function" "Lazily reads one exact attempt after an operator request and caches its explicit available, stale, missing or error state across board refreshes." {
    properties {
        "cascade.semanticId" "element.code.dashboard.attempt-evidence-load"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "loadAttemptEvidence"
    }
}

code_dashboard_attempt_evidence_render = element "renderAttemptEvidence" "Function" "Renders bounded stage reason, owner, next action, quality and overlap evidence with live status feedback." {
    properties {
        "cascade.semanticId" "element.code.dashboard.attempt-evidence-render"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "renderAttemptEvidence"
    }
}

code_dashboard_cohort = element "renderTaskCohort" "Function" "Renders server-derived matched cohort statistics, missing counts and ordered stage bottleneck evidence for the selected Feature." {
    properties {
        "cascade.semanticId" "element.code.dashboard.cohort"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "renderTaskCohort"
    }
}

code_dashboard_board_refresh = element "loadBoardView" "Function" "Shares reads for a matching focus, fetches after writes or lens changes, discards superseded responses and renders before cancellation lookup completes with cancellation disabled. Defers row replacement during a pointer gesture. Refreshes Open Reviews only when open." {
    properties {
        "cascade.semanticId" "element.code.dashboard.board-refresh"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "loadBoardView"
    }
}

code_dashboard_plan_approval = element "initEpicPlanReadinessChrome" "Function" "Shows approval pending or confirmed, preserves exact review context and checks durable approval after an ambiguous response." {
    properties {
        "cascade.semanticId" "element.code.dashboard.plan-approval"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "initEpicPlanReadinessChrome"
    }
}

code_dashboard_feature_plan_approval = element "initFeaturePlanApprovalChrome" "Function" "Shows the reviewed Feature tuple or eligible written plan, submits one bounded approval action, and reconciles saved, refused or transport-uncertain outcomes with canonical document readiness." {
    properties {
        "cascade.semanticId" "element.code.dashboard.feature-plan-approval"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "initFeaturePlanApprovalChrome"
    }
}

code_dashboard_post = element "WarRoomRequestHandler.do_POST" "Method" "Routes operator lifecycle writes to canonical services with extended connection deadlines for activation and approval." {
    properties {
        "cascade.semanticId" "element.code.dashboard.post"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler.do_POST"
    }
}

dashboard_chat_compose_to_post = code_dashboard_chat_compose -> code_dashboard_post "Sends the draft to the attached graph with the lifecycle deadline" {
    properties {
        "cascade.semanticId" "relationship.dashboard-chat-compose-to-post"
    }
}

dashboard_chat_compose_to_transcript_ui = code_dashboard_chat_compose -> code_dashboard_transcript_ui "Refreshes Historical after the write is acknowledged" {
    properties {
        "cascade.semanticId" "relationship.dashboard-chat-compose-to-transcript-ui"
    }
}

dashboard_changes_to_stream = code_dashboard_changes -> code_dashboard_stream "Subscribes to board events" {
    properties {
        "cascade.semanticId" "relationship.dashboard-changes-to-stream"
    }
}

dashboard_stream_to_revision = code_dashboard_stream -> code_dashboard_revision "Fingerprints the latest state" {
    properties {
        "cascade.semanticId" "relationship.dashboard-stream-to-revision"
    }
}

dashboard_notify_to_stream = code_dashboard_notify -> code_dashboard_stream "Signals a new local generation" {
    properties {
        "cascade.semanticId" "relationship.dashboard-notify-to-stream"
    }
}

dashboard_changes_to_board_refresh = code_dashboard_changes -> code_dashboard_board_refresh "Requests a current projection after a change" {
    properties {
        "cascade.semanticId" "relationship.dashboard-changes-to-board-refresh"
    }
}

dashboard_post_to_close_worker = code_dashboard_post -> code_dashboard_close_worker "Submits a human close request" {
    properties {
        "cascade.semanticId" "relationship.dashboard-post-to-close-worker"
    }
}

dashboard_changes_to_close_worker = code_dashboard_changes -> code_dashboard_close_worker "Rejoins current close progress using a bounded receipt" {
    properties {
        "cascade.semanticId" "relationship.dashboard-changes-to-close-worker"
    }
}

dashboard_router_to_board_gate = code_dashboard_router -> code_dashboard_board_gate "Routes board GET to single-flight admission" {
    properties {
        "cascade.semanticId" "relationship.dashboard-router-to-board-gate"
    }
}

dashboard_board_gate_to_response = code_dashboard_board_gate -> code_dashboard_board_response "Holds one projection slot through the response and any fresh scan" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-gate-to-response"
    }
}

dashboard_board_response_to_columns = code_dashboard_payload -> code_dashboard_board_columns "Supplies one full board snapshot and requested lens" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-response-to-columns"
    }
}

dashboard_columns_to_attempt_projection = code_dashboard_board_columns -> code_dashboard_attempt_projection "Bounds allowlisted current and historical attempt evidence for each visible Task" {
    properties {
        "cascade.semanticId" "relationship.dashboard-columns-to-attempt-projection"
    }
}

dashboard_columns_to_cohort_projection = code_dashboard_board_columns -> code_dashboard_cohort_projection "Derives each visible Feature cohort from the same batched execution read" {
    properties {
        "cascade.semanticId" "relationship.dashboard-columns-to-cohort-projection"
    }
}

http_attempt_evidence_to_attempt_detail = code_http_attempt_evidence -> code_dashboard_attempt_detail "Reads one bounded attempt by immutable identity" {
    properties {
        "cascade.semanticId" "relationship.http-attempt-evidence-to-attempt-detail"
    }
}

dashboard_board_response_to_json = code_dashboard_board_response -> code_http_json_response "Returns negotiated compressed JSON" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-response-to-json"
    }
}

dashboard_router_to_open_reviews = code_dashboard_router -> code_dashboard_open_reviews "Dispatches the open-review read route" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-router-to-open-reviews"
    }
}


dashboard_columns_to_epic_snapshots = code_dashboard_board_columns -> code_dashboard_epic_snapshots "Batches Epic review records before row projection" {
    properties {
        "cascade.semanticId" "relationship.dashboard-columns-to-epic-snapshots"
    }
}

dashboard_board_columns_to_review_projection = code_dashboard_board_columns -> code_dashboard_review_projection "Consumes review disposition and verification state for the Merged presentation without changing canonical lifecycle or granting closeout authority" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-board-columns-to-review-projection"
    }
}

dashboard_open_reviews_to_review_projection = code_dashboard_open_reviews -> code_dashboard_review_projection "Requests the shared accountable review projection" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-open-reviews-to-review-projection"
    }
}

http_review_get_to_delivery_projection = code_http_review_get -> code_dashboard_delivery_projection "Reads only the bounded persisted projection" {
    properties {
        "cascade.semanticId" "relationship.code-http-review-get-to-delivery-projection"
    }
}

dashboard_review_projection_to_epic_recovery = code_dashboard_review_projection -> code_dashboard_epic_recovery "Joins Epic review recovery evidence" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-projection-to-epic-recovery"
    }
}

dashboard_review_projection_to_delivery_projection = code_dashboard_review_projection -> code_dashboard_delivery_projection "Adds independent post-merge dimensions" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-projection-to-delivery-projection"
    }
}

dashboard_epic_projection_to_ui = code_dashboard_epic_delivery_projection -> code_dashboard_epic_delivery_ui "Supplies bounded delivery states" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-epic-projection-to-ui"
    }
}

dashboard_review_projection_to_repair_projection = code_dashboard_review_projection -> code_feature_latest_open_review_repair "Joins canonical repair generations without creating lifecycle state" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-projection-to-repair-projection"
    }
}

dashboard_review_ui_to_open_reviews = code_dashboard_review_ui -> code_dashboard_open_reviews "Refreshes accountable state through GET only" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-ui-to-open-reviews"
    }
}

dashboard_review_ui_to_repair_post = code_dashboard_review_ui -> code_http_review_repair "Submits one explicit exact repair request" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-ui-to-repair-post"
    }
}

dashboard_lifecycle_to_post = code_dashboard_lifecycle_ui -> code_dashboard_post "Submits one explicit action with a lifecycle-write deadline" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-lifecycle-to-post"
    }
}

dashboard_lifecycle_to_board_refresh = code_dashboard_lifecycle_ui -> code_dashboard_board_refresh "Reconciles result with canonical board without waiting for optional panels" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-lifecycle-to-board-refresh"
    }
}

dashboard_board_refresh_to_review_ui = code_dashboard_board_refresh -> code_dashboard_review_ui "Refreshes open review panel when visible membership changes" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-board-refresh-to-review-ui"
    }
}

dashboard_refresh_to_scope_query = code_dashboard_board_refresh -> code_dashboard_scope_query "Captures scope and rejects a superseded response" {
    properties {
        "cascade.semanticId" "relationship.dashboard-refresh-to-scope-query"
    }
}

dashboard_bootstrap_to_refresh = code_dashboard_bootstrap -> code_dashboard_board_refresh "Loads initial focused board before optional details" {
    properties {
        "cascade.semanticId" "relationship.dashboard-bootstrap-to-refresh"
    }
}

dashboard_bootstrap_to_health = code_dashboard_bootstrap -> code_dashboard_health_poll "Starts health independently of board latency" {
    properties {
        "cascade.semanticId" "relationship.dashboard-bootstrap-to-health"
    }
}

dashboard_bootstrap_to_changes = code_dashboard_bootstrap -> code_dashboard_changes "Subscribes to local updates after the first board read" {
    properties {
        "cascade.semanticId" "relationship.dashboard-bootstrap-to-changes"
    }
}

dashboard_bootstrap_to_poll = code_dashboard_bootstrap -> code_dashboard_board_poll "Starts visible-tab polling after initial load" {
    properties {
        "cascade.semanticId" "relationship.dashboard-bootstrap-to-poll"
    }
}

dashboard_poll_to_refresh = code_dashboard_board_poll -> code_dashboard_board_refresh "Refreshes after the previous request settles" {
    properties {
        "cascade.semanticId" "relationship.dashboard-poll-to-refresh"
    }
}

dashboard_board_refresh_to_router = code_dashboard_board_refresh -> code_dashboard_router "Requests the current focused board projection" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-board-refresh-to-router"
    }
}

dashboard_plan_approval_to_post = code_dashboard_plan_approval -> code_dashboard_post "Submits exact reviewed plan approval" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-plan-approval-to-post"
    }
}

dashboard_plan_approval_to_router = code_dashboard_plan_approval -> code_dashboard_router "Rechecks approval through review-state" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-plan-approval-to-router"
    }
}

dashboard_feature_plan_approval_to_post = code_dashboard_feature_plan_approval -> code_dashboard_post "Submits the exact displayed Feature review tuple" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-feature-plan-approval-to-post"
    }
}

dashboard_feature_plan_approval_to_router = code_dashboard_feature_plan_approval -> code_dashboard_router "Reconciles durable approval through review-state" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-feature-plan-approval-to-router"
    }
}

dashboard_router_to_render = code_dashboard_router -> code_dashboard_render "Serves the dashboard page" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-router-to-render"
    }
}

dashboard_health_poll_to_router = code_dashboard_health_poll -> code_dashboard_router "Polls the read-only bounded health route" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-health-poll-to-router"
    }
}

dashboard_health_poll_to_banner = code_dashboard_health_poll -> code_dashboard_supervisor_banner "Supplies only the newest fresh allowlisted response" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-health-poll-to-banner"
    }
}

dashboard_router_to_audit = code_dashboard_router -> code_dashboard_audit "Dispatches audit page requests" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-router-to-audit"
    }
}

dashboard_audit_to_reader = code_dashboard_audit -> code_dashboard_reader "Reads the requested epoch and section" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-audit-to-reader"
    }
}

// Workspace commands — implementation.

code_cli_main = element "main" "Function" "Parses and dispatches workspace, runtime, upgrade, cancellation and probe commands with bounded typed upgrade refusals." {
    properties {
        "cascade.semanticId" "element.code.cli.main"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/cli.py"
        "cascade.sourceSymbol" "main"
    }
}

code_cli_up = element "up" "Function" "Prepares the workspace and supervises worker startup." {
    properties {
        "cascade.semanticId" "element.code.cli.up"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/up.py"
        "cascade.sourceSymbol" "up"
    }
}

code_cli_worker = element "run_worker" "Function" "Starts loopback HTTP, recovery and watchdog execution in the worker." {
    properties {
        "cascade.semanticId" "element.code.cli.worker"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/worker.py"
        "cascade.sourceSymbol" "run_worker"
    }
}

cli_main_to_up = code_cli_main -> code_cli_up "Dispatches workspace startup" {
    properties {
        "cascade.semanticId" "relationship.code-cli-main-to-up"
    }
}

cli_up_to_worker = code_cli_up -> code_cli_worker "Starts the worker process with a launcher handshake" {
    properties {
        "cascade.semanticId" "relationship.code-cli-up-to-worker"
    }
}


// Repository diagnostics — implementation.

code_delivery_test = element "test_lifecycle_approval_to_rollup_system_scenario" "Function" "Checks dependency order, both files on main, HTTP board state and replay." {
    properties {
        "cascade.semanticId" "element.code.delivery.test"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/lifecycle/test_approval_to_rollup_scenario.py"
        "cascade.sourceSymbol" "test_lifecycle_approval_to_rollup_system_scenario"
    }
}

code_delivery_recheck = element "test_external_epic_recheck_from_card" "Function" "Uses Chromium and the loopback operator server to observe a scripted external merge with a stale board in flight." {
    properties {
        "cascade.semanticId" "element.code.delivery.recheck"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/war_room/test_open_reviews_api.py"
        "cascade.sourceSymbol" "test_external_epic_recheck_from_card"
    }
}

code_delivery_feature_recovery = element "test_feature_card_recovery" "Function" "Checks stacked acceptance, final integration and unmerged closure through the Feature card and local reconciliation." {
    properties {
        "cascade.semanticId" "element.code.delivery.feature-recovery"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/war_room/test_open_reviews_api.py"
        "cascade.sourceSymbol" "test_feature_card_recovery"
    }
}

code_delivery_browser = element "test_progressive_plan_during_delivery" "Function" "Checks pinned review retries and delayed responses in Chromium against scripted Git commits." {
    properties {
        "cascade.semanticId" "element.code.delivery.browser"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/lifecycle/test_approval_to_rollup_scenario.py"
        "cascade.sourceSymbol" "test_progressive_plan_during_delivery"
    }
}

code_delivery_capture = element "capture_delivery" "Function" "Records raw delivery intervals and exclusions for comparison." {
    properties {
        "cascade.semanticId" "element.code.delivery.capture"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/lifecycle/test_delivery_capture.py"
        "cascade.sourceSymbol" "capture_delivery"
    }
}

code_delivery_fixture = element "lifecycle_scenario" "Function" "Seeds disposable Git state and cleans up automation between runs." {
    properties {
        "cascade.semanticId" "element.code.delivery.fixture"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/lifecycle/conftest.py"
        "cascade.sourceSymbol" "lifecycle_scenario"
    }
}

code_delivery_http = element "lifecycle_war_room" "Function" "Serves the isolated board on loopback." {
    properties {
        "cascade.semanticId" "element.code.delivery.http"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/lifecycle/conftest.py"
        "cascade.sourceSymbol" "lifecycle_war_room"
    }
}

code_delivery_swe = element "_scripted_swe" "Function" "Writes a failing change, fixes it and checks delivery of the tested commit." {
    properties {
        "cascade.semanticId" "element.code.delivery.swe"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/lifecycle/test_approval_to_rollup_scenario.py"
        "cascade.sourceSymbol" "_scripted_swe"
    }
}

code_delivery_review = element "_close_feature_review_and_rollup" "Function" "Rejects invalid evidence before verifying the integrated Feature." {
    properties {
        "cascade.semanticId" "element.code.delivery.review"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/lifecycle/test_approval_to_rollup_scenario.py"
        "cascade.sourceSymbol" "_close_feature_review_and_rollup"
    }
}

code_delivery_forge = element "_install_epic_review_observation" "Function" "Simulates review observations and merges through a local reviewer clone." {
    properties {
        "cascade.semanticId" "element.code.delivery.forge"
        "cascade.parent" "element.component.delivery-scenario"
        "cascade.sourcePath" "tests/lifecycle/test_approval_to_rollup_scenario.py"
        "cascade.sourceSymbol" "_install_epic_review_observation"
    }
}

operator_to_delivery_tests = operator -> delivery_tests "Runs the regression suite" {
    properties {
        "cascade.semanticId" "relationship.operator-to-delivery-tests"
    }
}

delivery_tests_to_war_room = delivery_tests -> war_room "Starts an isolated HTTP server" {
    properties {
        "cascade.semanticId" "relationship.delivery-tests-to-war-room"
    }
}

delivery_tests_to_supervisor = delivery_tests -> supervisor "Calls automation passes in process" {
    properties {
        "cascade.semanticId" "relationship.delivery-tests-to-supervisor"
    }
}

delivery_tests_to_repository = delivery_tests -> repository "Uses disposable Git copies" {
    properties {
        "cascade.semanticId" "relationship.delivery-tests-to-repository"
    }
}

delivery_scenario_to_war_room = delivery_scenario -> war_room "Reads the board over loopback" {
    properties {
        "cascade.semanticId" "relationship.delivery-scenario-to-war-room"
    }
}

delivery_scenario_to_repository = delivery_scenario -> repository "Checks local and remote main" {
    properties {
        "cascade.semanticId" "relationship.delivery-scenario-to-repository"
    }
}

delivery_scenario_to_supervisor = delivery_scenario -> supervisor "Exercises queue consumption and reconciliation" {
    properties {
        "cascade.semanticId" "relationship.delivery-scenario-to-supervisor"
    }
}

code_delivery_fixture_to_code_delivery_test = code_delivery_fixture -> code_delivery_test "Supplies approved plan" {
    properties {
        "cascade.semanticId" "relationship.code-delivery-fixture-to-code-delivery-test"
    }
}

code_delivery_http_to_code_delivery_test = code_delivery_http -> code_delivery_test "Supplies board URL" {
    properties {
        "cascade.semanticId" "relationship.code-delivery-http-to-code-delivery-test"
    }
}

code_delivery_http_to_code_delivery_browser = code_delivery_http -> code_delivery_browser "Serves plan and review resources" {
    properties {
        "cascade.semanticId" "relationship.code-delivery-http-to-code-delivery-browser"
    }
}

code_delivery_test_to_code_delivery_swe = code_delivery_test -> code_delivery_swe "Runs once per Task" {
    properties {
        "cascade.semanticId" "relationship.code-delivery-test-to-code-delivery-swe"
    }
}

code_delivery_test_to_code_delivery_review = code_delivery_test -> code_delivery_review "Verifies each Feature" {
    properties {
        "cascade.semanticId" "relationship.code-delivery-test-to-code-delivery-review"
    }
}

code_delivery_test_to_code_delivery_forge = code_delivery_test -> code_delivery_forge "Installs controlled review responses" {
    properties {
        "cascade.semanticId" "relationship.code-delivery-test-to-code-delivery-forge"
    }
}

code_probe_command = element "run_probe_command" "Function" "Dispatches preparation and lifecycle diagnostic modes." {
    properties {
        "cascade.semanticId" "element.code.probe.command"
        "cascade.parent" "element.component.diagnostics"
        "cascade.sourcePath" "cascade/probe/cli.py"
        "cascade.sourceSymbol" "run_probe_command"
    }
}

code_probe_workspace = element "probe_workspace" "Function" "Allocates and cleans up a temporary Git workspace for probes." {
    properties {
        "cascade.semanticId" "element.code.probe.workspace"
        "cascade.parent" "element.component.diagnostics"
        "cascade.sourcePath" "cascade/probe/harness.py"
        "cascade.sourceSymbol" "probe_workspace"
    }
}

code_probe_lifecycle = element "run_lifecycle_probe" "Function" "Exercises successful delivery, a stall and recovery inside the fixture." {
    properties {
        "cascade.semanticId" "element.code.probe.lifecycle"
        "cascade.parent" "element.component.diagnostics"
        "cascade.sourcePath" "cascade/probe/lifecycle.py"
        "cascade.sourceSymbol" "run_lifecycle_probe"
    }
}

probe_command_to_workspace = code_probe_command -> code_probe_workspace "Sets up the temporary fixture" {
    properties {
        "cascade.semanticId" "relationship.code-probe-command-to-workspace"
    }
}

probe_command_to_lifecycle = code_probe_command -> code_probe_lifecycle "Runs lifecycle mode inside the fixture" {
    properties {
        "cascade.semanticId" "relationship.code-probe-command-to-lifecycle"
    }
}


// Workspace — implementation.

code_workspace_same_delivery_commit = element "same_delivery_commit" "Function" "Compare Git tree and ordered parent identities for validated delivery replay." {
    properties {
        "cascade.semanticId" "element.code.workspace.same-delivery-commit"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "same_delivery_commit"
    }
}

code_workspace_ownership = element "resolve_design_ownership" "Function" "Resolves the governing design and documentation destination." {
    properties {
        "cascade.semanticId" "element.code.workspace.ownership"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture.py"
        "cascade.sourceSymbol" "resolve_design_ownership"
    }
}

code_workspace_store = element "ArchitectureSnapshotStore" "Class" "Pins architecture context, model source and code revision." {
    properties {
        "cascade.semanticId" "element.code.workspace.store"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_snapshots.py"
        "cascade.sourceSymbol" "ArchitectureSnapshotStore"
    }
}

code_workspace_closure = element "materialize_c4_source_closure" "Function" "Reads all C4 sources at one revision and checks each fragment and explicit Code include against its declared owner. Review verifies the proposing checkout and reproduces the stored render identity across equivalent whole-second timeout encodings." {
    properties {
        "cascade.semanticId" "element.code.workspace.closure"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_closure.py"
        "cascade.sourceSymbol" "materialize_c4_source_closure"
    }
}

code_workspace_authoring_owner = element "require_authoring_owner" "Function" "Rejects conflicting design, contract or source ownership before an ancestor amendment enters rendering." {
    properties {
        "cascade.semanticId" "element.code.workspace.authoring-owner"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_authoring.py"
        "cascade.sourceSymbol" "require_authoring_owner"
    }
}

code_workspace_publish = element "publish_architecture_review" "Function" "Check ancestor amendment ownership before admission and publish scoped review evidence through the bounded renderer. Local reviews retain pinned C4 fragment ownership." {
    properties {
        "cascade.semanticId" "element.code.workspace.publish"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_publication.py"
        "cascade.sourceSymbol" "publish_architecture_review"
    }
}

workspace_store_to_closure = code_workspace_store -> code_workspace_closure "Materializes pinned model inputs" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-store-to-closure"
    }
}

workspace_publish_to_closure = code_workspace_publish -> code_workspace_closure "Materializes model inputs for the authorized review" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-publish-to-closure"
    }
}

workspace_store_to_scheduler = code_workspace_store -> code_review_scheduler "Schedules a bounded render" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-store-to-scheduler"
    }
}

workspace_publish_to_scheduler = code_workspace_publish -> code_review_scheduler "Schedules a bounded render" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-publish-to-scheduler"
    }
}

// Epic delivery supervision and recovery.

code_workspace_resolve = element "resolve_doc_worktree" "Function" "Resolve registered document checkout." {
    properties {
        "cascade.semanticId" "element.code.workspace.resolve"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/doc_root.py"
        "cascade.sourceSymbol" "resolve_doc_worktree"
    }
}

code_workspace_mutation_owner = element "resolve_mutation_owner" "Function" "Prove lifecycle write ownership from repository role, lineage, registry identity, and branch." {
    properties {
        "cascade.semanticId" "element.code.workspace.mutation-owner"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "resolve_mutation_owner"
    }
}

code_workspace_history_repair = element "preview_terminal_history_repair" "Function" "Resolve canonical owner paths for rejected history records without mutating or selecting a physical copy." {
    properties {
        "cascade.semanticId" "element.code.workspace.history-repair"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "preview_terminal_history_repair"
    }
}

code_workspace_doc_owner = element "doc_filesystem_root" "Function" "Route mutation callers through exact owner resolution." {
    properties {
        "cascade.semanticId" "element.code.workspace.doc-owner"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "doc_filesystem_root"
    }
}

code_workspace_board = element "merged_board" "Function" "Select Feature status and approval together from the owning plan. Ignore historical approvals in sibling checkouts." {
    properties {
        "cascade.semanticId" "element.code.workspace.board"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "merged_board"
    }
}

code_workspace_select = element "_meta_preference" "Function" "Prefer the Feature’s own plan, then its Epic plan and trunk over inherited copies. Compare columns within the same rank. Keep completed Tasks visible on the owning Feature." {
    properties {
        "cascade.semanticId" "element.code.workspace.select"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "_meta_preference"
    }
}

code_workspace_registry = element "get_integration_worktree" "Function" "Read registered work identity." {
    properties {
        "cascade.semanticId" "element.code.workspace.registry"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "get_integration_worktree"
    }
}

code_workspace_create = element "create_integration_worktree" "Function" "Creates an integration checkout, freshly fences a configured remote product base for Epics, admits exact physical history before preparation, then publishes registration and transcript ownership." {
    properties {
        "cascade.semanticId" "element.code.workspace.create"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "create_integration_worktree"
    }
}

code_workspace_checkout_refusal = element "CheckoutHistoryRefused" "Class" "Reports the exact refused checkout proof to Task dispatch before an execution attempt starts." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-refusal"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "CheckoutHistoryRefused"
    }
}

code_workspace_checkout_history = element "_prove_integration_checkout_history" "Function" "Validate an exact clean base once. Compare inherited terminal records for divergent checkouts or split tracking." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-history"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "_prove_integration_checkout_history"
    }
}

code_workspace_remote_base = element "_prove_remote_product_base" "Function" "Fetch a configured product remote and require the approved Epic base to equal its exact head; unavailable or moved targets refuse checkout admission." {
    properties {
        "cascade.semanticId" "element.code.workspace.remote-base"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "_prove_remote_product_base"
    }
}

code_watchdog_activate_epic = element "_activate_epic" "Function" "Rechecks human and capability admission, provisions or safely resumes the Epic checkout, and records exact concrete selection in its document owner." {
    properties {
        "cascade.semanticId" "element.code.watchdog.activate-epic"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "_activate_epic"
    }
}

code_epic_return_snapshot = element "load_snapshot" "Function" "Builds Epic return eligibility from member provenance and quiescence, batching Task execution views in one ledger read." {
    properties {
        "cascade.semanticId" "element.code.epic.return-snapshot"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/return_graph.py"
        "cascade.sourceSymbol" "load_snapshot"
    }
}

code_epic_prepare_checkout = element "prepare_epic_checkout" "Function" "Retain committed history and automated child plans. Keep manual backlog on trunk and preserve each completed Task’s parent plan in the Epic checkout." {
    properties {
        "cascade.semanticId" "element.code.epic.prepare-checkout"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/activation.py"
        "cascade.sourceSymbol" "prepare_epic_checkout"
    }
}

code_workspace_resume_epic = element "resume_unstarted_epic_worktree" "Function" "Proves canonical clean identity and ancestor-only work, fast-forwards, re-proves physical history, then refreshes registration without deleting a branch." {
    properties {
        "cascade.semanticId" "element.code.workspace.resume-epic"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "resume_unstarted_epic_worktree"
    }
}

dashboard_post_to_epic_activation = code_dashboard_post -> code_watchdog_activate_epic "Submits human activation and returns typed outcome" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-post-to-epic-activation"
    }
}

epic_activation_to_workspace_create = code_watchdog_activate_epic -> code_workspace_create "Cuts checkout from the reviewed revision" {
    properties {
        "cascade.semanticId" "relationship.code-epic-activation-to-workspace-create"
    }
}

epic_activation_to_workspace_resume = code_watchdog_activate_epic -> code_workspace_resume_epic "Resumes only when no activation evidence exists" {
    properties {
        "cascade.semanticId" "relationship.code-epic-activation-to-workspace-resume"
    }
}

workspace_create_to_epic_prepare = code_workspace_create -> code_epic_prepare_checkout "Prepares child-document scope before registry publication" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-create-to-epic-prepare"
    }
}

workspace_resume_to_epic_prepare = code_workspace_resume_epic -> code_epic_prepare_checkout "Removes inherited child copies after safe fast-forward" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-resume-to-epic-prepare"
    }
}

code_workspace_persist = element "terminal_doc_persisted_outside_worktree" "Function" "Check surviving terminal parent document." {
    properties {
        "cascade.semanticId" "element.code.workspace.persist"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "terminal_doc_persisted_outside_worktree"
    }
}

code_workspace_descendant_proof = element "prove_terminal_retirement" "Function" "Require a clean authorized checkout and integrated branch. A verified local Epic merge covers its accepted descendants." {
    properties {
        "cascade.semanticId" "element.code.workspace.descendant-proof"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "prove_terminal_retirement"
    }
}

code_workspace_retire = element "retire_integration_worktree" "Function" "Verify terminal history and transfer discussions before removing a clean checkout. Retain the branch until Epic cleanup." {
    properties {
        "cascade.semanticId" "element.code.workspace.retire"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "retire_integration_worktree"
    }
}

code_workspace_epic_branches = element "retire_epic_branches" "Function" "Follow completed Epic ownership on trunk. Release clean idle Task checkouts and move unused local branches to recoverable Git refs in one transaction." {
    properties {
        "cascade.semanticId" "element.code.workspace.epic-branches"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/epic_cleanup.py"
        "cascade.sourceSymbol" "retire_epic_branches"
    }
}

code_workspace_cleanup_registry = element "load_registry_readonly" "Function" "Read registered worktree paths and branches. A malformed registry defers branch cleanup." {
    properties {
        "cascade.semanticId" "element.code.workspace.cleanup-registry"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "load_registry_readonly"
    }
}

code_workspace_owner_lifecycle = element "_owner_lifecycle" "Function" "Checks completion in the registered owner checkout before authorizing integration." {
    properties {
        "cascade.semanticId" "element.code.workspace.owner-lifecycle"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "_owner_lifecycle"
    }
}

code_workspace_branch_update = element "_update_integration_branch" "Function" "Inspects the selected base and protects the active plan before committing an Epic sync." {
    properties {
        "cascade.semanticId" "element.code.workspace.branch-update"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "_update_integration_branch"
    }
}

code_workspace_epic_advance = element "_inspect_epic_advance" "Function" "Checks incoming lifecycle paths and reports product divergence or private candidate conflicts against observed heads." {
    properties {
        "cascade.semanticId" "element.code.workspace.epic-advance"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "_inspect_epic_advance"
    }
}

code_workspace_live_epic = element "_preserve_live_epic" "Function" "Keeps the original live Epic document when a generated trunk pointer would replace it." {
    properties {
        "cascade.semanticId" "element.code.workspace.live-epic"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "_preserve_live_epic"
    }
}

code_workspace_swe_session = element "swe_task_turn_context" "Function" "Fences session timing and observed tool counts against replacement attempts. Publishes observations on existing heartbeats and session exit." {
    properties {
        "cascade.semanticId" "element.code.workspace.swe-session"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/in_flight_turn_watchdog.py"
        "cascade.sourceSymbol" "swe_task_turn_context"
    }
}

code_workspace_preflight = element "preflight_lifecycle_merge_target" "Function" "Enforce active target and branch synchronization." {
    properties {
        "cascade.semanticId" "element.code.workspace.preflight"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "preflight_lifecycle_merge_target"
    }
}

code_workspace_lifecycle_merge = element "merge_exact_lifecycle_candidate" "Function" "Materialize and prove the exact source/target board, fence both refs, and commit only the matching result tree." {
    properties {
        "cascade.semanticId" "element.code.workspace.lifecycle-merge"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "merge_exact_lifecycle_candidate"
    }
}

code_boss_evidence = element "matches_validated_pair" "Function" "Compare both Git heads with the validated pair. Review and merge require a pending delivery. Recheck the materialized candidate under the lifecycle lock." {
    properties {
        "cascade.semanticId" "element.code.boss.evidence"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "matches_validated_pair"
    }
}

code_boss_retire = element "_retire_feature_worktree" "Function" "Calls the Workspace descendant proof and preserves refused Feature checkouts for recovery." {
    properties {
        "cascade.semanticId" "element.code.boss.retire"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/rollup.py"
        "cascade.sourceSymbol" "_retire_feature_worktree"
    }
}

code_boss_stacked_target = element "_stacked_target_matches" "Function" "Verify the open predecessor and its advertised head. Accept a dependent rebuilt on that head or a verified completion move." {
    properties {
        "cascade.semanticId" "element.code.boss.stacked-target"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_stacked_target_matches"
    }
}

code_boss_completion_delta = element "_completion_delta" "Function" "Checks the status-only completion move. Stacked publication also verifies dependent relocation and that later local notes stay outside the published source." {
    properties {
        "cascade.semanticId" "element.code.boss.completion-delta"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_completion_delta"
    }
}

code_boss_review = element "ensure_feature_review" "Function" "Refresh the original open review with exact candidate proof, source lease and atomic repair-generation receipt. Return the existing merged repair review for independent closeout." {
    properties {
        "cascade.semanticId" "element.code.boss.review"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "ensure_feature_review"
    }
}

code_boss_scoped_candidate = element "_scoped_repair_candidate_proof" "Function" "Inspect the candidate and board history. Bind an accepted mandatory-check Task to the review pair or obtain a local validation receipt for other repairs." {
    properties {
        "cascade.semanticId" "element.code.boss.scoped-candidate"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_scoped_repair_candidate_proof"
    }
}

code_boss_task_publication_recorded = element "_task_publication_recorded" "Function" "Bind the accepted Task and optional verifier to the original action, exact candidate fingerprint and leased push checkpoint." {
    properties {
        "cascade.semanticId" "element.code.boss.task-publication-recorded"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_task_publication_recorded"
    }
}

code_boss_publication_checkpoint_matches = element "_publication_checkpoint_matches" "Function" "Match checkpoint identity, source and target refs, original heads and the candidate commit before reusing a push." {
    properties {
        "cascade.semanticId" "element.code.boss.publication-checkpoint-matches"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_publication_checkpoint_matches"
    }
}

code_boss_child_repair_gate = element "_unverified_child_repair_blocker" "Function" "Checks child repairs before Epic publication and destructive checkout retirement." {
    properties {
        "cascade.semanticId" "element.code.boss.child-repair-gate"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_unverified_child_repair_blocker"
    }
}

code_boss_review_route = element "_require_repair_review_route" "Function" "Require fresh forge URL and source/target facts before a repair review is reused." {
    properties {
        "cascade.semanticId" "element.code.boss.review-route"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_require_repair_review_route"
    }
}

code_boss_exact_result = element "matching_exact_result_receipt" "Function" "Match the current review pair, repair generation and verifier evidence to a Task publication checkpoint or settled validation receipt." {
    properties {
        "cascade.semanticId" "element.code.boss.exact-result"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "matching_exact_result_receipt"
    }
}

code_boss_accepted_identity = element "_actual_accepted_merge_identity" "Function" "Require actual forge merge SHA, observed target head, URL, route and generation, and re-read external merge first-parent, tree and reachability separately from candidate proof." {
    properties {
        "cascade.semanticId" "element.code.boss.accepted-identity"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_actual_accepted_merge_identity"
    }
}

code_boss_accept_generation = element "_accept_current_review_generation" "Function" "Check the exact merge, current generation and required approvals. Distinguish lifecycle moves and registered sibling merges from unexplained edits." {
    properties {
        "cascade.semanticId" "element.code.boss.accept-generation"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_accept_current_review_generation"
    }
}

code_boss_open_review_identity = element "_require_open_review_repair_identity" "Function" "Bind publication to the admitted original review observation or its checkpointed repair action." {
    properties {
        "cascade.semanticId" "element.code.boss.open-review-repair-identity"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_require_open_review_repair_identity"
    }
}

code_boss_observe_review_state = element "_observe_review_state" "Function" "Records merged or closed disposition for the polled review and clears it on reopen. Compares review generation and route before writing." {
    properties {
        "cascade.semanticId" "element.code.boss.observe-review-state"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_observe_review_state"
    }
}

code_boss_apply_observations = element "_apply_review_observations" "Function" "Replay bounded observations in owner order under the lifecycle fence. Rejoin closed generations to their actual Epic integration before lifecycle writes." {
    properties {
        "cascade.semanticId" "element.code.boss.apply-observations"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_apply_review_observations"
    }
}

code_boss_closed_target = element "_closed_review_has_incomplete_target" "Function" "Inspect the registered Epic target's Feature lifecycle path before closed-review finalization; canonical lifecycle evidence governs replay when active and completed paths coexist." {
    properties {
        "cascade.semanticId" "element.code.boss.closed-target"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_closed_review_has_incomplete_target"
    }
}

code_boss_reconcile = element "reconcile_feature_review_completions" "Function" "Reconcile accepted Feature merges and verify repairs independently. Retire duplicate active sibling plans only when removal restores the validated tree. Retain completed direct deliveries across checkout retirement and policy changes while checking the accepted merge, verified repair and Epic tip. Epic closeout owns Epic reviews." {
    properties {
        "cascade.semanticId" "element.code.boss.reconcile"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "reconcile_feature_review_completions"
    }
}

code_boss_completion_sweep = element "reconcile_completion" "Function" "Reconciles scheduled and selected reviews, releasing dependent dispatch from Feature receipts. Replays a missing EpicCompleted event from a verified receipt after restart and skips previously delivered events." {
    properties {
        "cascade.semanticId" "element.code.boss.completion-sweep"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/completion_reconcile.py"
        "cascade.sourceSymbol" "reconcile_completion"
    }
}

code_boss_task_handoff = element "deliver_task_handoff" "Function" "Deliver TaskMerged once under the lifecycle lock. Clear the pending identity after checking or appending the receipt." {
    properties {
        "cascade.semanticId" "element.code.boss.task-handoff"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/merge.py"
        "cascade.sourceSymbol" "deliver_task_handoff"
    }
}

code_boss_release = element "stacked_release_current" "Function" "Recheck the accepted generation, original merge, predecessor and Epic integration before emitting Feature completion." {
    properties {
        "cascade.semanticId" "element.code.boss.release"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "stacked_release_current"
    }
}

code_boss_emit_completion = element "_emit_feature_completed" "Function" "Serializes the Epic feed check and completion event against review registry changes." {
    properties {
        "cascade.semanticId" "element.code.boss.emit-completion"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/rollup.py"
        "cascade.sourceSymbol" "_emit_feature_completed"
    }
}

code_boss_stacked_acceptance = element "_reconcile_stacked_acceptance" "Function" "Recover a deleted predecessor tip from its forge receipt. Hold the child until parent acceptance and Epic integration are proven." {
    properties {
        "cascade.semanticId" "element.code.boss.stacked-acceptance"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_reconcile_stacked_acceptance"
    }
}

code_boss_registered_stack_advance = element "_registered_stack_advance" "Function" "Match a registered sibling merge to the original parent and published sibling commits in order. Require the entire sibling tree to survive unchanged." {
    properties {
        "cascade.semanticId" "element.code.boss.registered-stack-advance"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_registered_stack_advance"
    }
}

code_boss_finalize_merged_review = element "_finalize_merged_review_record" "Function" "Synchronize the accepted target and check repair evidence. Require the completed Feature card on the Epic before rollup." {
    properties {
        "cascade.semanticId" "element.code.boss.finalize-merged-review"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_finalize_merged_review_record"
    }
}

code_boss_stack_completion_matches = element "_stack_completion_matches" "Function" "Compare the active Epic card with the published card and verify the exact local completion move before copying it to the Epic." {
    properties {
        "cascade.semanticId" "element.code.boss.stack-completion-matches"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_stack_completion_matches"
    }
}

code_boss_merged_route = element "_merged_review_record" "Function" "Compares the original review identity and current forge target before admitting a native move to the owning Epic route." {
    properties {
        "cascade.semanticId" "element.code.boss.merged-route"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_merged_review_record"
    }
}

code_boss_lock = element "task_lifecycle_lock" "Function" "Tracking-root cross-process lifecycle lock." {
    properties {
        "cascade.semanticId" "element.code.boss.lock"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/task/lifecycle_lock.py"
        "cascade.sourceSymbol" "task_lifecycle_lock"
    }
}

code_boss_obligation = element "current_feature_obligation" "Function" "Consumes the current admission-bound receipt and fences completion and retirement on exact accepted target evidence." {
    properties {
        "cascade.semanticId" "element.code.boss.current-obligation"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/rollup.py"
        "cascade.sourceSymbol" "current_feature_obligation"
    }
}

code_boss_review_generation = element "feature_review_generation" "Function" "Read one immutable Feature review generation while compatibility fields project the current one." {
    properties {
        "cascade.semanticId" "element.code.boss.review-generation"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "feature_review_generation"
    }
}

code_boss_delivery_view = element "feature_delivery_view" "Function" "Derive publication, target integration and independent verification prerequisites for the effective generation. Retain verified Epic integration after queue pruning." {
    properties {
        "cascade.semanticId" "element.code.boss.feature-delivery-view"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "feature_delivery_view"
    }
}

code_boss_delivery_execution_predicate = element "feature_delivery_satisfies_integration" "Function" "Accept only verified intended-target delivery or an explicit supported terminal disposition for integration-required execution." {
    properties {
        "cascade.semanticId" "element.code.boss.feature-delivery-execution-predicate"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "feature_delivery_satisfies_integration"
    }
}

code_boss_candidate_view = element "compute_boss_view" "Function" "Use the supplied board for ordering and dependency checks. Scope a drain to one Feature while counting capacity across the workspace." {
    properties {
        "cascade.semanticId" "element.code.boss.candidate-view"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/view.py"
        "cascade.sourceSymbol" "compute_boss_view"
    }
}

code_boss_feature_handoff = element "_delivery_recovery_planning_pending" "Function" "Checks unread Task merges, the checkpoint and live ownership before closing an automated Feature." {
    properties {
        "cascade.semanticId" "element.code.boss.feature-handoff"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/rollup.py"
        "cascade.sourceSymbol" "_delivery_recovery_planning_pending"
    }
}

code_watchdog_authority = element "_authorized" "Function" "Bind the dispatch event to the active path introduction, including the verified original history after publication normalization." {
    properties {
        "cascade.semanticId" "element.code.watchdog.authority"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/loop.py"
        "cascade.sourceSymbol" "_authorized"
    }
}

code_watchdog_revert = element "_try_revert" "Function" "Pass the inspected path with the work ID. Leave a different owner or a plan that has moved untouched." {
    properties {
        "cascade.semanticId" "element.code.watchdog.revert"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/loop.py"
        "cascade.sourceSymbol" "_try_revert"
    }
}

code_watchdog_prune = element "prune_completed_work_queues" "Function" "Keep dispatch and completion events for registered Epic and Feature checkouts through local closeout and review recording. Reclaim terminal queues after retirement and pending review or recovery." {
    properties {
        "cascade.semanticId" "element.code.watchdog.prune"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/events.py"
        "cascade.sourceSymbol" "prune_completed_work_queues"
    }
}

code_watchdog_recover = element "dispatch_audit_recovery" "Function" "Bound observation admission and execution." {
    properties {
        "cascade.semanticId" "element.code.watchdog.recover"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/audit_recovery.py"
        "cascade.sourceSymbol" "dispatch_audit_recovery"
    }
}

code_watchdog_capability = element "CapabilityRegistry" "Class" "Resolve supported operation and accountable owner." {
    properties {
        "cascade.semanticId" "element.code.watchdog.capability"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/capabilities.py"
        "cascade.sourceSymbol" "CapabilityRegistry"
    }
}

code_watchdog_reservation = element "reserve_after_recheck" "Function" "Reserve a freshly rechecked incident generation." {
    properties {
        "cascade.semanticId" "element.code.watchdog.reservation"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/reservations.py"
        "cascade.sourceSymbol" "reserve_after_recheck"
    }
}

code_watchdog_budget_reserve = element "reserve_budgeted_operation" "Function" "Use the accepted Watchdog claim to request a distinct Task-owned bounded operation permit." {
    properties {
        "cascade.semanticId" "element.code.watchdog.budget-reserve"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/reservations.py"
        "cascade.sourceSymbol" "reserve_budgeted_operation"
    }
}

code_watchdog_budget_settle = element "settle_budgeted_operation" "Function" "Settle the distinct Task-owned operation receipt without creating a Watchdog budget." {
    properties {
        "cascade.semanticId" "element.code.watchdog.budget-settle"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/reservations.py"
        "cascade.sourceSymbol" "settle_budgeted_operation"
    }
}

code_watchdog_claim = element "accept_claim" "Function" "Accept exact durable execution claim." {
    properties {
        "cascade.semanticId" "element.code.watchdog.claim"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/reservations.py"
        "cascade.sourceSymbol" "accept_claim"
    }
}

code_watchdog_result = element "record_result" "Function" "Record attempt result without asserting health." {
    properties {
        "cascade.semanticId" "element.code.watchdog.result"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/reservations.py"
        "cascade.sourceSymbol" "record_result"
    }
}

code_watchdog_contract = element "_incident_contract" "Function" "Bind an observed mismatch to the exact Feature owner, capability, and durable mismatch generation." {
    properties {
        "cascade.semanticId" "element.code.watchdog.incident-contract"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/audit_recovery.py"
        "cascade.sourceSymbol" "_incident_contract"
    }
}

code_watchdog_budget_bind = element "_bind_original_incident" "Function" "Anchor parent-lifecycle owner work to the queued action's original Task-owned incident allowance." {
    properties {
        "cascade.semanticId" "element.code.watchdog.budget-bind"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/audit_recovery.py"
        "cascade.sourceSymbol" "_bind_original_incident"
    }
}

code_watchdog_incident_record = element "incident_record" "Function" "Keep original incident identity separate from changing material generation evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.incident-record"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incidents.py"
        "cascade.sourceSymbol" "incident_record"
    }
}

code_watchdog_stage_receipt = element "recovery_stage_receipt" "Function" "Create immutable actor, capability, permitted-input, authority and result evidence for one recovery stage." {
    properties {
        "cascade.semanticId" "element.code.watchdog.stage-receipt"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incidents.py"
        "cascade.sourceSymbol" "recovery_stage_receipt"
    }
}

code_watchdog_transition_receipt = element "transition_receipt_v1" "Function" "Bind source, generation, work, attempt, claim and monotonic transition sequence into a deterministic safe receipt." {
    properties {
        "cascade.semanticId" "element.code.watchdog.transition-receipt"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incidents.py"
        "cascade.sourceSymbol" "transition_receipt_v1"
    }
}

code_watchdog_transition_notify = element "_notify_incident_transition" "Function" "Notify the progress publisher with an already committed incident receipt while preserving repair outcome on failure." {
    properties {
        "cascade.semanticId" "element.code.watchdog.transition-notify"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/reservations.py"
        "cascade.sourceSymbol" "_notify_incident_transition"
    }
}

code_watchdog_executor = element "_execute_reservation" "Function" "Invoke the owner adapter only after exact claim acceptance and persist its structured result." {
    properties {
        "cascade.semanticId" "element.code.watchdog.reservation-executor"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/audit_recovery.py"
        "cascade.sourceSymbol" "_execute_reservation"
    }
}

code_watchdog_postcheck = element "reconcile_parent_lifecycle_incident" "Function" "Re-read canonical Task, Feature, repair, review, owner, delivery, lease, retirement and live reviewed-runtime facts for one exact generation." {
    properties {
        "cascade.semanticId" "element.code.watchdog.postcheck"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incident_postcheck.py"
        "cascade.sourceSymbol" "reconcile_parent_lifecycle_incident"
    }
}

code_watchdog_repair_postcheck = element "reconcile_open_review_repair" "Function" "Verify the corrected PR source checks and accepted merge, then prove that the local Epic contains the observed remote target and that target contains the merge. Recheck owner and receipt identity before closeout." {
    properties {
        "cascade.semanticId" "element.code.watchdog.repair-postcheck"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incident_postcheck.py"
        "cascade.sourceSymbol" "reconcile_open_review_repair"
    }
}

code_watchdog_original_acceptance = element "_recheck_original_review_acceptance" "Function" "Recheck original merge identity, CI, target ancestry, approval and holds after external progress." {
    properties {
        "cascade.semanticId" "element.code.watchdog.original-acceptance"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incident_postcheck.py"
        "cascade.sourceSymbol" "_recheck_original_review_acceptance"
    }
}

code_watchdog_required_checks = element "_required_checks" "Function" "Require current-target policy and a source-bound, generation-bearing green result for every required check." {
    properties {
        "cascade.semanticId" "element.code.watchdog.required-checks"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incident_postcheck.py"
        "cascade.sourceSymbol" "_required_checks"
    }
}

code_watchdog_verify = element "verify_incident_postcheck" "Function" "Atomically convert one exact deferred incident to verified history while preserving prior attempts." {
    properties {
        "cascade.semanticId" "element.code.watchdog.verify"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/reservations.py"
        "cascade.sourceSymbol" "verify_incident_postcheck"
    }
}

code_watchdog_incident_projection = element "_incident_projection" "Function" "Serialize bounded typed parent-lifecycle evidence into immutable audit pages." {
    properties {
        "cascade.semanticId" "element.code.watchdog.incident-projection"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/audit_projection.py"
        "cascade.sourceSymbol" "_incident_projection"
    }
}

code_feature_mint = element "mint_task" "Function" "Create a backlog Task under the lifecycle lock. Reuse an admitted repair reservation on replay." {
    properties {
        "cascade.semanticId" "element.code.feature.mint"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/mint.py"
        "cascade.sourceSymbol" "mint_task"
    }
}

code_feature_recover = element "recover_task" "Function" "Recover the existing direct child delivery; defer to the Feature owner when its own checkout is dirty." {
    properties {
        "cascade.semanticId" "element.code.feature.recover"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/recovery.py"
        "cascade.sourceSymbol" "recover_task"
    }
}

code_feature_retry = element "retry_task" "Function" "Carries the blocked attempt into canonical dispatch for locked identity and dependency checks." {
    properties {
        "cascade.semanticId" "element.code.feature.retry"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/recovery.py"
        "cascade.sourceSymbol" "retry_task"
    }
}

code_feature_mismatch_result = element "ParentLifecycleMismatchRecovery" "TypedDict" "Separates selected owner and operation, request, acknowledgement, execution, refusal, and verified postcheck evidence." {
    properties {
        "cascade.semanticId" "element.code.feature.parent-lifecycle-mismatch-recovery"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/recovery.py"
        "cascade.sourceSymbol" "ParentLifecycleMismatchRecovery"
    }
}

code_feature_repair = element "feature_repair" "Function" "Persist, recheck and authorize one exact late-repair generation; distinguish remote review SHAs from pinned clean local descendants and fence superseded waits." {
    properties {
        "cascade.semanticId" "element.code.feature.repair"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "feature_repair"
    }
}

code_feature_open_review_repair = element "admit_open_review_repair" "Function" "Admit the classified repair lane against the existing review and persist the original request and acceptance obligations." {
    properties {
        "cascade.semanticId" "element.code.feature.open-review-repair"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "admit_open_review_repair"
    }
}

code_feature_inspect_open_review_repair = element "inspect_open_review_repair" "Function" "Read the canonical live-owner action and refuse a replay whose complete request digest changed under the same request identity." {
    properties {
        "cascade.semanticId" "element.code.feature.inspect-open-review-repair"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "inspect_open_review_repair"
    }
}

code_feature_retire_obsolete = element "retire_obsolete_review_request" "Function" "Bind a proven native retarget to an original passive parent request. Delegate the absence proof to the generation owner." {
    properties {
        "cascade.semanticId" "element.code.feature.retire-obsolete"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "retire_obsolete_review_request"
    }
}

code_feature_unexecuted_disposition = element "supersede_unexecuted_feature_repair" "Function" "Fence owner, request, review generation and absence of authority or execution before appending a terminal unexecuted disposition without granting acceptance." {
    properties {
        "cascade.semanticId" "element.code.feature.unexecuted-disposition"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "supersede_unexecuted_feature_repair"
    }
}

code_feature_guarded_mint = element "_mint_task" "Function" "Store the team's Markdown alongside generated links and skills. Reserve a verifier only for an eligible repair." {
    properties {
        "cascade.semanticId" "element.code.feature.guarded-mint"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/mint.py"
        "cascade.sourceSymbol" "_mint_task"
    }
}

code_feature_reserve = element "reserve_repair_child" "Function" "Persist the selected implementation or verifier identity and both digests before child and parent writes. A changed replay refuses." {
    properties {
        "cascade.semanticId" "element.code.feature.reserve-repair-child"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "reserve_repair_child"
    }
}

code_epic_recover = element "recover_feature" "Function" "Expose immediate child supervision." {
    properties {
        "cascade.semanticId" "element.code.epic.recover"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/recovery.py"
        "cascade.sourceSymbol" "recover_feature"
    }
}

code_epic_supervise = element "supervise_child" "Function" "Inspect incidents, reconcile completed Feature original review health and wake the accountable team." {
    properties {
        "cascade.semanticId" "element.code.epic.supervise"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/team_supervision.py"
        "cascade.sourceSymbol" "supervise_child"
    }
}

code_epic_message_team = element "message_team" "Function" "Check the direct family relationship and recipient before queuing a message." {
    properties {
        "cascade.semanticId" "element.code.epic.message-team"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/team_supervision.py"
        "cascade.sourceSymbol" "message_team"
    }
}

code_epic_require_feature_recipient = element "_require_feature_recipient" "Function" "Direct the Epic to fix integration failures when the completed Feature can no longer receive work." {
    properties {
        "cascade.semanticId" "element.code.epic.require-feature-recipient"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/team_supervision.py"
        "cascade.sourceSymbol" "_require_feature_recipient"
    }
}

code_epic_review_repair_request = element "request_feature_review_repair" "Function" "Authorize one direct-parent or authenticated-human request, admit its exact Feature repair action, and acknowledge wakeup separately from execution." {
    properties {
        "cascade.semanticId" "element.code.epic.review-repair-request"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/team_supervision.py"
        "cascade.sourceSymbol" "request_feature_review_repair"
    }
}

code_epic_unexecuted_disposition = element "dispose_unexecuted_feature_review_repair" "Function" "Bind the invoking Epic and repository at tool dispatch, or verify authenticated human authority, before requesting a Feature-owned never-executed disposition." {
    properties {
        "cascade.semanticId" "element.code.epic.unexecuted-disposition"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/team_supervision.py"
        "cascade.sourceSymbol" "dispose_unexecuted_feature_review_repair"
    }
}

http_review_repair_to_adapter = code_http_review_repair -> code_epic_review_repair_request "Delegates the exact scoped request and returns typed admission state" {
    properties {
        "cascade.semanticId" "relationship.code-http-review-repair-to-adapter"
    }
}

code_epic_mismatch_route = element "_recover_feature_lifecycle_mismatch" "Function" "Verify direct Task ownership and route the exact mismatch generation to Feature recovery." {
    properties {
        "cascade.semanticId" "element.code.epic.parent-lifecycle-mismatch-route"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/team_supervision.py"
        "cascade.sourceSymbol" "_recover_feature_lifecycle_mismatch"
    }
}

code_task_actions = element "resume_action" "Function" "Claim and resume durable attempts." {
    properties {
        "cascade.semanticId" "element.code.task.actions"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "resume_action"
    }
}

code_task_delivery_queue = element "queue_task_merge" "Function" "Persist the validated delivery action, bind its original incident budget, then advertise scheduling." {
    properties {
        "cascade.semanticId" "element.code.task.delivery-queue"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "queue_task_merge"
    }
}

code_task_budget_bind = element "bind_incident_budget" "Function" "Anchor canonical actions and material generations to one original incident policy." {
    properties {
        "cascade.semanticId" "element.code.task.incident-budget-bind"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/incident_budget.py"
        "cascade.sourceSymbol" "bind_incident_budget"
    }
}

code_task_budget_read = element "read_incident_budget" "Function" "Project one restart-safe cumulative budget without spending allowance." {
    properties {
        "cascade.semanticId" "element.code.task.incident-budget-read"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/incident_budget.py"
        "cascade.sourceSymbol" "read_incident_budget"
    }
}

code_task_budget_extend = element "extend_incident_budget" "Function" "Append an independently authenticated finite extension within trusted maxima." {
    properties {
        "cascade.semanticId" "element.code.task.incident-budget-extend"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/incident_budget.py"
        "cascade.sourceSymbol" "extend_incident_budget"
    }
}

code_task_budget_exhaust = element "record_incident_budget_exhaustion" "Function" "Persist one stable escalation for exhausted cumulative allowance." {
    properties {
        "cascade.semanticId" "element.code.task.incident-budget-exhaust"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/incident_budget.py"
        "cascade.sourceSymbol" "record_incident_budget_exhaustion"
    }
}

code_task_budget_reserve = element "reserve_incident_operation" "Function" "Atomically verify lineage, exact review material receipt identity, policy, backoff, elapsed deadline, live claim and cumulative remaining allowance." {
    properties {
        "cascade.semanticId" "element.code.task.incident-budget-reserve"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/incident_budget.py"
        "cascade.sourceSymbol" "reserve_incident_operation"
    }
}

code_task_budget_settle = element "settle_incident_operation" "Function" "Charges measured provider runtime independently of missing tokens and keeps at least the reservation for interrupted or unknown work." {
    properties {
        "cascade.semanticId" "element.code.task.incident-budget-settle"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/incident_budget.py"
        "cascade.sourceSymbol" "settle_incident_operation"
    }
}

code_task_mismatch = element "ParentLifecycleMismatch" "TypedDict" "Binds one completed-parent refusal to its canonical Feature repair generation." {
    properties {
        "cascade.semanticId" "element.code.task.parent-lifecycle-mismatch"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "ParentLifecycleMismatch"
    }
}

code_task_upstream_review_fence = element "record_upstream_review_observation" "Function" "Record the upstream review route and evidence for diagnostics without suspending child delivery." {
    properties {
        "cascade.semanticId" "element.code.task.upstream-review-fence"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "record_upstream_review_observation"
    }
}

code_task_upstream_dependency = element "_dependent_feature_for_task" "Function" "Prove the queued Task's direct Feature owner declares the observed upstream Feature as a dependency under the same Epic." {
    properties {
        "cascade.semanticId" "element.code.task.upstream-review-dependency"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "_dependent_feature_for_task"
    }
}

code_task_revalidation = element "_request_delivery_revalidation" "Function" "Synchronize moved heads and queue one exact-pair validation with any integrated correction instructions. Repair interrupted queue writes on replay." {
    properties {
        "cascade.semanticId" "element.code.task.delivery-revalidation"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "_request_delivery_revalidation"
    }
}

code_task_leases = element "execution_lease_is_live" "Function" "Reject reuse while execution owner is live." {
    properties {
        "cascade.semanticId" "element.code.task.leases"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "execution_lease_is_live"
    }
}

code_task_execution_view = element "execution_view" "Function" "Projects execution history, tool counts and heartbeat health. Separates blocked repair launches from genuine reviews, including legacy records." {
    properties {
        "cascade.semanticId" "element.code.task.execution-view"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "execution_view"
    }
}

code_task_journey_observation_setting = element "journey_observations_enabled" "Function" "Reads the process-scoped enabled/disabled measurement setting that gates additive journey timing without changing lifecycle, authorization, delivery, or attempt identity." {
    properties {
        "cascade.semanticId" "element.code.task.journey-observation-setting"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "journey_observations_enabled"
    }
}

code_task_stage_observation = element "record_stage_observation" "Function" "Appends a redacted, bounded timing observation only while the immutable Task attempt identity still owns the completion." {
    properties {
        "cascade.semanticId" "element.code.task.stage-observation"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "record_stage_observation"
    }
}

code_task_dispatch_observation = element "record_dispatch_observation" "Function" "Retains the bounded eligibility or refusal interval before an admitted dispatch is promoted into an immutable Task attempt." {
    properties {
        "cascade.semanticId" "element.code.task.dispatch-observation"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "record_dispatch_observation"
    }
}

code_task_tool_observations = element "record_tool_observations" "Function" "Appends measured tool execution and wrapper-persistence intervals in one attempt-fenced ledger write." {
    properties {
        "cascade.semanticId" "element.code.task.tool-observations"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "record_tool_observations"
    }
}

code_task_render_receipt = element "_task_render_receipt" "Function" "Correlates one bounded C4 scheduler receipt with the current Task attempt and labels creation-to-terminal time as estimated scheduler turnaround." {
    properties {
        "cascade.semanticId" "element.code.task.render-receipt"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "_task_render_receipt"
    }
}

code_task_reconcile_render = element "_reconcile_render_observation" "Function" "Replaces one operation-keyed pending render observation in place after completion or restart without duplicating aggregate counts." {
    properties {
        "cascade.semanticId" "element.code.task.reconcile-render-observation"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "_reconcile_render_observation"
    }
}

code_task_reconcile_render_completion = element "reconcile_render_completion" "Function" "Attempt-fences scheduler completion and restart notifications by recorded operation fingerprint and updates bounded render detail and summary in place." {
    properties {
        "cascade.semanticId" "element.code.task.reconcile-render-completion"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "reconcile_render_completion"
    }
}

code_review_scheduler_to_task_render_completion = code_review_scheduler -> code_task_reconcile_render_completion "Reconciles durable terminal render receipts" {
    properties {
        "cascade.semanticId" "relationship.code-review-scheduler-to-task-render-completion"
    }
}

code_task_deliverable_history = element "_deliverable_commits" "Function" "Inspects Task history in one Git walk with NUL-delimited path names." {
    properties {
        "cascade.semanticId" "element.code.task.deliverable-history"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/git_tools.py"
        "cascade.sourceSymbol" "_deliverable_commits"
    }
}

code_task_validation = element "swe_run_tests" "Function" "Selects affected tests by default, runs or joins supervised validation and returns an exact durable pass only while the clean Task head and Feature base remain current." {
    properties {
        "cascade.semanticId" "element.code.task.validation"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/git_tools.py"
        "cascade.sourceSymbol" "swe_run_tests"
    }
}

code_task_validation_identity = element "_validation_identity" "Function" "Builds the versioned JSON-safe identity from Task and Git heads, argv and explicit scope, effective policy, launcher and interpreter bytes, the bounded standard-library and pytest dependency boundary, manifests and the full environment digest; incomplete, broad or oversized environments fail closed." {
    properties {
        "cascade.semanticId" "element.code.task.validation-identity"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/git_tools.py"
        "cascade.sourceSymbol" "_validation_identity"
    }
}

code_task_validation_runtime = element "_install_observer" "Function" "Installs the source-pinned audit observer through sitecustomize before pytest configuration, proves imported, executed and readable filesystem inputs without suffix assumptions, and makes process creation, fork, spawn or exec ineligible because descendant behavior is outside that observed boundary." {
    properties {
        "cascade.semanticId" "element.code.task.validation-runtime"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/validation_runtime.py"
        "cascade.sourceSymbol" "_install_observer"
    }
}

code_task_validation_admission = element "admit_validation_operation" "Function" "Atomically reuses a complete exact pass, joins a live exact operation, or records an orphan and reserves a bounded fresh attempt in the Task execution ledger." {
    properties {
        "cascade.semanticId" "element.code.task.validation-admission"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "admit_validation_operation"
    }
}

code_task_validation_settlement = element "settle_validation_operation" "Function" "Atomically settles the owned operation while preventing failed, timed-out, interrupted, partial or late results from becoming reusable passes." {
    properties {
        "cascade.semanticId" "element.code.task.validation-settlement"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/execution.py"
        "cascade.sourceSymbol" "settle_validation_operation"
    }
}

code_workspace_resolve_to_registry = code_workspace_resolve -> code_workspace_registry "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-resolve-to-registry"
    }
}

code_workspace_resolve_to_board = code_workspace_resolve -> code_workspace_board "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-resolve-to-board"
    }
}

code_workspace_mutation_owner_to_registry = code_workspace_mutation_owner -> code_workspace_registry "Validates exact identity and branch" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-mutation-owner-to-registry"
    }
}

code_workspace_doc_owner_to_mutation_owner = code_workspace_doc_owner -> code_workspace_mutation_owner "Delegates mutation authority" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-doc-owner-to-mutation-owner"
    }
}

code_workspace_board_to_select = code_workspace_board -> code_workspace_select "Selects the current Feature plan for readiness and active scans" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-board-to-select"
    }
}

code_workspace_retire_to_registry = code_workspace_retire -> code_workspace_registry "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retire-to-registry"
    }
}

code_workspace_retire_to_descendant_proof = code_workspace_retire -> code_workspace_descendant_proof "Requires before removal" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retire-to-descendant-proof"
    }
}

code_workspace_persist_to_descendant_proof = code_workspace_persist -> code_workspace_descendant_proof "Delegates compatibility check" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-persist-to-descendant-proof"
    }
}

code_workspace_persist_to_registry = code_workspace_persist -> code_workspace_registry "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-persist-to-registry"
    }
}

code_workspace_preflight_to_registry = code_workspace_preflight -> code_workspace_registry "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-preflight-to-registry"
    }
}

code_boss_merge_to_evidence = code_boss_merge -> code_boss_evidence "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-boss-merge-to-evidence"
    }
}

code_boss_merge_to_lock = code_boss_merge -> code_boss_lock "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-boss-merge-to-lock"
    }
}

code_boss_rollup_to_lock = code_boss_feature -> code_boss_lock "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-boss-rollup-to-lock"
    }
}

code_boss_rollup_to_review = code_boss_feature -> code_boss_review "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-boss-rollup-to-review"
    }
}

code_boss_review_to_route = code_boss_review -> code_boss_review_route "Checks fresh forge route" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-to-review-route"
    }
}

code_boss_completion_sweep_reviews = code_boss_completion_sweep -> code_boss_reconcile "Reconciles persisted Feature reviews before retrying lifecycle completion" {
    properties {
        "cascade.semanticId" "relationship.code-boss-completion-sweep-reviews"
    }
}

code_boss_reconcile_stacked = code_boss_reconcile -> code_boss_stacked_acceptance "Reconciles acceptance into a predecessor Feature" {
    properties {
        "cascade.semanticId" "relationship.code-boss-reconcile-stacked"
    }
}

boss_accept_registered_stack = code_boss_accept_generation -> code_boss_registered_stack_advance "Check the sibling merge when operator delivery is allowed" {
    properties {
        "cascade.semanticId" "relationship.boss-accept-registered-stack"
    }
}

watchdog_check_registered_stack = code_watchdog_original_acceptance -> code_boss_registered_stack_advance "Recheck the same sibling merge during independent verification" {
    properties {
        "cascade.semanticId" "relationship.watchdog-check-registered-stack"
    }
}

boss_stack_to_finalization = code_boss_stacked_acceptance -> code_boss_finalize_merged_review "Finalize on the owning Epic after integration" {
    properties {
        "cascade.semanticId" "relationship.boss-stack-to-finalization"
    }
}

boss_finalize_to_card = code_boss_finalize_merged_review -> code_boss_stack_completion_matches "Check an active stacked card before completing it" {
    properties {
        "cascade.semanticId" "relationship.boss-finalize-to-card"
    }
}

boss_card_to_completion_delta = code_boss_stack_completion_matches -> code_boss_completion_delta "Require a status and path change only" {
    properties {
        "cascade.semanticId" "relationship.boss-card-to-completion-delta"
    }
}

boss_finalize_to_rollup = code_boss_finalize_merged_review -> code_boss_feature "Pass the accepted generation and completed card to rollup" {
    properties {
        "cascade.semanticId" "relationship.boss-finalize-to-rollup"
    }
}

code_boss_stacked_accept_generation = code_boss_stacked_acceptance -> code_boss_accept_generation "Requires exact review generation and accepted merge identity" {
    properties {
        "cascade.semanticId" "relationship.code-boss-stacked-accept-generation"
    }
}

code_boss_reconcile_to_exact_result = code_boss_reconcile -> code_boss_exact_result "Match the publication evidence for this generation" {
    properties {
        "cascade.semanticId" "relationship.code-boss-reconcile-to-exact-result"
    }
}

code_boss_reconcile_to_accepted_identity = code_boss_reconcile -> code_boss_accepted_identity "Separates actual forge acceptance from prospective proof" {
    properties {
        "cascade.semanticId" "relationship.code-boss-reconcile-to-accepted-identity"
    }
}

boss_reconcile_to_observed_state = code_boss_reconcile -> code_boss_observe_review_state "Persists the observed review disposition before testing exact acceptance" {
    properties {
        "cascade.semanticId" "relationship.code-boss-reconcile-to-observed-state"
    }
}

code_boss_reconcile_to_accept_generation = code_boss_reconcile -> code_boss_accept_generation "Matches the accepted Feature merge and candidate, then verifies repair and intended target integration" {
    properties {
        "cascade.semanticId" "relationship.code-boss-reconcile-to-accept-generation"
    }
}

code_boss_accept_generation_to_exact_result = code_boss_accept_generation -> code_boss_exact_result "Matches the prospective candidate receipt with the accepted Feature source" {
    properties {
        "cascade.semanticId" "relationship.code-boss-accept-generation-to-exact-result"
    }
}

code_boss_accept_generation_to_identity = code_boss_accept_generation -> code_boss_accepted_identity "Binds accepted merge and observed target identity" {
    properties {
        "cascade.semanticId" "relationship.code-boss-accept-generation-to-accepted-identity"
    }
}

code_boss_review_to_scoped_candidate = code_boss_review -> code_boss_scoped_candidate "Bind the exact candidate before a leased push" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-to-scoped-candidate"
    }
}

boss_review_to_checkpoint = code_boss_review -> code_boss_publication_checkpoint_matches "Recover a push when the forge already has the candidate" {
    properties {
        "cascade.semanticId" "relationship.boss-review-to-checkpoint"
    }
}

boss_result_to_task_publication = code_boss_exact_result -> code_boss_task_publication_recorded "Match an accepted mandatory-check repair" {
    properties {
        "cascade.semanticId" "relationship.boss-result-to-task-publication"
    }
}

boss_task_to_publication_checkpoint = code_boss_task_publication_recorded -> code_boss_publication_checkpoint_matches "Verify the original leased push" {
    properties {
        "cascade.semanticId" "relationship.boss-task-to-publication-checkpoint"
    }
}


code_boss_epic_to_child_repair_gate = code_boss_finish_epic -> code_boss_child_repair_gate "Check repairs before publication or local promotion" {
    properties {
        "cascade.semanticId" "relationship.code-boss-epic-to-child-repair-gate"
    }
}

code_workspace_retire_to_child_repair_gate = code_workspace_descendant_proof -> code_boss_child_repair_gate "Check outstanding child repairs for locally closed Epics without a registered merge" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retire-to-child-repair-gate"
    }
}

code_boss_review_to_open_identity = code_boss_review -> code_boss_open_review_identity "Joins the admitted original review" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-to-open-review-identity"
    }
}

code_boss_queue_to_task_revalidation = code_boss_queue -> code_task_revalidation "Queues replacement final validation when either head moves" {
    properties {
        "cascade.semanticId" "relationship.code-boss-queue-to-task-revalidation"
    }
}

code_boss_rollup_to_retire = code_boss_feature -> code_boss_retire "Requests closeout cleanup" {
    properties {
        "cascade.semanticId" "relationship.code-boss-rollup-to-retire"
    }
}

code_boss_release_gate = code_boss_emit_completion -> code_boss_release "Checks the locked receipt before append" {
    properties {
        "cascade.semanticId" "relationship.code-boss-release-gate"
    }
}

code_boss_emit_completion_gate = code_boss_feature -> code_boss_emit_completion "Publishes once for canonical completion" {
    properties {
        "cascade.semanticId" "relationship.code-boss-emit-completion-gate"
    }
}

code_boss_rollup_to_obligation = code_boss_feature -> code_boss_obligation "Checks current generation" {
    properties {
        "cascade.semanticId" "relationship.code-boss-rollup-to-current-obligation"
    }
}

code_boss_obligation_to_delivery_view = code_boss_obligation -> code_boss_delivery_view "Consumes current delivery and intended-target evidence" {
    properties {
        "cascade.semanticId" "relationship.code-boss-obligation-to-feature-delivery-view"
    }
}

code_boss_delivery_predicate_to_view = code_boss_delivery_execution_predicate -> code_boss_delivery_view "Classifies the current delivery projection" {
    properties {
        "cascade.semanticId" "relationship.code-boss-delivery-predicate-to-view"
    }
}

code_watchdog_dispatch_to_dependency_delivery_gate = code_watchdog_dispatch -> code_watchdog_dependency_delivery_gate "Rechecks integration-required Feature dependencies" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-dispatch-to-dependency-delivery-gate"
    }
}

code_watchdog_dependency_gate_to_delivery_predicate = code_watchdog_dependency_delivery_gate -> code_boss_delivery_execution_predicate "Uses the shared current delivery predicate" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-dependency-gate-to-delivery-predicate"
    }
}

code_watchdog_feature_gate_to_delivery_predicate = code_watchdog_feature_dispatch_gate -> code_boss_delivery_execution_predicate "Uses the shared predicate outside the explicit stacked exception" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-feature-gate-to-delivery-predicate"
    }
}

code_boss_reconcile_to_rollup = code_boss_reconcile -> code_boss_feature "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-boss-reconcile-to-rollup"
    }
}

watchdog_tick_revert = code_watchdog_tick -> code_watchdog_revert "Requests a revert for an unauthorized active path" {
    properties {
        "cascade.semanticId" "relationship.watchdog-tick-revert"
    }
}

watchdog_revert_move = code_watchdog_revert -> code_board_move "Requires the same physical document" {
    properties {
        "cascade.semanticId" "relationship.watchdog-revert-move"
    }
}

watchdog_tick_prune = code_watchdog_tick -> code_watchdog_prune "Prunes terminal queues after advancing work" {
    properties {
        "cascade.semanticId" "relationship.watchdog-tick-prune"
    }
}

code_watchdog_tick_to_authority = code_watchdog_tick -> code_watchdog_authority "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-tick-to-authority"
    }
}

code_watchdog_recover_to_capability = code_watchdog_recover -> code_watchdog_capability "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-recover-to-capability"
    }
}

code_watchdog_recover_to_reservation = code_watchdog_recover -> code_watchdog_reservation "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-recover-to-reservation"
    }
}

code_watchdog_recover_to_claim = code_watchdog_recover -> code_watchdog_claim "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-recover-to-claim"
    }
}

code_watchdog_recover_to_result = code_watchdog_recover -> code_watchdog_result "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-recover-to-result"
    }
}

code_watchdog_recover_to_contract = code_watchdog_recover -> code_watchdog_contract "Builds exact admission contract" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-recover-to-incident-contract"
    }
}

code_watchdog_contract_to_capability = code_watchdog_contract -> code_watchdog_capability "Selects owner-scoped capability" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-incident-contract-to-capability"
    }
}

code_watchdog_recover_to_executor = code_watchdog_recover -> code_watchdog_executor "Executes accepted reservation" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-recover-to-reservation-executor"
    }
}

code_watchdog_executor_to_feature_recover = code_watchdog_executor -> code_feature_recover "Invokes canonical Feature repair adapter after claim acceptance" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-reservation-executor-to-feature-recover"
    }
}

code_watchdog_audit_lane_to_postcheck = code_watchdog_audit_lane -> code_watchdog_postcheck "Reassesses deferred mismatch generations after restart and later sweeps" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-audit-lane-to-postcheck"
    }
}

code_watchdog_postcheck_to_verify = code_watchdog_postcheck -> code_watchdog_verify "Closes only the exact proven generation" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-postcheck-to-verify"
    }
}

code_watchdog_publish_to_incident_projection = code_watchdog_publish -> code_watchdog_incident_projection "Projects bounded typed evidence" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-publish-to-incident-projection"
    }
}

code_feature_registry_to_mint = code_feature_registry -> code_feature_mint "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-feature-registry-to-mint"
    }
}

code_feature_locked_mint = code_feature_mint -> code_feature_guarded_mint "Enters guarded mint under the lifecycle lock" {
    properties {
        "cascade.semanticId" "relationship.feature.locked-mint"
    }
}

code_feature_mint_to_reserve = code_feature_guarded_mint -> code_feature_reserve "Reserves exact child and content before persistence" {
    properties {
        "cascade.semanticId" "relationship.code-feature-mint-to-reserve-repair-child"
    }
}

code_feature_registry_to_recover = code_feature_registry -> code_feature_recover "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-feature-registry-to-recover"
    }
}

code_feature_registry_to_retry = code_feature_registry -> code_feature_retry "Offers the bounded retry operation" {
    properties {
        "cascade.semanticId" "relationship.code-feature-registry-to-retry"
    }
}

code_feature_retry_to_watchdog_dispatch = code_feature_retry -> code_watchdog_dispatch "Re-enters canonical Task admission" {
    properties {
        "cascade.semanticId" "relationship.code-feature-retry-to-watchdog-dispatch"
    }
}

code_feature_recover_to_repair = code_feature_recover -> code_feature_repair "Routes completed-parent mismatch through exact repair generation" {
    properties {
        "cascade.semanticId" "relationship.code-feature-recover-to-repair"
    }
}

code_feature_recover_to_mismatch_result = code_feature_recover -> code_feature_mismatch_result "Returns typed recovery evidence" {
    properties {
        "cascade.semanticId" "relationship.code-feature-recover-to-parent-lifecycle-mismatch-recovery"
    }
}

code_feature_registry_to_repair = code_feature_registry -> code_feature_repair "Admits exact repair generations" {
    properties {
        "cascade.semanticId" "relationship.code-feature-registry-to-repair"
    }
}

code_feature_open_review_to_repair = code_feature_open_review_repair -> code_feature_repair "Uses the shared durable admission and introduction state machine" {
    properties {
        "cascade.semanticId" "relationship.code-feature-open-review-to-repair"
    }
}

code_epic_unexecuted_disposition_to_feature = code_epic_unexecuted_disposition -> code_feature_unexecuted_disposition "Delegates the exact action and bounded absence evidence without queue authority" {
    properties {
        "cascade.semanticId" "relationship.code-epic-unexecuted-disposition-to-feature"
    }
}

code_epic_registry_to_recover = code_epic_registry -> code_epic_recover "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-epic-registry-to-recover"
    }
}

code_epic_recover_to_supervise = code_epic_recover -> code_epic_supervise "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-epic-recover-to-supervise"
    }
}

code_epic_supervise_to_review_repair_request = code_epic_supervise -> code_epic_review_repair_request "Routes exact open-review requests without requiring a Task mismatch" {
    properties {
        "cascade.semanticId" "relationship.code-epic-supervise-to-review-repair-request"
    }
}

code_epic_review_repair_request_to_feature_admission = code_epic_review_repair_request -> code_feature_open_review_repair "Uses the shared content-addressed admission contract" {
    properties {
        "cascade.semanticId" "relationship.code-epic-review-repair-request-to-feature-admission"
    }
}

code_epic_review_repair_request_to_feature_inspection = code_epic_review_repair_request -> code_feature_inspect_open_review_repair "Joins a live owner only after the canonical request digest still matches" {
    properties {
        "cascade.semanticId" "relationship.code-epic-review-repair-request-to-feature-inspection"
    }
}

code_epic_supervise_to_mismatch_route = code_epic_supervise -> code_epic_mismatch_route "Routes exact completed-parent mismatch" {
    properties {
        "cascade.semanticId" "relationship.code-epic-supervise-to-parent-lifecycle-mismatch-route"
    }
}

code_epic_mismatch_route_to_feature_recover = code_epic_mismatch_route -> code_feature_recover "Calls canonical Feature repair adapter" {
    properties {
        "cascade.semanticId" "relationship.code-epic-parent-lifecycle-mismatch-route-to-feature-recover"
    }
}

code_task_registry_to_actions = code_task_registry -> code_task_actions "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-task-registry-to-actions"
    }
}

code_task_mismatch_to_actions = code_task_mismatch -> code_task_actions "Suppresses unchanged delivery retries on the original action" {
    properties {
        "cascade.semanticId" "relationship.code-task-parent-lifecycle-mismatch-to-actions"
    }
}

code_task_upstream_review_fence_to_actions = code_task_upstream_review_fence -> code_task_actions "Stores upstream review observations for diagnostics" {
    properties {
        "cascade.semanticId" "relationship.code-task-upstream-review-fence-to-actions"
    }
}

code_task_upstream_review_fence_to_dependency = code_task_upstream_review_fence -> code_task_upstream_dependency "Requires exact source/target route and current same-Epic dependency ownership" {
    properties {
        "cascade.semanticId" "relationship.code-task-upstream-review-fence-to-dependency"
    }
}

code_task_lease_to_execution_view = code_task_leases -> code_task_execution_view "Checks the running phase and heartbeat health" {
    properties {
        "cascade.semanticId" "relationship.code-task-lease-to-execution-view"
    }
}

code_task_journey_setting_to_stage_observation = code_task_journey_observation_setting -> code_task_stage_observation "Gates additive attempt-stage timing" {
    properties {
        "cascade.semanticId" "relationship.code-task-journey-setting-to-stage-observation"
    }
}

code_task_journey_setting_to_dispatch_observation = code_task_journey_observation_setting -> code_task_dispatch_observation "Gates dispatch timing without gating dispatch" {
    properties {
        "cascade.semanticId" "relationship.code-task-journey-setting-to-dispatch-observation"
    }
}

code_task_journey_setting_to_tool_observations = code_task_journey_observation_setting -> code_task_tool_observations "Gates tool and wrapper timing without gating tool execution" {
    properties {
        "cascade.semanticId" "relationship.code-task-journey-setting-to-tool-observations"
    }
}

code_task_actions_to_leases = code_task_actions -> code_task_leases "Uses" {
    properties {
        "cascade.semanticId" "relationship.code-task-actions-to-leases"
    }
}

code_task_validation_to_actions = code_task_validation -> code_task_actions "Publishes validated delivery to durable action" {
    properties {
        "cascade.semanticId" "relationship.code-task-validation-to-actions"
    }
}

code_task_validation_to_identity = code_task_validation -> code_task_validation_identity "Recomputes complete current material" {
    properties {
        "cascade.semanticId" "relationship.code-task-validation-to-identity"
    }
}

code_task_validation_to_runtime = code_task_validation -> code_task_validation_runtime "Observes the physical process before reusable settlement" {
    properties {
        "cascade.semanticId" "relationship.code-task-validation-to-runtime"
    }
}

code_task_validation_identity_to_admission = code_task_validation_identity -> code_task_validation_admission "Admits exact eligible material" {
    properties {
        "cascade.semanticId" "relationship.code-task-validation-identity-to-admission"
    }
}

code_task_validation_admission_to_settlement = code_task_validation_admission -> code_task_validation_settlement "Settles the reserved operation" {
    properties {
        "cascade.semanticId" "relationship.code-task-validation-admission-to-settlement"
    }
}

code_task_budget_bind_to_actions = code_task_budget_bind -> code_task_actions "Verifies and annotates the canonical durable action" {
    properties {
        "cascade.semanticId" "relationship.code-task-incident-budget-bind-to-actions"
    }
}

code_task_delivery_queue_to_actions = code_task_delivery_queue -> code_task_actions "Persists the canonical queued delivery before scheduling" {
    properties {
        "cascade.semanticId" "relationship.code-task-delivery-queue-to-actions"
    }
}

code_task_delivery_queue_to_budget_bind = code_task_delivery_queue -> code_task_budget_bind "Binds original allowance before the first merge attempt" {
    properties {
        "cascade.semanticId" "relationship.code-task-delivery-queue-to-budget-bind"
    }
}

code_task_budget_read_to_bind = code_task_budget_read -> code_task_budget_bind "Projects the bound original incident record" {
    properties {
        "cascade.semanticId" "relationship.code-task-incident-budget-read-to-bind"
    }
}

code_task_budget_extend_to_bind = code_task_budget_extend -> code_task_budget_bind "Extends the bound trusted policy" {
    properties {
        "cascade.semanticId" "relationship.code-task-incident-budget-extend-to-bind"
    }
}

code_task_budget_exhaust_to_bind = code_task_budget_exhaust -> code_task_budget_bind "Retains one escalation on the bound policy" {
    properties {
        "cascade.semanticId" "relationship.code-task-incident-budget-exhaust-to-bind"
    }
}

code_task_budget_bind_to_watchdog_incident = code_task_budget_bind -> code_watchdog_incident_record "Verifies material generation and persists original identity" {
    properties {
        "cascade.semanticId" "relationship.code-task-incident-budget-bind-to-watchdog-incident-record"
    }
}

code_watchdog_budget_reserve_to_task_budget_reserve = code_watchdog_budget_reserve -> code_task_budget_reserve "Consumes the Task-owned cumulative gate after a distinct capability claim" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-budget-reserve-to-task-budget-reserve"
    }
}

code_watchdog_budget_settle_to_task_budget_settle = code_watchdog_budget_settle -> code_task_budget_settle "Settles the exact charged receipt" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-budget-settle-to-task-budget-settle"
    }
}

code_task_budget_reserve_to_bind = code_task_budget_reserve -> code_task_budget_bind "Verifies the canonical bound material generation and policy" {
    properties {
        "cascade.semanticId" "relationship.code-task-incident-budget-reserve-to-bind"
    }
}

code_task_budget_settle_to_reserve = code_task_budget_settle -> code_task_budget_reserve "Settles the unique durable reservation identity" {
    properties {
        "cascade.semanticId" "relationship.code-task-incident-budget-settle-to-reserve"
    }
}

code_watchdog_repair_authority = element "repair_event_authorizes" "Function" "Check repair and owner bindings. Preserve the original active introduction through closeout for scanning only." {
    properties {
        "cascade.semanticId" "element.code.watchdog.repair-authority"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "repair_event_authorizes"
    }
}

code_feature_repair_verify = element "mark_feature_repair_verified" "Function" "Persist only an independently verified receipt naming the exact action, repair generation, corrected source and green accepted merge-SHA evidence." {
    properties {
        "cascade.semanticId" "element.code.feature.repair-verify"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "mark_feature_repair_verified"
    }
}

code_watchdog_authority_to_repair = code_watchdog_authority -> code_watchdog_repair_authority "Checks the current repair introduction through source closeout" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-authority-to-repair-authority"
    }
}

code_boss_feature_to_repair_postcheck = code_boss_feature -> code_watchdog_repair_postcheck "Requests fresh verification before the lifecycle critical section" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-to-watchdog-repair-postcheck"
    }
}

code_boss_feature_to_repair_postcheck_gate = code_boss_feature -> code_boss_repair_postcheck_gate "Consumes only the matching fresh receipt before closeout" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-to-repair-postcheck-gate"
    }
}

code_watchdog_repair_postcheck_to_required_checks = code_watchdog_repair_postcheck -> code_watchdog_required_checks "Validates current policy and check generations" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-repair-postcheck-to-required-checks"
    }
}

code_watchdog_repair_postcheck_to_original_acceptance = code_watchdog_repair_postcheck -> code_watchdog_original_acceptance "Rechecks the original review when no active repair generation remains" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-repair-postcheck-to-original-acceptance"
    }
}

code_watchdog_repair_postcheck_to_feature_verify = code_watchdog_repair_postcheck -> code_feature_repair_verify "Fences the unchanged action and evidence digest before marking verified" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-repair-postcheck-to-feature-repair-verify"
    }
}

boss_uses_workspace = boss_component -> workspace_component "Verifies remote delivery from pinned commits and attempts safe local sync after completion" {
    properties {
        "cascade.semanticId" "relationship.boss-uses-workspace"
    }
}

workspace_uses_boss_delivery = workspace_component -> boss_component "Consumes shared Feature delivery eligibility for wakeup and retirement" {
    properties {
        "cascade.semanticId" "relationship.workspace-uses-boss-delivery"
    }
}

watchdog_uses_boss = watchdog_component -> boss_component "Reconciles due reviews and closes Epics on verified remote merge" {
    properties {
        "cascade.semanticId" "relationship.watchdog-uses-boss"
    }
}

epic_uses_workspace_tools = epic_team -> workspace_component "Requests project tool paths for planning" {
    properties {
        "cascade.semanticId" "relationship.epic-uses-workspace-tools"
    }
}

epic_uses_workspace_queue = epic_team -> workspace_component "Schedules durable repair input after admission and defers to a live graph owner" {
    properties {
        "cascade.semanticId" "relationship.epic-uses-workspace-queue"
    }
}

boss_uses_watchdog_postcheck = boss_component -> watchdog_component "Requests independent open-review repair verification before closeout" {
    properties {
        "cascade.semanticId" "relationship.boss-uses-watchdog-postcheck"
    }
}

watchdog_verifies_feature_repair = watchdog_component -> feature_team "Independently rechecks the original review and records proof for the repair generation" {
    properties {
        "cascade.semanticId" "relationship.watchdog-verifies-feature-repair"
    }
}

code_agent_result = element "RoleResult" "Dataclass" "Text, status, tool effects, recovery report and optional normalized invocation receipt." {
    properties {
        "cascade.semanticId" "element.code.agent.result"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/types.py"
        "cascade.sourceSymbol" "RoleResult"
    }
}

code_agent_receipt = element "ProviderInvocationReceipt" "Dataclass" "Records provider, model, invocation identity, non-invented token evidence, outcome and enforceable bounds." {
    properties {
        "cascade.semanticId" "element.code.agent.invocation-receipt"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/types.py"
        "cascade.sourceSymbol" "ProviderInvocationReceipt"
    }
}

code_agent_provider_admit = element "admit_provider_turn" "Function" "Atomically reserves one paid turn and finite worst-case model runtime before provider dispatch." {
    properties {
        "cascade.semanticId" "element.code.agent.provider-admit"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/provider_metering.py"
        "cascade.sourceSymbol" "admit_provider_turn"
    }
}

code_agent_provider_settle = element "settle_provider_turn" "Function" "Reports local elapsed time and provider usage separately on the original operation." {
    properties {
        "cascade.semanticId" "element.code.agent.provider-settle"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/provider_metering.py"
        "cascade.sourceSymbol" "settle_provider_turn"
    }
}

code_agent_provider_stage = element "settle_provider_stage" "Function" "Attributes local provider-dispatch elapsed time to the active immutable SWE attempt; sessionless and late completions cannot write evidence." {
    properties {
        "cascade.semanticId" "element.code.agent.provider-stage"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/provider_metering.py"
        "cascade.sourceSymbol" "settle_provider_stage"
    }
}

code_agent_provider_stage_to_task_observation = code_agent_provider_stage -> code_task_stage_observation "Writes attempt-fenced provider timing" {
    properties {
        "cascade.semanticId" "relationship.code-agent-provider-stage-to-task-observation"
    }
}

code_watchdog_dispatch_to_task_observation = code_watchdog_dispatch -> code_task_dispatch_observation "Writes bounded eligibility or refusal timing" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-dispatch-to-task-observation"
    }
}

code_agent_scoped = element "_run_sandbox_turn" "Function" "Build scoped tools, collect effects and clean up temporary runtime files." {
    properties {
        "cascade.semanticId" "element.code.agent.scoped"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/planning_turn.py"
        "cascade.sourceSymbol" "_run_sandbox_turn"
    }
}

code_agent_dispatch = element "dispatch_planning_tool" "Function" "Apply role catalog and owning tool guards before dispatch, including repair request and independent verifier assignment." {
    properties {
        "cascade.semanticId" "element.code.agent.dispatch"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/mcp_wrappers.py"
        "cascade.sourceSymbol" "dispatch_planning_tool"
    }
}

code_agent_events = element "_read_events" "Function" "Reads streamed Codex items. Counts SWE tool results and tracks overlapping review test commands by item ID. Discards commands and output from progress data." {
    properties {
        "cascade.semanticId" "element.code.agent.events"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/codex_cli.py"
        "cascade.sourceSymbol" "_read_events"
    }
}

code_agent_codex = element "run_codex_role" "Function" "Check tool-host support and launch MCP tools from the running controller even in an older product checkout. Use JSON events for supported SWE and Feature review turns and retain the final reply." {
    properties {
        "cascade.semanticId" "element.code.agent.codex"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/codex_cli.py"
        "cascade.sourceSymbol" "run_codex_role"
    }
}

code_agent_process = element "run_subprocess_turn" "Function" "Drain CLI output while the provider works, preserving the process deadline and cancellation." {
    properties {
        "cascade.semanticId" "element.code.agent.process"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/cli_common.py"
        "cascade.sourceSymbol" "run_subprocess_turn"
    }
}

code_agent_report = element "report_provider_recovery" "Function" "Report provider-turn outcome while preserving action and checkpoint identity." {
    properties {
        "cascade.semanticId" "element.code.agent.report"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/recovery_contract.py"
        "cascade.sourceSymbol" "report_provider_recovery"
    }
}

code_agent_cancel = element "cancel_live_turns" "Function" "Cancel registered local asyncio tasks and signal recorded provider PIDs." {
    properties {
        "cascade.semanticId" "element.code.agent.cancel"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/turn_registry.py"
        "cascade.sourceSymbol" "cancel_live_turns"
    }
}

code_teams_publish_candidate = element "_publish_candidate" "Function" "Validate one immutable candidate. Recheck the PR, owner, policy and heads before a leased source write." {
    properties {
        "cascade.semanticId" "element.code.teams.publish-candidate"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/team_review_recovery.py"
        "cascade.sourceSymbol" "_publish_candidate"
    }
}

code_teams_publication = element "publish_team_review_resolution" "Function" "Continue the original assignment with fresh candidate validation and an unchanged source lease. Reuse evidence only for matching inputs." {
    properties {
        "cascade.semanticId" "element.code.teams.publication"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/team_review_recovery.py"
        "cascade.sourceSymbol" "publish_team_review_resolution"
    }
}

code_teams_budget_reserve = element "reserve_review_validation" "Function" "Atomically reserve the validator's approved worst-case runtime before any process spawn, linked to a live provider parent when invoked from that turn." {
    properties {
        "cascade.semanticId" "element.code.teams.budget-reserve"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "reserve_review_validation"
    }
}

code_teams_validation_operation = element "ReviewValidationOperation" "Dataclass" "Carry the canonical incident, top-level claim, operation identity and durable permit to the validator." {
    properties {
        "cascade.semanticId" "element.code.teams.validation-operation"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "ReviewValidationOperation"
    }
}

code_teams_validation_profile = element "ReviewValidationProfile" "Dataclass" "Bind an exact command and coverage class to its policy owner, approval revision and finite timeout/attempt budget." {
    properties {
        "cascade.semanticId" "element.code.teams.validation-profile"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "ReviewValidationProfile"
    }
}

code_teams_validation_material = element "ExactValidationMaterial" "Dataclass" "Carry immutable JSON-safe candidate, review generation, approved profile and effective runtime/dependency/import identity plus its canonical fingerprint." {
    properties {
        "cascade.semanticId" "element.code.teams.validation-material"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "ExactValidationMaterial"
    }
}

code_teams_material_inspect = element "inspect_exact_validation_material" "Function" "Preflight the approved profile, materialize the exact result, prove accepted and required source history, and bind effective policy before reservation." {
    properties {
        "cascade.semanticId" "element.code.teams.material-inspect"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "inspect_exact_validation_material"
    }
}

code_teams_receipt_match = element "match_review_validation_receipt" "Function" "Reuse only settled green complete-material evidence; fence exact deterministic red and fail closed on legacy receipts." {
    properties {
        "cascade.semanticId" "element.code.teams.receipt-match"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "match_review_validation_receipt"
    }
}

code_teams_proof_bind = element "record_exact_candidate_proof" "Function" "Bind settled candidate proof and corrected source to the accountable repair generation atomically after leased publication." {
    properties {
        "cascade.semanticId" "element.code.teams.proof-bind"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "record_exact_candidate_proof"
    }
}

code_boss_scoped_candidate_to_budget = code_boss_scoped_candidate -> code_teams_budget_reserve "Reserve a local run only for repairs that still require validation" {
    properties {
        "cascade.semanticId" "relationship.code-boss-scoped-candidate-to-budget"
    }
}


code_teams_review_identity = element "exact_review_identity" "Function" "Canonicalize the durable review URL, route, observed heads and generation for admission and pre-push refresh." {
    properties {
        "cascade.semanticId" "element.code.teams.review-identity"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "exact_review_identity"
    }
}

code_teams_validate_publish = element "check_and_publish_review_rebase" "Function" "Validate immutable source and history receipt, refresh the owned resolution authority and remote heads, then lease-push only the original source." {
    properties {
        "cascade.semanticId" "element.code.teams.validate_publish"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_rebase.py"
        "cascade.sourceSymbol" "check_and_publish_review_rebase"
    }
}

code_teams_validator = element "run_review_validation" "Function" "Verify a live permit, run one bounded process group, and settle success, failure, timeout or interruption." {
    properties {
        "cascade.semanticId" "element.code.teams.validator"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "run_review_validation"
    }
}

code_teams_candidate_materialize = element "materialize_exact_merge_candidate" "Function" "Clone into an owned private checkout, resolve the exact source/target commits with Git's merge path, and remove only the owned checkout on exit." {
    properties {
        "cascade.semanticId" "element.code.teams.candidate-materialize"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "materialize_exact_merge_candidate"
    }
}

code_teams_candidate = element "ExactMergeCandidate" "Dataclass" "Carry exact source, target, prospective commit and tree identity plus the live private checkout during its bounded context." {
    properties {
        "cascade.semanticId" "element.code.teams.candidate"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "ExactMergeCandidate"
    }
}

code_teams_candidate_refusal = element "MergeCandidateRefusal" "Dataclass" "Represent missing, unknown or conflicted exact-pair refusal with finite owner action and bounded diagnostics." {
    properties {
        "cascade.semanticId" "element.code.teams.candidate-refusal"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "MergeCandidateRefusal"
    }
}

code_teams_candidate_validate = element "validate_exact_merge_candidate" "Function" "Scan candidate lifecycle documents, purge candidate bytecode, pin source and dependency identity, and run the approved bounded argv." {
    properties {
        "cascade.semanticId" "element.code.teams.candidate-validate"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "validate_exact_merge_candidate"
    }
}

code_teams_candidate_evidence = element "ExactCandidateValidation" "Dataclass" "Classify exact candidate evidence as passed, product assertion, fixture/environment, timeout or unavailable with finite owner action." {
    properties {
        "cascade.semanticId" "element.code.teams.candidate-evidence"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "ExactCandidateValidation"
    }
}

code_task_generation = element "admit_review_publication_generation" "Function" "Record material publication evidence without granting allowance or growing the attempt bound." {
    properties {
        "cascade.semanticId" "element.code.task.generation"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "admit_review_publication_generation"
    }
}

code_task_observed_publication = element "record_observed_review_publication" "Function" "Persist witnessed delivery on the original action even when the interrupted attempt already returned to its owner." {
    properties {
        "cascade.semanticId" "element.code.task.observed-publication"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "record_observed_review_publication"
    }
}

code_cli_launcher = element "run_launcher_loop" "Function" "Capture the boot offer, supervise safe-path worker startup, and separate deterministic protocol refusal from crash retry." {
    properties {
        "cascade.semanticId" "element.code.cli.launcher"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher.py"
        "cascade.sourceSymbol" "run_launcher_loop"
    }
}

code_cli_protocol_offer = element "ProtocolOffer" "TypedDict" "Declare supported startup, readiness, health and descriptor schemas plus capability and measured source generations." {
    properties {
        "cascade.semanticId" "element.code.cli.protocol-offer"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "ProtocolOffer"
    }
}

code_cli_protocol_build = element "build_protocol_offer" "Function" "Measure the importing process and construct its bounded protocol offer before candidate startup." {
    properties {
        "cascade.semanticId" "element.code.cli.protocol-build"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "build_protocol_offer"
    }
}

code_cli_protocol_compatibility = element "assess_protocol_compatibility" "Function" "Require positive schema, version, capability and protocol-generation intersection without granting deployment or work admission." {
    properties {
        "cascade.semanticId" "element.code.cli.protocol-compatibility"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "assess_protocol_compatibility"
    }
}

code_cli_descriptor_parser = element "parse_descriptor_envelope" "Function" "Decode and validate the bounded inherited descriptor, workspace and authority binding envelope." {
    properties {
        "cascade.semanticId" "element.code.cli.descriptor-parser"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "parse_descriptor_envelope"
    }
}

code_cli_readiness_parser = element "parse_readiness_envelope" "Function" "Decode and validate one bounded versioned worker readiness envelope." {
    properties {
        "cascade.semanticId" "element.code.cli.readiness-parser"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "parse_readiness_envelope"
    }
}

code_cli_drain = element "drain_and_shutdown" "Function" "Drain HTTP and agent turns before worker shutdown." {
    properties {
        "cascade.semanticId" "element.code.cli.drain"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/worker.py"
        "cascade.sourceSymbol" "drain_and_shutdown"
    }
}

code_cli_status = element "_worker_supervisor_status" "Function" "Publish lifecycle state and loaded-worker runtime evidence." {
    properties {
        "cascade.semanticId" "element.code.cli.status"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/worker.py"
        "cascade.sourceSymbol" "_worker_supervisor_status"
    }
}

code_cli_runtime_authority = element "create_runtime_authority" "Function" "Authenticate a deployment receipt and match the installed Cascade Python tree to the clean reviewed source and integrated revision." {
    properties {
        "cascade.semanticId" "element.code.cli.runtime-authority"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/runtime_identity.py"
        "cascade.sourceSymbol" "create_runtime_authority"
    }
}

code_cli_loaded_runtime = element "loaded_runtime_identity" "Function" "Report imported repair/delivery module origins and worker process/capability evidence without self-verification." {
    properties {
        "cascade.semanticId" "element.code.cli.loaded-runtime"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/runtime_identity.py"
        "cascade.sourceSymbol" "loaded_runtime_identity"
    }
}

code_cli_validate_runtime = element "validate_runtime_authority" "Function" "Authenticate authority and reject moved, dirty, stale, unintegrated or byte-mismatched evidence." {
    properties {
        "cascade.semanticId" "element.code.cli.validate-runtime"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/runtime_identity.py"
        "cascade.sourceSymbol" "validate_runtime_authority"
    }
}

code_cli_host_verify_runtime = element "verify_loaded_runtime_identity" "Function" "Return a typed current/pending/refused verdict after inspecting the live child, import root, module bytes and capability generation." {
    properties {
        "cascade.semanticId" "element.code.cli.host-verify-runtime"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/runtime_identity.py"
        "cascade.sourceSymbol" "verify_loaded_runtime_identity"
    }
}

code_cli_current_runtime = element "verify_current_loaded_runtime_identity" "Function" "Reinspect a launcher-verified receipt, live process, reviewed/integrated lineage, module bytes and capability generation before closeout." {
    properties {
        "cascade.semanticId" "element.code.cli.current-runtime"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/runtime_identity.py"
        "cascade.sourceSymbol" "verify_current_loaded_runtime_identity"
    }
}

code_cli_prepared_candidate = element "PreparedCandidate" "TypedDict" "Bind exact source or external package evidence, roots, executable, configuration, protocol offer, observed compatibility and bounded preflight result." {
    properties {
        "cascade.semanticId" "element.code.cli.prepared-candidate"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/upgrade_candidate.py"
        "cascade.sourceSymbol" "PreparedCandidate"
    }
}

code_cli_prepare_candidate = element "prepare_candidate" "Function" "Read a bounded recipe, prove clean exact bytes and authority, and run candidate checks in a separate process." {
    properties {
        "cascade.semanticId" "element.code.cli.prepare-candidate"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/upgrade_candidate.py"
        "cascade.sourceSymbol" "prepare_candidate"
    }
}

code_cli_recheck_candidate = element "recheck_prepared_candidate" "Function" "Recheck prepared roots, configuration, executable and source or installed package bytes before activation." {
    properties {
        "cascade.semanticId" "element.code.cli.recheck-candidate"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/upgrade_candidate.py"
        "cascade.sourceSymbol" "recheck_prepared_candidate"
    }
}

code_cli_transition_writer = element "SupervisorTransitionWriter" "Class" "Own the checksummed 64 KiB activation journal under SupervisorLock, with atomic readback, ordered receipts and a persisted three-start budget." {
    properties {
        "cascade.semanticId" "element.code.cli.transition-writer"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/supervisor_transition.py"
        "cascade.sourceSymbol" "SupervisorTransitionWriter"
    }
}

code_cli_transition_request = element "request_supervisor_transition" "Function" "Recheck and persist or idempotently rejoin one exact request while refusing conflicting identity or an unresolved competitor." {
    properties {
        "cascade.semanticId" "element.code.cli.transition-request"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/supervisor_transition.py"
        "cascade.sourceSymbol" "request_supervisor_transition"
    }
}

code_cli_transition_resume = element "resume_supervisor_transition" "Function" "Explicitly recheck persisted candidate evidence, adopt a fresh writer fence and invalidate saved live observations without advancing stage." {
    properties {
        "cascade.semanticId" "element.code.cli.transition-resume"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/supervisor_transition.py"
        "cascade.sourceSymbol" "resume_supervisor_transition"
    }
}

code_cli_transition_recovery = element "recover_supervisor_transition" "Function" "Re-read the retained verified recipe and current recovery authority, terminal the failed request, and start recovery without resetting consumed attempts." {
    properties {
        "cascade.semanticId" "element.code.cli.transition-recovery"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/supervisor_transition.py"
        "cascade.sourceSymbol" "recover_supervisor_transition"
    }
}

code_cli_transition_projection = element "read_supervisor_transition_projection" "Function" "Project request/candidate identity, retained working-content identity, stage, compatibility, remaining starts, outage and safe next step without paths, receipts, fences or authority evidence." {
    properties {
        "cascade.semanticId" "element.code.cli.transition-projection"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/supervisor_transition.py"
        "cascade.sourceSymbol" "read_supervisor_transition_projection"
    }
}

code_cli_transition_control = element "LauncherTransitionServer" "Class" "Accept one bounded exact activation or explicit resume over a launcher-owned local Unix socket, reconstruct input from the canonical journal, and return typed safe prerequisites before routing invalid requests." {
    properties {
        "cascade.semanticId" "element.code.cli.transition-control"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/transition_control.py"
        "cascade.sourceSymbol" "LauncherTransitionServer"
    }
}

code_cli_launcher_activation = element "activate_launcher_transition" "Function" "Route an exact request or explicit resume from the live lock-owning launcher to compatible worker replacement or PID-preserving full-pair exec." {
    properties {
        "cascade.semanticId" "element.code.cli.launcher-activation"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher.py"
        "cascade.sourceSymbol" "activate_launcher_transition"
    }
}

code_cli_worker_activation = element "activate_worker_only" "Function" "Order compatible worker drain, proven group exit, charged candidate spawn, independent pair verification, durable completion and exact admission on retained supervisor descriptors." {
    properties {
        "cascade.semanticId" "element.code.cli.worker-activation"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/worker_activation.py"
        "cascade.sourceSymbol" "activate_worker_only"
    }
}

code_cli_full_pair_activation = element "activate_full_pair" "Function" "Require the boot-pinned observer bytes, persist and charge an incompatible replacement, drain the old worker group, retain a descriptor-isolated observer, and exec the candidate launcher with the exact lock and listener allowlist." {
    properties {
        "cascade.semanticId" "element.code.cli.full-pair-activation"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/full_pair_activation.py"
        "cascade.sourceSymbol" "activate_full_pair"
    }
}

code_cli_full_pair_adoption = element "adopt_full_pair_handoff" "Function" "Require a fresh argv challenge and exact journal fence, reject extra inherited descriptors, and adopt the same flock and listening socket without reopening or rebinding." {
    properties {
        "cascade.semanticId" "element.code.cli.full-pair-adoption"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/full_pair_activation.py"
        "cascade.sourceSymbol" "adopt_full_pair_handoff"
    }
}

code_cli_full_pair_completion = element "complete_full_pair_activation" "Function" "Spawn the gated successor worker, require versioned readiness and host proof, consume the retained observer verdict for both exec generations, persist verification, then acknowledge admission." {
    properties {
        "cascade.semanticId" "element.code.cli.full-pair-completion"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/full_pair_activation.py"
        "cascade.sourceSymbol" "complete_full_pair_activation"
    }
}

code_cli_successor_status = element "_publish_successor_status" "Function" "Publish the observer-backed successor launcher/worker tuple only after the exact full-pair generation is admitted. Operator shutdown drains that worker group before the successor exits." {
    properties {
        "cascade.semanticId" "element.code.cli.successor-status"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/full_pair_activation.py"
        "cascade.sourceSymbol" "_publish_successor_status"
    }
}

code_cli_refresh_process_observation = element "refresh_upgrade_process_observation" "Function" "Re-read the exact terminal transition fence and run a fresh independent host/source/import inspection of the admitted launcher and worker without changing admission or journal state." {
    properties {
        "cascade.semanticId" "element.code.cli.refresh-process-observation"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/worker_activation.py"
        "cascade.sourceSymbol" "refresh_upgrade_process_observation"
    }
}

code_cli_package_receipt = element "verify_external_package_receipt" "Function" "Authenticate exact package bytes, import closure, reviewed/integrated lineage and explicit activation or recovery target." {
    properties {
        "cascade.semanticId" "element.code.cli.package-receipt"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/runtime_identity.py"
        "cascade.sourceSymbol" "verify_external_package_receipt"
    }
}

code_cli_retained_observer = element "run_retained_observer" "Function" "Launch a source-digest-pinned observer with a 64 KiB one-use exchange, 30-second deadline and no inherited supervisor authority." {
    properties {
        "cascade.semanticId" "element.code.cli.retained-observer"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/upgrade_observer.py"
        "cascade.sourceSymbol" "run_retained_observer"
    }
}

code_cli_observe_pair = element "observe_runtime_pair" "Function" "Bind a fresh exec challenge to independently re-read both live process identities, executables, import roots and closure bytes." {
    properties {
        "cascade.semanticId" "element.code.cli.observe-pair"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/upgrade_observer.py"
        "cascade.sourceSymbol" "observe_runtime_pair"
    }
}

code_cli_observe_worker_activation = element "observe_worker_activation" "Function" "Bind a one-use observer nonce, retained launcher boot offer and new worker generation to current host, source and import-closure evidence without requiring a launcher exec marker." {
    properties {
        "cascade.semanticId" "element.code.cli.observe-worker-activation"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/upgrade_observer.py"
        "cascade.sourceSymbol" "observe_worker_activation"
    }
}

code_cli_admission_request = element "AdmissionRequest" "TypedDict" "Bind request, candidate, worker generation, PID, process identity and protocol version." {
    properties {
        "cascade.semanticId" "element.code.cli.admission-request"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "AdmissionRequest"
    }
}

code_cli_admission_ack = element "AdmissionAck" "TypedDict" "Carry the current owner's exact generation-bound verdict, expiry and separate deployment-verification result." {
    properties {
        "cascade.semanticId" "element.code.cli.admission-ack"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "AdmissionAck"
    }
}

code_cli_admission_parser = element "parse_admission_ack" "Function" "Reject expired, refused, malformed, replayed or generation-mismatched owner acknowledgements." {
    properties {
        "cascade.semanticId" "element.code.cli.admission-parser"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "parse_admission_ack"
    }
}

code_cli_admission_gate = element "AdmissionGate" "Class" "Hold process-local work admission closed until one exact host-observed owner acknowledgement is consumed." {
    properties {
        "cascade.semanticId" "element.code.cli.admission-gate"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/admission.py"
        "cascade.sourceSymbol" "AdmissionGate"
    }
}

code_agent_scoped_to_code_agent_runner = code_agent_scoped -> code_agent_runner "Invokes with scoped tools" {
    properties {
        "cascade.semanticId" "relationship.code-agent-scoped-to-code-agent-runner"
    }
}

code_agent_scoped_to_code_agent_dispatch = code_agent_scoped -> code_agent_dispatch "Provides guarded tool transport" {
    properties {
        "cascade.semanticId" "relationship.code-agent-scoped-to-code-agent-dispatch"
    }
}

code_agent_runner_to_code_agent_codex = code_agent_runner -> code_agent_codex "Dispatches Codex turns" {
    properties {
        "cascade.semanticId" "relationship.code-agent-runner-to-code-agent-codex"
    }
}

code_agent_codex_to_code_agent_process = code_agent_codex -> code_agent_process "Launches CLI" {
    properties {
        "cascade.semanticId" "relationship.code-agent-codex-to-code-agent-process"
    }
}

code_agent_runner_to_code_agent_report = code_agent_runner -> code_agent_report "Normalizes recovery outcome" {
    properties {
        "cascade.semanticId" "relationship.code-agent-runner-to-code-agent-report"
    }
}

code_agent_runner_to_code_agent_result = code_agent_runner -> code_agent_result "Returns" {
    properties {
        "cascade.semanticId" "relationship.code-agent-runner-to-code-agent-result"
    }
}

code_agent_runner_to_code_agent_provider_admit = code_agent_runner -> code_agent_provider_admit "Requires admission immediately before dispatch" {
    properties {
        "cascade.semanticId" "relationship.code-agent-runner-to-provider-admit"
    }
}

code_agent_runner_to_code_agent_provider_settle = code_agent_runner -> code_agent_provider_settle "Settles success, error, timeout and interruption" {
    properties {
        "cascade.semanticId" "relationship.code-agent-runner-to-provider-settle"
    }
}

code_agent_provider_admit_to_code_task_budget_reserve = code_agent_provider_admit -> code_task_budget_reserve "Consumes the Task-owned incident allowance" {
    properties {
        "cascade.semanticId" "relationship.code-agent-provider-admit-to-task-budget-reserve"
    }
}

code_agent_provider_settle_to_code_task_budget_settle = code_agent_provider_settle -> code_task_budget_settle "Settles the canonical operation receipt" {
    properties {
        "cascade.semanticId" "relationship.code-agent-provider-settle-to-task-budget-settle"
    }
}

code_agent_result_to_code_agent_receipt = code_agent_result -> code_agent_receipt "Carries normalized invocation evidence" {
    properties {
        "cascade.semanticId" "relationship.code-agent-result-to-invocation-receipt"
    }
}

code_agent_report_to_code_agent_result = code_agent_report -> code_agent_result "Populates recovery report" {
    properties {
        "cascade.semanticId" "relationship.code-agent-report-to-code-agent-result"
    }
}

code_agent_cancel_to_code_agent_process = code_agent_cancel -> code_agent_process "Signals the registered provider PID" {
    properties {
        "cascade.semanticId" "relationship.code-agent-cancel-to-code-agent-process"
    }
}

code_teams_publication_to_code_teams_validate_publish = code_teams_publish_candidate -> code_teams_validate_publish "Executes admitted publication" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-teams-validate-publish"
    }
}

code_teams_publication_to_code_teams_budget_reserve = code_teams_publish_candidate -> code_teams_budget_reserve "Reserves before action execution or validator spawn" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-teams-budget-reserve"
    }
}

code_teams_publication_to_material_inspect = code_teams_publish_candidate -> code_teams_material_inspect "Establishes exact result, board and runtime identity before reservation" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-material-inspect"
    }
}

code_teams_publication_to_receipt_match = code_teams_publish_candidate -> code_teams_receipt_match "Reuses or fences only complete exact-material receipts" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-receipt-match"
    }
}

code_teams_publication_to_proof_bind = code_teams_publish_candidate -> code_teams_proof_bind "Attaches the settled proof after leased publication" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-proof-bind"
    }
}

code_teams_proof_bind_to_receipt_match = code_teams_proof_bind -> code_teams_receipt_match "Retains the identity consumed by the shared matcher" {
    properties {
        "cascade.semanticId" "relationship.code-teams-proof-bind-to-receipt-match"
    }
}

code_boss_exact_result_to_teams_match = code_boss_exact_result -> code_teams_receipt_match "Match a locally validated candidate to its settled run" {
    properties {
        "cascade.semanticId" "relationship.code-boss-exact-result-to-teams-match"
    }
}

code_teams_material_inspect_to_material = code_teams_material_inspect -> code_teams_validation_material "Returns canonical immutable identity" {
    properties {
        "cascade.semanticId" "relationship.code-teams-material-inspect-to-validation-material"
    }
}

code_teams_receipt_match_to_material = code_teams_receipt_match -> code_teams_validation_material "Compares every receipt field and fingerprint" {
    properties {
        "cascade.semanticId" "relationship.code-teams-receipt-match-to-validation-material"
    }
}

code_teams_budget_reserve_to_material = code_teams_budget_reserve -> code_teams_validation_material "Persists exact material on the existing incident operation receipt" {
    properties {
        "cascade.semanticId" "relationship.code-teams-budget-reserve-to-validation-material"
    }
}

code_teams_material_inspect_to_review_identity = code_teams_material_inspect -> code_teams_review_identity "Includes the durable review generation in candidate material" {
    properties {
        "cascade.semanticId" "relationship.code-teams-material-inspect-to-review-identity"
    }
}

code_teams_budget_reserve_to_code_task_budget_reserve = code_teams_budget_reserve -> code_task_budget_reserve "Consumes the Task-owned cumulative gate" {
    properties {
        "cascade.semanticId" "relationship.code-teams-budget-reserve-to-code-task-budget-reserve"
    }
}

code_teams_budget_reserve_to_code_teams_validation_operation = code_teams_budget_reserve -> code_teams_validation_operation "Issues canonical validator permit" {
    properties {
        "cascade.semanticId" "relationship.code-teams-budget-reserve-to-code-teams-validation-operation"
    }
}

code_teams_validation_operation_to_code_teams_validation_profile = code_teams_validation_operation -> code_teams_validation_profile "Carries the approved finite profile" {
    properties {
        "cascade.semanticId" "relationship.code-teams-validation-operation-to-code-teams-validation-profile"
    }
}

code_teams_validate_publish_to_code_teams_validator = code_teams_validate_publish -> code_teams_candidate_validate "Validates the isolated exact candidate" {
    properties {
        "cascade.semanticId" "relationship.code-teams-validate-publish-to-code-teams-validator"
    }
}

code_teams_candidate_validate_to_materialize = code_teams_candidate_validate -> code_teams_candidate_materialize "Owns one private exact-pair checkout" {
    properties {
        "cascade.semanticId" "relationship.code-teams-candidate-validate-to-materialize"
    }
}

code_teams_candidate_materialize_to_candidate = code_teams_candidate_materialize -> code_teams_candidate "Yields prospective commit and tree identity" {
    properties {
        "cascade.semanticId" "relationship.code-teams-candidate-materialize-to-candidate"
    }
}

code_teams_candidate_materialize_to_refusal = code_teams_candidate_materialize -> code_teams_candidate_refusal "Returns typed missing, unknown or conflict refusal" {
    properties {
        "cascade.semanticId" "relationship.code-teams-candidate-materialize-to-refusal"
    }
}

code_teams_candidate_validate_to_validator = code_teams_candidate_validate -> code_teams_validator "Runs unchanged approved argv in the candidate" {
    properties {
        "cascade.semanticId" "relationship.code-teams-candidate-validate-to-validator"
    }
}

code_teams_candidate_validate_to_evidence = code_teams_candidate_validate -> code_teams_candidate_evidence "Returns bounded classified evidence" {
    properties {
        "cascade.semanticId" "relationship.code-teams-candidate-validate-to-evidence"
    }
}

code_teams_validator_to_code_teams_validation_operation = code_teams_validator -> code_teams_validation_operation "Verifies the live receipt before spawn" {
    properties {
        "cascade.semanticId" "relationship.code-teams-validator-to-code-teams-validation-operation"
    }
}

code_watchdog_incident_record_to_code_watchdog_stage_receipt = code_watchdog_incident_record -> code_watchdog_stage_receipt "Embeds immutable stage evidence" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-incident-record-to-stage-receipt"
    }
}

code_watchdog_contract_to_code_watchdog_budget_bind = code_watchdog_contract -> code_watchdog_budget_bind "Anchors the original obligation before owner admission" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-incident-contract-to-budget-bind"
    }
}

code_watchdog_budget_bind_to_code_task_budget_bind = code_watchdog_budget_bind -> code_task_budget_bind "Uses the sole Task-owned F1 ledger" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-budget-bind-to-task-budget-bind"
    }
}

code_teams_validator_to_code_task_budget_settle = code_teams_validator -> code_task_budget_settle "Settles observed or conservative process usage" {
    properties {
        "cascade.semanticId" "relationship.code-teams-validator-to-code-task-budget-settle"
    }
}

code_teams_publication_to_code_task_generation = code_teams_publish_candidate -> code_task_generation "Checks material generation" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-task-generation"
    }
}

code_task_generation_to_code_task_actions = code_task_generation -> code_task_actions "Admits eligible action resumption" {
    properties {
        "cascade.semanticId" "relationship.code-task-generation-to-code-task-actions"
    }
}

code_cli_up_to_code_cli_launcher = code_cli_up -> code_cli_launcher "Starts supervision" {
    properties {
        "cascade.semanticId" "relationship.code-cli-up-to-code-cli-launcher"
    }
}

code_cli_launcher_to_code_cli_worker = code_cli_launcher -> code_cli_worker "Spawns and restarts worker" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-code-cli-worker"
    }
}

code_cli_launcher_to_protocol_build = code_cli_launcher -> code_cli_protocol_build "Captures its boot-measured offer before watching source" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-protocol-build"
    }
}

code_cli_worker_to_protocol_build = code_cli_worker -> code_cli_protocol_build "Measures the loaded candidate offer" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-protocol-build"
    }
}

code_cli_protocol_build_to_offer = code_cli_protocol_build -> code_cli_protocol_offer "Returns version and generation identity" {
    properties {
        "cascade.semanticId" "relationship.code-cli-protocol-build-to-offer"
    }
}

code_cli_worker_to_descriptor_parser = code_cli_worker -> code_cli_descriptor_parser "Validates inherited descriptors and bindings before startup" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-descriptor-parser"
    }
}

code_cli_launcher_to_readiness_parser = code_cli_launcher -> code_cli_readiness_parser "Reads one bounded envelope by the absolute deadline" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-readiness-parser"
    }
}

code_cli_launcher_to_protocol_compatibility = code_cli_launcher -> code_cli_protocol_compatibility "Independently verifies positive compatibility" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-protocol-compatibility"
    }
}

code_cli_worker_to_protocol_compatibility = code_cli_worker -> code_cli_protocol_compatibility "Refuses an incompatible launcher offer before HTTP startup" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-protocol-compatibility"
    }
}

code_cli_worker_to_code_cli_drain = code_cli_worker -> code_cli_drain "Drains on exit" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-code-cli-drain"
    }
}

code_cli_worker_to_code_cli_status = code_cli_worker -> code_cli_status "Publishes lifecycle status" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-code-cli-status"
    }
}

code_cli_main_to_prepare_candidate = code_cli_main -> code_cli_prepare_candidate "Dispatches bounded upgrade preparation" {
    properties {
        "cascade.semanticId" "relationship.code-cli-main-to-prepare-candidate"
    }
}

code_cli_main_to_transition_control = code_cli_main -> code_cli_transition_control "Submits activation, resume or recovery and preserves typed safe refusal" {
    properties {
        "cascade.semanticId" "relationship.code-cli-main-to-transition-control"
    }
}

code_cli_prepare_to_prepared = code_cli_prepare_candidate -> code_cli_prepared_candidate "Returns exact candidate contract" {
    properties {
        "cascade.semanticId" "relationship.code-cli-prepare-to-prepared"
    }
}

code_cli_prepare_to_package_receipt = code_cli_prepare_candidate -> code_cli_package_receipt "Verifies externally prepared package authority" {
    properties {
        "cascade.semanticId" "relationship.code-cli-prepare-to-package-receipt"
    }
}

code_cli_retained_observer_to_observe_pair = code_cli_retained_observer -> code_cli_observe_pair "Runs one independent live inspection from retained bytes" {
    properties {
        "cascade.semanticId" "relationship.code-cli-retained-observer-to-observe-pair"
    }
}

code_cli_recheck_to_prepared = code_cli_recheck_candidate -> code_cli_prepared_candidate "Consumes exact prepared evidence" {
    properties {
        "cascade.semanticId" "relationship.code-cli-recheck-to-prepared"
    }
}

code_cli_transition_request_to_writer = code_cli_transition_request -> code_cli_transition_writer "Persists one serialized activation request" {
    properties {
        "cascade.semanticId" "relationship.code-cli-transition-request-to-writer"
    }
}

code_cli_transition_resume_to_writer = code_cli_transition_resume -> code_cli_transition_writer "Adopts the durable journal under a fresh lock-bound fence" {
    properties {
        "cascade.semanticId" "relationship.code-cli-transition-resume-to-writer"
    }
}

code_cli_transition_recovery_to_writer = code_cli_transition_recovery -> code_cli_transition_writer "Carries the failed transition budget into an explicitly authorized retained-recipe recovery" {
    properties {
        "cascade.semanticId" "relationship.code-cli-transition-recovery-to-writer"
    }
}

code_cli_transition_writer_to_recheck = code_cli_transition_writer -> code_cli_recheck_candidate "Re-reads exact candidate evidence before request publication or resume adoption" {
    properties {
        "cascade.semanticId" "relationship.code-cli-transition-writer-to-recheck"
    }
}

code_cli_transition_control_to_launcher_activation = code_cli_transition_control -> code_cli_launcher_activation "Delivers one bounded exact request to the lock-owning launcher" {
    properties {
        "cascade.semanticId" "relationship.code-cli-transition-control-to-launcher-activation"
    }
}

code_cli_launcher_to_launcher_activation = code_cli_launcher -> code_cli_launcher_activation "Routes a locally delivered request while retaining the live worker, listener and flock" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-launcher-activation"
    }
}

code_cli_launcher_activation_to_transition_request = code_cli_launcher_activation -> code_cli_transition_request "Persists a new exact request or explicitly adopts its existing journal" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-activation-to-transition-request"
    }
}

code_cli_launcher_activation_to_worker_activation = code_cli_launcher_activation -> code_cli_worker_activation "Selects retained-launcher replacement only after fresh positive compatibility" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-activation-to-worker-activation"
    }
}

code_cli_launcher_activation_to_full_pair_activation = code_cli_launcher_activation -> code_cli_full_pair_activation "Selects PID-preserving exec when launcher compatibility requires replacement" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-activation-to-full-pair-activation"
    }
}

code_cli_worker_activation_to_writer = code_cli_worker_activation -> code_cli_transition_writer "Persists intent, exit proof, start charge and verified admission stages" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-activation-to-writer"
    }
}

code_cli_worker_activation_to_drain = code_cli_worker_activation -> code_cli_drain "Signals the existing bounded worker drain before proving group exit" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-activation-to-drain"
    }
}

code_cli_worker_activation_to_observer = code_cli_worker_activation -> code_cli_observe_worker_activation "Consumes a fresh worker-only live-process verdict before admission" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-activation-to-observer"
    }
}

code_cli_observe_worker_activation_to_retained_observer = code_cli_observe_worker_activation -> code_cli_retained_observer "Runs from source-digest-pinned retained bytes without supervisor descriptors" {
    properties {
        "cascade.semanticId" "relationship.code-cli-observe-worker-activation-to-retained-observer"
    }
}

code_cli_launcher_to_refresh_process_observation = code_cli_launcher -> code_cli_refresh_process_observation "Renews admitted pair evidence on the bounded serving loop" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-refresh-process-observation"
    }
}

code_cli_refresh_process_observation_to_observer = code_cli_refresh_process_observation -> code_cli_observe_worker_activation "Runs a fresh descriptor-isolated host and byte inspection" {
    properties {
        "cascade.semanticId" "relationship.code-cli-refresh-process-observation-to-observer"
    }
}

code_cli_worker_activation_to_ack = code_cli_worker_activation -> code_cli_admission_ack "Emits the exact acknowledgement only after verified persistence" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-activation-to-ack"
    }
}

code_cli_full_pair_activation_to_writer = code_cli_full_pair_activation -> code_cli_transition_writer "Persists drain intent and charges the exec before replacement" {
    properties {
        "cascade.semanticId" "relationship.code-cli-full-pair-activation-to-writer"
    }
}

code_cli_full_pair_activation_to_drain = code_cli_full_pair_activation -> code_cli_drain "Proves the old worker group exited before exec" {
    properties {
        "cascade.semanticId" "relationship.code-cli-full-pair-activation-to-drain"
    }
}

code_cli_full_pair_adoption_to_writer = code_cli_full_pair_adoption -> code_cli_transition_writer "Adopts the journal under the PID-preserving successor generation fence" {
    properties {
        "cascade.semanticId" "relationship.code-cli-full-pair-adoption-to-writer"
    }
}

code_cli_full_pair_completion_to_observer = code_cli_full_pair_completion -> code_cli_observe_pair "Consumes the retained observer's independent verdict for both live exec generations, including installed-package activations" {
    properties {
        "cascade.semanticId" "relationship.code-cli-full-pair-completion-to-observer"
    }
}

code_cli_full_pair_completion_to_writer = code_cli_full_pair_completion -> code_cli_transition_writer "Persists ready and verified receipts before admission completion" {
    properties {
        "cascade.semanticId" "relationship.code-cli-full-pair-completion-to-writer"
    }
}

code_cli_full_pair_completion_to_ack = code_cli_full_pair_completion -> code_cli_admission_ack "Acknowledges only the generation-bound verified worker" {
    properties {
        "cascade.semanticId" "relationship.code-cli-full-pair-completion-to-ack"
    }
}

code_cli_full_pair_completion_to_successor_status = code_cli_full_pair_completion -> code_cli_successor_status "Publishes the admitted pair generation for bounded health joining" {
    properties {
        "cascade.semanticId" "relationship.code-cli-full-pair-completion-to-successor-status"
    }
}

code_cli_worker_to_admission_request = code_cli_worker -> code_cli_admission_request "Reports exact worker generation on the control channel" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-admission-request"
    }
}

code_cli_launcher_to_admission_ack = code_cli_launcher -> code_cli_admission_ack "Emits current-owner verdict after host observation" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-admission-ack"
    }
}

code_cli_worker_to_admission_parser = code_cli_worker -> code_cli_admission_parser "Validates one bounded acknowledgement" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-admission-parser"
    }
}

code_cli_admission_parser_to_gate = code_cli_admission_parser -> code_cli_admission_gate "Opens only the current process-local gate" {
    properties {
        "cascade.semanticId" "relationship.code-cli-admission-parser-to-gate"
    }
}

code_cli_worker_to_admission_gate = code_cli_worker -> code_cli_admission_gate "Defers HTTP mutation and background lanes until admitted" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-admission-gate"
    }
}

code_cli_main_to_code_cli_runtime_authority = code_cli_main -> code_cli_runtime_authority "Dispatches reviewed runtime bootstrap" {
    properties {
        "cascade.semanticId" "relationship.code-cli-main-to-runtime-authority"
    }
}

code_cli_launcher_to_code_cli_validate_runtime = code_cli_launcher -> code_cli_validate_runtime "Revalidates authority before spawn" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-validate-runtime"
    }
}

code_cli_worker_to_code_cli_loaded_runtime = code_cli_worker -> code_cli_loaded_runtime "Measures imported runtime identity" {
    properties {
        "cascade.semanticId" "relationship.code-cli-worker-to-loaded-runtime"
    }
}

code_cli_loaded_runtime_to_code_cli_status = code_cli_loaded_runtime -> code_cli_status "Supplies process-local readiness evidence" {
    properties {
        "cascade.semanticId" "relationship.code-cli-loaded-runtime-to-status"
    }
}

code_cli_launcher_to_code_cli_host_verify_runtime = code_cli_launcher -> code_cli_host_verify_runtime "Independently verifies the spawned child" {
    properties {
        "cascade.semanticId" "relationship.code-cli-launcher-to-host-verify-runtime"
    }
}

code_cli_loaded_runtime_to_code_cli_host_verify_runtime = code_cli_loaded_runtime -> code_cli_host_verify_runtime "Reports loaded origins and process evidence" {
    properties {
        "cascade.semanticId" "relationship.code-cli-loaded-runtime-to-host-verify-runtime"
    }
}

code_cli_host_verify_runtime_to_code_cli_status = code_cli_host_verify_runtime -> code_cli_status "Publishes host-verified identity" {
    properties {
        "cascade.semanticId" "relationship.code-cli-host-verify-runtime-to-status"
    }
}

code_cli_status_to_code_cli_current_runtime = code_cli_status -> code_cli_current_runtime "Supplies the launcher-verified receipt for fresh inspection" {
    properties {
        "cascade.semanticId" "relationship.code-cli-status-to-current-runtime"
    }
}

code_watchdog_postcheck_to_code_cli_current_runtime = code_watchdog_postcheck -> code_cli_current_runtime "Requires current loaded-runtime evidence before incident closeout" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-postcheck-to-current-runtime"
    }
}

code_cli_drain_to_code_agent_cancel = code_cli_drain -> code_agent_cancel "Cancels live provider turns" {
    properties {
        "cascade.semanticId" "relationship.code-cli-drain-to-code-agent-cancel"
    }
}

code_dashboard_recovery = element "board_recovery_projection" "Function" "Projects the published primary entry into the compatible board summary and additive version metadata." {
    properties {
        "cascade.semanticId" "element.code.dashboard.recovery"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/recovery_progress.py"
        "cascade.sourceSymbol" "board_recovery_projection"
    }
}

code_dashboard_incidents = element "read_recovery_progress" "Function" "Reads revision-bound immutable work pages with no-follow opens and aggregate source, row and response ceilings." {
    properties {
        "cascade.semanticId" "element.code.dashboard.incidents"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/recovery_progress.py"
        "cascade.sourceSymbol" "read_recovery_progress"
    }
}

code_dashboard_chat_get = element "handle_get_chat" "Function" "Returns the bounded latest-window compatibility array with continuation and completeness headers." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.get"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/sidecar_routes.py"
        "cascade.sourceSymbol" "handle_get_chat"
    }
}

code_dashboard_chat_read = element "read_messages" "Function" "Reads authoritative JSONL only for explicit writer-side sync and compatibility helpers, never from GET." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.read"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "read_messages"
    }
}

code_dashboard_chat_page = element "read_transcript_page" "Function" "Reads incarnation-bound immutable pages with row, aggregate source and serialized response ceilings." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.page"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/transcript_pages.py"
        "cascade.sourceSymbol" "read_transcript_page"
    }
}

code_dashboard_transcript_get = element "handle_get_transcript" "Function" "Validates versioned page and detail queries and returns typed invalid, restart or pending errors." {
    properties {
        "cascade.semanticId" "element.code.dashboard.transcript.get"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/sidecar_routes.py"
        "cascade.sourceSymbol" "handle_get_transcript"
    }
}

code_dashboard_chat_publish = element "publish_transcript_projection" "Function" "Publishes committed offset rows as content-addressed pages and atomically advances the graph pointer." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.publish"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/transcript_pages.py"
        "cascade.sourceSymbol" "publish_transcript_projection"
    }
}

code_dashboard_chat_detail = element "read_transcript_detail" "Function" "Reads one graph/incarnation/message/digest-bound UTF-8 detail chunk without scanning JSONL." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.detail"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/transcript_pages.py"
        "cascade.sourceSymbol" "read_transcript_detail"
    }
}

code_dashboard_chat_append = element "append_transcript_message" "Function" "Appends an exact JSONL line through a durable intent and commits its unique source/message offset after fsync." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.append"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "append_transcript_message"
    }
}

code_dashboard_chat_fence = element "graph_transcript_fence" "Function" "Bounds graph thread and process-fence acquisition by the caller's deadline; an admitted lock-file open remains a filesystem baseline." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.fence"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "graph_transcript_fence"
    }
}

code_dashboard_chat_source_fence = element "fenced_transcript_source_acknowledgement" "Function" "Yields complete current source-key routing under the deadline-bound graph fence without schema creation, repair, import or projection work." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.source-fence"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "fenced_transcript_source_acknowledgement"
    }
}

code_dashboard_chat_index = element "_connect_index" "Function" "Opens the writer-only SQLite append, rewrite and move intent index, refreshing each schema wait from the remaining caller deadline." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.index"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "_connect_index"
    }
}

code_dashboard_chat_existing_index = element "_connect_existing_index" "Function" "Opens only an existing compatible transcript index read-only and refreshes every schema and routing query from the caller's remaining deadline." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.existing-index"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "_connect_existing_index"
    }
}

code_dashboard_chat_rewrite = element "_rewrite_messages" "Function" "Journals exact replacement bytes and a retry-stable incarnation, fsyncs JSONL, then rebuilds message and source-key offsets." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.rewrite"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "_rewrite_messages"
    }
}

code_dashboard_chat_move = element "move_transcript_room" "Function" "Journals and verifies a durable room copy, then switches routing and installs one retry-stable incarnation under the graph fence." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.move"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "move_transcript_room"
    }
}

code_dashboard_chat_resume_move = element "resume_transcript_room_move" "Function" "Verifies the journaled destination after terminal owner removal, completes the retained index transition, and republishes the destination incarnation." {
    properties {
        "cascade.semanticId" "element.code.dashboard.chat.resume-move"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/chat_store.py"
        "cascade.sourceSymbol" "resume_transcript_room_move"
    }
}

code_dashboard_recovery_milestone = element "append_committed_recovery_receipt" "Function" "Routes one safe committed receipt and carries the caller's remaining deadline through append and current fenced acknowledgement." {
    properties {
        "cascade.semanticId" "element.code.dashboard.recovery-milestone"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/recovery_milestones.py"
        "cascade.sourceSymbol" "append_committed_recovery_receipt"
    }
}

code_dashboard_transcript = element "append_planning_turn_to_chat" "Function" "Mirrors authored planning blockers and bounded provider failures with checkpoint lineage, ordinal and durable message identity." {
    properties {
        "cascade.semanticId" "element.code.dashboard.transcript"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/planning_transcript.py"
        "cascade.sourceSymbol" "append_planning_turn_to_chat"
    }
}

code_dashboard_backfill = element "sync_planning_transcript_to_chat" "Function" "Replays checkpointed role identities on explicit writer sync, repairs confirmed obsolete dependency diagnostics, and labels ambiguous legacy author/body matches." {
    properties {
        "cascade.semanticId" "element.code.dashboard.backfill"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/planning_transcript.py"
        "cascade.sourceSymbol" "sync_planning_transcript_to_chat"
    }
}

code_task_ack = element "acknowledge_team_recovery" "Function" "Commits matching owner acknowledgements in the action ledger." {
    properties {
        "cascade.semanticId" "element.code.task.ack"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "acknowledge_team_recovery"
    }
}

code_task_claim = element "_claim_resume_attempt" "Function" "Atomically appends an attempt and claim under the lifecycle lock." {
    properties {
        "cascade.semanticId" "element.code.task.claim"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "_claim_resume_attempt"
    }
}

code_task_finalize = element "finalize_attempt" "Function" "Persists attempt outcome, recovery state and claim release." {
    properties {
        "cascade.semanticId" "element.code.task.finalize"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "finalize_attempt"
    }
}

code_task_action_checkpoint = element "record_action_checkpoint" "Function" "Persists an idempotent checkpoint for one action attempt." {
    properties {
        "cascade.semanticId" "element.code.task.action-checkpoint"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "record_action_checkpoint"
    }
}

code_task_transition_receipt = element "_append_action_transition" "Function" "Append a generation and attempt-bound v1 transition receipt inside the authoritative action commit." {
    properties {
        "cascade.semanticId" "element.code.task.transition-receipt"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "_append_action_transition"
    }
}

code_task_execution_start = element "_record_execution_start" "Function" "Commit execution-start evidence after preflight and before entering the long executor." {
    properties {
        "cascade.semanticId" "element.code.task.execution-start"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "_record_execution_start"
    }
}

code_task_transition_notify = element "_notify_transition" "Function" "Best-effort after-lock handoff of a committed action receipt and snapshot." {
    properties {
        "cascade.semanticId" "element.code.task.transition-notify"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "_notify_transition"
    }
}

code_workspace_invoke = element "_invoke_role_turn" "Function" "Refresh Task playbooks and mirror planning transcripts. Queue a local follow-up when the Lead finishes integration review." {
    properties {
        "cascade.semanticId" "element.code.workspace.invoke"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_invoke_role_turn"
    }
}

code_workspace_handoffs = element "deliver_planning_handoffs" "Function" "Wait for planning ownership to release. Dispatch eligible follow-ups and revisit the integrated Feature." {
    properties {
        "cascade.semanticId" "element.code.workspace.handoffs"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "deliver_planning_handoffs"
    }
}

code_workspace_owner_live = element "graph_turn_owner_is_live" "Function" "Observes admitted turns, unfinished queue work and graph locks. Admission keeps a same-thread Lead review visible through turn exit." {
    properties {
        "cascade.semanticId" "element.code.workspace.owner.live"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "graph_turn_owner_is_live"
    }
}

code_workspace_queue_kickoff = element "kickoff_graph_queue_event" "Function" "Wake the Feature queue after validated Task handoff on checkpoint completion or startup. Schedule delivery when queue size differs from the cursor, including recreated queues." {
    properties {
        "cascade.semanticId" "element.code.workspace.queue-kickoff"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "kickoff_graph_queue_event"
    }
}

code_boss_feature_to_handoff = code_boss_feature -> code_boss_feature_handoff "Waits for the final review to finish" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-to-handoff"
    }
}

code_boss_feature_to_owner_live = code_boss_feature -> code_workspace_owner_live "Waits for the Lead to finish before Feature closeout" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-to-owner-live"
    }
}

code_epic_review_repair_request_to_owner_live = code_epic_review_repair_request -> code_workspace_owner_live "Defers to a live Feature graph owner" {
    properties {
        "cascade.semanticId" "relationship.code-epic-review-repair-request-to-owner-live"
    }
}

code_epic_review_repair_request_to_queue_kickoff = code_epic_review_repair_request -> code_workspace_queue_kickoff "Schedules the already-durable event after admission" {
    properties {
        "cascade.semanticId" "relationship.code-epic-review-repair-request-to-queue-kickoff"
    }
}

code_workspace_dependency_planning = element "submit_dependency_planning" "Function" "Report queue admission or refusal and pass the action receipt to the graph worker." {
    properties {
        "cascade.semanticId" "element.code.workspace.dependency-planning"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "submit_dependency_planning"
    }
}
code_workspace_kickoff_live = element "_run_kickoff" "Function" "Under the graph lock skip existing receipts and persist the dependency receipt after successful handoff. Recovered Tasks use the same background queue as ordinary dispatch." {
    properties {
        "cascade.semanticId" "element.code.workspace.kickoff-live"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_run_kickoff"
    }
}

code_workspace_live_begin = element "begin_live_observation" "Function" "Registers exact invocation or executor identity with a maximum 30-second validity." {
    properties {
        "cascade.semanticId" "element.code.workspace.live-begin"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/recovery_progress/live.py"
        "cascade.sourceSymbol" "begin_live_observation"
    }
}

code_workspace_live_refresh = element "refresh_live_observation" "Function" "Refreshes only a matching registered token while process identity and claim validity remain current." {
    properties {
        "cascade.semanticId" "element.code.workspace.live-refresh"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/recovery_progress/live.py"
        "cascade.sourceSymbol" "refresh_live_observation"
    }
}

code_task_executor_live_identity = element "_executor_live_identity" "Function" "Projects the durable action generation and exact attempt/claim for executor observation." {
    properties {
        "cascade.semanticId" "element.code.task.executor-live-identity"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "_executor_live_identity"
    }
}

dashboard_incidents_to_dashboard_recovery = code_dashboard_incidents -> code_dashboard_recovery "Projects the exact published primary into board compatibility fields" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-incidents-to-dashboard-recovery"
    }
}

dashboard_router_to_progress_reader = code_dashboard_router -> code_dashboard_incidents "Dispatches bounded recovery progress reads" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-router-to-progress-reader"
    }
}

dashboard_progress_ui_to_router = code_dashboard_progress_ui -> code_dashboard_router "Requests bounded revision-bound recovery pages" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-progress-ui-to-router"
    }
}

dashboard_render_to_progress_ui = code_dashboard_render -> code_dashboard_progress_ui "Serves the persistent current-progress presentation" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-render-to-progress-ui"
    }
}

dashboard_render_to_transcript_ui = code_dashboard_render -> code_dashboard_transcript_ui "Serves the durable Historical transcript presentation" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-render-to-transcript-ui"
    }
}

dashboard_transcript_ui_to_router = code_dashboard_transcript_ui -> code_dashboard_router "Requests bounded versioned page and detail reads" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-transcript-ui-to-router"
    }
}

dashboard_recovery_to_progress_contract = code_dashboard_recovery -> code_dashboard_progress_contract "Shares the safe current presentation vocabulary without treating coarse routing as execution proof" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-recovery-to-progress-contract"
    }
}

dashboard_router_to_dashboard_chat_get = code_dashboard_router -> code_dashboard_chat_get "Dispatches chat reads" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-router-to-dashboard-chat-get"
    }
}

dashboard_router_to_dashboard_transcript_get = code_dashboard_router -> code_dashboard_transcript_get "Dispatches versioned transcript page and detail reads" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-router-to-dashboard-transcript-get"
    }
}

dashboard_chat_get_to_dashboard_chat_page = code_dashboard_chat_get -> code_dashboard_chat_page "Reads the bounded latest transcript window" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-get-to-dashboard-chat-page"
    }
}

dashboard_transcript_get_to_dashboard_chat_page = code_dashboard_transcript_get -> code_dashboard_chat_page "Reads bounded immutable transcript pages" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-transcript-get-to-dashboard-chat-page"
    }
}

dashboard_transcript_get_to_dashboard_chat_detail = code_dashboard_transcript_get -> code_dashboard_chat_detail "Reads one immutable oversized-message chunk" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-transcript-get-to-dashboard-chat-detail"
    }
}

dashboard_chat_append_to_publish = code_dashboard_chat_append -> code_dashboard_chat_publish "Publishes committed append offsets for bounded readers" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-append-to-publish"
    }
}

dashboard_transcript_to_dashboard_chat_append = code_dashboard_transcript -> code_dashboard_chat_append "Appends each presentable message" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-transcript-to-dashboard-chat-append"
    }
}

dashboard_recovery_milestone_to_chat_append = code_dashboard_recovery_milestone -> code_dashboard_chat_append "Appends the receipt-keyed recovery line through the durable graph fence" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-recovery-milestone-to-chat-append"
    }
}

dashboard_recovery_milestone_to_chat_source_fence = code_dashboard_recovery_milestone -> code_dashboard_chat_source_fence "Rereads current durable routing within the same remaining deadline" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-recovery-milestone-to-chat-source-fence"
    }
}

dashboard_recovery_milestone_to_workspace_owner = code_dashboard_recovery_milestone -> code_workspace_doc_owner "Resolves Task receipts to their owning Feature room across registered roots" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-recovery-milestone-to-workspace-owner"
    }
}

task_transition_notify_to_progress_publish = code_task_transition_notify -> code_watchdog_progress_publish "Appends and projects the committed receipt after source-lock release" {
    properties {
        "cascade.semanticId" "relationship.code-task-transition-notify-to-progress-publish"
    }
}

watchdog_transition_notify_to_progress_publish = code_watchdog_transition_notify -> code_watchdog_progress_publish "Appends and projects the committed incident receipt after source-lock release" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-transition-notify-to-progress-publish"
    }
}

watchdog_progress_publish_to_recovery_milestone = code_watchdog_progress_publish -> code_dashboard_recovery_milestone "Commits the transcript event before publishing its reference" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-progress-publish-to-recovery-milestone"
    }
}

watchdog_progress_publish_to_milestone_upsert = code_watchdog_progress_publish -> code_watchdog_milestone_upsert "Persists the durable acknowledgement inside the fast-path transaction" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-progress-publish-to-milestone-upsert"
    }
}

watchdog_progress_drain_to_milestone_upsert = code_watchdog_progress_drain -> code_watchdog_milestone_upsert "Persists each replayed durable acknowledgement" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-progress-drain-to-milestone-upsert"
    }
}

watchdog_milestone_record_to_milestone_upsert = code_watchdog_milestone_record -> code_watchdog_milestone_upsert "Validates current fenced routing before updating the durable mapping" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-milestone-record-to-milestone-upsert"
    }
}

watchdog_milestone_upsert_to_chat_source_fence = code_watchdog_milestone_upsert -> code_dashboard_chat_source_fence "Retains authoritative routing fence through the publisher commit" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-milestone-upsert-to-chat-source-fence"
    }
}

dashboard_chat_source_fence_to_fence = code_dashboard_chat_source_fence -> code_dashboard_chat_fence "Serializes source routing with append, rewrite and room movement" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-source-fence-to-fence"
    }
}

dashboard_chat_source_fence_to_existing_index = code_dashboard_chat_source_fence -> code_dashboard_chat_existing_index "Reads complete intent-free source-key routing without schema initialization" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-source-fence-to-existing-index"
    }
}

dashboard_chat_append_to_fence = code_dashboard_chat_append -> code_dashboard_chat_fence "Fences append and exact-tail repair across processes" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-append-to-fence"
    }
}

dashboard_chat_append_to_index = code_dashboard_chat_append -> code_dashboard_chat_index "Commits intent, uniqueness and byte offsets around JSONL fsync" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-append-to-index"
    }
}

dashboard_chat_rewrite_to_fence = code_dashboard_chat_rewrite -> code_dashboard_chat_fence "Fences rollback and legacy-label rewrites across processes" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-rewrite-to-fence"
    }
}

dashboard_chat_rewrite_to_index = code_dashboard_chat_rewrite -> code_dashboard_chat_index "Persists rewrite intent, advances incarnation and rebuilds durable source-key offsets" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-rewrite-to-index"
    }
}

dashboard_chat_rewrite_to_publish = code_dashboard_chat_rewrite -> code_dashboard_chat_publish "Invalidates the old pointer and republishes the committed replacement incarnation" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-rewrite-to-publish"
    }
}

dashboard_chat_move_to_fence = code_dashboard_chat_move -> code_dashboard_chat_fence "Fences room copy and owner switch" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-move-to-fence"
    }
}

dashboard_chat_move_to_index = code_dashboard_chat_move -> code_dashboard_chat_index "Changes incarnation and rebuilds committed offsets" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-move-to-index"
    }
}

dashboard_chat_move_to_publish = code_dashboard_chat_move -> code_dashboard_chat_publish "Invalidates the moving incarnation and republishes the committed destination" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-move-to-publish"
    }
}

dashboard_chat_resume_move_to_fence = code_dashboard_chat_resume_move -> code_dashboard_chat_fence "Fences terminal move recovery against transcript writers" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-resume-move-to-fence"
    }
}

dashboard_chat_resume_move_to_index = code_dashboard_chat_resume_move -> code_dashboard_chat_index "Completes the retained move intent and rebuilt offsets" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-resume-move-to-index"
    }
}

dashboard_chat_resume_move_to_publish = code_dashboard_chat_resume_move -> code_dashboard_chat_publish "Publishes the recovered destination incarnation" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-chat-resume-move-to-publish"
    }
}

workspace_create_to_dashboard_chat_move = code_workspace_create -> code_dashboard_chat_move "Copies committed room history and publishes its new registered owner" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-create-to-dashboard-chat-move"
    }
}

workspace_retire_to_collaboration_preserve = code_workspace_retire -> code_collaboration_preserve "Transfers team and child Feature threads before checkout removal" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retire-to-collaboration-preserve"
    }
}

workspace_retire_to_dashboard_chat_move = code_workspace_retire -> code_dashboard_chat_move "Moves history to the surviving owner while retiring the registered checkout" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retire-to-dashboard-chat-move"
    }
}

workspace_retire_to_dashboard_chat_resume_move = code_workspace_retire -> code_dashboard_chat_resume_move "Resumes the journaled room move when terminal owner removal already completed" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retire-to-dashboard-chat-resume-move"
    }
}

dashboard_backfill_to_dashboard_chat_read = code_dashboard_backfill -> code_dashboard_chat_read "Reads existing rows only to identify explicitly ambiguous legacy matches" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-backfill-to-dashboard-chat-read"
    }
}

dashboard_backfill_to_dashboard_chat_append = code_dashboard_backfill -> code_dashboard_chat_append "Replays each stable checkpoint message identity" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-backfill-to-dashboard-chat-append"
    }
}

workspace_invoke_to_dashboard_transcript = code_workspace_invoke -> code_dashboard_transcript "Mirrors messages after graph return" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-invoke-to-dashboard-transcript"
    }
}

workspace_kickoff_live_to_live_begin = code_workspace_kickoff_live -> code_workspace_live_begin "Registers begin/end around the admitted graph call" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-kickoff-live-to-live-begin"
    }
}

workspace_live_refresh_to_live_begin = code_workspace_live_refresh -> code_workspace_live_begin "Matches the registered token and process generation" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-live-refresh-to-live-begin"
    }
}

task_actions_to_task_claim = code_task_actions -> code_task_claim "Claims before executor entry" {
    properties {
        "cascade.semanticId" "relationship.code-task-actions-to-task-claim"
    }
}

task_actions_to_task_finalize = code_task_actions -> code_task_finalize "Records executor outcome" {
    properties {
        "cascade.semanticId" "relationship.code-task-actions-to-task-finalize"
    }
}

task_actions_to_execution_start = code_task_actions -> code_task_execution_start "Commits start after successful preflight" {
    properties {
        "cascade.semanticId" "relationship.code-task-actions-to-execution-start"
    }
}

task_actions_to_executor_live_identity = code_task_actions -> code_task_executor_live_identity "Projects the exact admitted attempt before executor entry" {
    properties {
        "cascade.semanticId" "relationship.code-task-actions-to-executor-live-identity"
    }
}

task_executor_live_identity_to_live_begin = code_task_executor_live_identity -> code_workspace_live_begin "Registers the process-bound executor token" {
    properties {
        "cascade.semanticId" "relationship.code-task-executor-live-identity-to-workspace-live-begin"
    }
}

task_execution_start_to_transition_receipt = code_task_execution_start -> code_task_transition_receipt "Appends the pre-executor receipt" {
    properties {
        "cascade.semanticId" "relationship.code-task-execution-start-to-transition-receipt"
    }
}

task_transition_receipt_to_notify = code_task_transition_receipt -> code_task_transition_notify "Hands off committed receipt after lock release" {
    properties {
        "cascade.semanticId" "relationship.code-task-transition-receipt-to-notify"
    }
}

watchdog_incident_record_to_transition_receipt = code_watchdog_incident_record -> code_watchdog_transition_receipt "Enriches ordered stages with v1 source identity" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-incident-record-to-transition-receipt"
    }
}

watchdog_result_to_transition_notify = code_watchdog_result -> code_watchdog_transition_notify "Notifies only after the incident replacement commits" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-result-to-transition-notify"
    }
}

// Review observation and graph queue eligibility.

code_workspace_delivery = element "deliver_queue_kickoffs" "Function" "Deliver unread queue events. Remind an idle Architect once per unresolved Task review and surface a second missing decision on the board." {
    properties {
        "cascade.semanticId" "element.code.workspace.delivery"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "deliver_queue_kickoffs"
    }
}

code_workspace_inflight_turn = element "_graph_has_inflight_turn" "Function" "Recognizes a pending first planning node with saved human or event input and a trailing tool result, even after queue consumption." {
    properties {
        "cascade.semanticId" "element.code.workspace.inflight-turn"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_graph_has_inflight_turn"
    }
}

code_workspace_resume = element "resume_inflight_graphs" "Function" "Resume operator answers and interrupted turns, including first planning turns with saved input and tool output before a role reply. Skip idle completed Features under completed Epics with no pending recovery, actionable delivery or queued bytes." {
    properties {
        "cascade.semanticId" "element.code.workspace.resume"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "resume_inflight_graphs"
    }
}

code_workspace_queue_ahead = element "_queue_is_ahead" "Function" "Checks queue bytes before graph access. Empty queues bypass the checkpoint and nonempty changed sizes detect unread or recreated queues." {
    properties {
        "cascade.semanticId" "element.code.workspace.queue-ahead"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_queue_is_ahead"
    }
}

code_workspace_schedule = element "_schedule_queue_delivery" "Function" "Coalesce delivery into the process-local queue worker under graph ownership." {
    properties {
        "cascade.semanticId" "element.code.workspace.schedule"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_schedule_queue_delivery"
    }
}

code_workspace_delivery_locked = element "_run_queue_delivery_locked" "Function" "Resume a pending checkpoint under the graph lock. Consume its Task resume notice once. Keep repair input queued while the parent owns the shared turn. Recheck retained owners, deliver FeatureReviewConflict to the Lead, consume generic traffic for idle owners and isolate operator answers." {
    properties {
        "cascade.semanticId" "element.code.workspace.delivery-locked"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_run_queue_delivery_locked"
    }
}

code_workspace_retained_features = element "_retained_feature_deliveries" "Function" "Batches nonterminal completed Feature delivery projections against the existing merged board, optionally limited to owners with queued bytes." {
    properties {
        "cascade.semanticId" "element.code.workspace.retained-features"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_retained_feature_deliveries"
    }
}

code_workspace_retained_feature = element "_retained_feature_delivery" "Function" "Read the shared nonterminal delivery phase that retains a completed Feature graph without granting repair authority." {
    properties {
        "cascade.semanticId" "element.code.workspace.retained-feature-delivery"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_retained_feature_delivery"
    }
}

code_watchdog_review_interval = element "review_poll_interval" "Function" "Pending CI on a PR or its merge commit gets five minutes even after merge. Outages get ten minutes and settled reviews thirty, subject to workload and slower configuration." {
    properties {
        "cascade.semanticId" "element.code.watchdog.review-interval"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "review_poll_interval"
    }
}

code_watchdog_wake_selected_review = element "wake_selected_review" "Function" "Checks the registered review and routes its observed merge to the owning controller. Epic completion skips Feature reconciliation." {
    properties {
        "cascade.semanticId" "element.code.watchdog.wake-selected-review"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/automation.py"
        "cascade.sourceSymbol" "wake_selected_review"
    }
}

code_watchdog_local_features = element "unpublished_features" "Function" "Select active Features with finished Tasks and no registered review when a full sweep is not due." {
    properties {
        "cascade.semanticId" "element.code.watchdog.local-features"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/automation.py"
        "cascade.sourceSymbol" "unpublished_features"
    }
}

code_watchdog_poll_reviews = element "poll_reviews" "Function" "Combine local candidates and due PRs into one completion pass. Only due PRs enter remote health checks. Skip the second dispatch pass on idle ticks." {
    properties {
        "cascade.semanticId" "element.code.watchdog.poll-reviews"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/automation.py"
        "cascade.sourceSymbol" "poll_reviews"
    }
}

code_watchdog_due_reviews = element "_due_reviews" "Function" "Probes Git heads together each tick while an Epic PR is open. A target change wakes the affected review and schedules one follow-up if the forge still reports it open." {
    properties {
        "cascade.semanticId" "element.code.watchdog.due-reviews"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/automation.py"
        "cascade.sourceSymbol" "_due_reviews"
    }
}

code_watchdog_review_health = element "reconcile_open_review_health" "Function" "Rotates due reviews. Pending push checks use the verification slot even after Epic completion. Routes confirmed conflicts and mandatory failures to the accountable team. A manual recheck selects one registered owner." {
    properties {
        "cascade.semanticId" "element.code.watchdog.review-health"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "reconcile_open_review_health"
    }
}

code_watchdog_conflict_notice = element "_notify_feature_conflict" "Function" "Send one FeatureReviewConflict per open PR and published commit pair to the retained Lead when repair cannot start. The durable queue survives restart and grants no publication authority." {
    properties {
        "cascade.semanticId" "element.code.watchdog.conflict-notice"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "_notify_feature_conflict"
    }
}

code_watchdog_actionable_review = element "_route_actionable_review_health" "Function" "Dispatch normalized Epic conflicts or mandatory failures to exact trunk admission; bind Feature check-run, feedback or conflict identity to the durable Feature repair action." {
    properties {
        "cascade.semanticId" "element.code.watchdog.actionable-review-health"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "_route_actionable_review_health"
    }
}

code_watchdog_epic_conflict = element "_route_epic_repair" "Function" "Keep one Epic owner on the open PR as the target advances. Confirm the registered checkout and current branches before continuing the merge or routing a failed check." {
    properties {
        "cascade.semanticId" "element.code.watchdog.epic-conflict"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "_route_epic_repair"
    }
}

code_watchdog_merged_outcome = element "_merged_health_outcome" "Function" "Projects the persisted acceptance prerequisite before retiring merged review work." {
    properties {
        "cascade.semanticId" "element.code.watchdog.merged-outcome"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "_merged_health_outcome"
    }
}

code_watchdog_accepted_review = element "_reconcile_accepted_review_health" "Function" "Finish Feature integration without branch CI. Track the exact product merge check independently of Epic completion and local sync." {
    properties {
        "cascade.semanticId" "element.code.watchdog.accepted-review-health"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "_reconcile_accepted_review_health"
    }
}

code_watchdog_review_token = element "review_recheck_token" "Function" "Binds the displayed review URL, forge, branches, heads and registry revision for comparison on explicit recheck." {
    properties {
        "cascade.semanticId" "element.code.watchdog.review-token"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "review_recheck_token"
    }
}

code_watchdog_health_to_review_token = code_watchdog_review_health -> code_watchdog_review_token "Rejects a stale displayed observation before querying the host" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-health-to-review-token"
    }
}

code_watchdog_request_review_merge = element "request_review_merge" "Function" "Match registered generation and live heads, check delivery and observe unresolved submissions." {
    properties {
        "cascade.semanticId" "element.code.watchdog.request-review-merge"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "request_review_merge"
    }
}

code_watchdog_persist_merge_attempt = element "persist_merge_attempt" "Function" "Fence registry changes and atomically claim or settle the generation receipt under the registry lock." {
    properties {
        "cascade.semanticId" "element.code.watchdog.persist-merge-attempt"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "persist_merge_attempt"
    }
}

code_watchdog_conditional_merge_adapter = element "conditional_merge_adapter" "Function" "Reject GitHub and GitLab source-only guards because the destination can change." {
    properties {
        "cascade.semanticId" "element.code.watchdog.conditional-merge-adapter"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "conditional_merge_adapter"
    }
}

code_watchdog_submit_guarded_merge = element "submit_guarded_merge" "Function" "Dispatch a built-in conditional operation outside the registry lock when available." {
    properties {
        "cascade.semanticId" "element.code.watchdog.submit-guarded-merge"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "submit_guarded_merge"
    }
}

code_watchdog_review_snapshot = element "merge_request_snapshot" "Function" "Read PR identity, current branches and required checks. A lagging GitHub base can still reveal a conflict or a failing job on the current Epic PR source." {
    properties {
        "cascade.semanticId" "element.code.watchdog.review-snapshot"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "merge_request_snapshot"
    }
}

code_watchdog_github_check_results = element "_github_check_results" "Function" "Bind producer, run and source to a terminal pass separately from normalized GitHub health." {
    properties {
        "cascade.semanticId" "element.code.watchdog.github-check-results"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "_github_check_results"
    }
}

code_watchdog_gitlab_evidence = element "_add_gitlab_review_evidence" "Function" "Separate actual pipeline and job passes from skipped jobs while binding the current source pipeline." {
    properties {
        "cascade.semanticId" "element.code.watchdog.gitlab-evidence"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "_add_gitlab_review_evidence"
    }
}

code_watchdog_check_state = element "_check_state" "Function" "Classifies ordinary health including neutral and skipped checks independently of mandatory pass evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.check-state"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "_check_state"
    }
}

code_watchdog_forge_pages = element "_paged_rows" "Function" "Read every explicit GitHub or GitLab result page through the scripted CLI transport; errors and the finite safety bound discard partial evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.forge-pages"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "_paged_rows"
    }
}

code_watchdog_post_merge_ci = element "_post_merge_ci" "Function" "Classifies project and forge requirements using exact product-trunk merge checks and fresh target evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.post-merge-ci"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "_post_merge_ci"
    }
}

code_watchdog_review_evidence_health = element "_review_health" "Function" "Classify normalized current-generation evidence as green, failed, pending, missing, stale, approval-only, actionable feedback, conflict, unavailable or terminal." {
    properties {
        "cascade.semanticId" "element.code.watchdog.review-evidence-health"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "_review_health"
    }
}

code_watchdog_review_evidence_record = element "record_feature_review_evidence" "Function" "Records bounded forge facts. For advanced open sources, verifies exact registered local heads and coordination content before refreshing evidence; merged sources retain native merge proof." {
    properties {
        "cascade.semanticId" "element.code.watchdog.review-evidence-record"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "record_feature_review_evidence"
    }
}

code_boss_review_pending = element "feature_review_pending" "Function" "Retain open reviews, publication windows and unverified external or repair delivery obligations even when the forge generation is closed." {
    properties {
        "cascade.semanticId" "element.code.boss.review-pending"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "feature_review_pending"
    }
}

workspace_delivery_to_queue_ahead = code_workspace_delivery -> code_workspace_queue_ahead "Inspects cursor only for nonempty queues" {
    properties {
        "cascade.semanticId" "relationship.workspace-delivery-to-queue-ahead"
    }
}

workspace_queue_kickoff_to_queue_ahead = code_workspace_queue_kickoff -> code_workspace_queue_ahead "Avoids opening checkpoints for empty queue wakeups" {
    properties {
        "cascade.semanticId" "relationship.workspace-queue-kickoff-to-queue-ahead"
    }
}

code_workspace_delivery_to_schedule = code_workspace_delivery -> code_workspace_schedule "Schedules unread queue delivery" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-delivery-to-schedule"
    }
}

code_workspace_delivery_to_retained_feature = code_workspace_delivery -> code_workspace_retained_features "Batches retained owners with nonempty queues" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-delivery-to-retained-feature"
    }
}

code_workspace_resume_to_retained_feature = code_workspace_resume -> code_workspace_retained_features "Rechecks retained ownership before restart eligibility" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-resume-to-retained-feature"
    }
}

code_workspace_locked_to_retained_feature = code_workspace_delivery_locked -> code_workspace_retained_feature "Rechecks the same eligibility under the graph lock" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-locked-to-retained-feature"
    }
}

code_workspace_retained_feature_to_delivery_view = code_workspace_retained_feature -> code_boss_delivery_view "Consumes the shared read-only Feature delivery projection" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retained-feature-to-delivery-view"
    }
}

code_workspace_descendant_proof_to_delivery_view = code_workspace_descendant_proof -> code_boss_delivery_view "Requires terminal current-generation delivery before persistence or removal" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-descendant-proof-to-delivery-view"
    }
}

workspace_resume_to_queue_ahead = code_workspace_resume -> code_workspace_queue_ahead "Checks unread input only after restart eligibility" {
    properties {
        "cascade.semanticId" "relationship.workspace-resume-to-queue-ahead"
    }
}

code_workspace_resume_to_schedule = code_workspace_resume -> code_workspace_schedule "Schedules interrupted or staged input replay" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-resume-to-schedule"
    }
}

code_workspace_schedule_to_locked = code_workspace_schedule -> code_workspace_delivery_locked "Runs the coalesced worker under its graph lock" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-schedule-to-locked"
    }
}

code_workspace_delivery_to_invoke = code_workspace_delivery_locked -> code_workspace_invoke "Stages durable input then invokes an eligible role turn" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-delivery-to-invoke"
    }
}

code_watchdog_poll_to_health = code_watchdog_poll_reviews -> code_watchdog_review_health "Rechecks current PR heads and mandatory checks on the workload-adjusted schedule" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-poll-to-health"
    }
}

code_watchdog_health_to_snapshot = code_watchdog_review_health -> code_watchdog_review_snapshot "Reads authoritative review identity, head, policy, check-generation and feedback facts before routing" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-health-to-snapshot"
    }
}

code_watchdog_snapshot_to_github_check_results = code_watchdog_review_snapshot -> code_watchdog_github_check_results "Collects check evidence through the GitHub adapter" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-snapshot-to-github-check-results"
    }
}

code_watchdog_github_check_results_to_check_state = code_watchdog_github_check_results -> code_watchdog_check_state "Normalizes result health from the forge status or conclusion" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-github-check-results-to-check-state"
    }
}

code_watchdog_snapshot_to_forge_pages = code_watchdog_review_snapshot -> code_watchdog_forge_pages "Reads all exact accepted-SHA check, status, pipeline and job pages" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-snapshot-to-forge-pages"
    }
}

code_watchdog_forge_pages_to_post_merge_ci = code_watchdog_forge_pages -> code_watchdog_post_merge_ci "Provides exact product-trunk check results or unavailable evidence" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-forge-pages-to-post-merge-ci"
    }
}

code_watchdog_post_merge_ci_to_record = code_watchdog_post_merge_ci -> code_watchdog_review_evidence_record "Persists the independent post-merge dimension under generation and evidence-revision fences" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-post-merge-ci-to-evidence-record"
    }
}

code_watchdog_health_to_evidence_record = code_watchdog_review_health -> code_watchdog_review_evidence_record "Persists bounded current evidence and eligible target refresh before routing the current record" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-health-to-evidence-record"
    }
}

code_watchdog_health_to_conflict_notice = code_watchdog_review_health -> code_watchdog_conflict_notice "Notify the Lead when a reported conflict cannot enter the repair workflow" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-health-to-conflict-notice"
    }
}

code_watchdog_conflict_notice_to_delivery = code_watchdog_conflict_notice -> code_workspace_delivery_locked "Stage the durable conflict event on the retained Feature graph through the ordinary queue" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-conflict-notice-to-delivery"
    }
}

code_watchdog_health_to_actionable_review = code_watchdog_review_health -> code_watchdog_actionable_review "Routes only failed checks, actionable feedback and confirmed conflicts using refreshed review identity" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-health-to-actionable-review"
    }
}

code_watchdog_merged_outcome_gate = code_watchdog_accepted_review -> code_watchdog_merged_outcome "Reports replay waits after reconciliation" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-merged-outcome-gate"
    }
}

code_watchdog_health_to_accepted_review = code_watchdog_review_health -> code_watchdog_accepted_review "Keeps accepted post-merge evidence in the bounded producer lane" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-health-to-accepted-review"
    }
}

code_boss_observations_apply = code_boss_reconcile -> code_boss_apply_observations "Read in four workers then recheck registry rows under the tracking lock" {
    properties {
        "cascade.semanticId" "relationship.code-boss-observations-apply"
    }
}

code_boss_apply_to_closed_target = code_boss_apply_observations -> code_boss_closed_target "Check the registered Epic target lifecycle before closed-review finalization" {
    properties {
        "cascade.semanticId" "relationship.code-boss-apply-to-closed-target"
    }
}

code_boss_close_inventory = code_boss_epic -> code_boss_reconcile "Persist human close scope and sweep the owned child inventory" {
    properties {
        "cascade.semanticId" "relationship.code-boss-close-inventory"
    }
}

code_watchdog_replay_accepted = code_watchdog_accepted_review -> code_boss_reconcile "Reuse the fenced observation and reconcile owned siblings" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-replay-accepted"
    }
}

code_boss_retire_request = code_boss_apply_observations -> code_feature_retire_obsolete "Check the original review before joining its repair generation" {
    properties {
        "cascade.semanticId" "relationship.code-boss-retire-request"
    }
}

code_feature_retire_fenced = code_feature_retire_obsolete -> code_feature_unexecuted_disposition "Retain passive evidence only after proving absence of authority and execution" {
    properties {
        "cascade.semanticId" "relationship.code-feature-retire-fenced"
    }
}

code_watchdog_accepted_review_to_snapshot = code_watchdog_accepted_review -> code_watchdog_review_snapshot "Refreshes accepted identity and reads merge checks only for product trunk" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-accepted-review-to-snapshot"
    }
}

code_watchdog_actionable_review_to_epic_conflict = code_watchdog_actionable_review -> code_watchdog_epic_conflict "Joins one registered Epic owner for conflicts and mandatory failures" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-actionable-review-to-epic-conflict"
    }
}

code_watchdog_actionable_review_to_feature_request = code_watchdog_actionable_review -> code_epic_review_repair_request "Joins the existing direct-parent Feature repair admission and single-writer gate" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-actionable-review-to-feature-request"
    }
}

code_watchdog_actionable_review_to_task_fence = code_watchdog_actionable_review -> code_task_upstream_review_fence "Publishes normalized blocker generation and exact review route without claiming downstream delivery" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-actionable-review-to-task-fence"
    }
}

code_watchdog_snapshot_to_evidence_health = code_watchdog_review_snapshot -> code_watchdog_review_evidence_health "Classifies only normalized evidence bound to the observed head pair" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-snapshot-to-review-evidence-health"
    }
}

code_boss_feature_to_pending = code_boss_feature -> code_boss_review_pending "Retains pending publication and review obligations" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-to-pending"
    }
}

code_approval_feature = element "approve_feature" "Function" "Checks authorization, sign-offs and model choices before launch. Names unavailable models by work item and role, including unfinished Tasks." {
    properties {
        "cascade.semanticId" "element.code.approval.feature"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/approvals.py"
        "cascade.sourceSymbol" "approve_feature"
    }
}

code_approval_epic_delivery = element "epic_delivery_status" "Function" "Share verified Epic merge status with dependent activation and cards. Preserve local promotion and exclude staged close documents." {
    properties {
        "cascade.semanticId" "element.code.approval.epic-delivery"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "epic_delivery_status"
    }
}

code_approval_epic = element "approve_epic_plan" "Function" "Preflight the current child set and record independent approvals. Report saved and remaining Features on interruption. Stamp the Epic last." {
    properties {
        "cascade.semanticId" "element.code.approval.epic"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/approvals.py"
        "cascade.sourceSymbol" "approve_epic_plan"
    }
}

code_approval_dependencies = element "evaluate_action_dependencies" "Function" "Refreshes the owning declaration and canonical dependency lifecycle evidence without trusting cached snapshots." {
    properties {
        "cascade.semanticId" "element.code.approval.dependencies"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/planning_action_dependencies.py"
        "cascade.sourceSymbol" "evaluate_action_dependencies"
    }
}

code_approval_eligibility = element "require_feature_approval_dependencies" "Function" "Allows only satisfied or legally incomplete predecessors and fences owner and declaration changes before individual approval writes." {
    properties {
        "cascade.semanticId" "element.code.approval.feature-dependency-eligibility"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/planning_action_dependencies.py"
        "cascade.sourceSymbol" "require_feature_approval_dependencies"
    }
}

code_approval_policy = element "feature_approval_dependencies_permitted" "Function" "Pure approval-only allowlist shared by the mutation boundary and read-only eligibility projection." {
    properties {
        "cascade.semanticId" "element.code.approval.feature-dependency-policy"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/planning_action_dependencies.py"
        "cascade.sourceSymbol" "feature_approval_dependencies_permitted"
    }
}

code_approval_strict = element "require_action_dependencies" "Function" "Refuses every unsatisfied or unknown dependency at strict planning boundaries." {
    properties {
        "cascade.semanticId" "element.code.approval.strict-dependencies"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/planning_action_dependencies.py"
        "cascade.sourceSymbol" "require_action_dependencies"
    }
}

code_approval_review = element "require_lifecycle_review_gate" "Function" "Checks exact architecture context and blocking comments at the lifecycle boundary." {
    properties {
        "cascade.semanticId" "element.code.approval.review"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/lifecycle_review_gate.py"
        "cascade.sourceSymbol" "require_lifecycle_review_gate"
    }
}

code_approval_save = element "_set_feature_approved" "Function" "Writes the initial approval timestamp and receipt. An ordinary active Feature keeps its original approval." {
    properties {
        "cascade.semanticId" "element.code.approval.save"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/approvals.py"
        "cascade.sourceSymbol" "_set_feature_approved"
    }
}

code_approval_reconcile = element "reconcile_approval_dispatch" "Function" "Uses Boss ordering and rechecks stack ancestry before repeating an unchanged dispatch refusal." {
    properties {
        "cascade.semanticId" "element.code.approval.reconcile"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/automation.py"
        "cascade.sourceSymbol" "reconcile_approval_dispatch"
    }
}

code_approval_result = element "_add_feature_approval_contract" "Function" "Reads matching receipt and current board lane after persistence, separating typed approval outcome from waiting or lifecycle admission without claiming provider execution." {
    properties {
        "cascade.semanticId" "element.code.approval.feature-result"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/approvals.py"
        "cascade.sourceSymbol" "_add_feature_approval_contract"
    }
}

code_approval_state = element "canonical_feature_approval_state" "Function" "Returns unapproved, approved, stale or unknown only after resolving the canonical Feature and matching receipt evidence." {
    properties {
        "cascade.semanticId" "element.code.approval.feature-state"
        "cascade.parent" "element.component.approval"
        "cascade.sourcePath" "cascade/approvals.py"
        "cascade.sourceSymbol" "canonical_feature_approval_state"
    }
}

code_feature_receipt_write = element "write_approval_evidence" "Function" "Saves scope or exact approval atomically and retains earlier decisions." {
    properties {
        "cascade.semanticId" "element.code.feature.receipt-write"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/readiness_evidence.py"
        "cascade.sourceSymbol" "write_approval_evidence"
    }
}

code_feature_receipt_read = element "approval_evidence" "Function" "Check scope before activation and return the original approval for the active Feature. Bind delivery acceptance to the exact source, merge and review URL." {
    properties {
        "cascade.semanticId" "element.code.feature.receipt-read"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/readiness_evidence.py"
        "cascade.sourceSymbol" "approval_evidence"
    }
}

code_feature_scope_body = element "_scope_body" "Function" "Select the signed backlog brief, excluding only recognized delegated planning sections outside code fences." {
    properties {
        "cascade.semanticId" "element.code.feature.scope-body"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/readiness_evidence.py"
        "cascade.sourceSymbol" "_scope_body"
    }
}

code_feature_revision = element "_revision" "Function" "Hashes the full plan or approved scope with dependency declarations and selection metadata. Ordinary scope delegates architecture planning and recognized diagram inventories. Unknown headings remain signed." {
    properties {
        "cascade.semanticId" "element.code.feature.approval-revision"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/readiness_evidence.py"
        "cascade.sourceSymbol" "_revision"
    }
}

code_feature_readiness = element "compute_feature_readiness" "Function" "Projects receipt-backed approval, predecessor eligibility and execution blockers. Closed-unmerged reviews remain pending for integration." {
    properties {
        "cascade.semanticId" "element.code.feature.readiness"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/readiness.py"
        "cascade.sourceSymbol" "compute_feature_readiness"
    }
}

code_feature_approval_eligibility = element "ApprovalEligibility" "Dataclass" "Carries approval-only eligibility, typed result, explanation and affected work IDs independently of execution blockers." {
    properties {
        "cascade.semanticId" "element.code.feature.approval-eligibility"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/readiness.py"
        "cascade.sourceSymbol" "ApprovalEligibility"
    }
}

code_http_approve_feature = element "WarRoomRequestHandler._handle_approve_feature" "Method" "Preserves the operator route boundary while serializing typed approval success, refusal and independent execution evidence." {
    properties {
        "cascade.semanticId" "element.code.http.approve-feature"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._handle_approve_feature"
    }
}

code_dashboard_feature_approve = element "featureApproveActionButton" "Function" "Loads and visibly presents the exact review tuple, submits it once through the bounded approval write, and renders typed outcomes with keyboard focus continuity." {
    properties {
        "cascade.semanticId" "element.code.dashboard.feature-approve"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "featureApproveActionButton"
    }
}

code_dashboard_feature_readiness_ui = element "appendFeatureReadinessUi" "Function" "Combines canonical readiness with the retained row-local Feature approval action across board row replacement." {
    properties {
        "cascade.semanticId" "element.code.dashboard.feature-readiness-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "appendFeatureReadinessUi"
    }
}

code_dashboard_feature_action_state = element "featureApprovalActionState" "Function" "Keeps one in-memory per-Feature pending, saved-awaiting-prerequisite, refused or transport-unconfirmed presentation while canonical board approval remains authoritative." {
    properties {
        "cascade.semanticId" "element.code.dashboard.feature-approval-state"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "featureApprovalActionState"
    }
}

code_dashboard_feature_readiness = element "feature_readiness_to_dict" "Function" "Serializes compatible execution readiness plus canonical approval state and approval-only eligibility without mutation." {
    properties {
        "cascade.semanticId" "element.code.dashboard.feature-readiness"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "feature_readiness_to_dict"
    }
}

rel_http_approval = war_room_http -> approval_component "Requests explicit approval" {
    properties {
        "cascade.semanticId" "relationship.http-approval"
    }
}

rel_approval_board = approval_component -> board_component "Commits owning timestamps" {
    properties {
        "cascade.semanticId" "relationship.approval-board"
    }
}

rel_approval_feature = approval_component -> feature_team "Records Feature approval before launch" {
    properties {
        "cascade.semanticId" "relationship.approval-feature"
    }
}

rel_approval_watchdog = approval_component -> watchdog_component "Requests existing gated reconciliation" {
    properties {
        "cascade.semanticId" "relationship.approval-watchdog"
    }
}

watchdog_checks_feature_planning_approval = watchdog_component -> feature_team "Checks the approved execution and routes work to the Feature team" {
    properties {
        "cascade.semanticId" "relationship.watchdog-checks-feature-planning-approval"
    }
}

rel_approval_agent = approval_component -> agent_component "Requires provider selection preflight" {
    properties {
        "cascade.semanticId" "relationship.approval-agent"
    }
}

rel_approval_workspace = approval_component -> workspace_component "Requires revision-pinned review context" {
    properties {
        "cascade.semanticId" "relationship.approval-workspace"
    }
}

rel_approval_feature_dependencies = code_approval_feature -> code_approval_eligibility "Requires approval-specific dependency eligibility and a pre-write declaration fence" {
    properties {
        "cascade.semanticId" "relationship.approval-feature-dependencies"
    }
}

rel_approval_eligibility_evaluation = code_approval_eligibility -> code_approval_dependencies "Refreshes canonical owner and dependency facts" {
    properties {
        "cascade.semanticId" "relationship.approval-eligibility-evaluation"
    }
}

rel_approval_eligibility_policy = code_approval_eligibility -> code_approval_policy "Applies the shared allowlist after refresh and fencing" {
    properties {
        "cascade.semanticId" "relationship.approval-eligibility-policy"
    }
}

rel_approval_epic_dependencies = code_approval_epic -> code_approval_strict "Keeps Epic plan approval on the satisfied-only dependency policy" {
    properties {
        "cascade.semanticId" "relationship.approval-epic-dependencies"
    }
}

rel_approval_strict_evaluation = code_approval_strict -> code_approval_dependencies "Refreshes canonical facts" {
    properties {
        "cascade.semanticId" "relationship.approval-strict-evaluation"
    }
}

rel_approval_feature_review = code_approval_feature -> code_approval_review "Checks review before persistence" {
    properties {
        "cascade.semanticId" "relationship.approval-feature-review"
    }
}

rel_approval_feature_save = code_approval_feature -> code_approval_save "Saves authorized scope" {
    properties {
        "cascade.semanticId" "relationship.approval-feature-save"
    }
}

rel_approval_epic_save = code_approval_epic -> code_approval_save "Saves reviewed children before Epic timestamp" {
    properties {
        "cascade.semanticId" "relationship.approval-epic-save"
    }
}

rel_approval_feature_reconcile = code_approval_feature -> code_approval_reconcile "Requests dispatch after persistence" {
    properties {
        "cascade.semanticId" "relationship.approval-feature-reconcile"
    }
}

rel_approval_feature_result = code_approval_feature -> code_approval_result "Returns receipt-backed approval separately from execution" {
    properties {
        "cascade.semanticId" "relationship.approval-feature-result"
    }
}

rel_approval_state_receipt = code_approval_state -> code_feature_receipt_read "Reads matching receipt evidence" {
    properties {
        "cascade.semanticId" "relationship.approval-state-receipt"
    }
}

rel_approval_result_readiness = code_approval_result -> code_feature_readiness "Reads independent execution blockers" {
    properties {
        "cascade.semanticId" "relationship.approval-result-readiness"
    }
}

rel_feature_readiness_approval_policy = code_feature_readiness -> code_approval_policy "Uses the same approval-only predecessor allowlist for read projection" {
    properties {
        "cascade.semanticId" "relationship.feature-readiness-approval-policy"
    }
}

rel_feature_readiness_approval_eligibility = code_feature_readiness -> code_feature_approval_eligibility "Returns typed approval-only eligibility beside execution readiness" {
    properties {
        "cascade.semanticId" "relationship.feature-readiness-approval-eligibility"
    }
}

rel_feature_write_revision = code_feature_receipt_write -> code_feature_revision "Binds approved document" {
    properties {
        "cascade.semanticId" "relationship.feature-write-revision"
    }
}

rel_feature_read_revision = code_feature_receipt_read -> code_feature_revision "Compares the document before launch or for exact approval" {
    properties {
        "cascade.semanticId" "relationship.feature-read-revision"
    }
}

rel_http_approve_handler = code_http_handler -> code_http_approve_feature "Routes approval POST" {
    properties {
        "cascade.semanticId" "relationship.http-approve-handler"
    }
}

rel_http_approve_state = code_http_approve_feature -> code_approval_state "Serializes canonical approval state on refusals" {
    properties {
        "cascade.semanticId" "relationship.http-approve-state"
    }
}

rel_dashboard_readiness_ui_approve = code_dashboard_feature_readiness_ui -> code_dashboard_feature_approve "Adds the scoped action and retained outcome to eligible Feature rows" {
    properties {
        "cascade.semanticId" "relationship.dashboard-readiness-ui-approve"
    }
}

rel_dashboard_approve_state = code_dashboard_feature_approve -> code_dashboard_feature_action_state "Reads and advances per-Feature action presentation" {
    properties {
        "cascade.semanticId" "relationship.dashboard-approve-state"
    }
}

rel_dashboard_feature_approve_post = code_dashboard_feature_approve -> code_dashboard_post "Submits the visibly displayed review context through the bounded approval write" {
    properties {
        "cascade.semanticId" "relationship.dashboard-feature-approve-post"
    }
}

rel_dashboard_feature_approve_refresh = code_dashboard_feature_approve -> code_dashboard_board_refresh "Reconciles ambiguous transport and canonical approval after the write" {
    properties {
        "cascade.semanticId" "relationship.dashboard-feature-approve-refresh"
    }
}

rel_dashboard_feature_readiness = code_dashboard_feature_readiness -> code_feature_readiness "Serializes the server-owned projection" {
    properties {
        "cascade.semanticId" "relationship.dashboard-feature-readiness"
    }
}

code_teams_board_scan = element "validate_publication_board" "Function" "Delegate exhaustive identity validation of the exact candidate checkout to Board without split-root redirection before source publication." {
    properties {
        "cascade.semanticId" "element.code.teams.board-scan"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "validate_publication_board"
    }
}

code_teams_history_proof = element "prove_accepted_terminal_history" "Function" "Preserves pinned terminal history and admits a new scoped cancellation only with matching canonical disposition proof." {
    properties {
        "cascade.semanticId" "element.code.teams.history-proof"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "prove_accepted_terminal_history"
    }
}

code_teams_history_refusal = element "TerminalHistoryRefusal" "Dataclass" "Carry affected IDs and paths, exact revisions, canonical owners, reason, and supported repair prerequisite." {
    properties {
        "cascade.semanticId" "element.code.teams.history-refusal"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "TerminalHistoryRefusal"
    }
}

code_boss_merged_epic = element "_complete_registered_epic" "Function" "Consumes the registered review. Delivers EpicCompleted once from its durable merged receipt before attempting local maintenance." {
    properties {
        "cascade.semanticId" "element.code.boss.merged-epic"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_complete_registered_epic"
    }
}

code_boss_epic_snapshot_write = element "persist_epic_review_snapshot" "Function" "Atomically writes verified, blocker or terminal Epic close state only while the observed generation, review URL, route and observation identity remain current; typed verified receipts require complete exact CI, sync and board evidence." {
    properties {
        "cascade.semanticId" "element.code.boss.epic-snapshot-write"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "persist_epic_review_snapshot"
    }
}

code_workspace_verified_trunk = element "create_verified_trunk_workspace" "Function" "Fetch product trunk, create a private detached checkout and admit its exact physical history without changing operator files or HEAD." {
    properties {
        "cascade.semanticId" "element.code.workspace.verified-trunk"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/closeout.py"
        "cascade.sourceSymbol" "create_verified_trunk_workspace"
    }
}

code_workspace_closeout_history = element "VerifiedTrunkWorkspace.verify_history" "Method" "Refetch around physical-history inspection and bind the exact product target and canonical board owner; movement or unavailable split-root evidence refuses use." {
    properties {
        "cascade.semanticId" "element.code.workspace.closeout-history"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/closeout.py"
        "cascade.sourceSymbol" "VerifiedTrunkWorkspace.verify_history"
    }
}

code_workspace_operator_sync = element "synchronize_operator_trunk" "Function" "Prove physical history, join any authorized local application, and independently verify a clean configured trunk at the exact remote head." {
    properties {
        "cascade.semanticId" "element.code.workspace.operator-sync"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "synchronize_operator_trunk"
    }
}

code_workspace_operator_sync_result = element "OperatorTrunkSyncResult" "Dataclass" "Carry independent local and remote SHAs, board fingerprint, sync result, refusal reason, owner and reconciliation prerequisite." {
    properties {
        "cascade.semanticId" "element.code.workspace.operator-sync-result"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "OperatorTrunkSyncResult"
    }
}

code_workspace_fast_forward = element "fast_forward_trunk" "Function" "Compatibility adapter returning the proven remote SHA or raising the structured synchronization refusal prerequisite." {
    properties {
        "cascade.semanticId" "element.code.workspace.fast-forward"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "fast_forward_trunk"
    }
}

code_workspace_trunk_inspection = element "OperatorTrunkInspection" "Dataclass" "Bounded fresh target and local status evidence, ownership prerequisite, material generation and acceptance reference." {
    properties {
        "cascade.semanticId" "element.code.workspace.trunk-inspection"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "OperatorTrunkInspection"
    }
}

code_workspace_inspect_trunk = element "inspect_operator_trunk" "Function" "Observes configured remote, ancestry, changed paths and in-progress operations; refuses unproved provenance without changing checkout." {
    properties {
        "cascade.semanticId" "element.code.workspace.inspect-trunk"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "inspect_operator_trunk"
    }
}

code_boss_trunk_preflight = element "preflight_epic_review_trunk" "Function" "Replay a legacy checkout decision while its Epic has no published review." {
    properties {
        "cascade.semanticId" "element.code.boss.trunk-preflight"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "preflight_epic_review_trunk"
    }
}

code_boss_publish_epic = element "ensure_epic_review" "Function" "Publish against the verified remote target, preserving unrelated plans by path. Review and required regression tests run concurrently. The Epic team owns integration failures." {
    properties {
        "cascade.semanticId" "element.code.boss.publish-epic"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "ensure_epic_review"
    }
}

code_workspace_sync_to_inspection = code_workspace_operator_sync -> code_workspace_inspect_trunk "Rechecks generation before and after exact fast-forward" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-sync-to-inspection"
    }
}

code_workspace_inspect_to_result = code_workspace_inspect_trunk -> code_workspace_trunk_inspection "Returns bounded proof or prerequisite" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-inspect-to-result"
    }
}

code_boss_publish_to_remote = code_boss_publish_epic -> code_workspace_verified_trunk "Uses verified remote history and unrelated specs for the Epic PR" {
    properties {
        "cascade.semanticId" "relationship.code-boss-publish-to-remote"
    }
}

code_boss_preflight_to_inspection = code_boss_trunk_preflight -> code_workspace_inspect_trunk "Observes configured product trunk" {
    properties {
        "cascade.semanticId" "relationship.code-boss-preflight-to-inspection"
    }
}

code_boss_close_to_publish = code_boss_finish_epic -> code_boss_publish_epic "Prepares the Epic PR when no review exists" {
    properties {
        "cascade.semanticId" "relationship.code-boss-close-to-publish"
    }
}

code_teams_publish_to_board_scan = code_teams_candidate_validate -> code_teams_board_scan "Refuses malformed physical candidate documents before checks" {
    properties {
        "cascade.semanticId" "relationship.code.teams.publish-board-scan"
    }
}

code_teams_scan_to_parse = code_teams_board_scan -> code_board_physical_scan "Requests an exhaustive read-only scan of the supplied candidate root" {
    properties {
        "cascade.semanticId" "relationship.code.teams.scan-parse"
    }
}

code_teams_history_to_scan = code_teams_history_proof -> code_teams_board_scan "Rescans candidate and pinned accepted inventories for every proof attempt" {
    properties {
        "cascade.semanticId" "relationship.code.teams.history-scan"
    }
}

code_teams_history_to_refusal = code_teams_history_proof -> code_teams_history_refusal "Returns exact evidence and repair prerequisites on refusal" {
    properties {
        "cascade.semanticId" "relationship.code.teams.history-refusal"
    }
}

code_teams_material_inspect_to_history = code_teams_material_inspect -> code_teams_history_proof "Binds fresh accepted-history proof into publication material" {
    properties {
        "cascade.semanticId" "relationship.code-teams-material-inspect-to-history"
    }
}

code_workspace_history_to_owner = code_workspace_history_repair -> code_workspace_mutation_owner "Previews repairs only through the canonical lifecycle owner" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.history-owner"
    }
}

code_workspace_lifecycle_merge_to_history = code_workspace_lifecycle_merge -> code_teams_history_proof "Requires a fresh proof for the exact lifecycle result" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.lifecycle-merge-history"
    }
}

code_boss_merge_to_lifecycle_merge = code_boss_merge -> code_workspace_lifecycle_merge "Delegates guarded Task integration" {
    properties {
        "cascade.semanticId" "relationship.code.boss.merge-lifecycle-merge"
    }
}

code_boss_epic_promote_to_lifecycle_merge = code_boss_epic_promote -> code_workspace_lifecycle_merge "Delegates guarded Epic promotion" {
    properties {
        "cascade.semanticId" "relationship.code.boss.epic-promote-lifecycle-merge"
    }
}

code_boss_epic_to_landed = code_boss_finish_epic -> code_boss_merged_epic "Checks remote acceptance on merge" {
    properties {
        "cascade.semanticId" "relationship.code.boss.epic-landed"
    }
}

code_workspace_create_to_history = code_workspace_create -> code_workspace_checkout_history "Requires exact checkout and canonical board admission before preparation or registration" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.create-history"
    }
}

code_workspace_create_to_remote_base = code_workspace_create -> code_workspace_remote_base "Freshly fences configured remote Epic bases before and after history admission" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.create-remote-base"
    }
}

code_workspace_resume_to_remote_base = code_workspace_resume_epic -> code_workspace_remote_base "Refuses interrupted resume when the configured remote product head is unavailable or moved" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.resume-remote-base"
    }
}

code_workspace_resume_to_history = code_workspace_resume_epic -> code_workspace_checkout_history "Requires fresh physical history before resumed preparation or registry refresh" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.resume-history"
    }
}

code_workspace_checkout_to_proof = code_workspace_checkout_history -> code_teams_history_proof "Consumes a fresh revision-bound terminal-history proof" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.checkout-history-proof"
    }
}

code_workspace_verified_to_history = code_workspace_verified_trunk -> code_workspace_closeout_history "Admits the fetched target before exposing the disposable checkout" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.verified-history"
    }
}

code_workspace_closeout_to_proof = code_workspace_closeout_history -> code_teams_history_proof "Compares fetched or canonical split-root board evidence with the pinned accepted revision" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.closeout-history-proof"
    }
}

code_workspace_operator_sync_to_verified = code_workspace_operator_sync -> code_workspace_verified_trunk "Uses a private freshly fetched checkout as revision-bound board proof" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.operator-sync-verified"
    }
}

code_workspace_operator_sync_to_result = code_workspace_operator_sync -> code_workspace_operator_sync_result "Returns current, fast-forwarded, or bounded refusal evidence" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.operator-sync-result"
    }
}

code_workspace_fast_forward_to_operator_sync = code_workspace_fast_forward -> code_workspace_operator_sync "Delegates safe clean-trunk synchronization and preserves compatibility errors" {
    properties {
        "cascade.semanticId" "relationship.code.workspace.fast-forward-operator-sync"
    }
}

code_boss_epic_to_epic_snapshot_write = code_boss_finish_retirement -> code_boss_epic_snapshot_write "Records checkout sync separately from delivery" {
    properties {
        "cascade.semanticId" "relationship.code.boss.epic-epic-snapshot-write"
    }
}

dashboard_board_columns_to_return_snapshot = code_dashboard_board_columns -> code_epic_return_snapshot "Reads return eligibility for each active Epic" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-board-columns-to-return-snapshot"
    }
}

code_epic_installation_approvals = element "approve_dependency_installations" "Function" "Compare the selected bindings and manifest revision under the dependency-state lock, then reuse current approvals and journal missing selections." {
    properties {
        "cascade.semanticId" "element.code.epic.installation-approvals"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_approvals.py"
        "cascade.sourceSymbol" "approve_dependency_installations"
    }
}

code_epic_dependency_resume = element "resume_dependency_bootstrap" "Function" "Serialize inspection, separately authorized setup and verification; resume planning only on current ready evidence." {
    properties {
        "cascade.semanticId" "element.code.epic.dependency-resume"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_resume.py"
        "cascade.sourceSymbol" "resume_dependency_bootstrap"
    }
}

code_epic_setup_policy = element "_require_policy_allows" "Function" "Checks declared scope, destination and operation against execution policy independently of approval." {
    properties {
        "cascade.semanticId" "element.code.epic.setup-policy"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_evidence.py"
        "cascade.sourceSymbol" "_require_policy_allows"
    }
}

code_epic_dependency_runner = element "run_dependency_operation" "Function" "Bind read-only checks to the selected version and evidence digest; enforce immutable installation integrity and independent authority for mutation." {
    properties {
        "cascade.semanticId" "element.code.epic.dependency-runner"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_runner.py"
        "cascade.sourceSymbol" "run_dependency_operation"
    }
}

code_epic_dependency_environment = element "for_epic_environment" "Function" "Resolve matching local execution worktree from trusted Epic ownership without accepting an arbitrary declared path." {
    properties {
        "cascade.semanticId" "element.code.epic.dependency-environment"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/local_dependency_executor.py"
        "cascade.sourceSymbol" "for_epic_environment"
    }
}

code_epic_dependency_executor = element "LocalBoundedDependencyExecutor" "Class" "Match full execution identity and run bounded operations in the resolved worktree." {
    properties {
        "cascade.semanticId" "element.code.epic.dependency-executor"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/local_dependency_executor.py"
        "cascade.sourceSymbol" "LocalBoundedDependencyExecutor"
    }
}

code_dashboard_dependency_retry = element "renderInto" "Function" "Submits reviewed bindings and distinguishes verification, queued planning and a declined handoff with a retry action." {
    properties {
        "cascade.semanticId" "element.code.dashboard.dependency-retry"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "renderInto"
    }
}

code_http_dependency_ping = element "handle_ping_team" "Function" "Resume a dependency check with the request identity and current approval references." {
    properties {
        "cascade.semanticId" "element.code.http.dependency-ping"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/dependency_routes.py"
        "cascade.sourceSymbol" "handle_ping_team"
    }
}

code_http_dependency_approval = element "handle_installation_approval" "Function" "Submit selected bindings and delegate verification and ready-state planning delivery to the Epic controller." {
    properties {
        "cascade.semanticId" "element.code.http.dependency-approval"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/dependency_routes.py"
        "cascade.sourceSymbol" "handle_installation_approval"
    }
}

rel_epic_dependency_resume_environment = code_epic_dependency_resume -> code_epic_dependency_environment "Selects trusted execution environment" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-dependency-resume-environment"
    }
}

rel_epic_dependency_resume_runner = code_epic_dependency_resume -> code_epic_dependency_runner "Runs exact inspection, authorized setup and verification" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-dependency-resume-runner"
    }
}

rel_epic_dependency_environment_executor = code_epic_dependency_environment -> code_epic_dependency_executor "Selects matching bounded local executor" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-dependency-environment-executor"
    }
}

epic_runner_checks_setup_policy = code_epic_dependency_runner -> code_epic_setup_policy "Enforces policy through mutation admission and dispatch" {
    properties {
        "cascade.semanticId" "relationship.epic-runner-checks-setup-policy"
    }
}

rel_epic_dependency_runner_executor = code_epic_dependency_runner -> code_epic_dependency_executor "Dispatches bounded operation after gates" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-dependency-runner-executor"
    }
}

rel_dashboard_dependency_ping = code_dashboard_dependency_retry -> code_http_dependency_ping "Submits a fresh or unacknowledged retry identity" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-ping"
    }
}

rel_dashboard_dependency_approval = code_dashboard_dependency_retry -> code_http_dependency_approval "Submits exact reviewed installation bindings" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-approval"
    }
}

rel_http_dependency_ping_resume = code_http_dependency_ping -> code_epic_dependency_resume "Revalidates current manifest" {
    properties {
        "cascade.semanticId" "relationship.rel-http-dependency-ping-resume"
    }
}

rel_http_journal_approvals = code_http_dependency_approval -> code_epic_installation_approvals "Submits the selected bindings and reviewed revision before resuming verification" {
    properties {
        "cascade.semanticId" "relationship.http-journal-approvals"
    }
}

rel_http_dependency_approval_resume = code_http_dependency_approval -> code_epic_dependency_resume "Continues after durable independent approval" {
    properties {
        "cascade.semanticId" "relationship.rel-http-dependency-approval-resume"
    }
}

code_task_dirty_target_wait = element "dirty_target_wait" "Function" "Inspect the owning Feature checkout before a merge attempt; preserve local edits and validated delivery while dirty." {
    properties {
        "cascade.semanticId" "element.code.task.dirty-target-wait"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "dirty_target_wait"
    }
}


code_task_clean_target_rearm = element "rearm_clean_target_task_action" "Function" "Rearm legacy terminal dirty-target refusal only on matching current validation and clean target preflight." {
    properties {
        "cascade.semanticId" "element.code.task.clean-target-rearm"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "rearm_clean_target_task_action"
    }
}

code_feature_task_projection = element "project_task_recovery" "Function" "Render Task recovery from the board snapshot. Read the Task body only to compare contract revisions." {
    properties {
        "cascade.semanticId" "element.code.feature.task-projection"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/recovery.py"
        "cascade.sourceSymbol" "project_task_recovery"
    }
}

code_feature_dirty_target_status = element "recovery_status" "Function" "Report the dispatch refusal and accountable role before execution. Preserve a dirty checkout and reconcile delivery without duplicating work." {
    properties {
        "cascade.semanticId" "element.code.feature.dirty-target-status"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/recovery.py"
        "cascade.sourceSymbol" "recovery_status"
    }
}

rel_task_retry_dirty_target = code_boss_retry -> code_task_dirty_target_wait "Inspects clean target before claiming an attempt" {
    properties {
        "cascade.semanticId" "relationship.rel-task-retry-dirty-target"
    }
}

rel_task_retry_clean_rearm = code_boss_retry -> code_task_clean_target_rearm "Rearms exact clean legacy wait" {
    properties {
        "cascade.semanticId" "relationship.rel-task-retry-clean-rearm"
    }
}

rel_task_retry_action = code_boss_retry -> code_task_actions "Executes admitted queued attempts" {
    properties {
        "cascade.semanticId" "relationship.rel-task-retry-action"
    }
}

rel_code_dashboard_board_columns_task_projection = code_dashboard_board_columns -> code_feature_task_projection "Reuses Task metadata and batched execution evidence for visible recovery controls" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-board-columns-task-projection"
    }
}

rel_code_feature_dirty_target_status_task_projection = code_feature_dirty_target_status -> code_feature_task_projection "Projects recovery after confirming ownership for the Feature tool" {
    properties {
        "cascade.semanticId" "relationship.code-feature-dirty-target-status-task-projection"
    }
}

rel_feature_dirty_target_status = code_feature_task_projection -> code_task_dirty_target_wait "Reports parent checkout ownership wait" {
    properties {
        "cascade.semanticId" "relationship.rel-feature-dirty-target-status"
    }
}

code_boss_lifecycle_source_equivalence = element "_lifecycle_only_source_advance" "Function" "Prove an ordinary source advancement contains exactly the same Feature document with only the active-to-completed status and path move; refuses other changes and exact candidate generations." {
    properties {
        "cascade.semanticId" "element.code.boss.lifecycle-source-equivalence"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_lifecycle_only_source_advance"
    }
}

rel_boss_accept_lifecycle_source = code_boss_accept_generation -> code_boss_lifecycle_source_equivalence "Distinguishes unchanged reviewed content from real source changes" {
    properties {
        "cascade.semanticId" "relationship.rel-boss-accept-lifecycle-source"
    }
}

rel_watchdog_recheck_lifecycle_source = code_watchdog_original_acceptance -> code_boss_lifecycle_source_equivalence "Independently reproves lifecycle-only source delta" {
    properties {
        "cascade.semanticId" "relationship.rel-watchdog-recheck-lifecycle-source"
    }
}

code_epic_review_author = element "write_dependency_manifest" "Function" "Commits canonical declaration, acquires review, then enters existing verification" {
    properties {
        "cascade.semanticId" "element.code.epic.review-author"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_manifest_authoring.py"
        "cascade.sourceSymbol" "write_dependency_manifest"
    }
}

code_epic_review_acquire = element "acquire_dependency_review" "Function" "Resolves pinned target inputs using bounded wheel-only pip dry run or validated reports; publishes guarded evidence" {
    properties {
        "cascade.semanticId" "element.code.epic.review-acquire"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_review_acquisition.py"
        "cascade.sourceSymbol" "acquire_dependency_review"
    }
}

code_epic_review_read = element "read_dependency_review" "Function" "Reads bounded companion from registered planning owner without repair" {
    properties {
        "cascade.semanticId" "element.code.epic.review-read"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_review.py"
        "cascade.sourceSymbol" "read_dependency_review"
    }
}

code_epic_review_write = element "write_dependency_review" "Function" "Publishes matching evidence under dependency state lock and preserves baseline" {
    properties {
        "cascade.semanticId" "element.code.epic.review-write"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_review.py"
        "cascade.sourceSymbol" "write_dependency_review"
    }
}

code_epic_review_recapture = element "recapture_dependency_review" "Function" "Explicit changed-context publication preserving prior provenance in Git" {
    properties {
        "cascade.semanticId" "element.code.epic.review-recapture"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_review.py"
        "cascade.sourceSymbol" "recapture_dependency_review"
    }
}

code_epic_review_delta = element "calculate_package_delta" "Function" "Compares complete matching closures by name version and distribution identity" {
    properties {
        "cascade.semanticId" "element.code.epic.review-delta"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_review.py"
        "cascade.sourceSymbol" "calculate_package_delta"
    }
}

code_epic_review_projection = element "project_package_review" "Function" "Projects bounded delta or explicit stale incomplete unavailable state" {
    properties {
        "cascade.semanticId" "element.code.epic.review-projection"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_review.py"
        "cascade.sourceSymbol" "project_package_review"
    }
}

code_epic_review_status = element "project_dependency_status" "Function" "Combines informational review with unchanged canonical readiness and bindings" {
    properties {
        "cascade.semanticId" "element.code.epic.review-status"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_status.py"
        "cascade.sourceSymbol" "project_dependency_status"
    }
}

code_epic_review_snapshot = element "ReviewSnapshot" "TypedDict" "Schema-1 normalized companion binds manifest, target, baseline and proposed evidence" {
    properties {
        "cascade.semanticId" "element.code.epic.review-snapshot"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_review.py"
        "cascade.sourceSymbol" "ReviewSnapshot"
    }
}

code_agent_review_catalog = element "mcp_tool_catalog" "Function" "Exposes role-scoped MCP tool schemas, including manifest review authoring and explicit Task skill assignment" {
    properties {
        "cascade.semanticId" "element.code.agent.review-catalog"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/mcp_wrappers.py"
        "cascade.sourceSymbol" "mcp_tool_catalog"
    }
}

code_agent_review_custom = element "build_planning_custom_tools" "Function" "Exposes equivalent guarded in-process schemas including Task skill assignment" {
    properties {
        "cascade.semanticId" "element.code.agent.review-custom"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/mcp_wrappers.py"
        "cascade.sourceSymbol" "build_planning_custom_tools"
    }
}

code_dashboard_review_serialization = element "work_meta_to_dict" "Function" "Serializes active Epic status with informational package review" {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-serialization"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "work_meta_to_dict"
    }
}

code_dashboard_review_panel = element "appendPanel" "Function" "Inserts shared compact dependency panel into board" {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-panel"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "appendPanel"
    }
}

code_dashboard_review_packages = element "appendPackages" "Function" "Displays delta metadata as text only" {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-packages"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "appendPackages"
    }
}

code_dashboard_review_actions = element "appendDependency" "Function" "Displays canonical prerequisites and exact selectable bindings" {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-actions"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "appendDependency"
    }
}

code_dashboard_review_visibility = element "needsAction" "Function" "Tests canonical outstanding actions independently of package delta" {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-visibility"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "needsAction"
    }
}

rel_epic_review_author_to_epic_review_acquire = code_epic_review_author -> code_epic_review_acquire "Acquires evidence before verification" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-author-to-epic-review-acquire"
    }
}

rel_epic_review_acquire_to_epic_review_read = code_epic_review_acquire -> code_epic_review_read "Retains original baseline across authoring" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-acquire-to-epic-review-read"
    }
}

rel_epic_review_acquire_to_epic_review_write = code_epic_review_acquire -> code_epic_review_write "Publishes normalized closure" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-acquire-to-epic-review-write"
    }
}

rel_epic_review_write_to_epic_review_snapshot = code_epic_review_write -> code_epic_review_snapshot "Persists revision-bound companion" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-write-to-epic-review-snapshot"
    }
}

rel_epic_review_recapture_to_epic_review_snapshot = code_epic_review_recapture -> code_epic_review_snapshot "Publishes changed context explicitly" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-recapture-to-epic-review-snapshot"
    }
}

rel_epic_review_read_to_epic_review_snapshot = code_epic_review_read -> code_epic_review_snapshot "Loads persisted evidence" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-read-to-epic-review-snapshot"
    }
}

rel_epic_review_projection_to_epic_review_read = code_epic_review_projection -> code_epic_review_read "Reads bounded evidence only" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-projection-to-epic-review-read"
    }
}

rel_epic_review_projection_to_epic_review_delta = code_epic_review_projection -> code_epic_review_delta "Calculates selected distribution changes" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-projection-to-epic-review-delta"
    }
}

rel_epic_review_status_to_epic_review_projection = code_epic_review_status -> code_epic_review_projection "Adds informational review" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-status-to-epic-review-projection"
    }
}

rel_agent_review_catalog_to_agent_dispatch = code_agent_review_catalog -> code_agent_dispatch "Declares guarded authoring tool" {
    properties {
        "cascade.semanticId" "relationship.rel-agent-review-catalog-to-agent-dispatch"
    }
}

rel_agent_review_custom_to_agent_dispatch = code_agent_review_custom -> code_agent_dispatch "Dispatches equivalent guarded authoring tool" {
    properties {
        "cascade.semanticId" "relationship.rel-agent-review-custom-to-agent-dispatch"
    }
}

rel_agent_dispatch_to_epic_review_author = code_agent_dispatch -> code_epic_review_author "Dispatches owned manifest authoring" {
    properties {
        "cascade.semanticId" "relationship.rel-agent-dispatch-to-epic-review-author"
    }
}

rel_dashboard_review_serialization_to_epic_review_status = code_dashboard_review_serialization -> code_epic_review_status "Consumes canonical status and review" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-review-serialization-to-epic-review-status"
    }
}

rel_http_dependency_ping_to_epic_review_status = code_http_dependency_ping -> code_epic_review_status "Returns refreshed projection" {
    properties {
        "cascade.semanticId" "relationship.rel-http-dependency-ping-to-epic-review-status"
    }
}

rel_http_dependency_approval_to_epic_review_status = code_http_dependency_approval -> code_epic_review_status "Returns refreshed projection" {
    properties {
        "cascade.semanticId" "relationship.rel-http-dependency-approval-to-epic-review-status"
    }
}

rel_dashboard_review_panel_to_dashboard_dependency_retry = code_dashboard_review_panel -> code_dashboard_dependency_retry "Calls shared renderer" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-review-panel-to-dashboard-dependency-retry"
    }
}

rel_dashboard_dependency_retry_to_dashboard_review_packages = code_dashboard_dependency_retry -> code_dashboard_review_packages "Renders informational delta" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-retry-to-dashboard-review-packages"
    }
}

rel_dashboard_dependency_retry_to_dashboard_review_actions = code_dashboard_dependency_retry -> code_dashboard_review_actions "Renders separate canonical action rows" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-retry-to-dashboard-review-actions"
    }
}

rel_dashboard_dependency_retry_to_dashboard_review_visibility = code_dashboard_dependency_retry -> code_dashboard_review_visibility "Suppresses empty panel only without pending actions" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-retry-to-dashboard-review-visibility"
    }
}

code_epic_review_context = element "authoring_context" "Function" "Supplies the execution target, package review guidance and optional project tool paths for new declarations." {
    properties {
        "cascade.semanticId" "element.code.epic.review-context"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/dependency_declaration.py"
        "cascade.sourceSymbol" "authoring_context"
    }
}

rel_epic_review_author_to_epic_review_context = code_epic_review_author -> code_epic_review_context "Returns authoring guidance and evidence context" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-review-author-to-epic-review-context"
    }
}

rel_dashboard_board_columns_to_dashboard_review_serialization = code_dashboard_board_columns -> code_dashboard_review_serialization "Serializes each work item with software status" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-board-columns-to-dashboard-review-serialization"
    }
}

rel_dashboard_to_epic_team = dashboard -> epic_team "Consumes persisted review through Epic-owned status without acquiring evidence" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-to-epic-team"
    }
}

code_epic_resolution_admit = element "admit_resolution_action" "Function" "Persist exact Epic review context admission or refusal under the durable request identity." {
    properties {
        "cascade.semanticId" "element.code.epic.resolution-admit"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/resolution_actions.py"
        "cascade.sourceSymbol" "admit_resolution_action"
    }
}

code_task_capture_recovery = element "capture_and_route_action_failure" "Function" "Persist an action failure and deduplicate its owner inquiry across queue append interruption. Refresh the routed generation for Watchdog team delivery." {
    properties {
        "cascade.semanticId" "element.code.task.capture-recovery"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "capture_and_route_action_failure"
    }
}

watchdog_routes_epic_review = watchdog_component -> epic_team "Routes exact persisted Epic conflict or mandatory failure to the Epic admission owner" {
    properties {
        "cascade.semanticId" "relationship.watchdog-routes-epic-review"
    }
}

code_watchdog_conflict_to_epic_admit = code_watchdog_epic_conflict -> code_epic_resolution_admit "Admits the exact observed review and owner" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-conflict-to-epic-admit"
    }
}

code_watchdog_conflict_to_task_capture = code_watchdog_epic_conflict -> code_task_capture_recovery "Persists one owning Epic recovery inquiry after admission" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-conflict-to-task-capture"
    }
}

code_epic_owned_resolution = element "Epic: publish_review_resolution" "Function" "The registered owner publishes the resolution for review on the original Epic branch." {
    properties {
        "cascade.semanticId" "element.code.epic.owned-resolution"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/review_recovery.py"
        "cascade.sourceSymbol" "publish_review_resolution"
    }
}

code_feature_owned_resolution = element "Feature: publish_review_resolution" "Function" "Registered owner publishes exact local resolution; Watchdog independently rechecks merge-SHA results before release." {
    properties {
        "cascade.semanticId" "element.code.feature.owned-resolution"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/review_recovery.py"
        "cascade.sourceSymbol" "publish_review_resolution"
    }
}

code_teams_owned_resolution = element "resolve_owned_review_conflict" "Function" "Preview the current merge, preserve verified local work and return new conflicts to the same owner for investigation." {
    properties {
        "cascade.semanticId" "element.code.teams.owned-resolution"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/team_review_recovery.py"
        "cascade.sourceSymbol" "resolve_owned_review_conflict"
    }
}

code_teams_merge_preview = element "preview_owned_merge" "Function" "Preview conflicts in a private clone and compare the resolved tree against the allowed conflict paths." {
    properties {
        "cascade.semanticId" "element.code.teams.merge-preview"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_rebase.py"
        "cascade.sourceSymbol" "preview_owned_merge"
    }
}

code_teams_owner_authority = element "_current_owner_authority" "Function" "Refresh registered owner, approval, lifecycle, original review and checkout before publication." {
    properties {
        "cascade.semanticId" "element.code.teams.owner-authority"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/team_review_recovery.py"
        "cascade.sourceSymbol" "_current_owner_authority"
    }
}

code_teams_registered_review_id = element "registered_review_id" "Function" "Use the stored review number or derive the missing number from the registered URL." {
    properties {
        "cascade.semanticId" "element.code.teams.registered-review-id"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/resolution_actions.py"
        "cascade.sourceSymbol" "registered_review_id"
    }
}

code_teams_publication_to_owned_resolution = code_teams_publish_candidate -> code_teams_owned_resolution "Continue the team’s saved resolution on an advancing target" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-owned-resolution"
    }
}

code_teams_owned_resolution_to_merge_preview = code_teams_owned_resolution -> code_teams_merge_preview "Preview and fence conflict paths" {
    properties {
        "cascade.semanticId" "relationship.code-teams-owned-resolution-to-merge-preview"
    }
}

code_teams_owned_resolution_to_owner_authority = code_teams_owned_resolution -> code_teams_owner_authority "Refresh owner before merge" {
    properties {
        "cascade.semanticId" "relationship.code-teams-owned-resolution-to-owner-authority"
    }
}

code_teams_publication_to_owner_authority = code_teams_publish_candidate -> code_teams_owner_authority "Refresh owner before validation and lease push" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-owner-authority"
    }
}

code_boss_epic_refresh = element "refresh_epic_review_snapshot" "Function" "Accepts only a forge merge on the registered URL and original branches. Atomically records completion. Reuses verified receipts after restart." {
    properties {
        "cascade.semanticId" "element.code.boss.epic-refresh"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "refresh_epic_review_snapshot"
    }
}

code_boss_landed_to_epic_snapshot_write = code_boss_epic_refresh -> code_boss_epic_snapshot_write "Persist the merge before notification and maintenance" {
    properties {
        "cascade.semanticId" "relationship.code.boss.landed-epic-snapshot-write"
    }
}

code_boss_epic_to_refresh = code_boss_merged_epic -> code_boss_epic_refresh "Consume the supplied observation or read the original review" {
    properties {
        "cascade.semanticId" "relationship.code.boss.epic-refresh"
    }
}

code_watchdog_mandatory_request = element "_mandatory_request" "Function" "Builds scoped repair objective from current persisted mandatory run evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.mandatory-request"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "_mandatory_request"
    }
}

code_watchdog_mandatory_type = element "MandatoryReviewRequest" "TypedDict" "Carries original review, policy, obligation and exact runs to the owner." {
    properties {
        "cascade.semanticId" "element.code.watchdog.mandatory-type"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/periodic_checks.py"
        "cascade.sourceSymbol" "MandatoryReviewRequest"
    }
}

code_watchdog_epic_repair_current = element "epic_repair_current" "Function" "Check the original source, obligations and failing producer against a fresh observation or a new conflict." {
    properties {
        "cascade.semanticId" "element.code.watchdog.epic-repair-current"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "epic_repair_current"
    }
}

code_watchdog_mandatory_route = element "_route_epic_mandatory" "Function" "Recheck mandatory evidence and route one inquiry within the original allowance." {
    properties {
        "cascade.semanticId" "element.code.watchdog.mandatory-route"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "_route_epic_mandatory"
    }
}

code_watchdog_idle_reminder = element "_remind_idle_epic_owner" "Function" "Wake an idle Epic owner once per settled provider turn under its original allowance." {
    properties {
        "cascade.semanticId" "element.code.watchdog.idle-reminder"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "_remind_idle_epic_owner"
    }
}

code_watchdog_epic_check_publication = element "reconcile_epic_check_publication" "Function" "Discover completed Epic source writes from the shared publication checkpoint before observing CI." {
    properties {
        "cascade.semanticId" "element.code.watchdog.epic-check-publication"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incident_postcheck.py"
        "cascade.sourceSymbol" "reconcile_epic_check_publication"
    }
}

code_watchdog_check_restoration = element "record_mandatory_check_restoration" "Function" "Require matching publication evidence and a fresh successful run from the original producer on the published heads. Keep restoration separate from acceptance." {
    properties {
        "cascade.semanticId" "element.code.watchdog.check-restoration"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incident_postcheck.py"
        "cascade.sourceSymbol" "record_mandatory_check_restoration"
    }
}

code_agent_mandatory_owner = element "_mandatory_repair_turn" "Function" "Bind a fresh failure to a metered operation and suppress a stale reminder when a human decision is pending." {
    properties {
        "cascade.semanticId" "element.code.agent.mandatory-owner"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/graph_turn.py"
        "cascade.sourceSymbol" "_mandatory_repair_turn"
    }
}

code_task_mandatory_child = element "_mandatory_child_turn" "Function" "Checks current evidence and binds each reviewed revision or resumed verification to one operation in the shared repair budget." {
    properties {
        "cascade.semanticId" "element.code.task.mandatory-child"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/swe_turn.py"
        "cascade.sourceSymbol" "_mandatory_child_turn"
    }
}

code_watchdog_fresh_failure = element "current_failure_matches" "Function" "Checks serialized observation freshness and actionable material before provider admission." {
    properties {
        "cascade.semanticId" "element.code.watchdog.fresh-failure"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/periodic_checks.py"
        "cascade.sourceSymbol" "current_failure_matches"
    }
}

code_feature_mandatory_gates = element "_open_review_admission_gates" "Function" "Fences scoped Feature repair against approval, current failure evidence, competing writers and exact original review before classification." {
    properties {
        "cascade.semanticId" "element.code.feature.mandatory-gates"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "_open_review_admission_gates"
    }
}

code_feature_refresh_repair_target = element "refresh_reserved_repair_target" "Function" "Keeps the same reserved writer and failed source job across a verified target advance. Preserves original admission and publication checks." {
    properties {
        "cascade.semanticId" "element.code.feature.refresh-repair-target"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "refresh_reserved_repair_target"
    }
}

code_feature_resume_repair = element "resume_exhausted_repair" "Function" "Checks the original failure and queues the refused SWE operation once with an authenticated bounded extension." {
    properties {
        "cascade.semanticId" "element.code.feature.resume-repair"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "resume_exhausted_repair"
    }
}

code_http_handle_post_review_merge = element "handle_post_review_merge" "Function" "Validate a card submission and accept only a registered owner and inspected merge token. Return host disposition separately from closeout; unsupported stock hosts expose the registered link and destination-guard reason." {
    properties {
        "cascade.semanticId" "element.code.http.handle-post-review-merge"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/review_routes.py"
        "cascade.sourceSymbol" "handle_post_review_merge"
    }
}

code_http_review_recheck = element "handle_post_review_recheck" "Function" "Checks the owner and token for a local observation. Returns the owner, wait type and prerequisite independently of board refresh." {
    properties {
        "cascade.semanticId" "element.code.http.review-recheck"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/review_routes.py"
        "cascade.sourceSymbol" "handle_post_review_recheck"
    }
}

code_dashboard_periodic_check = element "_periodic_review_projection" "Function" "Read-only bounded policy, freshness and restoration projection." {
    properties {
        "cascade.semanticId" "element.code.dashboard.periodic-check"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_periodic_review_projection"
    }
}

code_dashboard_periodic_ui = element "appendPeriodicCheck" "Function" "Renders stored evidence, safe links and cadence without observation." {
    properties {
        "cascade.semanticId" "element.code.dashboard.periodic-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/open_reviews_pane.js"
        "cascade.sourceSymbol" "appendPeriodicCheck"
    }
}


code_watchdog_actionable_review_to_watchdog_mandatory_request = code_watchdog_actionable_review -> code_watchdog_mandatory_request "Builds current scoped request" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-actionable-review-to-watchdog-mandatory-request"
    }
}

code_watchdog_mandatory_request_to_watchdog_mandatory_type = code_watchdog_mandatory_request -> code_watchdog_mandatory_type "Serializes exact mandatory obligation" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-mandatory-request-to-watchdog-mandatory-type"
    }
}

code_watchdog_epic_conflict_to_watchdog_mandatory_route = code_watchdog_epic_conflict -> code_watchdog_mandatory_route "Request engineering for an untouched failing source" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-epic-conflict-to-watchdog-mandatory-route"
    }
}

code_watchdog_mandatory_route_to_task_budget_bind = code_watchdog_mandatory_route -> code_task_budget_bind "Retains original incident allowance" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-mandatory-route-to-task-budget-bind"
    }
}

code_watchdog_mandatory_route_to_task_capture_recovery = code_watchdog_mandatory_route -> code_task_capture_recovery "Persists one owner inquiry" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-mandatory-route-to-task-capture-recovery"
    }
}

epic_supervise_to_feature_recipient = code_epic_supervise -> code_epic_require_feature_recipient "Check before recovery" {
    properties {
        "cascade.semanticId" "relationship.epic-supervise-to-feature-recipient"
    }
}

epic_message_to_feature_recipient = code_epic_message_team -> code_epic_require_feature_recipient "Check before enqueue" {
    properties {
        "cascade.semanticId" "relationship.epic-message-to-feature-recipient"
    }
}

epic_recipient_to_retained_delivery = code_epic_require_feature_recipient -> code_workspace_retained_feature "Preserve unfinished delivery" {
    properties {
        "cascade.semanticId" "relationship.epic-recipient-to-retained-delivery"
    }
}

teams_authority_to_review_id = code_teams_owner_authority -> code_teams_registered_review_id "Recheck the original review" {
    properties {
        "cascade.semanticId" "relationship.teams-authority-to-review-id"
    }
}

watchdog_epic_to_review_id = code_watchdog_epic_conflict -> code_teams_registered_review_id "Identify the registered review at admission" {
    properties {
        "cascade.semanticId" "relationship.watchdog-epic-to-review-id"
    }
}

watchdog_route_to_idle_reminder = code_watchdog_mandatory_route -> code_watchdog_idle_reminder "Check idle time after joining the original action" {
    properties {
        "cascade.semanticId" "relationship.watchdog-route-to-idle-reminder"
    }
}

code_watchdog_review_health_to_watchdog_epic_check_publication = code_watchdog_review_health -> code_watchdog_epic_check_publication "Reconciles original Epic publication" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-review-health-to-watchdog-epic-check-publication"
    }
}

code_watchdog_registry_to_restoration = code_watchdog_review_evidence_record -> code_watchdog_check_restoration "Re-read explicit pass, producer and run under the lifecycle fence" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-registry-to-restoration"
    }
}

code_watchdog_snapshot_to_gitlab_evidence = code_watchdog_review_snapshot -> code_watchdog_gitlab_evidence "Observe current GitLab pipeline and jobs" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-snapshot-to-gitlab-evidence"
    }
}

code_watchdog_snapshot_to_check_restoration = code_watchdog_review_snapshot -> code_watchdog_check_restoration "Provides current run evidence through the guarded review registry" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-snapshot-to-check-restoration"
    }
}

code_watchdog_review_health_to_watchdog_check_restoration = code_watchdog_review_health -> code_watchdog_check_restoration "Rechecks current mandatory run independently" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-review-health-to-watchdog-check-restoration"
    }
}

code_agent_mandatory_owner_to_watchdog_fresh_failure = code_agent_mandatory_owner -> code_watchdog_fresh_failure "Refuses expired or changed evidence" {
    properties {
        "cascade.semanticId" "relationship.code-agent-mandatory-owner-to-watchdog-fresh-failure"
    }
}

code_agent_mandatory_owner_to_agent_provider_admit = code_agent_mandatory_owner -> code_agent_provider_admit "Binds original metered provider operation" {
    properties {
        "cascade.semanticId" "relationship.code-agent-mandatory-owner-to-agent-provider-admit"
    }
}

code_task_mandatory_child_to_watchdog_fresh_failure = code_task_mandatory_child -> code_watchdog_fresh_failure "Refuses expired or changed evidence" {
    properties {
        "cascade.semanticId" "relationship.code-task-mandatory-child-to-watchdog-fresh-failure"
    }
}

code_task_mandatory_child_to_agent_provider_admit = code_task_mandatory_child -> code_agent_provider_admit "Consumes shared allowance at launch" {
    properties {
        "cascade.semanticId" "relationship.code-task-mandatory-child-to-agent-provider-admit"
    }
}

code_feature_mandatory_gates_to_watchdog_mandatory_request = code_feature_mandatory_gates -> code_watchdog_mandatory_request "Requires matching persisted mandatory material" {
    properties {
        "cascade.semanticId" "relationship.code-feature-mandatory-gates-to-watchdog-mandatory-request"
    }
}

code_http_review_recheck_to_watchdog_review_health = code_http_review_recheck -> code_watchdog_review_health "Rechecks one authorized review" {
    properties {
        "cascade.semanticId" "relationship.code-http-review-recheck-to-watchdog-review-health"
    }
}

code_http_review_get_to_dashboard_periodic_check = code_http_review_get -> code_dashboard_periodic_check "Consumes persisted projection" {
    properties {
        "cascade.semanticId" "relationship.code-http-review-get-to-dashboard-periodic-check"
    }
}

code_dashboard_review_ui_to_dashboard_periodic_ui = code_dashboard_review_ui -> code_dashboard_periodic_ui "Displays stored check evidence" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-ui-to-dashboard-periodic-ui"
    }
}

code_dashboard_review_ui_to_http_review_recheck = code_dashboard_review_ui -> code_http_review_recheck "Requests explicit deterministic recheck" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-ui-to-http-review-recheck"
    }
}

code_watchdog_effective_policy = element "_effective_review_policy" "Function" "Union reviewed project declaration and known forge obligations; retain provenance and unknown evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.effective-policy"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "_effective_review_policy"
    }
}

code_teams_epic_check_receipt = element "record_epic_check_publication" "Function" "Compare and set review publication generation; preserve previous pins." {
    properties {
        "cascade.semanticId" "element.code.teams.epic-check-receipt"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "record_epic_check_publication"
    }
}

code_watchdog_review_snapshot_to_code_watchdog_effective_policy = code_watchdog_review_snapshot -> code_watchdog_effective_policy "Normalizes effective mandatory policy" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-review-snapshot-to-code-watchdog-effective-policy"
    }
}

code_watchdog_epic_check_publication_to_code_teams_epic_check_receipt = code_watchdog_epic_check_publication -> code_teams_epic_check_receipt "Binds current Epic review generation" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-epic-check-publication-to-code-teams-epic-check-receipt"
    }
}

code_feature_open_review_repair_to_code_feature_mandatory_gates = code_feature_open_review_repair -> code_feature_mandatory_gates "Rechecks exact owner scope and mandatory evidence" {
    properties {
        "cascade.semanticId" "relationship.code-feature-open-review-repair-to-code-feature-mandatory-gates"
    }
}

code_epic_runtime_to_code_agent_mandatory_owner = code_epic_runtime -> code_agent_mandatory_owner "Binds canonical mandatory repair operation" {
    properties {
        "cascade.semanticId" "relationship.code-epic-runtime-to-code-agent-mandatory-owner"
    }
}

code_feature_runtime_to_code_agent_mandatory_owner = code_feature_runtime -> code_agent_mandatory_owner "Binds canonical mandatory repair operation" {
    properties {
        "cascade.semanticId" "relationship.code-feature-runtime-to-code-agent-mandatory-owner"
    }
}

code_task_runtime_to_code_task_mandatory_child = code_task_runtime -> code_task_mandatory_child "Binds the reserved child before launch" {
    properties {
        "cascade.semanticId" "relationship.code-task-runtime-to-code-task-mandatory-child"
    }
}

war_room_http_to_watchdog_component = war_room_http -> watchdog_component "Admits targeted observations. The merge proposal wakes the same review controller after host confirmation." {
    properties {
        "cascade.semanticId" "relationship.war-room-http-to-watchdog-component"
    }
}

code_dashboard_review_projection_to_code_dashboard_periodic_check = code_dashboard_review_projection -> code_dashboard_periodic_check "Projects stored review check evidence" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-projection-to-code-dashboard-periodic-check"
    }
}

code_workspace_mandatory_queue_refresh = element "_mandatory_queue_refresh_pending" "Function" "Retains a delayed mandatory authority event unread until matching evidence is refreshed." {
    properties {
        "cascade.semanticId" "element.code.workspace.mandatory-queue-refresh"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/kickoff.py"
        "cascade.sourceSymbol" "_mandatory_queue_refresh_pending"
    }
}

code_workspace_delivery_locked_to_code_workspace_mandatory_queue_refresh = code_workspace_delivery_locked -> code_workspace_mandatory_queue_refresh "Keeps delayed mandatory authority unread" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-delivery-locked-to-code-workspace-mandatory-queue-refresh"
    }
}

code_workspace_mandatory_queue_refresh_to_code_watchdog_fresh_failure = code_workspace_mandatory_queue_refresh -> code_watchdog_fresh_failure "Checks matching persisted failure freshness before queue staging" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-mandatory-queue-refresh-to-code-watchdog-fresh-failure"
    }
}

code_board_write = element "write_doc" "Function" "Routes live writes to the registered lifecycle owner and commits only document bytes." {
    properties {
        "cascade.semanticId" "element.code.board.write"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/store.py"
        "cascade.sourceSymbol" "write_doc"
    }
}

code_board_read = element "read_doc" "Function" "Projects the live owner for automated Git reads. Keeps non-Git reads on the physical board and preserves exact revision reads." {
    properties {
        "cascade.semanticId" "element.code.board.read"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/store.py"
        "cascade.sourceSymbol" "read_doc"
    }
}

code_workspace_operator_owner = element "automated_product_checkout" "Function" "Identifies protected automated product checkout independently of the tracking role." {
    properties {
        "cascade.semanticId" "element.code.workspace.operator-owner"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "automated_product_checkout"
    }
}

code_workspace_review_lookup = element "ArchitectureReviewStore._lookup_state" "Method" "Reuses a decoded runtime ledger only for unchanged file identity on one display store. Mutation reads and legacy verification stay independent." {
    properties {
        "cascade.semanticId" "element.code.workspace.review-lookup"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_review.py"
        "cascade.sourceSymbol" "ArchitectureReviewStore._lookup_state"
    }
}

code_workspace_review_store = element "ArchitectureReviewStore" "Class" "Persists review tuples, gate policy and promotion journals in the product runtime authority. Reuses unchanged runtime data within a display request and validates committed legacy provenance independently." {
    properties {
        "cascade.semanticId" "element.code.workspace.review-store"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_review.py"
        "cascade.sourceSymbol" "ArchitectureReviewStore"
    }
}

code_workspace_planning_architecture = element "require_planning_architecture" "Function" "Checks pinned planning and design evidence, comparing clean owning snapshots across histories at planning." {
    properties {
        "cascade.semanticId" "element.code.workspace.planning-architecture"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_review.py"
        "cascade.sourceSymbol" "require_planning_architecture"
    }
}

code_workspace_current_blob = element "_verify_current_blob" "Function" "Checks committed and working bytes for each reviewed path. Planning can compare independent histories while promotion enforces ancestry." {
    properties {
        "cascade.semanticId" "element.code.workspace.current-blob"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_review.py"
        "cascade.sourceSymbol" "_verify_current_blob"
    }
}

rel_workspace_planning_blob = code_workspace_planning_architecture -> code_workspace_current_blob "Checks design, contract and model fragments against authenticated pins" {
    properties {
        "cascade.semanticId" "relationship.workspace-planning-blob"
    }
}

rel_workspace_planning_architecture_review = code_workspace_planning_architecture -> code_workspace_review_store "Reads the exact planning review tuple and semantic comparison" {
    properties {
        "cascade.semanticId" "relationship.workspace-planning-architecture-review"
    }
}

rel_approval_epic_planning_architecture = code_approval_epic -> code_workspace_planning_architecture "Rechecks the architecture tuple signed by both Epic planning roles" {
    properties {
        "cascade.semanticId" "relationship.approval-epic-planning-architecture"
    }
}

code_epic_activate_owner = element "activate_epic_on_worktree" "Function" "Materializes the live Epic in the registered owner; retains operator brief for automated lifecycle." {
    properties {
        "cascade.semanticId" "element.code.epic.activate-owner"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/activation.py"
        "cascade.sourceSymbol" "activate_epic_on_worktree"
    }
}

code_watchdog_relocate = element "_relocate_active" "Function" "Activate the Feature in its own checkout. Retain source plans required by completed Tasks and preserve operator copies." {
    properties {
        "cascade.semanticId" "element.code.watchdog.relocate"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "_relocate_active"
    }
}

code_board_write_to_code_workspace_mutation_owner = code_board_write -> code_workspace_mutation_owner "Proves the destination before writing live lifecycle" {
    properties {
        "cascade.semanticId" "relationship.code-board-write-to-code-workspace-mutation-owner"
    }
}

code_board_read_to_code_workspace_board = code_board_read -> code_workspace_board "Reads the merged projection without granting mutation authority" {
    properties {
        "cascade.semanticId" "relationship.code-board-read-to-code-workspace-board"
    }
}

code_board_move_to_code_workspace_mutation_owner = code_board_move -> code_workspace_mutation_owner "Resolves the authoritative lifecycle destination" {
    properties {
        "cascade.semanticId" "relationship.code-board-move-to-code-workspace-mutation-owner"
    }
}

code_epic_activate_owner_to_code_workspace_operator_owner = code_epic_activate_owner -> code_workspace_operator_owner "Preserves protected product checkout" {
    properties {
        "cascade.semanticId" "relationship.code-epic-activate-owner-to-code-workspace-operator-owner"
    }
}

code_watchdog_relocate_to_code_workspace_operator_owner = code_watchdog_relocate -> code_workspace_operator_owner "Retains the operator source instead of deleting it" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-relocate-to-code-workspace-operator-owner"
    }
}

code_watchdog_activate_epic_to_code_epic_activate_owner = code_watchdog_activate_epic -> code_epic_activate_owner "Materializes the accepted activation in the owner" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-activate-epic-to-code-epic-activate-owner"
    }
}

code_watchdog_team_delivery = element "reconcile_team_delivery" "Function" "Fair bounded planning and delivery observation with a separate planning cadence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.team-delivery"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "reconcile_team_delivery"
    }
}

code_watchdog_team_observe = element "_observe" "Function" "Checks unpublished Epic trunk ancestry through postcheck, reads published Epic acceptance from its own review generation and joins owner, cursor, child handoffs and retired obligations." {
    properties {
        "cascade.semanticId" "element.code.watchdog.team-observe"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "_observe"
    }
}

code_watchdog_team_admit = element "reconcile_owner_delivery" "Function" "Recheck a new Architect receipt or overdue obligation and admit the exact missing role through the original queue and incident allowance." {
    properties {
        "cascade.semanticId" "element.code.watchdog.team-admit"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "reconcile_owner_delivery"
    }
}

code_watchdog_team_postcheck = element "record_team_delivery_restoration" "Function" "Re-read original consumed input and independently verify the exact planning receipt or original closeout evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.team-postcheck"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/incident_postcheck.py"
        "cascade.sourceSymbol" "record_team_delivery_restoration"
    }
}

code_watchdog_team_turn = element "team_delivery_turn" "Function" "Fence the exact requested role and current evidence under the lifecycle lock before binding the original provider operation." {
    properties {
        "cascade.semanticId" "element.code.watchdog.team-turn"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "team_delivery_turn"
    }
}

code_workspace_team_filter = element "filter_team_delivery_events" "Function" "Revalidate the inquiry and preserve ordinary input. Consume the exact repair merge already handed to publication." {
    properties {
        "cascade.semanticId" "element.code.workspace.team-filter"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "filter_team_delivery_events"
    }
}

code_workspace_reconciliation_receipt = element "validate_reconciliation_closeout" "Function" "Verify exact implementation revision, accepted architecture and reconciled receipt independently." {
    properties {
        "cascade.semanticId" "element.code.workspace.reconciliation-receipt"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/reconciliation.py"
        "cascade.sourceSymbol" "validate_reconciliation_closeout"
    }
}

code_workspace_receipt_store = element "ReconciliationReceiptStore" "Class" "Read or initialize exact committed legacy bytes, append in target runtime atomically under the lifecycle fence; refuse unproved evidence and reopen runtime on restart." {
    properties {
        "cascade.semanticId" "element.code.workspace.receipt-store"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/reconciliation.py"
        "cascade.sourceSymbol" "ReconciliationReceiptStore"
    }
}

code_workspace_record_receipt = element "record_reconciliation_receipt" "Function" "Validate exact implementation, architecture and acceptance holds before authorized append under the lifecycle lock." {
    properties {
        "cascade.semanticId" "element.code.workspace.record-receipt"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/reconciliation.py"
        "cascade.sourceSymbol" "record_reconciliation_receipt"
    }
}

code_workspace_historical_receipts = element "_receipt_commit_map" "Function" "Read receipt commit identities only from the requested committed historical baseline; never substitute mutable runtime receipts." {
    properties {
        "cascade.semanticId" "element.code.workspace.historical-receipts"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/historical_inventory.py"
        "cascade.sourceSymbol" "_receipt_commit_map"
    }
}

code_workspace_receipt_context = element "_target_commit_evidence" "Function" "Project reachable exact receipt-bound revisions from the live authority; unavailable evidence stays explicit." {
    properties {
        "cascade.semanticId" "element.code.workspace.receipt-context"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_context.py"
        "cascade.sourceSymbol" "_target_commit_evidence"
    }
}

code_workspace_receipt_browse = element "_read_receipt_state" "Function" "Read current receipt history for revision associations with pinned review units." {
    properties {
        "cascade.semanticId" "element.code.workspace.receipt-browse"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_browsing.py"
        "cascade.sourceSymbol" "_read_receipt_state"
    }
}

code_workspace_record_to_receipt_store = code_workspace_record_receipt -> code_workspace_receipt_store "Append validated identity, retaining earlier receipts" {
    properties {
        "cascade.semanticId" "relationship.workspace-record-to-receipt-store"
    }
}

code_workspace_validator_to_receipt_store = code_workspace_reconciliation_receipt -> code_workspace_receipt_store "Read exact current receipt or refuse missing or stale evidence" {
    properties {
        "cascade.semanticId" "relationship.workspace-validator-to-receipt-store"
    }
}

code_workspace_record_to_reviews = code_workspace_record_receipt -> code_workspace_review_store "Verify exact reviewed baseline and promotion hold" {
    properties {
        "cascade.semanticId" "relationship.workspace-record-to-reviews"
    }
}

code_workspace_validator_to_reviews = code_workspace_reconciliation_receipt -> code_workspace_review_store "Recheck accepted baseline, affected scope and promotion" {
    properties {
        "cascade.semanticId" "relationship.workspace-validator-to-reviews"
    }
}

code_workspace_context_to_receipt_store = code_workspace_receipt_context -> code_workspace_receipt_store "Read live receipt-bound commit evidence" {
    properties {
        "cascade.semanticId" "relationship.workspace-context-to-receipt-store"
    }
}

code_workspace_browse_to_receipt_store = code_workspace_receipt_browse -> code_workspace_receipt_store "Read the same live authority" {
    properties {
        "cascade.semanticId" "relationship.workspace-browse-to-receipt-store"
    }
}

code_watchdog_poll_reviews_to_code_watchdog_team_delivery = code_watchdog_poll_reviews -> code_watchdog_team_delivery "Use independent planning and closeout deadlines" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-poll-reviews-to-code-watchdog-team-delivery"
    }
}

code_watchdog_team_delivery_to_code_watchdog_team_admit = code_watchdog_team_delivery -> code_watchdog_team_admit "Observe and fence bounded owners" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-delivery-to-code-watchdog-team-admit"
    }
}

code_watchdog_team_admit_to_code_watchdog_team_observe = code_watchdog_team_admit -> code_watchdog_team_observe "Inspect exact owner obligation" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-admit-to-code-watchdog-team-observe"
    }
}

code_watchdog_team_admit_to_code_task_capture_recovery = code_watchdog_team_admit -> code_task_capture_recovery "Reuse durable idempotent owner inquiry" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-admit-to-code-task-capture-recovery"
    }
}

code_watchdog_team_admit_to_code_task_budget_bind = code_watchdog_team_admit -> code_task_budget_bind "Bind and retain original finite allowance" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-admit-to-code-task-budget-bind"
    }
}

code_watchdog_team_admit_to_code_watchdog_team_postcheck = code_watchdog_team_admit -> code_watchdog_team_postcheck "Recheck original proof independently" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-admit-to-code-watchdog-team-postcheck"
    }
}

code_watchdog_team_postcheck_to_code_workspace_reconciliation_receipt = code_watchdog_team_postcheck -> code_workspace_reconciliation_receipt "Verify exact owed architecture receipt" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-postcheck-to-code-workspace-reconciliation-receipt"
    }
}

code_watchdog_team_observe_to_code_workspace_owner_live = code_watchdog_team_observe -> code_workspace_owner_live "Join a live graph writer" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-observe-to-code-workspace-owner-live"
    }
}

code_workspace_delivery_locked_to_code_workspace_team_filter = code_workspace_delivery_locked -> code_workspace_team_filter "Fence or defer original inquiry while advancing the batch cursor" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-delivery-locked-to-code-workspace-team-filter"
    }
}

code_workspace_team_filter_to_code_watchdog_team_observe = code_workspace_team_filter -> code_watchdog_team_observe "Refresh original evidence before staging" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-team-filter-to-code-watchdog-team-observe"
    }
}

code_agent_mandatory_owner_to_code_watchdog_team_turn = code_agent_mandatory_owner -> code_watchdog_team_turn "Bind team request to canonical provider budget" {
    properties {
        "cascade.semanticId" "relationship.code-agent-mandatory-owner-to-code-watchdog-team-turn"
    }
}

code_watchdog_team_turn_to_code_task_budget_bind = code_watchdog_team_turn -> code_task_budget_bind "Preserve exact original incident identity" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-turn-to-code-task-budget-bind"
    }
}

code_teams_runtime_to_code_watchdog_team_turn = code_teams_runtime -> code_watchdog_team_turn "Meter scoped delivery investigation" {
    properties {
        "cascade.semanticId" "relationship.code-teams-runtime-to-code-watchdog-team-turn"
    }
}

code_http_team_recheck = element "recheck_team_delivery" "Function" "Revalidate a single stored token under the existing lifecycle lock; delegate bounded owner observation, never interpret a browser repair command." {
    properties {
        "cascade.semanticId" "element.code.http.team-recheck"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/team_checks.py"
        "cascade.sourceSymbol" "recheck_team_delivery"
    }
}

code_dashboard_team_checks = element "team_delivery_views" "Function" "Read a bounded atomic action ledger and review registry for active and closing owners including those without an open review." {
    properties {
        "cascade.semanticId" "element.code.dashboard.team-checks"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/team_checks.py"
        "cascade.sourceSymbol" "team_delivery_views"
    }
}

code_dashboard_team_projection = element "_team_check" "Function" "Validate original check identity, material, freshness and independent request restoration; unavailable evidence cannot establish health." {
    properties {
        "cascade.semanticId" "element.code.dashboard.team-projection"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/team_checks.py"
        "cascade.sourceSymbol" "_team_check"
    }
}

code_dashboard_trunk_inspection = element "trunk_inspection_projection" "Function" "Project exact stored operator trunk heads, branch, ancestry, bounded paths, ownership and preservation prerequisite independently of remote acceptance." {
    properties {
        "cascade.semanticId" "element.code.dashboard.trunk-inspection"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "trunk_inspection_projection"
    }
}

code_dashboard_review_obligation = element "recoveryObligation" "Function" "Shows remaining original publication or postcheck, independent restoration and evidence age on refresh." {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-obligation"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/open_reviews_pane.js"
        "cascade.sourceSymbol" "recoveryObligation"
    }
}

code_dashboard_review_detail = element "appendAccountableReviewState" "Function" "Reads the shared obligation for board rows and the selected Feature room." {
    properties {
        "cascade.semanticId" "element.code.dashboard.review-detail"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "appendAccountableReviewState"
    }
}

code_dashboard_team_check_ui = element "renderTeamCheckCard" "Function" "Render stored owner obligations and exact decision links beside the observation-only recheck." {
    properties {
        "cascade.semanticId" "element.code.dashboard.team-check-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/open_reviews_pane.js"
        "cascade.sourceSymbol" "renderTeamCheckCard"
    }
}

code_http_review_get_to_dashboard_team_checks = code_http_review_get -> code_dashboard_team_checks "Read stored obligations including owners without open reviews" {
    properties {
        "cascade.semanticId" "relationship.code-http-review-get-to-dashboard-team-checks"
    }
}

code_dashboard_team_checks_to_team_projection = code_dashboard_team_checks -> code_dashboard_team_projection "Project bounded stored observation and original request" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-team-checks-to-team-projection"
    }
}

code_dashboard_team_checks_to_epic_delivery = code_dashboard_team_checks -> code_dashboard_epic_delivery_projection "Decode stored remote acceptance and local sync independently" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-team-checks-to-epic-delivery"
    }
}

code_dashboard_epic_delivery_to_trunk_inspection = code_dashboard_epic_delivery_projection -> code_dashboard_trunk_inspection "Validate exact bounded persisted trunk inspection" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-epic-delivery-to-trunk-inspection"
    }
}

code_dashboard_review_ui_to_team_check_ui = code_dashboard_review_ui -> code_dashboard_team_check_ui "Render separate team obligation rows on passive refresh" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-ui-to-team-check-ui"
    }
}

code_dashboard_team_check_ui_to_periodic_ui = code_dashboard_team_check_ui -> code_dashboard_periodic_ui "Reuse common periodic evidence rendering" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-team-check-ui-to-periodic-ui"
    }
}

code_http_review_recheck_to_team_recheck = code_http_review_recheck -> code_http_team_recheck "Authenticate one current stored team token" {
    properties {
        "cascade.semanticId" "relationship.code-http-review-recheck-to-team-recheck"
    }
}

code_http_team_recheck_to_watchdog_team_admit = code_http_team_recheck -> code_watchdog_team_admit "Refresh bounded observation without admitting an owner request" {
    properties {
        "cascade.semanticId" "relationship.code-http-team-recheck-to-watchdog-team-admit"
    }
}

code_http_team_recheck_to_team_projection = code_http_team_recheck -> code_dashboard_team_projection "Revalidate the exact display revision under lifecycle lock" {
    properties {
        "cascade.semanticId" "relationship.code-http-team-recheck-to-team-projection"
    }
}

code_board_cancel = element "cancel_work_item" "Function" "Prove the physical owner, persist the admitted checkpoint and resume cleanup or feedback." {
    properties {
        "cascade.semanticId" "element.code.board.cancel"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/cancellation.py"
        "cascade.sourceSymbol" "cancel_work_item"
    }
}

code_board_feedback = element "record_parent_cancellation_feedback" "Function" "Resolve the surviving parent, reconcile committed retained evidence and publish one decision." {
    properties {
        "cascade.semanticId" "element.code.board.feedback"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/cancellation_feedback.py"
        "cascade.sourceSymbol" "record_parent_cancellation_feedback"
    }
}

code_board_disposition = element "choose_cancellation_disposition" "Function" "Rejoin the authenticated answer and apply one disposition to canonical parent feedback." {
    properties {
        "cascade.semanticId" "element.code.board.disposition"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/cancellation_feedback.py"
        "cascade.sourceSymbol" "choose_cancellation_disposition"
    }
}

code_board_cancel_to_feedback = code_board_cancel -> code_board_feedback "Record or recover parent feedback after terminal cleanup" {
    properties {
        "cascade.semanticId" "relationship.code-board-cancel-to-feedback"
    }
}

code_board_disposition_to_cancel = code_board_disposition -> code_board_cancel "Apply the selected parent cancellation" {
    properties {
        "cascade.semanticId" "relationship.code-board-disposition-to-cancel"
    }
}

code_epic_readiness = element "compute_epic_plan_readiness" "Function" "Reads the canonical plan revision, current role sign-offs and outstanding approval prerequisites." {
    properties {
        "cascade.semanticId" "element.code.epic.readiness"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/plan_readiness.py"
        "cascade.sourceSymbol" "compute_epic_plan_readiness"
    }
}

code_epic_signoff = element "sign_off_epic_plan" "Function" "Checks the caller and current proposal before persisting the revision-bound role receipt." {
    properties {
        "cascade.semanticId" "element.code.epic.signoff"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/planning_signoffs.py"
        "cascade.sourceSymbol" "sign_off_epic_plan"
    }
}

code_task_decision = element "record_owner_decision" "Function" "Stores a stable decision identity and matching metadata under the original action." {
    properties {
        "cascade.semanticId" "element.code.task.decision"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "record_owner_decision"
    }
}

code_task_resolution = element "record_owner_resolution" "Function" "Rejoins an identical resolution and refuses a different answer to the same resolved decision." {
    properties {
        "cascade.semanticId" "element.code.task.resolution"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "record_owner_resolution"
    }
}

code_workspace_fetch_target = element "_fetch_target" "Function" "Fetches the configured remote branch and returns its commit for trunk inspection and history verification." {
    properties {
        "cascade.semanticId" "element.code.workspace.fetch-target"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/closeout.py"
        "cascade.sourceSymbol" "_fetch_target"
    }
}

code_board_dispatch_gate = element "cancellation_dispatch_gated" "Function" "Holds dispatch and parent closeout on missing, unproved or unresolved cancellation evidence." {
    properties {
        "cascade.semanticId" "element.code.board.dispatch-gate"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/cancellation_feedback.py"
        "cascade.sourceSymbol" "cancellation_dispatch_gated"
    }
}

code_epic_signoff_to_code_workspace_planning_architecture = code_epic_signoff -> code_workspace_planning_architecture "Checks the published proposal for the current plan" {
    properties {
        "cascade.semanticId" "relationship.code-epic-signoff-to-code-workspace-planning-architecture"
    }
}

code_approval_epic_to_code_epic_readiness = code_approval_epic -> code_epic_readiness "Requires current planning readiness through the approval gate" {
    properties {
        "cascade.semanticId" "relationship.code-approval-epic-to-code-epic-readiness"
    }
}

code_teams_publication_to_code_task_decision = code_teams_publish_candidate -> code_task_decision "Persists an owner decision on the original action" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-task-decision"
    }
}

code_teams_publication_to_code_task_resolution = code_teams_publish_candidate -> code_task_resolution "Records a matching owner resolution" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-task-resolution"
    }
}

code_workspace_inspect_trunk_to_code_workspace_fetch_target = code_workspace_inspect_trunk -> code_workspace_fetch_target "Pins the freshly observed remote head" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-inspect-trunk-to-code-workspace-fetch-target"
    }
}

code_workspace_closeout_history_to_code_workspace_fetch_target = code_workspace_closeout_history -> code_workspace_fetch_target "Refreshes the target around history inspection" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-closeout-history-to-code-workspace-fetch-target"
    }
}

code_watchdog_dispatch_to_code_board_dispatch_gate = code_watchdog_dispatch -> code_board_dispatch_gate "Reads parent feedback during Task admission" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-dispatch-to-code-board-dispatch-gate"
    }
}

rel_handoff_replay = watchdog_component -> workspace_component "Routes one overdue exact role or owed closeout receipt through the registered queue and checkpoint" {
    properties {
        "cascade.semanticId" "relationship.handoff-replay"
    }
}

rel_operator_answer = war_room_http -> supervisor "Delegates the local operator’s generation-bound answer to Workspace for queue delivery or Board disposition" {
    properties {
        "cascade.semanticId" "relationship.operator-answer"
    }
}

rel_checkout_decision = workspace_component -> task_team "Persists generation-bound operator decisions and durable answer delivery on original actions" {
    properties {
        "cascade.semanticId" "relationship.checkout-decision"
    }
}

rel_supersede_feature = epic_team -> board_component "Requests direct Feature supersession against canonical plan and authority evidence" {
    properties {
        "cascade.semanticId" "relationship.supersede-feature"
    }
}

rel_supersede_task = feature_team -> board_component "Requests direct Task supersession against canonical plan and authority evidence" {
    properties {
        "cascade.semanticId" "relationship.supersede-task"
    }
}

code_epic_current_signoffs = element "current_valid_sign_offs" "Function" "Reuses original role receipts for identical plan blobs and current dependency evidence, with an architecture-unit fence when supplied." {
    properties {
        "cascade.semanticId" "element.code.epic.current-signoffs"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/planning_signoffs.py"
        "cascade.sourceSymbol" "current_valid_sign_offs"
    }
}

code_epic_canonical_plan_revision = element "canonical_plan_revision" "Function" "Resolves the committed Epic plan revision used to select current sign-off receipts." {
    properties {
        "cascade.semanticId" "element.code.epic.canonical-plan-revision"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/planning_signoffs.py"
        "cascade.sourceSymbol" "canonical_plan_revision"
    }
}

code_epic_signoffs_plan_revision = code_epic_current_signoffs -> code_epic_canonical_plan_revision "Selects the current plan revision when no revision is supplied" {
    properties {
        "cascade.semanticId" "relationship.code-epic-signoffs-plan-revision"
    }
}

code_epic_readiness_to_current_signoffs = code_epic_readiness -> code_epic_current_signoffs "Determines which roles still owe a receipt for this plan" {
    properties {
        "cascade.semanticId" "relationship.code-epic-readiness-to-current-signoffs"
    }
}

code_watchdog_epic_planning_observation = element "_observe_epic_planning" "Function" "Reads durable queue and SQLite state, exact Epic plan readiness and the current missing role." {
    properties {
        "cascade.semanticId" "element.code.watchdog.epic-planning-observation"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "_observe_epic_planning"
    }
}

code_watchdog_lifecycle_progress = element "_lifecycle_progress" "Function" "Preserve progress and clock safety across restart. A verified new Architect handoff can proceed before the idle threshold." {
    properties {
        "cascade.semanticId" "element.code.watchdog.lifecycle-progress"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "_lifecycle_progress"
    }
}

code_epic_role_receives_input = element "_role_receives_input" "Function" "Routes only the admitted role for a scoped Watchdog inquiry while preserving ordinary sequential graph input." {
    properties {
        "cascade.semanticId" "element.code.epic.role-receives-input"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/graph.py"
        "cascade.sourceSymbol" "_role_receives_input"
    }
}

rel_watchdog_epic_planning_readiness = watchdog_component -> epic_team "Observes current plan readiness and the owed role receipt" {
    properties {
        "cascade.semanticId" "relationship.watchdog-epic-planning-readiness"
    }
}

rel_watchdog_observe_epic_planning = code_watchdog_team_observe -> code_watchdog_epic_planning_observation "Inspects exact planning evidence" {
    properties {
        "cascade.semanticId" "relationship.watchdog-observe-epic-planning"
    }
}

rel_watchdog_epic_planning_read = code_watchdog_epic_planning_observation -> code_epic_readiness "Reads published architecture and dependency-bound sign-offs" {
    properties {
        "cascade.semanticId" "relationship.watchdog-epic-planning-read"
    }
}

rel_watchdog_team_progress = code_watchdog_team_admit -> code_watchdog_lifecycle_progress "Carries durable time and progress before admission" {
    properties {
        "cascade.semanticId" "relationship.watchdog-team-progress"
    }
}

rel_watchdog_team_restore_planning = code_watchdog_team_postcheck -> code_watchdog_team_observe "Independently re-observes the original planning or closeout gate" {
    properties {
        "cascade.semanticId" "relationship.watchdog-team-restore-planning"
    }
}

rel_epic_graph_role_fence = code_epic_graph -> code_epic_role_receives_input "Skips the other role for scoped recovery" {
    properties {
        "cascade.semanticId" "relationship.epic-graph-role-fence"
    }
}

rel_epic_role_fence_runtime = code_epic_role_receives_input -> code_epic_runtime "Allows the selected role into metered execution" {
    properties {
        "cascade.semanticId" "relationship.epic-role-fence-runtime"
    }
}

code_watchdog_team_delivery_role = element "team_delivery_role" "Function" "Resolves the requested role from the exact owner action for the Epic graph." {
    properties {
        "cascade.semanticId" "element.code.watchdog.team-delivery-role"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "team_delivery_role"
    }
}

rel_epic_role_fence_ledger = code_epic_role_receives_input -> code_watchdog_team_delivery_role "Looks up the admitted role on the persisted request" {
    properties {
        "cascade.semanticId" "relationship.epic-role-fence-ledger"
    }
}

code_workspace_operator_publish = element "publish_operator_request" "Function" "Proves canonical ownership and records a bounded decision on the original action." {
    properties {
        "cascade.semanticId" "element.code.workspace.operator-publish"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_decisions.py"
        "cascade.sourceSymbol" "publish_operator_request"
    }
}

code_workspace_operator_submit = element "submit_operator_answer" "Function" "Saves the scoped operator answer before queue delivery or applying the deterministic cancellation disposition." {
    properties {
        "cascade.semanticId" "element.code.workspace.operator-submit"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_decisions.py"
        "cascade.sourceSymbol" "submit_operator_answer"
    }
}

code_workspace_operator_replay = element "replay_operator_answers" "Function" "Reconciles lost queue acknowledgement from existing durable answers." {
    properties {
        "cascade.semanticId" "element.code.workspace.operator-replay"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_decisions.py"
        "cascade.sourceSymbol" "replay_operator_answers"
    }
}

code_workspace_operator_turn = element "operator_answer_turn" "Function" "Fences request, owner and role before reusing the original provider budget. Rechecks the Watchdog obligation and the Epic planning clock." {
    properties {
        "cascade.semanticId" "element.code.workspace.operator-turn"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_decisions.py"
        "cascade.sourceSymbol" "operator_answer_turn"
    }
}

code_task_operator_request = element "record_operator_request" "Function" "Serializes an immutable request for one action generation in executions.json." {
    properties {
        "cascade.semanticId" "element.code.task.operator-request"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/operator_decisions.py"
        "cascade.sourceSymbol" "record_operator_request"
    }
}

code_task_current_operator_request = element "has_current_operator_request" "Function" "Check for a current human decision request on the incident before queueing or starting an idle reminder." {
    properties {
        "cascade.semanticId" "element.code.task.current-operator-request"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/operator_decisions.py"
        "cascade.sourceSymbol" "has_current_operator_request"
    }
}

code_task_operator_answer = element "record_operator_answer" "Function" "Compares displayed generation and evidence and stores one immutable answer." {
    properties {
        "cascade.semanticId" "element.code.task.operator-answer"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/operator_decisions.py"
        "cascade.sourceSymbol" "record_operator_answer"
    }
}

code_task_operator_read = element "read_operator_decisions" "Function" "Provides bounded passive presentation, answer, queue and outcome evidence." {
    properties {
        "cascade.semanticId" "element.code.task.operator-read"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/operator_decisions.py"
        "cascade.sourceSymbol" "read_operator_decisions"
    }
}

workspace_operator_publish_to_task_operator_request = code_workspace_operator_publish -> code_task_operator_request "Writes the immutable owner request" {
    properties {
        "cascade.semanticId" "relationship.workspace-operator-publish-to-task-operator-request"
    }
}

workspace_operator_submit_to_task_operator_answer = code_workspace_operator_submit -> code_task_operator_answer "Persists authenticated input before delivery" {
    properties {
        "cascade.semanticId" "relationship.workspace-operator-submit-to-task-operator-answer"
    }
}

workspace_resume_to_workspace_operator_replay = code_workspace_resume -> code_workspace_operator_replay "Reconciles saved answers after restart" {
    properties {
        "cascade.semanticId" "relationship.workspace-resume-to-workspace-operator-replay"
    }
}

agent_mandatory_owner_to_workspace_operator_turn = code_agent_mandatory_owner -> code_workspace_operator_turn "Admits only the scoped answer role against the original budget" {
    properties {
        "cascade.semanticId" "relationship.agent-mandatory-owner-to-workspace-operator-turn"
    }
}

workspace_operator_turn_to_task_budget_read = code_workspace_operator_turn -> code_task_budget_read "Inspects the original incident allowance" {
    properties {
        "cascade.semanticId" "relationship.workspace-operator-turn-to-task-budget-read"
    }
}

task_operator_request_to_task_operator_answer = code_task_operator_request -> code_task_operator_answer "Binds allowed answer form and displayed evidence" {
    properties {
        "cascade.semanticId" "relationship.task-operator-request-to-task-operator-answer"
    }
}

task_operator_answer_to_task_operator_read = code_task_operator_answer -> code_task_operator_read "Exposes saved input and independent delivery facts" {
    properties {
        "cascade.semanticId" "relationship.task-operator-answer-to-task-operator-read"
    }
}

code_workspace_operator_reconcile = element "_reconcile_operator_answer" "Function" "Joins a surviving owner event or appends it once under the lifecycle lock before recording queue acknowledgement." {
    properties {
        "cascade.semanticId" "element.code.workspace.operator-reconcile"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_decisions.py"
        "cascade.sourceSymbol" "_reconcile_operator_answer"
    }
}

workspace_operator_submit_to_workspace_operator_reconcile = code_workspace_operator_submit -> code_workspace_operator_reconcile "Reconciles the event for a saved answer" {
    properties {
        "cascade.semanticId" "relationship.workspace-operator-submit-to-workspace-operator-reconcile"
    }
}

workspace_operator_replay_to_workspace_operator_reconcile = code_workspace_operator_replay -> code_workspace_operator_reconcile "Rejoins missing acknowledgement by exact dispatch identity" {
    properties {
        "cascade.semanticId" "relationship.workspace-operator-replay-to-workspace-operator-reconcile"
    }
}

workspace_operator_reconcile_to_workspace_queue_kickoff = code_workspace_operator_reconcile -> code_workspace_queue_kickoff "Schedules durable queue delivery" {
    properties {
        "cascade.semanticId" "relationship.workspace-operator-reconcile-to-workspace-queue-kickoff"
    }
}

code_http_operator_request = element "handle_get_operator_request" "Function" "Reads one exact bounded request, including cancellation evidence, through the passive Workspace reader." {
    properties {
        "cascade.semanticId" "element.code.http.operator-request"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/operator_requests.py"
        "cascade.sourceSymbol" "handle_get_operator_request"
    }
}

code_http_operator_answer = element "handle_post_operator_answer" "Function" "Attributes the local operator and submits the displayed generation and evidence binding through Workspace." {
    properties {
        "cascade.semanticId" "element.code.http.operator-answer"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/operator_requests.py"
        "cascade.sourceSymbol" "handle_post_operator_answer"
    }
}

code_dashboard_work_delivery = element "work_delivery_views" "Function" "Reads one atomic ledger for the board and plan detail, including idle owners." {
    properties {
        "cascade.semanticId" "element.code.dashboard.work-delivery"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/team_checks.py"
        "cascade.sourceSymbol" "work_delivery_views"
    }
}

code_dashboard_operator_request_summaries = element "operator_request_summaries" "Function" "Indexes bounded decision links for the accountable owner and affected work." {
    properties {
        "cascade.semanticId" "element.code.dashboard.operator-request-summaries"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/operator_requests.py"
        "cascade.sourceSymbol" "operator_request_summaries"
    }
}

code_dashboard_operator_card = element "appendDecisionLinks" "Function" "Shows decision status and links to the exact request by keyboard." {
    properties {
        "cascade.semanticId" "element.code.dashboard.operator-card"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/operator_decision_ui.js"
        "cascade.sourceSymbol" "appendDecisionLinks"
    }
}

code_dashboard_operator_detail = element "mountOperatorDecision" "Function" "Reads the exact decision linked from the card and reconciles the displayed outcome." {
    properties {
        "cascade.semanticId" "element.code.dashboard.operator-detail"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/operator_decision_ui.js"
        "cascade.sourceSymbol" "mountOperatorDecision"
    }
}

code_dashboard_operator_form = element "renderOperatorRequest" "Function" "Shows bounded evidence and answer choices and submits only an explicit form action." {
    properties {
        "cascade.semanticId" "element.code.dashboard.operator-form"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/operator_decision_ui.js"
        "cascade.sourceSymbol" "renderOperatorRequest"
    }
}

http_handler_to_operator_request = code_http_handler -> code_http_operator_request "Routes a passive exact request read" {
    properties {
        "cascade.semanticId" "relationship.http-handler-to-operator-request"
    }
}

http_handler_to_operator_answer = code_http_handler -> code_http_operator_answer "Routes explicit answer submission" {
    properties {
        "cascade.semanticId" "relationship.http-handler-to-operator-answer"
    }
}

http_operator_request_to_task_reader = code_http_operator_request -> code_task_operator_read "Reads through the Workspace decision API" {
    properties {
        "cascade.semanticId" "relationship.http-operator-request-to-task-reader"
    }
}

http_operator_answer_to_workspace = code_http_operator_answer -> code_workspace_operator_submit "Delegates generation validation, save and queue reconciliation" {
    properties {
        "cascade.semanticId" "relationship.http-operator-answer-to-workspace"
    }
}

dashboard_board_to_work_delivery = code_dashboard_board_columns -> code_dashboard_work_delivery "Joins stored evidence onto board metadata" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-to-work-delivery"
    }
}

dashboard_router_to_work_delivery = code_dashboard_router -> code_dashboard_work_delivery "Joins the same stored evidence onto plan metadata" {
    properties {
        "cascade.semanticId" "relationship.dashboard-router-to-work-delivery"
    }
}

dashboard_work_delivery_to_team_projection = code_dashboard_work_delivery -> code_dashboard_team_projection "Reuses the stored Watchdog observation projection" {
    properties {
        "cascade.semanticId" "relationship.dashboard-work-delivery-to-team-projection"
    }
}

dashboard_work_delivery_to_operator_summaries = code_dashboard_work_delivery -> code_dashboard_operator_request_summaries "Indexes decision links in one ledger snapshot" {
    properties {
        "cascade.semanticId" "relationship.dashboard-work-delivery-to-operator-summaries"
    }
}

dashboard_team_checks_to_operator_summaries = code_dashboard_team_checks -> code_dashboard_operator_request_summaries "Indexes decision links for the stored observation cards" {
    properties {
        "cascade.semanticId" "relationship.dashboard-team-checks-to-operator-summaries"
    }
}

dashboard_team_check_to_operator_card = code_dashboard_team_check_ui -> code_dashboard_operator_card "Adds the exact request link beside observation-only recheck" {
    properties {
        "cascade.semanticId" "relationship.dashboard-team-check-to-operator-card"
    }
}

dashboard_operator_card_to_detail = code_dashboard_operator_card -> code_dashboard_operator_detail "Opens the linked durable request on its owner plan" {
    properties {
        "cascade.semanticId" "relationship.dashboard-operator-card-to-detail"
    }
}

dashboard_operator_detail_to_http = code_dashboard_operator_detail -> code_http_operator_request "Reads exact request and outcome without waking the owner" {
    properties {
        "cascade.semanticId" "relationship.dashboard-operator-detail-to-http"
    }
}

dashboard_operator_detail_to_form = code_dashboard_operator_detail -> code_dashboard_operator_form "Renders the selected request and its saved outcome" {
    properties {
        "cascade.semanticId" "relationship.dashboard-operator-detail-to-form"
    }
}

dashboard_operator_form_to_http = code_dashboard_operator_form -> code_http_operator_answer "Submits one explicit choice or free-text answer" {
    properties {
        "cascade.semanticId" "relationship.dashboard-operator-form-to-http"
    }
}

code_dashboard_operator_verification = element "operator_request_verification" "Function" "Projects the original Watchdog restoration independently of the decision save, queue, and owner turn." {
    properties {
        "cascade.semanticId" "element.code.dashboard.operator-verification"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/team_checks.py"
        "cascade.sourceSymbol" "operator_request_verification"
    }
}

http_operator_request_to_verification = code_http_operator_request -> code_dashboard_operator_verification "Shows independent verification on the exact request" {
    properties {
        "cascade.semanticId" "relationship.http-operator-request-to-verification"
    }
}

dashboard_operator_summaries_to_verification = code_dashboard_operator_request_summaries -> code_dashboard_operator_verification "Shows independent verification on the matching card" {
    properties {
        "cascade.semanticId" "relationship.dashboard-operator-summaries-to-verification"
    }
}

dashboard_operator_verification_to_team_projection = code_dashboard_operator_verification -> code_dashboard_team_projection "Matches the stored Watchdog result against action and material identities" {
    properties {
        "cascade.semanticId" "relationship.dashboard-operator-verification-to-team-projection"
    }
}

code_watchdog_approved_epic_planning = element "_observe_approved_epic_planning" "Function" "Rechecks an approved Epic against the original architecture unit and dependency-bound role receipts for Watchdog postcheck." {
    properties {
        "cascade.semanticId" "element.code.watchdog.approved-epic-planning"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/team_delivery.py"
        "cascade.sourceSymbol" "_observe_approved_epic_planning"
    }
}

code_workspace_epic_approval_transition = element "_verify_epic_approval_transition" "Function" "Proves the single approval-only document commit from the pinned Epic plan and rechecks the live document." {
    properties {
        "cascade.semanticId" "element.code.workspace.epic-approval-transition"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_review.py"
        "cascade.sourceSymbol" "_verify_epic_approval_transition"
    }
}

rel_watchdog_observe_approved_epic = code_watchdog_team_observe -> code_watchdog_approved_epic_planning "Rechecks the original planning obligation after human approval" {
    properties {
        "cascade.semanticId" "relationship.watchdog-observe-approved-epic"
    }
}

rel_watchdog_approved_epic_architecture = code_watchdog_approved_epic_planning -> code_workspace_planning_architecture "Requires the original proposal and independently proved approval-only transition" {
    properties {
        "cascade.semanticId" "relationship.watchdog-approved-epic-architecture"
    }
}

rel_watchdog_approved_epic_signoffs = code_watchdog_approved_epic_planning -> code_epic_current_signoffs "Reads both current dependency-bound receipts at the original revision" {
    properties {
        "cascade.semanticId" "relationship.watchdog-approved-epic-signoffs"
    }
}

rel_workspace_planning_approval_transition = code_workspace_planning_architecture -> code_workspace_epic_approval_transition "Verifies only the approval document delta and still checks current architecture" {
    properties {
        "cascade.semanticId" "relationship.workspace-planning-approval-transition"
    }
}

code_workspace_checkout_capture = element "capture_operator_checkout" "Function" "Pins a registered owner and exact Git generation. Saves an independent local repository, raw index and physical bytes after restoration proof." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-capture"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_recovery.py"
        "cascade.sourceSymbol" "capture_operator_checkout"
    }
}

code_workspace_checkout_reconstruct = element "reconstruct_operator_checkout" "Function" "Reopens a completed capture and verifies refs, stage entries and physical bytes in a disposable detached Git worktree." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-reconstruct"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_recovery.py"
        "cascade.sourceSymbol" "reconstruct_operator_checkout"
    }
}

code_workspace_checkout_reopen = element "open_checkout_capture" "Function" "Rejoins the same content-addressed capture and verifies it before returning a recovery reference." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-reopen"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_recovery.py"
        "cascade.sourceSymbol" "open_checkout_capture"
    }
}

code_workspace_checkout_rehearse = element "rehearse_operator_checkout" "Function" "Fences the exact target, classifies scoped intent and records private committed, staged and working candidate trees or a typed hold." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-rehearse"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_recovery.py"
        "cascade.sourceSymbol" "rehearse_operator_checkout"
    }
}

code_workspace_capture_to_inspect = code_workspace_checkout_capture -> code_workspace_inspect_trunk "Rechecks original checkout generation and freshly fetched target" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-capture-to-inspect"
    }
}

code_workspace_capture_to_reopen = code_workspace_checkout_capture -> code_workspace_checkout_reopen "Returns only a reopened completed capture" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-capture-to-reopen"
    }
}

code_workspace_reopen_to_reconstruct = code_workspace_checkout_reopen -> code_workspace_checkout_reconstruct "Proves independent restoration" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-reopen-to-reconstruct"
    }
}

code_workspace_rehearse_to_reopen = code_workspace_checkout_rehearse -> code_workspace_checkout_reopen "Requires an intact completed capture" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-rehearse-to-reopen"
    }
}

code_workspace_rehearse_to_inspect = code_workspace_checkout_rehearse -> code_workspace_inspect_trunk "Fences the configured remote target before and after replay" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-rehearse-to-inspect"
    }
}

code_workspace_checkout_reconcile = element "reconcile_operator_checkout" "Function" "Join the original action and exact queued local authority. Settle an interrupted intent only from fresh checkout readback." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-reconcile"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_application.py"
        "cascade.sourceSymbol" "reconcile_operator_checkout"
    }
}

code_workspace_checkout_apply = element "_apply_authorized" "Function" "Reopen private rehearsal, compare start or result, and fence branch, index and guarded file changes with displaced inode retention." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-apply"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_application.py"
        "cascade.sourceSymbol" "_apply_authorized"
    }
}

code_boss_trunk_preflight_to_code_workspace_checkout_reconcile = code_boss_trunk_preflight -> code_workspace_checkout_reconcile "Rejoin a legacy local checkout decision" {
    properties {
        "cascade.semanticId" "relationship.code-boss-trunk-preflight-to-code-workspace-checkout-reconcile"
    }
}

code_workspace_operator_sync_to_code_workspace_checkout_reconcile = code_workspace_operator_sync -> code_workspace_checkout_reconcile "Rejoin verified-closeout checkout authority after target board proof" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-operator-sync-to-code-workspace-checkout-reconcile"
    }
}

code_workspace_checkout_reconcile_to_code_workspace_checkout_apply = code_workspace_checkout_reconcile -> code_workspace_checkout_apply "Persist intent and settle only observed application" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-reconcile-to-code-workspace-checkout-apply"
    }
}

code_workspace_checkout_apply_to_code_workspace_checkout_rehearse = code_workspace_checkout_apply -> code_workspace_checkout_rehearse "Repeat the exact private rehearsal before writing or settling" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-apply-to-code-workspace-checkout-rehearse"
    }
}

code_workspace_checkout_decision = element "reconcile_checkout_decision" "Function" "Classifies local intent against the original gate and binds a fresh request or delegates exact application." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-decision"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_decision.py"
        "cascade.sourceSymbol" "reconcile_checkout_decision"
    }
}

code_workspace_checkout_answer_fence = element "verify_checkout_decision" "Function" "Compares the current registered owner, gate, Git target, index and working bytes with the captured and rehearsed evidence." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-answer-fence"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_decision.py"
        "cascade.sourceSymbol" "verify_checkout_decision"
    }
}

code_workspace_checkout_answer_replay = element "replay_checkout_decision" "Function" "Rejoins the saved event under the existing owner queue and resumes its gate without a provider turn." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-answer-replay"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_decision.py"
        "cascade.sourceSymbol" "replay_checkout_decision"
    }
}

code_workspace_checkout_gate_receipt = element "record_checkout_gate" "Function" "Records independent readback for a preflight or an explicitly authorized local checkout application." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-gate-receipt"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/operator_checkout_decision.py"
        "cascade.sourceSymbol" "record_checkout_gate"
    }
}

code_dashboard_checkout_decision = element "renderCheckoutDecision" "Function" "Displays bounded checkout diff metadata, private recovery references, and separate local, review and Boss outcomes." {
    properties {
        "cascade.semanticId" "element.code.dashboard.checkout-decision"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/operator_decision_ui.js"
        "cascade.sourceSymbol" "renderCheckoutDecision"
    }
}

code_workspace_checkout_decision_to_code_workspace_operator_publish = code_workspace_checkout_decision -> code_workspace_operator_publish "Publishes the exact evidence and local choices" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-decision-to-code-workspace-operator-publish"
    }
}

code_workspace_checkout_decision_to_code_workspace_checkout_reconcile = code_workspace_checkout_decision -> code_workspace_checkout_reconcile "Joins the existing application writer" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-decision-to-code-workspace-checkout-reconcile"
    }
}

code_workspace_operator_submit_to_code_workspace_checkout_answer_fence = code_workspace_operator_submit -> code_workspace_checkout_answer_fence "Checks fresh material before saving a checkout answer" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-operator-submit-to-code-workspace-checkout-answer-fence"
    }
}

code_workspace_checkout_decision_to_code_workspace_checkout_answer_fence = code_workspace_checkout_decision -> code_workspace_checkout_answer_fence "Refuses or refreshes changed evidence" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-decision-to-code-workspace-checkout-answer-fence"
    }
}

code_workspace_delivery_locked_to_code_workspace_checkout_answer_replay = code_workspace_delivery_locked -> code_workspace_checkout_answer_replay "Consumes the exact checkout event before advancing the owner cursor" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-delivery-locked-to-code-workspace-checkout-answer-replay"
    }
}

code_dashboard_operator_form_to_code_dashboard_checkout_decision = code_dashboard_operator_form -> code_dashboard_checkout_decision "Displays checkout evidence and the saved outcome" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-operator-form-to-code-dashboard-checkout-decision"
    }
}

code_workspace_checkout_answer_replay_to_code_boss_trunk_preflight = code_workspace_checkout_answer_replay -> code_boss_trunk_preflight "Replays a historical preflight answer" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-answer-replay-to-code-boss-trunk-preflight"
    }
}

code_workspace_checkout_answer_replay_to_code_boss_merged_epic = code_workspace_checkout_answer_replay -> code_boss_finish_epic "Resume closeout from the original review" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-answer-replay-to-code-boss-merged-epic"
    }
}

code_workspace_checkout_answer_to_sync = code_workspace_checkout_answer_replay -> code_workspace_operator_sync "Apply the authorized local checkout choice at the bound target" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-answer-to-sync"
    }
}

code_workspace_checkout_answer_to_receipt = code_workspace_checkout_answer_replay -> code_workspace_checkout_gate_receipt "Record the result of explicit local recovery" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-checkout-answer-to-receipt"
    }
}

code_boss_trunk_preflight_to_code_workspace_checkout_gate_receipt = code_boss_trunk_preflight -> code_workspace_checkout_gate_receipt "Records exact preflight readback" {
    properties {
        "cascade.semanticId" "relationship.code-boss-trunk-preflight-to-code-workspace-checkout-gate-receipt"
    }
}

code_watchdog_feature_retirement_dispatch = element "dispatch_feature" "Function" "Checks the lifecycle fence and records source-bound dispatch evidence under lock." {
    properties {
        "cascade.semanticId" "element.code.watchdog.feature-retirement-dispatch"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "dispatch_feature"
    }
}

code_boss_epic_child_gate = element "_epic_close_blocker" "Function" "Checks child delivery, physical plans and comments before publication or local promotion." {
    properties {
        "cascade.semanticId" "element.code.boss.epic-child-gate"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_epic_close_blocker"
    }
}

code_boss_cancelled_feature_proof = element "_child_feature_satisfies_closeout" "Function" "Checks direct Feature delivery or reconciled cancellation." {
    properties {
        "cascade.semanticId" "element.code.boss.cancelled-feature-proof"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_child_feature_satisfies_closeout"
    }
}

code_boss_feature_child_gate = element "_all_child_tasks_completed" "Function" "Rechecks Task delivery, operator cancellations, and automatic review-limit replacements before Feature rollup." {
    properties {
        "cascade.semanticId" "element.code.boss.feature-child-gate"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/rollup.py"
        "cascade.sourceSymbol" "_all_child_tasks_completed"
    }
}

code_boss_review_replacement_proof = element "review_limit_replacement_satisfies_closeout" "Function" "Verify the replacement review, pinned cards and retained delivery during Feature closeout and publication." {
    properties {
        "cascade.semanticId" "element.code.boss.review-replacement-proof"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review_limit_replacement.py"
        "cascade.sourceSymbol" "review_limit_replacement_satisfies_closeout"
    }
}

code_boss_feature_child_gate_to_review_replacement_proof = code_boss_feature_child_gate -> code_boss_review_replacement_proof "Checks automatic review-limit replacement evidence" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-child-gate-to-review-replacement-proof"
    }
}

code_boss_epic_child_gate_to_code_boss_cancelled_feature_proof_retirement = code_boss_epic_child_gate -> code_boss_cancelled_feature_proof "Checks each Feature obligation in the merged board" {
    properties {
        "cascade.semanticId" "relationship.code-boss-epic-child-gate-to-code-boss-cancelled-feature-proof-retirement"
    }
}

code_boss_feature_to_code_boss_feature_child_gate_retirement = code_boss_feature -> code_boss_feature_child_gate "Checks terminal Tasks before rollup" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-to-code-boss-feature-child-gate-retirement"
    }
}

code_boss_epic_to_code_boss_epic_child_gate_retirement = code_boss_finish_epic -> code_boss_epic_child_gate "Check children before publication or local promotion" {
    properties {
        "cascade.semanticId" "relationship.code-boss-epic-to-code-boss-epic-child-gate-retirement"
    }
}

code_epic_supersede_feature = element "supersede_feature" "Function" "Submit the invoking Epic and exact accepted decision to Board" {
    properties {
        "cascade.semanticId" "element.code.epic.supersede-feature"
        "cascade.parent" "element.component.epic-team"
        "cascade.sourcePath" "cascade/epic/registry.py"
        "cascade.sourceSymbol" "supersede_feature"
    }
}

code_feature_supersede_task = element "supersede_task" "Function" "Submit the invoking Feature and exact accepted decision to Board" {
    properties {
        "cascade.semanticId" "element.code.feature.supersede-task"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/registry.py"
        "cascade.sourceSymbol" "supersede_task"
    }
}

code_board_supersession = element "admit_child_supersession" "Function" "Prove scope, authority and unstarted state and persist an exact admission before cancellation" {
    properties {
        "cascade.semanticId" "element.code.board.supersession"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/supersession.py"
        "cascade.sourceSymbol" "admit_child_supersession"
    }
}

code_board_supersession_read = element "read_supersession_admission" "Function" "Read the retained generation and verify its request identity after restart" {
    properties {
        "cascade.semanticId" "element.code.board.supersession-read"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/supersession.py"
        "cascade.sourceSymbol" "read_supersession_admission"
    }
}

code_board_supersession_outcome = element "SupersessionOutcome" "TypedDict" "Carries owner, request, dispatch fence, cleanup and prerequisite independently" {
    properties {
        "cascade.semanticId" "element.code.board.supersession-outcome"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/supersession.py"
        "cascade.sourceSymbol" "SupersessionOutcome"
    }
}

code_watchdog_supersession_refusal = element "_supersession_refusal" "Function" "Refuse an admitted child or unreadable admission evidence under the lifecycle lock" {
    properties {
        "cascade.semanticId" "element.code.watchdog.supersession-refusal"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "_supersession_refusal"
    }
}

rel_epic_registry_supersede_feature = code_epic_registry -> code_epic_supersede_feature "Registers the scoped tool" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-registry-supersede-feature"
    }
}

rel_epic_supersede_feature_admission = code_epic_supersede_feature -> code_board_supersession "Delegates exact direct-child admission" {
    properties {
        "cascade.semanticId" "relationship.rel-epic-supersede-feature-admission"
    }
}

feature_registry_revise = code_feature_registry -> code_feature_revise_task "Exposes clarification to both Feature roles" {
    properties {
        "cascade.semanticId" "relationship.feature-registry-revise"
    }
}

feature_revision_lease = code_feature_revise_task -> code_task_leases "Protects an active implementation turn" {
    properties {
        "cascade.semanticId" "relationship.feature-revision-lease"
    }
}

feature_revision_write = code_feature_revise_task -> code_board_write "Commits the revised assignment to the owning checkout" {
    properties {
        "cascade.semanticId" "relationship.feature-revision-write"
    }
}

task_graph_role = code_task_graph -> code_task_swe_role "Runs the SWE node after ingest" {
    properties {
        "cascade.semanticId" "relationship.task-graph-role"
    }
}

task_role_phase = code_task_swe_role -> code_task_execution_view "Checks handoff state for a late team message" {
    properties {
        "cascade.semanticId" "relationship.task-role-phase"
    }
}

task_role_run = code_task_swe_role -> code_task_runtime "Runs the admitted assignment" {
    properties {
        "cascade.semanticId" "relationship.task-role-run"
    }
}

task_runtime_assignment = code_task_runtime -> code_task_assignment "Builds the work context before execution" {
    properties {
        "cascade.semanticId" "relationship.task-runtime-assignment"
    }
}

task_assignment_doc = code_task_assignment -> code_board_read "Reads the Task and the Feature at the recorded revision" {
    properties {
        "cascade.semanticId" "relationship.task-assignment-doc"
    }
}

recovery_backlog_save = code_agent_backlog_selection -> code_agent_apply_selection "Saves a backlog selection without creating a Feature checkpoint" {
    properties {
        "cascade.semanticId" "relationship.recovery-backlog-save"
    }
}

recovery_active_save = code_agent_selection_recovery -> code_agent_apply_selection "Reconciles active role pins and returns the resume decision" {
    properties {
        "cascade.semanticId" "relationship.recovery-active-save"
    }
}

recovery_backlog_scope = code_agent_backlog_selection -> code_agent_affected_tasks "Rechecks the unfinished Tasks before saving" {
    properties {
        "cascade.semanticId" "relationship.recovery-backlog-scope"
    }
}

recovery_change_apply = code_agent_selection_change -> code_agent_selection_recovery "Applies the validated request under the lifecycle lock" {
    properties {
        "cascade.semanticId" "relationship.recovery-change-apply"
    }
}

recovery_change_scope = code_agent_selection_change -> code_agent_affected_tasks "Closes turn admission for affected children" {
    properties {
        "cascade.semanticId" "relationship.recovery-change-scope"
    }
}

recovery_apply_scope = code_agent_apply_selection -> code_agent_affected_tasks "Selects child documents before saving the Feature" {
    properties {
        "cascade.semanticId" "relationship.recovery-apply-scope"
    }
}

recovery_child_lease = code_agent_apply_selection -> code_task_leases "Checks that no live SWE owns a changing child" {
    properties {
        "cascade.semanticId" "relationship.recovery-child-lease"
    }
}

recovery_doc_write = code_agent_apply_selection -> code_board_write "Saves each selection in its owning checkout" {
    properties {
        "cascade.semanticId" "relationship.recovery-doc-write"
    }
}

rel_feature_request_decision = code_feature_request_review -> code_feature_review_task "Uses the same ID for an initial request and idle reminder. Unchanged deliveries after feedback stay pending without a new turn." {
    properties {
        "cascade.semanticId" "relationship.rel-feature-request-decision"
    }
}

rel_feature_wait = code_feature_review_task -> code_feature_correction_pending "Identifies the sibling whose integration releases verification" {
    properties {
        "cascade.semanticId" "relationship.rel-feature-wait"
    }
}

rel_boss_correction = code_boss_retry -> code_feature_correction_pending "Defers synchronization until the correction lands" {
    properties {
        "cascade.semanticId" "relationship.rel-boss-correction"
    }
}

rel_feature_registry_review = code_feature_registry -> code_feature_review_task "Registers the scoped review tool" {
    properties {
        "cascade.semanticId" "relationship.rel-feature-registry-review"
    }
}

rel_feature_review_replacement = code_feature_review_task -> code_feature_guarded_mint "Mints one replacement on ordinary rejection at the limit" {
    properties {
        "cascade.semanticId" "relationship.rel-feature-review-replacement"
    }
}

agent_runner_register = code_agent_runner -> code_agent_register "Registers the model turn until exit" {
    properties {
        "cascade.semanticId" "relationship.agent-runner-register"
    }
}

agent_codex_events = code_agent_codex -> code_agent_events "Streams supported SWE and review turns" {
    properties {
        "cascade.semanticId" "relationship.agent-codex-events"
    }
}

agent_events_review = code_agent_events -> code_agent_register "Updates test timing on the current turn and signals board changes" {
    properties {
        "cascade.semanticId" "relationship.agent-events-review"
    }
}

dashboard_reads_review = code_dashboard_board_columns -> code_agent_register "Matches Task reviews and integration reviews to live turns" {
    properties {
        "cascade.semanticId" "relationship.dashboard-reads-review"
    }
}

dashboard_review_controls_request = code_dashboard_card -> code_dashboard_review_controls "Renders registered review controls" {
    properties {
        "cascade.semanticId" "relationship.dashboard-review-controls-request"
    }
}

dashboard_review_projection_request = code_dashboard_review_controls -> code_dashboard_review_projection "Reads registered identity and durable receipts" {
    properties {
        "cascade.semanticId" "relationship.dashboard-review-projection-request"
    }
}

dashboard_review_merge_request = code_dashboard_review_controls -> code_http_handle_post_review_merge "Submits the inspected merge token when guarded" {
    properties {
        "cascade.semanticId" "relationship.dashboard-review-merge-request"
    }
}

dashboard_review_recheck_request = code_dashboard_review_controls -> code_http_review_recheck "Observes the displayed review with its scoped token" {
    properties {
        "cascade.semanticId" "relationship.dashboard-review-recheck-request"
    }
}

dashboard_card_task_status = code_dashboard_card -> code_dashboard_task_status "Names the correction or review hold on the Task row" {
    properties {
        "cascade.semanticId" "relationship.dashboard-card-task-status"
    }
}

dashboard_card_clock = code_dashboard_card -> code_dashboard_review_activity "Times the matching Task or the integrated Feature" {
    properties {
        "cascade.semanticId" "relationship.dashboard-card-clock"
    }
}

rel_dashboard_render_card = code_dashboard_board_refresh -> code_dashboard_card "Rebuilds cards on board changes and retains expanded details" {
    properties {
        "cascade.semanticId" "relationship.dashboard.render-card"
    }
}

rel_dashboard_card_evidence = code_dashboard_card -> code_dashboard_board_columns "Reads projected phases, approval and publication evidence without polling per card" {
    properties {
        "cascade.semanticId" "relationship.dashboard.card-evidence"
    }
}

rel_dashboard_feature_phase = code_dashboard_board_columns -> code_feature_phase "Projects child and PR progress with failure details on the preparation step" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-feature-phase"
    }
}

rel_feature_registry_supersede_task = code_feature_registry -> code_feature_supersede_task "Registers the scoped tool" {
    properties {
        "cascade.semanticId" "relationship.rel-feature-registry-supersede-task"
    }
}

rel_feature_supersede_task_admission = code_feature_supersede_task -> code_board_supersession "Delegates exact direct-child admission" {
    properties {
        "cascade.semanticId" "relationship.rel-feature-supersede-task-admission"
    }
}

rel_board_supersession_to_cancel = code_board_supersession -> code_board_cancel "Resume checkpointed cancellation for the admitted generation" {
    properties {
        "cascade.semanticId" "relationship.rel-board-supersession-to-cancel"
    }
}

rel_board_supersession_to_read = code_board_supersession -> code_board_supersession_read "Match an existing generation before replay" {
    properties {
        "cascade.semanticId" "relationship.rel-board-supersession-to-read"
    }
}

rel_board_supersession_to_outcome = code_board_supersession -> code_board_supersession_outcome "Returns typed state" {
    properties {
        "cascade.semanticId" "relationship.rel-board-supersession-to-outcome"
    }
}

rel_board_supersession_task_execution = code_board_supersession -> code_task_execution_view "Check for durable Task execution history" {
    properties {
        "cascade.semanticId" "relationship.rel-board-supersession-task-execution"
    }
}

rel_watchdog_task_supersession = code_watchdog_dispatch -> code_watchdog_supersession_refusal "Checks the fence before Task dispatch" {
    properties {
        "cascade.semanticId" "relationship.rel-watchdog-task-supersession"
    }
}

rel_watchdog_feature_supersession = code_watchdog_feature_retirement_dispatch -> code_watchdog_supersession_refusal "Checks the fence before Feature dispatch" {
    properties {
        "cascade.semanticId" "relationship.rel-watchdog-feature-supersession"
    }
}

rel_watchdog_read_supersession = code_watchdog_supersession_refusal -> code_board_supersession_read "Reads the durable dispatch fence" {
    properties {
        "cascade.semanticId" "relationship.rel-watchdog-read-supersession"
    }
}

code_board_canonical_lifecycle = element "read_canonical_lifecycle_doc" "Function" "Proves the physical lifecycle owner and committed document before cancellation writes." {
    properties {
        "cascade.semanticId" "element.code.board.canonical-lifecycle"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/board/supersession.py"
        "cascade.sourceSymbol" "read_canonical_lifecycle_doc"
    }
}

code_board_cancellation_fence = element "verify_cancellation_decision" "Function" "Checks the displayed decision against the surviving parent, committed cleanup and exact generation." {
    properties {
        "cascade.semanticId" "element.code.board.cancellation-fence"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/cancellation_feedback.py"
        "cascade.sourceSymbol" "verify_cancellation_decision"
    }
}

code_cli_cancellation = element "_run_cancellation_command" "Function" "Resolves configured repository roles and submits cancellation or the exact local operator decision." {
    properties {
        "cascade.semanticId" "element.code.cli.cancellation"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/cli.py"
        "cascade.sourceSymbol" "_run_cancellation_command"
    }
}

code_dashboard_cancellation = element "project_cancellation_feedback" "Function" "Reads canonical cleanup and disposition and shows the prerequisite when feedback is missing or unproved." {
    properties {
        "cascade.semanticId" "element.code.dashboard.cancellation"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/cancellation_feedback.py"
        "cascade.sourceSymbol" "project_cancellation_feedback"
    }
}

code_dashboard_cancellation_ui = element "appendCancellationEvidence" "Function" "Shows the canonical owner, cleanup and disposition in the board and operator decision form." {
    properties {
        "cascade.semanticId" "element.code.dashboard.cancellation-ui"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/operator_decision_ui.js"
        "cascade.sourceSymbol" "appendCancellationEvidence"
    }
}

rel_cli_cancellation = code_cli_main -> code_cli_cancellation "Routes local cancellation and disposition commands" {
    properties {
        "cascade.semanticId" "relationship.cli-cancellation"
    }
}

rel_cli_cancellation_service = code_cli_cancellation -> code_board_cancel "Runs the canonical cancellation lifecycle" {
    properties {
        "cascade.semanticId" "relationship.cli-cancellation-service"
    }
}

rel_cli_cancellation_answer = code_cli_cancellation -> code_workspace_operator_submit "Submits the exact authenticated operator answer" {
    properties {
        "cascade.semanticId" "relationship.cli-cancellation-answer"
    }
}

rel_board_cancel_owner = code_board_cancel -> code_board_canonical_lifecycle "Re-resolves physical lifecycle documents before transitions" {
    properties {
        "cascade.semanticId" "relationship.board-cancel-owner"
    }
}

rel_board_feedback_owner = code_board_feedback -> code_board_canonical_lifecycle "Rechecks the surviving owner and cleanup" {
    properties {
        "cascade.semanticId" "relationship.board-feedback-owner"
    }
}

rel_board_disposition_fence = code_board_disposition -> code_board_cancellation_fence "Checks the saved answer against the exact cleanup evidence" {
    properties {
        "cascade.semanticId" "relationship.board-disposition-fence"
    }
}

rel_board_answer_fence = code_workspace_operator_submit -> code_board_cancellation_fence "Verifies the canonical cancellation binding before saving" {
    properties {
        "cascade.semanticId" "relationship.board-answer-fence"
    }
}

rel_board_answer_apply = code_workspace_operator_submit -> code_board_disposition "Applies the saved cancellation disposition without a provider turn" {
    properties {
        "cascade.semanticId" "relationship.board-answer-apply"
    }
}

rel_dashboard_cancellation_read = code_dashboard_review_serialization -> code_dashboard_cancellation "Reads current cancellation evidence without repair" {
    properties {
        "cascade.semanticId" "relationship.dashboard-cancellation-read"
    }
}

rel_dashboard_cancellation_ui = code_dashboard_operator_form -> code_dashboard_cancellation_ui "Displays the exact cancellation evidence in Review and respond" {
    properties {
        "cascade.semanticId" "relationship.dashboard-cancellation-ui"
    }
}

code_boss_epic_review_children = element "_incomplete_epic_review_children" "Function" "Checks required children and their parent at one pinned physical review revision." {
    properties {
        "cascade.semanticId" "element.code.boss.epic-review-children"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_incomplete_epic_review_children"
    }
}

code_workspace_physical_closeout_board = element "read_closeout_board" "Function" "Reads selected physical records from one Git tree and refuses duplicate or invalid copies." {
    properties {
        "cascade.semanticId" "element.code.workspace.physical-closeout-board"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/closeout.py"
        "cascade.sourceSymbol" "read_closeout_board"
    }
}

code_board_review_replacement = element "review_replacement" "Function" "Reads the completed review handoff and checks successor membership for the owning Feature." {
    properties {
        "cascade.semanticId" "element.code.board.review-replacement"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/cancellation_feedback.py"
        "cascade.sourceSymbol" "review_replacement"
    }
}

code_board_cancellation_closeout = element "cancellation_satisfies_closeout" "Function" "Matches the supplied physical or projected copy to canonical cleanup, disposition and replacement acceptance." {
    properties {
        "cascade.semanticId" "element.code.board.cancellation-closeout"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/cancellation_feedback.py"
        "cascade.sourceSymbol" "cancellation_satisfies_closeout"
    }
}

rel_feature_context_delivery = code_feature_replacement_context -> code_boss_feature_child_gate "Uses the supervisor child delivery check" {
    properties {
        "cascade.semanticId" "relationship.feature-context-delivery"
    }
}

rel_feature_context_replacement = code_feature_replacement_context -> code_board_review_replacement "Names each superseded Task and successor" {
    properties {
        "cascade.semanticId" "relationship.feature-context-replacement"
    }
}

rel_review_predecessor = code_feature_review_task -> code_board_review_replacement "Recovers a prior handoff when the execution ledger lacks the predecessor" {
    properties {
        "cascade.semanticId" "relationship.review-predecessor"
    }
}

rel_closeout_replacement = code_board_cancellation_closeout -> code_board_review_replacement "Recognizes the same handoff during rollup" {
    properties {
        "cascade.semanticId" "relationship.closeout-replacement"
    }
}

code_boss_epic_child_gate_to_code_boss_epic_review_children = code_boss_epic_child_gate -> code_boss_epic_review_children "Inspects the pinned physical review independently" {
    properties {
        "cascade.semanticId" "relationship.code-boss-epic-child-gate-to-code-boss-epic-review-children"
    }
}

code_boss_epic_review_children_to_code_boss_cancelled_feature_proof = code_boss_epic_review_children -> code_boss_cancelled_feature_proof "Checks the physical parent and child together" {
    properties {
        "cascade.semanticId" "relationship.code-boss-epic-review-children-to-code-boss-cancelled-feature-proof"
    }
}

code_boss_epic_review_children_to_code_workspace_physical_closeout_board = code_boss_epic_review_children -> code_workspace_physical_closeout_board "Reads exact committed lifecycle copies" {
    properties {
        "cascade.semanticId" "relationship.code-boss-epic-review-children-to-code-workspace-physical-closeout-board"
    }
}

code_boss_cancelled_feature_proof_to_code_board_cancellation_closeout = code_boss_cancelled_feature_proof -> code_board_cancellation_closeout "Requires canonical cleanup and disposition" {
    properties {
        "cascade.semanticId" "relationship.code-boss-cancelled-feature-proof-to-code-board-cancellation-closeout"
    }
}

code_boss_feature_child_gate_to_code_board_cancellation_closeout = code_boss_feature_child_gate -> code_board_cancellation_closeout "Applies the same cancellation contract" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-child-gate-to-code-board-cancellation-closeout"
    }
}

code_boss_feature_child_gate_to_code_workspace_physical_closeout_board = code_boss_feature_child_gate -> code_workspace_physical_closeout_board "Reads the Feature owner commit" {
    properties {
        "cascade.semanticId" "relationship.code-boss-feature-child-gate-to-code-workspace-physical-closeout-board"
    }
}

code_watchdog_team_observe_to_code_boss_epic_child_gate = code_watchdog_team_observe -> code_boss_epic_child_gate "Rechecks both Epic closeout representations" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-observe-to-code-boss-epic-child-gate"
    }
}

code_watchdog_team_observe_to_code_boss_feature_child_gate = code_watchdog_team_observe -> code_boss_feature_child_gate "Rechecks Task obligations and keeps retirements separate from delivery handoffs" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-team-observe-to-code-boss-feature-child-gate"
    }
}

code_boss_epic_tracking_pin = element "EpicReviewSnapshot" "Dataclass" "Keeps the exact published tracking tree for split-repository child closeout across review refresh and restart." {
    properties {
        "cascade.semanticId" "element.code.boss.epic-tracking-pin"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "EpicReviewSnapshot"
    }
}

code_teams_history_to_scoped_retirement = code_teams_history_proof -> code_board_cancellation_closeout "Checks scoped first-time retirement before admitting added feedback" {
    properties {
        "cascade.semanticId" "relationship.code-teams-history-to-scoped-retirement"
    }
}

teams_prove_board_history = team_component -> board_component "Proves physical history and scoped cancellation additions" {
    properties {
        "cascade.semanticId" "relationship.teams-prove-board-history"
    }
}

code_boss_publish_to_epic_child_proof = code_boss_publish_epic -> code_boss_epic_review_children "Rechecks the final committed review source before push" {
    properties {
        "cascade.semanticId" "relationship.code-boss-publish-to-epic-child-proof"
    }
}

code_boss_publish_to_tracking_pin = code_boss_publish_epic -> code_boss_epic_tracking_pin "Retains the separate tracking commit for split review evidence" {
    properties {
        "cascade.semanticId" "relationship.code-boss-publish-to-tracking-pin"
    }
}

code_feature_validate_feature_publication = element "validate_feature_publication" "Function" "Verify a clean stable publication range with one merge base and one commit per owned Task." {
    properties {
        "cascade.semanticId" "element.code.feature.validate-feature-publication"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "validate_feature_publication"
    }
}

code_feature_record_dispatch_attempt = element "record_dispatch_attempt" "Function" "Retain the dispatch identity under lock for matching current evidence." {
    properties {
        "cascade.semanticId" "element.code.feature.record-dispatch-attempt"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/readiness_evidence.py"
        "cascade.sourceSymbol" "record_dispatch_attempt"
    }
}

code_feature_stack_evidence = element "stack_publication_evidence" "Function" "Verify the unchanged accepted prefix and each new Task against its integrated merge." {
    properties {
        "cascade.semanticId" "element.code.feature.stack-evidence"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "stack_publication_evidence"
    }
}

code_feature_original_tip = element "publication_original_tip" "Function" "Trace the active card through the registered Feature first-parent history and paired tree-equivalent publication rewrites." {
    properties {
        "cascade.semanticId" "element.code.feature.original-tip"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "publication_original_tip"
    }
}

code_feature_publication_retirements = element "prepare_feature_publication" "Function" "Build a disposable one-commit-per-Task candidate without advancing the working branch." {
    properties {
        "cascade.semanticId" "element.code.feature.publication-retirements"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "prepare_feature_publication"
    }
}

code_feature_completed_task_ids = element "_completed_task_ids" "Function" "Selects completed Task commits and omits a cancelled original only after operator reconciliation or the shared pinned automatic-replacement proof." {
    properties {
        "cascade.semanticId" "element.code.feature.completed-task-ids"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "_completed_task_ids"
    }
}

code_feature_publication_to_completed_task_ids = code_feature_publication_retirements -> code_feature_completed_task_ids "Selects exact publication obligations at the pinned owner revision" {
    properties {
        "cascade.semanticId" "relationship.code-feature-publication-to-completed-task-ids"
    }
}

code_feature_completed_task_ids_to_review_replacement_proof = code_feature_completed_task_ids -> code_boss_review_replacement_proof "Uses the same automatic replacement proof as Boss closeout" {
    properties {
        "cascade.semanticId" "relationship.code-feature-completed-task-ids-to-review-replacement-proof"
    }
}

code_feature_checkpoint_proof = element "_is_ordinary_checkpoint" "Function" "Checks each tagged commit against its validated Task deliverable and successful Feature merge receipt before allowing checkpoint normalization." {
    properties {
        "cascade.semanticId" "element.code.feature.checkpoint-proof"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "_is_ordinary_checkpoint"
    }
}

code_feature_publication_to_checkpoint_proof = code_feature_publication_retirements -> code_feature_checkpoint_proof "Proves mixed checkpoint history before reserving the exact remote lease" {
    properties {
        "cascade.semanticId" "relationship.code-feature-publication-to-checkpoint-proof"
    }
}

code_board_retain_publication_cancellations = element "retain_publication_cancellations" "Function" "Pins the exact original commit per scoped cancellation before published branch normalization." {
    properties {
        "cascade.semanticId" "element.code.board.retain-publication-cancellations"
        "cascade.parent" "element.component.board"
        "cascade.sourcePath" "cascade/cancellation_feedback.py"
        "cascade.sourceSymbol" "retain_publication_cancellations"
    }
}

code_feature_publication_to_closeout_proof = code_feature_publication_retirements -> code_board_cancellation_closeout "Requires exact retirement evidence before omitting a Task trailer" {
    properties {
        "cascade.semanticId" "relationship.code-feature-publication-to-closeout-proof"
    }
}

code_feature_publication_to_history_pin = code_feature_publication_retirements -> code_board_retain_publication_cancellations "Preserves admission ancestry before the branch advances" {
    properties {
        "cascade.semanticId" "relationship.code-feature-publication-to-history-pin"
    }
}

code_boss_review_to_feature_publication = code_boss_review -> code_feature_publication_retirements "Push the verified candidate and adopt it after PR confirmation" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-to-feature-publication"
    }
}

code_workspace_retirement_to_replacement_proof = code_workspace_descendant_proof -> code_boss_review_replacement_proof "Check active replacement evidence where delivery is still unverified" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retirement-to-replacement-proof"
    }
}

code_workspace_retirement_to_cancellation_proof = code_workspace_descendant_proof -> code_board_cancellation_closeout "Rechecks cancelled descendants in owner and destination before checkout removal" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retirement-to-cancellation-proof"
    }
}

workspace_checks_board_retirement = workspace_component -> board_component "Verifies surviving cancellation and disposition during checkout retirement" {
    properties {
        "cascade.semanticId" "relationship.workspace-checks-board-retirement"
    }
}

code_workspace_retirement_to_physical_closeout = code_workspace_descendant_proof -> code_workspace_physical_closeout_board "Validates cancelled descendants at the surviving destination commit" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-retirement-to-physical-closeout"
    }
}

code_workspace_design_path = element "ProjectContext.design_path" "Method" "Locates the architecture document for a product directory in the configured target or tracking repository." {
    properties {
        "cascade.semanticId" "element.code.workspace.design-path"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/types.py"
        "cascade.sourceSymbol" "ProjectContext.design_path"
    }
}

workspace_ownership_design_path = code_workspace_ownership -> code_workspace_design_path "Resolves the architecture destination for the owning directory" {
    properties {
        "cascade.semanticId" "relationship.workspace-ownership-design-path"
    }
}

code_workspace_visual_context = element "VisualContext" "Dataclass" "Explicit target project, product and visual document paths and implementation surface." {
    properties {
        "cascade.semanticId" "element.code.workspace.visual-context"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/visual_context.py"
        "cascade.sourceSymbol" "VisualContext"
    }
}

code_workspace_visual_stage = element "StagedVisualContext" "Dataclass" "Private conventional context paths and relative engine target for one local operation." {
    properties {
        "cascade.semanticId" "element.code.workspace.visual-stage"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/visual_context.py"
        "cascade.sourceSymbol" "StagedVisualContext"
    }
}

code_workspace_visual_resolve = element "resolve_visual_context" "Function" "Selects existing unambiguous product-side files through ProjectContext." {
    properties {
        "cascade.semanticId" "element.code.workspace.visual-resolve"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/visual_context.py"
        "cascade.sourceSymbol" "resolve_visual_context"
    }
}

code_workspace_visual_destination = element "validate_visual_destination" "Function" "Checks explicit product or visual edit destinations and rejects architecture names and aliases." {
    properties {
        "cascade.semanticId" "element.code.workspace.visual-destination"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/visual_context.py"
        "cascade.sourceSymbol" "validate_visual_destination"
    }
}

code_workspace_visual_stage_fn = element "stage_visual_context" "Function" "Reopens current sources, copies context and selected token files into temporary scratch and removes them on exit." {
    properties {
        "cascade.semanticId" "element.code.workspace.visual-stage-function"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/visual_context.py"
        "cascade.sourceSymbol" "stage_visual_context"
    }
}

code_workspace_visual_error = element "VisualContextError" "Class" "Typed refusal for unsafe or unavailable context or destination." {
    properties {
        "cascade.semanticId" "element.code.workspace.visual-error"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/visual_context.py"
        "cascade.sourceSymbol" "VisualContextError"
    }
}

workspace_visual_resolve_destination = code_workspace_visual_resolve -> code_workspace_visual_destination "Checks explicit product and visual paths" {
    properties {
        "cascade.semanticId" "relationship.workspace-visual-resolve-destination"
    }
}

workspace_visual_resolve_context = code_workspace_visual_resolve -> code_workspace_visual_context "Returns declared context" {
    properties {
        "cascade.semanticId" "relationship.workspace-visual-resolve-context"
    }
}

workspace_visual_stage_resolve = code_workspace_visual_stage_fn -> code_workspace_visual_resolve "Reopens and checks current declared paths" {
    properties {
        "cascade.semanticId" "relationship.workspace-visual-stage-resolve"
    }
}

workspace_visual_stage_context = code_workspace_visual_stage_fn -> code_workspace_visual_context "Consumes the declared context" {
    properties {
        "cascade.semanticId" "relationship.workspace-visual-stage-context"
    }
}

workspace_visual_stage_result = code_workspace_visual_stage_fn -> code_workspace_visual_stage "Yields private cwd, target and context paths" {
    properties {
        "cascade.semanticId" "relationship.workspace-visual-stage-result"
    }
}

workspace_visual_destination_error = code_workspace_visual_destination -> code_workspace_visual_error "Refuses unsupported or aliased destinations" {
    properties {
        "cascade.semanticId" "relationship.workspace-visual-destination-error"
    }
}

workspace_visual_stage_error = code_workspace_visual_stage_fn -> code_workspace_visual_error "Refuses conflicting or unavailable staged inputs" {
    properties {
        "cascade.semanticId" "relationship.workspace-visual-stage-error"
    }
}

code_watchdog_effective_skills = element "resolve_effective_skills" "Function" "Selects role defaults, optional Feature planning guidance and assigned SWE skills in the owning checkout." {
    properties {
        "cascade.semanticId" "element.code.watchdog.effective-skills"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/role_skills.py"
        "cascade.sourceSymbol" "resolve_effective_skills"
    }
}

code_watchdog_skill_paths = element "effective_skill_paths" "Function" "Validates relative paths, containment and file presence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.skill-paths"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/skills.py"
        "cascade.sourceSymbol" "effective_skill_paths"
    }
}

code_task_load_playbooks = element "load_skills_context" "Function" "Loads path and text entries from validated repository files." {
    properties {
        "cascade.semanticId" "element.code.task.load-playbooks"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/skills_context.py"
        "cascade.sourceSymbol" "load_skills_context"
    }
}

code_task_restore_runs = element "restore_active_task_runs" "Function" "Rebuilds eligible TaskRun records after restart and refreshes playbook text before coding." {
    properties {
        "cascade.semanticId" "element.code.task.restore-runs"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/wiring.py"
        "cascade.sourceSymbol" "restore_active_task_runs"
    }
}

code_task_prompt_playbooks = element "augment_swe_prompt_with_skill_paths" "Function" "Reads checkpoint playbooks for the SWE prompt." {
    properties {
        "cascade.semanticId" "element.code.task.prompt-playbooks"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/swe_turn.py"
        "cascade.sourceSymbol" "augment_swe_prompt_with_skill_paths"
    }
}



code_feature_validate_skills = element "_validate_skills" "Function" "Validates repository-relative skill assignments before Task metadata is persisted." {
    properties {
        "cascade.semanticId" "element.code.feature.validate-skills"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/mint.py"
        "cascade.sourceSymbol" "_validate_skills"
    }
}

code_watchdog_planning_skill_root = element "planning_skill_root" "Function" "Selects the registered product checkout for scoped guidance after verifying document ownership." {
    properties {
        "cascade.semanticId" "element.code.watchdog.planning-skill-root"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/role_skills.py"
        "cascade.sourceSymbol" "planning_skill_root"
    }
}

watchdog_effective_skill_paths = code_watchdog_effective_skills -> code_watchdog_skill_paths "Validates deduplicated paths" {
    properties {
        "cascade.semanticId" "relationship.watchdog-effective-skill-paths"
    }
}

code_watchdog_dispatch_task = element "_dispatch_task" "Function" "Reuse active Feature admission. Check Task ownership, retry identity, explicit holds and any corrective or repair authority." {
    properties {
        "cascade.semanticId" "element.code.watchdog.dispatch-task"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "_dispatch_task"
    }
}

code_watchdog_wait_event = element "_emit" "Function" "Append a typed queue event for the owning team." {
    properties {
        "cascade.semanticId" "element.code.watchdog.wait-event"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "_emit"
    }
}

code_watchdog_task_planning_wait = element "_record_task_planning_wait" "Function" "Record the current pre-dispatch refusal on the Task." {
    properties {
        "cascade.semanticId" "element.code.watchdog.task-planning-wait"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/watchdog/dispatch.py"
        "cascade.sourceSymbol" "_record_task_planning_wait"
    }
}

rel_watchdog_dispatch_event = code_watchdog_dispatch_task -> code_watchdog_wait_event "Emits TaskDispatched" {
    properties {
        "cascade.semanticId" "relationship.rel-watchdog-dispatch-event"
    }
}

watchdog_dispatch_to_planning_wait = code_watchdog_dispatch_task -> code_watchdog_task_planning_wait "Records the latest planning, approval or checkout refusal before execution" {
    properties {
        "cascade.semanticId" "relationship.watchdog-dispatch-to-planning-wait"
    }
}

code_watchdog_repair_task_authority = element "repair_task_authorized" "Function" "Joins the immutable child, live review generation, original receipt and current scope to the persisted introduction and authority event." {
    properties {
        "cascade.semanticId" "element.code.watchdog.repair-task-authority"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "repair_task_authorized"
    }
}

watchdog_dispatch_to_repair_task_authority = code_watchdog_dispatch_task -> code_watchdog_repair_task_authority "Checks the specific admitted repair child even when the ordinary approval receipt is current" {
    properties {
        "cascade.semanticId" "relationship.watchdog-dispatch-to-repair-task-authority"
    }
}

watchdog_repair_task_to_event_authority = code_watchdog_repair_task_authority -> code_watchdog_repair_authority "Proves original introduction and authoritative generation" {
    properties {
        "cascade.semanticId" "relationship.watchdog-repair-task-to-event-authority"
    }
}

watchdog_dispatch_to_feature_approval = code_watchdog_dispatch_task -> code_feature_receipt_read "Checks approval for corrective Features, repairs and work outside active execution" {
    properties {
        "cascade.semanticId" "relationship.watchdog-dispatch-to-feature-approval"
    }
}

watchdog_dispatch_skill_paths = code_watchdog_dispatch_task -> code_watchdog_skill_paths "Validates assigned paths in the Feature checkout" {
    properties {
        "cascade.semanticId" "relationship.watchdog-dispatch-skill-paths"
    }
}

task_load_playbooks_paths = code_task_load_playbooks -> code_watchdog_skill_paths "Revalidates before reading text" {
    properties {
        "cascade.semanticId" "relationship.task-load-playbooks-paths"
    }
}

task_boot_load_playbook_text = code_task_refresh_playbooks -> code_teams_skills "Resolves SWE playbooks before checkpoint update" {
    properties {
        "cascade.semanticId" "relationship.task-boot-load-playbook-text"
    }
}

teams_skills_effective = code_teams_skills -> code_watchdog_effective_skills "Resolves defaults and Task paths" {
    properties {
        "cascade.semanticId" "relationship.teams-skills-effective"
    }
}

teams_skills_load_text = code_teams_skills -> code_task_load_playbooks "Loads validated playbook text" {
    properties {
        "cascade.semanticId" "relationship.teams-skills-load-text"
    }
}

feature_mint_skill_validation = code_feature_mint -> code_feature_validate_skills "Validates assignment before persistence" {
    properties {
        "cascade.semanticId" "relationship.feature-mint-skill-validation"
    }
}

task_restoration_lease_check = code_task_restore_runs -> code_task_leases "Skips active execution owners" {
    properties {
        "cascade.semanticId" "relationship.task-restoration-lease-check"
    }
}

task_prompt_graph_read = code_task_prompt_playbooks -> code_task_graph "Reads the Task checkpoint by ID" {
    properties {
        "cascade.semanticId" "relationship.task-prompt-graph-read"
    }
}

task_runtime_prompt_playbooks = code_task_runtime -> code_task_prompt_playbooks "Includes checkpoint playbooks in SWE prompt construction" {
    properties {
        "cascade.semanticId" "relationship.task-runtime-prompt-playbooks"
    }
}


task_restore_refresh = code_task_restore_runs -> code_task_refresh_playbooks "Reloads eligible runs before coding" {
    properties {
        "cascade.semanticId" "relationship.task-restore-refresh"
    }
}

task_refresh_checkpoint = code_task_refresh_playbooks -> code_task_playbooks "Persists current validated path and text" {
    properties {
        "cascade.semanticId" "relationship.task-refresh-checkpoint"
    }
}

watchdog_dispatch_admitted = code_watchdog_dispatch -> code_watchdog_dispatch_task "Admits execution under the lifecycle lock" {
    properties {
        "cascade.semanticId" "relationship.watchdog-dispatch-admitted"
    }
}

agent_planning_skill_root = code_agent_planning -> code_watchdog_planning_skill_root "Selects scoped guidance source" {
    properties {
        "cascade.semanticId" "relationship.agent-planning-skill-root"
    }
}

feature_mint_skill_root = code_feature_mint -> code_watchdog_planning_skill_root "Checks assignments in owning product checkout" {
    properties {
        "cascade.semanticId" "relationship.feature-mint-skill-root"
    }
}

workspace_turn_skill_refresh = code_workspace_invoke -> code_task_refresh_playbooks "Reloads playbooks for coding and corrective turns before invocation" {
    properties {
        "cascade.semanticId" "relationship.workspace-turn-skill-refresh"
    }
}

epic_submit_planning = code_epic_dependency_resume -> code_workspace_dependency_planning "Requests planning with the verified action receipt path" {
    properties {
        "cascade.semanticId" "relationship.epic-submit-planning"
    }
}
workspace_planning_worker = code_workspace_dependency_planning -> code_workspace_kickoff_live "Dispatches directly or through the background queue with the receipt" {
    properties {
        "cascade.semanticId" "relationship.workspace-planning-worker"
    }
}
workspace_kickoff_invoke = code_workspace_kickoff_live -> code_workspace_invoke "Routes authorized graph invocation" {
    properties {
        "cascade.semanticId" "relationship.workspace-kickoff-invoke"
    }
}

code_workspace_plan_tools = element "planning_tool_paths" "Function" "Offers optional paths when the project guide matches the adapter version and both pins." {
    properties {
        "cascade.semanticId" "element.code.workspace.plan-tools"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/ui_audit.py"
        "cascade.sourceSymbol" "planning_tool_paths"
    }
}

code_workspace_project_tools = element "project_tool_paths" "Function" "Resolves versioned archive and engine paths under the product trunk and rejects symlinks." {
    properties {
        "cascade.semanticId" "element.code.workspace.project-tools"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/ui_audit.py"
        "cascade.sourceSymbol" "project_tool_paths"
    }
}

code_workspace_ui_audit_main = element "ui_audit.main" "Function" "Selects explicit files or versioned project tools for a scoped audit and handles interruption." {
    properties {
        "cascade.semanticId" "element.code.workspace.ui-audit-main"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/ui_audit.py"
        "cascade.sourceSymbol" "main"
    }
}

code_workspace_ui_audit_run = element "run_ui_audit" "Function" "Coordinates scoped source identities, private context, pinned native invocations and atomic advisory JSON evidence." {
    properties {
        "cascade.semanticId" "element.code.workspace.ui-audit-run"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/ui_audit.py"
        "cascade.sourceSymbol" "run_ui_audit"
    }
}

code_workspace_ui_audit_select = element "select_sources" "Function" "Inventories declared regular HTML, CSS and JavaScript files with explicit exclusion, refusal and size bounds." {
    properties {
        "cascade.semanticId" "element.code.workspace.ui-audit-select"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/ui_audit.py"
        "cascade.sourceSymbol" "select_sources"
    }
}

code_workspace_ui_audit_bounded = element "run_bounded_command" "Function" "Uses subprocess and selectors to bound elapsed time and both output streams and terminate the process group on failure." {
    properties {
        "cascade.semanticId" "element.code.workspace.ui-audit-bounded"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/ui_audit.py"
        "cascade.sourceSymbol" "run_bounded_command"
    }
}

epic_context_plan_tools = code_epic_review_context -> code_workspace_plan_tools "Requests optional Linux x86-64 locations before declaration" {
    properties {
        "cascade.semanticId" "relationship.epic-context-plan-tools"
    }
}

workspace_plan_project_tools = code_workspace_plan_tools -> code_workspace_project_tools "Resolves destinations for matching guidance" {
    properties {
        "cascade.semanticId" "relationship.workspace-plan-project-tools"
    }
}

workspace_audit_project_tools = code_workspace_ui_audit_main -> code_workspace_project_tools "Resolves project files on explicit request" {
    properties {
        "cascade.semanticId" "relationship.workspace-audit-project-tools"
    }
}

workspace_ui_audit_main_run = code_workspace_ui_audit_main -> code_workspace_ui_audit_run "Invokes explicit advisory audit" {
    properties {
        "cascade.semanticId" "relationship.workspace-ui-audit-main-run"
    }
}

workspace_ui_audit_run_select = code_workspace_ui_audit_run -> code_workspace_ui_audit_select "Selects and rechecks scoped source inventory" {
    properties {
        "cascade.semanticId" "relationship.workspace-ui-audit-run-select"
    }
}

workspace_ui_audit_run_bounded = code_workspace_ui_audit_run -> code_workspace_ui_audit_bounded "Runs Git and verified native engine commands within bounds" {
    properties {
        "cascade.semanticId" "relationship.workspace-ui-audit-run-bounded"
    }
}

workspace_ui_audit_run_resolve = code_workspace_ui_audit_run -> code_workspace_visual_resolve "Resolves and rechecks declared visual context" {
    properties {
        "cascade.semanticId" "relationship.workspace-ui-audit-run-resolve"
    }
}

workspace_ui_audit_run_stage = code_workspace_ui_audit_run -> code_workspace_visual_stage_fn "Stages private context and scoped source copies" {
    properties {
        "cascade.semanticId" "relationship.workspace-ui-audit-run-stage"
    }
}

// Operator-facing loading, action feedback and pinned source presentation.

code_dashboard_board_load_failure = element "reportBoardLoadFailure" "Function" "Identifies retained rows and the server retry delay. Keeps manual retry available." {
    properties {
        "cascade.semanticId" "element.code.dashboard.board-load-failure"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "reportBoardLoadFailure"
    }
}

code_dashboard_plan_resources = element "mountPlanResources" "Function" "Binds review and actions to the page and checks the shared brief and Design owner and code revisions." {
    properties {
        "cascade.semanticId" "element.code.dashboard.plan-resources"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "mountPlanResources"
    }
}

code_dashboard_plan_read = element "readPlanResource" "Function" "Fetches review, Design or brief JSON and rejects mismatched work and document SHA." {
    properties {
        "cascade.semanticId" "element.code.dashboard.plan-read"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "readPlanResource"
    }
}

code_dashboard_plan_brief = element "mountBriefComparison" "Function" "Reveals the pinned original brief on demand while retaining the live plan and thread anchors." {
    properties {
        "cascade.semanticId" "element.code.dashboard.plan-brief"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "mountBriefComparison"
    }
}

code_dashboard_plan_tabs = element "mountReviewTabs" "Function" "Defers Design and C4 reads to their tabs and checks work, generation and snapshot pins before accepting preview resources." {
    properties {
        "cascade.semanticId" "element.code.dashboard.plan-tabs"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "mountReviewTabs"
    }
}

code_dashboard_design = element "mountDesignBrowser" "Function" "Owns inventory generations, pinned retries, newer revision notices and explicit refresh." {
    properties {
        "cascade.semanticId" "element.code.dashboard.code-dashboard-design"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "mountDesignBrowser"
    }
}

code_dashboard_plan_bootstrap = element "bootstrapPlanViewer" "Function" "Coordinates the initial work document, revision-bound comments and independent readiness with scoped retry." {
    properties {
        "cascade.semanticId" "element.code.dashboard.plan-bootstrap"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "bootstrapPlanViewer"
    }
}

code_dashboard_provider_dialog = element "changeProviderRecovery" "Function" "Shows the effective roles and explains that a Feature SWE change updates unfinished Tasks, including overrides." {
    properties {
        "cascade.semanticId" "element.code.dashboard.provider-dialog"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "changeProviderRecovery"
    }
}

code_dashboard_provider_state = element "updateProviderRecoveryDialogState" "Function" "Projects current inventory, selection, pending state and action eligibility in the dialog." {
    properties {
        "cascade.semanticId" "element.code.dashboard.provider-dialog-state"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "updateProviderRecoveryDialogState"
    }
}

code_dashboard_dependency_feedback = element "runAction" "Function" "Focuses adjacent pending feedback, tracks independent actions and reconciles settled results." {
    properties {
        "cascade.semanticId" "element.code.dashboard.dependency-feedback"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "runAction"
    }
}

code_browse_snapshot_load = element "loadSnapshot" "Function" "Loads paged pinned snapshot, retains requested link and selection through refusal and retry, and fences obsolete generations." {
    properties {
        "cascade.semanticId" "element.code.architecture-browser.snapshot-load"
        "cascade.parent" "element.component.architecture-browser"
        "cascade.sourcePath" "cascade/war_room/static/architecture_tab.js"
        "cascade.sourceSymbol" "loadSnapshot"
    }
}

code_browse_target_detail = element "renderTargetDetail" "Function" "Shows verified selected declaration, source availability and authorized controls." {
    properties {
        "cascade.semanticId" "element.code.architecture-browser.target-detail"
        "cascade.parent" "element.component.architecture-browser"
        "cascade.sourcePath" "cascade/war_room/static/architecture_tab.js"
        "cascade.sourceSymbol" "renderTargetDetail"
    }
}

code_browse_document_open = element "openDocumentResource" "Function" "Opens adjacent pinned source or document preview, fences obsolete resources and restores trigger focus." {
    properties {
        "cascade.semanticId" "element.code.architecture-browser.document-open"
        "cascade.parent" "element.component.architecture-browser"
        "cascade.sourcePath" "cascade/war_room/static/architecture_tab.js"
        "cascade.sourceSymbol" "openDocumentResource"
    }
}


rel_dashboard_provider_dialog_to_dashboard_provider_state = code_dashboard_provider_dialog -> code_dashboard_provider_state "Projects loading and returned inventory state" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-provider-dialog-to-dashboard-provider-state"
    }
}

rel_dashboard_dependency_retry_to_dashboard_dependency_feedback = code_dashboard_dependency_retry -> code_dashboard_dependency_feedback "Handles the explicit action and result" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-retry-to-dashboard-dependency-feedback"
    }
}

rel_browse_controller_to_browse_snapshot_load = code_browse_controller -> code_browse_snapshot_load "Coordinates snapshot selection" {
    properties {
        "cascade.semanticId" "relationship.rel-browse-controller-to-browse-snapshot-load"
    }
}

rel_browse_controller_to_browse_target_detail = code_browse_controller -> code_browse_target_detail "Presents the verified selected target" {
    properties {
        "cascade.semanticId" "relationship.rel-browse-controller-to-browse-target-detail"
    }
}

rel_browse_target_detail_to_browse_document_open = code_browse_target_detail -> code_browse_document_open "Opens the selected authorized resource" {
    properties {
        "cascade.semanticId" "relationship.rel-browse-target-detail-to-browse-document-open"
    }
}

rel_browse_document_open_to_browse_resource = code_browse_document_open -> code_browse_resource "Requests pinned source or design bytes" {
    properties {
        "cascade.semanticId" "relationship.rel-browse-document-open-to-browse-resource"
    }
}

dashboard_plan_bootstrap_to_epic_approval = code_dashboard_plan_resources -> code_dashboard_plan_approval "Mounts epic approval controls when readiness is available" {
    properties {
        "cascade.semanticId" "relationship.dashboard-plan-bootstrap-to-epic-approval"
    }
}

dashboard_plan_bootstrap_to_feature_approval = code_dashboard_plan_resources -> code_dashboard_feature_plan_approval "Mounts feature approval controls when readiness is available" {
    properties {
        "cascade.semanticId" "relationship.dashboard-plan-bootstrap-to-feature-approval"
    }
}

code_dashboard_board_load_success = element "reportBoardLoaded" "Function" "Presents successful or empty board read state." {
    properties {
        "cascade.semanticId" "element.code.dashboard.board-load-success"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "reportBoardLoaded"
    }
}

code_dashboard_board_refresh_host = element "refreshBoard" "Function" "Wraps shared board reads and reports failure while retaining last good state." {
    properties {
        "cascade.semanticId" "element.code.dashboard.board-refresh-host"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/war_room.js"
        "cascade.sourceSymbol" "refreshBoard"
    }
}

code_dashboard_plan_dependency_mount = element "initDependencyReviewChrome" "Function" "Mounts shared software dependency review and applies projected readiness." {
    properties {
        "cascade.semanticId" "element.code.dashboard.plan-dependency-mount"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "initDependencyReviewChrome"
    }
}

code_dashboard_dependency_settle = element "settleAction" "Function" "Waits for independent overlapping actions; fences detached or superseded renders." {
    properties {
        "cascade.semanticId" "element.code.dashboard.dependency-settle"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "settleAction"
    }
}

code_dashboard_dependency_reconcile = element "reconcile" "Function" "Rereads canonical status after overlap; exposes read-only refresh after failure." {
    properties {
        "cascade.semanticId" "element.code.dashboard.dependency-reconcile"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "reconcile"
    }
}

code_dashboard_dependency_read = element "readProjection" "Function" "Reads Epic software dependency status at the observed document revision." {
    properties {
        "cascade.semanticId" "element.code.dashboard.dependency-read"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "readProjection"
    }
}

code_dashboard_dependency_retire = element "retireRequestId" "Function" "Retires only the acknowledged submitted key and retry identity." {
    properties {
        "cascade.semanticId" "element.code.dashboard.dependency-retire"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/dependency_review_ui.js"
        "cascade.sourceSymbol" "retireRequestId"
    }
}

code_dashboard_plan_readiness_update = element "applyReadinessToPlanBar" "Function" "Applies current projected readiness to the Plan controls." {
    properties {
        "cascade.semanticId" "element.code.dashboard.plan-readiness-update"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/epic_plan_readiness_ui.js"
        "cascade.sourceSymbol" "applyReadinessToPlanBar"
    }
}

code_dashboard_active_scope = element "active_feature_readiness" "Function" "Shows original approval as read-only during ordinary execution. Corrective Features retain exact approval controls." {
    properties {
        "cascade.semanticId" "element.code.dashboard.active-scope"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "active_feature_readiness"
    }
}

code_dashboard_envelope = element "review_envelope" "Function" "Returns review state and a bound context when available. An unavailable review leaves the written plan readable." {
    properties {
        "cascade.semanticId" "element.code.dashboard.envelope"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/architecture_routes.py"
        "cascade.sourceSymbol" "review_envelope"
    }
}

code_dashboard_document_read = element "WarRoomRequestHandler._handle_doc_with_snapshot" "Method" "Builds the compatible full response with review and design comparison." {
    properties {
        "cascade.semanticId" "element.code.dashboard.document-read"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._handle_doc_with_snapshot"
    }
}

code_dashboard_document_serialize = element "work_doc_to_dict" "Function" "Serializes document and shared work metadata." {
    properties {
        "cascade.semanticId" "element.code.dashboard.document-serialize"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "work_doc_to_dict"
    }
}

rel_dashboard_board_refresh_host_to_dashboard_board_load_failure = code_dashboard_board_refresh_host -> code_dashboard_board_load_failure "Presents a failed board load" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-board-refresh-host-to-dashboard-board-load-failure"
    }
}


rel_dashboard_board_refresh_host_to_dashboard_board_refresh = code_dashboard_board_refresh_host -> code_dashboard_board_refresh "Calls shared bounded board read" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-board-refresh-host-to-dashboard-board-refresh"
    }
}

rel_dashboard_board_refresh_to_dashboard_board_load_success = code_dashboard_board_refresh -> code_dashboard_board_load_success "Reports successful projection" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-board-refresh-to-dashboard-board-load-success"
    }
}

rel_dashboard_plan_bootstrap_to_dashboard_plan_dependency_mount = code_dashboard_plan_resources -> code_dashboard_plan_dependency_mount "Mounts matched Epic dependency status independently of approval and reconciles actions through review state" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-plan-bootstrap-to-dashboard-plan-dependency-mount"
    }
}

rel_dashboard_plan_dependency_mount_to_dashboard_dependency_retry = code_dashboard_plan_dependency_mount -> code_dashboard_dependency_retry "Calls shared renderer" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-plan-dependency-mount-to-dashboard-dependency-retry"
    }
}

rel_dashboard_plan_dependency_mount_to_dashboard_plan_readiness_update = code_dashboard_plan_dependency_mount -> code_dashboard_plan_readiness_update "Applies current planning readiness in projection callback" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-plan-dependency-mount-to-dashboard-plan-readiness-update"
    }
}

rel_dashboard_dependency_feedback_to_dashboard_dependency_settle = code_dashboard_dependency_feedback -> code_dashboard_dependency_settle "Settles independent POST results or refusals" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-feedback-to-dashboard-dependency-settle"
    }
}

rel_dashboard_dependency_feedback_to_dashboard_dependency_retire = code_dashboard_dependency_feedback -> code_dashboard_dependency_retire "Retires acknowledged retry identity" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-feedback-to-dashboard-dependency-retire"
    }
}

rel_dashboard_dependency_settle_to_dashboard_dependency_reconcile = code_dashboard_dependency_settle -> code_dashboard_dependency_reconcile "Reconciles after all overlapping actions settle" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-settle-to-dashboard-dependency-reconcile"
    }
}

rel_dashboard_dependency_reconcile_to_dashboard_dependency_read = code_dashboard_dependency_reconcile -> code_dashboard_dependency_read "Reads current canonical projection" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-reconcile-to-dashboard-dependency-read"
    }
}

rel_dashboard_dependency_read_to_dashboard_router = code_dashboard_dependency_read -> code_dashboard_router "Checks revision-bound dependency evidence" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-dependency-read-to-dashboard-router"
    }
}

rel_dashboard_plan_bootstrap_to_dashboard_router = code_dashboard_plan_bootstrap -> code_dashboard_router "Requests content-only Markdown and navigation" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-plan-bootstrap-to-dashboard-router"
    }
}

rel_dashboard_router_to_dashboard_document_read = code_dashboard_router -> code_dashboard_document_read "Dispatches document GET" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-router-to-dashboard-document-read"
    }
}


rel_dashboard_document_serialize_to_dashboard_review_serialization = code_dashboard_document_serialize -> code_dashboard_review_serialization "Shares metadata with Board" {
    properties {
        "cascade.semanticId" "relationship.rel-dashboard-document-serialize-to-dashboard-review-serialization"
    }
}

rel_browse_snapshot_load_to_browse_projection = code_browse_snapshot_load -> code_browse_projection "GET pinned snapshot projection and remaining view metadata" {
    properties {
        "cascade.semanticId" "relationship.rel-browse-snapshot-load-to-browse-projection"
    }
}

code_feature_admit_resume = element "_admit_or_resume" "Function" "Serializes repair generations under the lifecycle lock and rejoins matching request identity." {
    properties {
        "cascade.semanticId" "element.code.feature.admit-resume"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "_admit_or_resume"
    }
}

code_feature_prepare_open_review = element "_prepare_open_review_action" "Function" "Snapshots original review, request, owner, scope and planned document introduction before authority." {
    properties {
        "cascade.semanticId" "element.code.feature.prepare-open-review"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "_prepare_open_review_action"
    }
}

code_watchdog_external_merge_observation = element "_observe_external_merge" "Function" "Checks native merged-review ancestry, merge parent and target reachability evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.external-merge-observation"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_observe_external_merge"
    }
}

code_feature_repair_to_admit_resume = code_feature_repair -> code_feature_admit_resume "Admits or replays the scoped request" {
    properties {
        "cascade.semanticId" "relationship.code-feature-repair-to-admit-resume"
    }
}

code_feature_admit_resume_to_prepare = code_feature_admit_resume -> code_feature_prepare_open_review "Prepares one new open-review generation under the lifecycle lock" {
    properties {
        "cascade.semanticId" "relationship.code-feature-admit-resume-to-prepare"
    }
}

code_watchdog_record_to_external_merge = code_watchdog_review_evidence_record -> code_watchdog_external_merge_observation "Checks advanced merged source evidence" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-record-to-external-merge"
    }
}

code_teams_review_checkouts = element "registered_review_checkouts" "Function" "Resolve canonical source and actual registered predecessor or Epic target independently of parent authority; unreadable registry yields an evidence refusal." {
    properties {
        "cascade.semanticId" "element.code.teams.registered-review-checkouts"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "registered_review_checkouts"
    }
}

code_teams_coordination_descendant = element "coordination_descendant" "Function" "Prove Git ancestry and exact shared blobs or paired lifecycle moves, including active cards absent from the predecessor." {
    properties {
        "cascade.semanticId" "element.code.teams.coordination-descendant"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "coordination_descendant"
    }
}

code_teams_clean_review_pins = element "clean_review_pins" "Function" "Bind clean local heads to the remote pair. Verify stacked predecessor closeout notes against the exact completion inherited by the dependent." {
    properties {
        "cascade.semanticId" "element.code.teams.clean-review-pins"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "clean_review_pins"
    }
}

code_watchdog_open_source_observation = element "_open_source_observation" "Function" "Reconcile advanced published source and actual target with local pins, authority and exact check evidence." {
    properties {
        "cascade.semanticId" "element.code.watchdog.open-source-observation"
        "cascade.parent" "element.component.watchdog"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_open_source_observation"
    }
}

code_teams_pins_to_checkouts = code_teams_clean_review_pins -> code_teams_review_checkouts "Resolves both registered checkouts" {
    properties {
        "cascade.semanticId" "relationship.code-teams-pins-to-checkouts"
    }
}

code_teams_pins_to_coordination = code_teams_clean_review_pins -> code_teams_coordination_descendant "Checks descendant content against the observed other side" {
    properties {
        "cascade.semanticId" "relationship.code-teams-pins-to-coordination"
    }
}

code_watchdog_record_to_open_source = code_watchdog_review_evidence_record -> code_watchdog_open_source_observation "Proves an open source advance before observation CAS" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-record-to-open-source"
    }
}

code_watchdog_open_source_to_pins = code_watchdog_open_source_observation -> code_teams_clean_review_pins "Proves the actual registered pair" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-open-source-to-pins"
    }
}

code_feature_gate_to_review_pins = code_feature_mandatory_gates -> code_teams_clean_review_pins "Rechecks exact local pins before authority" {
    properties {
        "cascade.semanticId" "relationship.code-feature-gate-to-review-pins"
    }
}

code_feature_repair_classification = element "classify_open_review_repair" "Function" "Start Feature Lead repair from Git conflicts. Retain explicit implementation scope and independent acceptance obligations." {
    properties {
        "cascade.semanticId" "element.code.feature.repair-classification"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "classify_open_review_repair"
    }
}

code_teams_merge_material = element "inspect_owned_merge" "Function" "Check the pinned merge and preserve automatic changes outside conflicts, documentation, C4 and declared related files." {
    properties {
        "cascade.semanticId" "element.code.teams.merge-material"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_rebase.py"
        "cascade.sourceSymbol" "inspect_owned_merge"
    }
}

code_feature_gate_to_classification = code_feature_mandatory_gates -> code_feature_repair_classification "Classifies only after exact evidence and authority gates" {
    properties {
        "cascade.semanticId" "relationship.code-feature-gate-to-classification"
    }
}

code_feature_classification_to_merge_material = code_feature_repair_classification -> code_teams_merge_material "Derives conflict paths from Git for the pinned pair with one merge base" {
    properties {
        "cascade.semanticId" "relationship.code-feature-classification-to-merge-material"
    }
}

code_teams_preview_to_merge_material = code_teams_merge_preview -> code_teams_merge_material "Reads exact conflict and tree proof" {
    properties {
        "cascade.semanticId" "relationship.code-teams-preview-to-merge-material"
    }
}

code_teams_owned_resolution_to_merge_material = code_teams_owned_resolution -> code_teams_merge_material "Checks exact merge bases and authorized conflict paths" {
    properties {
        "cascade.semanticId" "relationship.code-teams-owned-resolution-to-merge-material"
    }
}

code_watchdog_actionable_to_feature_classification = code_watchdog_actionable_review -> code_feature_repair_classification "Projects the admitted lane and proof through the guarded Feature request" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-actionable-to-feature-classification"
    }
}

code_feature_delivery_pending = element "mark_feature_repair_delivery_pending" "Function" "Records the exact validated Task pair on the live repair generation under the lifecycle lock." {
    properties {
        "cascade.semanticId" "element.code.feature.delivery-pending"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "mark_feature_repair_delivery_pending"
    }
}

code_feature_inherited_notes = element "_exclude_predecessor_notes" "Function" "Replay each accepted Task tree on the published predecessor. Remove only inherited plan and design notes in a private Git index. Verify an exact round trip and keep a local dispatch checkpoint." {
    properties {
        "cascade.semanticId" "element.code.feature.inherited-notes"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "_exclude_predecessor_notes"
    }
}

code_feature_adopt = element "adopt_feature_publication" "Function" "After forge confirmation, update the dependent checkout and retain the original history. Leave the predecessor untouched." {
    properties {
        "cascade.semanticId" "element.code.feature.adopt"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "adopt_feature_publication"
    }
}

code_feature_publication_tail = element "_build_publication_tail" "Function" "Order deliveries by ancestry in an isolated Git index. Include the final board changes in the last Task commit." {
    properties {
        "cascade.semanticId" "element.code.feature.publication-tail"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "_build_publication_tail"
    }
}

code_boss_publication_pending = element "_scoped_repair_publication_pending" "Function" "Detects a bound repair generation whose Task or owner delivery still needs exact candidate publication." {
    properties {
        "cascade.semanticId" "element.code.boss.publication-pending"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "_scoped_repair_publication_pending"
    }
}

code_queue_to_repair_delivery = code_task_delivery_queue -> code_feature_delivery_pending "Binds validated delivery to the repair before advertising the queue entry" {
    properties {
        "cascade.semanticId" "relationship.code-queue-to-repair-delivery"
    }
}

code_feature_prepare_to_tail = code_feature_publication_retirements -> code_feature_publication_tail "Builds the normalized tail from integrated deliverables and the final tree" {
    properties {
        "cascade.semanticId" "relationship.code-feature-prepare-to-tail"
    }
}

code_boss_review_to_publication_pending = code_boss_review -> code_boss_publication_pending "Checks whether the original review still needs publication on its bound generation" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-to-publication-pending"
    }
}

code_task_repair_link = element "_feature_repair_delivery_link" "Function" "Binds the reserved repair or verifier child to its original generation in queue metadata." {
    properties {
        "cascade.semanticId" "element.code.task.repair-link"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "_feature_repair_delivery_link"
    }
}

code_task_stack_evidence = element "publication_task_receipts" "Function" "Require exact completed queue pairs under one lifecycle lock without rearming delivery." {
    properties {
        "cascade.semanticId" "element.code.task.stack-evidence"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task/action_recovery.py"
        "cascade.sourceSymbol" "publication_task_receipts"
    }
}

code_task_completed_repair_delivery = element "completed_repair_delivery" "Function" "Joins canonical completion, exact queue pair and TaskMerged Git parents; resolves late original admission without changing queue metadata." {
    properties {
        "cascade.semanticId" "element.code.task.completed-repair-delivery"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "completed_repair_delivery"
    }
}

code_feature_reconcile_delivery = element "reconcile_feature_repair_delivery" "Function" "Selects the live repair and records delivery from one locked ledger snapshot. Requires valid independent verification when requested." {
    properties {
        "cascade.semanticId" "element.code.feature.reconcile-delivery"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "reconcile_feature_repair_delivery"
    }
}

code_feature_bounded_delivery = element "_owner_reconciliation_delivery" "Function" "Verifies the committed mechanical tree or bounded owner resolution against the admitted pair and authorized paths." {
    properties {
        "cascade.semanticId" "element.code.feature.bounded-delivery"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "_owner_reconciliation_delivery"
    }
}

code_feature_publication_receipt = element "mark_feature_repair_publication" "Function" "Join the observed published head to its proof on the original action. Leave independent verification pending." {
    properties {
        "cascade.semanticId" "element.code.feature.publication-receipt"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "mark_feature_repair_publication"
    }
}

code_boss_poll_feature_reviews = element "poll_feature_reviews" "Function" "Reconciles scoped repair delivery and resumes exact candidate publication on safe review sweeps." {
    properties {
        "cascade.semanticId" "element.code.boss.poll-feature-reviews"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/review.py"
        "cascade.sourceSymbol" "poll_feature_reviews"
    }
}

code_task_queue_repair_link = code_task_delivery_queue -> code_task_repair_link "Pins action and generation before indexing delivery" {
    properties {
        "cascade.semanticId" "relationship.code-task-queue-repair-link"
    }
}

code_task_retry_repair_receipt = code_boss_retry -> code_feature_reconcile_delivery "Reconciles completed deliveries even when the scheduling index is empty" {
    properties {
        "cascade.semanticId" "relationship.code-task-retry-repair-receipt"
    }
}

code_feature_reconcile_task_receipt = code_feature_reconcile_delivery -> code_task_completed_repair_delivery "Verifies the immutable completed Task delivery" {
    properties {
        "cascade.semanticId" "relationship.code-feature-reconcile-task-receipt"
    }
}

code_feature_reconcile_owner_receipt = code_feature_reconcile_delivery -> code_feature_bounded_delivery "Recognizes bounded owner resolution without a Task" {
    properties {
        "cascade.semanticId" "relationship.code-feature-reconcile-owner-receipt"
    }
}

code_feature_resume_delivery = code_feature_admit_resume -> code_feature_reconcile_delivery "Resumes admitted action from durable delivery" {
    properties {
        "cascade.semanticId" "relationship.code-feature-resume-delivery"
    }
}

code_boss_poll_repair_delivery = code_boss_poll_feature_reviews -> code_feature_reconcile_delivery "Consumes current durable delivery before selecting publication" {
    properties {
        "cascade.semanticId" "relationship.code-boss-poll-repair-delivery"
    }
}

code_boss_poll_publisher = code_boss_poll_feature_reviews -> code_boss_review "Resumes the existing original review publisher" {
    properties {
        "cascade.semanticId" "relationship.code-boss-poll-publisher"
    }
}

code_boss_obligation_delivery = code_boss_obligation -> code_feature_reconcile_delivery "Checks exact delivery prerequisite before independent closeout" {
    properties {
        "cascade.semanticId" "relationship.code-boss-obligation-delivery"
    }
}

code_boss_review_publication_receipt = code_boss_review -> code_feature_publication_receipt "Records candidate proof after publication and on replay" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-publication-receipt"
    }
}

code_feature_bounded_preview = code_feature_bounded_delivery -> code_teams_merge_material "Compare owner resolution to the isolated exact merge preview" {
    properties {
        "cascade.semanticId" "relationship.code-feature-bounded-preview"
    }
}

code_feature_owner_stage = code_feature_bounded_delivery -> code_watchdog_stage_receipt "Record exact owner resolution material as a durable stage" {
    properties {
        "cascade.semanticId" "relationship.code-feature-owner-stage"
    }
}

code_feature_publication_stage = code_feature_publication_receipt -> code_watchdog_stage_receipt "Record matching published proof before independent verification" {
    properties {
        "cascade.semanticId" "relationship.code-feature-publication-stage"
    }
}

code_feature_delivered_history = element "_prepare_delivered_repair" "Function" "Verify current introduction authority, complete published Task set and exact delivered merges while retaining repair and target ancestry." {
    properties {
        "cascade.semanticId" "element.code.feature.delivered-history"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/publication.py"
        "cascade.sourceSymbol" "_prepare_delivered_repair"
    }
}

code_teams_required_source_paths = element "_retains_required_source_paths" "Function" "Compare required Feature and Task record blobs in the exact source and prospective merge result." {
    properties {
        "cascade.semanticId" "element.code.teams.required-source-paths"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "_retains_required_source_paths"
    }
}

feature_prepare_excludes_notes = code_feature_publication_retirements -> code_feature_inherited_notes "Separates inherited notes when the registered fork is ahead of its PR" {
    properties {
        "cascade.semanticId" "relationship.feature-prepare-excludes-notes"
    }
}

boss_review_adopt = code_boss_review -> code_feature_adopt "Adopts the confirmed candidate on the dependent branch" {
    properties {
        "cascade.semanticId" "relationship.boss-review-adopt"
    }
}

code_feature_prepare_to_delivered_history = code_feature_publication_retirements -> code_feature_delivered_history "Checks the exact delivered repair history without flattening its merge ancestry" {
    properties {
        "cascade.semanticId" "relationship.code-feature-prepare-to-delivered-history"
    }
}

code_feature_delivered_history_to_receipt = code_feature_delivered_history -> code_task_completed_repair_delivery "Requires the original completed merge receipt" {
    properties {
        "cascade.semanticId" "relationship.code-feature-delivered-history-to-receipt"
    }
}

code_feature_delivered_history_to_match = code_feature_delivered_history -> code_teams_receipt_match "Recover a locally validated repair prefix from its settled receipt" {
    properties {
        "cascade.semanticId" "relationship.code-feature-delivered-history-to-match"
    }
}

code_teams_inspect_to_required_source = code_teams_material_inspect -> code_teams_required_source_paths "Requires source record blobs to survive the exact merge before admission" {
    properties {
        "cascade.semanticId" "relationship.code-teams-inspect-to-required-source"
    }
}

code_teams_validate_to_required_source = code_teams_candidate_validate -> code_teams_required_source_paths "Rechecks required source records before running approved checks" {
    properties {
        "cascade.semanticId" "relationship.code-teams-validate-to-required-source"
    }
}

code_feature_late_original_delivery = element "late_original_delivery_base" "Function" "Proves the current original parent-mismatch admission, immutable pair and exact target parent across tracking and product roots." {
    properties {
        "cascade.semanticId" "element.code.feature.late-original-delivery"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "late_original_delivery_base"
    }
}

code_task_resume_queued_merge = element "_resume_queued_merge" "Function" "Executes the original queued merge, retains pre-move parent identity, and uses the exact queued receipt without reopening a stale projected Task path; the supervisor sweep recovers interrupted delivery." {
    properties {
        "cascade.semanticId" "element.code.task.resume-queued-merge"
        "cascade.parent" "element.component.task-team"
        "cascade.sourcePath" "cascade/task_rollup.py"
        "cascade.sourceSymbol" "_resume_queued_merge"
    }
}

code_task_delivery_to_late_authority = code_task_completed_repair_delivery -> code_feature_late_original_delivery "Checks the admission-bound target for a queue predating repair" {
    properties {
        "cascade.semanticId" "relationship.code-task-delivery-to-late-authority"
    }
}

code_task_resume_to_reconcile = code_task_resume_queued_merge -> code_feature_reconcile_delivery "Joins the completed delivery without changing immutable queue evidence" {
    properties {
        "cascade.semanticId" "relationship.code-task-resume-to-reconcile"
    }
}

code_boss_retry_to_resume_queue = code_boss_retry -> code_task_resume_queued_merge "Claims the existing queued action" {
    properties {
        "cascade.semanticId" "relationship.code-boss-retry-to-resume-queue"
    }
}

code_feature_repair_scope = element "repair_scope_approved" "Function" "Compares the saved approval mode and accepted digest to the committed pre-introduction scope and current scope after reversing its exact marker." {
    properties {
        "cascade.semanticId" "element.code.feature.repair-scope"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/readiness_evidence.py"
        "cascade.sourceSymbol" "repair_scope_approved"
    }
}

code_feature_verifier_candidate = element "repair_verifier_candidate" "Function" "Joins immutable implementation merge evidence to the verifier tested base and current delivered tree, allowing lifecycle checkpoints." {
    properties {
        "cascade.semanticId" "element.code.feature.verifier-candidate"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "repair_verifier_candidate"
    }
}

code_feature_turn_events = element "feature_turn_events" "Function" "Keep notes as context for the final Task merge and preserve the priority of a newer authorized repair." {
    properties {
        "cascade.semanticId" "element.code.feature.turn-events"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/graph.py"
        "cascade.sourceSymbol" "feature_turn_events"
    }
}

code_feature_first_role = element "_first_feature_role" "Function" "Route Task review to the Architect and final integration or a FeatureReviewConflict notice to the Lead. The Lead handles a conflict notice in one turn." {
    properties {
        "cascade.semanticId" "element.code.feature.first-role"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/graph.py"
        "cascade.sourceSymbol" "_first_feature_role"
    }
}

code_feature_after_lead = element "_after_feature_lead" "Function" "Ends after integration review, bounded repair or a persisted repair Task handoff. The Architect reviews actual child results." {
    properties {
        "cascade.semanticId" "element.code.feature.after-lead"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/graph.py"
        "cascade.sourceSymbol" "_after_feature_lead"
    }
}

workspace_feature_turn_events = code_workspace_delivery_locked -> code_feature_turn_events "Selects actionable Feature events before advancing the queue cursor" {
    properties {
        "cascade.semanticId" "relationship.workspace-feature-turn-events"
    }
}

feature_events_graph = code_feature_turn_events -> code_feature_graph "Supplies actionable inputs for checkpointed delivery" {
    properties {
        "cascade.semanticId" "relationship.feature-events-graph"
    }
}

feature_graph_first_role = code_feature_graph -> code_feature_first_role "Selects the reviewer after ingest" {
    properties {
        "cascade.semanticId" "relationship.feature-graph-first-role"
    }
}

feature_first_role_request = code_feature_request_review -> code_feature_first_role "Requests technical review by the Architect" {
    properties {
        "cascade.semanticId" "relationship.feature-first-role-request"
    }
}

feature_graph_to_after_lead = code_feature_graph -> code_feature_after_lead "Ends integrated review and bounded repair after one Lead turn" {
    properties {
        "cascade.semanticId" "relationship.feature-graph-to-after-lead"
    }
}

code_feature_open_scope = element "open_review_scope_authorized" "Function" "Verify approved scope, registered review and claim. An exhausted budget blocks new work but permits publication of a delivered repair." {
    properties {
        "cascade.semanticId" "element.code.feature.open-review-scope"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "open_review_scope_authorized"
    }
}

watchdog_authority_to_feature_scope = code_watchdog_repair_task_authority -> code_feature_open_scope "Requires the saved approval digest and committed pre-introduction material" {
    properties {
        "cascade.semanticId" "relationship.watchdog-authority-to-feature-scope"
    }
}

feature_scope_to_revision = code_feature_repair_scope -> code_feature_revision "Compares accepted and current scoped or exact digest" {
    properties {
        "cascade.semanticId" "relationship.feature-scope-to-revision"
    }
}

feature_mint_to_verifier_candidate = code_feature_guarded_mint -> code_feature_verifier_candidate "Requires the exact completed implementation product before verifier reservation" {
    properties {
        "cascade.semanticId" "relationship.feature-mint-to-verifier-candidate"
    }
}

watchdog_authority_to_verifier_candidate = code_watchdog_repair_task_authority -> code_feature_verifier_candidate "Refuses verifier dispatch on changed delivered material" {
    properties {
        "cascade.semanticId" "relationship.watchdog-authority-to-verifier-candidate"
    }
}

feature_reconcile_to_verifier_candidate = code_feature_reconcile_delivery -> code_feature_verifier_candidate "Verifies the independent tested base and current delivered candidate" {
    properties {
        "cascade.semanticId" "relationship.feature-reconcile-to-verifier-candidate"
    }
}

feature_verifier_to_task_receipt = code_feature_verifier_candidate -> code_task_completed_repair_delivery "Reads canonical immutable implementation completion" {
    properties {
        "cascade.semanticId" "relationship.feature-verifier-to-task-receipt"
    }
}

agent_dispatch_to_feature_mint = code_agent_dispatch -> code_feature_mint "Forwards the assignment, skills and any authorized repair arguments" {
    properties {
        "cascade.semanticId" "relationship.agent-dispatch-to-feature-mint"
    }
}

agent_dispatch_feature_tool = agent_component -> feature_team "Invokes the registered guarded Feature tool on its owning scope" {
    properties {
        "cascade.semanticId" "relationship.agent-dispatch-feature-tool"
    }
}

agent_dispatch_epic_tool = agent_component -> epic_team "Invokes the registered guarded Epic tool on its owning scope" {
    properties {
        "cascade.semanticId" "relationship.agent-dispatch-epic-tool"
    }
}

task_reports_feature_delivery = task_team -> feature_team "Returns tested changes or failed attempts for Architect review. Repair deliveries retain their generation." {
    properties {
        "cascade.semanticId" "relationship.task-reports-feature-delivery"
    }
}

code_feature_bounded_session = element "bounded_owner_turn_material" "Function" "Bind the Lead to the repair and original PR. Record related files and publish repair stages and blockers for the War Room." {
    properties {
        "cascade.semanticId" "element.code.feature.bounded-session"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "bounded_owner_turn_material"
    }
}

code_agent_owner_directive = element "_append_planning_tool_directive" "Function" "Guides Feature owners to consolidate feedback, check evidence against the diff, wait for sibling fixes and review integration. Defines authorized conflict repair." {
    properties {
        "cascade.semanticId" "element.code.agent.owner-directive"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/graph_turn.py"
        "cascade.sourceSymbol" "_append_planning_tool_directive"
    }
}

feature_open_scope_to_receipt = code_feature_open_scope -> code_feature_repair_scope "Compares original and current scope to the saved approval receipt" {
    properties {
        "cascade.semanticId" "relationship.feature-open-scope-to-receipt"
    }
}

feature_bounded_session_to_scope = code_feature_bounded_session -> code_feature_open_scope "Requires the same authenticated scope for an owner session" {
    properties {
        "cascade.semanticId" "relationship.feature-bounded-session-to-scope"
    }
}

feature_bounded_session_to_event = code_feature_bounded_session -> code_watchdog_repair_authority "Authenticates the current persisted authority event" {
    properties {
        "cascade.semanticId" "relationship.feature-bounded-session-to-event"
    }
}

agent_planning_to_bounded_session = code_agent_planning -> code_feature_bounded_session "Obtains authenticated conflict inputs before owner launch" {
    properties {
        "cascade.semanticId" "relationship.agent-planning-to-bounded-session"
    }
}

feature_runtime_to_bounded_session = code_feature_runtime -> code_feature_bounded_session "Resolves the exact bounded semantic session for the Feature Lead" {
    properties {
        "cascade.semanticId" "relationship.feature-runtime-to-bounded-session"
    }
}

agent_planning_to_owner_directive = code_agent_planning -> code_agent_owner_directive "Builds the bounded owner prompt or normal planning directive" {
    properties {
        "cascade.semanticId" "relationship.agent-planning-to-owner-directive"
    }
}

code_teams_resolution_ready = element "local_review_resolution_ready" "Function" "Checks the owned checkout, integrated heads and recorded conflict paths." {
    properties {
        "cascade.semanticId" "element.code.teams.owned-resolution-ready"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/team_review_recovery.py"
        "cascade.sourceSymbol" "local_review_resolution_ready"
    }
}

code_teams_publication_reconcile = element "reconcile_review_publication" "Function" "Match the checkpoint, settled validation and actual source on the registered PR. A later target advance cannot erase the push." {
    properties {
        "cascade.semanticId" "element.code.teams.publication-reconcile"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/team_review_recovery.py"
        "cascade.sourceSymbol" "reconcile_review_publication"
    }
}

code_teams_leased_source = element "publish_leased_review_source" "Function" "Publishes the immutable candidate to one source ref with an explicit lease, bounded Git transport and sanitized failure classification." {
    properties {
        "cascade.semanticId" "element.code.teams.leased-source"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/tracking.py"
        "cascade.sourceSymbol" "publish_leased_review_source"
    }
}

code_teams_retry_health = element "retry_review_health" "Function" "Authenticates the owner before re-entering current review observation and recovery admission." {
    properties {
        "cascade.semanticId" "element.code.teams.retry-review-health"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_health.py"
        "cascade.sourceSymbol" "retry_review_health"
    }
}

code_feature_mechanical_repair = element "continue_mechanical_review_repair" "Function" "Merge the verified current target into the Feature for exact validation and source publication, including when GitHub reports an older PR base." {
    properties {
        "cascade.semanticId" "element.code.feature.mechanical-repair"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "continue_mechanical_review_repair"
    }
}

code_feature_publication_authority = element "scoped_repair_publication_authorized" "Function" "Recheck the open review, approved scope, current target and check policy before publishing the accepted delivery." {
    properties {
        "cascade.semanticId" "element.code.feature.publication-authority"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "scoped_repair_publication_authorized"
    }
}

code_epic_owned_resolution_to_code_teams_publication = code_epic_owned_resolution -> code_teams_publication "Invokes the retained Epic publication action" {
    properties {
        "cascade.semanticId" "relationship.code-epic-owned-resolution-to-code-teams-publication"
    }
}

code_feature_owned_resolution_to_code_teams_publication = code_feature_owned_resolution -> code_teams_publication "Joins the canonical Feature repair action" {
    properties {
        "cascade.semanticId" "relationship.code-feature-owned-resolution-to-code-teams-publication"
    }
}

code_teams_publication_to_code_boss_review = code_teams_publish_candidate -> code_boss_review "Continues or publishes the same scoped Feature repair" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-boss-review"
    }
}

code_teams_publication_to_code_teams_resolution_ready = code_teams_publish_candidate -> code_teams_resolution_ready "Checks the committed owned resolution" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-teams-resolution-ready"
    }
}

code_teams_publication_to_code_teams_publication_reconcile = code_teams_publish_candidate -> code_teams_publication_reconcile "Checks an interrupted source effect before retry" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-teams-publication-reconcile"
    }
}

teams_reconcile_to_task_observed_publication = code_teams_publication_reconcile -> code_task_observed_publication "Persist completion after matching remote heads and receipt" {
    properties {
        "cascade.semanticId" "relationship.teams-reconcile-to-task-observed-publication"
    }
}

epic_wiring_to_message_team = code_epic_wiring -> code_epic_message_team "Register direct family messages" {
    properties {
        "cascade.semanticId" "relationship.epic-wiring-to-message-team"
    }
}

epic_wiring_to_supervise_child = code_epic_wiring -> code_epic_supervise "Register child inspection and recovery" {
    properties {
        "cascade.semanticId" "relationship.epic-wiring-to-supervise-child"
    }
}

agent_planning_to_mandatory_owner = code_agent_planning -> code_agent_mandatory_owner "Bind repair instructions to the admitted turn" {
    properties {
        "cascade.semanticId" "relationship.agent-planning-to-mandatory-owner"
    }
}

watchdog_reminder_to_current_operator_request = code_watchdog_idle_reminder -> code_task_current_operator_request "Defer to a human decision before queueing" {
    properties {
        "cascade.semanticId" "relationship.watchdog-reminder-to-current-operator-request"
    }
}

agent_owner_to_current_operator_request = code_agent_mandatory_owner -> code_task_current_operator_request "Recheck before starting the reminder" {
    properties {
        "cascade.semanticId" "relationship.agent-owner-to-current-operator-request"
    }
}

task_observed_publication_to_finalize = code_task_observed_publication -> code_task_finalize "Settle a running attempt after its owner exits" {
    properties {
        "cascade.semanticId" "relationship.task-observed-publication-to-finalize"
    }
}

code_teams_publication_to_code_teams_retry_health = code_teams_publish_candidate -> code_teams_retry_health "Re-enters scoped health observation" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-teams-retry-health"
    }
}

code_teams_validate_publish_to_code_teams_leased_source = code_teams_validate_publish -> code_teams_leased_source "Publishes the exact validated source" {
    properties {
        "cascade.semanticId" "relationship.code-teams-validate-publish-to-code-teams-leased-source"
    }
}

code_boss_review_to_code_teams_leased_source = code_boss_review -> code_teams_leased_source "Publishes the original Feature source" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-to-code-teams-leased-source"
    }
}

code_boss_review_to_code_feature_mechanical_repair = code_boss_review -> code_feature_mechanical_repair "Continues the admitted clean merge without a role turn" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-to-code-feature-mechanical-repair"
    }
}

code_boss_review_to_code_feature_publication_authority = code_boss_review -> code_feature_publication_authority "Rechecks approved material and current delivery before publication" {
    properties {
        "cascade.semanticId" "relationship.code-boss-review-to-code-feature-publication-authority"
    }
}

feature_history_to_task_publication = code_feature_delivered_history -> code_boss_task_publication_recorded "Recover the prior published Task set for another repair" {
    properties {
        "cascade.semanticId" "relationship.feature-history-to-task-publication"
    }
}

feature_authority_to_open_scope = code_feature_publication_authority -> code_feature_open_scope "Check publication scope without granting new work" {
    properties {
        "cascade.semanticId" "relationship.feature-authority-to-open-scope"
    }
}

feature_receipt_to_publication_match = code_feature_publication_receipt -> code_boss_exact_result "Join the observed candidate to its generation" {
    properties {
        "cascade.semanticId" "relationship.feature-receipt-to-publication-match"
    }
}

watchdog_restoration_to_publication_match = code_watchdog_check_restoration -> code_boss_exact_result "Require publication proof before checking the fresh run" {
    properties {
        "cascade.semanticId" "relationship.watchdog-restoration-to-publication-match"
    }
}

code_feature_mechanical_repair_to_code_feature_publication_authority = code_feature_mechanical_repair -> code_feature_publication_authority "Rechecks the admitted scope before updating the owner checkout" {
    properties {
        "cascade.semanticId" "relationship.code-feature-mechanical-repair-to-code-feature-publication-authority"
    }
}

code_feature_start_bounded_resolution = element "start_bounded_review_resolution" "Function" "Prepares the admitted Feature merge for the scoped owner, comparing the authenticated paths, introduction and actual original refs." {
    properties {
        "cascade.semanticId" "element.code.feature.start-bounded-resolution"
        "cascade.parent" "element.component.feature-team"
        "cascade.sourcePath" "cascade/feature/repair.py"
        "cascade.sourceSymbol" "start_bounded_review_resolution"
    }
}

code_teams_owned_resolution_to_feature_start_bounded = code_teams_owned_resolution -> code_feature_start_bounded_resolution "Starts the merge pinned by the canonical Feature action" {
    properties {
        "cascade.semanticId" "relationship.code-teams-owned-resolution-to-feature-start-bounded"
    }
}

dashboard_review_to_obligation = code_dashboard_review_ui -> code_dashboard_review_obligation "Renders the stored obligation on each open card" {
    properties {
        "cascade.semanticId" "relationship.dashboard-review-to-obligation"
    }
}

dashboard_detail_to_obligation = code_dashboard_review_detail -> code_dashboard_review_obligation "Reuses the same stage and evidence clock" {
    properties {
        "cascade.semanticId" "relationship.dashboard-detail-to-obligation"
    }
}

dashboard_board_to_review_detail = code_dashboard_board_refresh -> code_dashboard_review_detail "Draws Feature review details from the canonical response" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-to-review-detail"
    }
}

dashboard_review_to_operator_link = code_dashboard_review_ui -> code_dashboard_operator_card "Links current unanswered requests for the matching action" {
    properties {
        "cascade.semanticId" "relationship.dashboard-review-to-operator-link"
    }
}

dashboard_detail_to_operator_link = code_dashboard_review_detail -> code_dashboard_operator_card "Links the matching decision in the Feature room" {
    properties {
        "cascade.semanticId" "relationship.dashboard-detail-to-operator-link"
    }
}

rel_code_dashboard_attempt_timing = code_dashboard_board_refresh -> code_dashboard_attempt_timing "Projects Task durations" {
    properties {
        "cascade.semanticId" "relationship.rel-code-dashboard-attempt-timing"
    }
}

rel_code_dashboard_attempt_evidence_load = code_dashboard_attempt_timing -> code_dashboard_attempt_evidence_load "Loads exact bounded evidence only after operator inspection" {
    properties {
        "cascade.semanticId" "relationship.rel-code-dashboard-attempt-evidence-load"
    }
}

rel_code_dashboard_attempt_evidence_render = code_dashboard_attempt_evidence_load -> code_dashboard_attempt_evidence_render "Presents available and recovery states without changing durable authority" {
    properties {
        "cascade.semanticId" "relationship.rel-code-dashboard-attempt-evidence-render"
    }
}

rel_code_dashboard_attempt_evidence_http = code_dashboard_attempt_evidence_load -> code_http_attempt_evidence "Requests one exact Task and attempt identity" {
    properties {
        "cascade.semanticId" "relationship.rel-code-dashboard-attempt-evidence-http"
    }
}

rel_code_dashboard_cohort = code_dashboard_board_refresh -> code_dashboard_cohort "Summarizes the selected Feature's bounded attempt cohort" {
    properties {
        "cascade.semanticId" "relationship.rel-code-dashboard-cohort"
    }
}

rel_code_watchdog_feature_relocations = code_watchdog_stack_base -> code_watchdog_feature_relocations "Verifies relocation history when predecessor heads diverge" {
    properties {
        "cascade.semanticId" "relationship.rel-code-watchdog-feature-relocations"
    }
}

rel_code_watchdog_review_interval = code_watchdog_poll_reviews -> code_watchdog_review_interval "Computes the minimum interval between review sweeps" {
    properties {
        "cascade.semanticId" "relationship.rel-code-watchdog-review-interval"
    }
}

rel_code_watchdog_stack_base = code_watchdog_feature_retirement_dispatch -> code_watchdog_stack_base "Checks stack ancestry" {
    properties {
        "cascade.semanticId" "relationship.rel-code-watchdog-stack-base"
    }
}

rel_code_task_deliverable_history = code_task_validation -> code_task_deliverable_history "Checks for product changes" {
    properties {
        "cascade.semanticId" "relationship.rel-code-task-deliverable-history"
    }
}

rel_code_workspace_owner_lifecycle = code_workspace_preflight -> code_workspace_owner_lifecycle "Rechecks completed owner" {
    properties {
        "cascade.semanticId" "relationship.rel-code-workspace-owner-lifecycle"
    }
}

rel_code_workspace_branch_update = code_workspace_branch_update -> code_workspace_owner_lifecycle "Determines active work" {
    properties {
        "cascade.semanticId" "relationship.rel-code-workspace-branch-update"
    }
}

rel_code_workspace_epic_advance = code_workspace_branch_update -> code_workspace_epic_advance "Checks incoming trunk before staging" {
    properties {
        "cascade.semanticId" "relationship.rel-code-workspace-epic-advance"
    }
}

rel_code_workspace_live_epic = code_workspace_branch_update -> code_workspace_live_epic "Checks staged pointer" {
    properties {
        "cascade.semanticId" "relationship.rel-code-workspace-live-epic"
    }
}

rel_code_workspace_swe_session = code_workspace_invoke -> code_workspace_swe_session "Records SWE session bounds" {
    properties {
        "cascade.semanticId" "relationship.rel-code-workspace-swe-session"
    }
}

code_teams_branch_retry = element "retry_team_integration_branch_update" "Function" "Authenticates the owning team and original action, then retries the guarded integration update through the durable action ledger." {
    properties {
        "cascade.semanticId" "element.code.teams.branch-retry"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/team_branch_recovery.py"
        "cascade.sourceSymbol" "retry_team_integration_branch_update"
    }
}

code_teams_stacked_gap = element "persist_if_stacked_review_integration_gap" "Function" "Classifies an accepted review stranded on a completed predecessor and persists one Epic-owned decision action." {
    properties {
        "cascade.semanticId" "element.code.teams.stacked-gap"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/stacked_review_recovery.py"
        "cascade.sourceSymbol" "persist_if_stacked_review_integration_gap"
    }
}

rel_code_teams_branch_retry_workspace = code_teams_branch_retry -> code_workspace_branch_update "Retries the original guarded branch update" {
    properties {
        "cascade.semanticId" "relationship.code-teams-branch-retry-workspace"
    }
}

code_feature_publication_retirements_to_code_feature_validate_feature_publication = code_feature_publication_retirements -> code_feature_validate_feature_publication "Pins and rechecks the normalized publication range" {
    properties {
        "cascade.semanticId" "relationship.code-feature-publication-retirements-to-code-feature-validate-feature-publication"
    }
}

code_watchdog_feature_retirement_dispatch_to_code_feature_record_dispatch_attempt = code_watchdog_feature_retirement_dispatch -> code_feature_record_dispatch_attempt "Records admission under the lifecycle lock" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-feature-retirement-dispatch-to-code-feature-record-dispatch-attempt"
    }
}

code_boss_evidence_to_code_workspace_same_delivery_commit = code_boss_evidence -> code_workspace_same_delivery_commit "Checks rewritten Git delivery against saved validation" {
    properties {
        "cascade.semanticId" "relationship.code-boss-evidence-to-code-workspace-same-delivery-commit"
    }
}

code_teams_first_ready = element "prepare_stack" "Function" "Append a ready Feature to the published Epic stack. Hand conflicts to the Lead before opening its PR." {
    properties {
        "cascade.semanticId" "element.code.teams.first-ready"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/feature/publication_stack.py"
        "cascade.sourceSymbol" "prepare_stack"
    }
}

code_teams_dispatch = element "plan_feature_dispatch" "Function" "Prefers a covering branch. Otherwise pins the Epic and published commits of parallel reviews for the dependent Feature." {
    properties {
        "cascade.semanticId" "element.code.teams.dispatch"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/stacked_dispatch.py"
        "cascade.sourceSymbol" "plan_feature_dispatch"
    }
}

code_teams_combine_stack = element "_combine_stack_heads" "Function" "Combines pinned commits in a detached worktree for the dependent checkout. Conflicts leave the Feature queued with the affected paths." {
    properties {
        "cascade.semanticId" "element.code.teams.combine-stack"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/stacked_dispatch.py"
        "cascade.sourceSymbol" "_combine_stack_heads"
    }
}

code_teams_review_target = element "review_target_branch" "Function" "Selects the published original review target or refreshes an unpublished dependent selection after forge and ancestry proof." {
    properties {
        "cascade.semanticId" "element.code.teams.review-target"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/stacked_dispatch.py"
        "cascade.sourceSymbol" "review_target_branch"
    }
}

code_teams_native_retarget = element "reconcile_stacked_native_retargeting" "Function" "Reobserves the original review target and updates the durable dispatch selection only for an accountable Epic route." {
    properties {
        "cascade.semanticId" "element.code.teams.native-retarget"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/stacked_dispatch.py"
        "cascade.sourceSymbol" "reconcile_stacked_native_retargeting"
    }
}

code_boss_sweep_to_native_retarget = code_boss_completion_sweep -> code_teams_native_retarget "Rechecks native stack target changes on completion replay" {
    properties {
        "cascade.semanticId" "relationship.code-boss-sweep-to-native-retarget"
    }
}

code_workspace_branch_to_review_target = code_workspace_branch_update -> code_teams_review_target "Refreshes the selected target before a dependent branch update" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-branch-to-review-target"
    }
}

code_boss_reconcile_to_merged_route = code_boss_reconcile -> code_boss_merged_route "Compares current forge route with the original review identity" {
    properties {
        "cascade.semanticId" "relationship.code-boss-reconcile-to-merged-route"
    }
}

code_boss_stacked_to_registry = code_boss_stacked_acceptance -> code_workspace_registry "Reads the registered Epic checkout for target ancestry proof" {
    properties {
        "cascade.semanticId" "relationship.code-boss-stacked-to-registry"
    }
}

code_workspace_stack = element "reconcile_managed_stack" "Function" "Fence lifecycle-only predecessor advances against checkout ownership, dependencies and review identity." {
    properties {
        "cascade.semanticId" "element.code.workspace.stack"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "reconcile_managed_stack"
    }
}

code_workspace_branch_update_to_code_workspace_stack = code_workspace_branch_update -> code_workspace_stack "Routes selected Feature updates" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-branch-update-to-code-workspace-stack"
    }
}

code_workspace_stack_to_code_workspace_lifecycle_merge = code_workspace_stack -> code_workspace_lifecycle_merge "Rechecks authority on the proven tree" {
    properties {
        "cascade.semanticId" "relationship.code-workspace-stack-to-code-workspace-lifecycle-merge"
    }
}

code_teams_first_ready_target = code_teams_first_ready -> code_teams_review_target "Selects the published tip independently of dispatch order" {
    properties {
        "cascade.semanticId" "relationship.code-teams-first-ready-target"
    }
}

code_teams_dispatch_to_combine_stack = code_teams_dispatch -> code_teams_combine_stack "Supplies pinned commits for parallel reviews" {
    properties {
        "cascade.semanticId" "relationship.code-teams-dispatch-to-combine-stack"
    }
}

code_teams_dispatch_to_code_teams_feature = code_teams_dispatch -> code_teams_feature "Selects the base for Feature activation" {
    properties {
        "cascade.semanticId" "relationship.code-teams-dispatch-to-code-teams-feature"
    }
}

code_task_stack_evidence_link = code_feature_stack_evidence -> code_task_stack_evidence "Require exact completed queue pairs under one lifecycle lock without rearming delivery." {
    properties {
        "cascade.semanticId" "relationship.code-task-stack-observation"
    }
}

code_feature_stack_evidence_link = code_feature_publication_retirements -> code_feature_stack_evidence "Verify the unchanged accepted prefix and each new Task against its integrated merge." {
    properties {
        "cascade.semanticId" "relationship.code-feature-stack-observation"
    }
}

code_feature_validate_stack_receipts = code_feature_validate_feature_publication -> code_feature_stack_evidence "Recheck every completed Task even for a partial checkpoint or published range." {
    properties {
        "cascade.semanticId" "relationship.code-feature-validate-stack-receipts"
    }
}

code_watchdog_stack_evidence_link = code_watchdog_team_delivery -> code_watchdog_team_observe "Reobserve the registered clean checkout and pause interrupted publication on head drift." {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-stack-observation"
    }
}

code_workspace_stack_objects = element "stack_objects_current" "Function" "Verify exact Git commits and remote ancestry without restoring deleted branches." {
    properties {
        "cascade.semanticId" "element.code.workspace.stack-objects"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/branch_synchronization.py"
        "cascade.sourceSymbol" "stack_objects_current"
    }
}

code_teams_target_to_refresh = code_teams_review_target -> code_teams_unpublished_target "Refresh unpublished dependent route" {
    properties {
        "cascade.semanticId" "relationship.code-teams-target-to-refresh"
    }
}

code_teams_refresh_to_objects = code_teams_unpublished_target -> code_workspace_stack_objects "Check pinned source and observed Epic" {
    properties {
        "cascade.semanticId" "relationship.code-teams-refresh-to-objects"
    }
}

code_boss_stack_to_objects = code_boss_stacked_acceptance -> code_workspace_stack_objects "Verify original merge against the observed predecessor" {
    properties {
        "cascade.semanticId" "relationship.code-boss-stack-to-objects"
    }
}

dashboard_board_gate_to_dashboard_lock_budget = code_dashboard_board_gate -> code_dashboard_lock_budget "Bounds nested acquisitions after the initial writer probe" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-gate-to-dashboard-lock-budget"
    }
}

dashboard_board_response_to_dashboard_payload = code_dashboard_board_response -> code_dashboard_payload "Builds the response and retries one missing path with fresh snapshots" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-response-to-dashboard-payload"
    }
}

dashboard_board_columns_to_dashboard_active_scope = code_dashboard_board_columns -> code_dashboard_active_scope "Projects current approval for the active row" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-columns-to-dashboard-active-scope"
    }
}



dashboard_active_scope_to_feature_receipt_read = code_dashboard_active_scope -> code_feature_receipt_read "Reads the original approval for both plan and board" {
    properties {
        "cascade.semanticId" "relationship.dashboard-active-scope-to-feature-receipt-read"
    }
}

dashboard_envelope_to_workspace_review_store = code_dashboard_envelope -> code_workspace_review_store "Resolves the current tuple using a request-local store" {
    properties {
        "cascade.semanticId" "relationship.dashboard-envelope-to-workspace-review-store"
    }
}


dashboard_board_load_failure_to_dashboard_board_poll = code_dashboard_board_load_failure -> code_dashboard_board_poll "Schedules a valid Retry-After on the existing visible-tab timer" {
    properties {
        "cascade.semanticId" "relationship.dashboard-board-load-failure-to-dashboard-board-poll"
    }
}

board_physical_scan_to_board_evidence = code_board_physical_scan -> code_board_evidence "Classifies regular Markdown before card parsing" {
    properties {
        "cascade.semanticId" "relationship.board-physical-scan-to-board-evidence"
    }
}

watchdog_unpublished_target_to_board_evidence = code_teams_unpublished_target -> code_board_evidence "Excludes matching planning evidence from the pinned card count" {
    properties {
        "cascade.semanticId" "relationship.watchdog-unpublished-target-to-board-evidence"
    }
}

workspace_publish_to_workspace_authoring_owner = code_workspace_publish -> code_workspace_authoring_owner "Checks amendment ownership before hold or render" {
    properties {
        "cascade.semanticId" "relationship.workspace-publish-to-workspace-authoring-owner"
    }
}

workspace_review_store_to_workspace_review_lookup = code_workspace_review_store -> code_workspace_review_lookup "Validates current runtime identity for each display lookup" {
    properties {
        "cascade.semanticId" "relationship.workspace-review-store-to-workspace-review-lookup"
    }
}

workspace_resume_to_workspace_inflight_turn = code_workspace_resume -> code_workspace_inflight_turn "Checks pending checkpoint nodes before skipping an empty queue" {
    properties {
        "cascade.semanticId" "relationship.workspace-resume-to-workspace-inflight-turn"
    }
}

workspace_checkout_history_to_workspace_checkout_refusal = code_workspace_checkout_history -> code_workspace_checkout_refusal "Raises a typed refusal for invalid checkout history" {
    properties {
        "cascade.semanticId" "relationship.workspace-checkout-history-to-workspace-checkout-refusal"
    }
}

watchdog_dispatch_task_to_workspace_checkout_refusal = code_watchdog_dispatch_task -> code_workspace_checkout_refusal "Catches this specific refusal and retains the defect in backlog" {
    properties {
        "cascade.semanticId" "relationship.watchdog-dispatch-task-to-workspace-checkout-refusal"
    }
}

epic_graph_to_epic_architect_receipt = code_epic_graph -> code_epic_architect_receipt "Runs the Architect node in the planning graph" {
    properties {
        "cascade.semanticId" "relationship.epic-graph-to-epic-architect-receipt"
    }
}

epic_architect_receipt_to_epic_state = code_epic_architect_receipt -> code_epic_state "Saves the handoff hint without granting Manager sign-off" {
    properties {
        "cascade.semanticId" "relationship.epic-architect-receipt-to-epic-state"
    }
}

boss_review_to_boss_stacked_target = code_boss_review -> code_boss_stacked_target "Checks the advertised target without pushing the predecessor" {
    properties {
        "cascade.semanticId" "relationship.boss-review-to-boss-stacked-target"
    }
}

boss_stacked_target_to_boss_completion_delta = code_boss_stacked_target -> code_boss_completion_delta "Checks only shared lifecycle changes beyond the published target" {
    properties {
        "cascade.semanticId" "relationship.boss-stacked-target-to-boss-completion-delta"
    }
}

watchdog_authority_to_feature_original_tip = code_watchdog_authority -> code_feature_original_tip "Checks the original introduction time against the existing dispatch event" {
    properties {
        "cascade.semanticId" "relationship.watchdog-authority-to-feature-original-tip"
    }
}

feature_publication_retirements_to_feature_original_tip = code_feature_publication_retirements -> code_feature_original_tip "Provides original and normalized refs in the same transaction as the branch move" {
    properties {
        "cascade.semanticId" "relationship.feature-publication-retirements-to-feature-original-tip"
    }
}

epic_mint_feature_to_epic_mint_plan = code_epic_mint_feature -> code_epic_mint_plan "Delegates creation after readiness checks" {
    properties {
        "cascade.semanticId" "relationship.epic-mint-feature-to-epic-mint-plan"
    }
}

epic_mint_plan_to_epic_feature_body = code_epic_mint_plan -> code_epic_feature_body "Builds the Feature body" {
    properties {
        "cascade.semanticId" "relationship.epic-mint-plan-to-epic-feature-body"
    }
}

feature_revision_to_feature_scope_body = code_feature_revision -> code_feature_scope_body "Selects signed content for ordinary scope approval only" {
    properties {
        "cascade.semanticId" "relationship.feature-revision-to-feature-scope-body"
    }
}

code_watchdog_poll_reviews_to_watchdog_due_reviews = code_watchdog_poll_reviews -> code_watchdog_due_reviews "Selects affected reviews before forge reads" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-poll-reviews-to-watchdog-due-reviews"
    }
}

code_dashboard_review_ui_to_http_review_resume = code_dashboard_review_ui -> code_http_review_resume "Submits the displayed repair identity" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-review-ui-to-http-review-resume"
    }
}

code_http_review_resume_to_feature_resume_repair = code_http_review_resume -> code_feature_resume_repair "Requests one continuation" {
    properties {
        "cascade.semanticId" "relationship.code-http-review-resume-to-feature-resume-repair"
    }
}

code_feature_resume_repair_to_task_budget_extend = code_feature_resume_repair -> code_task_budget_extend "Adds a bounded allowance to the existing incident" {
    properties {
        "cascade.semanticId" "relationship.code-feature-resume-repair-to-task-budget-extend"
    }
}

code_watchdog_actionable_review_to_feature_refresh_repair_target = code_watchdog_actionable_review -> code_feature_refresh_repair_target "Carries an admitted failed job to the current target" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-actionable-review-to-feature-refresh-repair-target"
    }
}

code_watchdog_recheck_to_wake = code_watchdog_review_health -> code_watchdog_wake_selected_review "Forward merged Epic observations from Recheck or polling and selected Feature rechecks" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-recheck-to-wake"
    }
}

code_boss_sweep_to_dependent = code_boss_completion_sweep -> code_approval_reconcile "Rechecks approved dependents after verified Feature delivery" {
    properties {
        "cascade.semanticId" "relationship.code-boss-sweep-to-dependent"
    }
}

code_watchdog_wake_to_completion = code_watchdog_wake_selected_review -> code_boss_completion_sweep "Replays the selected receipt and affected follow-up through Boss" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-wake-to-completion"
    }
}

code_watchdog_poll_to_completion = code_watchdog_poll_reviews -> code_boss_completion_sweep "Reconciles due reviews through the completion sweep" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-poll-to-completion"
    }
}

code_boss_sweep_to_finish_epic = code_boss_completion_sweep -> code_boss_close_result "Tries due Epics automatically and recovers missing events" {
    properties {
        "cascade.semanticId" "relationship.code-boss-sweep-to-finish-epic"
    }
}

code_boss_request_to_finish_epic = code_boss_epic -> code_boss_close_result "Requests the same closeout path" {
    properties {
        "cascade.semanticId" "relationship.code-boss-request-to-finish-epic"
    }
}

code_boss_finish_to_retirement = code_boss_merged_epic -> code_boss_finish_retirement "Attempt maintenance after notification" {
    properties {
        "cascade.semanticId" "relationship.code-boss-finish-to-retirement"
    }
}

code_boss_retirement_to_emit = code_boss_merged_epic -> code_boss_emit_epic "Emit once, recovering interrupted delivery on replay" {
    properties {
        "cascade.semanticId" "relationship.code-boss-retirement-to-emit"
    }
}

boss_merge_task_handoff = code_boss_merge -> code_boss_task_handoff "Deliver the recorded Task merge" {
    properties {
        "cascade.semanticId" "relationship.boss-merge-task-handoff"
    }
}

boss_retry_task_handoff = code_boss_retry -> code_boss_task_handoff "Replay missed delivery from a completed action" {
    properties {
        "cascade.semanticId" "relationship.boss-retry-task-handoff"
    }
}

workspace_invoke_to_handoffs = code_workspace_invoke -> code_workspace_handoffs "Queue release after a Lead integration turn" {
    properties {
        "cascade.semanticId" "relationship.workspace-invoke-to-handoffs"
    }
}

watchdog_tick_to_review_poll = code_watchdog_tick -> code_watchdog_poll_reviews "Run periodic maintenance after dispatch and Task delivery" {
    properties {
        "cascade.semanticId" "relationship.watchdog-tick-to-review-poll"
    }
}

watchdog_poll_local_features = code_watchdog_poll_reviews -> code_watchdog_local_features "Include unpublished Features even between remote polls" {
    properties {
        "cascade.semanticId" "relationship.watchdog-poll-local-features"
    }
}

workspace_handoffs_to_dispatch = code_workspace_handoffs -> code_boss_dispatch_children "Dispatch newly eligible Tasks in the reviewed Feature" {
    properties {
        "cascade.semanticId" "relationship.workspace-handoffs-to-dispatch"
    }
}

workspace_handoffs_to_completion = code_workspace_handoffs -> code_boss_completion_sweep "Revisit only the released unpublished Feature" {
    properties {
        "cascade.semanticId" "relationship.workspace-handoffs-to-completion"
    }
}

boss_drain_children = code_boss_order -> code_boss_dispatch_children "Drain a Feature on request" {
    properties {
        "cascade.semanticId" "relationship.boss-drain-children"
    }
}

boss_children_to_view = code_boss_dispatch_children -> code_boss_candidate_view "Select eligible children using the merged board" {
    properties {
        "cascade.semanticId" "relationship.boss-children-to-view"
    }
}

boss_children_to_dispatch = code_boss_dispatch_children -> code_watchdog_dispatch "Check the expected parent and remaining slots" {
    properties {
        "cascade.semanticId" "relationship.boss-children-to-dispatch"
    }
}

boss_candidates_to_dependencies = code_boss_candidate_view -> code_watchdog_dependencies_met "Use shared dependency eligibility" {
    properties {
        "cascade.semanticId" "relationship.boss-candidates-to-dependencies"
    }
}

watchdog_epic_activation_to_dependencies = code_watchdog_activate_epic -> code_watchdog_dependencies_met "Check declared Epic dependencies" {
    properties {
        "cascade.semanticId" "relationship.watchdog-epic-activation-to-dependencies"
    }
}

watchdog_dependencies_to_review = code_watchdog_dependencies_met -> code_watchdog_dependency_delivery_gate "Verify delivery for Feature prerequisites" {
    properties {
        "cascade.semanticId" "relationship.watchdog-dependencies-to-review"
    }
}

approval_dependencies_epic_delivery = code_approval_dependencies -> code_approval_epic_delivery "Resolve Epic dependencies against the registered review" {
    properties {
        "cascade.semanticId" "relationship.approval-dependencies-epic-delivery"
    }
}

dashboard_epic_delivery = code_dashboard_board_columns -> code_approval_epic_delivery "Use the same Epic delivery decision" {
    properties {
        "cascade.semanticId" "relationship.dashboard-epic-delivery"
    }
}

code_boss_retirement_to_sync = code_boss_finish_retirement -> code_workspace_operator_sync "Attempts safe local sync after EpicCompleted" {
    properties {
        "cascade.semanticId" "relationship.code-boss-retirement-to-sync"
    }
}

code_boss_retirement_to_cleanup = code_boss_finish_retirement -> code_workspace_retire "Requests cleanup after safe local sync" {
    properties {
        "cascade.semanticId" "relationship.code-boss-retirement-to-cleanup"
    }
}

boss_delivered_to_branch_cleanup = code_boss_close_result -> code_boss_closed_cleanup "After successful closure, including a merge observed outside the War Room" {
    properties {
        "cascade.semanticId" "relationship.boss-delivered-to-branch-cleanup"
    }
}

boss_sweep_to_branch_cleanup = code_boss_completion_sweep -> code_boss_closed_cleanup "Retry maintenance for already delivered Epics without replaying events" {
    properties {
        "cascade.semanticId" "relationship.boss-sweep-to-branch-cleanup"
    }
}

boss_cleanup_to_epic_branches = code_boss_closed_cleanup -> code_workspace_epic_branches "Release local branch names after delivery" {
    properties {
        "cascade.semanticId" "relationship.boss-cleanup-to-epic-branches"
    }
}

workspace_epic_branches_to_registry = code_workspace_epic_branches -> code_workspace_cleanup_registry "Protect registered checkouts" {
    properties {
        "cascade.semanticId" "relationship.workspace-epic-branches-to-registry"
    }
}

boss_close_result_to_delivery = code_boss_close_result -> code_boss_finish_epic "Complete the registered review or local promotion" {
    properties {
        "cascade.semanticId" "relationship.boss-close-result-to-delivery"
    }
}

workspace_epic_branches_to_lease = code_workspace_epic_branches -> code_task_leases "Keep a checkout with a live Task lease" {
    properties {
        "cascade.semanticId" "relationship.workspace-epic-branches-to-lease"
    }
}

workspace_epic_branches_to_task = code_workspace_epic_branches -> code_task_retire_checkout "Retry clean Task checkout removal after publication rewrites" {
    properties {
        "cascade.semanticId" "relationship.workspace-epic-branches-to-task"
    }
}

task_teardown_to_checkout = code_task_wiring -> code_task_retire_checkout "Register normal Task checkout teardown" {
    properties {
        "cascade.semanticId" "relationship.task-teardown-to-checkout"
    }
}

code_dashboard_plan_comments = element "Plan comment threads" "Function" "Loads revision-anchored threads and handles replies and resolution." {
    properties {
        "cascade.semanticId" "element.code.dashboard-plan-comments"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/static/plan_viewer.js"
        "cascade.sourceSymbol" "initPlanComments"
    }
}

code_review_git_pair = element "Committed document pair" "Function" "Resolves the registered planning owner and committed revision pair before document access." {
    properties {
        "cascade.semanticId" "element.code.review-git-pair"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "comparison_context"
    }
}

code_review_selected_text = element "Selected Markdown line comparison" "Function" "Computes line changes for a document with supplied before and after content." {
    properties {
        "cascade.semanticId" "element.code.review-selected-text"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "compare_document"
    }
}

code_comparison_semantic_inventory = element "Semantic view classification" "Function" "Classifies complete verified semantic indexes, including shared target changes across all containing views; equal pinned inputs permit verified reuse." {
    properties {
        "cascade.semanticId" "element.code.comparison-semantic-inventory"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_diff.py"
        "cascade.sourceSymbol" "compute_c4_semantic_diff"
    }
}

plan_bootstrap_threads = code_dashboard_plan_bootstrap -> code_dashboard_plan_comments "Mounts revision-anchored comments independently after content is visible" {
    properties {
        "cascade.semanticId" "relationship.plan-bootstrap-threads"
    }
}

plan_readiness_scope = code_dashboard_router -> code_dashboard_active_scope "Dispatches the independent readiness projection" {
    properties {
        "cascade.semanticId" "relationship.plan-readiness-scope"
    }
}

plan_review_evidence = code_dashboard_router -> code_dashboard_envelope "Resolves review evidence for the displayed revision" {
    properties {
        "cascade.semanticId" "relationship.plan-review-evidence"
    }
}

review_documents_pair = code_review_documents -> code_review_git_pair "Resolves legacy document revisions" {
    properties {
        "cascade.semanticId" "relationship.review-documents-pair"
    }
}


review_preview_view_inventory = code_review_preview -> code_comparison_semantic_inventory "Classifies the authorized pair for browsing" {
    properties {
        "cascade.semanticId" "relationship.review-preview-view-inventory"
    }
}

code_http_plan_resource = element "WarRoomRequestHandler._handle_plan_resource" "Method" "Dispatches content and fences secondary reads by document revision." {
    properties {
        "cascade.semanticId" "element.code.code-http-plan-resource"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._handle_plan_resource"
    }
}

code_dashboard_content = element "plan_content_to_dict" "Function" "Returns Markdown and navigation without review enrichment." {
    properties {
        "cascade.semanticId" "element.code.code-dashboard-content"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/serialize.py"
        "cascade.sourceSymbol" "plan_content_to_dict"
    }
}

code_dashboard_plan_state = element "WarRoomRequestHandler._review_state" "Method" "Shares canonical readiness, delivery and paired evidence with legacy reads." {
    properties {
        "cascade.semanticId" "element.code.code-dashboard-plan-state"
        "cascade.parent" "element.component.dashboard"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._review_state"
    }
}

code_review_brief = element "brief_comparison" "Function" "Reads the committed work pair without design discovery." {
    properties {
        "cascade.semanticId" "element.code.code-review-brief"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "brief_comparison"
    }
}

code_review_plan_sides = element "_committed_brief" "Function" "Loads committed plans and strips frontmatter." {
    properties {
        "cascade.semanticId" "element.code.code-review-plan-sides"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "_committed_brief"
    }
}

code_http_handler_to_code_http_plan_resource = code_http_handler -> code_http_plan_resource "Routes independent plan reads" {
    properties {
        "cascade.semanticId" "relationship.code-http-handler-to-code-http-plan-resource"
    }
}

code_http_plan_resource_to_code_dashboard_content = code_http_plan_resource -> code_dashboard_content "Returns lightweight content" {
    properties {
        "cascade.semanticId" "relationship.code-http-plan-resource-to-code-dashboard-content"
    }
}

code_http_plan_resource_to_code_dashboard_plan_state = code_http_plan_resource -> code_dashboard_plan_state "Requests review evidence" {
    properties {
        "cascade.semanticId" "relationship.code-http-plan-resource-to-code-dashboard-plan-state"
    }
}

code_http_plan_resource_to_code_review_brief = code_http_plan_resource -> code_review_brief "Requests original brief" {
    properties {
        "cascade.semanticId" "relationship.code-http-plan-resource-to-code-review-brief"
    }
}

code_dashboard_document_read_to_code_dashboard_plan_state = code_dashboard_document_read -> code_dashboard_plan_state "Reuses review projection" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-document-read-to-code-dashboard-plan-state"
    }
}

code_dashboard_plan_state_to_code_dashboard_document_serialize = code_dashboard_plan_state -> code_dashboard_document_serialize "Projects shared metadata" {
    properties {
        "cascade.semanticId" "relationship.code-dashboard-plan-state-to-code-dashboard-document-serialize"
    }
}

code_review_brief_to_code_review_git_pair = code_review_brief -> code_review_git_pair "Checks registered ownership and ancestry" {
    properties {
        "cascade.semanticId" "relationship.code-review-brief-to-code-review-git-pair"
    }
}

code_review_brief_to_code_review_plan_sides = code_review_brief -> code_review_plan_sides "Reads the committed work document" {
    properties {
        "cascade.semanticId" "relationship.code-review-brief-to-code-review-plan-sides"
    }
}

code_review_documents_to_code_review_plan_sides = code_review_documents -> code_review_plan_sides "Reads the committed work document" {
    properties {
        "cascade.semanticId" "relationship.code-review-documents-to-code-review-plan-sides"
    }
}

code_review_plan_sides_to_code_review_selected_text = code_review_plan_sides -> code_review_selected_text "Compares Markdown bodies" {
    properties {
        "cascade.semanticId" "relationship.code-review-plan-sides-to-code-review-selected-text"
    }
}

plan_bootstrap_to_resources = code_dashboard_plan_bootstrap -> code_dashboard_plan_resources "Starts independent resources after mounting the plan" {
    properties {
        "cascade.semanticId" "relationship.plan-bootstrap-to-resources"
    }
}

plan_resources_to_read = code_dashboard_plan_resources -> code_dashboard_plan_read "Checks canonical evidence before mounting approval" {
    properties {
        "cascade.semanticId" "relationship.plan-resources-to-read"
    }
}

plan_resources_to_brief = code_dashboard_plan_resources -> code_dashboard_plan_brief "Binds brief reveal and retires the comparison on Design refresh" {
    properties {
        "cascade.semanticId" "relationship.plan-resources-to-brief"
    }
}

plan_brief_to_read = code_dashboard_plan_brief -> code_dashboard_plan_read "Requests the committed pair on reveal" {
    properties {
        "cascade.semanticId" "relationship.plan-brief-to-read"
    }
}

plan_resources_to_tabs = code_dashboard_plan_resources -> code_dashboard_plan_tabs "Shares comparison pin and explicit reset with Design" {
    properties {
        "cascade.semanticId" "relationship.plan-resources-to-tabs"
    }
}

plan_read_to_router = code_dashboard_plan_read -> code_dashboard_router "Requests revision-bound plan resources" {
    properties {
        "cascade.semanticId" "relationship.plan-read-to-router"
    }
}

plan_tabs_to_router = code_dashboard_plan_tabs -> code_dashboard_router "Loads published metadata on Design or C4 selection and task preview on C4 selection" {
    properties {
        "cascade.semanticId" "relationship.plan-tabs-to-router"
    }
}

code_preview_fingerprint = element "Pinned preview input fingerprint" "Function" "Matches committed mapping, entry, closure and renderer inputs across authorized revision pins" {
    properties {
        "cascade.semanticId" "element.code.preview-fingerprint"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/architecture_snapshots.py"
        "cascade.sourceSymbol" "preview_fingerprint"
    }
}

review_preview_fingerprint = code_workspace_store -> code_preview_fingerprint "Matches committed mapping, entry, closure and renderer inputs across authorized revision pins" {
    properties {
        "cascade.semanticId" "relationship.preview-fingerprint"
    }
}

code_selected_svg = element "Selected overlay binding" "Function" "Binds only the selected validated SVG to semantic targets" {
    properties {
        "cascade.semanticId" "element.code.selected-svg"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/c4_comparison.py"
        "cascade.sourceSymbol" "comparison_svg"
    }
}

review_selected_svg = code_review_union -> code_selected_svg "Binds only the selected validated SVG to semantic targets" {
    properties {
        "cascade.semanticId" "relationship.selected-svg"
    }
}

code_preview_dispatch = element "WarRoomRequestHandler._handle_plan_preview" "Method" "Validates the preview resource, pinned pair and view selector" {
    properties {
        "cascade.semanticId" "element.code.code-preview-dispatch"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._handle_plan_preview"
    }
}

rel_code_preview_dispatch = code_http_handler -> code_preview_dispatch "Validates the preview resource, pinned pair and view selector" {
    properties {
        "cascade.semanticId" "relationship.code-preview-dispatch"
    }
}

code_preview_projection = element "_snapshot_projection" "Function" "Projects scoped inventory parents or selected drill memberships at a pinned revision" {
    properties {
        "cascade.semanticId" "element.code.code-preview-projection"
        "cascade.parent" "element.component.architecture-browser"
        "cascade.sourcePath" "cascade/war_room/architecture_routes.py"
        "cascade.sourceSymbol" "_snapshot_projection"
    }
}

rel_code_preview_projection = code_browse_projection -> code_preview_projection "Projects scoped inventory parents or selected drill memberships at a pinned revision" {
    properties {
        "cascade.semanticId" "relationship.code-preview-projection"
    }
}

review_documents_lines = code_review_documents -> code_review_selected_text "Compares legacy document bodies" {
    properties {
        "cascade.semanticId" "relationship.review-documents-lines"
    }
}

code_http_design = element "WarRoomRequestHandler._handle_design_resource" "Method" "Dispatches revision-fenced design requests within the board snapshot." {
    properties {
        "cascade.semanticId" "element.code.code-http-design"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler._handle_design_resource"
    }
}

code_review_inventory = element "design_inventory" "Function" "Returns metadata for authorized committed documents." {
    properties {
        "cascade.semanticId" "element.code.code-review-inventory"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "design_inventory"
    }
}

code_review_authority = element "_authorized_inventory" "Function" "Validates owner, mapping and retained ancestry and rebuilds membership from Git tree modes and objects." {
    properties {
        "cascade.semanticId" "element.code.code-review-authority"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "_authorized_inventory"
    }
}

code_review_selection = element "design_comparison" "Function" "Checks entry membership and scopes read failures to one file." {
    properties {
        "cascade.semanticId" "element.code.code-review-selection"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "design_comparison"
    }
}

code_review_cache = element "_selected_text" "Function" "Caches a bounded patch or source bodies by format, revision pair and object descriptors." {
    properties {
        "cascade.semanticId" "element.code.code-review-cache"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "_selected_text"
    }
}

code_review_lines = element "_git_diff" "Function" "Uses bounded Git diff to compute unified design hunks or compatibility line ranges." {
    properties {
        "cascade.semanticId" "element.code.code-review-lines"
        "cascade.parent" "element.component.diagram-review"
        "cascade.sourcePath" "cascade/war_room/plan_comparison.py"
        "cascade.sourceSymbol" "_git_diff"
    }
}

code_http_plan_resource_to_code_http_design = code_http_plan_resource -> code_http_design "Dispatches validated design parameters" {
    properties {
        "cascade.semanticId" "relationship.code-http-plan-resource-to-code-http-design"
    }
}

code_http_design_to_code_review_inventory = code_http_design -> code_review_inventory "Requests path metadata" {
    properties {
        "cascade.semanticId" "relationship.code-http-design-to-code-review-inventory"
    }
}

code_http_design_to_code_review_selection = code_http_design -> code_review_selection "Requests one document" {
    properties {
        "cascade.semanticId" "relationship.code-http-design-to-code-review-selection"
    }
}

code_review_inventory_to_code_review_authority = code_review_inventory -> code_review_authority "Builds authorized tree" {
    properties {
        "cascade.semanticId" "relationship.code-review-inventory-to-code-review-authority"
    }
}

code_review_selection_to_code_review_authority = code_review_selection -> code_review_authority "Rechecks pinned membership" {
    properties {
        "cascade.semanticId" "relationship.code-review-selection-to-code-review-authority"
    }
}

code_review_authority_to_code_review_git_pair = code_review_authority -> code_review_git_pair "Resolves registered ancestry" {
    properties {
        "cascade.semanticId" "relationship.code-review-authority-to-code-review-git-pair"
    }
}

code_review_selection_to_code_review_cache = code_review_selection -> code_review_cache "Loads authorized regular sides" {
    properties {
        "cascade.semanticId" "relationship.code-review-selection-to-code-review-cache"
    }
}

code_review_cache_to_code_review_lines = code_review_cache -> code_review_lines "Compares selected source lines" {
    properties {
        "cascade.semanticId" "relationship.code-review-cache-to-code-review-lines"
    }
}

tabs_design = code_dashboard_plan_tabs -> code_dashboard_design "Shows the independent Design panel" {
    properties {
        "cascade.semanticId" "relationship.tabs-design"
    }
}

design_read = code_dashboard_design -> code_dashboard_plan_read "Reads metadata and reauthorizes each pinned selection" {
    properties {
        "cascade.semanticId" "relationship.design-read"
    }
}

design_render = code_dashboard_design -> code_review_design "Installs the current inventory and selection handlers" {
    properties {
        "cascade.semanticId" "relationship.design-render"
    }
}

design_columns = code_review_design -> code_review_document_body "Renders only a matching selected response" {
    properties {
        "cascade.semanticId" "relationship.design-columns"
    }
}

code_http_handle_post_review_merge_to_code_watchdog_request_review_merge = code_http_handle_post_review_merge -> code_watchdog_request_review_merge "Request inspected generation" {
    properties {
        "cascade.semanticId" "relationship.code-http-handle-post-review-merge-to-code-watchdog-request-review-merge"
    }
}

code_watchdog_request_review_merge_to_code_watchdog_persist_merge_attempt = code_watchdog_request_review_merge -> code_watchdog_persist_merge_attempt "Claim before I/O and persist receipt" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-request-review-merge-to-code-watchdog-persist-merge-attempt"
    }
}

code_watchdog_request_review_merge_to_code_watchdog_conditional_merge_adapter = code_watchdog_request_review_merge -> code_watchdog_conditional_merge_adapter "Resolve destination protection" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-request-review-merge-to-code-watchdog-conditional-merge-adapter"
    }
}

code_watchdog_request_review_merge_to_code_watchdog_submit_guarded_merge = code_watchdog_request_review_merge -> code_watchdog_submit_guarded_merge "Submit once or observe" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-request-review-merge-to-code-watchdog-submit-guarded-merge"
    }
}

code_watchdog_request_review_merge_to_code_watchdog_review_snapshot = code_watchdog_request_review_merge -> code_watchdog_review_snapshot "Compare current review facts" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-request-review-merge-to-code-watchdog-review-snapshot"
    }
}

code_watchdog_merge_to_epic_completion = code_watchdog_request_review_merge -> code_watchdog_wake_selected_review "Deliver the confirmed guarded Epic merge" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-merge-to-epic-completion"
    }
}

code_boss_epic_state_lookup = code_boss_epic_refresh -> code_watchdog_review_snapshot "Read only the published review state and route when needed" {
    properties {
        "cascade.semanticId" "relationship.code-boss-epic-state-lookup"
    }
}

code_delivery_recheck_to_code_http_review_recheck = code_delivery_recheck -> code_http_review_recheck "Requests observation through loopback HTTP" {
    properties {
        "cascade.semanticId" "relationship.code-delivery-recheck-to-code-http-review-recheck"
    }
}

code_delivery_feature_recovery_to_code_http_review_recheck = code_delivery_feature_recovery -> code_http_review_recheck "Requests observation through loopback HTTP" {
    properties {
        "cascade.semanticId" "relationship.code-delivery-feature-recovery-to-code-http-review-recheck"
    }
}

code_http_operator = element "WarRoomRequestHandler.local_operator" "Method" "Attributes explicit actions to the loopback operator." {
    properties {
        "cascade.semanticId" "element.code.http.operator"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/server.py"
        "cascade.sourceSymbol" "WarRoomRequestHandler.local_operator"
    }
}

code_http_bootstrap = element "handle_bootstrap_review" "Function" "Checks scope and revision under the dependency lock before authorizing feasibility." {
    properties {
        "cascade.semanticId" "element.code.http.bootstrap"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/dependency_routes.py"
        "cascade.sourceSymbol" "handle_bootstrap_review"
    }
}

code_http_audit = element "handle_post_health_audit" "Function" "Admits an empty local audit request through the configured callback without granting repair." {
    properties {
        "cascade.semanticId" "element.code.http.audit"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/health_routes.py"
        "cascade.sourceSymbol" "handle_post_health_audit"
    }
}

code_http_attention = element "handle_mark_seen" "Function" "Records explicit acknowledgement for a current Feature." {
    properties {
        "cascade.semanticId" "element.code.http.attention"
        "cascade.parent" "element.component.war-room-http"
        "cascade.sourcePath" "cascade/war_room/feature_attention_routes.py"
        "cascade.sourceSymbol" "handle_mark_seen"
    }
}

http_post_dispatch_to_bootstrap = code_http_post_dispatch -> code_http_bootstrap "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-bootstrap"
    }
}

http_post_dispatch_to_dependency_approval = code_http_post_dispatch -> code_http_dependency_approval "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-dependency-approval"
    }
}

http_post_dispatch_to_dependency_ping = code_http_post_dispatch -> code_http_dependency_ping "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-dependency-ping"
    }
}

http_post_dispatch_to_audit = code_http_post_dispatch -> code_http_audit "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-audit"
    }
}

http_post_dispatch_to_attention = code_http_post_dispatch -> code_http_attention "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-attention"
    }
}

http_post_dispatch_to_operator_answer = code_http_post_dispatch -> code_http_operator_answer "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-operator-answer"
    }
}

http_post_dispatch_to_review_repair = code_http_post_dispatch -> code_http_review_repair "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-review-repair"
    }
}

http_post_dispatch_to_review_resume = code_http_post_dispatch -> code_http_review_resume "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-review-resume"
    }
}

http_post_dispatch_to_review_recheck = code_http_post_dispatch -> code_http_review_recheck "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-review-recheck"
    }
}

http_post_dispatch_to_team_recheck = code_http_post_dispatch -> code_http_team_recheck "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-team-recheck"
    }
}

http_post_dispatch_to_handle_post_review_merge = code_http_post_dispatch -> code_http_handle_post_review_merge "Routes admitted action" {
    properties {
        "cascade.semanticId" "relationship.http-post-dispatch-to-handle-post-review-merge"
    }
}

http_dependency_approval_to_operator = code_http_dependency_approval -> code_http_operator "Derives local attribution" {
    properties {
        "cascade.semanticId" "relationship.http-dependency-approval-to-operator"
    }
}

http_bootstrap_to_operator = code_http_bootstrap -> code_http_operator "Derives local attribution" {
    properties {
        "cascade.semanticId" "relationship.http-bootstrap-to-operator"
    }
}

http_dependency_ping_to_operator = code_http_dependency_ping -> code_http_operator "Derives local attribution" {
    properties {
        "cascade.semanticId" "relationship.http-dependency-ping-to-operator"
    }
}

http_review_repair_to_operator = code_http_review_repair -> code_http_operator "Derives local attribution" {
    properties {
        "cascade.semanticId" "relationship.http-review-repair-to-operator"
    }
}

http_review_resume_to_operator = code_http_review_resume -> code_http_operator "Derives local attribution" {
    properties {
        "cascade.semanticId" "relationship.http-review-resume-to-operator"
    }
}

http_operator_answer_to_operator = code_http_operator_answer -> code_http_operator "Derives local attribution" {
    properties {
        "cascade.semanticId" "relationship.http-operator-answer-to-operator"
    }
}

http_attention_to_operator = code_http_attention -> code_http_operator "Derives local attribution" {
    properties {
        "cascade.semanticId" "relationship.http-attention-to-operator"
    }
}

code_teams_publication_to_code_teams_publish_candidate = code_teams_publication -> code_teams_publish_candidate "Repeat once on a confirmed target race with the same source lease" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publication-to-code-teams-publish-candidate"
    }
}

code_watchdog_epic_conflict_to_code_teams_publication = code_watchdog_epic_conflict -> code_teams_publication "Resume the saved local correction on the original PR" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-epic-conflict-to-code-teams-publication"
    }
}

code_teams_publish_candidate_to_code_watchdog_epic_repair_current = code_teams_publish_candidate -> code_watchdog_epic_repair_current "Recheck the current obligations before publication" {
    properties {
        "cascade.semanticId" "relationship.code-teams-publish-candidate-to-code-watchdog-epic-repair-current"
    }
}

code_teams_resolution_ready_to_code_watchdog_epic_repair_current = code_teams_resolution_ready -> code_watchdog_epic_repair_current "Confirm continuing authority for the correction" {
    properties {
        "cascade.semanticId" "relationship.code-teams-resolution-ready-to-code-watchdog-epic-repair-current"
    }
}

code_agent_mandatory_owner_to_code_watchdog_epic_repair_current = code_agent_mandatory_owner -> code_watchdog_epic_repair_current "Retain the original allowance across fresh observations" {
    properties {
        "cascade.semanticId" "relationship.code-agent-mandatory-owner-to-code-watchdog-epic-repair-current"
    }
}

code_watchdog_epic_check_publication_to_code_teams_publication_reconcile = code_watchdog_epic_check_publication -> code_teams_publication_reconcile "Discover an interrupted source write before routing further work" {
    properties {
        "cascade.semanticId" "relationship.code-watchdog-epic-check-publication-to-code-teams-publication-reconcile"
    }
}
