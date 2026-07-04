"""
Phase 12 - Desktop action helpers for Inside Buddy.

This module contains the safe backend logic used by the desktop GUI.

Why this file exists:
- The GUI should only handle buttons and display.
- Command execution should live in a separate testable module.
- This keeps the desktop app clean, modular, and easier to maintain.

Designed for:
- macOS on MacBook Air M2
- Python 3.12+
- Existing Inside Buddy project structure
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence


@dataclass(frozen=True)
class DesktopAction:
    """
    Represents one safe desktop action.

    Example:
        A button called "Run Health Check" can be represented as a DesktopAction.

    Attributes:
        key:
            Internal unique name for the action.

        title:
            User-friendly title shown in the desktop app.

        description:
            Short explanation of what the action does.

        command:
            Terminal command to run.

        category:
            Group name. Useful later when we build a bigger GUI.

        long_running:
            True if the command may take some time, such as running pytest.
    """

    key: str
    title: str
    description: str
    command: tuple[str, ...]
    category: str = "General"
    long_running: bool = False


@dataclass(frozen=True)
class ActionResult:
    """
    Result of running a desktop action.

    Attributes:
        action_key:
            The key of the action that was executed.

        command:
            The command that was executed.

        return_code:
            0 means success. Any other value usually means failure.

        stdout:
            Normal command output.

        stderr:
            Error command output.

        cwd:
            Folder where the command was executed.
    """

    action_key: str
    command: tuple[str, ...]
    return_code: int
    stdout: str
    stderr: str
    cwd: str

    @property
    def succeeded(self) -> bool:
        """Return True when the command completed successfully."""
        return self.return_code == 0

    def combined_output(self) -> str:
        """
        Return stdout and stderr together.

        This is useful for the GUI because we want one output box.
        """
        parts: list[str] = []

        if self.stdout.strip():
            parts.append(self.stdout.rstrip())

        if self.stderr.strip():
            parts.append("[stderr]")
            parts.append(self.stderr.rstrip())

        if not parts:
            parts.append("(No output)")

        return "\n".join(parts)


def resolve_project_root(start: str | Path | None = None) -> Path:
    """
    Find the Inside Buddy project root.

    The project root is detected by checking for:
    - requirements.txt
    - app/ folder

    Args:
        start:
            Optional starting path. If not provided, this file location is used.

    Returns:
        Path to the project root.

    Raises:
        FileNotFoundError:
            If the project root cannot be found.
    """
    if start is None:
        current = Path(__file__).resolve()
    else:
        current = Path(start).expanduser().resolve()

    if current.is_file():
        current = current.parent

    candidates = [current, *current.parents]

    for candidate in candidates:
        has_requirements = (candidate / "requirements.txt").exists()
        has_app_folder = (candidate / "app").is_dir()

        if has_requirements and has_app_folder:
            return candidate

    raise FileNotFoundError(
        "Could not find Inside Buddy project root. "
        "Expected to find requirements.txt and app/ folder."
    )


def python_executable() -> str:
    """
    Return the Python executable currently running this process.

    This helps us use the active virtual environment automatically.
    """
    return sys.executable


def build_default_actions(project_root: str | Path | None = None) -> list[DesktopAction]:
    """
    Build the default safe actions shown in the desktop app.

    Args:
        project_root:
            Optional project root path.

    Returns:
        List of DesktopAction objects.
    """
    root = resolve_project_root(project_root)
    py = python_executable()

    return [
        DesktopAction(
            key="health",
            title="Run Health Check",
            description="Run the Phase 11 system health report.",
            command=(py, "scripts/phase_11_system_health.py", "health"),
            category="System",
            long_running=False,
        ),
        DesktopAction(
            key="tests",
            title="Run Full Test Suite",
            description="Run all automated tests using pytest.",
            command=(py, "-m", "pytest", "-q"),
            category="Testing",
            long_running=True,
        ),
        DesktopAction(
            key="git_status",
            title="Check Git Status",
            description="Show current Git branch and changed files.",
            command=("git", "status", "--short", "--branch"),
            category="Git",
            long_running=False,
        ),
        DesktopAction(
            key="python_version",
            title="Check Python Version",
            description="Show which Python interpreter the desktop app is using.",
            command=(py, "--version"),
            category="System",
            long_running=False,
        ),
        DesktopAction(
            key="project_tree",
            title="Show Project Overview",
            description="Show important top-level project folders and files.",
            command=(
                py,
                "-c",
                (
                    "from pathlib import Path\n"
                    "root = Path.cwd()\n"
                    "print(f'Project root: {root}')\n"
                    "for name in ['app', 'tests', 'scripts', 'docs', 'requirements.txt']:\n"
                    "    path = root / name\n"
                    "    status = 'OK' if path.exists() else 'MISSING'\n"
                    "    print(f'{status:8} {name}')\n"
                ),
            ),
            category="Project",
            long_running=False,
        ),
    ]


def run_desktop_action(
    action: DesktopAction,
    project_root: str | Path | None = None,
    timeout_seconds: int | None = 300,
    extra_env: Mapping[str, str] | None = None,
) -> ActionResult:
    """
    Run one desktop action safely.

    Args:
        action:
            The DesktopAction to run.

        project_root:
            Optional project root.

        timeout_seconds:
            Maximum time allowed for the command.
            Default is 300 seconds.

        extra_env:
            Optional environment variables.

    Returns:
        ActionResult containing output and status.
    """
    root = resolve_project_root(project_root)

    env = os.environ.copy()
    env["PYTHONPATH"] = str(root)

    if extra_env:
        env.update(dict(extra_env))

    try:
        completed = subprocess.run(
            action.command,
            cwd=str(root),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )

        return ActionResult(
            action_key=action.key,
            command=action.command,
            return_code=completed.returncode,
            stdout=completed.stdout or "",
            stderr=completed.stderr or "",
            cwd=str(root),
        )

    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = exc.stderr if isinstance(exc.stderr, str) else ""

        timeout_message = (
            f"Command timed out after {timeout_seconds} seconds.\n"
            "The desktop app stopped waiting, but your project is still safe."
        )

        return ActionResult(
            action_key=action.key,
            command=action.command,
            return_code=124,
            stdout=stdout,
            stderr=(stderr + "\n" + timeout_message).strip(),
            cwd=str(root),
        )

    except FileNotFoundError as exc:
        return ActionResult(
            action_key=action.key,
            command=action.command,
            return_code=127,
            stdout="",
            stderr=f"Command not found: {exc}",
            cwd=str(root),
        )


def format_command(command: Sequence[str]) -> str:
    """
    Convert a command tuple into a readable shell-style string.

    This is only for display. We do not execute this formatted string.
    """
    return " ".join(shlex.quote(part) for part in command)


def format_action_result(result: ActionResult) -> str:
    """
    Format an ActionResult for the desktop output box.
    """
    status = "PASS" if result.succeeded else "FAIL"

    return (
        f"Action: {result.action_key}\n"
        f"Status: {status}\n"
        f"Return code: {result.return_code}\n"
        f"Working folder: {result.cwd}\n"
        f"Command: {format_command(result.command)}\n"
        f"{'-' * 70}\n"
        f"{result.combined_output()}\n"
    )


def open_path_in_finder(path: str | Path) -> None:
    """
    Open a file or folder in macOS Finder.

    This is MacBook Air M2 focused because this project is being built on macOS.
    """
    target = Path(path).expanduser().resolve()

    if not target.exists():
        raise FileNotFoundError(f"Path does not exist: {target}")

    if sys.platform != "darwin":
        raise RuntimeError("Opening Finder is only supported on macOS in this project setup.")

    subprocess.Popen(["open", str(target)])


def build_terminal_shell_command(project_root: str | Path | None = None) -> str:
    """
    Build the shell command used to open the existing terminal assistant.

    We keep the existing app/main.py terminal interface.
    The desktop app simply opens it in a new macOS Terminal window.
    """
    root = resolve_project_root(project_root)

    return (
        f"cd {shlex.quote(str(root))}; "
        "source .venv/bin/activate 2>/dev/null || true; "
        "python app/main.py"
    )


def _applescript_string(value: str) -> str:
    """
    Escape a Python string so it can be safely inserted into AppleScript.
    """
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def launch_terminal_assistant(project_root: str | Path | None = None) -> None:
    """
    Open the existing Inside Buddy terminal assistant in a new Terminal window.

    This keeps Phase 12 backward-compatible with all previous CLI work.
    """
    if sys.platform != "darwin":
        raise RuntimeError("Terminal launch is currently optimized for macOS.")

    shell_command = build_terminal_shell_command(project_root)

    apple_script = (
        "tell application \"Terminal\" "
        f"to do script {_applescript_string(shell_command)}"
    )

    subprocess.Popen(["osascript", "-e", apple_script])
