import pytest

from app.file_manager import FileManager


def test_search_files_finds_matching_file(tmp_path):
    file_manager = FileManager()

    notes_file = tmp_path / "robot_notes.txt"
    notes_file.write_text("Robot notes", encoding="utf-8")

    other_file = tmp_path / "math_notes.txt"
    other_file.write_text("Math notes", encoding="utf-8")

    results = file_manager.search_files(
        folder_path=str(tmp_path),
        query="robot",
    )

    assert len(results) == 1
    assert results[0].name == "robot_notes.txt"
    assert results[0].extension == ".txt"


def test_search_files_filters_by_extension(tmp_path):
    file_manager = FileManager()

    pdf_file = tmp_path / "robot_notes.pdf"
    pdf_file.write_text("Fake PDF content", encoding="utf-8")

    txt_file = tmp_path / "robot_notes.txt"
    txt_file.write_text("Text content", encoding="utf-8")

    results = file_manager.search_files(
        folder_path=str(tmp_path),
        query="robot",
        extension="pdf",
    )

    assert len(results) == 1
    assert results[0].name == "robot_notes.pdf"


def test_search_files_supports_recursive_search(tmp_path):
    file_manager = FileManager()

    nested_folder = tmp_path / "semester_notes"
    nested_folder.mkdir()

    nested_file = nested_folder / "robotics_assignment.txt"
    nested_file.write_text("Assignment", encoding="utf-8")

    results = file_manager.search_files(
        folder_path=str(tmp_path),
        query="robotics",
        recursive=True,
    )

    assert len(results) == 1
    assert results[0].name == "robotics_assignment.txt"


def test_search_files_can_disable_recursive_search(tmp_path):
    file_manager = FileManager()

    nested_folder = tmp_path / "semester_notes"
    nested_folder.mkdir()

    nested_file = nested_folder / "robotics_assignment.txt"
    nested_file.write_text("Assignment", encoding="utf-8")

    results = file_manager.search_files(
        folder_path=str(tmp_path),
        query="robotics",
        recursive=False,
    )

    assert len(results) == 0


def test_search_files_raises_error_for_missing_folder():
    file_manager = FileManager()

    with pytest.raises(FileNotFoundError):
        file_manager.search_files(
            folder_path="this-folder-does-not-exist",
            query="anything",
        )
