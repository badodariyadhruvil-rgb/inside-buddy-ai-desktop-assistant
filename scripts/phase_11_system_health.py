from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


# ------------------------------------------------------------
# Import path fix
# ------------------------------------------------------------
# When we run this file directly like:
#
#   python scripts/phase_11_system_health.py health
#
# Python treats the scripts/ folder as the starting import location.
# Because our app/ folder is one level above scripts/, Python may not
# find `app.system_health`.
#
# So we manually add the project root to sys.path before importing app modules.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.system_health import (  # noqa: E402
    InsideBuddyHealthChecker,
    RuntimeBackupManager,
    get_platform_summary,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Phase 11 tools for Inside Buddy health checks and runtime backups."
    )

    parser.add_argument(
        "--project-root",
        default=".",
        help="Path to the Inside Buddy project root. Default: current folder.",
    )

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "health",
        help="Run the full Inside Buddy health check.",
    )

    subparsers.add_parser(
        "platform",
        help="Print basic platform information.",
    )

    backup_parser = subparsers.add_parser(
        "backup",
        help="Create a runtime backup.",
    )

    backup_parser.add_argument(
        "--label",
        default="manual",
        help="Safe label for the backup folder name.",
    )

    backup_parser.add_argument(
        "--include",
        nargs="*",
        default=None,
        help="Project-relative paths to include. Default: runtime data folders.",
    )

    subparsers.add_parser(
        "list-backups",
        help="List available runtime backups.",
    )

    restore_parser = subparsers.add_parser(
        "restore",
        help="Restore a runtime backup safely.",
    )

    restore_parser.add_argument(
        "backup_name",
        help="Backup folder name from the list-backups command.",
    )

    restore_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing files/folders. Existing data is moved to a safety backup first.",
    )

    return parser


def run_health(project_root: str) -> int:
    checker = InsideBuddyHealthChecker(project_root)
    report = checker.run_all_checks()

    print(report.to_markdown())

    return 1 if report.overall_status == "FAIL" else 0


def run_platform() -> int:
    print(json.dumps(get_platform_summary(), indent=2))
    return 0


def run_backup(project_root: str, label: str, include: list[str] | None) -> int:
    manager = RuntimeBackupManager(project_root)
    result = manager.create_backup(label=label, include_paths=include)

    print("# Runtime Backup Created")
    print()
    print(f"Backup name: `{result.backup_name}`")
    print(f"Backup folder: `{result.backup_folder}`")
    print(f"Manifest: `{result.manifest_path}`")
    print()

    print("## Copied items")
    if result.created_items:
        for item in result.created_items:
            print(f"- {item.source} ({item.item_type})")
    else:
        print("- No runtime items were copied.")

    print()
    print("## Skipped items")
    if result.skipped_items:
        for item in result.skipped_items:
            print(f"- {item}")
    else:
        print("- None")

    return 0


def run_list_backups(project_root: str) -> int:
    manager = RuntimeBackupManager(project_root)
    backups = manager.list_backups()

    print("# Available Runtime Backups")
    print()

    if not backups:
        print("No backups found.")
        return 0

    for backup in backups:
        print(f"## {backup['backup_name']}")
        print(f"- Created at: `{backup['created_at']}`")
        print(f"- Folder: `{backup['backup_folder']}`")

        copied_items = backup.get("created_items", [])
        print(f"- Copied items: `{len(copied_items)}`")
        print()

    return 0


def run_restore(project_root: str, backup_name: str, overwrite: bool) -> int:
    manager = RuntimeBackupManager(project_root)
    result = manager.restore_backup(backup_name=backup_name, overwrite=overwrite)

    print("# Runtime Backup Restore Result")
    print()
    print(f"Backup name: `{result.backup_name}`")

    if result.safety_backup_folder:
        print(f"Safety backup folder: `{result.safety_backup_folder}`")

    print()
    print("## Restored items")
    if result.restored_items:
        for item in result.restored_items:
            print(f"- {item}")
    else:
        print("- None")

    print()
    print("## Skipped items")
    if result.skipped_items:
        for item in result.skipped_items:
            print(f"- {item}")
    else:
        print("- None")

    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    command = args.command or "health"
    project_root = str(Path(args.project_root).expanduser())

    if command == "health":
        return run_health(project_root)

    if command == "platform":
        return run_platform()

    if command == "backup":
        return run_backup(project_root, args.label, args.include)

    if command == "list-backups":
        return run_list_backups(project_root)

    if command == "restore":
        return run_restore(project_root, args.backup_name, args.overwrite)

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
