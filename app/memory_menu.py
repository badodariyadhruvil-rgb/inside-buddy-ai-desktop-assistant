from __future__ import annotations

from pathlib import Path

from app.memory_store import MemoryItem, MemoryStore, SUPPORTED_MEMORY_CATEGORIES


def _print_item(item: MemoryItem) -> None:
    tags = ", ".join(item.tags) if item.tags else "-"

    print(f"\n[{item.category}] {item.key}")
    print(f"Value: {item.value}")

    if item.description:
        print(f"Description: {item.description}")

    print(f"Tags: {tags}")
    print(f"Used: {item.use_count} time(s)")


def _ask_tags() -> list[str]:
    raw_tags = input("Tags comma-separated, optional: ").strip()

    if not raw_tags:
        return []

    return [tag.strip() for tag in raw_tags.split(",") if tag.strip()]


def _add_memory(store: MemoryStore) -> None:
    print("\nCategories:")

    for category in sorted(SUPPORTED_MEMORY_CATEGORIES):
        print(f"- {category}")

    category = input("Category: ").strip()
    key = input("Name/key: ").strip()
    value = input("Value/path/status/command/note: ").strip()
    description = input("Description, optional: ").strip()
    tags = _ask_tags()
    pinned = input("Pin this memory? y/N: ").strip().lower() == "y"

    item = store.add_or_update(
        category=category,
        key=key,
        value=value,
        description=description,
        tags=tags,
        is_pinned=pinned,
    )

    print("\nSaved memory:")
    _print_item(item)


def _list_memories(store: MemoryStore) -> None:
    category = input("Category, optional: ").strip() or None
    items = store.list_items(category=category)

    if not items:
        print("\nNo memories found.")
        return

    for item in items:
        _print_item(item)


def _search_memories(store: MemoryStore) -> None:
    query = input("Search query: ").strip()
    category = input("Category, optional: ").strip() or None
    results = store.search(query, category=category)

    if not results:
        print("\nNo matching memories found.")
        return

    print(f"\nFound {len(results)} result(s).")

    for item in results:
        _print_item(item)


def _delete_memory(store: MemoryStore) -> None:
    category = input("Category: ").strip()
    key = input("Name/key: ").strip()
    confirm = input("Archive this memory? y/N: ").strip().lower()

    if confirm != "y":
        print("Cancelled.")
        return

    deleted = store.delete(category, key, archive=True)
    print("Archived." if deleted else "Memory not found.")


def _complete_task(store: MemoryStore) -> None:
    title = input("Task title: ").strip()
    item = store.complete_task(title)

    if not item:
        print("Task not found.")
        return

    print("Task marked as done:")
    _print_item(item)


def _export_memory(store: MemoryStore) -> None:
    destination = input("Export path, example memory_export.json: ").strip()
    exported_path = store.export_to(Path(destination))
    print(f"Exported to: {exported_path}")


def _import_memory(store: MemoryStore) -> None:
    source = input("Import JSON path: ").strip()
    imported_count = store.import_from(Path(source), merge=True)
    print(f"Imported or updated {imported_count} memory item(s).")


def _show_stats(store: MemoryStore) -> None:
    stats = store.stats()

    print("\nMemory database:", stats["database"])
    print("Active items:", stats["active_items"])
    print("Archived items:", stats["archived_items"])
    print("By category:")

    for category, count in stats["by_category"].items():
        print(f"- {category}: {count}")


def run_memory_menu(base_dir: str | Path = ".inside_buddy_memory") -> None:
    store = MemoryStore(base_dir=base_dir)

    actions = {
        "1": ("Add or update memory", _add_memory),
        "2": ("List memories", _list_memories),
        "3": ("Search memories", _search_memories),
        "4": ("Complete task", _complete_task),
        "5": ("Archive memory", _delete_memory),
        "6": ("Export memory", _export_memory),
        "7": ("Import memory", _import_memory),
        "8": ("Memory stats", _show_stats),
    }

    while True:
        print("\n=== Inside Buddy Memory ===")

        for number, (label, _) in actions.items():
            print(f"{number}. {label}")

        print("0. Back/Exit")

        choice = input("Choose: ").strip()

        if choice == "0":
            break

        action = actions.get(choice)

        if not action:
            print("Invalid option.")
            continue

        _, handler = action

        try:
            handler(store)
        except ValueError as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    run_memory_menu()
