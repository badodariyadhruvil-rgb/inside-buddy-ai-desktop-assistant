#!/usr/bin/env python3
"""
Command-line entry point for Inside Buddy Super Phase 2.

Examples:
    python scripts/super_phase_2_knowledge_expert.py index docs app
    python scripts/super_phase_2_knowledge_expert.py ask "What can Inside Buddy do with files?"
"""

from __future__ import annotations

from pathlib import Path
import argparse
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.super_phase_2_knowledge_expert import (  # noqa: E402
    DEFAULT_INDEX_PATH,
    SuperPhase2KnowledgeExpert,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inside Buddy Super Phase 2 Knowledge Expert"
    )

    parser.add_argument(
        "--index-path",
        default=str(DEFAULT_INDEX_PATH),
        help="Where the local knowledge index JSON should be stored.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    index_parser = subparsers.add_parser(
        "index",
        help="Index local files or folders.",
    )
    index_parser.add_argument(
        "paths",
        nargs="+",
        help="Files or folders to index.",
    )

    ask_parser = subparsers.add_parser(
        "ask",
        help="Ask a question against the saved index.",
    )
    ask_parser.add_argument(
        "question",
        help="Question to answer from local indexed knowledge.",
    )
    ask_parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Maximum number of sources to use.",
    )

    search_parser = subparsers.add_parser(
        "search",
        help="Search the saved index and print snippets.",
    )
    search_parser.add_argument(
        "question",
        help="Search query.",
    )
    search_parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Maximum number of snippets to show.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    expert = SuperPhase2KnowledgeExpert(index_path=Path(args.index_path))

    if args.command == "index":
        documents = expert.index_paths(args.paths)
        saved_path = expert.save_index()

        print("# Super Phase 2 Knowledge Index")
        print(f"Indexed documents: {len(documents)}")
        print(f"Saved index: {saved_path}")

        return 0

    if args.command == "ask":
        expert.load_index()
        answer = expert.answer(args.question, top_k=args.top_k)

        print(answer.to_markdown())

        return 0

    if args.command == "search":
        expert.load_index()
        snippets = expert.search(args.question, top_k=args.top_k)

        if not snippets:
            print("No matching snippets found in the saved Super Phase 2 index.")
            return 0

        print("# Super Phase 2 Search Results")

        for index, snippet in enumerate(snippets, start=1):
            print()
            print(f"{index}. {snippet.title}")
            print(f"   Path: {snippet.path}")
            print(f"   Lines: {snippet.line_start}-{snippet.line_end}")
            print(f"   Score: {snippet.score:.2f}")
            print(f"   Matched terms: {', '.join(snippet.matched_terms)}")
            print(f"   Preview: {snippet.text.strip().replace(chr(10), ' ')[:240]}")

        return 0

    parser.error("Unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
