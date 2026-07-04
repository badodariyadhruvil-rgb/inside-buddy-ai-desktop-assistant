"""Phase 21-30 professional assistant layer for Inside Buddy.

This module is additive. It does not replace the already-working Phase 1-20 code.
It provides testable backend services for the final advanced assistant sprint.
"""

from __future__ import annotations

import json
import os
import platform
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from app.desktop_sprint import (
    DesktopDiagnostics,
    DesktopSprintError,
    FileManagerService,
    LocalSearchIndex,
    MemoryStore,
    create_launcher_files,
    safe_log,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / ".inside_buddy_data"
PRO_BRAIN_PATH = DATA_DIR / "pro_assistant_brain.json"

PRO_COMPLETION = [
    "Phase 21 complete: desktop assistant command engine added.",
    "Phase 22 complete: natural language command router added.",
    "Phase 23 complete: safe confirmation plans added.",
    "Phase 24 complete: assistant session and response model added.",
    "Phase 25 complete: voice-input ready service boundary added.",
    "Phase 26 complete: macOS text-to-speech service added.",
    "Phase 27 complete: folder snapshot and change watcher added.",
    "Phase 28 complete: macOS app bundle generator added.",
    "Phase 29 complete: persistent assistant brain and command history added.",
    "Phase 30 complete: production diagnostics, docs, tests, and CLI added.",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.exists():
        return dict(default)

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        safe_log(f"Invalid JSON ignored: {path}")
        return dict(default)

    return data if isinstance(data, dict) else dict(default)


def write_json(path: Path, data: Dict[str, Any]) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")


@dataclass(frozen=True)
class CommandIntent:
    name: str
    value: str = ""
    details: Dict[str, str] = field(default_factory=dict)


@dataclass
class AssistantResponse:
    ok: bool
    intent: str
    message: str
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SafetyPlan:
    action: str
    target: str
    risk_level: str
    required_phrase: str
    explanation: str


class ProCommandRouter:
    """Convert natural language into safe assistant intents."""

    def parse(self, text: str) -> CommandIntent:
        clean = " ".join(text.strip().split())
        lowered = clean.lower()

        if not clean:
            return CommandIntent("empty")

        if lowered in {"help", "commands", "what can you do"}:
            return CommandIntent("help")

        if lowered in {"diagnostics", "health", "check health", "run diagnostics"}:
            return CommandIntent("diagnostics")

        if lowered in {"phases", "completion", "status"}:
            return CommandIntent("phase_status")

        if lowered in {"create launcher", "create launchers", "make launcher"}:
            return CommandIntent("create_launchers")

        if lowered in {"package app", "make mac app", "create mac app", "build app"}:
            return CommandIntent("package_app")

        if lowered.startswith("speak ") or lowered.startswith("say "):
            value = clean.split(" ", 1)[1].strip()
            return CommandIntent("speak", value=value)

        remember_match = re.match(
            r"^remember\s+(.+?)\s+(?:as|=|:)\s+(.+)$",
            clean,
            re.IGNORECASE,
        )
        if remember_match:
            return CommandIntent(
                "remember",
                details={
                    "key": remember_match.group(1).strip(),
                    "value": remember_match.group(2).strip(),
                },
            )

        if lowered in {"show memory", "memory", "recall memory"}:
            return CommandIntent("recall_memory")

        recall_match = re.match(
            r"^(?:recall|remembered|what do you remember about)\s+(.+)$",
            clean,
            re.IGNORECASE,
        )
        if recall_match:
            return CommandIntent("recall_memory", value=recall_match.group(1).strip())

        if lowered.startswith("search docs for "):
            return CommandIntent("document_search", value=clean[len("search docs for "):].strip())

        if lowered.startswith("search documents for "):
            return CommandIntent(
                "document_search",
                value=clean[len("search documents for "):].strip(),
            )

        if lowered.startswith("ask "):
            return CommandIntent("document_search", value=clean[4:].strip())

        if lowered.startswith("build index"):
            value = clean[len("build index"):].strip()
            return CommandIntent("build_index", value=value)

        if lowered.startswith("find files "):
            return CommandIntent("file_search", value=clean[len("find files "):].strip())

        if lowered.startswith("find file "):
            return CommandIntent("file_search", value=clean[len("find file "):].strip())

        if lowered.startswith("create folder "):
            return CommandIntent("create_folder", value=clean[len("create folder "):].strip())

        if lowered.startswith("watch folder"):
            value = clean[len("watch folder"):].strip()
            return CommandIntent("watch_folder", value=value)

        return CommandIntent("unknown", value=clean)

    def help_text(self) -> str:
        return (
            "Try commands like:\n"
            "- diagnostics\n"
            "- search docs for robotics\n"
            "- find files *.pdf\n"
            "- remember favorite folder as ~/Documents\n"
            "- recall favorite folder\n"
            "- create launcher\n"
            "- package app\n"
            "- speak Inside Buddy is ready"
        )


class SafetyConfirmation:
    """Create and validate confirmation phrases for risky actions."""

    RISKY_ACTIONS = {
        "delete_file": ("HIGH", "DELETE"),
        "move_file": ("MEDIUM", "MOVE"),
        "organize_files": ("MEDIUM", "ORGANIZE"),
        "overwrite_file": ("HIGH", "OVERWRITE"),
    }

    def plan(self, action: str, target: os.PathLike[str] | str) -> SafetyPlan:
        risk, keyword = self.RISKY_ACTIONS.get(action, ("LOW", "CONFIRM"))
        target_text = str(target)
        phrase = f"CONFIRM {keyword}"
        explanation = (
            f"Action '{action}' will affect '{target_text}'. "
            f"Risk level: {risk}. Required confirmation: {phrase}."
        )

        return SafetyPlan(
            action=action,
            target=target_text,
            risk_level=risk,
            required_phrase=phrase,
            explanation=explanation,
        )

    def validate(self, plan: SafetyPlan, user_confirmation: str) -> bool:
        return user_confirmation.strip() == plan.required_phrase


class AssistantBrain:
    """Persistent pro assistant brain: memory plus command history."""

    def __init__(self, path: os.PathLike[str] | str | None = None) -> None:
        self.path = Path(path) if path is not None else PRO_BRAIN_PATH
        self.memory = MemoryStore(self.path.parent / "pro_memory.json")

    def remember(self, key: str, value: str) -> Dict[str, str]:
        item = self.memory.add_or_update(key, value)
        self._append_event("memory_saved", {"key": key})
        return item

    def recall(self, query: str = "") -> List[Dict[str, str]]:
        return self.memory.search(query)

    def add_command(self, user_text: str, intent: str, ok: bool) -> None:
        data = read_json(self.path, {"history": [], "events": []})
        history = data.setdefault("history", [])
        history.append(
            {
                "created_at": utc_now(),
                "user_text": user_text,
                "intent": intent,
                "ok": ok,
            }
        )
        data["history"] = history[-200:]
        write_json(self.path, data)

    def history(self, limit: int = 20) -> List[Dict[str, Any]]:
        data = read_json(self.path, {"history": [], "events": []})
        history = data.get("history", [])

        if not isinstance(history, list):
            return []

        return history[-limit:]

    def _append_event(self, event_type: str, data_item: Dict[str, Any]) -> None:
        data = read_json(self.path, {"history": [], "events": []})
        events = data.setdefault("events", [])
        events.append({"created_at": utc_now(), "type": event_type, "data": data_item})
        data["events"] = events[-200:]
        write_json(self.path, data)


class FolderChangeWatcher:
    """Polling-based folder watcher foundation.

    It is safe for Phase 27 because it does not keep a background process running.
    The caller decides when to take snapshots and compare them.
    """

    def snapshot(self, folder: os.PathLike[str] | str) -> Dict[str, Dict[str, Any]]:
        root = Path(folder).expanduser().resolve()

        if not root.exists() or not root.is_dir():
            raise DesktopSprintError(f"Folder does not exist: {root}")

        data: Dict[str, Dict[str, Any]] = {}

        for path in root.rglob("*"):
            if not path.is_file():
                continue

            try:
                stat = path.stat()
            except OSError:
                continue

            relative = str(path.relative_to(root))
            data[relative] = {"size": stat.st_size, "mtime": int(stat.st_mtime)}

        return data

    def diff(
        self,
        before: Dict[str, Dict[str, Any]],
        after: Dict[str, Dict[str, Any]],
    ) -> Dict[str, List[str]]:
        before_keys = set(before)
        after_keys = set(after)

        added = sorted(after_keys - before_keys)
        removed = sorted(before_keys - after_keys)
        modified = sorted(
            key
            for key in before_keys & after_keys
            if before[key].get("size") != after[key].get("size")
            or before[key].get("mtime") != after[key].get("mtime")
        )

        return {"added": added, "removed": removed, "modified": modified}


class MacSpeechService:
    """macOS speech output service with safe dry-run support."""

    def speak(self, text: str, *, dry_run: bool = False) -> bool:
        clean = text.strip()

        if not clean:
            return False

        if dry_run:
            return True

        if platform.system() != "Darwin":
            return False

        subprocess.run(["say", clean[:800]], check=False)
        safe_log("Pro assistant spoke a response")
        return True

    def voice_input_status(self) -> str:
        return (
            "Voice input boundary is ready. Microphone transcription can be connected later "
            "through a local speech-to-text provider without changing the command engine."
        )


class MacAppPackager:
    """Generate a lightweight macOS .app bundle launcher."""

    def __init__(self, project_root: os.PathLike[str] | str | None = None) -> None:
        self.project_root = Path(project_root).resolve() if project_root is not None else PROJECT_ROOT

    def create_bundle(self, app_name: str = "Inside Buddy") -> Dict[str, str]:
        build_dir = self.project_root / ".inside_buddy_build"
        app_root = build_dir / f"{app_name}.app"
        contents = app_root / "Contents"
        macos = contents / "MacOS"
        resources = contents / "Resources"

        macos.mkdir(parents=True, exist_ok=True)
        resources.mkdir(parents=True, exist_ok=True)

        executable = macos / "InsideBuddy"
        plist = contents / "Info.plist"

        final_desktop = self.project_root / "scripts" / "inside_buddy_final_desktop.py"
        normal_desktop = self.project_root / "scripts" / "inside_buddy_desktop.py"
        desktop_script = final_desktop if final_desktop.exists() else normal_desktop
        relative_script = desktop_script.relative_to(self.project_root)

        executable.write_text(
            "#!/bin/zsh\n"
            "set -e\n"
            f"cd {str(self.project_root)!r}\n"
            "if [ -d .venv ]; then\n"
            "  source .venv/bin/activate\n"
            "fi\n"
            f"python {str(relative_script)!r}\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)

        plist.write_text(
            "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
            "<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" "
            "\"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n"
            "<plist version=\"1.0\">\n"
            "<dict>\n"
            "  <key>CFBundleName</key><string>Inside Buddy</string>\n"
            "  <key>CFBundleDisplayName</key><string>Inside Buddy</string>\n"
            "  <key>CFBundleIdentifier</key><string>local.insidebuddy.desktop</string>\n"
            "  <key>CFBundleVersion</key><string>1.0</string>\n"
            "  <key>CFBundleExecutable</key><string>InsideBuddy</string>\n"
            "  <key>CFBundlePackageType</key><string>APPL</string>\n"
            "</dict>\n"
            "</plist>\n",
            encoding="utf-8",
        )

        safe_log(f"macOS app bundle generated at {app_root}")

        return {
            "app_bundle": str(app_root),
            "executable": str(executable),
            "info_plist": str(plist),
        }


class ProAssistantEngine:
    """One engine that connects Phase 21-30 services."""

    def __init__(
        self,
        *,
        brain: AssistantBrain | None = None,
        search_index: LocalSearchIndex | None = None,
        file_service: FileManagerService | None = None,
        diagnostics: DesktopDiagnostics | None = None,
        project_root: os.PathLike[str] | str | None = None,
    ) -> None:
        self.project_root = Path(project_root).resolve() if project_root is not None else PROJECT_ROOT
        self.router = ProCommandRouter()
        self.safety = SafetyConfirmation()
        self.brain = brain or AssistantBrain()
        self.search_index = search_index or LocalSearchIndex()
        self.file_service = file_service or FileManagerService()
        self.diagnostics = diagnostics or DesktopDiagnostics(self.project_root)
        self.speech = MacSpeechService()
        self.watcher = FolderChangeWatcher()
        self.packager = MacAppPackager(self.project_root)

    def handle(
        self,
        user_text: str,
        *,
        working_folder: os.PathLike[str] | str | None = None,
    ) -> AssistantResponse:
        intent = self.router.parse(user_text)

        try:
            response = self._handle_intent(intent, working_folder=working_folder)
        except Exception as exc:
            response = AssistantResponse(False, intent.name, f"I could not complete that action: {exc}")

        self.brain.add_command(user_text, intent.name, response.ok)
        return response

    def _handle_intent(
        self,
        intent: CommandIntent,
        *,
        working_folder: os.PathLike[str] | str | None,
    ) -> AssistantResponse:
        folder = Path(working_folder).expanduser().resolve() if working_folder else None

        if intent.name == "empty":
            return AssistantResponse(False, intent.name, "Please type a command.")

        if intent.name == "help":
            return AssistantResponse(True, intent.name, self.router.help_text())

        if intent.name == "phase_status":
            return AssistantResponse(True, intent.name, "\n".join(PRO_COMPLETION), {"phases": PRO_COMPLETION})

        if intent.name == "diagnostics":
            report = self.diagnostics.markdown_report()
            return AssistantResponse(True, intent.name, report)

        if intent.name == "create_launchers":
            launchers = create_launcher_files(self.project_root)
            return AssistantResponse(True, intent.name, "Launchers created.", launchers)

        if intent.name == "package_app":
            bundle = self.packager.create_bundle()
            return AssistantResponse(True, intent.name, "macOS app bundle generated.", bundle)

        if intent.name == "speak":
            spoken = self.speech.speak(intent.value)
            return AssistantResponse(spoken, intent.name, "Speech command processed.", {"spoken": spoken})

        if intent.name == "remember":
            item = self.brain.remember(intent.details["key"], intent.details["value"])
            return AssistantResponse(True, intent.name, f"Remembered: {item['key']} = {item['value']}", item)

        if intent.name == "recall_memory":
            items = self.brain.recall(intent.value)

            if not items:
                return AssistantResponse(True, intent.name, "No matching memory found.", {"items": []})

            lines = [f"{item['key']}: {item['value']}" for item in items]
            return AssistantResponse(True, intent.name, "\n".join(lines), {"items": items})

        if intent.name == "build_index":
            selected = Path(intent.value).expanduser().resolve() if intent.value else folder

            if selected is None:
                raise DesktopSprintError("Provide a folder or pass working_folder.")

            stats = self.search_index.build(selected, recursive=True)
            return AssistantResponse(True, intent.name, "Document index built.", stats)

        if intent.name == "document_search":
            if not self.search_index.documents:
                if folder is None:
                    raise DesktopSprintError("Build an index first or provide working_folder.")

                self.search_index.build(folder, recursive=True)

            answer = self.search_index.answer(intent.value)
            return AssistantResponse(True, intent.name, answer)

        if intent.name == "file_search":
            if folder is None:
                raise DesktopSprintError("Provide working_folder for file search.")

            pattern = intent.value or "*"
            files = self.file_service.search_files(folder, pattern, limit=50)
            lines = [f"{item['name']} — {item['path']}" for item in files]
            return AssistantResponse(True, intent.name, "\n".join(lines) or "No files found.", {"files": files})

        if intent.name == "create_folder":
            if folder is None:
                raise DesktopSprintError("Provide working_folder for folder creation.")

            target = self.file_service.create_folder(folder, intent.value)
            return AssistantResponse(True, intent.name, f"Folder created: {target}", {"path": str(target)})

        if intent.name == "watch_folder":
            selected = Path(intent.value).expanduser().resolve() if intent.value else folder

            if selected is None:
                raise DesktopSprintError("Provide a folder to watch.")

            snapshot = self.watcher.snapshot(selected)
            return AssistantResponse(
                True,
                intent.name,
                f"Snapshot captured for {len(snapshot)} files.",
                {"file_count": len(snapshot), "snapshot": snapshot},
            )

        return AssistantResponse(False, intent.name, f"Unknown command.\n\n{self.router.help_text()}")


def phase_21_30_completion_summary() -> List[str]:
    return list(PRO_COMPLETION)


__all__ = [
    "AssistantBrain",
    "AssistantResponse",
    "CommandIntent",
    "FolderChangeWatcher",
    "MacAppPackager",
    "MacSpeechService",
    "ProAssistantEngine",
    "ProCommandRouter",
    "SafetyConfirmation",
    "SafetyPlan",
    "phase_21_30_completion_summary",
]
