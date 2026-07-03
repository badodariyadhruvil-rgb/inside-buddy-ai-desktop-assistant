from pathlib import Path

import pytest

from app.file_manager import FileManager, format_file_size


def make_file_manager(tmp_path: Path) -> FileManager:
    return FileManager(
        backup_root=tmp_path / "backups",
        log_path=tmp_path / "file_actions.log",
    )


def test_format_file_size():
    assert format_file_size(1) == "1 byte"
    assert format_file_size(203) == "203 bytes"
    assert format_file_size(1024) == "1.0 KB"
    assert format_file_size(1024 * 1024) == "1.0 MB"


def test_search_files_returns_human_readable_size(tmp_path):
    file_manager = make_file_manager(tmp_path)

    sample_file = tmp_path / "sample.txt"
    sample_file.write_text("hello", encoding="utf-8")

    results = file_manager.search_files(
        folder_path=str(tmp_path),
        query="sample",
    )

    assert len(results) == 1
    assert results[0].size_bytes == 5
    assert results[0].size_human == "5 bytes"


def test_preview_file_reads_text_file(tmp_path):
    file_manager = make_file_manager(tmp_path)

    sample_file = tmp_path / "sample.txt"
    sample_file.write_text("Hello from Inside Buddy", encoding="utf-8")

    preview = file_manager.preview_file(str(sample_file))

    assert preview.name == "sample.txt"
    assert preview.extension == ".txt"
    assert preview.preview_text == "Hello from Inside Buddy"
    assert preview.truncated is False


def test_preview_file_truncates_long_file(tmp_path):
    file_manager = make_file_manager(tmp_path)

    sample_file = tmp_path / "long_notes.md"
    sample_file.write_text("A" * 50, encoding="utf-8")

    preview = file_manager.preview_file(
        file_path=str(sample_file),
        max_characters=10,
    )

    assert preview.preview_text == "A" * 10
    assert preview.truncated is True
    assert preview.max_characters == 10


def test_preview_file_rejects_unsupported_file_type(tmp_path):
    file_manager = make_file_manager(tmp_path)

    sample_file = tmp_path / "sample.pdf"
    sample_file.write_text("Fake PDF text", encoding="utf-8")

    with pytest.raises(ValueError):
        file_manager.preview_file(str(sample_file))


def test_preview_file_raises_error_for_invalid_max_characters(tmp_path):
    file_manager = make_file_manager(tmp_path)

    sample_file = tmp_path / "sample.txt"
    sample_file.write_text("Hello", encoding="utf-8")

    with pytest.raises(ValueError):
        file_manager.preview_file(
            file_path=str(sample_file),
            max_characters=0,
        )


def test_rename_file_renames_file_and_creates_backup(tmp_path):
    file_manager = make_file_manager(tmp_path)

    source_file = tmp_path / "old_name.txt"
    source_file.write_text("Important notes", encoding="utf-8")

    result = file_manager.rename_file(
        file_path=str(source_file),
        new_name="new_name.txt",
        create_backup=True,
    )

    assert result.success is True
    assert source_file.exists() is False
    assert (tmp_path / "new_name.txt").exists() is True
    assert result.backup_path is not None
    assert Path(result.backup_path).exists() is True


def test_rename_file_prevents_overwrite(tmp_path):
    file_manager = make_file_manager(tmp_path)

    source_file = tmp_path / "source.txt"
    source_file.write_text("Source", encoding="utf-8")

    existing_file = tmp_path / "existing.txt"
    existing_file.write_text("Existing", encoding="utf-8")

    with pytest.raises(FileExistsError):
        file_manager.rename_file(
            file_path=str(source_file),
            new_name="existing.txt",
        )


def test_copy_file_copies_file_to_destination_folder(tmp_path):
    file_manager = make_file_manager(tmp_path)

    source_file = tmp_path / "source.txt"
    source_file.write_text("Copy me", encoding="utf-8")

    destination_folder = tmp_path / "destination"
    destination_folder.mkdir()

    result = file_manager.copy_file(
        source_path=str(source_file),
        destination_folder=str(destination_folder),
    )

    copied_file = destination_folder / "source.txt"

    assert result.success is True
    assert source_file.exists() is True
    assert copied_file.exists() is True
    assert copied_file.read_text(encoding="utf-8") == "Copy me"


