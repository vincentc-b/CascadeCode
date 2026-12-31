"""Read-only comparisons of committed planning work, independent of publication."""
from __future__ import annotations

import difflib
import hashlib
import hmac
import json
import os
import re
import selectors
import subprocess
import tempfile
import time
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from cascade.board.errors import BoardError
from cascade.board.paths import column_dir
from cascade.board.types import WorkMeta
from cascade.workspace.doc_root import read_doc_resolved
from cascade.workspace.integration_worktree import IntegrationWorktree, load_registry_readonly, locate_trunk

MAX_TEXT_BYTES = 2 * 1024 * 1024


class ProjectProjectionConflict(ValueError):
    """Committed changes conflict with the current project revision."""


def _git(root: Path, *args: str) -> str:
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=10)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Planning comparison timed out reading Git") from exc
    if result.returncode:
        raise ValueError("Planning comparison revision is unavailable")
    if len(result.stdout) > MAX_TEXT_BYTES:
        raise ValueError("Planning comparison exceeds 2 MiB")
    return result.stdout.decode("utf-8")


def _blob(root: Path, revision: str, path: str | None) -> str:
    return _git(root, "show", f"{revision}:{path}") if path else ""


def _body(text: str) -> str:
    if text.startswith("---\n"):
        parts = text.split("\n---\n", 1)
        if len(parts) == 2:
            return parts[1].lstrip("\n")
    return text


def compare_document(path: str, before: str, after: str) -> dict:
    old, new = before.splitlines(), after.splitlines()
    removed, added = [], []
    for tag, a, b, c, d in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag != "equal":
            removed.extend(range(a + 1, b + 1))
            added.extend(range(c + 1, d + 1))
    return {"path": path, "current": before, "proposed": after,
            "removed_lines": removed, "added_lines": added,
            "changed": before != after}


def _committed_parent(doc):
    from cascade.board.parse import parse_text
    from cascade.board.paths import infer_repo_root

    path = doc.meta.path
    repo = infer_repo_root(path)
    if not repo or not doc.sha:
        raise ValueError("Missing committed planning ancestry")
    relative = path.resolve().relative_to(repo).as_posix()
    pinned = parse_text(_bounded_git(repo, "cat-file", "blob", f"{doc.sha}:{relative}").decode(), path)
    if pinned.meta.id != doc.meta.id:
        raise ValueError("Planning identity changed")
    return pinned.meta.parent


def comparison_context(root: Path, work_id: str, *, committed_parents=False):
    doc = read_doc_resolved(work_id, root=root)
    trunk = locate_trunk(root)
    registry = load_registry_readonly(trunk)
    owner = next((row for row in registry if row.work_id == work_id), None)
    # Undispatched briefs belong to the nearest registered planning ancestor.
    ancestor = doc
    seen = {work_id}
    while owner is None:
        parent = _committed_parent(ancestor) if committed_parents else ancestor.meta.parent
        if not parent:
            raise ValueError("No registered planning branch is available yet")
        if parent in seen:
            raise ValueError("Planning ownership contains a parent cycle")
        seen.add(parent)
        owner = next((row for row in registry if row.work_id == parent), None)
        ancestor = read_doc_resolved(parent, root=root)
    if _git(owner.path, "branch", "--show-current").strip() != owner.branch:
        raise ValueError("The planning checkout no longer matches its registered branch")
    revision = _git(owner.path, "rev-parse", "HEAD").strip()
    base = _git(owner.path, "rev-parse", f"{owner.base_sha}^{{commit}}").strip()
    _git(owner.path, "merge-base", "--is-ancestor", base, revision)
    return doc, owner, base, revision


