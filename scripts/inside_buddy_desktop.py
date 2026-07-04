"""
Phase 12 launcher for Inside Buddy Desktop App.

This script makes it easy to start the desktop GUI from Terminal.

Why this script exists:
- Running app/desktop_app.py directly can sometimes cause import path issues.
- This launcher safely adds the project root to sys.path.
- Then it starts the desktop app.
"""

from __future__ import annotations

import sys
from pathlib import Path


def _add_project_root_to_python_path() -> None:
    """
    Add the project root to Python's import path.

    This allows imports like:
        from app.desktop_app import main
    """
    script_path = Path(__file__).resolve()
    project_root = script_path.parents[1]

    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))


def main() -> None:
    """
    Start the Inside Buddy desktop app.
    """
    _add_project_root_to_python_path()

    from app.desktop_app import main as desktop_main

    desktop_main()


if __name__ == "__main__":
    main()
