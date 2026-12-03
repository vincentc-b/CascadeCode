"""Planning-time acquisition of pinned, wheel-only Python closure evidence."""
from __future__ import annotations

import hashlib
import json
import os
import re
import resource
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

from cascade.board.context import get_project_context
from cascade.epic import dependency_review as review
from cascade.epic.dependency_manifests import require_dependency_manifest
from cascade.epic.dependency_lock import dependency_state_lock
from cascade.epic.local_dependency_executor import local_environment_identity
from cascade.workspace.integration_worktree import locate_trunk, load_registry_readonly
from cascade.workspace.types import ProjectContext


def _closed(properties):
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


def review_request_schema():
    string = {"type": "string"}
    artifact = _closed(dict.fromkeys(("repository_key", "revision", "path", "sha256", "kind"), string))
    nullable = {"anyOf": [artifact, {"type": "null"}]}
    return _closed({
        "proposed_revision": string,
        "extras": {"type": "array", "items": string},
        "constraints": {"type": "array", "items": artifact},
        "reports": _closed({"baseline": nullable, "proposed": nullable}),
        "prerequisites": {"type": "array", "items": _closed({"dependency_id": string, "requirement": string})},
    })


def _validate(value, schema):
    if "anyOf" in schema:
        if value is not None:
            _validate(value, schema["anyOf"][0])
    elif schema["type"] == "object":
        if not isinstance(value, dict) or set(value) != set(schema["properties"]):
            raise review.DependencyReviewError("invalid review request fields")
        for key, spec in schema["properties"].items():
            _validate(value[key], spec)
    elif schema["type"] == "array":
        if not isinstance(value, list):
            raise review.DependencyReviewError("invalid review request list")
        for item in value:
            _validate(item, schema["items"])
    elif not isinstance(value, str) or not value or len(value) > review.MAX_TEXT:
        raise review.DependencyReviewError("invalid review request text")


def _context(epic_id, root):
    project = get_project_context() or ProjectContext.colocated(locate_trunk(root))
    registered = next((e for e in load_registry_readonly(project.target.root)
                       if e.kind == "epic" and e.work_id == epic_id), None)
    if registered is None:
        raise review.DependencyReviewError("registered target Epic unavailable")
    return project.target, registered


def _blob(target, revision, path, kind, *, optional=False):
    entry = review._git(target.root, "--literal-pathspecs", "ls-tree", revision, "--", path)
    if not entry and optional:
        return None, None
    ref = {"repository_key": target.repository_key, "revision": revision, "path": path,
           "kind": kind, "sha256": "0" * 64}
    review._artifact(ref)
    review._confined(target.root, path)
    if not entry.startswith((b"100644 blob ", b"100755 blob ")) or b"\n" in entry.rstrip(b"\n"):
        raise review.DependencyReviewError("input is not a regular pinned file")
    oid = entry.split()[2].decode()
    if int(review._git(target.root, "cat-file", "-s", oid)) > review.MAX_BYTES:
        raise review.DependencyReviewError("input exceeds byte limit")
    data = review._git(target.root, "cat-file", "blob", oid)
    ref["sha256"] = hashlib.sha256(data).hexdigest()
    return data, ref


def _bound_blob(target, ref, revision):
    review._artifact(ref)
    if ref["repository_key"] != target.repository_key or ref["revision"] != revision:
        raise review.DependencyReviewError("artifact binding mismatch")
    data, actual = _blob(target, revision, ref["path"], ref["kind"])
    if actual != ref:
        raise review.DependencyReviewError("artifact digest mismatch")
    return data


def _requirement(value):
    # pip's bundled parser is part of the trusted resolver, not an incidental
    # dependency of Cascade. Missing pip is an incomplete acquisition.
    from pip._vendor.packaging.requirements import Requirement
    if not isinstance(value, str) or len(value) > review.MAX_TEXT or "\n" in value or "\r" in value:
        raise review.DependencyReviewError("invalid static requirement")
    req = Requirement(value)
    if req.url:
        raise review.DependencyReviewError("direct URL requirements unsupported")
    return req


def _lines(data):
    return [str(_requirement(line.split(" #", 1)[0].strip()))
            for line in data.decode().splitlines()
            if line.strip() and not line.lstrip().startswith("#")]


