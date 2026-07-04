from __future__ import annotations

from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
MAIN_PATH = ROOT_DIR / "app" / "main.py"


HELPER_FUNCTION = '''
def open_phase7_computer_automation_from_main() -> None:
    """Open Phase 7 computer automation menu from the main app."""
    from app.computer_automation_menu import run_computer_automation_menu

    project_root = Path(__file__).resolve().parents[1]
    run_computer_automation_menu(project_root=project_root)
'''


def main() -> None:
    if not MAIN_PATH.exists():
        print(f"Could not find {MAIN_PATH}")
        return

    original = MAIN_PATH.read_text(encoding="utf-8")

    backup_path = MAIN_PATH.with_suffix(f".phase7_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py")
    backup_path.write_text(original, encoding="utf-8")
    print(f"Backup created: {backup_path}")

    if "open_phase7_computer_automation_from_main" in original:
        print("Phase 7 helper already exists in app/main.py.")
        return

    updated = original

    if "from pathlib import Path" not in updated:
        lines = updated.splitlines()

        insert_index = 0
        if lines and lines[0].startswith("#!"):
            insert_index = 1
        if len(lines) > insert_index and lines[insert_index].startswith("from __future__"):
            insert_index += 1

        lines.insert(insert_index, "from pathlib import Path")
        updated = "\n".join(lines) + "\n"

    updated = updated.rstrip() + "\n\n\n" + HELPER_FUNCTION.lstrip()

    MAIN_PATH.write_text(updated, encoding="utf-8")

    print("Phase 7 helper function added safely.")
    print("Now you can call this function from your main menu:")
    print("open_phase7_computer_automation_from_main()")
    print("This script does not guess your menu number, so your existing menu is not broken.")


if __name__ == "__main__":
    main()
