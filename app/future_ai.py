"""
Phase 10 - Future AI Features Hub

This module adds safe local foundations for future assistant features:

1. Email assistance
2. Calendar event export
3. Local code assistant
4. Git helper
5. Project task manager
6. Smart reminders
7. Meeting summaries
8. Personal knowledge manager
9. Safe workflow automation
10. Plugin architecture

Important:
- This phase intentionally avoids real Gmail/Google Calendar login.
- Real account integrations can be added later through plugins.
- Everything here works locally and safely on your MacBook.
"""

from __future__ import annotations

import json
import re
import subprocess
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


DEFAULT_DATA_DIR = Path(".inside_buddy_data") / "phase_10"


def _now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def _safe_slug(text: str, max_length: int = 70) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower())
    cleaned = cleaned.strip("-")
    return cleaned[:max_length] or "untitled"


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, data: Any) -> None:
    _ensure_parent(path)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _parse_datetime(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value

    normalized = value.strip().replace(" ", "T")
    normalized = normalized.replace("Z", "+00:00")
    return datetime.fromisoformat(normalized)


def _to_utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value

    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _split_sentences(text: str) -> list[str]:
    raw_parts = re.split(r"[\n.!?]+", text)
    return [part.strip() for part in raw_parts if part.strip()]


def _extract_action_items(text: str, limit: int = 10) -> list[str]:
    action_keywords = [
        "please",
        "action",
        "need to",
        "needs to",
        "must",
        "should",
        "can you",
        "could you",
        "follow up",
        "deadline",
        "by ",
        "todo",
    ]

    items: list[str] = []

    for sentence in _split_sentences(text):
        lower = sentence.lower()
        if any(keyword in lower for keyword in action_keywords):
            cleaned = sentence.strip(" -•\t")
            if cleaned and cleaned not in items:
                items.append(cleaned)

    return items[:limit]


def _extract_questions(text: str, limit: int = 10) -> list[str]:
    questions: list[str] = []

    for line in text.splitlines():
        cleaned = line.strip(" -•\t")
        if cleaned.endswith("?") and cleaned not in questions:
            questions.append(cleaned)

    for match in re.findall(r"([^.?!\n]+\?)", text):
        cleaned = match.strip(" -•\t")
        if cleaned and cleaned not in questions:
            questions.append(cleaned)

    return questions[:limit]


@dataclass
class EmailDraft:
    to: str
    subject: str
    body: str
    tone: str
    created_at: str


@dataclass
class CalendarEvent:
    id: str
    title: str
    start_time: str
    end_time: str
    location: str
    description: str
    created_at: str


@dataclass
class ProjectTask:
    id: str
    title: str
    description: str
    status: str
    priority: str
    due_date: str | None
    labels: list[str]
    created_at: str
    updated_at: str


@dataclass
class Reminder:
    id: str
    title: str
    remind_at: str
    note: str
    status: str
    created_at: str
    completed_at: str | None


@dataclass
class Note:
    id: str
    title: str
    content: str
    tags: list[str]
    created_at: str
    updated_at: str


@dataclass
class PluginAction:
    name: str
    description: str
    handler: Callable[..., Any]


class EmailAssistant:
    """
    Local email helper.

    It does not send emails.
    It creates reviewable Markdown drafts on your computer.
    """

    def __init__(self, drafts_dir: Path = DEFAULT_DATA_DIR / "email_drafts") -> None:
        self.drafts_dir = Path(drafts_dir)
        self.drafts_dir.mkdir(parents=True, exist_ok=True)

    def create_draft(
        self,
        to: str,
        subject: str,
        key_points: str | list[str],
        tone: str = "professional",
        signature: str = "",
    ) -> Path:
        if isinstance(key_points, str):
            points = [line.strip() for line in key_points.splitlines() if line.strip()]
        else:
            points = [str(point).strip() for point in key_points if str(point).strip()]

        greeting_name = to.strip() or "there"
        tone = tone.lower().strip() or "professional"

        if tone == "formal":
            opening = "I hope this message finds you well."
            closing = "Sincerely,"
        elif tone == "friendly":
            opening = "I hope you are doing well."
            closing = "Best,"
        elif tone == "short":
            opening = ""
            closing = "Regards,"
        else:
            opening = "I hope you are doing well."
            closing = "Best regards,"

        body_lines = [f"Dear {greeting_name},", ""]

        if opening:
            body_lines.extend([opening, ""])

        if len(points) == 1:
            body_lines.append(points[0])
        else:
            body_lines.append("I wanted to share the following points:")
            body_lines.append("")
            for point in points:
                body_lines.append(f"- {point}")

        body_lines.extend(["", closing])

        if signature:
            body_lines.append(signature)

        body = "\n".join(body_lines).strip() + "\n"

        draft = EmailDraft(
            to=to,
            subject=subject,
            body=body,
            tone=tone,
            created_at=_now_iso(),
        )

        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_safe_slug(subject)}.md"
        path = self.drafts_dir / filename

        content = (
            f"# Email Draft\n\n"
            f"To: {draft.to}\n\n"
            f"Subject: {draft.subject}\n\n"
            f"Tone: {draft.tone}\n\n"
            f"Created: {draft.created_at}\n\n"
            f"---\n\n"
            f"{draft.body}"
        )

        path.write_text(content, encoding="utf-8")
        return path

    def improve_message(self, message: str, tone: str = "professional") -> str:
        cleaned = re.sub(r"\s+", " ", message.strip())

        if not cleaned:
            return ""

        tone = tone.lower().strip()

        if tone == "short":
            return cleaned

        if tone == "formal":
            return f"Dear Sir/Madam,\n\n{cleaned}\n\nSincerely,"
        if tone == "friendly":
            return f"Hi,\n\n{cleaned}\n\nBest,"
        return f"Hello,\n\n{cleaned}\n\nBest regards,"

    def summarize_email_text(self, text: str) -> dict[str, Any]:
        sentences = _split_sentences(text)

        return {
            "summary": " ".join(sentences[:2]),
            "action_items": _extract_action_items(text),
            "questions": _extract_questions(text),
            "sentence_count": len(sentences),
        }


