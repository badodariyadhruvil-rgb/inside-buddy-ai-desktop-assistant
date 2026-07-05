from __future__ import annotations

import json
import re
import shlex
import shutil
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterable, List


IGNORED_DIRECTORY_NAMES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".inside_buddy_backups",
    ".inside_buddy_trash",
}

FILE_TYPE_FOLDERS = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".tiff", ".bmp", ".svg"},
    "PDFs": {".pdf"},
    "Word_Documents": {".doc", ".docx", ".odt"},
    "Spreadsheets": {".xls", ".xlsx", ".ods"},
    "Presentations": {".ppt", ".pptx", ".odp"},
    "Text_Files": {".txt", ".md", ".rtf"},
    "Data_Files": {".csv", ".json", ".xml", ".yaml", ".yml", ".parquet"},
    "Code_Files": {
        ".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".java", ".c", ".cpp",
        ".h", ".hpp", ".rs", ".go", ".swift", ".kt", ".sql", ".sh",
    },
    "Archives": {".zip", ".tar", ".gz", ".rar", ".7z"},
    "Audio": {".mp3", ".wav", ".aac", ".flac", ".m4a"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv", ".webm"},
}


@dataclass(frozen=True)
class ActionStep:
    operation: str
    source: str
    destination: str = ""
    reason: str = ""
    will_change_files: bool = False


@dataclass
class ActionPlan:
    command: str
    root: str
    summary: str
    steps: List[ActionStep] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    safe_to_apply: bool = True

    def has_changes(self) -> bool:
        return any(step.will_change_files for step in self.steps)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["has_changes"] = self.has_changes()
        return data

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)


