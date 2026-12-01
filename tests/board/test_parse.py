"""parse_doc reads frontmatter and leaves the body intact."""

from pathlib import Path

import pytest

from cascade.agent.errors import ProviderConfigError
from cascade.board import SchemaError, parse_doc
from cascade.board.parse import parse_text, render_doc
from cascade.board.types import MODEL_PREFERENCE_ROLES, ModelPreference

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_happy_epic() -> None:
    path = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    doc = parse_doc(path)
    assert doc.meta.id == "epic_001"
    assert doc.meta.tier == "epic"
    assert doc.meta.status == "backlog"
    assert doc.meta.parent is None
    assert doc.meta.parent_rev is None
    assert doc.meta.path == path.resolve()
    assert doc.sha is None
    assert "## Intent" in doc.body
    assert "## Amendment log" in doc.body

    again = parse_text(render_doc(doc), doc.meta.path)
    assert again.body == doc.body
    assert again.meta.id == doc.meta.id
    assert again.meta.title == doc.meta.title
    assert again.meta.created == doc.meta.created
    assert again.meta.skills == []
    assert doc.meta.model is None
    assert doc.meta.models is None
    assert doc.meta.provider is None
    rendered = render_doc(doc)
    assert "\nmodel:" not in rendered
    assert "\nmodels:" not in rendered
    assert "\nprovider:" not in rendered


def test_parse_round_trip_with_model_frontmatter() -> None:
    path = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_003_model.md"
    doc = parse_doc(path)
    assert doc.meta.model == "epic-tier-model"
    assert doc.meta.models == {"epic_architect": "role-specific-model"}
    again = parse_text(render_doc(doc), path)
    assert again.meta.model == doc.meta.model
    assert again.meta.models == doc.meta.models
    rendered = render_doc(doc)
    assert "model: epic-tier-model" in rendered
    assert "epic_architect: role-specific-model" in rendered


def test_provider_neutral_preferences_round_trip_in_canonical_role_order() -> None:
    base = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    doc = parse_doc(base)
    doc.meta.model_preferences = {
        "swe": ModelPreference("large", "high"),
        "feature_architect": ModelPreference("medium"),
        "feature_lead": ModelPreference("medium", "low"),
        "epic_architect": ModelPreference("large", "medium"),
        "epic_manager": ModelPreference("small"),
    }
    doc.meta.flex_preference = True

    rendered = render_doc(doc)
    parsed = parse_text(rendered, base)

    assert tuple(parsed.meta.model_preferences or ()) == MODEL_PREFERENCE_ROLES
    assert parsed.meta.model_preferences == doc.meta.model_preferences
    assert parsed.meta.flex_preference is True
    assert parsed.meta.provider is None
    assert parsed.meta.models is None
    assert rendered.index("  epic_manager:") < rendered.index("  swe:")


@pytest.mark.parametrize("reasoning", ["low", "medium", "high", "xhigh", "max", "ultra"])
def test_provider_neutral_preferences_accept_supported_reasoning(
    reasoning: str,
) -> None:
    base = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    doc = parse_doc(base)
    doc.meta.model_preferences = {
        role: ModelPreference("medium", reasoning)  # type: ignore[arg-type]
        for role in MODEL_PREFERENCE_ROLES
    }

    parsed = parse_text(render_doc(doc), base)

    assert parsed.meta.model_preferences == doc.meta.model_preferences


@pytest.mark.parametrize(
    ("preferences", "message"),
    [
        ({}, "missing roles"),
        (
            {
                role: {"size": "medium"}
                for role in (*MODEL_PREFERENCE_ROLES, "reviewer")
            },
            "unsupported roles: reviewer",
        ),
        (
            {
                role: {"size": "xlarge" if role == "swe" else "medium"}
                for role in MODEL_PREFERENCE_ROLES
            },
            "model_preferences.swe.size",
        ),
        (
            {
                role: {
                    "size": "medium",
                    **({"reasoning": "thorough"} if role == "swe" else {}),
                }
                for role in MODEL_PREFERENCE_ROLES
            },
            "model_preferences.swe.reasoning",
        ),
    ],
)
def test_provider_neutral_preferences_reject_malformed_maps(
    preferences: object, message: str
) -> None:
    base = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    rendered = render_doc(parse_doc(base))
    frontmatter, body = rendered.split("---", 2)[1:]
    import yaml

    injected = frontmatter + yaml.safe_dump(
        {"model_preferences": preferences}, sort_keys=False
    )
    with pytest.raises(SchemaError, match=message):
        parse_text(f"---{injected}---{body}", base)


@pytest.mark.parametrize("field,value", [("size", []), ("size", {}), ("reasoning", []), ("reasoning", {})])
def test_provider_neutral_preferences_reject_unhashable_values(field, value):
    from cascade.board.parse import parse_model_preferences
    preferences = {role: {"size": "medium"} for role in MODEL_PREFERENCE_ROLES}
    preferences["swe"][field] = value
    with pytest.raises(SchemaError, match=f"model_preferences.swe.{field}"):
        parse_model_preferences(preferences)


def test_legacy_concrete_selection_remains_distinct_from_preferences() -> None:
    path = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_003_model.md"
    doc = parse_doc(path)
    assert doc.meta.models == {"epic_architect": "role-specific-model"}
    assert doc.meta.model_preferences is None
    assert doc.meta.flex_preference is None
    assert "model_preferences:" not in render_doc(doc)


