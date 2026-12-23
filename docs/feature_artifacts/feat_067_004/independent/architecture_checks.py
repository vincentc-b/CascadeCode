"""Check candidate source anchors and reject stale source/ownership in scratch."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from cascade.workspace import C4SourceError, validate_c4_workspace
from cascade.war_room.architecture_routes import ArchitectureHTTPError, _require_pinned_source_symbol

ROOT = Path(__file__).resolve().parents[4]
MODEL = ROOT / "architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5"
model_text = (MODEL / "model.dsl").read_text()
contract = validate_c4_workspace(MODEL)
by_id = {element.semantic_id: element for element in contract.elements}
anchors = {
    "dashboard.board-load-failure", "dashboard.board-load-success", "dashboard.board-refresh-host",
    "dashboard.plan-dependency-mount", "dashboard.dependency-feedback", "dashboard.dependency-settle",
    "dashboard.dependency-reconcile", "dashboard.dependency-read", "dashboard.dependency-retire",
    "dashboard.plan-readiness-update", "dashboard.document-read", "dashboard.document-serialize",
    "architecture-browser.snapshot-load", "architecture-browser.target-detail", "architecture-browser.document-open",
    "code-review-pair", "http.dependency-ping", "http.dependency-approval",
}
rows = []
for anchor in sorted(anchors):
    entry = by_id["element.code." + anchor]
    block = model_text.split(entry.dsl_identifier + " = element", 1)[1].split("\n}\n", 1)[0]
    path = re.search(r'"cascade.sourcePath" "([^"]+)"', block)[1]
    symbol = re.search(r'"cascade.sourceSymbol" "([^"]+)"', block)[1]
    parent = re.search(r'"cascade.parent" "([^"]+)"', block)[1]
    source = (ROOT / path).read_bytes()
    _require_pinned_source_symbol(source, path, symbol)
    rows.append({"semantic": entry.semantic_id, "path": path, "symbol": symbol, "owner": parent,
                 "sha256": hashlib.sha256(source).hexdigest()})

negative = []
for name in ("dashboard.dependency-reconcile", "architecture-browser.snapshot-load", "dashboard.plan-dependency-mount"):
    row = next(row for row in rows if row["semantic"] == "element.code." + name)
    source = (ROOT / row["path"]).read_bytes()
    declaration = re.compile(rb"(?m)^\s*(?:async\s+)?function\s+" + row["symbol"].encode() + rb"\s*\(")
    assert len(declaration.findall(source)) == 1
    for mutation, replacement in (("rename", b"function obsoleteDeclaration("), ("delete", b"")):
        changed = declaration.sub(replacement, source, count=1)
        try:
            _require_pinned_source_symbol(changed, row["path"], row["symbol"])
        except ArchitectureHTTPError as error:
            assert "pinned source declaration is unavailable" in str(error)
            negative.append({"symbol": row["symbol"], "mutation": mutation, "diagnostic": str(error)})
        else:
            raise AssertionError("stale source accepted")
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        for file in ("workspace.dsl", "model.dsl", "views.dsl", "workspace.contract.json"):
            shutil.copy2(MODEL / file, scratch / file)
        entry = by_id[row["semantic"]]
        before, after = model_text.split(entry.dsl_identifier + " = element", 1)
        changed = after.replace(f'"cascade.parent" "{row["owner"]}"',
                                '"cascade.parent" "element.component.board"', 1)
        (scratch / "model.dsl").write_text(before + entry.dsl_identifier + " = element" + changed)
        try:
            validate_c4_workspace(scratch)
        except C4SourceError as error:
            assert "owning component" in str(error), error
            negative.append({"symbol": row["symbol"], "mutation": "owner", "diagnostic": str(error)})
        else:
            raise AssertionError("changed owner accepted")

Path(sys.argv[1]).write_text(json.dumps({
    "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    "counts": {"elements": len(contract.elements), "relationships": len(contract.relationships), "views": len(contract.views)},
    "anchors": rows, "negative": negative,
}, indent=2) + "\n")