def _inputs(target, revision, extras):
    artifacts, requirements = [], []
    data, ref = _blob(target, revision, "pyproject.toml", "project", optional=True)
    if data is not None:
        project = tomllib.loads(data.decode()).get("project")
        if not isinstance(project, dict) or set(project.get("dynamic", [])) & {"dependencies", "optional-dependencies"}:
            raise review.DependencyReviewError("dynamic or unsupported project metadata")
        artifacts.append(ref)
        requirements.extend(str(_requirement(r)) for r in project.get("dependencies", []))
        for extra in extras:
            if extra not in project.get("optional-dependencies", {}):
                raise review.DependencyReviewError("unknown selected extra")
            requirements.extend(str(_requirement(r)) for r in project["optional-dependencies"][extra])
    elif extras:
        raise review.DependencyReviewError("extras require static project metadata")
    data, ref = _blob(target, revision, "requirements.txt", "requirements", optional=True)
    if data is not None:
        artifacts.append(ref)
        requirements.extend(_lines(data))
    if not artifacts:
        raise review.DependencyReviewError("no supported pinned Python project inputs")
    return requirements, artifacts


def _prerequisites(manifest, mappings):
    explicit = {item["dependency_id"]: item["requirement"] for item in mappings}
    if len(explicit) != len(mappings) or set(explicit) - {d.dependency_id for d in manifest.dependencies}:
        raise review.DependencyReviewError("unknown prerequisite mapping")
    result = []
    for dep in manifest.dependencies:
        if dep.target_environment != manifest.target_environment:
            raise review.DependencyReviewError("prerequisite target differs")
        name = dep.dependency_id.removeprefix("dep_")
        # Only unambiguous public Python index bindings are inferred.
        if dep.source.rstrip("/") not in ("pypi", "https://pypi.org", "https://pypi.org/simple",
                                          f"https://pypi.org/project/{name}"):
            raise review.DependencyReviewError("unsupported prerequisite source")
        req = _requirement(explicit.get(dep.dependency_id, f"{name}=={dep.resolved_version}"))
        if (review._name("python", req.name) != review._name("python", name)
                or str(req.specifier) != f"=={dep.resolved_version}" or req.marker):
            raise review.DependencyReviewError("prerequisite mapping differs from canonical binding")
        result.append(str(req))
    return result


# pip's format selection alone does not prohibit direct source links in
# transitive metadata. Guard the preparation boundary before pip can fetch
# or build them. Missing/incompatible pip internals fail closed.
_PIP_ENTRY = """
from urllib.parse import urlsplit
from pip._internal.operations.prepare import RequirementPreparer
from pip._internal.cli.main import main
import sys
original = RequirementPreparer.prepare_linked_requirement
def wheel_only(self, req, *args, **kwargs):
    link = req.link
    url = urlsplit(link.url)
    if not link.is_wheel or url.scheme != "https" or url.hostname not in ("files.pythonhosted.org", "pypi.org"):
        raise RuntimeError("unsupported distribution link")
    return original(self, req, *args, **kwargs)
def no_editable(*args, **kwargs):
    raise RuntimeError("editable distribution unsupported")
RequirementPreparer.prepare_linked_requirement = wheel_only
RequirementPreparer.prepare_editable_requirement = no_editable
sys.exit(main(sys.argv[1:]))
"""

_ARGS = ["install", "--dry-run", "--ignore-installed", "--only-binary=:all:",
         "--disable-pip-version-check", "--no-cache-dir", "--no-input",
         "--index-url", "https://pypi.org/simple"]


def _resolve(requirements, constraints, deadline):
    """Use only the running trusted Python; no project code or pip config."""
    if not requirements:
        from pip import __version__
        from pip._vendor.packaging.markers import default_environment
        return {"version": "1", "pip_version": __version__, "environment": default_environment(), "install": []}
    with tempfile.TemporaryDirectory(prefix="cascade-review-") as directory:
        scratch = Path(directory)
        report = scratch / "report.json"
        constraint = scratch / "constraints.txt"
        constraint.write_text("\n".join(constraints))
        args = [sys.executable, "-I", "-c", _PIP_ENTRY, "--isolated", *_ARGS,
                "--report", str(report), "-c", str(constraint), *requirements]
        env = {"PATH": os.defpath, "HOME": directory, "TMPDIR": directory,
               "PIP_CONFIG_FILE": os.devnull}
        def limits():
            resource.setrlimit(resource.RLIMIT_FSIZE, (review.MAX_BYTES, review.MAX_BYTES))
        with (scratch / "output").open("wb") as output:
            subprocess.run(args, cwd=scratch, env=env, stdin=subprocess.DEVNULL,
                           stdout=output, stderr=subprocess.STDOUT, check=True,
                           timeout=max(0.01, deadline - time.monotonic()), preexec_fn=limits)
        with report.open("rb") as handle:
            data = handle.read(review.MAX_BYTES + 1)
        if len(data) > review.MAX_BYTES:
            raise review.DependencyReviewError("resolver report exceeds byte limit")
        return json.loads(data)


