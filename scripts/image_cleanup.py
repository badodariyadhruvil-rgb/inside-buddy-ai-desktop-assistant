"""Command-line safe image cleanup tool for Inside Buddy."""

from __future__ import annotations

import argparse
from pathlib import Path

from project_path import add_project_root_to_python_path

add_project_root_to_python_path()

from app.image_cleanup import (
    create_cleanup_plan_from_folder,
    execute_cleanup_plan,
    format_cleanup_plan_markdown,
    restore_from_manifest,
    save_cleanup_plan_markdown,
)


def parse_arguments() -> argparse.Namespace:
    """Read command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Safely move duplicate image candidates into backup.",
    )

    parser.add_argument(
        "folder",
        nargs="?",
        help="Folder to scan for duplicate images.",
    )

    parser.add_argument(
        "--include-near",
        action="store_true",
        help="Also include near-duplicate images. Exact duplicates are always included.",
    )

    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="Scan only the selected folder, not subfolders.",
    )

    parser.add_argument(
        "--max-distance",
        type=int,
        default=5,
        help="Maximum dHash distance for near-duplicate images.",
    )

    parser.add_argument(
        "--backup-root",
        default=".inside_buddy_backups/image_duplicates",
        help="Root folder where duplicate candidates are moved.",
    )

    parser.add_argument(
        "--output",
        default="reports/image_cleanup_plan.md",
        help="Where to save the Markdown cleanup plan.",
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually move cleanup candidates into backup.",
    )

    parser.add_argument(
        "--restore",
        help="Restore images from a cleanup manifest JSON file.",
    )

    return parser.parse_args()


def main() -> None:
    """Run safe image cleanup or restore."""

    args = parse_arguments()

    if args.restore:
        result = restore_from_manifest(
            manifest_path=args.restore,
            confirm=args.apply,
        )

        print(f"Restored images: {result.restored_count}")
        print(f"Manifest used: {result.manifest_path}")
        return

    if not args.folder:
        raise SystemExit(
            "Please provide a folder to scan, or use --restore MANIFEST_PATH."
        )

    plan = create_cleanup_plan_from_folder(
        folder=Path(args.folder),
        recursive=not args.no_recursive,
        max_distance=args.max_distance,
        include_near_duplicates=args.include_near,
        backup_root=args.backup_root,
    )

    markdown = format_cleanup_plan_markdown(plan)
    print(markdown)

    saved_path = save_cleanup_plan_markdown(
        plan=plan,
        output_path=args.output,
    )

    print(f"Cleanup plan saved to: {saved_path}")

    if not args.apply:
        print("")
        print("Dry run only. No files were moved.")
        print("To apply this cleanup plan, run again with --apply.")
        return

    execution = execute_cleanup_plan(
        plan=plan,
        confirm=True,
    )

    print("")
    print(f"Moved images to backup: {execution.moved_count}")
    print(f"Backup folder: {execution.backup_folder}")
    print(f"Restore manifest: {execution.manifest_path}")


if __name__ == "__main__":
    main()