"""
Super Phase 5 - Inside Buddy Command Center.

This module is the final integration layer for the current Inside Buddy
super-phase architecture.

It does not replace the earlier engines. Instead, it acts as a safe front door:

- It understands a plain-English command.
- It detects the most likely intent.
- It routes knowledge questions to Super Phase 2 when available.
- It routes document creation requests to a safe local fallback.
- It explains safe-action requests instead of blindly executing them.
- It provides a project status report.
- It stays offline and uses only the Python standard library.

The design goal is safety first:
dangerous actions are never silently executed from this layer.
"""

from __future__ import annotations

import json
import platform
import re
import shutil
import subprocess
import sys
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Literal


IntentName = Literal[
    "help",
    "status",
    "ask",
    "search",
    "document",
    "safe_action",
    "explain",
    "unknown",
]


SafetyLevel = Literal["low", "medium", "high"]


def find_project_root(start: str | Path | None = None) -> Path:
    """
    Find the Inside Buddy project root.

    Beginner explanation:
    A project root is the main folder of our project. In your case it is usually:

        ~/inside-buddy

    We detect it by looking for folders that every Inside Buddy project should have:
    app, scripts, tests, and docs.
    """

    current = Path(start or Path.cwd()).expanduser().resolve()

    candidates = [current, *current.parents]

    for candidate in candidates:
        has_app = (candidate / "app").is_dir()
        has_scripts = (candidate / "scripts").is_dir()
        has_tests = (candidate / "tests").is_dir()
        has_docs = (candidate / "docs").is_dir()

        if has_app and has_scripts and has_tests and has_docs:
            return candidate

    return current


def _clean_text(value: str) -> str:
    return " ".join(value.strip().split())