class CalendarAssistant:
    """
    Local calendar helper.

    It saves events as:
    - JSON records
    - .ics files that can be imported into Apple Calendar / Google Calendar
    """

    def __init__(self, calendar_dir: Path = DEFAULT_DATA_DIR / "calendar") -> None:
        self.calendar_dir = Path(calendar_dir)
        self.calendar_dir.mkdir(parents=True, exist_ok=True)
        self.events_path = self.calendar_dir / "events.json"
        self.ics_dir = self.calendar_dir / "ics"
        self.ics_dir.mkdir(parents=True, exist_ok=True)

    def create_event(
        self,
        title: str,
        start_time: str,
        end_time: str,
        location: str = "",
        description: str = "",
    ) -> dict[str, Any]:
        start_dt = _parse_datetime(start_time)
        end_dt = _parse_datetime(end_time)

        if end_dt <= start_dt:
            raise ValueError("Event end_time must be after start_time.")

        event = CalendarEvent(
            id=str(uuid.uuid4()),
            title=title,
            start_time=start_dt.isoformat(),
            end_time=end_dt.isoformat(),
            location=location,
            description=description,
            created_at=_now_iso(),
        )

        events = _read_json(self.events_path, [])
        events.append(asdict(event))
        _write_json(self.events_path, events)

        ics_path = self._write_ics(event)

        return {
            "event": asdict(event),
            "ics_path": str(ics_path),
        }

    def list_events(self) -> list[dict[str, Any]]:
        events = _read_json(self.events_path, [])
        return sorted(events, key=lambda event: event["start_time"])

    def _write_ics(self, event: CalendarEvent) -> Path:
        start_dt = _parse_datetime(event.start_time)
        end_dt = _parse_datetime(event.end_time)

        filename = f"{_safe_slug(event.title)}_{start_dt.strftime('%Y%m%d_%H%M')}.ics"
        path = self.ics_dir / filename

        ics_content = "\n".join(
            [
                "BEGIN:VCALENDAR",
                "VERSION:2.0",
                "PRODID:-//Inside Buddy//Phase 10 Calendar//EN",
                "BEGIN:VEVENT",
                f"UID:{event.id}",
                f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
                f"DTSTART:{self._format_ics_datetime(start_dt)}",
                f"DTEND:{self._format_ics_datetime(end_dt)}",
                f"SUMMARY:{self._ics_escape(event.title)}",
                f"LOCATION:{self._ics_escape(event.location)}",
                f"DESCRIPTION:{self._ics_escape(event.description)}",
                "END:VEVENT",
                "END:VCALENDAR",
                "",
            ]
        )

        path.write_text(ics_content, encoding="utf-8")
        return path

    @staticmethod
    def _format_ics_datetime(value: datetime) -> str:
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

        return value.strftime("%Y%m%dT%H%M%S")

    @staticmethod
    def _ics_escape(text: str) -> str:
        return (
            text.replace("\\", "\\\\")
            .replace(",", "\\,")
            .replace(";", "\\;")
            .replace("\n", "\\n")
        )


