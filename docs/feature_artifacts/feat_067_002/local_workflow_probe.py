"""Start a disposable local UI brief using the actual candidate lifecycle.

The initial backlog brief is fixture input. All activation and planning
transitions are left to the production entry points and provider tools.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from cascade.watchdog.dispatch import activate_epic
from cascade.agent.activation_readiness import resolve_activation_selection
from cascade.agent.discovery.inventory import get_provider_inventory
from cascade.board.context import set_project_context
from cascade.board.store import read_doc, write_doc
from cascade.briefs import build_brief_doc, validate_brief
from cascade.epic.boot import install_epic_boot_hook
from cascade.feature.boot import install_feature_boot_hook
from cascade.task.wiring import install_task_wiring
from cascade.workspace import ProjectContext
from cascade.workspace.init import init_workspace
from cascade.workspace.kickoff import install_kickoff, kickoff_turn
from cascade.workspace.types import KickoffReason

source = Path(__file__).resolve().parents[3]
root = Path(sys.argv[1]).resolve()
if len(sys.argv) > 2 and sys.argv[2] == "--resume":
    if not (root / ".cascade/checkpoints/epic_001.sqlite").is_file():
        raise SystemExit("No existing fixture checkpoint")
    set_project_context(ProjectContext.colocated(root))
    install_kickoff(root)
    install_epic_boot_hook(root)
    install_feature_boot_hook(root)
    install_task_wiring(root)
    kickoff_turn(KickoffReason("resume_inflight", "epic_001", "watchdog", root=root))
    print("Resume invocation returned", flush=True)
    raise SystemExit(0)

root.mkdir(parents=True, exist_ok=False)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


git("init", "-b", "main")
git("config", "user.name", "Local workflow proof")
git("config", "user.email", "fixture@example.invalid")
init_workspace(root)
shutil.copytree(source / "skills", root / "skills", dirs_exist_ok=True)
# The normal local, non-forge mode avoids external publication. Keep the
# candidate's provider selections, and require architecture evidence.
config = (source / "cascade.toml").read_text().replace("enabled = true", "enabled = false")
(root / "cascade.toml").write_text(config)
(root / "README.md").write_text("# Local operator fixture\n\nOpen ui/index.html to review a synthetic status.\n")
(root / "PRODUCT.md").write_text("# Product\n\n<!-- impeccable:product-schema 1 -->\n\n## Users\nLocal operators reviewing a synthetic status.\n")
(root / "ui").mkdir()
(root / "ui/UI-DESIGN.md").write_text("# Visual design\n\n## Overview\nCompact Operate surface.\n")
(root / "ui/index.html").write_text("<!doctype html><html lang='en'><title>Status</title><main><h1>Status</h1><p>Ready</p></main></html>\n")
request = validate_brief({
    "title": "Local UI workflow proof",
    "intent": "Make the existing one-page status fixture accessible for keyboard users.",
    "success_criteria": "One scoped UI implementation Task and one dependent independent UI verification Task, both minted using skills=['skills/ui-design/SKILL.md']. Use Operate mode, document rendered desktop and narrow states, review the current source using the pinned adapter. Keep changes confined to ui/ and task evidence.",
    "constraints": "Local only. No installs, external publication, hooks or subscriptions. Preserve the ordinary lifecycle and architecture evidence gates. The verified engine and archive are already registered at " + str(source.parent / "epic_epic_067/.cascade/dependencies/epic_067") + ".",
    "model_preferences": {role: {"size": "medium", "reasoning": "medium"} for role in ("epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe")},
    "flex_preference": False,
}, root=root)
path = root / "docs/epics/1_backlog/epic_001_local_ui_workflow_proof.md"
doc = build_brief_doc(request, "epic_001", path)
doc.body = doc.body.replace("Brief approved through merge request review.", "Human-authored local fixture brief.")
write_doc(doc, root=root)
git("add", ".")
print("fixture revision", git("commit", "-m", "Local UI fixture"), git("rev-parse", "HEAD"), flush=True)
set_project_context(ProjectContext.colocated(root))
install_kickoff(root)
install_epic_boot_hook(root)
install_feature_boot_hook(root)
install_task_wiring(root)
doc = read_doc("epic_001", root=root)
selection = resolve_activation_selection(doc, root=root, inventory=get_provider_inventory(force_refresh=True), provider="codex")
print("accepted selection", json.dumps({"provider": selection.provider, "models": selection.models, "reasoning": selection.reasoning}), flush=True)
result = activate_epic("epic_001", "human", root=root, accepted_selection=selection)
print("activation", result, flush=True)