def _normalize(report, requirements, constraints):
    from pip._vendor.packaging.markers import default_environment
    from pip._vendor.packaging.tags import sys_tags
    from pip._vendor.packaging.utils import parse_wheel_filename
    supported_tags = set(sys_tags())
    environment = default_environment()
    if report.get("version") != "1" or report.get("environment") != environment:
        raise review.DependencyReviewError("report target marker context differs")
    installs = report["install"]
    if len(installs) > review.MAX_PACKAGES:
        raise review.DependencyReviewError("package count exceeds limit")
    rows, metadata = {}, {}
    for item in installs:
        meta = item["metadata"]
        name = review._name("python", meta["name"])
        download = item["download_info"]
        source = download["url"]
        from urllib.parse import urlsplit
        url = urlsplit(source)
        if url.scheme != "https" or url.hostname not in ("files.pythonhosted.org", "pypi.org") or not url.path.endswith(".whl"):
            raise review.DependencyReviewError("unsupported distribution source")
        wheel_name, wheel_version, _, tags = parse_wheel_filename(url.path.rsplit("/", 1)[-1])
        if wheel_name != name or str(wheel_version) != meta["version"] or not tags & supported_tags:
            raise review.DependencyReviewError("wheel identity or target ABI differs")
        hashes = download["archive_info"]["hashes"]
        if not re.fullmatch("[0-9a-f]{64}", hashes.get("sha256", "")):
            raise review.DependencyReviewError("missing distribution digest")
        facts = ["sha256:" + hashes["sha256"]]
        licences = [{"value": meta[k], "provenance": "wheel metadata:" + k}
                    for k in ("license_expression", "license") if meta.get(k)]
        licences.extend({"value": c, "provenance": "wheel metadata:classifier"}
                        for c in meta.get("classifier", []) if c.startswith("License ::"))
        if name in rows:
            raise review.DependencyReviewError("ambiguous report package")
        rows[name] = {"ecosystem": "python", "name": name, "version": meta["version"],
                      "source": source, "hashes": facts, "artifact_identity": review.artifact_identity(source, facts),
                      "direct": False, "introduced_by": [], "requires": [], "licences": licences,
                      "datasets": {"state": "unknown", "items": [], "provenance": []},
                      "security": {"state": "not_assessed", "items": [], "provenance": []}}
        metadata[name] = meta
    pending = [(_requirement(r), None, "") for r in requirements]
    visited = set()
    while pending:
        req, parent, extra = pending.pop()
        if req.marker and not req.marker.evaluate({**environment, "extra": extra}):
            continue
        name = review._name("python", req.name)
        row = rows.get(name)
        if row is None or not req.specifier.contains(row["version"], prereleases=True):
            raise review.DependencyReviewError("report does not satisfy selected requirement")
        if parent is None:
            row["direct"] = True
        else:
            rows[parent]["requires"].append(name)
            row["introduced_by"].append(parent)
        for selected in {"" , *req.extras}:
            if (name, selected) in visited:
                continue
            visited.add((name, selected))
            if selected and selected not in metadata[name].get("provides_extra", []):
                raise review.DependencyReviewError("report lacks selected package extra")
            pending.extend((_requirement(r), name, selected) for r in metadata[name].get("requires_dist", []))
    if set(rows) != {name for name, _ in visited}:
        raise review.DependencyReviewError("report contains unselected packages")
    for value in constraints:
        req = _requirement(value)
        name = review._name("python", req.name)
        if name in rows and (not req.marker or req.marker.evaluate(environment)) and not req.specifier.contains(rows[name]["version"], prereleases=True):
            raise review.DependencyReviewError("report violates constraint")
    return list(rows.values())