class CodeAssistant:
    """
    Local code scanner.

    It helps Inside Buddy understand a code project without sending code online.
    """

    CODE_EXTENSIONS = {
        ".py": "Python",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript React",
        ".jsx": "React",
        ".java": "Java",
        ".cpp": "C++",
        ".c": "C",
        ".h": "C/C++ Header",
        ".hpp": "C++ Header",
        ".cs": "C#",
        ".go": "Go",
        ".rs": "Rust",
        ".html": "HTML",
        ".css": "CSS",
        ".md": "Markdown",
        ".json": "JSON",
        ".yaml": "YAML",
        ".yml": "YAML",
        ".toml": "TOML",
        ".sh": "Shell",
    }

    DEFAULT_IGNORE_DIRS = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        "node_modules",
        "dist",
        "build",
        ".mypy_cache",
        ".ruff_cache",
    }

    def scan_project(
        self,
        root_dir: str | Path,
        max_file_size: int = 1_000_000,
        ignore_dirs: set[str] | None = None,
    ) -> dict[str, Any]:
        root = Path(root_dir).expanduser().resolve()

        if not root.exists():
            raise FileNotFoundError(f"Project folder not found: {root}")

        ignored = ignore_dirs or self.DEFAULT_IGNORE_DIRS

        files: list[dict[str, Any]] = []
        language_summary: dict[str, dict[str, int]] = {}
        total_lines = 0
        total_todos = 0

        for path in root.rglob("*"):
            if not path.is_file():
                continue

            if any(part in ignored for part in path.parts):
                continue

            language = self.CODE_EXTENSIONS.get(path.suffix.lower())
            if language is None:
                continue

            try:
                if path.stat().st_size > max_file_size:
                    continue

                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            line_count = len(text.splitlines())
            todo_count = len(re.findall(r"\b(TODO|FIXME|HACK|BUG)\b", text, re.IGNORECASE))

            total_lines += line_count
            total_todos += todo_count

            relative_path = str(path.relative_to(root))

            file_info = {
                "path": relative_path,
                "language": language,
                "lines": line_count,
                "todo_count": todo_count,
            }

            if path.suffix.lower() == ".py":
                file_info["python_functions"] = re.findall(
                    r"^\s*def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(",
                    text,
                    re.MULTILINE,
                )
                file_info["python_classes"] = re.findall(
                    r"^\s*class\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*[:\(]",
                    text,
                    re.MULTILINE,
                )

            files.append(file_info)

            language_summary.setdefault(language, {"files": 0, "lines": 0, "todos": 0})
            language_summary[language]["files"] += 1
            language_summary[language]["lines"] += line_count
            language_summary[language]["todos"] += todo_count

        return {
            "root": str(root),
            "summary": {
                "total_files": len(files),
                "total_lines": total_lines,
                "total_todos": total_todos,
                "languages": language_summary,
            },
            "files": sorted(files, key=lambda item: item["path"]),
        }

    def generate_markdown_report(self, scan_result: dict[str, Any]) -> str:
        summary = scan_result["summary"]

        lines = [
            "# Local Code Assistant Report",
            "",
            f"Project: `{scan_result['root']}`",
            "",
            "## Summary",
            "",
            f"- Total code/document files: {summary['total_files']}",
            f"- Total lines: {summary['total_lines']}",
            f"- TODO/FIXME/HACK/BUG markers: {summary['total_todos']}",
            "",
            "## Languages",
            "",
            "| Language | Files | Lines | TODOs |",
            "|---|---:|---:|---:|",
        ]

        for language, data in sorted(summary["languages"].items()):
            lines.append(
                f"| {language} | {data['files']} | {data['lines']} | {data['todos']} |"
            )

        lines.extend(["", "## Files", ""])

        for file_info in scan_result["files"]:
            lines.append(
                f"- `{file_info['path']}` "
                f"({file_info['language']}, {file_info['lines']} lines, "
                f"{file_info['todo_count']} TODOs)"
            )

        return "\n".join(lines) + "\n"


