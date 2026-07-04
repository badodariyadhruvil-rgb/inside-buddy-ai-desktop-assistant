from __future__ import annotations

import sys
from pathlib import Path

from app.desktop_actions import (
    DesktopAction,
    build_default_actions,
    build_terminal_shell_command,
    format_action_result,
    format_command,
    resolve_project_root,
    run_desktop_action,
)


def test_resolve_project_root_from_project_file() -> None:
    root = resolve_project_root(Path("app/desktop_actions.py"))

    assert (root / "requirements.txt").exists()
    assert (root / "app").is_dir()


def test_build_default_actions_contains_expected_actions() -> None:
    actions = build_default_actions()
    keys = {action.key for action in actions}

    assert "health" in keys
    assert "tests" in keys
    assert "git_status" in keys
    assert "python_version" in keys
    assert "project_tree" in keys


def test_default_actions_use_current_python_for_python_commands() -> None:
    actions = build_default_actions()
    python_based_actions = [
        action for action in actions if action.command and action.command[0] == sys.executable
    ]

    assert python_based_actions
    assert all(action.command[0] == sys.executable for action in python_based_actions)


def test_run_desktop_action_success() -> None:
    action = DesktopAction(
        key="hello",
        title="Hello",
        description="Print hello",
        command=(sys.executable, "-c", "print('hello from desktop action')"),
    )

    result = run_desktop_action(action)

    assert result.succeeded
    assert result.return_code == 0
    assert "hello from desktop action" in result.stdout


def test_run_desktop_action_failure() -> None:
    action = DesktopAction(
        key="fail",
        title="Fail",
        description="Return a failure code",
        command=(
            sys.executable,
            "-c",
            "import sys; print('bad thing', file=sys.stderr); sys.exit(3)",
        ),
    )

    result = run_desktop_action(action)

    assert not result.succeeded
    assert result.return_code == 3
    assert "bad thing" in result.stderr


def test_format_command_quotes_spaces() -> None:
    command = ("python", "some file.py", "hello world")
    formatted = format_command(command)

    assert "python" in formatted
    assert "'some file.py'" in formatted
    assert "'hello world'" in formatted


def test_format_action_result_contains_status_and_output() -> None:
    action = DesktopAction(
        key="sample",
        title="Sample",
        description="Sample action",
        command=(sys.executable, "-c", "print('sample output')"),
    )

    result = run_desktop_action(action)
    formatted = format_action_result(result)

    assert "Action: sample" in formatted
    assert "Status: PASS" in formatted
    assert "sample output" in formatted


def test_build_terminal_shell_command_points_to_main_app() -> None:
    command = build_terminal_shell_command()

    assert "python app/main.py" in command
    assert "source .venv/bin/activate" in command
    assert "cd " in command
