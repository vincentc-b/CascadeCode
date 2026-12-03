"""Bounded informational package review; never grants installation authority."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import TypedDict

from cascade.board.context import get_project_context, resolve_tracking_root
from cascade.board.gitutil import commit_paths, has_git
from cascade.board.store import read_doc
from cascade.epic.dependency_lock import dependency_state_lock
from cascade.epic.dependency_manifests import EnvironmentIdentity, require_dependency_manifest
from cascade.workspace.doc_root import resolve_doc_worktree
from cascade.workspace.integration_worktree import locate_trunk, load_registry_readonly
from cascade.workspace.types import ProjectContext

MAX_BYTES = 8 * 1024 * 1024
MAX_PACKAGES = 4096
MAX_TEXT = 4096
MAX_DIAGNOSTICS = 32


class DependencyReviewError(ValueError):
    """Invalid or unavailable evidence (not an empty review)."""


class StaleDependencyReview(DependencyReviewError):
    """Evidence or optimistic revision no longer matches its context."""


class MetadataFact(TypedDict):
    value: str
    provenance: str


class MetadataCollection(TypedDict):
    state: str
    items: list[object]
    provenance: list[str]


class ArtifactRef(TypedDict):
    repository_key: str
    revision: str
    path: str
    sha256: str
    kind: str


class ResolvedPackage(TypedDict):
    ecosystem: str
    name: str
    version: str
    artifact_identity: str
    source: str
    hashes: list[str]
    direct: bool
    introduced_by: list[str]
    requires: list[str]
    licences: list[MetadataFact]
    datasets: MetadataCollection
    security: MetadataCollection


class Selection(TypedDict):
    extras: list[str]
    constraints: list[ArtifactRef]


class Resolver(TypedDict):
    name: str
    version: str
    arguments: list[str]


class ResolutionEvidence(TypedDict):
    repository_key: str
    input_revision: str
    input_digest: str
    target_fingerprint: str
    selection: Selection
    resolver: Resolver
    artifacts: list[ArtifactRef]
    complete: bool
    packages: list[ResolvedPackage]


class Diagnostic(TypedDict):
    code: str
    message: str


class ReviewSnapshot(TypedDict):
    schema_version: int
    revision: int
    epic_id: str
    manifest_revision: int
    manifest_fingerprint: str
    target_environment: dict
    baseline: ResolutionEvidence | None
    proposed: ResolutionEvidence | None
    state: str
    diagnostics: list[Diagnostic]


def _fail(message):
    raise DependencyReviewError(message)


def _encoded(value):
    try:
        data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                          allow_nan=False).encode()
    except (TypeError, ValueError, RecursionError):
        _fail("invalid review JSON")
    if len(data) > MAX_BYTES:
        _fail("review exceeds byte limit")
    return data


def fingerprint(value):
    return hashlib.sha256(_encoded(value)).hexdigest()


def manifest_fingerprint(manifest):
    return fingerprint(manifest.draft.to_dict())


def _sanitize(value, depth=0):
    if depth > 32:
        _fail("review nesting exceeds limit")
    if isinstance(value, str):
        if len(value) > MAX_TEXT or any(ord(c) < 32 and c not in "\n\t" for c in value):
            _fail("invalid or oversized review text")
        # Strip URL credentials and query strings; signed URLs can carry secrets.
        value = re.sub(r"(?i)(?<![a-z0-9+.-])([a-z0-9+.-]+://)[^/\s@]+@", r"\1[REDACTED]@", value)
        value = re.sub(r"(?i)(?<![a-z0-9+.-])([a-z0-9+.-]+://[^\s?#]+)\?[^\s#]+", r"\1?[REDACTED]", value)
        return re.sub(r"(?i)\b(bearer\s+|(?:token|password|passwd|secret|api[_-]?key)\s*[:=]\s*)[^\s,;]+",
                      r"\1[REDACTED]", value)
    if isinstance(value, list):
        return [_sanitize(v, depth + 1) for v in value]
    if isinstance(value, dict):
        if any(not isinstance(k, str) or _sanitize(k, depth + 1) != k for k in value):
            _fail("invalid review field name")
        return {k: _sanitize(v, depth + 1) for k, v in value.items()}
    return value


def _shape(value, schema):
    if not isinstance(value, dict) or set(value) != set(schema.__annotations__):
        _fail(f"invalid {schema.__name__} fields")


def _text(value):
    if not isinstance(value, str) or not value.strip():
        _fail("expected nonempty review text")


def _texts(values):
    if not isinstance(values, list):
        _fail("expected review text list")
    for value in values:
        _text(value)


def _digest(value, length=64):
    if not isinstance(value, str) or not re.fullmatch(f"[0-9a-f]{{{length}}}", value):
        _fail("invalid pinned digest")


def _artifact(ref):
    _shape(ref, ArtifactRef)
    for value in ref.values():
        _text(value)
    _digest(ref["sha256"])
    _digest(ref["revision"], 40)
    path = Path(ref["path"])
    if path.is_absolute() or not path.parts or ".." in path.parts or ".git" in path.parts:
        _fail("artifact path is not confined")


def _facts(facts):
    if not isinstance(facts, list):
        _fail("invalid metadata facts")
    for fact in facts:
        _shape(fact, MetadataFact)
        _text(fact["value"])
        _text(fact["provenance"])


def _collection(collection):
    _shape(collection, MetadataCollection)
    state = collection["state"]
    items = collection["items"]
    _texts(collection["provenance"])
    if state not in ("known", "none", "unknown", "not_assessed") or not isinstance(items, list):
        _fail("invalid metadata state")
    if any(not isinstance(item, dict) for item in items):
        _fail("metadata items must be attributable objects")
    if (state == "known") != bool(items) or (state in ("known", "none") and not collection["provenance"]):
        _fail("metadata state lacks evidence")


def _name(ecosystem, name):
    return re.sub(r"[-_.]+", "-", name).lower() if ecosystem == "python" else name


def artifact_identity(source, hashes):
    """Selected distribution identity, not a claim of verified installation."""
    return fingerprint({"source": _sanitize(source), "hashes": sorted(set(hashes))})


def _package(package):
    _shape(package, ResolvedPackage)
    for key in ("ecosystem", "name", "version"):
        _text(package[key])
    for key in ("artifact_identity", "source"):
        if not isinstance(package[key], str):
            _fail("invalid artifact identity")
    if type(package["direct"]) is not bool:
        _fail("invalid direct flag")
    for key in ("hashes", "introduced_by", "requires"):
        _texts(package[key])
    for key in ("hashes", "introduced_by", "requires"):
        package[key] = sorted(set(package[key]))
    _facts(package["licences"])
    _collection(package["datasets"])
    _collection(package["security"])
    package["name"] = _name(package["ecosystem"], package["name"])


def input_digest(evidence):
    """Canonical identity of pinned resolution inputs (including source reports)."""
    return fingerprint({"repository_key": evidence["repository_key"],
                        "input_revision": evidence["input_revision"],
                        "selection": evidence["selection"],
                        "artifacts": evidence["artifacts"]})


def _resolution(evidence):
    _shape(evidence, ResolutionEvidence)
    _text(evidence["repository_key"])
    _digest(evidence["input_revision"], 40)
    _digest(evidence["input_digest"])
    _digest(evidence["target_fingerprint"])
    _shape(evidence["selection"], Selection)
    _texts(evidence["selection"]["extras"])
    _shape(evidence["resolver"], Resolver)
    for key in ("name", "version"):
        _text(evidence["resolver"][key])
    _texts(evidence["resolver"]["arguments"])
    for refs in (evidence["artifacts"], evidence["selection"]["constraints"]):
        if not isinstance(refs, list):
            _fail("invalid artifact list")
        for ref in refs:
            _artifact(ref)
    if evidence["input_digest"] != input_digest(evidence):
        _fail("resolution input digest mismatch")
    if type(evidence["complete"]) is not bool or not isinstance(evidence["packages"], list):
        _fail("invalid resolution closure")
    if len(evidence["packages"]) > MAX_PACKAGES:
        _fail("package count exceeds limit")
    for package in evidence["packages"]:
        _package(package)


def _index(evidence):
    if not evidence["complete"] or not evidence["artifacts"]:
        _fail("incomplete resolution closure")
    rows = {}
    for package in evidence["packages"]:
        key = (package["ecosystem"], package["name"])
        if (not package["source"] or not package["hashes"]
                or package["artifact_identity"] != artifact_identity(package["source"], package["hashes"])):
            _fail("ambiguous distribution identity")
        prior = rows.get(key)
        if prior is None:
            rows[key] = {**package, "introduced_by": sorted(set(package["introduced_by"]))}
            continue
        # Repeated shared nodes may differ in incoming attribution, not identity.
        if any(prior[k] != package[k] for k in package if k not in ("introduced_by", "direct")):
            _fail("ambiguous duplicate package")
        prior["introduced_by"] = sorted(set(prior["introduced_by"] + package["introduced_by"]))
        prior["direct"] |= package["direct"]
    for row in rows.values():
        for dependency in row["requires"]:
            child = rows.get((row["ecosystem"], _name(row["ecosystem"], dependency)))
            if child is None:
                _fail("unresolved selected dependency edge")
            child["introduced_by"] = sorted(set(child["introduced_by"] + [row["name"]]))
    return rows


def _selection_identity(evidence):
    selection = evidence["selection"]
    return (sorted(set(selection["extras"])),
            sorted({(ref["repository_key"], ref["path"], ref["sha256"], ref["kind"])
                    for ref in selection["constraints"]}))


def calculate_package_delta(baseline: ResolutionEvidence, proposed: ResolutionEvidence) -> list[dict]:
    """Compare normalized selected closures; raise on ambiguous/incomplete evidence."""
    baseline, proposed = (_sanitize(e) for e in (baseline, proposed))
    for evidence in (baseline, proposed):
        _encoded(evidence)
        _resolution(evidence)
    if (any(baseline[k] != proposed[k] for k in ("repository_key", "target_fingerprint"))
            or _selection_identity(baseline) != _selection_identity(proposed)):
        raise StaleDependencyReview("resolution contexts differ")
    old, new = _index(baseline), _index(proposed)
    result = []
    for key, row in sorted(new.items()):
        previous = old.get(key)
        if previous and all(previous[k] == row[k] for k in ("version", "artifact_identity")):
            continue
        result.append({**row, "previous_version": previous["version"] if previous else None,
                       "relationship": "direct" if row["direct"] else "transitive"})
    return result


def _snapshot(raw):
    _encoded(raw)
    snapshot = _sanitize(raw)
    _shape(snapshot, ReviewSnapshot)
    for key in ("schema_version", "revision", "manifest_revision"):
        if type(snapshot[key]) is not int or snapshot[key] < 1:
            _fail("invalid review revision")
    if snapshot["schema_version"] != 1:
        _fail("unsupported review schema")
    _digest(snapshot["manifest_fingerprint"])
    target = EnvironmentIdentity.from_dict(snapshot["target_environment"])
    snapshot["target_environment"] = target.to_dict()
    if snapshot["state"] not in ("complete", "incomplete", "stale", "unavailable", "not_required"):
        _fail("invalid review state")
    diagnostics = snapshot["diagnostics"]
    if not isinstance(diagnostics, list) or len(diagnostics) > MAX_DIAGNOSTICS:
        _fail("invalid diagnostic count")
    for diagnostic in diagnostics:
        _shape(diagnostic, Diagnostic)
        _text(diagnostic["code"])
        _text(diagnostic["message"])
    for key in ("baseline", "proposed"):
        if snapshot[key] is not None:
            _resolution(snapshot[key])
    if snapshot["state"] == "complete":
        if snapshot["baseline"] is None or snapshot["proposed"] is None:
            _fail("complete review requires both closures")
        if any(snapshot[k]["target_fingerprint"] != fingerprint(snapshot["target_environment"])
               for k in ("baseline", "proposed")):
            _fail("resolution target mismatch")
        calculate_package_delta(snapshot["baseline"], snapshot["proposed"])
    return snapshot


def _confined(repo, relative):
    path = repo
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            _fail("symlink review path")
    if not path.resolve().is_relative_to(repo.resolve()):
        _fail("review path escapes repository")
    return path


def _owner(epic_id, root):
    if not re.fullmatch(r"epic_[a-z0-9_]+", epic_id):
        _fail("invalid epic id")
    trunk = locate_trunk(resolve_tracking_root(root))
    project = get_project_context()
    if project is not None and trunk != project.tracking.root:
        _fail("unregistered planning repository")
    repo = resolve_doc_worktree(epic_id, root=trunk, readonly=True)
    allowed = {trunk, *(e.path for e in load_registry_readonly(trunk)
                        if e.kind == "epic" and e.work_id == epic_id)}
    if repo not in allowed:
        _fail("unregistered review owner")
    return repo


def review_path(epic_id, *, root):
    return _confined(_owner(epic_id, root), f"docs/epics/2_active/_dependency_reviews/{epic_id}.json")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _fail("duplicate review field")
        result[key] = value
    return result


def read_dependency_review(epic_id: str, *, root: Path) -> ReviewSnapshot | None:
    """Read normalized evidence without Git, repair or mutation."""
    path = review_path(epic_id, root=root)
    if not path.exists():
        return None
    if not path.is_file():
        _fail("review is not a regular file")
    try:
        with path.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            _fail("review exceeds byte limit")
        snapshot = _snapshot(json.loads(data, object_pairs_hook=_unique_object))
    except (OSError, ValueError, RecursionError) as exc:
        raise DependencyReviewError("invalid persisted dependency review") from exc
    if snapshot["epic_id"] != epic_id:
        _fail("review epic mismatch")
    return snapshot


def _git(repo, *args):
    try:
        result = subprocess.run(["git", *args], cwd=repo, capture_output=True, timeout=10, check=True)
    except (OSError, subprocess.SubprocessError):
        _fail("pinned review input unavailable")
    return result.stdout


def _verify_artifact(ref, repositories):
    repo = repositories.get(ref["repository_key"])
    if repo is None:
        _fail("unknown artifact repository")
    path = _confined(repo, ref["path"])
    if path.exists() and not path.is_file():
        _fail("artifact is not a regular file")
    if _git(repo, "cat-file", "-t", ref["revision"]).strip() != b"commit":
        _fail("artifact revision is not a commit")
    entry = _git(repo, "--literal-pathspecs", "ls-tree", ref["revision"], "--", ref["path"])
    if not entry.startswith((b"100644 blob ", b"100755 blob ")) or b"\n" in entry.rstrip(b"\n"):
        _fail("artifact is not a pinned regular file")
    oid = entry.split()[2].decode()
    if int(_git(repo, "cat-file", "-s", oid)) > MAX_BYTES:
        _fail("artifact exceeds byte limit")
    if hashlib.sha256(_git(repo, "cat-file", "blob", oid)).hexdigest() != ref["sha256"]:
        _fail("artifact digest mismatch")


def _verify_current(snapshot, epic_id, root, current):
    manifest = require_dependency_manifest(epic_id, root=root)
    if (snapshot["manifest_revision"] != manifest.revision
            or snapshot["manifest_fingerprint"] != manifest_fingerprint(manifest)
            or snapshot["target_environment"] != manifest.target_environment.to_dict()):
        raise StaleDependencyReview("manifest or target changed")
    if snapshot["state"] == "not_required" and not manifest.none_required:
        _fail("manifest requires dependencies")
    project = get_project_context() or ProjectContext.colocated(locate_trunk(root))
    repositories = {r.repository_key: r.root for r in (project.target, project.tracking)}
    target = project.target.root
    registered = next((e for e in load_registry_readonly(target)
                       if e.kind == "epic" and e.work_id == epic_id), None)
    checked = set()
    for key in ("baseline", "proposed"):
        evidence = snapshot[key]
        if evidence is None:
            continue
        # Retain historical baseline across a stale/incomplete context change.
        if (key == "baseline" and current and evidence == current["baseline"]
                and snapshot["state"] in ("stale", "incomplete", "unavailable")):
            continue
        if evidence["target_fingerprint"] != fingerprint(snapshot["target_environment"]):
            raise StaleDependencyReview("resolution target changed")
        if evidence["repository_key"] != project.target.repository_key or registered is None:
            _fail("unregistered resolution target")
        if key == "baseline" and evidence["input_revision"] != registered.base_sha:
            raise StaleDependencyReview("baseline is not registered epic base")
        if _git(target, "cat-file", "-t", evidence["input_revision"]).strip() != b"commit":
            _fail("invalid resolution revision")
        _git(target, "merge-base", "--is-ancestor", evidence["input_revision"], registered.branch)
        if evidence["complete"] and not evidence["artifacts"]:
            _fail("complete resolution lacks artifacts")
        for ref in evidence["artifacts"] + evidence["selection"]["constraints"]:
            identity = fingerprint(ref)
            if identity not in checked:
                _verify_artifact(ref, repositories)
                checked.add(identity)


def write_dependency_review(epic_id: str, snapshot: object, expected_revision: int, *, root: Path) -> ReviewSnapshot:
    """Publish using the canonical dependency lock and optimistic revision."""
    return _write(epic_id, snapshot, expected_revision, root=root, recapture=False)


def recapture_dependency_review(epic_id: str, snapshot: object, expected_revision: int, *, root: Path) -> ReviewSnapshot:
    """Explicit context-changing recapture; Git retains prior baseline provenance."""
    return _write(epic_id, snapshot, expected_revision, root=root, recapture=True)


def _context(snapshot):
    baseline = snapshot["baseline"]
    return (baseline and baseline["target_fingerprint"], baseline and baseline["input_revision"],
            baseline and _selection_identity(baseline), baseline and baseline["repository_key"])


def _write(epic_id, raw, expected_revision, *, root, recapture):
    repo = _owner(epic_id, root)
    path = review_path(epic_id, root=root)
    snapshot = _snapshot(raw)
    if snapshot["epic_id"] != epic_id:
        _fail("review epic mismatch")
    with dependency_state_lock(root=repo):
        doc = read_doc(epic_id, root=repo)
        if doc.meta.path.parent.name != "2_active":
            _fail("review owner is not active")
        current = read_dependency_review(epic_id, root=root)
        revision = current["revision"] if current else 0
        if type(expected_revision) is not int or expected_revision != revision or snapshot["revision"] != revision + 1:
            raise StaleDependencyReview("review revision changed")
        _verify_current(snapshot, epic_id, root, current)
        if current and current["baseline"] is not None and current["baseline"] != snapshot["baseline"]:
            if (not recapture or not has_git(repo) or snapshot["baseline"] is None
                    or _context(current) == _context(snapshot)):
                _fail("baseline is immutable without explicit context recapture")
        elif recapture:
            _fail("recapture requires a changed baseline context")
        payload = _encoded(snapshot)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
        if has_git(repo):
            commit_paths(repo, [path], f"docs: {epic_id} dependency review revision {snapshot['revision']}")
        return snapshot


MAX_PROJECTED_BYTES = 1024 * 1024
MAX_PROJECTED_PACKAGES = 200


def project_package_review(epic_id: str, *, root: Path, manifest) -> dict:
    """Project persisted review facts, independently of canonical setup authority."""
    result = {
        "state": "unavailable", "manifest_revision": None,
        "target_fingerprint": None, "evidence_identity": None,
        "packages": [], "total_packages": 0, "omitted_count": 0,
        "diagnostics": [],
    }

    def diagnostic(state, code, message):
        result["state"] = state
        result["diagnostics"] = [dict(code=code, message=message)]
        return result

    if manifest is None:
        return diagnostic("unavailable", "manifest_unavailable", "A valid manifest is required for package review.")
    try:
        result["manifest_revision"] = manifest.revision
        result["target_fingerprint"] = fingerprint(manifest.target_environment.to_dict())
        if manifest.none_required:
            result["state"] = "not_required"
            return result
        snapshot = read_dependency_review(epic_id, root=root)
        if snapshot is None:
            return diagnostic("incomplete", "review_missing", "No persisted package review; re-author the declaration to acquire evidence.")
        result["evidence_identity"] = fingerprint(snapshot)
        if (snapshot["manifest_revision"] != manifest.revision
                or snapshot["manifest_fingerprint"] != manifest_fingerprint(manifest)
                or snapshot["target_environment"] != manifest.target_environment.to_dict()):
            raise StaleDependencyReview("manifest or target changed")
        result["state"] = snapshot["state"]
        result["diagnostics"] = snapshot["diagnostics"]
        if len(json.dumps(result).encode()) > MAX_PROJECTED_BYTES - 1024:
            return diagnostic("incomplete", "overview_limit", "Review diagnostics exceed the response bound; inspect persisted evidence.")
        if snapshot["state"] != "complete":
            if snapshot["state"] == "not_required":
                raise StaleDependencyReview("manifest requires dependencies")
            if not result["diagnostics"]:
                return diagnostic(snapshot["state"], "review_not_complete", "Package review evidence is not complete.")
            return result
        project = get_project_context() or ProjectContext.colocated(locate_trunk(root))
        registered = next((entry for entry in load_registry_readonly(project.target.root)
                           if entry.kind == "epic" and entry.work_id == epic_id), None)
        baseline, proposed = snapshot["baseline"], snapshot["proposed"]
        if (registered is None or baseline["input_revision"] != registered.base_sha
                or any(e["repository_key"] != project.target.repository_key for e in (baseline, proposed))):
            raise StaleDependencyReview("registered target or epic base changed")
        keys = {project.target.repository_key, project.tracking.repository_key}
        if any(ref["repository_key"] not in keys for e in (baseline, proposed)
               for ref in e["artifacts"] + e["selection"]["constraints"]):
            raise StaleDependencyReview("registered artifact repository changed")
        rows = calculate_package_delta(baseline, proposed)
        result["total_packages"] = len(rows)
        # Reserve room for the envelope, diagnostic and count changes. No partial
        # row is presented as an accurate summary.
        remaining = MAX_PROJECTED_BYTES - len(_encoded(result)) - 1024
        for row in rows[:MAX_PROJECTED_PACKAGES]:
            summary = {k: v for k, v in row.items() if k != "requires"}
            summary["licences_state"] = "known" if row["licences"] else "unknown"
            size = len(json.dumps(summary).encode()) + 2
            if size > remaining:
                break
            result["packages"].append(summary)
            remaining -= size
        result["omitted_count"] = len(rows) - len(result["packages"])
        if result["omitted_count"]:
            result["state"] = "incomplete"
            result["diagnostics"] = result["diagnostics"][:MAX_DIAGNOSTICS - 1] + [
                dict(code="overview_limit", message="Package overview is bounded; additional rows remain in persisted evidence.")
            ]
        # Also bound diagnostics for non-ASCII text and normal HTTP JSON spacing.
        if len(json.dumps(result).encode()) > MAX_PROJECTED_BYTES:
            result["packages"] = []
            result["omitted_count"] = len(rows)
            return diagnostic("incomplete", "overview_limit", "Package overview exceeds the response bound; inspect persisted evidence.")
        return result
    except StaleDependencyReview:
        return diagnostic("stale", "review_stale", "Package review no longer matches the manifest or registered target context.")
    except Exception:
        # Evidence is informational: malformed persisted data must never mask
        # canonical diagnostics or prevent board/action serialization.
        return diagnostic("unavailable", "review_invalid", "Persisted package review is invalid or unavailable.")
