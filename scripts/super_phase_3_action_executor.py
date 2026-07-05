#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


# This makes the script work when we run:
# python scripts/super_phase_3_action_executor.py
#
# Without this, Python may only look inside the scripts/ folder
# and fail to find the main app/ package.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.super_phase_3_action_executor import SafeActionExecutor


def _clean_command(words: list[str]) -> str:
    if not words:
        return ""

    mode_words = {"ask", "plan", "run", "execute"}

    if words[0].lower() in mode_words:
        words = words[1:]

    return " ".join(words).strip()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inside Buddy Super Phase 3 safe file action executor. Plans first; applies only with --apply."
    )

    parser.add_argument(
        "command",
        nargs="*",
        help="Natural language file command, for example: find pdf",
    )

    parser.add_argument(
        "--root",
        default=".",
        help="Folder Inside Buddy is allowed to work inside. Default: current folder.",
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually perform safe file changes. Without this, it is a dry run.",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON output.",
    )

    args = parser.parse_args()

    command = _clean_command(args.command)

    executor = SafeActionExecutor(Path(args.root))
    result = executor.execute(command, apply=args.apply)

    if args.json:
        print(result.to_json())
    else:
        print(executor.render_markdown(result))

    return 0 if result.success() else 1


if __name__ == "__main__":
    raise SystemExit(main())
