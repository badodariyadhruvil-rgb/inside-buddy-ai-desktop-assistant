"""Utilities for making command-line scripts work from the project root.

When we run a script like:

    python scripts/image_cleanup.py

Python starts module lookup from the scripts/ folder.
This helper adds the project root to sys.path so imports like
'app.image_cleanup' work correctly.
"""

from __future__ import annotations

from pathlib import Path
import sys


def add_project_root_to_python_path() -> None:
    """Add the project root folder to Python's import path."""

    project_root = Path(__file__).resolve().parents[1]
    project_root_text = str(project_root)

    if project_root_text not in sys.path:
        sys.path.insert(0, project_root_text)
