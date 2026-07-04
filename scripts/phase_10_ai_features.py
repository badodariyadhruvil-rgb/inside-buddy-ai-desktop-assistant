"""
Interactive CLI for Phase 10 Future AI Features.

Run:
    python scripts/phase_10_ai_features.py
"""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.future_ai import FutureAIHub  # noqa: E402


def ask(prompt: str, default: str = "") -> str:
    """
    Ask user input with optional default value.

    Example:
        ask("Tone", "professional")

    If user presses Enter, it returns "professional".
    """
    if default:
        value = input(f"{prompt} [{default}]: ").strip()
        return value or default

    return input(f"{prompt}: ").strip()


def print_header(title: str) -> None:
    """Print a clean section heading."""
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def create_email_draft(hub: FutureAIHub) -> None:
    print_header("10A - Email Draft Assistant")

    to = ask("To")
    subject = ask("Subject")
    tone = ask("Tone", "professional")

    print("\nEnter key points. Press Enter on an empty line when done.")
    points = []

    while True:
        line = input("- ").strip()
        if not line:
            break
        points.append(line)

    signature = ask("Signature", "")

    path = hub.email.create_draft(
        to=to,
        subject=subject,
        key_points=points,
        tone=tone,
        signature=signature,
    )

    print(f"\nEmail draft created: {path}")


def create_calendar_event(hub: FutureAIHub) -> None:
    print_header("10B - Calendar Event Creator")

    title = ask("Event title")
    start_time = ask("Start time", "2026-07-05T10:00:00")
    end_time = ask("End time", "2026-07-05T11:00:00")
    location = ask("Location", "")
    description = ask("Description", "")

    result = hub.calendar.create_event(
        title=title,
        start_time=start_time,
        end_time=end_time,
        location=location,
        description=description,
    )

    print("\nEvent saved.")
    print(f"ICS file: {result['ics_path']}")


def scan_code_project(hub: FutureAIHub) -> None:
    print_header("10C - Local Code Assistant")

    root_dir = ask("Project folder", ".")
    result = hub.code.scan_project(root_dir)
    report = hub.code.generate_markdown_report(result)

    report_path = hub.data_dir / "code_report.md"
    report_path.write_text(report, encoding="utf-8")

    print("\nCode scan completed.")
    print(f"Report saved: {report_path}")
    print("\nSummary:")
    print(f"- Files: {result['summary']['total_files']}")
    print(f"- Lines: {result['summary']['total_lines']}")
    print(f"- TODO/FIXME markers: {result['summary']['total_todos']}")


def show_git_status(hub: FutureAIHub) -> None:
    print_header("10D - Git Assistant")

    repo_dir = ask("Repository folder", ".")
    status = hub.git.status(repo_dir)
    branch = hub.git.current_branch(repo_dir)
    commits = hub.git.recent_commits(repo_dir, limit=5)
    diff = hub.git.diff_summary(repo_dir)
    suggestion = hub.git.suggest_commit_message(status)

    print(f"\nCurrent branch: {branch or 'Unknown'}")

    print("\nGit status:")
    print(status or "Working tree clean.")

    print("\nRecent commits:")
    print(commits or "No commits found.")

    print("\nDiff summary:")
    print(diff or "No unstaged diff summary.")

    print("\nSuggested commit message:")
    print(suggestion)


def create_project_task(hub: FutureAIHub) -> None:
    print_header("10E - Project Task Manager")

    title = ask("Task title")
    description = ask("Description", "")
    priority = ask("Priority", "medium")
    due_date = ask("Due date", "")

    task = hub.tasks.create_task(
        title=title,
        description=description,
        priority=priority,
        due_date=due_date or None,
    )

    print(f"\nTask created: {task.id} - {task.title}")


def list_project_tasks(hub: FutureAIHub) -> None:
    print_header("Project Tasks")

    tasks = hub.tasks.list_tasks()

    if not tasks:
        print("No tasks found.")
        return

    for task in tasks:
        print(
            f"- {task.id} | {task.status} | {task.priority} | "
            f"{task.due_date or '-'} | {task.title}"
        )


def create_reminder(hub: FutureAIHub) -> None:
    print_header("10F - Smart Reminder Manager")

    title = ask("Reminder title")
    remind_at = ask("Remind at", "2026-07-05T10:00:00")
    note = ask("Note", "")

    reminder = hub.reminders.create_reminder(
        title=title,
        remind_at=remind_at,
        note=note,
    )

    print(f"\nReminder created: {reminder.id} - {reminder.title}")


