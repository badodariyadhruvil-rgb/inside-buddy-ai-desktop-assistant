from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]


def run_command(command: list[str]) -> None:
    subprocess.run(command, cwd=ROOT_DIR, check=False)


def main() -> None:
    while True:
        print("\nInside Buddy Launcher")
        print("---------------------")
        print("1. Run normal Inside Buddy main app")
        print("2. Run Phase 7 computer automation")
        print("3. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            run_command([sys.executable, "app/main.py"])
        elif choice == "2":
            run_command([sys.executable, "scripts/computer_automation_cli.py"])
        elif choice == "3":
            print("Goodbye.")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
