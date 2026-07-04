from __future__ import annotations

from pathlib import Path

from app.computer_automation_menu import (
    ask_path,
    print_automation_result,
    run_computer_automation_menu,
)
from app.computer_automation import AutomationResult


def test_computer_automation_menu_function_is_importable() -> None:
    assert callable(run_computer_automation_menu)


def test_print_automation_result_function_is_importable() -> None:
    assert callable(print_automation_result)


def test_ask_path_expands_user_input(monkeypatch) -> None:
    monkeypatch.setattr("builtins.input", lambda prompt: "~/inside-buddy-demo")

    result = ask_path("Path: ")

    assert isinstance(result, Path)
    assert str(result).startswith(str(Path.home()))


def test_print_automation_result_outputs_message(capsys) -> None:
    result = AutomationResult(
        success=True,
        action="test_action",
        message="Everything worked",
        details={"sample": "value"},
    )

    print_automation_result(result)

    output = capsys.readouterr().out

    assert "[SUCCESS]" in output
    assert "Everything worked" in output
    assert "sample" in output
