"""The brief editor preserves the identity and untouched content of a brief."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from cascade.board.types import ModelPreference, WorkDoc, WorkMeta
from cascade.brief_edit import (
    BriefEditRequest,
    BriefEditSource,
    brief_edit_unchanged,
    load_brief_edit,
    render_brief_edit,
    validate_brief_edit,
)


def test_edit_preserves_identity_metadata_and_unrelated_sections() -> None:
    path = Path("docs/epics/1_backlog/epic_999_example.md")
    original = WorkDoc(
        meta=WorkMeta(
            id="epic_999",
            title="Original title",
            tier="epic",
            status="backlog",
            parent=None,
            children=[],
            depends_on=[],
            owners=["epic_manager"],
            skills=[],
            parent_rev=None,
            created=date(2026, 10, 1),
            updated=date(2026, 10, 2),
            path=path,
            provider="codex",
            flex_mode=True,
            models={"epic_manager": "model-a"},
            reasoning={"epic_manager": "high"},
        ),
        body=(
            "# Original title\n\n"
            "## Intent\n\nOld intent.\n\n"
            "## Success criteria\n\nOld criterion.\n\n"
            "## Cross-module constraints\n\nOld constraint.\n\n"
            "## Custom notes\n\nKeep this exact note.\n"
        ),
        sha="source-revision",
    )
    loaded = load_brief_edit(original)
    assert loaded["source"] == BriefEditSource("epic_999", path, "source-revision")
    assert loaded["intent"] == "Old intent."
    assert loaded["success_criteria"] == "Old criterion."
    assert loaded["constraints"] == "Old constraint."

    edit = BriefEditRequest(
        title="Revised title",
        intent="New intent.",
        success_criteria="New criterion.",
        constraints="New constraint.",
        provider="codex",
        models={"epic_manager": "model-b"},
        reasoning={},
        cleared_reasoning=frozenset({"epic_manager"}),
        source=loaded["source"],
        original=original,
        flex_mode=False,
    )
    changed = render_brief_edit(edit)
    assert changed.meta.id == original.meta.id
    assert changed.meta.path == path
    assert changed.meta.created == original.meta.created
    assert changed.meta.status == "backlog"
    assert changed.meta.title == "Revised title"
    assert changed.meta.reasoning is None
    assert loaded["flex_mode"] is True
    assert changed.meta.flex_mode is False
    from cascade.board.parse import parse_text, render_doc
    assert parse_text(render_doc(changed), path).meta.flex_mode is False
    assert changed.body.startswith("# Revised title\n")
    assert "New intent." in changed.body
    assert "New criterion." in changed.body
    assert "New constraint." in changed.body
    assert "## Custom notes\n\nKeep this exact note.\n" in changed.body
    assert brief_edit_unchanged(edit) is False

    same = BriefEditRequest(
        title=original.meta.title,
        intent=loaded["intent"],
        success_criteria=loaded["success_criteria"],
        constraints=loaded["constraints"],
        provider="codex",
        models={"epic_manager": "model-a"},
        reasoning={"epic_manager": "high"},
        cleared_reasoning=frozenset(),
        source=loaded["source"],
        original=original,
        flex_mode=True,
    )
    assert brief_edit_unchanged(same) is True

    revised_notes = render_brief_edit(
        replace(edit, additional_markdown="## Custom notes\n\nRevised note.")
    )
    assert "## Custom notes\n\nRevised note." in revised_notes.body
    assert "Keep this exact note." not in revised_notes.body


def test_neutral_edit_revalidates_preferences_without_provider_discovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = Path("docs/epics/1_backlog/epic_998_neutral.md")
    preferences = {
        "epic_manager": ModelPreference("large", "high"),
        "epic_architect": ModelPreference("large", "high"),
        "feature_lead": ModelPreference("medium"),
        "feature_architect": ModelPreference("large", "xhigh"),
        "swe": ModelPreference("medium", "medium"),
    }
    original = WorkDoc(
        meta=WorkMeta(
            id="epic_998", title="Neutral", tier="epic", status="backlog",
            parent=None, children=[], depends_on=[], owners=["epic_manager"], skills=[],
            parent_rev=None, created=date(2026, 12, 1), updated=date(2026, 12, 1),
            path=path, model_preferences=preferences, flex_preference=True,
        ),
        body=(
            "# Neutral\n\n## Intent\n\nIntent.\n\n## Success criteria\n\nDone.\n\n"
            "## Cross-module constraints\n\nNone.\n\n## Macro-architecture\n\n_(none)_\n\n"
            "## Core dependencies\n\n_(none)_\n\n## Feature breakdown\n\n_(none)_\n\n"
            "## Open questions\n\n_(none)_\n\n## Decision log\n\n_(none)_\n\n"
            "## Amendment log\n\n_(none)_\n"
        ),
        sha="neutral-revision",
    )
    monkeypatch.setattr(
        "cascade.brief_edit.get_provider_inventory",
        lambda: (_ for _ in ()).throw(AssertionError("provider discovery")),
    )
    payload = load_brief_edit(original)
    assert "provider" not in payload
    assert "models" not in payload
    payload.update({
        "title": "Neutral edited", "intent": "New intent.",
        "success_criteria": "Still done.", "constraints": "None.",
        "flex_preference": False,
    })
    edit = validate_brief_edit(payload, original, root=tmp_path)
    changed = render_brief_edit(edit)
    assert changed.meta.provider is None
    assert changed.meta.models is None
    assert changed.meta.model_preferences == preferences
    assert changed.meta.flex_preference is False

    malformed = dict(payload)
    malformed["model_preferences"] = dict(payload["model_preferences"])
    malformed["model_preferences"].pop("swe")
    with pytest.raises(ValueError, match="missing roles: swe"):
        validate_brief_edit(malformed, original, root=tmp_path)
