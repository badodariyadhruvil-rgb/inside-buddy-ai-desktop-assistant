import pytest

from app.memory_store import MemoryStore


def test_memory_database_is_created(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    assert store.db_path.exists()
    assert store.stats()["active_items"] == 0


def test_set_and_get_preference(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    store.set_preference("default_voice", "friendly")
    item = store.get("preferences", "default_voice")

    assert item is not None
    assert item.value == "friendly"


def test_add_or_update_does_not_duplicate_same_key(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    store.set_preference("theme", "light")
    store.set_preference("theme", "dark")

    items = store.list_items(category="preferences")

    assert len(items) == 1
    assert items[0].value == "dark"


def test_frequent_folder_is_saved(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    folder = store.add_frequent_folder("downloads", "~/Downloads")

    assert folder.category == "folders"
    assert "frequent" in folder.tags
    assert folder.value.endswith("Downloads")


def test_favorite_project_is_pinned(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    project = store.add_favorite_project("inside-buddy", "~/inside-buddy")

    assert project.category == "projects"
    assert project.is_pinned is True


def test_search_finds_description_and_value(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    store.add_command("run tests", "pytest", description="Run project tests")
    results = store.search("project tests")

    assert len(results) == 1
    assert results[0].key == "run tests"


def test_mark_used_increments_use_count(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    item = store.add_command("pytest", "pytest")
    updated = store.mark_used(item.id)

    assert updated is not None
    assert updated.use_count == 1
    assert updated.last_used_at is not None


def test_recent_files_are_trimmed(tmp_path):
    store = MemoryStore(base_dir=tmp_path, max_recent_files=2)

    store.record_recent_file("a.txt")
    store.record_recent_file("b.txt")
    store.record_recent_file("c.txt")

    recent_files = store.list_items(category="recent_files")

    assert len(recent_files) == 2


def test_delete_archives_by_default(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    store.add_note("idea", "Build local memory")
    deleted = store.delete("notes", "idea")

    assert deleted is True
    assert store.get("notes", "idea") is None
    assert store.stats()["archived_items"] == 1


def test_complete_task_updates_status(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    store.add_task("Finish Phase 9", description="Memory feature")
    completed = store.complete_task("Finish Phase 9")

    assert completed is not None
    assert completed.value == "done"
    assert completed.metadata["status"] == "done"


def test_export_and_import_memory(tmp_path):
    source_store = MemoryStore(base_dir=tmp_path / "source")

    source_store.add_note("architecture", "Use local JSON memory")

    export_path = tmp_path / "export.json"
    source_store.export_to(export_path)

    target_store = MemoryStore(base_dir=tmp_path / "target")
    imported_count = target_store.import_from(export_path)

    assert imported_count == 1
    assert target_store.get("notes", "architecture") is not None


def test_invalid_category_raises_error(tmp_path):
    store = MemoryStore(base_dir=tmp_path)

    with pytest.raises(ValueError):
        store.add_or_update("wrong", "key", "value")
