"""Phase 13-20 desktop sprint services for Inside Buddy.

This module contains the safe, testable logic used by the desktop app.
The Tkinter UI lives in scripts/inside_buddy_desktop.py.

Design goals:
- Keep existing Inside Buddy phases untouched.
- Use only Python standard library modules.
- Keep dangerous actions behind confirmations.
- Make everything testable without opening a GUI window.
"""

from __future__ import annotations

import fnmatch
import json
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / ".inside_buddy_data"
LOG_DIR = DATA_DIR / "logs"
SETTINGS_PATH = DATA_DIR / "desktop_settings.json"
MEMORY_PATH = DATA_DIR / "desktop_memory.json"


TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".csv",
    ".json",
    ".py",
    ".html",
    ".css",
    ".js",
    ".ts",
    ".yaml",
    ".yml",
    ".log",
}

SKIP_FOLDERS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".inside_buddy_backups",
}

CATEGORY_BY_EXTENSION = {
    ".png": "Images",
    ".jpg": "Images",
    ".jpeg": "Images",
    ".gif": "Images",
    ".webp": "Images",
    ".heic": "Images",
    ".pdf": "PDFs",
    ".doc": "Word_Documents",
    ".docx": "Word_Documents",
    ".xls": "Excel_Files",
    ".xlsx": "Excel_Files",
    ".ppt": "PowerPoint_Files",
    ".pptx": "PowerPoint_Files",
    ".txt": "Text_Files",
    ".md": "Markdown_Files",
    ".csv": "CSV_Files",
    ".json": "JSON_Files",
    ".py": "Code_Files",
    ".js": "Code_Files",
    ".ts": "Code_Files",
    ".html": "Code_Files",
    ".css": "Code_Files",
    ".zip": "Archives",
    ".rar": "Archives",
    ".7z": "Archives",
}


class DesktopSprintError(RuntimeError):
    """Raised when a safe desktop-sprint operation cannot be completed."""


def utc_now() -> str:
    """Return a stable ISO timestamp for logs, settings, and memory."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_runtime_folders() -> None:
    """Create local runtime folders used by the desktop sprint."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def safe_log(message: str, *, log_name: str = "desktop_sprint.log") -> Path:
    """Append a simple log entry and return the log path."""
    ensure_runtime_folders()
    log_path = LOG_DIR / log_name
    line = f"[{utc_now()}] {message}\n"
    log_path.write_text(
        log_path.read_text(encoding="utf-8") + line if log_path.exists() else line,
        encoding="utf-8",
    )
    return log_path


def normalize_folder(folder: os.PathLike[str] | str) -> Path:
    """Resolve and validate a folder path."""
    path = Path(folder).expanduser().resolve()
    if not path.exists():
        raise DesktopSprintError(f"Folder does not exist: {path}")
    if not path.is_dir():
        raise DesktopSprintError(f"Path is not a folder: {path}")
    return path


def normalize_file(path: os.PathLike[str] | str) -> Path:
    """Resolve and validate a file path."""
    resolved = Path(path).expanduser().resolve()
    if not resolved.exists():
        raise DesktopSprintError(f"File does not exist: {resolved}")
    if not resolved.is_file():
        raise DesktopSprintError(f"Path is not a file: {resolved}")
    return resolved


def unique_target_path(target: Path) -> Path:
    """Return a non-existing path by adding a counter if needed."""
    if not target.exists():
        return target
    stem = target.stem
    suffix = target.suffix
    parent = target.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