def _contains_any(text: str, words: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(word in lowered for word in words)


def _strip_leading_command_word(text: str, words: Iterable[str]) -> str:
    cleaned = text.strip()

    for word in words:
        pattern = rf"^\s*{re.escape(word)}\b[:\s-]*"
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

    return cleaned.strip()


@dataclass(frozen=True)
class CommandCenterConfig:
    """
    Configuration for the command center.

    project_root:
        The main Inside Buddy folder.

    python_executable:
        The Python interpreter used to run child scripts.
        We use sys.executable so it automatically uses your active .venv Python.

    timeout_seconds:
        Maximum time allowed when calling another script.
    """

    project_root: Path = field(default_factory=find_project_root)
    python_executable: str = field(default_factory=lambda: sys.executable)
    timeout_seconds: int = 90

    def normalized(self) -> "CommandCenterConfig":
        return CommandCenterConfig(
            project_root=self.project_root.expanduser().resolve(),
            python_executable=self.python_executable,
            timeout_seconds=self.timeout_seconds,
        )


@dataclass(frozen=True)
class RoutedCommand:
    """
    A plain-English command after Inside Buddy has understood it.

    raw_command:
        The original text typed by the user.

    intent:
        What Inside Buddy thinks the user wants.

    confidence:
        A simple 0.0 to 1.0 score. This is rule-based, not AI-based.

    query:
        The cleaned command text passed to the target engine.

    safety_level:
        Basic safety classification.

    requires_confirmation:
        True for actions that can modify files or the system.

    reason:
        Human-readable explanation of why this route was chosen.
    """

    raw_command: str
    intent: IntentName
    confidence: float
    query: str
    safety_level: SafetyLevel
    requires_confirmation: bool
    reason: str

    def to_dict(self) -> dict[str, object]:
        return {
            "raw_command": self.raw_command,
            "intent": self.intent,
            "confidence": self.confidence,
            "query": self.query,
            "safety_level": self.safety_level,
            "requires_confirmation": self.requires_confirmation,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class CommandCenterResult:
    """
    Final result returned by the command center.
    """

    success: bool
    title: str
    message: str
    route: RoutedCommand
    data: dict[str, object] = field(default_factory=dict)

    def to_markdown(self) -> str:
        status = "PASS" if self.success else "NEEDS ATTENTION"

        lines = [
            f"# {self.title}",
            "",
            f"Status: **{status}**",
            "",
            "## Route",
            "",
            f"- Intent: `{self.route.intent}`",
            f"- Confidence: `{self.route.confidence:.2f}`",
            f"- Safety level: `{self.route.safety_level}`",
            f"- Requires confirmation: `{self.route.requires_confirmation}`",
            f"- Reason: {self.route.reason}",
            "",
            "## Result",
            "",
            self.message.strip(),
        ]

        if self.data:
            lines.extend(
                [
                    "",
                    "## Data",
                    "",
                    "```json",
                    json.dumps(self.data, indent=2, sort_keys=True),
                    "```",
                ]
            )

        return "\n".join(lines).strip() + "\n"


class CommandCenter:
    """
    Main Super Phase 5 command center.

    This class is intentionally small and modular. It is responsible for:
    1. Understanding the user's command.
    2. Choosing the correct route.
    3. Running the safest available action.
    4. Returning a clear result.
    """

    def __init__(self, config: CommandCenterConfig | None = None) -> None:
        self.config = (config or CommandCenterConfig()).normalized()

    def handle(self, command: str) -> CommandCenterResult:
        """
        Handle one user command.
        """

        route = self.route_command(command)

        if route.intent == "help":
            return self._handle_help(route)

        if route.intent == "status":
            return self._handle_status(route)

        if route.intent == "explain":
            return self._handle_explain(route)

        if route.intent == "ask":
            return self._handle_ask(route)

        if route.intent == "search":
            return self._handle_search(route)

        if route.intent == "document":
            return self._handle_document(route)

        if route.intent == "safe_action":
            return self._handle_safe_action(route)

        return CommandCenterResult(
            success=False,
            title="Inside Buddy Could Not Understand The Command",
            message=textwrap.dedent(
                f"""
                I could not confidently route this command:

                `{route.raw_command}`

                Try one of these examples:

                ```bash
                python scripts/super_phase_5_command_center.py status
                python scripts/super_phase_5_command_center.py "ask What can Inside Buddy do with documents?"
                python scripts/super_phase_5_command_center.py "search source citations"
                python scripts/super_phase_5_command_center.py "create note Super Phase 5 is working --output demo_super_phase_5/note.md"
                ```
                """
            ).strip(),
            route=route,
        )

    def route_command(self, command: str) -> RoutedCommand:
        """
        Detect the command intent using safe offline rules.

        This is not a cloud AI call.
        It is deterministic, fast, private, and easy to test.
        """

        raw = command or ""
        cleaned = _clean_text(raw)
        lowered = cleaned.lower()

        if not cleaned or lowered in {"help", "-h", "--help"}:
            return RoutedCommand(
                raw_command=raw,
                intent="help",
                confidence=1.0,
                query="",
                safety_level="low",
                requires_confirmation=False,
                reason="Empty command or explicit help request.",
            )

        if lowered in {"status", "health", "check status", "project status", "diagnostics"}:
            return RoutedCommand(
                raw_command=raw,
                intent="status",
                confidence=1.0,
                query=cleaned,
                safety_level="low",
                requires_confirmation=False,
                reason="The command asks for project health or status.",
            )

        if lowered.startswith("explain "):
            query = _strip_leading_command_word(cleaned, ["explain"])
            return RoutedCommand(
                raw_command=raw,
                intent="explain",
                confidence=0.95,
                query=query,
                safety_level="low",
                requires_confirmation=False,
                reason="The command asks to explain how Inside Buddy would route a request.",
            )

        if lowered.startswith("ask "):
            query = _strip_leading_command_word(cleaned, ["ask"])
            return RoutedCommand(
                raw_command=raw,
                intent="ask",
                confidence=0.98,
                query=query,
                safety_level="low",
                requires_confirmation=False,
                reason="The command explicitly starts with 'ask'.",
            )

        question_starters = (
            "what ",
            "why ",
            "how ",
            "when ",
            "where ",
            "which ",
            "who ",
            "can you explain",
            "tell me",
        )

        if lowered.endswith("?") or lowered.startswith(question_starters):
            return RoutedCommand(
                raw_command=raw,
                intent="ask",
                confidence=0.82,
                query=cleaned,
                safety_level="low",
                requires_confirmation=False,
                reason="The command looks like a question.",
            )

        if lowered.startswith("search ") or lowered.startswith("find "):
            query = _strip_leading_command_word(cleaned, ["search", "find"])
            return RoutedCommand(
                raw_command=raw,
                intent="search",
                confidence=0.95,
                query=query,
                safety_level="low",
                requires_confirmation=False,
                reason="The command asks to search the knowledge base.",
            )

        document_words = (
            "create note",
            "create document",
            "create report",
            "write note",
            "write document",
            "write report",
            "generate note",
            "generate document",
            "generate report",
            "make note",
            "make document",
            "make report",
        )

        if _contains_any(lowered, document_words):
            return RoutedCommand(
                raw_command=raw,
                intent="document",
                confidence=0.88,
                query=cleaned,
                safety_level="medium",
                requires_confirmation=False,
                reason="The command asks to create a local document artifact.",
            )

        action_words = (
            "delete",
            "remove",
            "trash",
            "rename",
            "move",
            "copy",
            "organize",
            "open app",
            "open folder",
            "create folder",
            "launch",
            "close app",
            "empty recycle",
            "empty trash",
        )

        if _contains_any(lowered, action_words):
            safety_level: SafetyLevel = "medium"
            requires_confirmation = True

            if _contains_any(lowered, ("delete", "remove", "trash", "empty trash", "empty recycle")):
                safety_level = "high"

            return RoutedCommand(
                raw_command=raw,
                intent="safe_action",
                confidence=0.84,
                query=cleaned,
                safety_level=safety_level,
                requires_confirmation=requires_confirmation,
                reason="The command appears to request a file or computer action.",
            )

        return RoutedCommand(
            raw_command=raw,
            intent="unknown",
            confidence=0.25,
            query=cleaned,
            safety_level="low",
            requires_confirmation=False,
            reason="No strong rule matched the command.",
        )

    def _handle_help(self, route: RoutedCommand) -> CommandCenterResult:
        message = textwrap.dedent(
            """
            Inside Buddy Super Phase 5 Command Center is ready.

            Useful commands:

            ```bash
            python scripts/super_phase_5_command_center.py status
            python scripts/super_phase_5_command_center.py "ask What can Inside Buddy do with documents?"
            python scripts/super_phase_5_command_center.py "search source citations"
            python scripts/super_phase_5_command_center.py "explain delete old PDFs from Downloads"
            python scripts/super_phase_5_command_center.py "create note Inside Buddy is integrated --output demo_super_phase_5/note.md"
            python scripts/super_phase_5_desktop.py
            ```

            Intent types:

            - `status` checks project health.
            - `ask` sends a question to the knowledge expert when available.
            - `search` searches the knowledge index when available.
            - `document` creates a safe local note/report artifact.
            - `safe_action` explains risky file/system actions instead of blindly executing them.
            """
        ).strip()

        return CommandCenterResult(
            success=True,
            title="Inside Buddy Command Center Help",
            message=message,
            route=route,
        )

    def _handle_status(self, route: RoutedCommand) -> CommandCenterResult:
        report = self.project_status()

        passed = sum(1 for item in report["checks"] if item["status"] == "PASS")
        warned = sum(1 for item in report["checks"] if item["status"] == "WARN")
        failed = sum(1 for item in report["checks"] if item["status"] == "FAIL")

        lines = [
            f"Project root: `{self.config.project_root}`",
            f"Python: `{self.config.python_executable}`",
            f"Platform: `{platform.platform()}`",
            "",
            "Summary:",
            "",
            f"- PASS: {passed}",
            f"- WARN: {warned}",
            f"- FAIL: {failed}",
            "",
            "Checks:",
            "",
        ]

        for item in report["checks"]:
            lines.append(f"- **{item['status']}** — {item['name']}: {item['message']}")

        return CommandCenterResult(
            success=failed == 0,
            title="Inside Buddy Super Phase 5 Status",
            message="\n".join(lines),
            route=route,
            data=report,
        )

    def _handle_explain(self, route: RoutedCommand) -> CommandCenterResult:
        inner_route = self.route_command(route.query)

        message = textwrap.dedent(
            f"""
            I would route this command as:

            - Intent: `{inner_route.intent}`
            - Confidence: `{inner_route.confidence:.2f}`
            - Safety level: `{inner_route.safety_level}`
            - Requires confirmation: `{inner_route.requires_confirmation}`
            - Reason: {inner_route.reason}

            Original command:

            `{inner_route.raw_command}`

            Cleaned query:

            `{inner_route.query}`
            """
        ).strip()

        return CommandCenterResult(
            success=True,
            title="Inside Buddy Route Explanation",
            message=message,
            route=inner_route,
            data=inner_route.to_dict(),
        )

    def _handle_ask(self, route: RoutedCommand) -> CommandCenterResult:
        script = self.config.project_root / "scripts" / "super_phase_2_knowledge_expert.py"

        if not script.exists():
            return CommandCenterResult(
                success=False,
                title="Knowledge Expert Script Not Found",
                message=textwrap.dedent(
                    f"""
                    I understood this as a knowledge question:

                    `{route.query}`

                    But I could not find:

                    `{script}`

                    Super Phase 2 may not be present under this exact filename.
                    The command center is working, but the knowledge expert handoff needs that script.
                    """
                ).strip(),
                route=route,
            )

        completed = self._run_script([str(script), "ask", route.query])

        return CommandCenterResult(
            success=completed.returncode == 0,
            title="Inside Buddy Knowledge Answer",
            message=completed.stdout or completed.stderr or "No output returned.",
            route=route,
            data={
                "script": str(script),
                "returncode": completed.returncode,
            },
        )

    def _handle_search(self, route: RoutedCommand) -> CommandCenterResult:
        script = self.config.project_root / "scripts" / "super_phase_2_knowledge_expert.py"

        if not script.exists():
            return CommandCenterResult(
                success=False,
                title="Knowledge Search Script Not Found",
                message=textwrap.dedent(
                    f"""
                    I understood this as a knowledge search:

                    `{route.query}`

                    But I could not find:

                    `{script}`

                    Super Phase 2 may not be present under this exact filename.
                    The command center is working, but the search handoff needs that script.
                    """
                ).strip(),
                route=route,
            )

        completed = self._run_script([str(script), "search", route.query])

        return CommandCenterResult(
            success=completed.returncode == 0,
            title="Inside Buddy Knowledge Search",
            message=completed.stdout or completed.stderr or "No output returned.",
            route=route,
            data={
                "script": str(script),
                "returncode": completed.returncode,
            },
        )

    def _handle_document(self, route: RoutedCommand) -> CommandCenterResult:
        output_path = self._extract_output_path(route.raw_command)

        if output_path is None:
            output_path = self.config.project_root / "demo_super_phase_5" / "command_center_note.md"
        elif not output_path.is_absolute():
            output_path = self.config.project_root / output_path

        output_path = output_path.expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        body = self._extract_document_body(route.raw_command)

        if not body:
            body = "Inside Buddy Super Phase 5 document creation route is working."

        self._write_document(output_path, body, route)

        message = textwrap.dedent(
            f"""
            Document artifact created safely.

            Output path:

            `{output_path}`

            This Super Phase 5 fallback writer is intentionally simple.
            For advanced report generation, Inside Buddy can continue using the Super Phase 4 Document Studio.
            """
        ).strip()

        return CommandCenterResult(
            success=True,
            title="Inside Buddy Document Created",
            message=message,
            route=route,
            data={
                "output_path": str(output_path),
                "format": output_path.suffix.lower() or ".txt",
            },
        )

    def _handle_safe_action(self, route: RoutedCommand) -> CommandCenterResult:
        message = textwrap.dedent(
            f"""
            I understood this as a safe-action request:

            `{route.raw_command}`

            Safety classification:

            - Level: `{route.safety_level}`
            - Confirmation required: `{route.requires_confirmation}`

            Super Phase 5 does not blindly execute file or system actions.
            This protects your MacBook and your project files.

            Recommended next step:

            Use the Super Phase 3 safe action executor for a planned and confirmed action.
            Dangerous operations such as delete, trash, and remove should always show a preview first.
            """
        ).strip()

        return CommandCenterResult(
            success=True,
            title="Inside Buddy Safe Action Route",
            message=message,
            route=route,
            data=route.to_dict(),
        )

    def project_status(self) -> dict[str, object]:
        root = self.config.project_root

        checks: list[dict[str, str]] = []

        def add(status: str, name: str, message: str) -> None:
            checks.append(
                {
                    "status": status,
                    "name": name,
                    "message": message,
                }
            )

        required_dirs = ["app", "scripts", "tests", "docs"]

        for directory in required_dirs:
            path = root / directory
            if path.is_dir():
                add("PASS", f"Directory `{directory}`", f"Found `{path}`.")
            else:
                add("FAIL", f"Directory `{directory}`", f"Missing `{path}`.")

        expected_files = [
            "app/super_phase_5_command_center.py",
            "scripts/super_phase_5_command_center.py",
            "scripts/super_phase_5_desktop.py",
            "tests/test_super_phase_5_command_center.py",
            "docs/super_phase_5_final_integration.md",
        ]

        for relative in expected_files:
            path = root / relative
            if path.exists():
                add("PASS", f"Super Phase 5 file `{relative}`", "File exists.")
            else:
                add("WARN", f"Super Phase 5 file `{relative}`", "File not found yet.")

        earlier_super_phase_files = [
            "scripts/super_phase_2_knowledge_expert.py",
            "scripts/super_phase_3_action_executor.py",
            "scripts/super_phase_4_document_studio.py",
        ]

        for relative in earlier_super_phase_files:
            path = root / relative
            if path.exists():
                add("PASS", f"Earlier engine `{relative}`", "Available for integration.")
            else:
                add("WARN", f"Earlier engine `{relative}`", "Not found under the expected filename.")

        if shutil.which("git"):
            add("PASS", "Git", "Git is available.")
        else:
            add("WARN", "Git", "Git command was not found.")

        if shutil.which("pytest"):
            add("PASS", "Pytest", "Pytest is available.")
        else:
            add("WARN", "Pytest", "Pytest command was not found.")

        return {
            "project_root": str(root),
            "python_executable": self.config.python_executable,
            "platform": platform.platform(),
            "checks": checks,
        }

    def _run_script(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        command = [self.config.python_executable, *args]

        try:
            return subprocess.run(
                command,
                cwd=self.config.project_root,
                capture_output=True,
                text=True,
                timeout=self.config.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            return subprocess.CompletedProcess(
                args=command,
                returncode=124,
                stdout="",
                stderr=f"Command timed out after {exc.timeout} seconds.",
            )

    def _extract_output_path(self, command: str) -> Path | None:
        patterns = [
            r"--output\s+([^\s]+)",
            r"-o\s+([^\s]+)",
            r"\bat\s+([^\s]+\.(?:md|txt|html|json|csv|docx|pdf))\b",
            r"\bto\s+([^\s]+\.(?:md|txt|html|json|csv|docx|pdf))\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, command, flags=re.IGNORECASE)
            if match:
                return Path(match.group(1).strip().strip('"').strip("'"))

        return None

    def _extract_document_body(self, command: str) -> str:
        cleaned = command.strip()

        cleaned = re.sub(r"--output\s+[^\s]+", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"-o\s+[^\s]+", "", cleaned, flags=re.IGNORECASE)

        cleaned = _strip_leading_command_word(
            cleaned,
            [
                "create note",
                "create document",
                "create report",
                "write note",
                "write document",
                "write report",
                "generate note",
                "generate document",
                "generate report",
                "make note",
                "make document",
                "make report",
            ],
        )

        return cleaned.strip()

    def _write_document(self, output_path: Path, body: str, route: RoutedCommand) -> None:
        suffix = output_path.suffix.lower()

        if suffix == ".json":
            payload = {
                "title": "Inside Buddy Super Phase 5 Artifact",
                "body": body,
                "route": route.to_dict(),
            }
            output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            return

        if suffix == ".csv":
            safe_body = body.replace('"', '""')
            output_path.write_text(
                'title,body\n"Inside Buddy Super Phase 5 Artifact","' + safe_body + '"\n',
                encoding="utf-8",
            )
            return

        if suffix == ".html":
            escaped = (
                body.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )
            html = textwrap.dedent(
                f"""
                <!doctype html>
                <html lang="en">
                <head>
                  <meta charset="utf-8">
                  <title>Inside Buddy Super Phase 5 Artifact</title>
                </head>
                <body>
                  <h1>Inside Buddy Super Phase 5 Artifact</h1>
                  <p>{escaped}</p>
                </body>
                </html>
                """
            ).strip()
            output_path.write_text(html + "\n", encoding="utf-8")
            return

        markdown = textwrap.dedent(
            f"""
            # Inside Buddy Super Phase 5 Artifact

            {body}

            ---

            Source command:

            `{route.raw_command}`
            """
        ).strip()

        output_path.write_text(markdown + "\n", encoding="utf-8")
