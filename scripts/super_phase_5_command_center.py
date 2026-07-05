#!/usr/bin/env python3
"""
CLI entry point for Inside Buddy Super Phase 5 Command Center.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.super_phase_5_command_center import CommandCenter, CommandCenterConfig


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inside Buddy Super Phase 5 Command Center",
    )

    parser.add_argument(
        "command",
        nargs="*",
        help="Plain-English command, for example: 'ask What can Inside Buddy do?'",
    )

    parser.add_argument(
        "--project-root",
        default=str(PROJECT_ROOT),
        help="Path to the Inside Buddy project root.",
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=90,
        help="Timeout in seconds for child engine scripts.",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    command = " ".join(args.command).strip()

    if not command:
        command = "help"

    config = CommandCenterConfig(
        project_root=Path(args.project_root),
        python_executable=sys.executable,
        timeout_seconds=args.timeout,
    )

    center = CommandCenter(config)
    result = center.handle(command)

    print(result.to_markdown())

    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