def _bounded_git(repo, *args, limit=MAX_TEXT_BYTES, codes=(0,)):
    """Drain only a bounded pipe, including when Git stalls before EOF."""
    deadline = time.monotonic() + 10
    with subprocess.Popen(["git", "--no-replace-objects", *args], cwd=repo,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        data = bytearray()
        try:
            with selectors.DefaultSelector() as poll:
                poll.register(process.stdout, selectors.EVENT_READ)
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0 or not poll.select(remaining):
                        raise ValueError("Git read timed out")
                    chunk = os.read(process.stdout.fileno(), min(65536, limit + 1 - len(data)))
                    if not chunk:
                        break
                    data.extend(chunk)
                    if len(data) > limit:
                        raise OverflowError("Git output limit exceeded")
            if process.wait(timeout=max(0, deadline - time.monotonic())) not in codes:
                raise ValueError("Git revision or object unavailable")
            return bytes(data)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Git read timed out") from exc
        finally:
            if process.poll() is None:
                process.kill()


def _identity(*values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def _design_tree(repo, revision, prefix):
    args = ["ls-tree", "-rtz", revision, "--"]
    if prefix:
        args.append(":(literal)" + prefix)
    tree = {}
    for record in _bounded_git(repo, *args).split(b"\0"):
        if not record:
            continue
        header, raw = record.split(b"\t", 1)
        if raw.split(b"/")[-1] != b"DESIGN.md":
            continue
        path = raw.decode("utf8", "surrogateescape")
        if not path.startswith(prefix):
            continue
        mode, _, oid = header.decode("ascii").split()
        if len(tree) >= 4096:
            raise OverflowError("Too many design entries")
        tree[path] = dict(present=True, path=path, mode=mode, object_id=oid)
    return tree


def _entries(old, new):
    def unique_paths(tree):
        paths = {}
        for path, side in tree.items():
            key = side["mode"], side["object_id"]
            paths[key] = path if key not in paths else None
        return paths

    sources, targets = unique_paths(old), unique_paths(new)
    moves = {}
    for key, source in sources.items():
        target = targets.get(key)
        if source and target and source not in new and target not in old:
            moves[target] = source
    missing = dict(present=False, path=None, mode=None, object_id=None)
    for path in sorted((old.keys() | new.keys()) - set(moves.values())):
        before = old.get(moves.get(path, path), missing)
        after = new.get(path, missing)
        if path in moves:
            status = "moved"
        elif not before["present"]:
            status = "added"
        elif not after["present"]:
            status = "removed"
        else:
            status = "unchanged" if before == after else "changed"
        supported = all(side["mode"] in (None, "100644", "100755") for side in (before, after))
        yield dict(entry_id=_identity(before, after), path=path, status=status,
                   current=before, proposed=after, selectable=supported,
                   message="" if supported else "Only regular files support Markdown comparison")


MAX_EVIDENCE_BYTES = 8 * 1024 * 1024


def _evidence_bytes(runtime, legacy):
    """Use runtime evidence first, otherwise prove exact HEAD/index/file agreement."""
    root = legacy.parent.parent

    def read_file(path):
        if path.parent.is_symlink() or path.is_symlink():
            raise ValueError("Invalid evidence path")
        if not path.is_file():
            raise ValueError("Expected regular evidence file")
        with path.open("rb") as stream:
            data = stream.read(MAX_EVIDENCE_BYTES + 1)
        if len(data) > MAX_EVIDENCE_BYTES:
            raise OverflowError("Design evidence exceeds limit")
        return data

    if runtime.exists() or runtime.is_symlink():
        return read_file(runtime), False
    relative = legacy.relative_to(root).as_posix()
    tree = _bounded_git(root, "ls-tree", "-z", "HEAD", "--", relative)
    index = _bounded_git(root, "ls-files", "--stage", "-z", "--", relative)
    if not tree and not index and not legacy.exists() and not legacy.is_symlink():
        return None, False
    match = re.fullmatch(rb"(100644|100755) blob ([0-9a-f]+)\t" +
                         re.escape(relative.encode()) + rb"\x00", tree)
    if not match or index != match[1] + b" " + match[2] + b" 0\t" + relative.encode() + b"\x00":
        raise ValueError("Unproved legacy evidence")
    content = _bounded_git(root, "cat-file", "blob", match[2].decode(), limit=MAX_EVIDENCE_BYTES)
    if content != read_file(legacy) or _bounded_git(
        root, "status", "--porcelain", "--untracked-files=all", "--", relative
    ):
        raise ValueError("Dirty legacy evidence")
    return content, True


def _documentation_pair(project, repo, base, proposal):
    """A split destination needs explicit commit evidence for both endpoints."""
    destination = project.architecture_repository.root
    common = ("rev-parse", "--path-format=absolute", "--git-common-dir")
    registered = _bounded_git(repo, *common)
    if registered == _bounded_git(destination, *common):
        return repo, base, proposal
    if (project.architecture_destination != "tracking"
            or registered != _bounded_git(project.target.root, *common)):
        raise ValueError("Registered repository does not own this proposal")
    from cascade.workspace.architecture_browsing import _recorded_candidates

    candidates = _recorded_candidates(project, evidence_reader=_evidence_bytes)

    def resolve(revision):
        matches = {item.documentation_revision for item in candidates if item.code_revision == revision}
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous documentation revision")
        return matches.pop()

    return destination, resolve(base), resolve(proposal)


def _comparison_key(repo):
    """Publish a complete private signing key atomically across server restarts."""
    common = _bounded_git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    path = Path(os.fsdecode(common.removesuffix(b"\n"))) / "cascade-design.key"
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=path.parent) as directory:
            candidate = Path(directory) / "key"
            candidate.write_bytes(os.urandom(32))
            candidate.chmod(0o600)
            try:
                path.hardlink_to(candidate)
            except FileExistsError:
                pass
    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid comparison key")
    with path.open("rb") as stream:
        key = stream.read(33)
    if len(key) != 32:
        raise ValueError("Comparison key unavailable")
    return key


def _authorized_inventory(root, work_id, document_sha, comparison_id=None):
    from cascade.war_room.architecture_routes import project_for

    doc, owner, base, head = comparison_context(root, work_id, committed_parents=True)
    if doc.sha != document_sha:
        return None, {"state": "stale", "document_sha": doc.sha}
    project = project_for(root)
    repo = owner.path.resolve()
    destination = project.architecture_repository.root
    mapping = b""
    if project.design_ownership_path.parent.is_symlink() or project.design_ownership_path.is_symlink():
        raise ValueError("Invalid documentation mapping")
    if project.design_ownership_path.exists():
        if not project.design_ownership_path.is_file():
            raise ValueError("Expected a regular mapping file")
        with project.design_ownership_path.open("rb") as stream:
            mapping = stream.read(MAX_TEXT_BYTES + 1)
        if len(mapping) > MAX_TEXT_BYTES:
            raise ValueError("Documentation mapping exceeds limit")
    prefix = ""
    if project.architecture_destination == "tracking":
        if not mapping:
            raise ValueError("Tracking documentation requires an explicit target mapping")
        relative = project.design_ownership_path.relative_to(project.target.root).as_posix()
        committed = _bounded_git(project.target.root, "cat-file", "blob", f"HEAD:{relative}")
        if mapping != committed:
            raise ValueError("Documentation mapping differs from committed index")
        from cascade.workspace.architecture import validate_design_index

        key, _ = validate_design_index(json.loads(mapping.decode("utf-8")), project.design_ownership_path)
        if not re.fullmatch(r"target-[a-zA-Z0-9_-]+", key):
            raise ValueError("Invalid documentation root")
        prefix = f"design/{key}/"
    repository_id = _identity(str(destination.resolve()), str(repo), str(project.target.root))
    mapping_id = _identity(prefix, hashlib.sha256(mapping).hexdigest())
    proposal = head if comparison_id is None else comparison_id[:40]
    if not re.fullmatch(r"[0-9a-f]{40}", proposal):
        raise ValueError("Invalid comparison revision")
    repo, current_docs, proposed_docs = _documentation_pair(project, repo, base, proposal)
    identity = _identity(work_id, document_sha, owner.work_id, owner.branch,
                         repository_id, mapping_id, base, proposal, current_docs, proposed_docs)
    signature = hmac.digest(_comparison_key(owner.path), identity.encode(), "sha256")
    token = proposal + "." + signature.hex()
    if comparison_id is not None and not hmac.compare_digest(token, comparison_id):
        raise ValueError("Comparison identity unavailable. Refresh explicitly.")
    if proposal != head:
        _bounded_git(owner.path, "merge-base", "--is-ancestor", base, proposal)
        _bounded_git(owner.path, "merge-base", "--is-ancestor", proposal, head)
    current = _design_tree(repo, current_docs, prefix)
    proposed = current if current_docs == proposed_docs else _design_tree(repo, proposed_docs, prefix)
    entries = []
    remaining = MAX_TEXT_BYTES
    for entry in _entries(current, proposed):
        remaining -= len(json.dumps(entry)) + 2
        if remaining < 0:
            raise OverflowError("Design inventory exceeds limit")
        entries.append(entry)
    result = dict(state="ready", message="", work_id=work_id, document_sha=document_sha,
                  owner_work_id=owner.work_id, repository_id=repository_id, mapping_id=mapping_id,
                  current_revision=base, proposed_revision=proposal, comparison_id=token,
                  current_documentation_revision=current_docs, proposed_documentation_revision=proposed_docs,
                  newer_revision_available=head != proposal, entries=entries)
    if len(json.dumps(dict(result, entries=[]))) > remaining:
        raise OverflowError("Design inventory exceeds limit")
    return repo, result


def design_inventory(root, work_id, document_sha, comparison_id=None):
    return _authorized_inventory(root, work_id, document_sha, comparison_id)[1]


def _line_changes(before, after):
    if before.count("\n") + after.count("\n") > 100000:
        raise OverflowError("Too many source lines")
    if before == after:
        return [], []
    with tempfile.TemporaryDirectory() as directory:
        left, right = Path(directory) / "current", Path(directory) / "proposed"
        left.write_bytes(before.encode())
        right.write_bytes(after.encode())
        patch = _bounded_git(directory, "diff", "--no-index", "--no-ext-diff", "--no-textconv",
                             "--text", "--no-color", "--unified=0", "--inter-hunk-context=0", "--diff-algorithm=myers",
                             str(left), str(right), codes=(0, 1), limit=4 * MAX_TEXT_BYTES)
    removed, added = [], []
    for match in re.finditer(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", patch, re.M):
        for lines, start, count in ((removed, *match.groups()[:2]), (added, *match.groups()[2:])):
            lines.extend(range(int(start), int(start) + int(count or 1)))
    return removed, added


@lru_cache(maxsize=8)
def _selected_text(repo, comparison_id, sides, envelope_size):
    remaining = MAX_TEXT_BYTES
    texts = []
    for path, _mode, oid in sides:
        data = _bounded_git(repo, "cat-file", "blob", oid, limit=remaining) if path else b""
        remaining -= len(data)
        if b"\0" in data:
            raise UnicodeError("Binary document")
        texts.append(data.decode())
    removed, added = _line_changes(*texts)
    result = dict(current=texts[0], proposed=texts[1], removed_lines=removed,
                  added_lines=added, changed=texts[0] != texts[1])
    if len(json.dumps(result)) > MAX_TEXT_BYTES - envelope_size:
        raise OverflowError("Serialized comparison exceeds limit")
    return result


def design_comparison(root, work_id, document_sha, comparison_id, entry_id):
    repo, inventory = _authorized_inventory(root, work_id, document_sha, comparison_id)
    if inventory["state"] != "ready":
        return inventory
    entry = next((row for row in inventory.pop("entries") if row["entry_id"] == entry_id), None)
    if entry is None:
        return dict(inventory, state="unavailable", entry_id=entry_id, message="Unknown design entry")
    result = dict(inventory, **entry, current_side=entry["current"], proposed_side=entry["proposed"])
    result.update(current="", proposed="", removed_lines=[], added_lines=[])
    if not entry["selectable"]:
        return dict(result, state="unsupported")
    sides = tuple((entry[name]["path"], entry[name]["mode"], entry[name]["object_id"])
                  for name in ("current", "proposed"))
    try:
        # Reserve the longer boolean spelling so a tip advance still hits the same pair.
        envelope_size = len(json.dumps(dict(result, newer_revision_available=False)))
        result.update(_selected_text(repo, comparison_id, sides, envelope_size))
    except UnicodeError:
        return dict(result, state="unsupported", message="Expected UTF-8 Markdown")
    except OverflowError as exc:
        return dict(result, state="oversized", message=str(exc))
    except (OSError, ValueError):
        return dict(result, state="failed", message="Unable to read or compare this document")
    return result


def brief_comparison(root: Path, work_id: str) -> dict:
    """Read only the two committed plan sides at the registered revisions."""
    try:
        doc, owner, base, revision = comparison_context(root, work_id)
        return _committed_brief(owner, base, revision, doc.meta)
    except (ValueError, OSError, BoardError) as exc:
        return {"state": "unavailable", "message": str(exc)}


def _committed_brief(owner: IntegrationWorktree, base: str, revision: str, meta: WorkMeta) -> dict:
    """Resolve column moves without walking trees outside the selected tier."""
    folders = [
        column_dir(meta.tier, column).as_posix() + "/"
        for column in ("completed", "active", "backlog")
    ]

    def plan_path(commit: str) -> str | None:
        names = _git(owner.path, "ls-tree", "-z", "--name-only", commit, "--", *folders).split("\0")
        # During a move the furthest-along column owns the live document.
        for folder in folders:
            prefix = f"{folder}{meta.id}_"
            matches = [
                name for name in names
                if name.startswith(prefix) and name.endswith(".md")
            ]
            if len(matches) > 1:
                raise ValueError("Ambiguous committed plan path")
            if matches:
                return matches[0]
        return None

    before_path = plan_path(base)
    after_path = plan_path(revision)
    if not after_path:
        raise ValueError("The proposed plan has not been committed yet")
    plans = compare_document(after_path, _body(_blob(owner.path, base, before_path)),
                             _body(_blob(owner.path, revision, after_path)))
    return {"state": "draft", "owner_work_id": owner.work_id,
            "current_revision": base, "proposed_revision": revision,
            "message": "Committed branch preview · current is the branch base; proposed is the latest commit. Publication and approval are separate.",
            "plan": plans}


def plan_comparison(root: Path, work_id: str) -> dict:
    """Compare the whole proposal against its registered base, never HEAD~1."""
    try:
        doc, owner, base, revision = comparison_context(root, work_id)
        brief = _committed_brief(owner, base, revision, doc.meta)
        paths = {}
        for side, rev in (("current", base), ("proposed", revision)):
            # Compare immutable blob identities before opening any design text.
            paths[side] = {}
            for entry in _git(owner.path, "ls-tree", "-r", "-z", rev).split("\0"):
                if not entry:
                    continue
                header, path = entry.split("\t", 1)
                if path == "DESIGN.md" or path.endswith("/DESIGN.md"):
                    paths[side][path] = header.split()[-1]
        designs = []
        design_tree = []
        total = 0
        for path in sorted(paths["current"].keys() | paths["proposed"].keys()):
            if paths["current"].get(path) == paths["proposed"].get(path):
                design_tree.append({"path": path, "state": "unchanged"})
                continue
            before = _blob(owner.path, base, path) if path in paths["current"] else ""
            after = _blob(owner.path, revision, path) if path in paths["proposed"] else ""
            state = ("added" if path not in paths["current"] else
                     "removed" if path not in paths["proposed"] else
                     "changed" if before != after else "unchanged")
            design_tree.append({"path": path, "state": state})
            if state == "unchanged":
                continue
            total += len(before.encode()) + len(after.encode())
            if total > MAX_TEXT_BYTES:
                raise ValueError("Design comparison exceeds 2 MiB")
            designs.append({**compare_document(path, before, after), "state": state})
        return {**brief, "designs": designs, "design_tree": design_tree}
    except (ValueError, OSError, BoardError) as exc:
        return {"state": "unavailable", "message": str(exc), "designs": []}



def project_projection_revision(root: Path, current: str, proposal: str) -> str:
    """Preview integration in a private index/worktree; never move a real ref.

    A branch snapshot alone can omit work that already landed in the project.
    Git's normal three-way merge preserves that work and detects conflicts.
    The deterministic commit is an immutable renderer input, not an approval.
    """
    common = _git(root, "merge-base", current, proposal).strip()
    if common == current:
        return proposal
    if common == proposal:
        return current
    git_dir = Path(_git(root, "rev-parse", "--git-common-dir").strip())
    if not git_dir.is_absolute():
        git_dir = (root / git_dir).resolve()
    with tempfile.TemporaryDirectory(prefix="cascade-project-preview-") as directory:
        private = Path(directory)
        checkout = private / "worktree"
        checkout.mkdir()
        env = {**os.environ, "GIT_DIR": str(git_dir), "GIT_WORK_TREE": str(checkout),
               "GIT_INDEX_FILE": str(private / "index"), "GIT_OPTIONAL_LOCKS": "0",
               "GIT_AUTHOR_NAME": "Cascade architecture preview",
               "GIT_AUTHOR_EMAIL": "architecture-preview@localhost",
               "GIT_COMMITTER_NAME": "Cascade architecture preview",
               "GIT_COMMITTER_EMAIL": "architecture-preview@localhost",
               "GIT_AUTHOR_DATE": "2000-01-01T00:00:00+00:00",
               "GIT_COMMITTER_DATE": "2000-01-01T00:00:00+00:00"}

        def run(*args, input=None, check=True):
            try:
                result = subprocess.run(
                    ["git", "-c", "core.hooksPath=/dev/null", *args], cwd=checkout,
                    env=env, input=input, text=True, capture_output=True, timeout=30,
                )
            except subprocess.TimeoutExpired as exc:
                raise ValueError("Project architecture preview timed out during integration") from exc
            if check and result.returncode:
                raise ValueError("Unable to prepare the project architecture projection")
            return result

        run("read-tree", "--reset", "-u", current)
        merged = run("merge-recursive", common, "--", current, proposal, check=False)
        if merged.returncode:
            conflicts = run("diff", "--name-only", "--diff-filter=U").stdout.splitlines()
            if conflicts:
                raise ProjectProjectionConflict(
                    "Proposal conflicts with the current project in " + ", ".join(conflicts)[:2000]
                )
            raise ValueError("Unable to prepare the project architecture projection")
        tree = run("write-tree").stdout.strip()
        return run("commit-tree", tree, "-p", current, "-p", proposal,
                   input=f"Project architecture preview\n\nCurrent: {current}\nProposal: {proposal}\n").stdout.strip()


def project_target_changes(diff) -> dict[str, str]:
    """Use the same change classification for both sides of a project target."""
    changes = {item.semantic_id: item.state for item in diff.identities}
    for item in diff.containment:
        changes[item.semantic_id] = "changed"
    for item in diff.identities:
        if item.previous_semantic_id:
            changes[item.previous_semantic_id] = changes[item.semantic_id]
    return changes


def comparison_metadata(artifact) -> dict[str, dict]:
    """Expose pinned semantic attributes for before/after inspection."""
    from cascade.workspace.c4_review import _read_semantic_workspace, _semantic_targets
    workspace = _read_semantic_workspace(artifact)
    identities = _semantic_targets(workspace)
    result = {}
    def visit(value, kind=None):
        if isinstance(value, list):
            for item in value:
                visit(item, kind)
        elif isinstance(value, dict):
            semantic_id = value.get('properties', {}).get('cascade.semanticId')
            if semantic_id in identities:
                result[semantic_id] = {
                    'type': identities[semantic_id].source_kind or {
                        'people': 'Person', 'softwareSystems': 'Software system',
                        'containers': 'Container', 'components': 'Component',
                        'customElements': 'Code element', 'relationships': 'Relationship',
                    }.get(kind, kind),
                    'description': value.get('description', ''),
                    'technology': value.get('technology', ''),
                    'tags': value.get('tags', ''), 'url': value.get('url', ''),
                    'parent': identities[semantic_id].parent,
                    'properties': {key: item for key, item in value.get('properties', {}).items()
                                   if not key.startswith('structurizr.')},
                }
            for key, child in value.items():
                if key != 'properties':
                    visit(child, key if isinstance(child, list) else kind)
    visit(workspace['model'])
    return result


def draft_diagrams(root: Path, work_id: str, *, scheduler=None, snapshot_ids=None) -> dict:
    """Explicit preview creation uses the bounded, cached browsing renderer."""
    from cascade.war_room.architecture_routes import project_for, _snapshot_projection, _authorized_snapshot
    from cascade.workspace.architecture_browsing import architecture_context_catalog
    from cascade.workspace.architecture_snapshots import ArchitectureSnapshotStore
    from cascade.workspace.c4_diff import compute_c4_semantic_diff

    _doc, owner, _branch_base, proposal_revision = comparison_context(root, work_id)
    project = project_for(root)
    current_revision = _git(project.target.root, "rev-parse", "HEAD").strip()
    if project.architecture_repository.root != project.target.root:
        raise ValueError("Draft diagrams require a published review for split architecture repositories")
    catalog = architecture_context_catalog(project, root)
    selected = next((s for s in catalog.contexts if s.context.work_id == owner.work_id), None)
    if selected is None:
        raise ValueError("The registered planning branch is not available for architecture browsing")
    current_selection = next(s for s in catalog.contexts if s.context.context_id == catalog.default_context_id)
    payload = {"state": "pending", "draft": True, "project_comparison": True, "owner_work_id": work_id,
               "review_unit_id": "", "reviewed_tuple_digest": "", "approval_context": None,
               "summary": "Project architecture: current integration state → expected state after the selected proposal.",
               "views": [], "changed_views": [], "resources": [], "diffs": {},
               "requirements": [], "decisions": [],
               "legend": [{"state": s, "meaning": m} for s, m in
                          [("added", "present only in proposed"), ("removed", "present only in current"),
                           ("changed", "semantic content changed"), ("unchanged", "no semantic change")]]}
    snapshots, projections, artifacts = {}, {}, {}
    with ArchitectureSnapshotStore(project, root, scheduler=scheduler) as store:
        if snapshot_ids:
            snapshots = {side: _authorized_snapshot(store, snapshot_ids[side])
                         for side in ("current", "proposed")}
            evidence = snapshots["proposed"].descriptor["association"].get("evidence_id", "")
            parts = evidence.split(":")
            if len(parts) != 3 or parts[0] != "project-preview":
                raise ValueError("Refresh to compare against the current project")
            pinned_current, pinned_proposal = parts[1:]
            for side, selection in (("current", current_selection), ("proposed", selected)):
                pinned = snapshots[side].descriptor
                if pinned["context"]["context_id"] != selection.context.context_id:
                    raise ValueError("Preview snapshot belongs to a different project or proposal")
                if pinned["association"].get("evidence_id") != evidence:
                    raise ValueError("Preview snapshot pair does not share an integration projection")
            if snapshots["current"].descriptor["revisions"]["code"] != pinned_current:
                raise ValueError("Preview current revision does not match its project evidence")
            _git(owner.path, "merge-base", "--is-ancestor", pinned_current, current_revision)
            _git(owner.path, "merge-base", "--is-ancestor", pinned_proposal, proposal_revision)
        else:
            pinned_current, pinned_proposal = current_revision, proposal_revision
            projected = project_projection_revision(project.target.root, pinned_current, pinned_proposal)
            evidence = f"project-preview:{pinned_current}:{pinned_proposal}"
            for side, rev, source in (("current", pinned_current, current_selection),
                                      ("proposed", projected, selected)):
                selection = replace(source, context=replace(source.context, revision=rev, dirty=False),
                                    mapping_revision=rev, documentation_revision=rev,
                                    documentation_ref_required=False, accepted_lineage=None,
                                    association_provenance="colocated", association_evidence_id=evidence)
                snapshots[side] = store.create_selection(selection)
        payload["project_revisions"] = {
            "current": pinned_current, "proposal_source": pinned_proposal,
            "projected": snapshots["proposed"].descriptor["revisions"]["code"],
            "current_branch": current_selection.context.branch,
        }
        payload["newer_revision_available"] = (
            pinned_current != current_revision or pinned_proposal != proposal_revision
        )
        payload["snapshot_ids"] = {side: snap.snapshot_id for side, snap in snapshots.items()}
        for side, snapshot in snapshots.items():
            if snapshot.state not in {"ready", "missing_model"}:
                payload["state"] = snapshot.state
                payload["summary"] = f"{side.title()} diagram: {snapshot.message or snapshot.state}"
                return payload
            if snapshot.state == "ready":
                projections[side] = _snapshot_projection(
                    store, snapshot, cursor=0, limit=100, complete_for_comparison=True
                )
                artifacts[side] = store.scheduler.get_semantic_artifact(
                    snapshot.render_operation_id, artifact_ref=snapshot.snapshot_id)
        base = snapshots["current"].descriptor["revisions"]["code"]
        revision = snapshots["proposed"].descriptor["revisions"]["code"]
        diff = compute_c4_semantic_diff(artifacts.get("current"), artifacts.get("proposed"),
                                       source_diff_reference=f"draft:{base}:{revision}")
        if diff.error:
            payload.update(state="invalid_artifact", summary=diff.error)
            return payload
        changes = project_target_changes(diff)
        metadata = {side: comparison_metadata(artifact) for side, artifact in artifacts.items()}
        view_changes = {item.key: item.state for item in diff.views}
        keyed = {side: {(v["key"], v["level"]): v for v in p["views"]}
                 for side, p in projections.items()}
        for key, level in sorted(set(keyed.get("current", {})) | set(keyed.get("proposed", {}))):
            view = {"key": key, "level": level, "state": view_changes.get(key, "unchanged")}
            for side, rev in (("current", base), ("proposed", revision)):
                item = keyed.get(side, {}).get((key, level))
                view[side] = None
                view[side + "_state"] = "present" if item else "absent"
                if item:
                    targets = [{**t, **metadata[side].get(t["semantic_id"], {}), "state": changes.get(t["semantic_id"], "unchanged")}
                               for t in projections[side]["targets"] if t["semantic_id"] in item["target_ids"]]
                    view[side] = {"repository_key": selected.context.repository_key,
                                  "revision": rev, "svg": item["artifact_url"], "targets": targets}
            payload["views"].append(view)
        levels = {name: i for i, name in enumerate((
            "systemLandscapeViews", "systemContextViews", "containerViews", "componentViews", "codeViews"
        ))}
        payload["views"].sort(key=lambda v: (levels.get(v["level"], 99), v["key"]))
        changed = sorted(
            (v for v in payload["views"] if v["state"] != "unchanged"),
            key=lambda v: (not bool(v["current"] and v["proposed"]), levels.get(v["level"], 99), v["key"]),
        )
        payload["changed_views"] = [[v["key"], v["level"]] for v in changed]
        payload["state"] = "ready" if payload["views"] else "missing_model"
        payload["summary"] += " " + diff.summary
        from cascade.workspace.c4_comparison import attach_comparison
        attach_comparison(payload, store.scheduler, renames={
            item.previous_semantic_id: item.semantic_id for item in diff.identities if item.previous_semantic_id
        })
        return payload
