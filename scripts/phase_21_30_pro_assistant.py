#!/usr/bin/env python3
"""Phase 21-30 command-line runner for Inside Buddy pro assistant."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.pro_assistant import ProAssistantEngine, phase_21_30_completion_summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inside Buddy Phase 21-30 pro assistant")
    parser.add_argument("command", nargs="*", help="Command to run")
    parser.add_argument("--folder", default="", help="Working folder for search/file actions")
    parser.add_argument("--status", action="store_true", help="Show Phase 21-30 completion status")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.status:
        print("\n".join(phase_21_30_completion_summary()))
        return 0

    command = " ".join(args.command).strip()

    if not command:
        command = input("Inside Buddy command: ").strip()

    engine = ProAssistantEngine(project_root=PROJECT_ROOT)
    response = engine.handle(command, working_folder=args.folder or None)

    print(response.message)

    return 0 if response.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
