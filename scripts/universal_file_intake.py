#!/usr/bin/env python3
"""
Command-line helper for Inside Buddy Universal File Intake.

Usage examples:

1. Intake one file:
python scripts/universal_file_intake.py file demo_universal_intake/passport_notes.txt

2. Intake a folder:
python scripts/universal_file_intake.py folder demo_universal_intake

3. Ask a question from saved index:
python scripts/universal_file_intake.py ask "what is the expiration date of my passport?"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.universal_file_intake import (
    DEFAULT_INDEX_PATH,
    answer_question_from_index,
    intake_files,
    intake_folder,
    summarize_extraction_results,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inside Buddy Universal File Intake CLI"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    file_parser = subparsers.add_parser(
        "file",
        help="Intake one or more files.",
    )
    file_parser.add_argument(
        "paths",
        nargs="+",
        help="File path(s) to intake.",
    )
    file_parser.add_argument(
        "--index",
        default=str(DEFAULT_INDEX_PATH),
        help="Where to save the intake index.",
    )

    folder_parser = subparsers.add_parser(
        "folder",
        help="Intake a folder recursively.",
    )
    folder_parser.add_argument(
        "path",
        help="Folder path to intake.",
    )
    folder_parser.add_argument(
        "--index",
        default=str(DEFAULT_INDEX_PATH),
        help="Where to save the intake index.",
    )

    ask_parser = subparsers.add_parser(
        "ask",
        help="Ask a question from the saved index.",
    )
    ask_parser.add_argument(
        "question",
        help="Question to answer.",
    )
    ask_parser.add_argument(
        "--index",
        default=str(DEFAULT_INDEX_PATH),
        help="Index path to search.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "file":
        results, chunks = intake_files(
            paths=[Path(item) for item in args.paths],
            index_path=args.index,
        )

        print(summarize_extraction_results(results))
        print(f"Saved chunks: {len(chunks)}")
        print(f"Index path: {args.index}")

    elif args.command == "folder":
        results, chunks = intake_folder(
            folder_path=Path(args.path),
            index_path=args.index,
        )

        print(summarize_extraction_results(results))
        print(f"Saved chunks: {len(chunks)}")
        print(f"Index path: {args.index}")

    elif args.command == "ask":
        answer = answer_question_from_index(
            question=args.question,
            index_path=args.index,
        )

        print("# Inside Buddy Answer")
        print()
        print(answer.answer)
        print()

        if answer.hits:
            print("## Sources")
            for hit in answer.hits[:5]:
                location = hit.source_name

                if hit.page_number is not None:
                    location += f", page {hit.page_number}"

                if hit.section is not None:
                    location += f", {hit.section}"

                print(f"- {location}")
                print(f"  Path: {hit.source_path}")
                print(f"  Score: {hit.score}")

    else:
        parser.error("Unknown command.")


if __name__ == "__main__":
    main()
