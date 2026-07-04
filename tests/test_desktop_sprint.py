from pathlib import Path

import pytest

from app.desktop_sprint import (
    DesktopDiagnostics,
    DesktopSprintError,
    FileManagerService,
    LocalSearchIndex,
    MemoryStore,
    SprintSettings,
    VoiceCommandService,
    create_launcher_files,
    phase_completion_summary,
)


def test_settings_save_and_load(tmp_path: Path):
    settings_path = tmp_path / "settings.json"
    store = SprintSettings(settings_path)

    saved = store.save({"assistant_name": "Buddy Test", "safe_mode": False})
    loaded = store.load()

    assert saved["assistant_name"] == "Buddy Test"
    assert loaded["assistant_name"] == "Buddy Test"
    assert loaded["safe_mode"] is False
    assert "updated_at" in loaded


def test_memory_add_update_search_delete(tmp_path: Path):
    memory = MemoryStore(tmp_path / "memory.json")

    memory.add_or_update("favorite_folder", "~/Documents")
    memory.add_or_update("favorite_folder", "~/Desktop")

    items = memory.list_items()

    assert len(items) == 1
    assert items[0]["value"] == "~/Desktop"
    assert memory.search("desktop")[0]["key"] == "favorite_folder"
    assert memory.delete("favorite_folder") is True
    assert memory.list_items() == []


def test_memory_rejects_empty_values(tmp_path: Path):
    memory = MemoryStore(tmp_path / "memory.json")

    with pytest.raises(DesktopSprintError):
        memory.add_or_update("", "value")

    with pytest.raises(DesktopSprintError):
        memory.add_or_update("key", "")


def test_local_search_index_build_search_and_answer(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()

    (docs / "robotics.md").write_text(
        "ROS 2 uses topics and messages for robot communication.",
        encoding="utf-8",
    )
    (docs / "notes.txt").write_text(
        "Inside Buddy can index local text documents.",
        encoding="utf-8",
    )
    (docs / "image.png").write_text("not really an image", encoding="utf-8")

    index = LocalSearchIndex()
    stats = index.build(docs)
    results = index.search("ROS topics")
    answer = index.answer("What uses topics?")

    assert stats["documents"] == 2
    assert results[0]["title"] == "robotics.md"
    assert "robotics.md" in answer
    assert "Source:" in answer


def test_file_manager_search_create_and_preview(tmp_path: Path):
    folder = tmp_path / "files"
    folder.mkdir()

    (folder / "report.pdf").write_text("fake pdf", encoding="utf-8")
    (folder / "photo.jpg").write_text("fake image", encoding="utf-8")

    manager = FileManagerService()
    found = manager.search_files(folder, "report")
    created = manager.create_folder(folder, "NewFolder")
    preview = manager.organize_preview(folder)

    assert len(found) == 1
    assert found[0]["name"] == "report.pdf"
    assert created.exists()
    assert any(item["category"] == "Images" for item in preview)
    assert any(item["category"] == "PDFs" for item in preview)


def test_file_manager_rejects_bad_folder_name(tmp_path: Path):
    manager = FileManagerService()

    with pytest.raises(DesktopSprintError):
        manager.create_folder(tmp_path, "bad/name")


def test_organize_files_requires_confirmation(tmp_path: Path):
    folder = tmp_path / "messy"
    folder.mkdir()

    (folder / "notes.txt").write_text("hello", encoding="utf-8")

    manager = FileManagerService()

    with pytest.raises(DesktopSprintError):
        manager.organize_files(folder, confirmation="yes")

    result = manager.organize_files(folder, confirmation="ORGANIZE")

    assert result["moved_count"] == 1
    assert (folder / "Text_Files" / "notes.txt").exists()


def test_voice_command_parser():
    voice = VoiceCommandService()

    assert voice.parse("health")["action"] == "health"
    assert voice.parse("show memory")["action"] == "memory"
    assert voice.parse("search ROS topics") == {"action": "search", "value": "ROS topics"}
    assert voice.parse("say hello") == {"action": "say", "value": "hello"}
    assert voice.parse("something else")["action"] == "unknown"


def test_diagnostics_returns_checks(tmp_path: Path):
    (tmp_path / "app").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "requirements.txt").write_text("pytest\n", encoding="utf-8")

    diagnostics = DesktopDiagnostics(tmp_path)
    checks = diagnostics.run()

    assert len(checks) >= 6
    assert any(
        check["name"] == "Project root" and check["status"] == "PASS"
        for check in checks
    )


def test_create_launcher_files(tmp_path: Path):
    (tmp_path / "scripts").mkdir()

    launchers = create_launcher_files(tmp_path)

    shell_launcher = Path(launchers["shell_launcher"])
    command_launcher = Path(launchers["command_launcher"])

    assert shell_launcher.exists()
    assert command_launcher.exists()
    assert "inside_buddy_desktop.py" in shell_launcher.read_text(encoding="utf-8")


def test_phase_completion_summary_mentions_13_to_20():
    summary = "\n".join(phase_completion_summary())

    for phase in range(13, 21):
        assert f"Phase {phase}" in summary
