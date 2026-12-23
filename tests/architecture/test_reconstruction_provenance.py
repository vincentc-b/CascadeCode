"""Regression checks for the historical/current reconstruction boundaries."""

import json
import shutil
from pathlib import Path

import pytest

from cascade.board import SchemaError
from cascade.workspace.c4_source import validate_c4_workspace
from tests.architecture.reconstruction_provenance import (
    ARCHITECTURE,
    GENERATION_REVISION,
    LINEAGE_REVISION,
    captured_json,
    pinned_blob,
)
from tests.architecture.test_reconstructed_design import assert_current_owner


def test_missing_commit_and_blob_fail_with_exact_pin() -> None:
    path = ARCHITECTURE / "workspace.contract.json"
    with pytest.raises(AssertionError, match="Missing or invalid pinned commit.*workspace.contract.json"):
        pinned_blob("0" * 40, path)
    with pytest.raises(AssertionError, match="Missing pinned blob.*missing.dsl"):
        pinned_blob(GENERATION_REVISION, ARCHITECTURE / "missing.dsl")


def test_wrong_revision_and_corrupt_digest_fail() -> None:
    manifest = captured_json("final-validation/manifest.json")
    row = next(row for row in manifest["inputs"] if row["path"] == "workspace.contract.json")
    path = ARCHITECTURE / row["path"]
    with pytest.raises(AssertionError, match=f"Pinned blob SHA256 mismatch {LINEAGE_REVISION}"):
        pinned_blob(LINEAGE_REVISION, path, row["sha256"])
    with pytest.raises(AssertionError, match=f"Pinned blob SHA256 mismatch {GENERATION_REVISION}"):
        pinned_blob(GENERATION_REVISION, path, "0" * 64)


@pytest.mark.parametrize(
    ("owner", "change_fragments", "error", "message"),
    [
        ("invalid-owner", True, SchemaError, "invalid work id"),
        ("epic_999", True, AssertionError, "C4 owner must resolve"),
        ("epic_999", False, AssertionError, "C4 fragment owner mismatch"),
    ],
)
def test_current_owner_refuses_invalid_or_disagreeing_declarations(
    tmp_path: Path, owner: str, change_fragments: bool, error: type[Exception], message: str,
) -> None:
    for name in ("workspace.dsl", "model.dsl", "views.dsl", "workspace.contract.json"):
        shutil.copyfile(ARCHITECTURE / name, tmp_path / name)
    path = tmp_path / "workspace.contract.json"
    payload = json.loads(path.read_text())
    payload["workspace"]["owner"] = owner
    if change_fragments:
        for fragment in payload["fragments"]:
            fragment["owner"] = owner
    path.write_text(json.dumps(payload))
    contract = validate_c4_workspace(tmp_path)
    with pytest.raises(error, match=message):
        assert_current_owner(contract)
