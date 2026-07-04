from __future__ import annotations

from pathlib import Path

from app.automation_history import AutomationHistory
from app.computer_automation import AutomationResult


def test_history_records_and_reads_recent_entries(tmp_path: Path) -> None:
    history = AutomationHistory(tmp_path / "history.jsonl")
    result = AutomationResult(True, "test_action", "Done", {"value": 1})

    history.record(result, user_command="test command")
    entries = history.read_recent(limit=1)

    assert len(entries) == 1
    assert entries[0].action == "test_action"
    assert entries[0].success is True
    assert entries[0].message == "Done"
    assert entries[0].user_command == "test command"
    assert entries[0].details == {"value": 1}


def test_history_clear_removes_entries(tmp_path: Path) -> None:
    history = AutomationHistory(tmp_path / "history.jsonl")
    result = AutomationResult(True, "test_action", "Done")

    history.record(result)
    history.clear()

    assert history.read_recent() == []
