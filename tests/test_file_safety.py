from pathlib import Path

import pytest

from app.file_safety import FileSafety


def test_validate_non_empty_path_rejects_empty_path(tmp_path):
    safety = FileSafety(backup_root=tmp_path / "backups")

    with pytest.raises(ValueError):
        safety.validate_non_empty_path("")


def test_ensure_file_exists_returns_file_path(tmp_path):
    safety = FileSafety(backup_root=tmp_path / "backups")

    sample_file = tmp_path / "sample.txt"
    sample_file.write_text("Hello", encoding="utf-8")

    result = safety.ensure_file_exists(sample_file)

    assert result == sample_file.resolve()


def test_ensure_file_exists_rejects_folder(tmp_path):
    safety = FileSafety(backup_root=tmp_path / "backups")

    with pytest.raises(IsADirectoryError):
        safety.ensure_file_exists(tmp_path)


def test_ensure_folder_exists_returns_folder_path(tmp_path):
    safety = FileSafety(backup_root=tmp_path / "backups")

    result = safety.ensure_folder_exists(tmp_path)

    assert result == tmp_path.resolve()


def test_ensure_destination_available_rejects_existing_file(tmp_path):
    safety = FileSafety(backup_root=tmp_path / "backups")

    existing_file = tmp_path / "existing.txt"
    existing_file.write_text("Already here", encoding="utf-8")

    with pytest.raises(FileExistsError):
        safety.ensure_destination_available(existing_file)


def test_create_backup_copies_file(tmp_path):
    safety = FileSafety(backup_root=tmp_path / "backups")

    source_file = tmp_path / "important.txt"
    source_file.write_text("Important content", encoding="utf-8")

    backup_path = safety.create_backup(source_file, "test_operation")

    assert backup_path.exists() is True
    assert backup_path.read_text(encoding="utf-8") == "Important content"


def test_generate_unique_path_returns_original_when_available(tmp_path):
    safety = FileSafety(backup_root=tmp_path / "backups")

    destination = tmp_path / "sample.txt"

    result = safety.generate_unique_path(destination)

    assert result == destination.resolve()


def test_generate_unique_path_adds_counter_when_file_exists(tmp_path):
    safety = FileSafety(backup_root=tmp_path / "backups")

    existing_file = tmp_path / "sample.txt"
    existing_file.write_text("Existing", encoding="utf-8")

    result = safety.generate_unique_path(existing_file)

    assert result == (tmp_path / "sample_1.txt").resolve()


def test_categorize_extension():
    assert FileSafety.categorize_extension(".pdf") == "Documents"
    assert FileSafety.categorize_extension(".xlsx") == "Spreadsheets"
    assert FileSafety.categorize_extension(".pptx") == "Presentations"
    assert FileSafety.categorize_extension(".png") == "Images"
    assert FileSafety.categorize_extension(".py") == "Code"
    assert FileSafety.categorize_extension(".unknown") == "Other"