"""Provider-neutral brief preference validation and reload coverage."""

from __future__ import annotations

from pathlib import Path

import pytest

from cascade.board.parse import render_doc
from cascade.brief_stack import brief_selection_from_meta
from cascade.briefs import build_brief_doc, brief_template, validate_brief
from tests.support import make_repo


def _preferences() -> dict[str, dict[str, str]]:
    return {
        "epic_manager": {"size": "large", "reasoning": "high"},
        "epic_architect": {"size": "large", "reasoning": "xhigh"},
        "feature_lead": {"size": "medium"},
        "feature_architect": {"size": "large", "reasoning": "high"},
        "swe": {"size": "small", "reasoning": "low"},
    }


def _request(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "title": "Search experience",
        "intent": "Help operators find active work.",
        "success_criteria": "Search returns matching epics and features.",
        "constraints": "No hosted index.",
        "model_preferences": _preferences(),
        "flex_preference": True,
    }
    payload.update(overrides)
    return payload


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda value: value.pop("swe"), "missing roles: swe"),
        (lambda value: value.update({"reviewer": {"size": "small"}}), "unsupported roles: reviewer"),
        (lambda value: value["swe"].update({"size": "giant"}), "size must be"),
        (lambda value: value["swe"].update({"reasoning": "turbo"}), "reasoning must be"),
    ],
)
def test_validate_brief_rejects_malformed_preferences_before_persistence(
    tmp_path: Path, mutate, message: str
) -> None:
    preferences = _preferences()
    mutate(preferences)
    with pytest.raises(ValueError, match=message):
        validate_brief(_request(model_preferences=preferences), root=tmp_path)


def test_build_and_reload_brief_preferences_without_provider_inventory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "cascade.briefs.get_provider_inventory",
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError("provider discovery")),
    )
    root = make_repo(tmp_path, git=False)
    request = validate_brief(_request(), root=root)
    path = root / "docs/epics/1_backlog/epic_010_saved.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = build_brief_doc(request, "epic_010", path)
    path.write_text(render_doc(doc), encoding="utf-8")

    payload = brief_template(root, epic_id="epic_010")
    assert payload["saved"] == brief_selection_from_meta(doc.meta)
    assert payload["saved"]["model_preferences"] == _preferences()
    assert payload["saved"]["flex_preference"] is True
    assert "provider" not in payload
    assert "models" not in payload
