"""Resolved package delta and owned evidence publication contracts."""
from copy import deepcopy
import hashlib
import subprocess

import pytest

from cascade.epic import dependency_review as review
from cascade.epic.dependency_manifests import DependencyManifestDraft, write_dependency_manifest
from cascade.workspace.integration_worktree import create_integration_worktree
from cascade.workspace.types import ProjectContext
from tests.epic.test_dependency_manifest_authoring import environment
from tests.support import add_doc, make_repo

EPIC = "epic_001"


def package(name, version="1", *, direct=True, requires=()):
    source = "https://packages.example/" + name.lower()
    hashes = ["sha256:" + "a" * 64]
    return dict(ecosystem="python", name=name, version=version,
                artifact_identity=review.artifact_identity(source, hashes),
                source=source, hashes=hashes, direct=direct,
                introduced_by=[], requires=list(requires),
                licences=[dict(value="MIT", provenance="wheel metadata"),
                          dict(value="Apache-2.0", provenance="licence file")],
                datasets=dict(state="unknown", items=[], provenance=[]),
                security=dict(state="not_assessed", items=[], provenance=[]))


def evidence(packages, *, key="repo", revision="a"*40, target=None, ref=None):
    value = dict(repository_key=key, input_revision=revision,
                 target_fingerprint=target or "b"*64,
                 selection=dict(extras=[], constraints=[]),
                 resolver=dict(name="fixture", version="1", arguments=[]),
                 artifacts=[ref or dict(repository_key=key, revision=revision,
                                      path="report.json", sha256="c"*64, kind="report")],
                 complete=True, packages=packages)
    value["input_digest"] = review.input_digest(value)
    return value


def test_delta_shared_closure_replacements_and_metadata():
    baseline = evidence([package("A"), package("removed"), package("same"), package("X")])
    shared = package("Shared_lib", direct=False)
    changed = package("X")
    changed["hashes"] = ["sha256:" + "b"*64]
    changed["artifact_identity"] = review.artifact_identity(changed["source"], changed["hashes"])
    new = package("New", requires=["shared-lib"])
    new["datasets"] = dict(state="none", items=[], provenance=["publisher statement"])
    proposal = evidence([package("A", "2", requires=["shared-lib"]), package("same"),
                         new, shared, deepcopy(shared), changed])
    rows = review.calculate_package_delta(baseline, proposal)
    assert [r["name"] for r in rows] == ["a", "new", "shared-lib", "x"]
    assert rows[0]["previous_version"] == "1"
    assert rows[1]["datasets"]["state"] == "none"
    assert rows[2]["introduced_by"] == ["a", "new"]
    assert rows[2]["relationship"] == "transitive"
    assert len(rows[2]["licences"]) == 2
    assert rows[2]["datasets"]["state"] == "unknown"
    assert rows[3]["previous_version"] == "1"
    assert review.calculate_package_delta(baseline, baseline) == []


def test_incomplete_and_oversized_are_not_empty():
    old = evidence([])
    for proposed in (evidence([package("A", requires=["missing"])]),
                     evidence([package("A"), package("A", "2")]),
                     evidence([{**package("A"), "name": "a" * 4097}])):
        with pytest.raises(review.DependencyReviewError):
            review.calculate_package_delta(old, proposed)
    partial = evidence([])
    partial["complete"] = False
    with pytest.raises(review.DependencyReviewError):
        review.calculate_package_delta(old, partial)


@pytest.fixture
def owned(tmp_path):
    root = make_repo(tmp_path)
    add_doc(root, id=EPIC, title="Active", tier="epic", status="active")
    (root / "report.json").write_text("fixture")
    subprocess.run(["git", "add", "report.json"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "report"], cwd=root, check=True)
    entry = create_integration_worktree("epic", EPIC, branch="epic/epic_001", base_ref="HEAD", trunk=root)
    target = environment("local")
    manifest = write_dependency_manifest(EPIC, DependencyManifestDraft(target, None, True, ()), root=root)
    key = ProjectContext.colocated(root).target.repository_key
    ref = dict(repository_key=key, revision=entry.base_sha, path="report.json",
               sha256=hashlib.sha256(b"fixture").hexdigest(), kind="report")
    closure = evidence([], key=key, revision=entry.base_sha,
                       target=review.fingerprint(target.to_dict()), ref=ref)
    snapshot = dict(schema_version=1, revision=1, epic_id=EPIC,
                    manifest_revision=manifest.revision, manifest_fingerprint=review.manifest_fingerprint(manifest),
                    target_environment=target.to_dict(), baseline=closure, proposed=deepcopy(closure),
                    state="complete", diagnostics=[])
    return root, snapshot