class GitAssistant:
    """
    Safe Git helper.

    It only reads Git information.
    It does not commit, push, pull, reset, or delete anything.
    """

    def status(self, repo_dir: str | Path = ".") -> str:
        return self._run_git(["status", "--short"], repo_dir)

    def current_branch(self, repo_dir: str | Path = ".") -> str:
        return self._run_git(["branch", "--show-current"], repo_dir).strip()

    def recent_commits(self, repo_dir: str | Path = ".", limit: int = 5) -> str:
        safe_limit = max(1, min(int(limit), 20))
        return self._run_git(["log", "--oneline", f"-n{safe_limit}"], repo_dir)

    def diff_summary(self, repo_dir: str | Path = ".") -> str:
        return self._run_git(["diff", "--stat"], repo_dir)

    @staticmethod
    def suggest_commit_message(status_text: str) -> str:
        lower = status_text.lower()

        has_tests = "test" in lower
        has_docs = "docs/" in lower or ".md" in lower
        has_app = "app/" in lower
        has_scripts = "scripts/" in lower

        if has_app and has_tests and has_docs:
            return "Add feature implementation with tests and documentation"
        if has_app and has_tests:
            return "Add feature implementation and tests"
        if has_docs and not has_app:
            return "Update project documentation"
        if has_scripts:
            return "Add helper scripts"
        if status_text.strip():
            return "Update project files"
        return "No changes to commit"

    @staticmethod
    def _run_git(args: list[str], repo_dir: str | Path) -> str:
        repo = Path(repo_dir).expanduser().resolve()

        try:
            result = subprocess.run(
                ["git", *args],
                cwd=repo,
                text=True,
                capture_output=True,
                timeout=10,
                check=False,
            )
        except FileNotFoundError:
            return "Git is not installed or not available in PATH."
        except subprocess.TimeoutExpired:
            return "Git command timed out."

        if result.returncode != 0:
            return result.stderr.strip() or result.stdout.strip()

        return result.stdout.strip()


