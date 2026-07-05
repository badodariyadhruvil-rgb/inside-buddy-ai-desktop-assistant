from pathlib import Path

from app.super_phase_3_action_executor import SafeActionExecutor


def test_search_finds_matching_files(tmp_path: Path) -> None:
    (tmp_path / "notes.pdf").write_text("demo", encoding="utf-8")
    (tmp_path / "image.png").write_text("demo", encoding="utf-8")

    executor = SafeActionExecutor(tmp_path)
    result = executor.execute("find pdf")

    assert result.success()
    assert result.plan.summary == "Found 1 matching file(s)."
    assert result.plan.steps[0].source == "notes.pdf"
    assert result.plan.steps[0].will_change_files is False


def test_copy_is_dry_run_until_apply(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    executor = SafeActionExecutor(tmp_path)

    dry_result = executor.execute("copy a.txt to backup/a.txt")

    assert dry_result.success()
    assert not (tmp_path / "backup" / "a.txt").exists()

    applied_result = executor.execute("copy a.txt to backup/a.txt", apply=True)

    assert applied_result.success()
    assert (tmp_path / "backup" / "a.txt").read_text(encoding="utf-8") == "hello"


def test_move_file_with_apply(tmp_path: Path) -> None:
    (tmp_path / "old.txt").write_text("hello", encoding="utf-8")
    executor = SafeActionExecutor(tmp_path)

    result = executor.execute("move old.txt to folder/new.txt", apply=True)

    assert result.success()
    assert not (tmp_path / "old.txt").exists()
    assert (tmp_path / "folder" / "new.txt").read_text(encoding="utf-8") == "hello"


def test_rename_keeps_same_folder_when_destination_is_name_only(tmp_path: Path) -> None:
    (tmp_path / "draft.txt").write_text("hello", encoding="utf-8")
    executor = SafeActionExecutor(tmp_path)

    result = executor.execute("rename draft.txt to final.txt", apply=True)

    assert result.success()
    assert not (tmp_path / "draft.txt").exists()
    assert (tmp_path / "final.txt").exists()


def test_safe_delete_moves_to_backup_not_permanent_delete(tmp_path: Path) -> None:
    (tmp_path / "remove_me.txt").write_text("important", encoding="utf-8")
    executor = SafeActionExecutor(tmp_path)

    result = executor.execute("delete remove_me.txt", apply=True)

    assert result.success()
    assert not (tmp_path / "remove_me.txt").exists()

    backup_files = list(
        (tmp_path / ".inside_buddy_backups" / "super_phase_3_safe_delete").rglob("remove_me.txt")
    )

    assert len(backup_files) == 1
    assert backup_files[0].read_text(encoding="utf-8") == "important"


def test_organize_folder_moves_files_by_type(tmp_path: Path) -> None:
    messy = tmp_path / "messy"
    messy.mkdir()

    (messy / "photo.png").write_text("image", encoding="utf-8")
    (messy / "report.pdf").write_text("pdf", encoding="utf-8")

    executor = SafeActionExecutor(tmp_path)
    result = executor.execute("organize folder messy", apply=True)

    assert result.success()
    assert (messy / "Images" / "photo.png").exists()
    assert (messy / "PDFs" / "report.pdf").exists()


def test_create_folder(tmp_path: Path) -> None:
    executor = SafeActionExecutor(tmp_path)

    result = executor.execute("create folder project_notes", apply=True)

    assert result.success()
    assert (tmp_path / "project_notes").is_dir()


def test_path_escape_is_blocked(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    executor = SafeActionExecutor(tmp_path)

    plan = executor.create_plan("copy a.txt to ../outside.txt")

    assert plan.safe_to_apply is False
    assert "escapes the selected root" in plan.warnings[0]
