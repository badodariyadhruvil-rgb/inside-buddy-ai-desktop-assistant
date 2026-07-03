"""Command-line safe image organizer for Inside Buddy."""

from __future__ import annotations

import argparse
from pathlib import Path

from project_path import add_project_root_to_python_path

add_project_root_to_python_path()

from app.image_organizer import (
    build_image_organization_plan,
    execute_image_organization_plan,
    format_image_organization_plan_markdown,
    restore_image_organization_from_manifest,
    save_image_organization_plan_markdown,
)


def parse_arguments() -> argparse.Namespace:
    """Read command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Safely organize images into folders.",
    )

    parser.add_argument(
        "folder",
        nargs="?",
        help="Folder containing images to organize.",
    )

    parser.add_argument(
        "--destination",
        help="Destination root folder. Default: source_folder/organized_images.",
    )

    parser.add_argument(
        "--strategy",
        choices=["date", "extension", "date_extension"],
        default="date",
        help="Organization strategy.",
    )

    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="Do not scan subfolders.",
    )

    parser.add_argument(
        "--output",
        default="reports/image_organization_plan.md",
        help="Where to save the Markdown organization plan.",
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually move images according to the plan.",
    )

    parser.add_argument(
        "--restore",
        help="Restore images from an organization manifest JSON file.",
    )

    return parser.parse_args()


def main() -> None:
    """Run image organization or restore."""

    args = parse_arguments()

    if args.restore:
        result = restore_image_organization_from_manifest(
            manifest_path=args.restore,
            confirm=args.apply,
        )

        print(f"Restored images: {result.restored_count}")
        print(f"Manifest used: {result.manifest_path}")
        return

    if not args.folder:
        raise SystemExit("Please provide a folder to organize, or use --restore.")

    plan = build_image_organization_plan(
        source_folder=Path(args.folder),
        destination_root=Path(args.destination) if args.destination else None,
        recursive=not args.no_recursive,
        strategy=args.strategy,
    )

    print(format_image_organization_plan_markdown(plan))

    saved_path = save_image_organization_plan_markdown(
        plan=plan,
        output_path=args.output,
    )

    print(f"Organization plan saved to: {saved_path}")

    if not args.apply:
        print("")
        print("Dry run only. No files were moved.")
        print("To apply this organization plan, run again with --apply.")
        return

    execution = execute_image_organization_plan(
        plan=plan,
        confirm=True,
    )

    print("")
    print(f"Moved images: {execution.moved_count}")
    print(f"Destination root: {execution.destination_root}")
    print(f"Restore manifest: {execution.manifest_path}")


if __name__ == "__main__":
    main()