def acquire_dependency_review(epic_id: str, *, root: Path, review_request=None) -> dict:
    """Capture original baseline before setup; publish only matching evidence."""
    manifest = require_dependency_manifest(epic_id, root=root)
    current = review.read_dependency_review(epic_id, root=root)
    revision = current["revision"] if current else 0
    baseline = current["baseline"] if current else None
    snapshot = {"schema_version": 1, "revision": revision + 1, "epic_id": epic_id,
                "manifest_revision": manifest.revision, "manifest_fingerprint": review.manifest_fingerprint(manifest),
                "target_environment": manifest.target_environment.to_dict(), "baseline": baseline,
                "proposed": None, "state": "incomplete", "diagnostics": []}
    recapture = False
    target = registered = head = None
    try:
        if manifest.none_required:
            snapshot["state"] = "not_required"
        else:
            deadline = time.monotonic() + 60
            target, registered = _context(epic_id, root)
            if manifest.target_environment not in (local_environment_identity(target.root),
                    local_environment_identity(target.root, worktree=registered.path)):
                raise review.DependencyReviewError("unsupported target environment")
            head = review._git(target.root, "rev-parse", registered.branch).decode().strip()
            request = review_request
            if request is None:
                request = {"proposed_revision": head, "extras": [], "constraints": [],
                           "reports": {"baseline": None, "proposed": None}, "prerequisites": []}
            review._encoded(request)
            _validate(request, review_request_schema())
            proposed = request["proposed_revision"]
            if not re.fullmatch("[0-9a-f]{40}", proposed):
                raise review.DependencyReviewError("invalid proposed revision")
            review._git(target.root, "merge-base", "--is-ancestor", proposed, registered.branch)
            review._git(target.root, "merge-base", "--is-ancestor", registered.base_sha, proposed)
            selection = {"extras": sorted(set(request["extras"])), "constraints": request["constraints"]}
            constraints = []
            for ref in selection["constraints"]:
                constraints.extend(_lines(_bound_blob(target, ref, proposed)))
            prerequisites = _prerequisites(manifest, request["prerequisites"])
            def capture(pin, phase, additions):
                requirements, artifacts = _inputs(target, pin, selection["extras"])
                requirements += additions
                ref = request["reports"][phase]
                if ref is not None:
                    report = json.loads(_bound_blob(target, ref, pin))
                    artifacts.append(ref)
                else:
                    report = _resolve(requirements, constraints, deadline)
                evidence = {"repository_key": target.repository_key, "input_revision": pin,
                            "target_fingerprint": review.fingerprint(snapshot["target_environment"]),
                            "selection": selection, "resolver": {"name": "pip", "version": report["pip_version"],
                            "arguments": _ARGS}, "artifacts": artifacts, "complete": True,
                            "packages": _normalize(report, requirements, constraints)}
                evidence["input_digest"] = review.input_digest(evidence)
                review._resolution(evidence)
                review._index(evidence)
                return evidence
            matching = baseline and baseline["input_revision"] == registered.base_sha and baseline["repository_key"] == target.repository_key and baseline["target_fingerprint"] == review.fingerprint(snapshot["target_environment"]) and baseline["selection"] == selection
            if baseline and not matching and review_request is None:
                raise review.DependencyReviewError("changed baseline context requires explicit review request")
            candidate = baseline if matching else capture(registered.base_sha, "baseline", [])
            recapture = baseline is not None and not matching
            if not recapture:
                snapshot["baseline"] = candidate
            snapshot["proposed"] = capture(proposed, "proposed", prerequisites)
            if _context(epic_id, root) != (target, registered) or (review_request is None and review._git(target.root, "rev-parse", registered.branch).decode().strip() != head):
                raise review.StaleDependencyReview("target context changed during acquisition")
            snapshot["baseline"] = candidate
            snapshot["state"] = "complete"
            review.calculate_package_delta(candidate, snapshot["proposed"])
    except Exception as exc:
        # No subprocess output or untrusted exception text enters evidence.
        detail = str(exc) if type(exc) is review.DependencyReviewError else "Pinned Python closure unavailable or unsupported."
        snapshot.update(state="incomplete", proposed=None,
                        diagnostics=[{"code": "acquisition_incomplete", "message": detail + " Re-author with matching target and validated inputs."}])
        if recapture:
            snapshot["baseline"] = baseline
        recapture = False
    try:
        writer = review.recapture_dependency_review if recapture else review.write_dependency_review
        with dependency_state_lock(root=root):
            if snapshot["state"] == "complete" and (_context(epic_id, root) != (target, registered) or (review_request is None and review._git(target.root, "rev-parse", registered.branch).decode().strip() != head)):
                raise review.StaleDependencyReview("target context changed during publication")
            return writer(epic_id, snapshot, revision, root=root)
    except review.DependencyReviewError:
        return {"state": "stale", "diagnostics": [{"code": "publication_refused", "message": "Review evidence could not be published against current declaration and context."}]}
