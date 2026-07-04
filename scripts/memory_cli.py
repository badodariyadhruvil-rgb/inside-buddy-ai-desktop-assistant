from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.memory_store import MemoryItem, MemoryStore, SUPPORTED_MEMORY_CATEGORIES


def _tags_from_csv(raw_tags: str | None) -> list[str]:
    if not raw_tags:
        return []

    return [tag.strip() for tag in raw_tags.split(",") if tag.strip()]


def _item_to_simple_dict(item: MemoryItem) -> dict[str, object]:
    return {
        "id": item.id,
        "category": item.category,
        "key": item.key,
        "value": item.value,
        "description": item.description,
        "tags": item.tags,
        "use_count": item.use_count,
        "last_used_at": item.last_used_at,
        "is_pinned": item.is_pinned,
    }


def _print_items(items: list[MemoryItem]) -> None:
    if not items:
        print("No memories found.")
        return

    for item in items:
        print(json.dumps(_item_to_simple_dict(item), indent=2, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inside Buddy local memory CLI")

    parser.add_argument(
        "--memory-dir",
        default=".inside_buddy_memory",
        help="Folder where memory.json will be stored.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    set_pref = subparsers.add_parser("set-pref", help="Save or update a user preference.")
    set_pref.add_argument("key")
    set_pref.add_argument("value")
    set_pref.add_argument("--description", default="")

    add_folder = subparsers.add_parser("add-folder", help="Save a frequently used folder.")
    add_folder.add_argument("name")
    add_folder.add_argument("path")
    add_folder.add_argument("--description", default="")

    add_project = subparsers.add_parser("add-project", help="Save a favorite project.")
    add_project.add_argument("name")
    add_project.add_argument("path")
    add_project.add_argument("--description", default="")

    add_command = subparsers.add_parser("add-command", help="Save a frequently used command.")
    add_command.add_argument("name")
    add_command.add_argument("command_text")
    add_command.add_argument("--description", default="")

    add_task = subparsers.add_parser("add-task", help="Save an ongoing task.")
    add_task.add_argument("title")
    add_task.add_argument("--description", default="")
    add_task.add_argument("--status", default="open")

    complete_task = subparsers.add_parser("complete-task", help="Mark an ongoing task as done.")
    complete_task.add_argument("title")

    add_note = subparsers.add_parser("add-note", help="Save a note.")
    add_note.add_argument("title")
    add_note.add_argument("note")
    add_note.add_argument("--tags", default="")

    recent_file = subparsers.add_parser("recent-file", help="Record a recently used file.")
    recent_file.add_argument("path")
    recent_file.add_argument("--description", default="")
    recent_file.add_argument("--tags", default="")

    list_parser = subparsers.add_parser("list", help="List memories.")
    list_parser.add_argument("--category", choices=sorted(SUPPORTED_MEMORY_CATEGORIES))
    list_parser.add_argument("--tag")

    search_parser = subparsers.add_parser("search", help="Search memories.")
    search_parser.add_argument("query")
    search_parser.add_argument("--category", choices=sorted(SUPPORTED_MEMORY_CATEGORIES))
    search_parser.add_argument("--limit", type=int, default=20)

    delete_parser = subparsers.add_parser("delete", help="Archive or permanently delete a memory.")
    delete_parser.add_argument("category", choices=sorted(SUPPORTED_MEMORY_CATEGORIES))
    delete_parser.add_argument("key")
    delete_parser.add_argument("--permanent", action="store_true")

    subparsers.add_parser("stats", help="Show memory statistics.")

    export_parser = subparsers.add_parser("export", help="Export memory JSON.")
    export_parser.add_argument("path")

    import_parser = subparsers.add_parser("import", help="Import memory JSON.")
    import_parser.add_argument("path")
    import_parser.add_argument("--replace", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    store = MemoryStore(base_dir=args.memory_dir)

    if args.command == "set-pref":
        item = store.set_preference(args.key, args.value, description=args.description)
        _print_items([item])
        return 0

    if args.command == "add-folder":
        item = store.add_frequent_folder(args.name, args.path, description=args.description)
        _print_items([item])
        return 0

    if args.command == "add-project":
        item = store.add_favorite_project(args.name, args.path, description=args.description)
        _print_items([item])
        return 0

    if args.command == "add-command":
        item = store.add_command(args.name, args.command_text, description=args.description)
        _print_items([item])
        return 0

    if args.command == "add-task":
        item = store.add_task(args.title, description=args.description, status=args.status)
        _print_items([item])
        return 0

    if args.command == "complete-task":
        item = store.complete_task(args.title)

        if not item:
            print("Task not found.", file=sys.stderr)
            return 1

        _print_items([item])
        return 0

    if args.command == "add-note":
        item = store.add_note(args.title, args.note, tags=_tags_from_csv(args.tags))
        _print_items([item])
        return 0

    if args.command == "recent-file":
        item = store.record_recent_file(
            args.path,
            description=args.description,
            tags=_tags_from_csv(args.tags),
        )
        _print_items([item])
        return 0

    if args.command == "list":
        items = store.list_items(category=args.category, tag=args.tag)
        _print_items(items)
        return 0

    if args.command == "search":
        items = store.search(args.query, category=args.category, limit=args.limit)
        _print_items(items)
        return 0

    if args.command == "delete":
        deleted = store.delete(args.category, args.key, archive=not args.permanent)
        print("Deleted." if deleted else "Memory not found.")
        return 0 if deleted else 1

    if args.command == "stats":
        print(json.dumps(store.stats(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "export":
        path = store.export_to(args.path)
        print(f"Exported to {path}")
        return 0

    if args.command == "import":
        count = store.import_from(args.path, merge=not args.replace)
        print(f"Imported {count} item(s).")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