def test_empty_models_mapping_round_trips_as_omitted() -> None:
    base = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    doc = parse_doc(base)
    rendered = render_doc(doc)
    parts = rendered.split("---", 2)
    fm = parts[1].rstrip("\n")
    body = parts[2] if len(parts) > 2 else doc.body
    text = f"---\n{fm}\nmodels: {{}}\n---\n{body}"
    parsed = parse_text(text, base)
    assert parsed.meta.models is None
    assert "\nmodels:" not in render_doc(parsed)


def test_parse_round_trip_with_provider_frontmatter() -> None:
    base = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    doc = parse_doc(base)
    rendered = render_doc(doc)
    parts = rendered.split("---", 2)
    fm = parts[1].rstrip("\n")
    body = parts[2] if len(parts) > 2 else doc.body
    text = f"---\n{fm}\nprovider: claude\n---\n{body}"
    parsed = parse_text(text, base)
    assert parsed.meta.provider == "claude"
    again = parse_text(render_doc(parsed), base)
    assert again.meta.provider == "claude"
    assert "provider: claude" in render_doc(parsed)


def test_invalid_provider_frontmatter_raises() -> None:
    base = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    doc = parse_doc(base)

    def with_extra(yaml_line: str) -> str:
        rendered = render_doc(doc)
        parts = rendered.split("---", 2)
        fm = parts[1].rstrip("\n")
        body = parts[2] if len(parts) > 2 else doc.body
        return f"---\n{fm}\n{yaml_line}\n---\n{body}"

    with pytest.raises(SchemaError, match="provider must be a non-blank string"):
        parse_text(with_extra("provider: ''"), base)

    with pytest.raises(ProviderConfigError, match="unknown provider"):
        parse_text(with_extra("provider: unknown-vendor"), base)


def test_invalid_model_frontmatter_raises() -> None:
    base = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    doc = parse_doc(base)

    def with_extra(yaml_line: str) -> str:
        rendered = render_doc(doc)
        parts = rendered.split("---", 2)
        fm = parts[1].rstrip("\n")
        body = parts[2] if len(parts) > 2 else doc.body
        return f"---\n{fm}\n{yaml_line}\n---\n{body}"

    with pytest.raises(SchemaError, match="model must be a non-blank string"):
        parse_text(with_extra("model: ''"), base)

    with pytest.raises(SchemaError, match="model must be a non-blank string"):
        parse_text(with_extra("model: 1"), base)

    with pytest.raises(SchemaError, match="models must be a mapping"):
        parse_text(with_extra("models: []"), base)

    with pytest.raises(SchemaError, match="non-blank string"):
        parse_text(with_extra("models:\n  epic_manager: '  '"), base)


def test_feature_cites_optional_parse_round_trip_and_unknown_keys() -> None:
    base = FIXTURES / "docs" / "features" / "1_backlog" / "feat_001_ok.md"
    doc = parse_doc(base)
    assert doc.meta.cites == []

    def with_extra(yaml_lines: str) -> str:
        rendered = render_doc(doc)
        parts = rendered.split("---", 2)
        fm = parts[1].rstrip("\n")
        body = parts[2] if len(parts) > 2 else doc.body
        return f"---\n{fm}\n{yaml_lines}\n---\n{body}"

    text = with_extra(
        "cites:\n"
        "  - epic_002#intent\n"
        "  - epic_002#cross-module-constraints\n"
        "future_field: ignored"
    )
    parsed = parse_text(text, base)
    assert parsed.meta.cites == [
        "epic_002#intent",
        "epic_002#cross-module-constraints",
    ]
    again = parse_text(render_doc(parsed), base)
    assert again.meta.cites == parsed.meta.cites
    rendered = render_doc(parsed)
    assert "epic_002#intent" in rendered
    assert "future_field" not in rendered


def test_missing_frontmatter_raises() -> None:
    with pytest.raises(SchemaError):
        parse_doc(FIXTURES / "bad_no_frontmatter.md")


def test_invalid_yaml_raises() -> None:
    with pytest.raises(SchemaError):
        parse_doc(FIXTURES / "bad_yaml.md")


@pytest.mark.parametrize("loader_name", ["SafeLoader", "CSafeLoader"])
def test_safe_loader_compatibility_and_object_rejection(monkeypatch, loader_name):
    import yaml
    import cascade.board.parse as parser

    loader = getattr(yaml, loader_name, None)
    if loader is None:
        pytest.skip("libyaml unavailable")
    path = FIXTURES / "docs" / "epics" / "1_backlog" / "epic_001_ok.md"
    text = path.read_text()
    monkeypatch.setattr(parser, "_SAFE_LOADER", yaml.SafeLoader)
    expected = parser.parse_text(text, path)
    monkeypatch.setattr(parser, "_SAFE_LOADER", loader)
    actual = parser.parse_text(text, path)
    assert actual == expected
    assert parser.parse_text(parser.render_doc(actual), path).meta == actual.meta
    hostile = text.replace(
        "title:",
        "title: !!python/object/apply:os.system [echo unsafe]\nignored_title:",
        1,
    )
    with pytest.raises(SchemaError):
        parser.parse_text(hostile, path)