class SprintSettings:
    """Tiny JSON settings manager for the desktop app."""

    DEFAULTS: Dict[str, Any] = {
        "assistant_name": "Inside Buddy",
        "theme": "system",
        "safe_mode": True,
        "max_search_results": 20,
        "speak_responses": False,
        "last_document_folder": "",
        "last_file_folder": "",
        "updated_at": "",
    }

    def __init__(self, path: os.PathLike[str] | str | None = None) -> None:
        self.path = Path(path) if path is not None else SETTINGS_PATH

    def load(self) -> Dict[str, Any]:
        data = dict(self.DEFAULTS)
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    data.update(loaded)
            except json.JSONDecodeError:
                safe_log(f"Settings file was invalid JSON: {self.path}")
        return data

    def save(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        clean = dict(self.DEFAULTS)
        clean.update(settings)
        clean["updated_at"] = utc_now()
        self.path.write_text(json.dumps(clean, indent=2, sort_keys=True), encoding="utf-8")
        safe_log("Desktop settings saved")
        return clean

    def update(self, **changes: Any) -> Dict[str, Any]:
        settings = self.load()
        settings.update(changes)
        return self.save(settings)


class MemoryStore:
    """Small editable memory store used by the desktop Memory tab."""

    def __init__(self, path: os.PathLike[str] | str | None = None) -> None:
        self.path = Path(path) if path is not None else MEMORY_PATH

    def _load_raw(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {"items": []}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            safe_log(f"Memory file was invalid JSON: {self.path}")
            return {"items": []}
        if not isinstance(data, dict):
            return {"items": []}
        items = data.get("items", [])
        if not isinstance(items, list):
            return {"items": []}
        return {"items": items}

    def _save_raw(self, data: Dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")

    def list_items(self) -> List[Dict[str, str]]:
        items = []
        for item in self._load_raw().get("items", []):
            if isinstance(item, dict):
                items.append(
                    {
                        "key": str(item.get("key", "")),
                        "value": str(item.get("value", "")),
                        "created_at": str(item.get("created_at", "")),
                        "updated_at": str(item.get("updated_at", "")),
                    }
                )
        return items

    def add_or_update(self, key: str, value: str) -> Dict[str, str]:
        clean_key = key.strip()
        clean_value = value.strip()
        if not clean_key:
            raise DesktopSprintError("Memory key cannot be empty.")
        if not clean_value:
            raise DesktopSprintError("Memory value cannot be empty.")

        data = self._load_raw()
        items = data["items"]
        now = utc_now()

        for item in items:
            if isinstance(item, dict) and str(item.get("key", "")).lower() == clean_key.lower():
                item["key"] = clean_key
                item["value"] = clean_value
                item["updated_at"] = now
                self._save_raw(data)
                safe_log(f"Memory updated: {clean_key}")
                return {
                    "key": clean_key,
                    "value": clean_value,
                    "created_at": str(item.get("created_at", now)),
                    "updated_at": now,
                }

        new_item = {
            "key": clean_key,
            "value": clean_value,
            "created_at": now,
            "updated_at": now,
        }
        items.append(new_item)
        self._save_raw(data)
        safe_log(f"Memory added: {clean_key}")
        return new_item

    def delete(self, key: str) -> bool:
        clean_key = key.strip().lower()
        data = self._load_raw()
        old_count = len(data["items"])
        data["items"] = [
            item
            for item in data["items"]
            if not (isinstance(item, dict) and str(item.get("key", "")).lower() == clean_key)
        ]
        changed = len(data["items"]) != old_count
        if changed:
            self._save_raw(data)
            safe_log(f"Memory deleted: {key}")
        return changed

    def search(self, query: str) -> List[Dict[str, str]]:
        term = query.strip().lower()
        if not term:
            return self.list_items()
        return [
            item
            for item in self.list_items()
            if term in item["key"].lower() or term in item["value"].lower()
        ]


@dataclass
class TextDocument:
    """A small indexed text document."""

    path: Path
    title: str
    text: str
    size_bytes: int
    modified_at: str


class LocalSearchIndex:
    """Lightweight local search engine for the desktop app.

    This does not replace the existing Phase 1/2 RAG system. It gives the
    desktop window an immediate, dependency-free search layer and keeps the
    old project safe.
    """

    def __init__(self) -> None:
        self.documents: List[TextDocument] = []
        self.indexed_folder: Optional[Path] = None

    def build(
        self,
        folder: os.PathLike[str] | str,
        *,
        recursive: bool = True,
        max_files: int = 500,
    ) -> Dict[str, Any]:
        root = normalize_folder(folder)
        self.documents = []
        self.indexed_folder = root
        candidates: Iterable[Path] = root.rglob("*") if recursive else root.glob("*")

        scanned = 0
        skipped = 0

        for path in candidates:
            if scanned >= max_files:
                break
            if not path.is_file():
                continue
            if any(part in SKIP_FOLDERS for part in path.parts):
                skipped += 1
                continue
            if path.suffix.lower() not in TEXT_EXTENSIONS:
                skipped += 1
                continue

            scanned += 1
            document = self._read_document(path)
            if document is None:
                skipped += 1
                continue
            self.documents.append(document)

        safe_log(f"Built desktop text index for {root} with {len(self.documents)} documents")
        return {
            "folder": str(root),
            "documents": len(self.documents),
            "scanned": scanned,
            "skipped": skipped,
            "recursive": recursive,
        }

    def _read_document(self, path: Path) -> Optional[TextDocument]:
        try:
            raw_text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return None

        text = raw_text[:200_000]

        try:
            stat = path.stat()
        except OSError:
            return None

        modified_at = datetime.fromtimestamp(
            stat.st_mtime,
            tz=timezone.utc,
        ).replace(microsecond=0).isoformat()

        return TextDocument(
            path=path,
            title=path.name,
            text=text,
            size_bytes=stat.st_size,
            modified_at=modified_at,
        )

    def search(self, query: str, *, limit: int = 10) -> List[Dict[str, Any]]:
        terms = [term.lower() for term in query.split() if term.strip()]
        if not terms:
            return []

        results: List[Dict[str, Any]] = []

        for document in self.documents:
            haystack = f"{document.title}\n{document.text}".lower()
            score = 0

            for term in terms:
                score += haystack.count(term)
                if term in document.title.lower():
                    score += 5

            if score <= 0:
                continue

            results.append(
                {
                    "path": str(document.path),
                    "title": document.title,
                    "score": score,
                    "snippet": self._snippet(document.text, terms),
                    "size_bytes": document.size_bytes,
                    "modified_at": document.modified_at,
                }
            )

        results.sort(key=lambda item: item["score"], reverse=True)
        return results[:limit]

    def answer(self, question: str, *, limit: int = 3) -> str:
        results = self.search(question, limit=limit)

        if not results:
            return (
                "I could not find a matching answer in the currently indexed text files.\n\n"
                "Select a folder in the Documents tab, click Build Index, and then ask again."
            )

        lines = ["I found these local sources that look relevant:", ""]

        for index, item in enumerate(results, start=1):
            lines.append(f"{index}. {item['title']}")
            lines.append(f"   Source: {item['path']}")
            lines.append(f"   Match: {item['snippet']}")
            lines.append("")

        return "\n".join(lines).strip()

    @staticmethod
    def _snippet(text: str, terms: List[str], *, radius: int = 90) -> str:
        lower = text.lower()
        first_position = -1

        for term in terms:
            position = lower.find(term)
            if position != -1 and (first_position == -1 or position < first_position):
                first_position = position

        if first_position == -1:
            snippet = text[: radius * 2]
        else:
            start = max(0, first_position - radius)
            end = min(len(text), first_position + radius)
            snippet = text[start:end]

        return " ".join(snippet.split())


class FileManagerService:
    """Safe file operations for the desktop File Manager tab."""

    def search_files(
        self,
        folder: os.PathLike[str] | str,
        pattern: str,
        *,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        root = normalize_folder(folder)
        clean_pattern = pattern.strip() or "*"
        lowered = clean_pattern.lower()
        results: List[Dict[str, Any]] = []

        for path in root.rglob("*"):
            if len(results) >= limit:
                break
            if not path.is_file():
                continue
            if any(part in SKIP_FOLDERS for part in path.parts):
                continue

            name = path.name.lower()
            wildcard_match = fnmatch.fnmatch(name, lowered)
            contains_match = lowered.replace("*", "") in name

            if wildcard_match or contains_match:
                stat = path.stat()
                results.append(
                    {
                        "name": path.name,
                        "path": str(path),
                        "size_bytes": stat.st_size,
                        "extension": path.suffix.lower(),
                        "modified_at": datetime.fromtimestamp(
                            stat.st_mtime,
                            tz=timezone.utc,
                        ).replace(microsecond=0).isoformat(),
                    }
                )

        return results

    def create_folder(self, parent: os.PathLike[str] | str, name: str) -> Path:
        root = normalize_folder(parent)
        clean_name = name.strip()

        if not clean_name:
            raise DesktopSprintError("Folder name cannot be empty.")

        if "/" in clean_name or "\\" in clean_name:
            raise DesktopSprintError("Folder name cannot contain path separators.")

        target = root / clean_name
        target.mkdir(parents=False, exist_ok=True)
        safe_log(f"Folder created: {target}")
        return target

    def copy_file(
        self,
        source: os.PathLike[str] | str,
        destination_folder: os.PathLike[str] | str,
    ) -> Path:
        src = normalize_file(source)
        dst_folder = normalize_folder(destination_folder)
        target = unique_target_path(dst_folder / src.name)
        shutil.copy2(src, target)
        safe_log(f"File copied from {src} to {target}")
        return target

    def move_file(
        self,
        source: os.PathLike[str] | str,
        destination_folder: os.PathLike[str] | str,
    ) -> Path:
        src = normalize_file(source)
        dst_folder = normalize_folder(destination_folder)
        target = unique_target_path(dst_folder / src.name)
        shutil.move(str(src), str(target))
        safe_log(f"File moved from {src} to {target}")
        return target

    def organize_preview(self, folder: os.PathLike[str] | str) -> List[Dict[str, str]]:
        root = normalize_folder(folder)
        preview: List[Dict[str, str]] = []

        for path in root.iterdir():
            if not path.is_file():
                continue

            category = CATEGORY_BY_EXTENSION.get(path.suffix.lower(), "Other_Files")
            preview.append(
                {
                    "file": path.name,
                    "current_path": str(path),
                    "category": category,
                    "target_folder": str(root / category),
                }
            )

        preview.sort(key=lambda item: (item["category"], item["file"].lower()))
        return preview

    def organize_files(
        self,
        folder: os.PathLike[str] | str,
        *,
        confirmation: str,
    ) -> Dict[str, Any]:
        if confirmation != "ORGANIZE":
            raise DesktopSprintError("Type ORGANIZE exactly to move files into category folders.")

        root = normalize_folder(folder)
        preview = self.organize_preview(root)
        moved: List[str] = []

        for item in preview:
            source = Path(item["current_path"])
            target_folder = Path(item["target_folder"])
            target_folder.mkdir(exist_ok=True)
            target = unique_target_path(target_folder / source.name)
            shutil.move(str(source), str(target))
            moved.append(str(target))

        safe_log(f"Organized {len(moved)} files in {root}")
        return {"folder": str(root), "moved_count": len(moved), "moved_files": moved}

    def open_in_finder(self, path: os.PathLike[str] | str) -> bool:
        target = Path(path).expanduser().resolve()

        if not target.exists():
            raise DesktopSprintError(f"Path does not exist: {target}")

        if platform.system() == "Darwin":
            command = ["open", "-R", str(target)] if target.is_file() else ["open", str(target)]
            subprocess.run(command, check=False)
            safe_log(f"Opened in Finder: {target}")
            return True

        return False


class VoiceCommandService:
    """Text-first voice command helper.

    The desktop UI lets the user type a voice-style command and optionally
    speaks responses using the macOS `say` command. This keeps Phase 17 safe
    and dependency-free before adding microphone wake-word features later.
    """

    def parse(self, command: str) -> Dict[str, str]:
        clean = " ".join(command.strip().split())
        lowered = clean.lower()

        if not clean:
            return {"action": "empty", "value": ""}

        if lowered.startswith("say "):
            return {"action": "say", "value": clean[4:].strip()}

        if lowered.startswith("search "):
            return {"action": "search", "value": clean[7:].strip()}

        if lowered in {"health", "check health", "diagnostics"}:
            return {"action": "health", "value": ""}

        if lowered in {"memory", "show memory", "open memory"}:
            return {"action": "memory", "value": ""}

        if lowered in {"open project", "open folder", "open finder"}:
            return {"action": "open_project", "value": ""}

        if lowered in {"help", "commands", "what can you do"}:
            return {"action": "help", "value": ""}

        return {"action": "unknown", "value": clean}

    def speak(self, text: str) -> bool:
        clean = text.strip()

        if not clean:
            return False

        if platform.system() != "Darwin":
            return False

        subprocess.run(["say", clean[:800]], check=False)
        safe_log("Spoke response with macOS say command")
        return True

    def help_text(self) -> str:
        return (
            "Try commands like:\n"
            "- health\n"
            "- show memory\n"
            "- open project\n"
            "- search your topic\n"
            "- say Inside Buddy is working"
        )


class DesktopDiagnostics:
    """Project health checks used by the desktop Diagnostics tab."""

    def __init__(self, project_root: os.PathLike[str] | str | None = None) -> None:
        self.project_root = Path(project_root).resolve() if project_root is not None else PROJECT_ROOT

    def run(self) -> List[Dict[str, str]]:
        checks = [
            self._check_path("Project root", self.project_root, "dir"),
            self._check_path("app folder", self.project_root / "app", "dir"),
            self._check_path("scripts folder", self.project_root / "scripts", "dir"),
            self._check_path("tests folder", self.project_root / "tests", "dir"),
            self._check_path("requirements.txt", self.project_root / "requirements.txt", "file"),
            self._check_python_version(),
            self._check_tkinter(),
        ]
        safe_log("Desktop diagnostics completed")
        return checks

    def _check_path(self, name: str, path: Path, expected: str) -> Dict[str, str]:
        if expected == "dir":
            passed = path.exists() and path.is_dir()
        else:
            passed = path.exists() and path.is_file()

        return {
            "name": name,
            "status": "PASS" if passed else "WARN",
            "detail": str(path),
        }

    def _check_python_version(self) -> Dict[str, str]:
        major, minor = sys.version_info[:2]
        passed = major == 3 and minor >= 10

        return {
            "name": "Python version",
            "status": "PASS" if passed else "WARN",
            "detail": platform.python_version(),
        }

    def _check_tkinter(self) -> Dict[str, str]:
        try:
            import tkinter  # noqa: F401
        except Exception as exc:
            return {"name": "Tkinter desktop UI", "status": "WARN", "detail": str(exc)}

        return {"name": "Tkinter desktop UI", "status": "PASS", "detail": "Available"}

    def markdown_report(self) -> str:
        checks = self.run()
        pass_count = sum(1 for check in checks if check["status"] == "PASS")
        warn_count = sum(1 for check in checks if check["status"] != "PASS")

        lines = [
            "# Inside Buddy Desktop Sprint Diagnostics",
            "",
            f"Project root: `{self.project_root}`",
            f"Created at: `{utc_now()}`",
            "",
            f"PASS: {pass_count}",
            f"WARN: {warn_count}",
            "",
            "## Checks",
            "",
        ]

        for check in checks:
            lines.append(f"- **{check['status']}** — {check['name']}: `{check['detail']}`")

        return "\n".join(lines)

    def export_report(self, destination: os.PathLike[str] | str | None = None) -> Path:
        ensure_runtime_folders()
        target = Path(destination) if destination is not None else LOG_DIR / "desktop_diagnostics.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.markdown_report(), encoding="utf-8")
        safe_log(f"Diagnostics report exported: {target}")
        return target


def create_launcher_files(project_root: os.PathLike[str] | str | None = None) -> Dict[str, str]:
    """Create Mac-friendly launcher files for the desktop app."""
    root = Path(project_root).resolve() if project_root is not None else PROJECT_ROOT
    scripts_dir = root / "scripts"
    scripts_dir.mkdir(exist_ok=True)

    shell_launcher = scripts_dir / "run_desktop_app.sh"
    command_launcher = root / "Open Inside Buddy.command"

    launcher_body = f"""#!/bin/zsh
set -e
cd {str(root)!r}
if [ -d .venv ]; then
  source .venv/bin/activate
fi
python scripts/inside_buddy_desktop.py
"""

    shell_launcher.write_text(launcher_body, encoding="utf-8")
    command_launcher.write_text(launcher_body, encoding="utf-8")
    shell_launcher.chmod(0o755)
    command_launcher.chmod(0o755)

    safe_log("Desktop launchers created")

    return {
        "shell_launcher": str(shell_launcher),
        "command_launcher": str(command_launcher),
    }


def phase_completion_summary() -> List[str]:
    """Return the completion checklist for Phase 13-20."""
    return [
        "Phase 13 complete: upgraded desktop shell services added.",
        "Phase 14 complete: chat service can answer from the local desktop index.",
        "Phase 15 complete: local text document indexing and source snippets added.",
        "Phase 16 complete: safe file manager services added.",
        "Phase 17 complete: text-first voice command and macOS speech support added.",
        "Phase 18 complete: settings and editable desktop memory added.",
        "Phase 19 complete: Mac launcher generation added.",
        "Phase 20 complete: diagnostics, logs, docs, and tests added.",
    ]


__all__ = [
    "DesktopDiagnostics",
    "DesktopSprintError",
    "FileManagerService",
    "LocalSearchIndex",
    "MemoryStore",
    "SprintSettings",
    "VoiceCommandService",
    "create_launcher_files",
    "phase_completion_summary",
    "safe_log",
]
