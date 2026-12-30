"""Role-default skill playbooks and effective path resolution (feat_013 / task_060)."""

from __future__ import annotations

from pathlib import Path
from typing import Final

from cascade.agent.types import RoleId
from cascade.task.skills_context import load_skills_context
from cascade.watchdog.skills import SkillPathError, effective_skill_paths

_FRUGAL = "skills/roles/frugal_engineering/SKILL.md"
_PRODUCT = "skills/roles/product_manager/SKILL.md"
_ENG_MGR = "skills/roles/engineering_manager/SKILL.md"
_SW_DEV = "skills/roles/software_developer/SKILL.md"
_CODE_REV = "skills/roles/code_reviewer/SKILL.md"
_DESIGN = "skills/design/SKILL.md"

RoleSkillDefaults: Final[dict[RoleId, list[str]]] = {
    "epic_manager": [_FRUGAL, _PRODUCT, _DESIGN],
    "epic_architect": [_FRUGAL, _DESIGN],
    "feature_lead": [_FRUGAL, _PRODUCT, _DESIGN],
    "feature_architect": [_FRUGAL, _DESIGN],
    "boss": [_FRUGAL, _ENG_MGR, _DESIGN],
    "swe": [_FRUGAL, _SW_DEV, _CODE_REV, _DESIGN],
}


def default_role_skill_paths(role: RoleId) -> list[str]:
    """Return a copy of the default skill path list for ``role``."""

    return list(RoleSkillDefaults[role])


def resolve_effective_skills(
    role: RoleId,
    task_skills: list[str] | None = None,
    *,
    root: Path,
) -> list[str]:
    """Merge role defaults with task skills (``swe`` only), dedupe, and validate."""

    merged: list[str] = list(RoleSkillDefaults[role])
    # Older product branches can predate this optional planning guide.
    planning = "skills/roles/feature_planning/SKILL.md"
    if role in ("feature_lead", "feature_architect") and (root / planning).is_file():
        merged.append(planning)
    if role == "swe":
        merged.extend(task_skills or [])
    seen: set[str] = set()
    deduped: list[str] = []
    for path in merged:
        if path in seen:
            continue
        seen.add(path)
        deduped.append(path)
    repo = Path(root).resolve()
    return effective_skill_paths(repo, [Path(p) for p in deduped])


def load_role_skills_context(
    root: Path,
    role: RoleId,
    task_skills: list[str] | None = None,
) -> list[dict]:
    """Load validated playbook text for the effective skill paths of ``role``."""

    paths = resolve_effective_skills(role, task_skills, root=root)
    return load_skills_context(root, paths)


def planning_skill_root(root: Path, scope_id: str) -> Path:
    """Resolve planning guidance in the admitted product checkout when registered."""

    from cascade.board.context import get_project_context
    from cascade.board.errors import SchemaError
    from cascade.board.work_ids import tier_of_work_id
    from cascade.workspace.errors import MutationOwnerError
    from cascade.workspace.integration_worktree import doc_filesystem_root, load_registry_readonly

    repo = root.resolve()
    project = get_project_context()
    product = project.target.root.resolve() if project else repo
    tier = tier_of_work_id(scope_id)
    try:
        entries = load_registry_readonly(product, strict=True)
        for entry in entries:
            if entry.kind == tier and entry.work_id == scope_id:
                # Prove registry identity and ownership even when the document
                # is stored separately in the tracking repository.
                doc_filesystem_root(scope_id, trunk=product)
                return entry.path
    except (MutationOwnerError, SchemaError) as exc:
        raise SkillPathError(str(exc)) from exc
    return product
