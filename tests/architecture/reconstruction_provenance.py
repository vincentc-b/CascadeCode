"""Read immutable reconstruction evidence at its documented Git revisions."""

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET_KEY = "target-9f61bc6d6f8ae8cb7d196c8b327650d5"
ARCHITECTURE = ROOT / "architecture" / TARGET_KEY

# The original four-view review is the manifest's retained lineage. The
# Task 052-004-001 inventory explicitly identifies the 25-view generation
# baseline and all five input blobs. Task 052-004-002 captured their exports.
LINEAGE_REVISION = "50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a"
GENERATION_REVISION = "01ad07aaf5f2895e3538aedfdb85b77dfb4e9357"
INVENTORY_REVISION = "199e82ae54873b8b2b083066360a5153c3b6d938"
CAPTURE_REVISION = "77ae79e82b628eb6a5c7c9ccc0df10de1ea6ca29"


def require_commit(revision: str, context: str) -> None:
    commit = subprocess.run(
        ["git", "--no-replace-objects", "rev-parse", "--verify", f"{revision}^{{commit}}"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert commit.returncode == 0 and commit.stdout.strip() == revision, (
        f"Missing or invalid pinned commit {revision} for {context}: {commit.stderr.strip()}"
    )

def pinned_blob(revision: str, path: Path, sha256: str | None = None) -> bytes:
    """Require an exact commit, blob path and, when supplied, declared digest."""
    relative = path.relative_to(ROOT).as_posix()
    spec = f"{revision}:{relative}"
    require_commit(revision, relative)
    blob_type = subprocess.run(
        ["git", "--no-replace-objects", "cat-file", "-t", spec], cwd=ROOT, capture_output=True, text=True,
    )
    assert blob_type.returncode == 0 and blob_type.stdout.strip() == "blob", (
        f"Missing pinned blob {spec}: {blob_type.stderr.strip()}"
    )
    blob = subprocess.check_output(["git", "--no-replace-objects", "cat-file", "blob", spec], cwd=ROOT)
    if sha256 is not None:
        actual = hashlib.sha256(blob).hexdigest()
        assert actual == sha256, f"Pinned blob SHA256 mismatch {spec}: expected {sha256}, got {actual}"
    return blob


def captured_json(name: str) -> dict:
    path = ARCHITECTURE / name
    blob = pinned_blob(CAPTURE_REVISION, path)
    assert path.read_bytes() == blob, f"Historical capture changed: {path}"
    return json.loads(blob)


def generation_inputs() -> dict[str, bytes]:
    manifest = captured_json("final-validation/manifest.json")
    assert manifest["lineage"]["artifact_revision"] == LINEAGE_REVISION
    for name, revision in manifest["lineage"].items():
        require_commit(revision, name)
    inventory = pinned_blob(
        INVENTORY_REVISION, ROOT / "docs/task_artifacts/task_052_004_001_architecture_inventory.md"
    ).decode()
    assert GENERATION_REVISION in inventory
    inputs = {}
    for row in manifest["inputs"]:
        name = row["path"]
        path = ARCHITECTURE / name
        pinned_blob(LINEAGE_REVISION, path)
        blob = pinned_blob(GENERATION_REVISION, path, row["sha256"])
        relative = path.relative_to(ROOT).as_posix()
        blob_id = subprocess.check_output(
            ["git", "--no-replace-objects", "rev-parse", f"{GENERATION_REVISION}:{relative}"], cwd=ROOT, text=True,
        ).strip()
        assert f"| `{name}` | `{blob_id}` | `{row['sha256']}` |" in inventory
        inputs[name] = blob
    return inputs


def report_artifacts(report: dict) -> dict[str, bytes]:
    paths = {
        "historical-evidence-inventory.json": ARCHITECTURE / "historical-evidence-inventory.json",
        "replay-ledger.json": ARCHITECTURE / "replay-ledger.json",
        "reconciliation-report.json": ARCHITECTURE / "reconciliation-report.json",
        "architecture/review-units.json": ROOT / "architecture/review-units.json",
    }
    assert {artifact["name"] for artifact in report["artifact_revisions"]} == paths.keys()
    artifacts = {}
    for artifact in report["artifact_revisions"]:
        name = artifact["name"]
        path = paths[name]
        blob = pinned_blob(artifact["revision"], path, artifact["sha256"])
        if name != "architecture/review-units.json":
            assert path.read_bytes() == blob, f"Historical report artifact changed: {path}"
        artifacts[name] = blob
    return artifacts
