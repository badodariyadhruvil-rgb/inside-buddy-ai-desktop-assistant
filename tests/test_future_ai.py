from __future__ import annotations

from pathlib import Path

from app.future_ai import (
    CalendarAssistant,
    CodeAssistant,
    EmailAssistant,
    FutureAIHub,
    GitAssistant,
    MeetingAssistant,
    PersonalKnowledgeManager,
    ProjectManager,
    ReminderManager,
    WorkflowAutomation,
)


def test_email_draft_creation(tmp_path: Path) -> None:
    assistant = EmailAssistant(tmp_path / "drafts")

    path = assistant.create_draft(
        to="Professor",
        subject="Project Update",
        key_points=["Phase 10 is implemented", "Tests are added"],
        tone="professional",
        signature="Dhruvil",
    )

    text = path.read_text(encoding="utf-8")

    assert path.exists()
    assert "Project Update" in text
    assert "Phase 10 is implemented" in text
    assert "Tests are added" in text
    assert "Dhruvil" in text


def test_email_improve_message() -> None:
    assistant = EmailAssistant()

    result = assistant.improve_message(
        "please check the attached file",
        tone="professional",
    )

    assert "Hello" in result
    assert "please check the attached file" in result
    assert "Best regards" in result


def test_email_summary_extracts_actions_and_questions() -> None:
    assistant = EmailAssistant()

    result = assistant.summarize_email_text(
        "Hello. Please send the report by Friday. Can you confirm the meeting?"
    )

    assert result["sentence_count"] >= 2
    assert result["action_items"]
    assert result["questions"]


def test_calendar_event_creates_ics(tmp_path: Path) -> None:
    assistant = CalendarAssistant(tmp_path / "calendar")

    result = assistant.create_event(
        title="Inside Buddy Review",
        start_time="2026-07-05T10:00:00",
        end_time="2026-07-05T11:00:00",
        location="Library",
        description="Review Phase 10 progress",
    )

    ics_path = Path(result["ics_path"])
    text = ics_path.read_text(encoding="utf-8")

    assert ics_path.exists()
    assert "BEGIN:VEVENT" in text
    assert "SUMMARY:Inside Buddy Review" in text
    assert "LOCATION:Library" in text
    assert len(assistant.list_events()) == 1


def test_calendar_rejects_invalid_time(tmp_path: Path) -> None:
    assistant = CalendarAssistant(tmp_path / "calendar")

    try:
        assistant.create_event(
            title="Wrong Event",
            start_time="2026-07-05T11:00:00",
            end_time="2026-07-05T10:00:00",
        )
    except ValueError as error:
        assert "end_time must be after start_time" in str(error)
    else:
        raise AssertionError("Expected ValueError for invalid event time")