def test_owned_reload_and_stale_write(owned):
    root, snapshot = owned
    assert review.read_dependency_review(EPIC, root=root) is None
    snapshot["diagnostics"] = [dict(code="note", message="https://user:secret@host/path?token=hidden")]
    stored = review.write_dependency_review(EPIC, snapshot, 0, root=root)
    assert review.read_dependency_review(EPIC, root=root) == stored
    assert "secret" not in str(stored) and "hidden" not in str(stored)
    with pytest.raises(review.StaleDependencyReview):
        review.write_dependency_review(EPIC, snapshot, 0, root=root)
    second = deepcopy(stored)
    second["revision"] = 2
    second["proposed"]["packages"] = [package("B")]
    assert review.write_dependency_review(EPIC, second, 1, root=root)["baseline"] == stored["baseline"]
    second["revision"] = 3
    second["baseline"]["packages"] = [package("changed")]
    with pytest.raises(review.DependencyReviewError, match="immutable"):
        review.write_dependency_review(EPIC, second, 2, root=root)


def test_pinned_artifact_and_sidecar_fail_closed(owned):
    root, snapshot = owned
    for path, digest in [("../outside", "c"*64), ("report.json", "c"*64), ("missing", "c"*64)]:
        bad = deepcopy(snapshot)
        for key in ("baseline", "proposed"):
            bad[key]["artifacts"][0].update(path=path, sha256=digest)
            bad[key]["input_digest"] = review.input_digest(bad[key])
        with pytest.raises(review.DependencyReviewError):
            review.write_dependency_review(EPIC, bad, 0, root=root)
    path = review.review_path(EPIC, root=root)
    path.parent.mkdir(parents=True)
    path.write_text("{")
    with pytest.raises(review.DependencyReviewError):
        review.read_dependency_review(EPIC, root=root)
    path.unlink()
    path.symlink_to(root / "report.json")
    with pytest.raises(review.DependencyReviewError, match="symlink"):
        review.read_dependency_review(EPIC, root=root)


def test_target_change_requires_recapture_and_preserves_prior_commit(owned):
    root, snapshot = owned
    first = review.write_dependency_review(EPIC, snapshot, 0, root=root)
    target = environment("other")
    manifest = write_dependency_manifest(EPIC, DependencyManifestDraft(target, None, True, ()), root=root)
    second = deepcopy(first)
    second.update(revision=2, manifest_revision=manifest.revision,
                  manifest_fingerprint=review.manifest_fingerprint(manifest),
                  target_environment=target.to_dict(), state="stale", proposed=None)
    assert review.write_dependency_review(EPIC, second, 1, root=root)["baseline"] == first["baseline"]
    third = deepcopy(second)
    third.update(revision=3, state="complete")
    third["baseline"]["target_fingerprint"] = review.fingerprint(target.to_dict())
    third["proposed"] = deepcopy(third["baseline"])
    with pytest.raises(review.DependencyReviewError, match="immutable"):
        review.write_dependency_review(EPIC, third, 2, root=root)
    assert review.recapture_dependency_review(EPIC, third, 2, root=root) == third
    path = review.review_path(EPIC, root=root)
    repo = path.parents[4]
    prior = subprocess.check_output(["git", "show", "HEAD^:" + str(path.relative_to(repo))], cwd=repo)
    assert first["baseline"]["target_fingerprint"].encode() in prior


def test_split_tracking_owns_review_but_target_owns_baseline(tmp_path):
    from cascade.board.context import set_project_context
    target = make_repo(tmp_path / "target")
    tracking = make_repo(tmp_path / "tracking")
    add_doc(tracking, id=EPIC, title="Active", tier="epic", status="active")
    (target / "report.json").write_text("target report")
    subprocess.run(["git", "add", "report.json"], cwd=target, check=True)
    subprocess.run(["git", "commit", "-m", "report"], cwd=target, check=True)
    entry = create_integration_worktree("epic", EPIC, branch="epic/epic_001", base_ref="HEAD", trunk=target)
    project = ProjectContext.split(target, tracking)
    set_project_context(project)
    try:
        env = environment("split")
        manifest = write_dependency_manifest(EPIC, DependencyManifestDraft(env, None, True, ()), root=target)
        ref = dict(repository_key=project.target.repository_key, revision=entry.base_sha,
                   path="report.json", sha256=hashlib.sha256(b"target report").hexdigest(), kind="report")
        closure = evidence([], key=project.target.repository_key, revision=entry.base_sha,
                           target=review.fingerprint(env.to_dict()), ref=ref)
        snapshot = dict(schema_version=1, revision=1, epic_id=EPIC,
                        manifest_revision=manifest.revision, manifest_fingerprint=review.manifest_fingerprint(manifest),
                        target_environment=env.to_dict(), baseline=closure, proposed=deepcopy(closure),
                        state="complete", diagnostics=[])
        assert review.write_dependency_review(EPIC, snapshot, 0, root=target) == snapshot
        assert review.review_path(EPIC, root=target).is_relative_to(tracking)
        assert review.read_dependency_review(EPIC, root=target) == snapshot
    finally:
        set_project_context(None)
