from __future__ import annotations

import json
from pathlib import Path

from app.system_health import (
    HealthReport,
    InsideBuddyHealthChecker,
    RuntimeBackupManager,
)


def create_minimal_project(root: Path) -> None:
    (root / "app").mkdir()
    (root / "tests").mkdir()
    (root / "scripts").mkdir()
    (root / "docs").mkdir()

    (root / "app" / "__init__.py").write_text("", encoding="utf-8")
    (root / "requirements.txt").write_text("pytest\n", encoding="utf-8")

    (root / ".gitignore").write_text(
        ".inside_buddy_data/\n.inside_buddy_memory/\n.inside_buddy_backups/\n",
        encoding="utf-8",
    )


def test_health_report_overall_status_uses_worst_item(tmp_path: Path) -> None:
    report = HealthReport(project_root=tmp_path, created_at="now")

    report.add("one", "PASS", "ok")
    report.add("two", "WARN", "careful")
    report.add("three", "FAIL", "broken")

    assert report.overall_status == "FAIL"
    assert report.status_counts() == {"PASS": 1, "WARN": 1, "FAIL": 1}
    assert "Overall status: **FAIL**" in report.to_markdown()


def test_health_checker_passes_required_paths_for_minimal_project(
    tmp_path: Path,
) -> None:
    create_minimal_project(tmp_path)

    checker = InsideBuddyHealthChecker(tmp_path)
    report = HealthReport(project_root=tmp_path, created_at="now")

    checker.check_required_paths(report)
    checker.check_runtime_data_policy(report)

    assert [item.status for item in report.items] == ["PASS", "PASS"]


def test_health_checker_detects_missing_required_paths(tmp_path: Path) -> None:
    checker = InsideBuddyHealthChecker(tmp_path)
    report = HealthReport(project_root=tmp_path, created_at="now")

    checker.check_required_paths(report)

    assert report.items[0].status == "FAIL"
    assert "app" in report.items[0].details["missing"]


def test_runtime_backup_creates_manifest_and_copies_runtime_data(
    tmp_path: Path,
) -> None:
    create_minimal_project(tmp_path)

    memory_folder = tmp_path / ".inside_buddy_memory"
    memory_folder.mkdir()
    (memory_folder / "memory.json").write_text(
        '{"hello": "world"}',
        encoding="utf-8",
    )

    manager = RuntimeBackupManager(tmp_path)
    result = manager.create_backup(label="test backup")

    assert result.backup_folder.exists()
    assert result.manifest_path.exists()
    assert (result.backup_folder / ".inside_buddy_memory" / "memory.json").exists()
    assert result.backup_name.endswith("test_backup")

    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))

    assert manifest["backup_name"] == result.backup_name
    assert manifest["created_items"][0]["source"] == ".inside_buddy_memory"


def test_runtime_backup_skips_missing_default_runtime_folders(
    tmp_path: Path,
) -> None:
    create_minimal_project(tmp_path)

    manager = RuntimeBackupManager(tmp_path)
    result = manager.create_backup(label="empty")

    assert result.created_items == []
    assert ".inside_buddy_data does not exist" in result.skipped_items
    assert ".inside_buddy_memory does not exist" in result.skipped_items


def test_restore_backup_without_overwrite_skips_existing_destination(
    tmp_path: Path,
) -> None:
    create_minimal_project(tmp_path)

    data_folder = tmp_path / ".inside_buddy_data"
    data_folder.mkdir()
    (data_folder / "state.txt").write_text("old", encoding="utf-8")

    manager = RuntimeBackupManager(tmp_path)
    backup = manager.create_backup(label="restore-safe")

    (data_folder / "state.txt").write_text("new", encoding="utf-8")

    result = manager.restore_backup(backup.backup_name, overwrite=False)

    assert result.restored_items == []
    assert result.skipped_items == [
        ".inside_buddy_data already exists; use overwrite to replace it"
    ]
    assert (data_folder / "state.txt").read_text(encoding="utf-8") == "new"


def test_restore_backup_with_overwrite_moves_current_data_to_safety_backup(
    tmp_path: Path,
) -> None:
    create_minimal_project(tmp_path)

    data_folder = tmp_path / ".inside_buddy_data"
    data_folder.mkdir()
    (data_folder / "state.txt").write_text("old", encoding="utf-8")

    manager = RuntimeBackupManager(tmp_path)
    backup = manager.create_backup(label="restore-overwrite")

    (data_folder / "state.txt").write_text("new", encoding="utf-8")

    result = manager.restore_backup(backup.backup_name, overwrite=True)

    assert result.restored_items == [".inside_buddy_data"]
    assert result.safety_backup_folder is not None

    assert (data_folder / "state.txt").read_text(encoding="utf-8") == "old"

    safety_file = result.safety_backup_folder / ".inside_buddy_data" / "state.txt"
    assert safety_file.read_text(encoding="utf-8") == "new"


def test_backup_manager_rejects_paths_outside_project(tmp_path: Path) -> None:
    create_minimal_project(tmp_path)

    manager = RuntimeBackupManager(tmp_path)

    try:
        manager.create_backup(include_paths=["../outside"])
    except ValueError as exc:
        assert "escapes project root" in str(exc)
    else:
        raise AssertionError("Expected ValueError for unsafe path")
