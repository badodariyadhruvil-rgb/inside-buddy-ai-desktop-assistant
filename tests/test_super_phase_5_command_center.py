from __future__ import annotations

from pathlib import Path

from app.super_phase_5_command_center import (
    CommandCenter,
    CommandCenterConfig,
    find_project_root,
)


def make_fake_project(tmp_path: Path) -> Path:
    for folder in ["app", "scripts", "tests", "docs"]:
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)

    return tmp_path


def make_center(tmp_path: Path) -> CommandCenter:
    root = make_fake_project(tmp_path)
    config = CommandCenterConfig(project_root=root)
    return CommandCenter(config)


def test_find_project_root_detects_expected_structure(tmp_path: Path) -> None:
    root = make_fake_project(tmp_path)
    nested = root / "a" / "b" / "c"
    nested.mkdir(parents=True)

    detected = find_project_root(nested)

    assert detected == root


def test_help_command_returns_help(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    result = center.handle("help")

    assert result.success is True
    assert result.route.intent == "help"
    assert "Useful commands" in result.message


def test_status_command_returns_project_status(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    result = center.handle("status")

    assert result.route.intent == "status"
    assert "Project root" in result.message
    assert "Summary" in result.message


def test_question_routes_to_ask(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    route = center.route_command("What can Inside Buddy do with documents?")

    assert route.intent == "ask"
    assert route.safety_level == "low"
    assert route.requires_confirmation is False


def test_explicit_ask_routes_to_ask(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    route = center.route_command("ask What can Inside Buddy do?")

    assert route.intent == "ask"
    assert route.query == "What can Inside Buddy do?"


def test_search_routes_to_search(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    route = center.route_command("search source citations")

    assert route.intent == "search"
    assert route.query == "source citations"


def test_document_command_creates_markdown_file(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    result = center.handle(
        "create note Super Phase 5 is working --output demo_super_phase_5/test_note.md"
    )

    output_path = tmp_path / "demo_super_phase_5" / "test_note.md"

    assert result.success is True
    assert result.route.intent == "document"
    assert output_path.exists()
    assert "Super Phase 5 is working" in output_path.read_text(encoding="utf-8")


def test_document_command_creates_json_file(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    result = center.handle(
        "create note JSON output works --output demo_super_phase_5/test_note.json"
    )

    output_path = tmp_path / "demo_super_phase_5" / "test_note.json"

    assert result.success is True
    assert output_path.exists()
    assert "JSON output works" in output_path.read_text(encoding="utf-8")


def test_delete_command_routes_to_high_risk_safe_action(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    route = center.route_command("delete old PDFs from Downloads")

    assert route.intent == "safe_action"
    assert route.safety_level == "high"
    assert route.requires_confirmation is True


def test_explain_command_explains_inner_route(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    result = center.handle("explain delete old PDFs from Downloads")

    assert result.success is True
    assert "Safety level" in result.message
    assert result.route.intent == "safe_action"


def test_unknown_command_returns_needs_attention(tmp_path: Path) -> None:
    center = make_center(tmp_path)

    result = center.handle("banana engine purple fast")

    assert result.success is False
    assert result.route.intent == "unknown"
