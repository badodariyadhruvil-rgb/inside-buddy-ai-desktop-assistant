from __future__ import annotations

from pathlib import Path

from app.computer_automation import ComputerAutomation


def test_create_folder_creates_nested_folder(tmp_path: Path) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved_scripts")
    target = tmp_path / "one" / "two" / "three"

    result = automation.create_folder(target)

    assert result.success is True
    assert target.exists()
    assert target.is_dir()


def test_launch_website_rejects_unsafe_or_incomplete_url(tmp_path: Path) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved_scripts")

    result = automation.launch_website("example.com")

    assert result.success is False
    assert "http or https" in result.message


def test_organize_folder_by_type_dry_run_does_not_move_files(tmp_path: Path) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved_scripts")
    pdf_file = tmp_path / "notes.pdf"
    image_file = tmp_path / "photo.jpg"
    pdf_file.write_text("PDF content", encoding="utf-8")
    image_file.write_text("image content", encoding="utf-8")

    result = automation.organize_folder_by_type(tmp_path, dry_run=True)

    assert result.success is True
    assert pdf_file.exists()
    assert image_file.exists()
    assert len(result.details["plan"]) == 2


def test_organize_folder_by_type_moves_files(tmp_path: Path) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved_scripts")
    pdf_file = tmp_path / "notes.pdf"
    image_file = tmp_path / "photo.jpg"
    pdf_file.write_text("PDF content", encoding="utf-8")
    image_file.write_text("image content", encoding="utf-8")

    result = automation.organize_folder_by_type(tmp_path, dry_run=False)

    assert result.success is True
    assert not pdf_file.exists()
    assert not image_file.exists()
    assert (tmp_path / "Documents" / "notes.pdf").exists()
    assert (tmp_path / "Images" / "photo.jpg").exists()


def test_empty_trash_requires_exact_confirmation(tmp_path: Path) -> None:
    automation = ComputerAutomation(approved_scripts_dir=tmp_path / "approved_scripts")

    result = automation.empty_trash("yes")

    assert result.success is False
    assert "Safety check failed" in result.message


def test_execute_approved_script_blocks_scripts_outside_approved_folder(tmp_path: Path) -> None:
    approved_scripts = tmp_path / "approved_scripts"
    outside_script = tmp_path / "outside.sh"
    outside_script.write_text("echo blocked", encoding="utf-8")

    automation = ComputerAutomation(approved_scripts_dir=approved_scripts)
    result = automation.execute_approved_script(outside_script)

    assert result.success is False
    assert "blocked" in result.message.lower()


def test_execute_approved_shell_script_runs_successfully(tmp_path: Path) -> None:
    approved_scripts = tmp_path / "approved_scripts"
    approved_scripts.mkdir()
    script = approved_scripts / "hello.sh"
    script.write_text("echo hello-inside-buddy", encoding="utf-8")

    automation = ComputerAutomation(approved_scripts_dir=approved_scripts)
    result = automation.execute_approved_script(script)

    assert result.success is True
    assert result.details["stdout"] == "hello-inside-buddy"
