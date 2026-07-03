"""Command-line image search tool for Inside Buddy."""

from __future__ import annotations

import argparse
from pathlib import Path

from project_path import add_project_root_to_python_path

add_project_root_to_python_path()

from app.image_search import (
    format_image_search_results_markdown,
    save_image_search_results_markdown,
    search_images,
)


def parse_arguments() -> argparse.Namespace:
    """Read command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Search images by filename, folder, metadata, and optional OCR text.",
    )

    parser.add_argument(
        "folder",
        help="Folder containing images to search.",
    )

    parser.add_argument(
        "query",
        help="Search query, for example: invoice, screenshot, png, larger than 1000.",
    )

    parser.add_argument(
        "--include-ocr",
        action="store_true",
        help="Also OCR images and search detected text.",
    )

    parser.add_argument(
        "--language",
        default="eng",
        help="Tesseract language code. Default: eng.",
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=10,
        help="Maximum number of results.",
    )

    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="Do not scan subfolders.",
    )

    parser.add_argument(
        "--output",
        default="reports/image_search_results.md",
        help="Where to save the image search Markdown report.",
    )

    return parser.parse_args()


def main() -> None:
    """Run image search."""

    args = parse_arguments()

    results = search_images(
        folder=Path(args.folder),
        query=args.query,
        recursive=not args.no_recursive,
        include_ocr=args.include_ocr,
        language=args.language,
        top_k=args.top_k,
    )

    print(format_image_search_results_markdown(results, query=args.query))

    saved_path = save_image_search_results_markdown(
        results=results,
        query=args.query,
        output_path=args.output,
    )

    print(f"Image search report saved to: {saved_path}")


if __name__ == "__main__":
    main()