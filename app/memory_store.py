from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

SUPPORTED_MEMORY_CATEGORIES = {
    "preferences",
    "folders",
    "projects",
    "commands",
    "tasks",
    "notes",
    "recent_files",
}

DEFAULT_MEMORY_DIR = Path(".inside_buddy_memory")
DEFAULT_MEMORY_FILE = "memory.json"
DEFAULT_MAX_RECENT_FILES = 50


def _now_iso() -> str:
    """Return a timezone-aware ISO timestamp."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _normalize_tags(tags: list[str] | None) -> list[str]:
    if not tags:
        return []
    cleaned = {str(tag).strip().lower() for tag in tags if str(tag).strip()}
    return sorted(cleaned)


@dataclass(slots=True)
class MemoryItem:
    """One saved memory entry for Inside Buddy."""

    id: str
    category: str
    key: str
    value: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=_now_iso)
    updated_at: str = field(default_factory=_now_iso)
    last_used_at: str | None = None
    use_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    is_pinned: bool = False
    is_archived: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MemoryItem":
        return cls(
            id=str(data.get("id") or uuid4()),
            category=str(data["category"]),
            key=str(data["key"]),
            value=str(data.get("value", "")),
            description=str(data.get("description", "")),
            tags=_normalize_tags(data.get("tags", [])),
            created_at=str(data.get("created_at") or _now_iso()),
            updated_at=str(data.get("updated_at") or _now_iso()),
            last_used_at=data.get("last_used_at"),
            use_count=int(data.get("use_count", 0)),
            metadata=dict(data.get("metadata", {})),
            is_pinned=bool(data.get("is_pinned", False)),
            is_archived=bool(data.get("is_archived", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class MemoryStore:
    """
    Local persistent memory for Inside Buddy.

    The memory is stored as JSON so the user can inspect, backup, edit,
    or delete it easily. Writes are atomic and old versions are backed up.
    """

    def __init__(
        self,
        base_dir: str | Path = DEFAULT_MEMORY_DIR,
        max_recent_files: int = DEFAULT_MAX_RECENT_FILES,
    ) -> None:
        self.base_dir = Path(base_dir).expanduser()
        self.db_path = self.base_dir / DEFAULT_MEMORY_FILE
        self.backup_dir = self.base_dir / "backups"
        self.max_recent_files = max_recent_files

        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_database_exists()

    def _empty_database(self) -> dict[str, Any]:
        now = _now_iso()
        return {
            "version": 1,
            "created_at": now,
            "updated_at": now,
            "items": [],
        }

    def _ensure_database_exists(self) -> None:
        if not self.db_path.exists():
            self._write_database(self._empty_database(), create_backup=False)

    def _read_database(self) -> dict[str, Any]:
        try:
            with self.db_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Memory database is corrupted: {self.db_path}") from exc

        if not isinstance(data, dict) or "items" not in data or not isinstance(data["items"], list):
            raise ValueError(f"Invalid memory database format: {self.db_path}")

        return data

    def _write_database(self, data: dict[str, Any], create_backup: bool = True) -> None:
        data["updated_at"] = _now_iso()

        if create_backup and self.db_path.exists():
            backup_name = f"memory_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            shutil.copy2(self.db_path, self.backup_dir / backup_name)

        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            delete=False,
            dir=self.base_dir,
            suffix=".tmp",
        ) as temp_file:
            json.dump(data, temp_file, indent=2, ensure_ascii=False)
            temp_file.write("\n")
            temp_path = Path(temp_file.name)

        temp_path.replace(self.db_path)

    def _load_items(self, include_archived: bool = False) -> list[MemoryItem]:
        data = self._read_database()
        items = [MemoryItem.from_dict(raw_item) for raw_item in data["items"]]

        if include_archived:
            return items

        return [item for item in items if not item.is_archived]

    def _save_items(self, items: list[MemoryItem]) -> None:
        data = self._read_database()
        data["items"] = [item.to_dict() for item in items]
        self._write_database(data)

    def _validate_category(self, category: str) -> str:
        normalized = category.strip().lower()

        if normalized not in SUPPORTED_MEMORY_CATEGORIES:
            valid = ", ".join(sorted(SUPPORTED_MEMORY_CATEGORIES))
            raise ValueError(f"Unsupported memory category '{category}'. Valid categories: {valid}")

        return normalized

    def add_or_update(
        self,
        category: str,
        key: str,
        value: str,
        description: str = "",
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        is_pinned: bool = False,
    ) -> MemoryItem:
        """Create a new memory or update an existing memory with the same category and key."""
        category = self._validate_category(category)
        cleaned_key = key.strip()

        if not cleaned_key:
            raise ValueError("Memory key cannot be empty.")

        now = _now_iso()
        items = self._load_items(include_archived=True)

        for item in items:
            if item.category == category and item.key.lower() == cleaned_key.lower():
                item.key = cleaned_key
                item.value = str(value)
                item.description = description.strip()
                item.tags = _normalize_tags(tags)
                item.metadata = dict(metadata or {})
                item.is_pinned = is_pinned
                item.is_archived = False
                item.updated_at = now
                self._save_items(items)
                return item

        item = MemoryItem(
            id=str(uuid4()),
            category=category,
            key=cleaned_key,
            value=str(value),
            description=description.strip(),
            tags=_normalize_tags(tags),
            created_at=now,
            updated_at=now,
            metadata=dict(metadata or {}),
            is_pinned=is_pinned,
        )

        items.append(item)
        self._save_items(items)
        return item

    def get(self, category: str, key: str, mark_used: bool = False) -> MemoryItem | None:
        category = self._validate_category(category)
        cleaned_key = key.strip().lower()

        items = self._load_items()

        for item in items:
            if item.category == category and item.key.lower() == cleaned_key:
                if mark_used:
                    return self.mark_used(item.id)
                return item

        return None

    def get_by_id(self, item_id: str, mark_used: bool = False) -> MemoryItem | None:
        for item in self._load_items():
            if item.id == item_id:
                if mark_used:
                    return self.mark_used(item.id)
                return item

        return None

    def list_items(
        self,
        category: str | None = None,
        tag: str | None = None,
        include_archived: bool = False,
        sort_by: str = "updated_at",
        reverse: bool = True,
    ) -> list[MemoryItem]:
        items = self._load_items(include_archived=include_archived)

        if category:
            normalized_category = self._validate_category(category)
            items = [item for item in items if item.category == normalized_category]

        if tag:
            normalized_tag = tag.strip().lower()
            items = [item for item in items if normalized_tag in item.tags]

        valid_sort_fields = {
            "key",
            "category",
            "created_at",
            "updated_at",
            "last_used_at",
            "use_count",
        }

        if sort_by not in valid_sort_fields:
            raise ValueError(f"Unsupported sort field: {sort_by}")

        return sorted(items, key=lambda item: getattr(item, sort_by) or "", reverse=reverse)

    def delete(self, category: str, key: str, archive: bool = True) -> bool:
        category = self._validate_category(category)
        cleaned_key = key.strip().lower()

        items = self._load_items(include_archived=True)

        for index, item in enumerate(items):
            if item.category == category and item.key.lower() == cleaned_key:
                if archive:
                    item.is_archived = True
                    item.updated_at = _now_iso()
                else:
                    items.pop(index)

                self._save_items(items)
                return True

        return False

    def delete_by_id(self, item_id: str, archive: bool = True) -> bool:
        items = self._load_items(include_archived=True)

        for index, item in enumerate(items):
            if item.id == item_id:
                if archive:
                    item.is_archived = True
                    item.updated_at = _now_iso()
                else:
                    items.pop(index)

                self._save_items(items)
                return True

        return False

    def mark_used(self, item_id: str) -> MemoryItem | None:
        items = self._load_items(include_archived=True)

        for item in items:
            if item.id == item_id and not item.is_archived:
                item.use_count += 1
                item.last_used_at = _now_iso()
                self._save_items(items)
                return item

        return None

    def search(
        self,
        query: str,
        category: str | None = None,
        limit: int = 20,
    ) -> list[MemoryItem]:
        cleaned_query = query.strip().lower()

        if not cleaned_query:
            return []

        terms = cleaned_query.split()
        items = self.list_items(category=category) if category else self._load_items()
        scored_items: list[tuple[int, MemoryItem]] = []

        for item in items:
            searchable_text = " ".join(
                [
                    item.category,
                    item.key,
                    item.value,
                    item.description,
                    " ".join(item.tags),
                    json.dumps(item.metadata, ensure_ascii=False),
                ]
            ).lower()

            score = 0

            for term in terms:
                if term in item.key.lower():
                    score += 5
                if term in item.description.lower():
                    score += 3
                if term in item.value.lower():
                    score += 3
                if term in item.tags:
                    score += 2
                if term in searchable_text:
                    score += 1

            if score > 0:
                scored_items.append((score, item))

        scored_items.sort(key=lambda pair: (pair[0], pair[1].updated_at), reverse=True)
        return [item for _, item in scored_items[:limit]]

    def record_recent_file(
        self,
        path: str | Path,
        description: str = "",
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryItem:
        expanded_path = Path(path).expanduser()

        item = self.add_or_update(
            category="recent_files",
            key=str(expanded_path),
            value=str(expanded_path),
            description=description,
            tags=tags,
            metadata=metadata,
        )

        self.mark_used(item.id)
        self._trim_recent_files()

        refreshed = self.get_by_id(item.id)
        return refreshed if refreshed else item

    def _trim_recent_files(self) -> None:
        recent_files = self.list_items(category="recent_files", sort_by="last_used_at")

        if len(recent_files) <= self.max_recent_files:
            return

        removable = [item for item in recent_files if not item.is_pinned]

        for item in removable[self.max_recent_files:]:
            self.delete_by_id(item.id, archive=False)

    def set_preference(self, key: str, value: str, description: str = "") -> MemoryItem:
        return self.add_or_update("preferences", key, value, description=description)

    def add_frequent_folder(self, name: str, path: str | Path, description: str = "") -> MemoryItem:
        return self.add_or_update(
            "folders",
            name,
            str(Path(path).expanduser()),
            description=description,
            tags=["folder", "frequent"],
        )

    def add_favorite_project(self, name: str, path: str | Path, description: str = "") -> MemoryItem:
        return self.add_or_update(
            "projects",
            name,
            str(Path(path).expanduser()),
            description=description,
            tags=["project", "favorite"],
            is_pinned=True,
        )

    def add_command(self, name: str, command: str, description: str = "") -> MemoryItem:
        return self.add_or_update(
            "commands",
            name,
            command,
            description=description,
            tags=["command"],
        )

    def add_task(self, title: str, description: str = "", status: str = "open") -> MemoryItem:
        return self.add_or_update(
            "tasks",
            title,
            status,
            description=description,
            tags=["task", status.lower()],
            metadata={"status": status.lower()},
        )

    def complete_task(self, title: str) -> MemoryItem | None:
        task = self.get("tasks", title)

        if not task:
            return None

        return self.add_or_update(
            "tasks",
            task.key,
            "done",
            description=task.description,
            tags=["task", "done"],
            metadata={**task.metadata, "status": "done", "completed_at": _now_iso()},
            is_pinned=task.is_pinned,
        )

    def add_note(self, title: str, note: str, tags: list[str] | None = None) -> MemoryItem:
        return self.add_or_update("notes", title, note, tags=tags)

    def export_to(self, export_path: str | Path) -> Path:
        destination = Path(export_path).expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.db_path, destination)
        return destination

    def import_from(self, import_path: str | Path, merge: bool = True) -> int:
        source = Path(import_path).expanduser()

        with source.open("r", encoding="utf-8") as file:
            incoming = json.load(file)

        incoming_items = [MemoryItem.from_dict(item) for item in incoming.get("items", [])]

        if not merge:
            self._write_database(
                {
                    "version": 1,
                    "created_at": _now_iso(),
                    "updated_at": _now_iso(),
                    "items": [item.to_dict() for item in incoming_items],
                }
            )
            return len(incoming_items)

        existing_items = self._load_items(include_archived=True)
        existing_by_identity = {
            (item.category, item.key.lower()): index for index, item in enumerate(existing_items)
        }

        imported_count = 0

        for incoming_item in incoming_items:
            identity = (incoming_item.category, incoming_item.key.lower())

            if identity in existing_by_identity:
                existing_items[existing_by_identity[identity]] = incoming_item
            else:
                existing_items.append(incoming_item)

            imported_count += 1

        self._save_items(existing_items)
        return imported_count

    def stats(self) -> dict[str, Any]:
        all_items = self._load_items(include_archived=True)
        active_items = [item for item in all_items if not item.is_archived]
        archived_items = [item for item in all_items if item.is_archived]

        by_category = {category: 0 for category in sorted(SUPPORTED_MEMORY_CATEGORIES)}

        for item in active_items:
            by_category[item.category] += 1

        return {
            "database": str(self.db_path),
            "active_items": len(active_items),
            "archived_items": len(archived_items),
            "total_items": len(all_items),
            "by_category": by_category,
        }
