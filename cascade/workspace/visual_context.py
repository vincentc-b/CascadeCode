"""Explicit product-side context for tools requiring conventional visual filenames."""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from cascade.workspace.errors import WorkspaceError
from cascade.workspace.types import ProjectContext


class VisualContextError(WorkspaceError):
    """The requested visual context or destination cannot be used safely."""


@dataclass(frozen=True)
class VisualContext:
    project: ProjectContext
    product_path: Path
    visual_path: Path
    surface: Path


@dataclass(frozen=True)
class StagedVisualContext:
    cwd: Path
    target: Path
    product_path: Path
    design_path: Path


def _target_root(project: ProjectContext) -> Path:
    target, tracking = project.target.root, project.tracking.root
    if not target.is_dir() or not tracking.is_dir():
        raise VisualContextError("target and tracking roots must exist")
    if target.resolve() != target or tracking.resolve() != tracking:
        raise VisualContextError("repository root has become a symlink alias")
    if target == tracking:
        if project.architecture_destination != "target":
            raise VisualContextError("unsupported colocated tracking architecture layout")
    elif target.is_relative_to(tracking) or tracking.is_relative_to(target):
        raise VisualContextError("unsupported overlapping target and tracking roots")
    return target


def _product_file(root: Path, path: Path | str) -> Path:
    """Resolve an existing regular file without following aliases or fallback names."""
    relative = Path(path)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise VisualContextError(f"expected a confined product-relative file: {path}")
    if any(part.startswith(".") or part.casefold() in {"architecture", "design.md"}
           for part in relative.parts):
        raise VisualContextError(f"reserved architecture or metadata path: {path}")
    current = root
    try:
        for part in relative.parts:
            matches = [entry for entry in current.iterdir()
                       if entry.name.casefold() == part.casefold()]
            if len(matches) > 1:
                raise VisualContextError(f"ambiguous path component: {current / part}")
            current = current / part
            if current.is_symlink():
                raise VisualContextError(f"symlink alias: {current}")
        if not current.is_file():
            raise VisualContextError(f"missing or unsupported file: {current}")
        if current.stat().st_nlink != 1:
            raise VisualContextError(f"hard link alias: {current}")
    except OSError as exc:
        raise VisualContextError(f"cannot inspect product file {path}: {exc}") from exc
    return current


def validate_visual_destination(project: ProjectContext, path: Path | str) -> Path:
    """Check an explicit existing PRODUCT.md or UI-DESIGN.md edit destination."""
    relative = Path(path)
    if relative != Path("PRODUCT.md") and relative.name != "UI-DESIGN.md":
        raise VisualContextError(f"unsupported visual destination: {path}")
    return _product_file(_target_root(project), relative)


def resolve_visual_context(
    project: ProjectContext, surface: Path | str, visual_path: Path | str
) -> VisualContext:
    """Select exactly the declared product, visual specification and source file."""
    root = _target_root(project)
    if Path(visual_path).name != "UI-DESIGN.md":
        raise VisualContextError(f"expected explicit UI-DESIGN.md: {visual_path}")
    product = validate_visual_destination(project, "PRODUCT.md")
    visual = validate_visual_destination(project, visual_path)
    for document in (product, visual):
        try:
            if not document.read_text(encoding="utf-8").strip():
                raise VisualContextError(f"empty visual context document: {document}")
        except (OSError, UnicodeError) as exc:
            raise VisualContextError(f"cannot read visual context document: {document}") from exc
    source = _product_file(root, surface)
    if source.name.casefold() in {"product.md", "ui-design.md"}:
        raise VisualContextError(f"expected an implementation surface: {surface}")
    return VisualContext(project, product, visual, source)


@contextmanager
def stage_visual_context(
    context: VisualContext, *, token_paths: Sequence[Path | str] = ()
) -> Iterator[StagedVisualContext]:
    """Copy current inputs to a fresh scratch cwd; discard all candidate output on exit.

    Token paths are product-relative files underneath the visual document's
    directory. Their paths relative to that document are retained for lookup.
    The caller owns engine invocation, actual context verification and authorized
    candidate application while this context manager is open.
    """
    root = _target_root(context.project)
    try:
        current = resolve_visual_context(
            context.project, context.surface.relative_to(root),
            context.visual_path.relative_to(root),
        )
    except ValueError as exc:
        raise VisualContextError("context paths must belong to the product") from exc
    if current != context:
        raise VisualContextError("context no longer matches declared paths")

    copies = {
        Path("PRODUCT.md"): current.product_path,
        Path("DESIGN.md"): current.visual_path,
        current.surface.relative_to(root): current.surface,
    }
    for path in token_paths:
        source = _product_file(root, path)
        if source.name.casefold() in {"product.md", "ui-design.md"}:
            raise VisualContextError(f"unsupported token source: {path}")
        if not source.is_relative_to(current.visual_path.parent):
            raise VisualContextError(f"token source must be beneath visual document: {path}")
        for destination in (source.relative_to(root),
                            source.relative_to(current.visual_path.parent)):
            if destination in copies and copies[destination] != source:
                raise VisualContextError(f"conflicting staged path: {destination}")
            copies[destination] = source

    with tempfile.TemporaryDirectory(prefix="cascade-visual-") as folder:
        cwd = Path(folder).resolve()
        if any(cwd.is_relative_to(repo.root) for repo in
               (context.project.target, context.project.tracking)):
            raise VisualContextError("scratch directory must be outside repository roots")
        try:
            # The private boundary prevents conventional ancestor discovery.
            (cwd / ".git").mkdir()
            for destination, source in copies.items():
                target = cwd / destination
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        except OSError as exc:
            raise VisualContextError(f"cannot stage visual context: {exc}") from exc
        yield StagedVisualContext(
            cwd, current.surface.relative_to(root), cwd / "PRODUCT.md", cwd / "DESIGN.md"
        )
