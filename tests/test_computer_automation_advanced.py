from __future__ import annotations

from pathlib import Path
from subprocess import CompletedProcess

from app.computer_automation import ComputerAutomation


def test_get_battery_status_uses_pmset(tmp_path: Path, monkeypatch) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved")

    def fake_run_command(command, timeout_seconds=30):
        assert command == ["pmset", "-g", "batt"]
        return CompletedProcess(command, 0, stdout="Battery Power; 80%", stderr="")

    monkeypatch.setattr(automation, "_run_command", fake_run_command)

    result = automation.get_battery_status()

    assert result.success is True
    assert "80%" in result.details["battery_status"]


def test_get_system_volume_uses_osascript(tmp_path: Path, monkeypatch) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved")

    def fake_run_command(command, timeout_seconds=30):
        assert command == ["osascript", "-e", "output volume of (get volume settings)"]
        return CompletedProcess(command, 0, stdout="42\n", stderr="")

    monkeypatch.setattr(automation, "_run_command", fake_run_command)

    result = automation.get_system_volume()

    assert result.success is True
    assert result.details["volume"] == "42"


def test_mute_and_unmute_volume(tmp_path: Path, monkeypatch) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved")
    commands = []

    def fake_run_command(command, timeout_seconds=30):
        commands.append(command)
        return CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(automation, "_run_command", fake_run_command)

    mute_result = automation.mute_system_volume()
    unmute_result = automation.unmute_system_volume()

    assert mute_result.success is True
    assert unmute_result.success is True
    assert commands[0] == ["osascript", "-e", "set volume output muted true"]
    assert commands[1] == ["osascript", "-e", "set volume output muted false"]


def test_sleep_display_command(tmp_path: Path, monkeypatch) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved")

    def fake_run_command(command, timeout_seconds=30):
        assert command == ["pmset", "displaysleepnow"]
        return CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(automation, "_run_command", fake_run_command)

    result = automation.sleep_display()

    assert result.success is True


def test_open_folder_rejects_missing_folder(tmp_path: Path) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved")

    result = automation.open_folder(tmp_path / "missing")

    assert result.success is False
    assert "Folder does not exist" in result.message
