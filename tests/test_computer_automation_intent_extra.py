from __future__ import annotations

from app.computer_automation_intent import parse_automation_command


def test_parse_get_volume_command() -> None:
    command = parse_automation_command("get volume")

    assert command is not None
    assert command.action == "get_system_volume"


def test_parse_mute_command() -> None:
    command = parse_automation_command("mute volume")

    assert command is not None
    assert command.action == "mute_system_volume"


def test_parse_unmute_command() -> None:
    command = parse_automation_command("unmute volume")

    assert command is not None
    assert command.action == "unmute_system_volume"


def test_parse_battery_command() -> None:
    command = parse_automation_command("battery status")

    assert command is not None
    assert command.action == "get_battery_status"


def test_parse_sleep_display_requires_confirmation() -> None:
    command = parse_automation_command("sleep display")

    assert command is not None
    assert command.action == "sleep_display"
    assert command.requires_confirmation is True
    assert command.confirmation_phrase == "SLEEP DISPLAY"


def test_parse_open_folder_command() -> None:
    command = parse_automation_command("open folder ~/Downloads")

    assert command is not None
    assert command.action == "open_folder"
    assert command.args["folder_path"] == "~/Downloads"