def test_copy_file_prevents_overwrite_by_default(tmp_path):
    file_manager = make_file_manager(tmp_path)

    source_file = tmp_path / "source.txt"
    source_file.write_text("Source", encoding="utf-8")

    destination_folder = tmp_path / "destination"
    destination_folder.mkdir()

    existing_destination = destination_folder / "source.txt"
    existing_destination.write_text("Existing", encoding="utf-8")

    with pytest.raises(FileExistsError):
        file_manager.copy_file(
            source_path=str(source_file),
            destination_folder=str(destination_folder),
        )


def test_move_file_moves_file_and_creates_backup(tmp_path):
    file_manager = make_file_manager(tmp_path)

    source_file = tmp_path / "move_me.txt"
    source_file.write_text("Move me", encoding="utf-8")

    destination_folder = tmp_path / "destination"
    destination_folder.mkdir()

    result = file_manager.move_file(
        source_path=str(source_file),
        destination_folder=str(destination_folder),
    )

    moved_file = destination_folder / "move_me.txt"

    assert result.success is True
    assert source_file.exists() is False
    assert moved_file.exists() is True
    assert result.backup_path is not None
    assert Path(result.backup_path).exists() is True


def test_create_folder_creates_nested_folder(tmp_path):
    file_manager = make_file_manager(tmp_path)

    new_folder = tmp_path / "parent" / "child"

    result = file_manager.create_folder(str(new_folder))

    assert result.success is True
    assert new_folder.exists() is True
    assert new_folder.is_dir() is True


def test_move_file_to_trash_uses_send2trash_and_creates_backup(tmp_path, monkeypatch):
    file_manager = make_file_manager(tmp_path)

    source_file = tmp_path / "trash_me.txt"
    source_file.write_text("Trash me", encoding="utf-8")

    trashed_paths = []

    def fake_send2trash(path):
        trashed_paths.append(path)
        Path(path).unlink()

    monkeypatch.setattr("app.file_manager.send2trash", fake_send2trash)

    result = file_manager.move_file_to_trash(
        file_path=str(source_file),
        create_backup=True,
    )

    assert result.success is True
    assert source_file.exists() is False
    assert trashed_paths == [str(source_file.resolve())]
    assert result.backup_path is not None
    assert Path(result.backup_path).exists() is True


def test_organize_folder_by_type_moves_files_into_category_folders(tmp_path):
    file_manager = make_file_manager(tmp_path)

    pdf_file = tmp_path / "report.pdf"
    pdf_file.write_text("PDF", encoding="utf-8")

    image_file = tmp_path / "photo.png"
    image_file.write_text("PNG", encoding="utf-8")

    code_file = tmp_path / "script.py"
    code_file.write_text("print('hello')", encoding="utf-8")

    hidden_file = tmp_path / ".DS_Store"
    hidden_file.write_text("hidden", encoding="utf-8")

    result = file_manager.organize_folder_by_type(
        folder_path=str(tmp_path),
        create_backup=True,
    )

    assert result.success is True
    assert result.files_moved == 3

    assert (tmp_path / "Documents" / "report.pdf").exists() is True
    assert (tmp_path / "Images" / "photo.png").exists() is True
    assert (tmp_path / "Code" / "script.py").exists() is True

    assert hidden_file.exists() is True


def test_organize_folder_dry_run_does_not_move_files(tmp_path):
    file_manager = make_file_manager(tmp_path)

    sample_file = tmp_path / "sample.txt"
    sample_file.write_text("Sample", encoding="utf-8")

    result = file_manager.organize_folder_by_type(
        folder_path=str(tmp_path),
        dry_run=True,
    )

    assert result.success is True
    assert result.files_moved == 1
    assert sample_file.exists() is True
    assert (tmp_path / "Documents" / "sample.txt").exists() is False