class ProjectManager:
    """Simple local project task manager."""

    VALID_STATUSES = {"todo", "in_progress", "done", "blocked"}
    VALID_PRIORITIES = {"low", "medium", "high", "urgent"}

    def __init__(self, storage_path: Path = DEFAULT_DATA_DIR / "tasks.json") -> None:
        self.storage_path = Path(storage_path)

    def create_task(
        self,
        title: str,
        description: str = "",
        priority: str = "medium",
        due_date: str | None = None,
        labels: list[str] | None = None,
    ) -> ProjectTask:
        priority = priority.lower().strip()

        if priority not in self.VALID_PRIORITIES:
            raise ValueError(f"Invalid priority: {priority}")

        task = ProjectTask(
            id=str(uuid.uuid4())[:8],
            title=title,
            description=description,
            status="todo",
            priority=priority,
            due_date=due_date,
            labels=labels or [],
            created_at=_now_iso(),
            updated_at=_now_iso(),
        )

        tasks = self._load_tasks()
        tasks.append(asdict(task))
        self._save_tasks(tasks)

        return task

    def list_tasks(self, status: str | None = None) -> list[ProjectTask]:
        tasks = [ProjectTask(**item) for item in self._load_tasks()]

        if status is None:
            return tasks

        return [task for task in tasks if task.status == status]

    def update_task(
        self,
        task_id: str,
        title: str | None = None,
        description: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        due_date: str | None = None,
        labels: list[str] | None = None,
    ) -> ProjectTask | None:
        tasks = self._load_tasks()

        for item in tasks:
            if item["id"] != task_id:
                continue

            if title is not None:
                item["title"] = title
            if description is not None:
                item["description"] = description
            if status is not None:
                status = status.lower().strip()
                if status not in self.VALID_STATUSES:
                    raise ValueError(f"Invalid status: {status}")
                item["status"] = status
            if priority is not None:
                priority = priority.lower().strip()
                if priority not in self.VALID_PRIORITIES:
                    raise ValueError(f"Invalid priority: {priority}")
                item["priority"] = priority
            if due_date is not None:
                item["due_date"] = due_date
            if labels is not None:
                item["labels"] = labels

            item["updated_at"] = _now_iso()
            self._save_tasks(tasks)
            return ProjectTask(**item)

        return None

    def delete_task(self, task_id: str) -> bool:
        tasks = self._load_tasks()
        remaining = [task for task in tasks if task["id"] != task_id]

        if len(remaining) == len(tasks):
            return False

        self._save_tasks(remaining)
        return True

    def markdown_report(self) -> str:
        tasks = self.list_tasks()

        lines = [
            "# Inside Buddy Project Tasks",
            "",
            "| ID | Status | Priority | Due Date | Title |",
            "|---|---|---|---|---|",
        ]

        for task in tasks:
            lines.append(
                f"| {task.id} | {task.status} | {task.priority} | "
                f"{task.due_date or '-'} | {task.title} |"
            )

        return "\n".join(lines) + "\n"

    def _load_tasks(self) -> list[dict[str, Any]]:
        return _read_json(self.storage_path, [])

    def _save_tasks(self, tasks: list[dict[str, Any]]) -> None:
        _write_json(self.storage_path, tasks)