def test_code_assistant_scans_python_project(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()

    source = project / "main.py"
    source.write_text(
        "class App:\n"
        "    pass\n\n"
        "def run():\n"
        "    pass\n\n"
        "# TODO: add CLI\n",
        encoding="utf-8",
    )

    assistant = CodeAssistant()
    result = assistant.scan_project(project)
    report = assistant.generate_markdown_report(result)

    assert result["summary"]["total_files"] == 1
    assert result["summary"]["total_todos"] == 1
    assert result["files"][0]["python_classes"] == ["App"]
    assert result["files"][0]["python_functions"] == ["run"]
    assert "Local Code Assistant Report" in report


def test_code_assistant_ignores_non_code_files(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()

    (project / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (project / "image.png").write_bytes(b"fake image data")

    assistant = CodeAssistant()
    result = assistant.scan_project(project)

    assert result["summary"]["total_files"] == 1
    assert result["files"][0]["path"] == "main.py"


def test_git_commit_message_suggestion_full_feature() -> None:
    status = (
        " M app/future_ai.py\n"
        " A tests/test_future_ai.py\n"
        " A docs/phase_10_future_ai_features.md"
    )

    message = GitAssistant.suggest_commit_message(status)

    assert message == "Add feature implementation with tests and documentation"


def test_git_commit_message_suggestion_no_changes() -> None:
    message = GitAssistant.suggest_commit_message("")

    assert message == "No changes to commit"


def test_project_manager_create_update_and_report(tmp_path: Path) -> None:
    manager = ProjectManager(tmp_path / "tasks.json")

    task = manager.create_task(
        title="Build Phase 10",
        description="Add future AI features",
        priority="high",
        due_date="2026-07-05",
    )

    updated = manager.update_task(task.id, status="done")

    assert updated is not None
    assert updated.status == "done"
    assert len(manager.list_tasks()) == 1
    assert "Build Phase 10" in manager.markdown_report()


def test_project_manager_delete_task(tmp_path: Path) -> None:
    manager = ProjectManager(tmp_path / "tasks.json")

    task = manager.create_task(
        title="Temporary task",
        priority="low",
    )

    deleted = manager.delete_task(task.id)

    assert deleted is True
    assert manager.list_tasks() == []


def test_project_manager_rejects_wrong_priority(tmp_path: Path) -> None:
    manager = ProjectManager(tmp_path / "tasks.json")

    try:
        manager.create_task(
            title="Bad priority task",
            priority="super_high",
        )
    except ValueError as error:
        assert "Invalid priority" in str(error)
    else:
        raise AssertionError("Expected ValueError for invalid priority")


def test_reminder_manager_due_reminders(tmp_path: Path) -> None:
    manager = ReminderManager(tmp_path / "reminders.json")

    reminder = manager.create_reminder(
        title="Submit report",
        remind_at="2026-07-04T10:00:00",
        note="Upload final report",
    )

    due = manager.due_reminders(now="2026-07-04T11:00:00")

    assert len(due) == 1
    assert due[0].id == reminder.id

    completed = manager.mark_done(reminder.id)

    assert completed is not None
    assert completed.status == "done"


def test_reminder_manager_not_due_yet(tmp_path: Path) -> None:
    manager = ReminderManager(tmp_path / "reminders.json")

    manager.create_reminder(
        title="Future reminder",
        remind_at="2026-07-04T12:00:00",
    )

    due = manager.due_reminders(now="2026-07-04T11:00:00")

    assert due == []


def test_meeting_assistant_creates_minutes(tmp_path: Path) -> None:
    assistant = MeetingAssistant(tmp_path / "meetings")

    path = assistant.create_minutes(
        title="Phase 10 Sync",
        attendees=["Dhruvil", "Inside Buddy"],
        notes=(
            "We decided to complete Phase 10 in one sprint.\n"
            "Please update documentation.\n"
            "Can we test all modules?"
        ),
    )

    text = path.read_text(encoding="utf-8")

    assert path.exists()
    assert "Phase 10 Sync" in text
    assert "Dhruvil" in text
    assert "We decided to complete Phase 10" in text
    assert "Please update documentation" in text
    assert "Can we test all modules?" in text


def test_meeting_assistant_summary_structure(tmp_path: Path) -> None:
    assistant = MeetingAssistant(tmp_path / "meetings")

    result = assistant.summarize_notes(
        "Team agreed to finish Phase 10. "
        "Action: test all files. "
        "What is next?"
    )

    assert result["summary"]
    assert result["decisions"]
    assert result["action_items"]
    assert result["questions"]


def test_personal_knowledge_manager_create_and_search(tmp_path: Path) -> None:
    manager = PersonalKnowledgeManager(tmp_path / "notes")

    path = manager.create_note(
        title="ROS2 Learning",
        content="ROS2 topics and messages are important for robot communication.",
        tags=["robotics", "ros2"],
    )

    results = manager.search_notes("robot communication")

    assert path.exists()
    assert results
    assert "ROS2" in results[0]["preview"]


def test_personal_knowledge_manager_empty_search(tmp_path: Path) -> None:
    manager = PersonalKnowledgeManager(tmp_path / "notes")

    manager.create_note(
        title="Inside Buddy",
        content="This is a desktop assistant project.",
        tags=["ai"],
    )

    results = manager.search_notes("")

    assert results == []


def test_workflow_automation_runs_safe_workflow(tmp_path: Path) -> None:
    automation = WorkflowAutomation(
        storage_path=tmp_path / "workflows.json",
        workspace=tmp_path / "output",
    )

    automation.register_workflow(
        "demo",
        [
            {
                "type": "create_folder",
                "path": "reports",
            },
            {
                "type": "create_text_file",
                "path": "reports/result.txt",
                "content": "Hello Phase 10",
            },
        ],
    )

    output = automation.run_workflow("demo")

    assert len(output) == 2
    assert (tmp_path / "output" / "reports" / "result.txt").exists()
    assert (tmp_path / "output" / "reports" / "result.txt").read_text(
        encoding="utf-8"
    ) == "Hello Phase 10"


def test_workflow_automation_blocks_unsafe_path(tmp_path: Path) -> None:
    automation = WorkflowAutomation(
        storage_path=tmp_path / "workflows.json",
        workspace=tmp_path / "output",
    )

    automation.register_workflow(
        "unsafe",
        [
            {
                "type": "create_text_file",
                "path": "../outside.txt",
                "content": "This should be blocked",
            },
        ],
    )

    try:
        automation.run_workflow("unsafe")
    except ValueError as error:
        assert "Unsafe workflow path blocked" in str(error)
    else:
        raise AssertionError("Expected unsafe workflow path to be blocked")


def test_workflow_automation_rejects_unknown_step(tmp_path: Path) -> None:
    automation = WorkflowAutomation(
        storage_path=tmp_path / "workflows.json",
        workspace=tmp_path / "output",
    )

    try:
        automation.register_workflow(
            "bad",
            [
                {
                    "type": "run_shell_command",
                    "command": "rm -rf /",
                },
            ],
        )
    except ValueError as error:
        assert "Unsupported workflow step type" in str(error)
    else:
        raise AssertionError("Expected unknown workflow step type to be rejected")


def test_future_ai_hub_plugins(tmp_path: Path) -> None:
    hub = FutureAIHub(tmp_path / "hub")

    plugins = hub.plugins.list_plugins()
    plugin_names = {plugin["name"] for plugin in plugins}

    assert "email.create_draft" in plugin_names
    assert "calendar.create_event" in plugin_names
    assert "code.scan_project" in plugin_names
    assert "git.status" in plugin_names
    assert "task.create" in plugin_names
    assert "reminder.create" in plugin_names
    assert "meeting.create_minutes" in plugin_names
    assert "note.create" in plugin_names
    assert "workflow.run" in plugin_names

    task = hub.plugins.run(
        "task.create",
        title="Test plugin task",
        description="Created through plugin registry",
        priority="medium",
    )

    assert task["title"] == "Test plugin task"


def test_future_ai_hub_email_plugin(tmp_path: Path) -> None:
    hub = FutureAIHub(tmp_path / "hub")

    draft_path = hub.plugins.run(
        "email.create_draft",
        to="Team",
        subject="Plugin Email",
        key_points=["This email was created through the plugin system."],
        tone="friendly",
    )

    path = Path(draft_path)

    assert path.exists()
    assert "Plugin Email" in path.read_text(encoding="utf-8")


def test_future_ai_hub_missing_plugin(tmp_path: Path) -> None:
    hub = FutureAIHub(tmp_path / "hub")

    try:
        hub.plugins.run("missing.plugin")
    except KeyError as error:
        assert "Plugin not found" in str(error)
    else:
        raise AssertionError("Expected KeyError for missing plugin")


def test_git_commit_message_suggestion_full_feature() -> None:
    status = (
        " M app/future_ai.py\n"
        " A tests/test_future_ai.py\n"
        " A docs/phase_10_future_ai_features.md"
    )

    message = GitAssistant.suggest_commit_message(status)

    assert message == "Add feature implementation with tests and documentation"


def test_git_commit_message_suggestion_no_changes() -> None:
    message = GitAssistant.suggest_commit_message("")

    assert message == "No changes to commit"


def test_project_manager_create_update_and_report(tmp_path: Path) -> None:
    manager = ProjectManager(tmp_path / "tasks.json")

    task = manager.create_task(
        title="Build Phase 10",
        description="Add future AI features",
        priority="high",
        due_date="2026-07-05",
    )

    updated = manager.update_task(task.id, status="done")

    assert updated is not None
    assert updated.status == "done"
    assert len(manager.list_tasks()) == 1
    assert "Build Phase 10" in manager.markdown_report()


def test_project_manager_delete_task(tmp_path: Path) -> None:
    manager = ProjectManager(tmp_path / "tasks.json")

    task = manager.create_task(
        title="Temporary task",
        priority="low",
    )

    deleted = manager.delete_task(task.id)

    assert deleted is True
    assert manager.list_tasks() == []


def test_project_manager_rejects_wrong_priority(tmp_path: Path) -> None:
    manager = ProjectManager(tmp_path / "tasks.json")

    try:
        manager.create_task(
            title="Bad priority task",
            priority="super_high",
        )
    except ValueError as error:
        assert "Invalid priority" in str(error)
    else:
        raise AssertionError("Expected ValueError for invalid priority")


def test_reminder_manager_due_reminders(tmp_path: Path) -> None:
    manager = ReminderManager(tmp_path / "reminders.json")

    reminder = manager.create_reminder(
        title="Submit report",
        remind_at="2026-07-04T10:00:00",
        note="Upload final report",
    )

    due = manager.due_reminders(now="2026-07-04T11:00:00")

    assert len(due) == 1
    assert due[0].id == reminder.id

    completed = manager.mark_done(reminder.id)

    assert completed is not None
    assert completed.status == "done"


def test_reminder_manager_not_due_yet(tmp_path: Path) -> None:
    manager = ReminderManager(tmp_path / "reminders.json")

    manager.create_reminder(
        title="Future reminder",
        remind_at="2026-07-04T12:00:00",
    )

    due = manager.due_reminders(now="2026-07-04T11:00:00")

    assert due == []


def test_meeting_assistant_creates_minutes(tmp_path: Path) -> None:
    assistant = MeetingAssistant(tmp_path / "meetings")

    path = assistant.create_minutes(
        title="Phase 10 Sync",
        attendees=["Dhruvil", "Inside Buddy"],
        notes=(
            "We decided to complete Phase 10 in one sprint.\n"
            "Please update documentation.\n"
            "Can we test all modules?"
        ),
    )

    text = path.read_text(encoding="utf-8")

    assert path.exists()
    assert "Phase 10 Sync" in text
    assert "Dhruvil" in text
    assert "We decided to complete Phase 10" in text
    assert "Please update documentation" in text
    assert "Can we test all modules?" in text


def test_meeting_assistant_summary_structure(tmp_path: Path) -> None:
    assistant = MeetingAssistant(tmp_path / "meetings")

    result = assistant.summarize_notes(
        "Team agreed to finish Phase 10. "
        "Action: test all files. "
        "What is next?"
    )

    assert result["summary"]
    assert result["decisions"]
    assert result["action_items"]
    assert result["questions"]


def test_personal_knowledge_manager_create_and_search(tmp_path: Path) -> None:
    manager = PersonalKnowledgeManager(tmp_path / "notes")

    path = manager.create_note(
        title="ROS2 Learning",
        content="ROS2 topics and messages are important for robot communication.",
        tags=["robotics", "ros2"],
    )

    results = manager.search_notes("robot communication")

    assert path.exists()
    assert results
    assert "ROS2" in results[0]["preview"]


def test_personal_knowledge_manager_empty_search(tmp_path: Path) -> None:
    manager = PersonalKnowledgeManager(tmp_path / "notes")

    manager.create_note(
        title="Inside Buddy",
        content="This is a desktop assistant project.",
        tags=["ai"],
    )

    results = manager.search_notes("")

    assert results == []


def test_workflow_automation_runs_safe_workflow(tmp_path: Path) -> None:
    automation = WorkflowAutomation(
        storage_path=tmp_path / "workflows.json",
        workspace=tmp_path / "output",
    )

    automation.register_workflow(
        "demo",
        [
            {
                "type": "create_folder",
                "path": "reports",
            },
            {
                "type": "create_text_file",
                "path": "reports/result.txt",
                "content": "Hello Phase 10",
            },
        ],
    )

    output = automation.run_workflow("demo")

    assert len(output) == 2
    assert (tmp_path / "output" / "reports" / "result.txt").exists()
    assert (tmp_path / "output" / "reports" / "result.txt").read_text(
        encoding="utf-8"
    ) == "Hello Phase 10"


def test_workflow_automation_blocks_unsafe_path(tmp_path: Path) -> None:
    automation = WorkflowAutomation(
        storage_path=tmp_path / "workflows.json",
        workspace=tmp_path / "output",
    )

    automation.register_workflow(
        "unsafe",
        [
            {
                "type": "create_text_file",
                "path": "../outside.txt",
                "content": "This should be blocked",
            },
        ],
    )

    try:
        automation.run_workflow("unsafe")
    except ValueError as error:
        assert "Unsafe workflow path blocked" in str(error)
    else:
        raise AssertionError("Expected unsafe workflow path to be blocked")


def test_workflow_automation_rejects_unknown_step(tmp_path: Path) -> None:
    automation = WorkflowAutomation(
        storage_path=tmp_path / "workflows.json",
        workspace=tmp_path / "output",
    )

    try:
        automation.register_workflow(
            "bad",
            [
                {
                    "type": "run_shell_command",
                    "command": "rm -rf /",
                },
            ],
        )
    except ValueError as error:
        assert "Unsupported workflow step type" in str(error)
    else:
        raise AssertionError("Expected unknown workflow step type to be rejected")


def test_future_ai_hub_plugins(tmp_path: Path) -> None:
    hub = FutureAIHub(tmp_path / "hub")

    plugins = hub.plugins.list_plugins()
    plugin_names = {plugin["name"] for plugin in plugins}

    assert "email.create_draft" in plugin_names
    assert "calendar.create_event" in plugin_names
    assert "code.scan_project" in plugin_names
    assert "git.status" in plugin_names
    assert "task.create" in plugin_names
    assert "reminder.create" in plugin_names
    assert "meeting.create_minutes" in plugin_names
    assert "note.create" in plugin_names
    assert "workflow.run" in plugin_names

    task = hub.plugins.run(
        "task.create",
        title="Test plugin task",
        description="Created through plugin registry",
        priority="medium",
    )

    assert task["title"] == "Test plugin task"


def test_future_ai_hub_email_plugin(tmp_path: Path) -> None:
    hub = FutureAIHub(tmp_path / "hub")

    draft_path = hub.plugins.run(
        "email.create_draft",
        to="Team",
        subject="Plugin Email",
        key_points=["This email was created through the plugin system."],
        tone="friendly",
    )

    path = Path(draft_path)

    assert path.exists()
    assert "Plugin Email" in path.read_text(encoding="utf-8")


def test_future_ai_hub_missing_plugin(tmp_path: Path) -> None:
    hub = FutureAIHub(tmp_path / "hub")

    try:
        hub.plugins.run("missing.plugin")
    except KeyError as error:
        assert "Plugin not found" in str(error)
    else:
        raise AssertionError("Expected KeyError for missing plugin")
