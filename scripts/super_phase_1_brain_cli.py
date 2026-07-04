#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.super_phase_1_brain import AssistantBrain  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inside Buddy Super Phase 1 brain CLI.",
    )
    parser.add_argument(
        "command",
        nargs="*",
        help="Plain-English command to classify.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON instead of the readable report.",
    )
    parser.add_argument(
        "--examples",
        action="store_true",
        help="Show example commands.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    brain = AssistantBrain()

    if args.examples:
        print("# Inside Buddy Brain Examples\n")
        for index, example in enumerate(brain.examples(), start=1):
            print(f"{index}. {example}")
        return 0

    if args.command:
        command = " ".join(args.command)
        decision = brain.decide(command)
        print(decision.to_json() if args.json else decision.pretty())
        return 0

    print("Inside Buddy Super Phase 1 Brain")
    print("Type a plain-English command. Type 'exit' to stop.\n")

    while True:
        command = input("inside-buddy> ").strip()
        if command.lower() in {"exit", "quit", "q"}:
            print("Goodbye.")
            return 0

        decision = brain.decide(command)
        print()
        print(decision.pretty())
        print()


if __name__ == "__main__":
    raise SystemExit(main())