class ReminderManager:
    """
    Local reminder manager.

    It stores reminders and can check which reminders are due.
    It does not run in the background yet.
    """

    def __init__(self, storage_path: Path = DEFAULT_DATA_DIR / "reminders.json") -> None:
        self.storage_path = Path(storage_path)

    def create_reminder(
        self,
        title: str,
        remind_at: str,
        note: str = "",
    ) -> Reminder:
        remind_dt = _parse_datetime(remind_at)

        reminder = Reminder(
            id=str(uuid.uuid4())[:8],
            title=title,
            remind_at=remind_dt.isoformat(),
            note=note,
            status="pending",
            created_at=_now_iso(),
            completed_at=None,
        )

        reminders = self._load_reminders()
        reminders.append(asdict(reminder))
        self._save_reminders(reminders)

        return reminder

    def list_reminders(self, include_done: bool = False) -> list[Reminder]:
        reminders = [Reminder(**item) for item in self._load_reminders()]

        if include_done:
            return reminders

        return [reminder for reminder in reminders if reminder.status != "done"]

    def due_reminders(self, now: str | datetime | None = None) -> list[Reminder]:
        now_dt = _parse_datetime(now) if now else datetime.now()
        now_cmp = _to_utc_naive(now_dt)

        due: list[Reminder] = []

        for reminder in self.list_reminders(include_done=False):
            remind_dt = _parse_datetime(reminder.remind_at)
            remind_cmp = _to_utc_naive(remind_dt)

            if remind_cmp <= now_cmp:
                due.append(reminder)

        return due

    def mark_done(self, reminder_id: str) -> Reminder | None:
        reminders = self._load_reminders()

        for item in reminders:
            if item["id"] == reminder_id:
                item["status"] = "done"
                item["completed_at"] = _now_iso()
                self._save_reminders(reminders)
                return Reminder(**item)

        return None

    def _load_reminders(self) -> list[dict[str, Any]]:
        return _read_json(self.storage_path, [])

    def _save_reminders(self, reminders: list[dict[str, Any]]) -> None:
        _write_json(self.storage_path, reminders)


class MeetingAssistant:
    """Convert raw meeting notes into structured minutes."""

    def __init__(self, meetings_dir: Path = DEFAULT_DATA_DIR / "meetings") -> None:
        self.meetings_dir = Path(meetings_dir)
        self.meetings_dir.mkdir(parents=True, exist_ok=True)

    def summarize_notes(self, notes: str) -> dict[str, Any]:
        sentences = _split_sentences(notes)

        decisions = []
        decision_keywords = ["decided", "decision", "agreed", "approved", "confirmed"]

        for sentence in sentences:
            lower = sentence.lower()
            if any(keyword in lower for keyword in decision_keywords):
                decisions.append(sentence)

        return {
            "summary": " ".join(sentences[:3]),
            "decisions": decisions[:10],
            "action_items": _extract_action_items(notes),
            "questions": _extract_questions(notes),
        }

    def create_minutes(
        self,
        title: str,
        notes: str,
        attendees: list[str] | None = None,
    ) -> Path:
        result = self.summarize_notes(notes)
        attendees = attendees or []

        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_safe_slug(title)}.md"
        path = self.meetings_dir / filename

        lines = [
            f"# {title}",
            "",
            f"Created: {_now_iso()}",
            "",
            "## Attendees",
            "",
        ]

        if attendees:
            for attendee in attendees:
                lines.append(f"- {attendee}")
        else:
            lines.append("- Not specified")

        lines.extend(
            [
                "",
                "## Summary",
                "",
                result["summary"] or "No summary available.",
                "",
                "## Decisions",
                "",
            ]
        )

        if result["decisions"]:
            for decision in result["decisions"]:
                lines.append(f"- {decision}")
        else:
            lines.append("- No decisions detected.")

        lines.extend(["", "## Action Items", ""])

        if result["action_items"]:
            for item in result["action_items"]:
                lines.append(f"- {item}")
        else:
            lines.append("- No action items detected.")

        lines.extend(["", "## Questions", ""])

        if result["questions"]:
            for question in result["questions"]:
                lines.append(f"- {question}")
        else:
            lines.append("- No open questions detected.")

        lines.extend(["", "## Original Notes", "", notes.strip(), ""])

        path.write_text("\n".join(lines), encoding="utf-8")
        return path