@dataclass
class ExecutionResult:
    plan: ActionPlan
    applied: bool = False
    completed_steps: List[ActionStep] = field(default_factory=list)
    skipped_steps: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def success(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict:
        return {
            "applied": self.applied,
            "success": self.success(),
            "plan": self.plan.to_dict(),
            "completed_steps": [asdict(step) for step in self.completed_steps],
            "skipped_steps": self.skipped_steps,
            "errors": self.errors,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)


class SafeActionExecutor:
    """Plan-first file action engine for Inside Buddy."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def create_plan(self, command: str) -> ActionPlan:
        command = command.strip()
        if not command:
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary="No command was provided.",
                warnings=[
                    "Type a file action such as: find pdf, copy a.txt to backup/a.txt, or organize folder Downloads."
                ],
                safe_to_apply=False,
            )

        normalized = re.sub(r"\s+", " ", command.strip())
        lowered = normalized.lower()

        try:
            if self._starts_with_any(lowered, ("find", "search", "locate")):
                return self._plan_search(normalized)
            if self._starts_with_any(lowered, ("organize", "organise")):
                return self._plan_organize(normalized)
            if self._starts_with_any(lowered, ("copy", "duplicate")):
                return self._plan_copy(normalized)
            if self._starts_with_any(lowered, ("move",)):
                return self._plan_move(normalized)
            if self._starts_with_any(lowered, ("rename",)):
                return self._plan_rename(normalized)
            if self._starts_with_any(lowered, ("delete", "remove")):
                return self._plan_safe_delete(normalized)
            if lowered.startswith("create folder") or lowered.startswith("make folder") or lowered.startswith("mkdir"):
                return self._plan_create_folder(normalized)
        except ValueError as exc:
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary="Blocked unsafe or invalid path.",
                warnings=[str(exc)],
                safe_to_apply=False,
            )

        return ActionPlan(
            command=command,
            root=str(self.root),
            summary="I understood that this is a file action request, but I do not yet know this command pattern.",
            warnings=[
                "Supported commands: find/search/locate, organize folder, copy A to B, move A to B, rename A to B, delete A, create folder A."
            ],
            safe_to_apply=False,
        )

    def execute(self, command: str, apply: bool = False) -> ExecutionResult:
        plan = self.create_plan(command)
        result = ExecutionResult(plan=plan, applied=apply)

        if not apply or not plan.has_changes():
            return result

        if not plan.safe_to_apply:
            result.errors.append("Plan is not marked safe to apply.")
            return result

        for step in plan.steps:
            if not step.will_change_files:
                result.skipped_steps.append(f"Preview-only step skipped: {step.operation} {step.source}")
                continue

            try:
                self._apply_step(step)
                result.completed_steps.append(step)
            except Exception as exc:
                result.errors.append(f"{step.operation} failed for {step.source}: {exc}")

        return result

    def render_markdown(self, result: ExecutionResult) -> str:
        plan = result.plan
        lines = ["# Inside Buddy Super Phase 3 Action Plan", ""]
        lines.append(f"Command: `{plan.command}`")
        lines.append(f"Root: `{plan.root}`")
        lines.append(f"Summary: {plan.summary}")
        lines.append("")

        if plan.warnings:
            lines.append("## Warnings")
            for warning in plan.warnings:
                lines.append(f"- {warning}")
            lines.append("")

        if plan.steps:
            lines.append("## Steps")
            for index, step in enumerate(plan.steps, start=1):
                change = "changes files" if step.will_change_files else "preview only"
                if step.destination:
                    lines.append(f"{index}. **{step.operation}** `{step.source}` → `{step.destination}` ({change})")
                else:
                    lines.append(f"{index}. **{step.operation}** `{step.source}` ({change})")

                if step.reason:
                    lines.append(f"   - Reason: {step.reason}")

            lines.append("")
        else:
            lines.append("No steps were produced.")
            lines.append("")

        if result.applied:
            lines.append("## Execution Result")
            lines.append(f"Completed steps: **{len(result.completed_steps)}**")
            lines.append(f"Skipped steps: **{len(result.skipped_steps)}**")

            if result.errors:
                lines.append("Errors:")
                for error in result.errors:
                    lines.append(f"- {error}")
            else:
                lines.append("Status: **PASS**")
        else:
            if plan.has_changes():
                lines.append("Dry run only. Add `--apply` to perform this plan.")
            else:
                lines.append("This command is preview/search only, so no file changes were needed.")

        return "\n".join(lines)

    def _plan_search(self, command: str) -> ActionPlan:
        query = self._strip_first_word(command)
        query = re.sub(r"^(for|files?|named)\s+", "", query, flags=re.IGNORECASE).strip().strip('"')

        if not query:
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary="Search query is missing.",
                warnings=["Example: find pdf or search invoice"],
                safe_to_apply=False,
            )

        matches = self._search_files(query)
        steps = [
            ActionStep(
                operation="match",
                source=str(path.relative_to(self.root)),
                reason=f"File name matches search query '{query}'.",
                will_change_files=False,
            )
            for path in matches
        ]

        warnings = [] if steps else ["No matching files found inside the selected root."]

        return ActionPlan(
            command=command,
            root=str(self.root),
            summary=f"Found {len(steps)} matching file(s).",
            steps=steps,
            warnings=warnings,
        )

    def _plan_organize(self, command: str) -> ActionPlan:
        folder_text = re.sub(r"^(organize|organise)\s*", "", command, flags=re.IGNORECASE).strip()
        folder_text = re.sub(r"^folder\s+", "", folder_text, flags=re.IGNORECASE).strip()
        target_folder = self._resolve_user_path(folder_text or ".")

        if not target_folder.exists() or not target_folder.is_dir():
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary="The folder to organize does not exist.",
                warnings=[f"Missing folder: {target_folder}"],
                safe_to_apply=False,
            )

        steps: list[ActionStep] = []

        for file_path in sorted(target_folder.iterdir(), key=lambda item: item.name.lower()):
            if not file_path.is_file():
                continue
            if file_path.name.startswith("."):
                continue

            category = self._category_for_file(file_path)
            destination_folder = target_folder / category
            destination = self._unique_destination(destination_folder / file_path.name)

            if destination.resolve() == file_path.resolve():
                continue

            steps.append(
                ActionStep(
                    operation="move",
                    source=str(file_path.relative_to(self.root)),
                    destination=str(destination.relative_to(self.root)),
                    reason=f"Organize by file type into {category}.",
                    will_change_files=True,
                )
            )

        warnings = []
        if not steps:
            warnings.append("No loose files were found to organize in that folder.")

        return ActionPlan(
            command=command,
            root=str(self.root),
            summary=f"Prepared organization plan with {len(steps)} move step(s).",
            steps=steps,
            warnings=warnings,
        )

    def _plan_copy(self, command: str) -> ActionPlan:
        source_text, destination_text, warnings = self._parse_source_destination(command, ("copy", "duplicate"))
        return self._single_file_plan(
            command,
            "copy",
            source_text,
            destination_text,
            warnings,
            "Copy file to the requested destination.",
        )

    def _plan_move(self, command: str) -> ActionPlan:
        source_text, destination_text, warnings = self._parse_source_destination(command, ("move",))
        return self._single_file_plan(
            command,
            "move",
            source_text,
            destination_text,
            warnings,
            "Move file to the requested destination.",
        )

    def _plan_rename(self, command: str) -> ActionPlan:
        source_text, destination_text, warnings = self._parse_source_destination(command, ("rename",))
        source_path = self._resolve_user_path(source_text) if source_text else None

        if source_path and destination_text and "/" not in destination_text and "\\" not in destination_text:
            destination_text = str(source_path.parent.relative_to(self.root) / destination_text)

        return self._single_file_plan(
            command,
            "rename",
            source_text,
            destination_text,
            warnings,
            "Rename file inside the same folder unless a path is provided.",
        )

    def _plan_safe_delete(self, command: str) -> ActionPlan:
        source_text = self._strip_first_word(command).strip()

        if not source_text:
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary="Delete target is missing.",
                warnings=["Example: delete old_report.pdf"],
                safe_to_apply=False,
            )

        source_path = self._resolve_user_path(source_text)

        if not source_path.exists():
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary="Delete target does not exist.",
                warnings=[f"Missing file or folder: {source_text}"],
                safe_to_apply=False,
            )

        backup_destination = self._safe_delete_destination(source_path)

        return ActionPlan(
            command=command,
            root=str(self.root),
            summary="Prepared safe delete plan. The file/folder will be moved to a backup folder, not permanently deleted.",
            steps=[
                ActionStep(
                    operation="safe_delete",
                    source=str(source_path.relative_to(self.root)),
                    destination=str(backup_destination.relative_to(self.root)),
                    reason="Protect user data by moving to backup instead of permanent deletion.",
                    will_change_files=True,
                )
            ],
        )

    def _plan_create_folder(self, command: str) -> ActionPlan:
        folder_text = re.sub(r"^(create folder|make folder|mkdir)\s*", "", command, flags=re.IGNORECASE).strip()

        if not folder_text:
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary="Folder name is missing.",
                warnings=["Example: create folder project_notes"],
                safe_to_apply=False,
            )

        folder_path = self._resolve_user_path(folder_text)

        if folder_path.exists():
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary="Folder already exists.",
                warnings=[f"Existing folder: {folder_text}"],
                safe_to_apply=False,
            )

        return ActionPlan(
            command=command,
            root=str(self.root),
            summary="Prepared folder creation plan.",
            steps=[
                ActionStep(
                    operation="mkdir",
                    source="",
                    destination=str(folder_path.relative_to(self.root)),
                    reason="Create the requested folder.",
                    will_change_files=True,
                )
            ],
        )

    def _single_file_plan(
        self,
        command: str,
        operation: str,
        source_text: str,
        destination_text: str,
        warnings: list[str],
        reason: str,
    ) -> ActionPlan:
        if warnings:
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary=f"Could not prepare {operation} plan.",
                warnings=warnings,
                safe_to_apply=False,
            )

        source_path = self._resolve_user_path(source_text)
        destination_path = self._resolve_user_path(destination_text)

        plan_warnings: list[str] = []

        if not source_path.exists():
            plan_warnings.append(f"Source does not exist: {source_text}")

        if source_path.is_dir() and operation in {"copy"}:
            plan_warnings.append(
                "Copy currently supports files. Folder copy is intentionally disabled in Super Phase 3 for safety."
            )

        if destination_path.exists():
            plan_warnings.append(
                f"Destination already exists, so this plan will not overwrite it: {destination_text}"
            )

        if plan_warnings:
            return ActionPlan(
                command=command,
                root=str(self.root),
                summary=f"Could not prepare {operation} plan safely.",
                warnings=plan_warnings,
                safe_to_apply=False,
            )

        return ActionPlan(
            command=command,
            root=str(self.root),
            summary=f"Prepared {operation} plan.",
            steps=[
                ActionStep(
                    operation=operation,
                    source=str(source_path.relative_to(self.root)),
                    destination=str(destination_path.relative_to(self.root)),
                    reason=reason,
                    will_change_files=True,
                )
            ],
        )

    def _apply_step(self, step: ActionStep) -> None:
        source = self._resolve_user_path(step.source) if step.source else None
        destination = self._resolve_user_path(step.destination) if step.destination else None

        if step.operation == "mkdir":
            if destination is None:
                raise ValueError("mkdir destination is missing")
            destination.mkdir(parents=True, exist_ok=False)
            return

        if source is None or destination is None:
            raise ValueError("source and destination are required")

        if step.operation == "copy":
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            return

        if step.operation in {"move", "rename", "safe_delete"}:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(destination))
            return

        raise ValueError(f"Unsupported operation: {step.operation}")

    def _search_files(self, query: str, max_results: int = 50) -> list[Path]:
        query_lower = query.lower()
        extension_query = query_lower if query_lower.startswith(".") else f".{query_lower}"
        results: list[Path] = []

        for path in self.root.rglob("*"):
            if len(results) >= max_results:
                break

            if self._should_ignore(path):
                continue

            if not path.is_file():
                continue

            name_lower = path.name.lower()

            if query_lower in name_lower or path.suffix.lower() == extension_query:
                results.append(path)

        return results

    def _category_for_file(self, file_path: Path) -> str:
        suffix = file_path.suffix.lower()

        for folder_name, suffixes in FILE_TYPE_FOLDERS.items():
            if suffix in suffixes:
                return folder_name

        return "Other_Files"

    def _resolve_user_path(self, user_path: str | Path) -> Path:
        raw = Path(str(user_path).strip().strip('"').strip("'"))
        candidate = raw.expanduser() if raw.is_absolute() else self.root / raw
        resolved = candidate.resolve()

        if not self._is_under_root(resolved):
            raise ValueError(f"Path escapes the selected root: {user_path}")

        return resolved

    def _is_under_root(self, path: Path) -> bool:
        return path == self.root or self.root in path.parents

    def _should_ignore(self, path: Path) -> bool:
        parts = set(path.relative_to(self.root).parts)
        return bool(parts.intersection(IGNORED_DIRECTORY_NAMES))

    def _safe_delete_destination(self, source_path: Path) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        relative = source_path.relative_to(self.root)
        return self.root / ".inside_buddy_backups" / "super_phase_3_safe_delete" / timestamp / relative

    def _unique_destination(self, destination: Path) -> Path:
        if not destination.exists():
            return destination

        stem = destination.stem
        suffix = destination.suffix
        parent = destination.parent
        counter = 2

        while True:
            candidate = parent / f"{stem}_{counter}{suffix}"
            if not candidate.exists():
                return candidate
            counter += 1

    def _parse_source_destination(self, command: str, verbs: Iterable[str]) -> tuple[str, str, list[str]]:
        tokens = shlex.split(command)

        if not tokens:
            return "", "", ["Command is empty."]

        if tokens[0].lower() not in set(verbs):
            return "", "", [f"Command must start with one of: {', '.join(verbs)}"]

        lowered_tokens = [token.lower() for token in tokens]

        if "to" not in lowered_tokens:
            return "", "", [
                "Use the word 'to' between source and destination. Example: copy a.txt to backup/a.txt"
            ]

        to_index = lowered_tokens.index("to")
        source_parts = tokens[1:to_index]
        destination_parts = tokens[to_index + 1:]

        if not source_parts or not destination_parts:
            return "", "", ["Both source and destination are required."]

        source = " ".join(source_parts).strip()
        destination = " ".join(destination_parts).strip()

        return source, destination, []

    def _strip_first_word(self, command: str) -> str:
        parts = command.split(maxsplit=1)
        return parts[1] if len(parts) > 1 else ""

    def _starts_with_any(self, lowered: str, words: Iterable[str]) -> bool:
        return any(lowered == word or lowered.startswith(f"{word} ") for word in words)
