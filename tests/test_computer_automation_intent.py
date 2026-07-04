from __future__ import annotations

from pathlib import Path

from app.automation_history import AutomationHistory
from app.computer_automation import AutomationResult, ComputerAutomation
from app.computer_automation_intent import (
    execute_automation_command,
    parse_automation_command,
)


def test_parse_open_application_command() -> None:
    command = parse_automation_command("open calculator")

    assert command is not None
    assert command.action == "open_application"
    assert command.args["app_name"] == "calculator"


def test_parse_launch_website_command() -> None:
    command = parse_automation_command("launch https://www.google.com")

    assert command is not None
    assert command.action == "launch_website"
    assert command.args["url"] == "https://www.google.com"


def test_parse_create_desktop_folder_command() -> None:
    command = parse_automation_command("create a folder on desktop called invoices")

    assert command is not None
    assert command.action == "create_folder"
    assert str(command.args["folder_path"]).endswith("Desktop/invoices")


def test_parse_volume_command() -> None:
    command = parse_automation_command("set volume to 40")

    assert command is not None
    assert command.action == "set_system_volume"
    assert command.args["percent"] == 40


def test_parse_organize_dry_run_command() -> None:
    command = parse_automation_command("organize ~/Downloads dry run")

    assert command is not None
    assert command.action == "organize_folder_by_type"
    assert command.args["folder_path"] == "~/Downloads"
    assert command.args["dry_run"] is True


def test_parse_empty_trash_requires_confirmation() -> None:
    command = parse_automation_command("empty trash")

    assert command is not None
    assert command.action == "empty_trash"
    assert command.requires_confirmation is True
    assert command.confirmation_phrase == "EMPTY TRASH"


def test_execute_command_blocks_without_confirmation(tmp_path: Path) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved")
    command = parse_automation_command("empty trash")

    assert command is not None

    result = execute_automation_command(
        automation=automation,
        command=command,
        confirmation="wrong",
    )

    assert result.success is False
    assert "Safety check failed" in result.message


def test_execute_command_records_history(tmp_path: Path, monkeypatch) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved")
    history = AutomationHistory(tmp_path / "history.jsonl")

    def fake_create_folder(folder_path: str) -> AutomationResult:
        return AutomationResult(True, "create_folder", "fake created", {"path": folder_path})

    monkeypatch.setattr(automation, "create_folder", fake_create_folder)

    command = parse_automation_command("create folder demo")
    assert command is not None

    result = execute_automation_command(
        automation=automation,
        command=command,
        history=history,
        user_command="create folder demo",
    )

    entries = history.read_recent()

    assert result.success is True
    assert len(entries) == 1
    assert entries[0].user_command == "create folder demo"


def test_unknown_command_returns_none() -> None:
    command = parse_automation_command("please do something random")

    assert command is None
