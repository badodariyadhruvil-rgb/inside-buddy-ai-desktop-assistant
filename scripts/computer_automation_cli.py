from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.computer_automation_menu import run_computer_automation_menu


def main() -> None:
    run_computer_automation_menu(project_root=ROOT_DIR)


if __name__ == "__main__":
    main()
