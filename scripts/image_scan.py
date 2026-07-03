"""Command-line image duplicate scanner for Inside Buddy."""

from __future__ import annotations

import argparse
from pathlib import Path

from project_path import add_project_root_to_python_path

add_project_root_to_python_path()

from app.image_manager import (
    create_image_duplicate_report,
    format_report_markdown,
    save_report_markdown,
)


def parse_arguments() -> argparse.Namespace:
    """Read command-line arguments from the user."""

    parser = argparse.ArgumentParser(
        description="Scan a folder for exact and near-duplicate images.",
    )

    parser.add_argument(
        "folder",
        help="Folder path to scan for images.",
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
        "--output",
        default="reports/image_duplicate_report.md",
        help="Where to save the Markdown report.",
    )

    return parser.parse_args()


def main() -> None:
    """Run the image duplicate scanner."""

    args = parse_arguments()

    report = create_image_duplicate_report(
        folder=Path(args.folder),
        recursive=not args.no_recursive,
        max_distance=args.max_distance,
    )

    markdown_report = format_report_markdown(report)
    print(markdown_report)

    output_path = save_report_markdown(
        report=report,
        output_path=args.output,
    )

    print(f"Report saved to: {output_path}")


if __name__ == "__main__":
    main()