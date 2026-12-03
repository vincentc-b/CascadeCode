from pathlib import Path

from cascade.epic import dependency_review_acquisition as acquisition
from cascade.epic.dependency_manifest_authoring import write_dependency_manifest
from cascade.epic.dependency_review import read_dependency_review
from cascade.epic.local_dependency_executor import local_environment_identity
from cascade.board.gitutil import commit_paths
from cascade.workspace.integration_worktree import create_integration_worktree
from tests.support import add_doc, make_repo
from tests.epic.test_dependency_manifest_authoring import entry
from dataclasses import replace


def test_authoring_acquires_and_reuses_pinned_baseline(tmp_path, monkeypatch):
    from pip._vendor.packaging.markers import default_environment
    root = make_repo(tmp_path)
    project = root / "pyproject.toml"
    project.write_text('[project]\nname="example"\ndependencies=["alpha==1"]\n')
    commit_paths(root, [project], "project")
    add_doc(root, id="epic_001", title="Active", tier="epic", status="active")
    create_integration_worktree("epic", "epic_001", branch="epic/epic_001", base_ref="HEAD", trunk=root)
    calls = []

    def row(name, requires=()):
        return {"metadata": {"name": name, "version": "1", "requires_dist": list(requires)},
                "download_info": {"url": f"https://files.pythonhosted.org/{name}-1-py3-none-any.whl",
                                  "archive_info": {"hashes": {"sha256": "a"*64}}}}

    def resolver(requirements, constraints, deadline):
        calls.append(requirements)
        rows = [row("alpha", ["shared==1"]), row("shared")]
        if "beta==1" in requirements:
            rows.append(row("beta", ["shared==1"]))
        return {"version": "1", "pip_version": "test", "environment": default_environment(), "install": rows}

    monkeypatch.setattr(acquisition, "_resolve", resolver)
    monkeypatch.setattr("cascade.epic.dependency_checks.run_dependency_check", lambda **kw: {})
    env = local_environment_identity(root)
    dep = replace(entry("dep_beta", env), version="1", resolved_version="1", source="pypi")
    draft = {"target_environment": env.to_dict(), "actual_environment": None,
             "none_required": False, "dependencies": [dep.to_dict()]}
    first = write_dependency_manifest(draft, 0, epic_id="epic_001", root=root)
    assert first["package_review"]["state"] == "complete"
    assert calls == [["alpha==1"], ["alpha==1", "beta==1"]]
    old = read_dependency_review("epic_001", root=root)
    second = write_dependency_manifest(draft, 1, epic_id="epic_001", root=root)
    assert second["package_review"]["state"] == "complete"
    assert len(calls) == 3
    assert second["package_review"]["baseline"] == old["baseline"]


def test_report_rejects_missing_edges_and_external_links():
    import pytest
    from pip._vendor.packaging.markers import default_environment
    from cascade.epic.dependency_review import DependencyReviewError
    report = {"version": "1", "environment": default_environment(), "install": [{
        "metadata": {"name": "alpha", "version": "1", "requires_dist": ["missing==1"]},
        "download_info": {"url": "https://files.pythonhosted.org/alpha-1-py3-none-any.whl",
                          "archive_info": {"hashes": {"sha256": "a"*64}}}}]}
    with pytest.raises(DependencyReviewError, match="selected requirement"):
        acquisition._normalize(report, ["alpha==1"], [])
    with pytest.raises(DependencyReviewError, match="direct URL"):
        acquisition._requirement("alpha @ https://example.invalid/alpha.tar.gz")
    report["install"][0]["download_info"]["url"] = "file:///tmp/alpha-1-py3-none-any.whl"
    with pytest.raises(DependencyReviewError, match="distribution source"):
        acquisition._normalize(report, ["alpha==1"], [])


def test_request_contract_is_closed():
    import pytest
    from cascade.epic.dependency_review import DependencyReviewError
    with pytest.raises(DependencyReviewError, match="fields"):
        acquisition._validate({"proposed_revision": "a"*40, "root": "/tmp"}, acquisition.review_request_schema())
