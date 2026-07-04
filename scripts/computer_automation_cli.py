from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.computer_automation import AutomationResult, ComputerAutomation


def print_result(result: AutomationResult) -> None:
    status = "SUCCESS" if result.success else "FAILED"
    print(f"\n[{status}] {result.message}")

    if result.details:
        print("Details:")
        print(json.dumps(result.details, indent=2, ensure_ascii=False))


def ask_path(prompt: str) -> Path:
    return Path(input(prompt).strip()).expanduser()


def main() -> None:
    approved_scripts_dir = ROOT_DIR / "approved_scripts"
    approved_scripts_dir.mkdir(parents=True, exist_ok=True)

    automation = ComputerAutomation(approved_scripts_dir=approved_scripts_dir)

    while True:
        print("\nInside Buddy - Phase 7A Computer Automation")
        print("------------------------------------------------")
        print("1. Open application")
        print("2. Close application")
        print("3. Launch website")
        print("4. Create folder")
        print("5. Reveal file/folder in Finder")
        print("6. Set system volume")
        print("7. Change wallpaper")
        print("8. Organize folder by type - dry run")
        print("9. Organize folder by type - move files")
        print("10. Empty Trash")
        print("11. Run approved script")
        print("12. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            app_name = input("Application name, for example TextEdit or Calculator: ").strip()
            print_result(automation.open_application(app_name))

        elif choice == "2":
            app_name = input("Application name to close: ").strip()
            confirmation = input(f'Type exactly "CLOSE {app_name}" to confirm: ').strip()
            if confirmation == f"CLOSE {app_name}":
                print_result(automation.close_application(app_name))
            else:
                print("Close cancelled. Confirmation did not match.")

        elif choice == "3":
            url = input("Website URL, for example https://www.google.com: ").strip()
            print_result(automation.launch_website(url))

        elif choice == "4":
            folder_path = ask_path("Folder path to create: ")
            print_result(automation.create_folder(folder_path))

        elif choice == "5":
            target_path = ask_path("File or folder path to reveal in Finder: ")
            print_result(automation.reveal_in_finder(target_path))

        elif choice == "6":
            raw_volume = input("Volume percentage 0 to 100: ").strip()
            try:
                volume = int(raw_volume)
            except ValueError:
                print("Please enter a valid number.")
                continue
            print_result(automation.set_system_volume(volume))

        elif choice == "7":
            image_path = ask_path("Wallpaper image path: ")
            print_result(automation.change_wallpaper(image_path))

        elif choice == "8":
            folder_path = ask_path("Folder path to preview organization: ")
            print_result(automation.organize_folder_by_type(folder_path, dry_run=True))

        elif choice == "9":
            folder_path = ask_path("Folder path to organize: ")
            print("This will move files into type-based folders inside the selected folder.")
            confirmation = input('Type exactly "ORGANIZE" to confirm: ').strip()
            if confirmation == "ORGANIZE":
                print_result(automation.organize_folder_by_type(folder_path, dry_run=False))
            else:
                print("Organization cancelled.")

        elif choice == "10":
            print("This will empty your Mac Trash. This can remove files permanently.")
            confirmation = input('Type exactly "EMPTY TRASH" to confirm: ').strip()
            print_result(automation.empty_trash(confirmation))

        elif choice == "11":
            print(f"Approved scripts folder: {approved_scripts_dir}")
            script_path = ask_path("Script path to run: ")
            print_result(automation.execute_approved_script(script_path))

        elif choice == "12":
            print("Exiting Phase 7A automation menu.")
            break

        else:
            print("Invalid choice. Please choose a number from 1 to 12.")


if __name__ == "__main__":
    main()