class PersonalKnowledgeManager:
    """
    Local personal knowledge manager.

    It creates searchable Markdown notes.
    """

    def __init__(self, notes_dir: Path = DEFAULT_DATA_DIR / "notes") -> None:
        self.notes_dir = Path(notes_dir)
        self.notes_dir.mkdir(parents=True, exist_ok=True)

    def create_note(
        self,
        title: str,
        content: str,
        tags: list[str] | None = None,
    ) -> Path:
        tags = tags or []
        note = Note(
            id=str(uuid.uuid4())[:8],
            title=title,
            content=content,
            tags=tags,
            created_at=_now_iso(),
            updated_at=_now_iso(),
        )

        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_safe_slug(title)}.md"
        path = self.notes_dir / filename

        markdown = [
            "---",
            f"id: {note.id}",
            f"title: {note.title}",
            f"created_at: {note.created_at}",
            f"updated_at: {note.updated_at}",
            f"tags: {', '.join(note.tags)}",
            "---",
            "",
            f"# {note.title}",
            "",
            note.content.strip(),
            "",
        ]

        path.write_text("\n".join(markdown), encoding="utf-8")
        return path

    def search_notes(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        query_terms = [term.lower() for term in query.split() if term.strip()]
        results: list[dict[str, Any]] = []

        if not query_terms:
            return results

        for path in self.notes_dir.glob("*.md"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            lower = text.lower()

            score = sum(lower.count(term) for term in query_terms)

            if score <= 0:
                continue

            preview = " ".join(text.split())[:220]

            results.append(
                {
                    "path": str(path),
                    "filename": path.name,
                    "score": score,
                    "preview": preview,
                }
            )

        return sorted(results, key=lambda item: item["score"], reverse=True)[:limit]

    def list_notes(self) -> list[str]:
        return sorted(path.name for path in self.notes_dir.glob("*.md"))


class WorkflowAutomation:
    """
    Safe local workflow runner.

    Supported step types:
    - create_folder
    - create_text_file
    - append_text_file
    - note

    It intentionally does not run arbitrary shell commands.
    """

    ALLOWED_STEP_TYPES = {
        "create_folder",
        "create_text_file",
        "append_text_file",
        "note",
    }

    def __init__(
        self,
        storage_path: Path = DEFAULT_DATA_DIR / "workflows.json",
        workspace: Path = DEFAULT_DATA_DIR / "workflow_output",
    ) -> None:
        self.storage_path = Path(storage_path)
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)

    def register_workflow(self, name: str, steps: list[dict[str, Any]]) -> None:
        clean_name = name.strip()

        if not clean_name:
            raise ValueError("Workflow name cannot be empty.")

        for step in steps:
            step_type = step.get("type")
            if step_type not in self.ALLOWED_STEP_TYPES:
                raise ValueError(f"Unsupported workflow step type: {step_type}")

        workflows = _read_json(self.storage_path, {})
        workflows[clean_name] = {
            "name": clean_name,
            "steps": steps,
            "updated_at": _now_iso(),
        }

        _write_json(self.storage_path, workflows)

    def list_workflows(self) -> list[str]:
        workflows = _read_json(self.storage_path, {})
        return sorted(workflows.keys())

    def run_workflow(
        self,
        name: str,
        base_path: str | Path | None = None,
    ) -> list[str]:
        workflows = _read_json(self.storage_path, {})

        if name not in workflows:
            raise KeyError(f"Workflow not found: {name}")

        base = Path(base_path).expanduser().resolve() if base_path else self.workspace.resolve()
        base.mkdir(parents=True, exist_ok=True)

        output: list[str] = []

        for step in workflows[name]["steps"]:
            step_type = step["type"]

            if step_type == "note":
                message = step.get("message", "")
                output.append(f"Note: {message}")
                continue

            relative_path = step.get("path", "")
            target = self._safe_target(base, relative_path)

            if step_type == "create_folder":
                target.mkdir(parents=True, exist_ok=True)
                output.append(f"Created folder: {target}")

            elif step_type == "create_text_file":
                _ensure_parent(target)
                target.write_text(step.get("content", ""), encoding="utf-8")
                output.append(f"Created text file: {target}")

            elif step_type == "append_text_file":
                _ensure_parent(target)
                existing = target.read_text(encoding="utf-8") if target.exists() else ""
                target.write_text(existing + step.get("content", ""), encoding="utf-8")
                output.append(f"Appended text file: {target}")

        return output

    @staticmethod
    def _safe_target(base: Path, relative_path: str) -> Path:
        target = (base / relative_path).resolve()

        if target != base and base not in target.parents:
            raise ValueError("Unsafe workflow path blocked.")

        return target


class PluginRegistry:
    """
    Central plugin registry.

    Later, Gmail, Google Calendar, voice, desktop automation, and other tools
    can register actions here.
    """

    def __init__(self) -> None:
        self._actions: dict[str, PluginAction] = {}

    def register(
        self,
        name: str,
        description: str,
        handler: Callable[..., Any],
    ) -> None:
        if not name.strip():
            raise ValueError("Plugin name cannot be empty.")

        if name in self._actions:
            raise ValueError(f"Plugin already registered: {name}")

        self._actions[name] = PluginAction(
            name=name,
            description=description,
            handler=handler,
        )

    def list_plugins(self) -> list[dict[str, str]]:
        return [
            {
                "name": action.name,
                "description": action.description,
            }
            for action in sorted(self._actions.values(), key=lambda item: item.name)
        ]

    def run(self, name: str, **kwargs: Any) -> Any:
        if name not in self._actions:
            raise KeyError(f"Plugin not found: {name}")

        return self._actions[name].handler(**kwargs)


class FutureAIHub:
    """
    One object that connects every Phase 10 feature.

    This is the future integration point for Inside Buddy.
    """

    def __init__(self, data_dir: Path = DEFAULT_DATA_DIR) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.email = EmailAssistant(self.data_dir / "email_drafts")
        self.calendar = CalendarAssistant(self.data_dir / "calendar")
        self.code = CodeAssistant()
        self.git = GitAssistant()
        self.tasks = ProjectManager(self.data_dir / "tasks.json")
        self.reminders = ReminderManager(self.data_dir / "reminders.json")
        self.meetings = MeetingAssistant(self.data_dir / "meetings")
        self.notes = PersonalKnowledgeManager(self.data_dir / "notes")
        self.workflows = WorkflowAutomation(
            storage_path=self.data_dir / "workflows.json",
            workspace=self.data_dir / "workflow_output",
        )

        self.plugins = PluginRegistry()
        self._register_default_plugins()

    def _register_default_plugins(self) -> None:
        self.plugins.register(
            "email.create_draft",
            "Create a local Markdown email draft.",
            lambda **kwargs: str(self.email.create_draft(**kwargs)),
        )

        self.plugins.register(
            "calendar.create_event",
            "Create a local calendar event and ICS file.",
            lambda **kwargs: self.calendar.create_event(**kwargs),
        )

        self.plugins.register(
            "code.scan_project",
            "Scan a local code project and return statistics.",
            lambda **kwargs: self.code.scan_project(**kwargs),
        )

        self.plugins.register(
            "git.status",
            "Read Git status for a repository.",
            lambda **kwargs: self.git.status(**kwargs),
        )

        self.plugins.register(
            "task.create",
            "Create a local project task.",
            lambda **kwargs: asdict(self.tasks.create_task(**kwargs)),
        )

        self.plugins.register(
            "reminder.create",
            "Create a local smart reminder.",
            lambda **kwargs: asdict(self.reminders.create_reminder(**kwargs)),
        )

        self.plugins.register(
            "meeting.create_minutes",
            "Create structured meeting minutes from notes.",
            lambda **kwargs: str(self.meetings.create_minutes(**kwargs)),
        )

        self.plugins.register(
            "note.create",
            "Create a local personal knowledge note.",
            lambda **kwargs: str(self.notes.create_note(**kwargs)),
        )

        self.plugins.register(
            "workflow.run",
            "Run a registered safe local workflow.",
            lambda **kwargs: self.workflows.run_workflow(**kwargs),
        )
