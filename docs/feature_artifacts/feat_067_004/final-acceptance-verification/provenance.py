"""Read current Git and original provenance without changing historical artifacts."""
import ast
import csv
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path.cwd()
BASE = ROOT / "docs/feature_artifacts/feat_067_004"
BASELINE = "c9ea9cef79d63ba5d4a5ef34d90a8de37495ac28"


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args])


def rev(ref):
    return git("rev-parse", ref).decode().strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


candidate = rev("HEAD")
ancestors = {}
for ref in ("9198bcbc1", "5e88a5cda", "960fd1795", "96c15fcd3", BASELINE,
            "f7cef9cba", "4fe639238", "de7da6d13", "e967ccbc1",
            "695106471", "181b4d0ef", "4b68511d", "a16baf8e6"):
    subprocess.run(["git", "merge-base", "--is-ancestor", ref, candidate], check=True)
    ancestors[ref] = git("show", "-s", "--format=%H %P %s", ref).decode().strip()

changes = git("diff", "--name-only", BASELINE, candidate, "--",
              "cascade", "tests", "architecture", "skills", "PRODUCT.md", "DESIGN.md", "README.md").decode().splitlines()
assert set(changes) == {
    "cascade/war_room/static/war_room.css",
    "tests/lifecycle/test_approval_to_rollup_scenario.py",
    "tests/watchdog/test_provider_dispatch_preflight.py",
    "tests/war_room/test_responsive_layout.py",
}
for commit in ("960fd1795", "96c15fcd3"):
    for path in git("diff-tree", "--no-commit-id", "--name-only", "-r", commit).decode().splitlines():
        assert rev(f"{commit}:{path}") == rev(f"{candidate}:{path}"), path

# All earlier Feature work artifacts and completed task records are retained.
prior_paths = [str(p.relative_to(ROOT)) for p in BASE.iterdir()
               if p.name not in {"final-acceptance-verification", "final-fixture-repair",
                                 "context-wrapping-repair", "final-acceptance-plan-review.md"}]
assert not git("diff", "--name-only", BASELINE, candidate, "--", *prior_paths)
rows = list(csv.DictReader((BASE / "reconstruction-repair/provenance.tsv").open(), delimiter="\t"))
for row in rows:
    spec = row["revision"] + ":" + row["repository_path"]
    assert rev(row["revision"] + "^{commit}") == row["revision"]
    assert rev(spec) == row["git_blob"]
    assert digest(git("cat-file", "blob", spec)) == row["actual_sha256"]
    if row["declared_sha256"] and row["declared_sha256"] != "-":
        assert (row["actual_sha256"] == row["declared_sha256"]) == (row["result"] == "match")

path = "tests/lifecycle/test_approval_to_rollup_scenario.py"
def assertions(source):
    tree = ast.parse(source)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                and n.name == "test_lifecycle_approval_to_rollup_system_scenario")
    return [ast.dump(n, include_attributes=False) for n in ast.walk(node) if isinstance(n, ast.Assert)]

old = assertions(git("show", f"{BASELINE}:{path}"))
new = assertions((ROOT / path).read_text())
assert old == new[:len(old)]
paths = git("ls-files", "cascade", "architecture", "skills", "tests", "DESIGN.md", "PRODUCT.md", "README.md").decode().splitlines()
identities = {}
for path in paths:
    data = (ROOT / path).read_bytes()
    blob = git("cat-file", "blob", f"{candidate}:{path}")
    assert data == blob, path
    identities[path] = {"git_blob": rev(f"{candidate}:{path}"), "sha256": digest(data)}
print(json.dumps({
    "candidate": candidate, "ancestors": ancestors, "substantive_diff": changes,
    "prior_artifacts_byte_identical": prior_paths,
    "original_rollup_assertions": len(old), "current_rollup_assertions": len(new),
    "historical_provenance_rows": len(rows),
    "historical_mismatches": [row for row in rows if row["result"].startswith("differs")],
    "source_design_skill_test_identities": identities,
}, indent=2))
