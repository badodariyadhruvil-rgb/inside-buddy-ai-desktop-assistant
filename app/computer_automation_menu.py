from __future__ import annotations

import json
from pathlib import Path

from app.automation_history import AutomationHistory
from app.computer_automation import AutomationResult, ComputerAutomation
from app.computer_automation_intent import (
    execute_automation_command,
    parse_automation_command,
)


def print_automation_result(result: AutomationResult) -> None:
    status = "SUCCESS" if result.success else "FAILED"
    print(f"\n[{status}] {result.message}")

    if result.details:
        print("Details:")
        print(json.dumps(result.details, indent=2, ensure_ascii=False))


def ask_path(prompt: str) -> Path:
    return Path(input(prompt).strip()).expanduser()


def record_and_print(
    history: AutomationHistory,
    result: AutomationResult,
    user_command: str | None = None,
) -> None:
    history.record(result, user_command=user_command)
    print_automation_result(result)


def print_recent_history(history: AutomationHistory, limit: int = 10) -> None:
    entries = history.read_recent(limit=limit)

    if not entries:
        print("\nNo automation history found yet.")
        return

    print(f"\nLast {len(entries)} automation action(s):")
    print("------------------------------------------------")

    for entry in entries:
        status = "SUCCESS" if entry.success else "FAILED"
        command_text = f" | Command: {entry.user_command}" if entry.user_command else ""

        print(f"{entry.timestamp} | {status} | {entry.action}{command_text}")
        print(f"Message: {entry.message}")
        print("------------------------------------------------")


def run_natural_language_automation(
    automation: ComputerAutomation,
    history: AutomationHistory,
) -> None:
    print("\nNatural-language automation examples:")
    print("------------------------------------------------")
    print("open calculator")
    print("launch https://www.google.com")
    print("create folder demo_phase_7")
    print("create a folder on desktop called invoices")
    print("set volume to 40")
    print("get volume")
    print("mute volume")
    print("unmute volume")
    print("battery status")
    print("organize ~/Downloads dry run")
    print("empty trash")

    user_command = input("\nEnter command: ").strip()
    parsed_command = parse_automation_command(user_command)

    if parsed_command is None:
        print("Could not understand that command yet.")
        return

    print(f"\nUnderstood action: {parsed_command.description or parsed_command.action}")

    confirmation = None

    if parsed_command.requires_confirmation:
        print("This action is protected.")
        print(f'Required confirmation: "{parsed_command.confirmation_phrase}"')
        confirmation = input("Type confirmation: ").strip()

    result = execute_automation_command(
        automation=automation,
        command=parsed_command,
        history=history,
        user_command=user_command,
        confirmation=confirmation,
    )

    print_automation_result(result)


def run_computer_automation_menu(project_root: Path | str | None = None) -> None:
    root_dir = Path(project_root).resolve() if project_root else Path.cwd().resolve()

    approved_scripts_dir = root_dir / "approved_scripts"
    approved_scripts_dir.mkdir(parents=True, exist_ok=True)

    history_path = root_dir / "storage" / "automation_history.jsonl"
    history = AutomationHistory(history_path)

    automation = ComputerAutomation(approved_scripts_dir=approved_scripts_dir)

    while True:
        print("\nInside Buddy - Phase 7 Computer Automation")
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
        print("12. Natural-language automation command")
        print("13. Show automation history")
        print("14. Get battery status")
        print("15. Get current volume")
        print("16. Mute volume")
        print("17. Unmute volume")
        print("18. Sleep display")
        print("19. Back to main menu / Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            app_name = input("Application name, for example TextEdit or Calculator: ").strip()
            result = automation.open_application(app_name)
            record_and_print(history, result)

        elif choice == "2":
            app_name = input("Application name to close: ").strip()
            confirmation = input(f'Type exactly "CLOSE {app_name}" to confirm: ').strip()

            if confirmation == f"CLOSE {app_name}":
                result = automation.close_application(app_name)
                record_and_print(history, result)
            else:
                print("Close cancelled. Confirmation did not match.")

        elif choice == "3":
            url = input("Website URL, for example https://www.google.com: ").strip()
            result = automation.launch_website(url)
            record_and_print(history, result)

        elif choice == "4":
            folder_path = ask_path("Folder path to create: ")
            result = automation.create_folder(folder_path)
            record_and_print(history, result)

        elif choice == "5":
            target_path = ask_path("File or folder path to reveal in Finder: ")
            result = automation.reveal_in_finder(target_path)
            record_and_print(history, result)

        elif choice == "6":
            raw_volume = input("Volume percentage 0 to 100: ").strip()

            try:
                volume = int(raw_volume)
            except ValueError:
                print("Please enter a valid number.")
                continue

            result = automation.set_system_volume(volume)
            record_and_print(history, result)

        elif choice == "7":
            image_path = ask_path("Wallpaper image path: ")
            result = automation.change_wallpaper(image_path)
            record_and_print(history, result)

        elif choice == "8":
            folder_path = ask_path("Folder path to preview organization: ")
            result = automation.organize_folder_by_type(folder_path, dry_run=True)
            record_and_print(history, result)

        elif choice == "9":
            folder_path = ask_path("Folder path to organize: ")
            print("This will move files into type-based folders inside the selected folder.")
            confirmation = input('Type exactly "ORGANIZE" to confirm: ').strip()

            if confirmation == "ORGANIZE":
                result = automation.organize_folder_by_type(folder_path, dry_run=False)
                record_and_print(history, result)
            else:
                print("Organization cancelled.")

        elif choice == "10":
            print("This will empty your Mac Trash. This can remove files permanently.")
            confirmation = input('Type exactly "EMPTY TRASH" to confirm: ').strip()
            result = automation.empty_trash(confirmation)
            record_and_print(history, result)

        elif choice == "11":
            print(f"Approved scripts folder: {approved_scripts_dir}")
            script_path = ask_path("Script path to run: ")
            confirmation = input('Type exactly "RUN SCRIPT" to confirm: ').strip()

            if confirmation == "RUN SCRIPT":
                result = automation.execute_approved_script(script_path)
                record_and_print(history, result)
            else:
                print("Script execution cancelled.")

        elif choice == "12":
            run_natural_language_automation(automation, history)

        elif choice == "13":
            print_recent_history(history)

        elif choice == "14":
            result = automation.get_battery_status()
            record_and_print(history, result)

        elif choice == "15":
            result = automation.get_system_volume()
            record_and_print(history, result)

        elif choice == "16":
            result = automation.mute_system_volume()
            record_and_print(history, result)

        elif choice == "17":
            result = automation.unmute_system_volume()
            record_and_print(history, result)

        elif choice == "18":
            print("This will sleep or turn off the display.")
            confirmation = input('Type exactly "SLEEP DISPLAY" to confirm: ').strip()

            if confirmation == "SLEEP DISPLAY":
                result = automation.sleep_display()
                record_and_print(history, result)
            else:
                print("Sleep display cancelled.")

        elif choice == "19":
            print("Leaving computer automation menu.")
            break

        else:
            print("Invalid choice. Please choose a number from 1 to 19.")