def check_due_reminders(hub: FutureAIHub) -> None:
    print_header("Due Reminders")

    due = hub.reminders.due_reminders()

    if not due:
        print("No reminders are due right now.")
        return

    print("Due reminders:")
    for reminder in due:
        print(f"- {reminder.id}: {reminder.title} at {reminder.remind_at}")


def create_meeting_minutes(hub: FutureAIHub) -> None:
    print_header("10G - Meeting Minutes Assistant")

    title = ask("Meeting title")
    attendees_text = ask("Attendees comma separated", "")

    print("\nPaste meeting notes. Press Enter on an empty line when done.")
    lines = []

    while True:
        line = input()
        if not line.strip():
            break
        lines.append(line)

    attendees = [item.strip() for item in attendees_text.split(",") if item.strip()]
    notes = "\n".join(lines)

    path = hub.meetings.create_minutes(
        title=title,
        notes=notes,
        attendees=attendees,
    )

    print(f"\nMeeting minutes created: {path}")


def create_note(hub: FutureAIHub) -> None:
    print_header("10H - Personal Knowledge Manager")

    title = ask("Note title")
    tags_text = ask("Tags comma separated", "")

    print("\nWrite note content. Press Enter on an empty line when done.")
    lines = []

    while True:
        line = input()
        if not line.strip():
            break
        lines.append(line)

    tags = [tag.strip() for tag in tags_text.split(",") if tag.strip()]
    content = "\n".join(lines)

    path = hub.notes.create_note(
        title=title,
        content=content,
        tags=tags,
    )

    print(f"\nNote created: {path}")


def search_notes(hub: FutureAIHub) -> None:
    print_header("Search Notes")

    query = ask("Search query")
    results = hub.notes.search_notes(query)

    if not results:
        print("No matching notes found.")
        return

    for result in results:
        print(f"\n- {result['filename']}")
        print(f"  Score: {result['score']}")
        print(f"  Preview: {result['preview']}")


def create_demo_workflow(hub: FutureAIHub) -> None:
    print_header("10I - Safe Workflow Automation")

    workflow_name = "daily_project_report"

    hub.workflows.register_workflow(
        workflow_name,
        [
            {
                "type": "create_folder",
                "path": "reports",
            },
            {
                "type": "create_text_file",
                "path": "reports/today.txt",
                "content": "Inside Buddy daily project report\n",
            },
            {
                "type": "append_text_file",
                "path": "reports/today.txt",
                "content": "Phase 10 workflow automation is working.\n",
            },
            {
                "type": "note",
                "message": "This workflow is safe because it only writes inside the workflow output folder.",
            },
        ],
    )

    output = hub.workflows.run_workflow(workflow_name)

    print("\nWorkflow executed:")
    for item in output:
        print(f"- {item}")


def list_plugins(hub: FutureAIHub) -> None:
    print_header("10J - Plugin Registry")

    plugins = hub.plugins.list_plugins()

    for plugin in plugins:
        print(f"- {plugin['name']}: {plugin['description']}")


def show_menu() -> None:
    print(
        """
Inside Buddy - Phase 10 Future AI Features

1.  Create email draft
2.  Create calendar event
3.  Scan code project
4.  Show Git status
5.  Create project task
6.  List project tasks
7.  Create reminder
8.  Check due reminders
9.  Create meeting minutes
10. Create knowledge note
11. Search knowledge notes
12. Run demo safe workflow
13. List plugins
0.  Exit
"""
    )


def main() -> None:
    hub = FutureAIHub()

    while True:
        show_menu()
        choice = ask("Choose option")

        try:
            if choice == "1":
                create_email_draft(hub)
            elif choice == "2":
                create_calendar_event(hub)
            elif choice == "3":
                scan_code_project(hub)
            elif choice == "4":
                show_git_status(hub)
            elif choice == "5":
                create_project_task(hub)
            elif choice == "6":
                list_project_tasks(hub)
            elif choice == "7":
                create_reminder(hub)
            elif choice == "8":
                check_due_reminders(hub)
            elif choice == "9":
                create_meeting_minutes(hub)
            elif choice == "10":
                create_note(hub)
            elif choice == "11":
                search_notes(hub)
            elif choice == "12":
                create_demo_workflow(hub)
            elif choice == "13":
                list_plugins(hub)
            elif choice == "0":
                print("Exiting Phase 10 Future AI Features.")
                break
            else:
                print("Invalid option. Please choose again.")
        except Exception as error:
            print(f"\nError: {error}")


if __name__ == "__main__":
    main()
