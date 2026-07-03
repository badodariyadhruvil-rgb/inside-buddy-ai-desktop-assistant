"""Command-line OCR tool for Inside Buddy."""

from __future__ import annotations

import argparse
from pathlib import Path

from project_path import add_project_root_to_python_path

add_project_root_to_python_path()

from app.image_ocr import (
    extract_text_from_folder,
    extract_text_from_image,
    format_ocr_results_markdown,
    save_ocr_results_markdown,
)


def parse_arguments() -> argparse.Namespace:
    """Read command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Read text from images using OCR.",
    )

    parser.add_argument(
        "path",
        help="Image file or folder path.",
    )

    parser.add_argument(
        "--language",
        default="eng",
        help="Tesseract language code. Default: eng.",
    )

    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="When path is a folder, scan only that folder.",
    )

    parser.add_argument(
        "--output",
        default="reports/image_ocr_report.md",
        help="Where to save the OCR Markdown report.",
    )

    return parser.parse_args()


def main() -> None:
    """Run OCR for one image or a folder."""

    args = parse_arguments()
    input_path = Path(args.path)

    if input_path.is_dir():
        results = extract_text_from_folder(
            folder=input_path,
            recursive=not args.no_recursive,
            language=args.language,
            allow_missing_engine=True,
        )
    else:
        results = [
            extract_text_from_image(
                image_path=input_path,
                language=args.language,
                allow_missing_engine=True,
            )
        ]

    print(format_ocr_results_markdown(results))

    saved_path = save_ocr_results_markdown(
        results=results,
        output_path=args.output,
    )

    print(f"OCR report saved to: {saved_path}")


if __name__ == "__main__":
    main()