"""Safe image duplicate cleanup utilities for Inside Buddy.

This module never permanently deletes images.

Instead, duplicate candidates are moved into a timestamped backup folder.
A JSON manifest is created so moved files can be restored later.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import shutil
from typing import Literal

from app.image_manager import (
    ImageDuplicateReport,
    ImageInfo,
    create_image_duplicate_report,
)


CleanupGroupType = Literal["exact", "near"]


@dataclass(frozen=True)
class ImageCleanupItem:
    """One image that can be moved safely into backup."""

    source_path: Path
    backup_path: Path
    group_type: CleanupGroupType
    recommended_keep_path: Path
    reason: str
    quality_score: float

    def to_dict(self) -> dict[str, object]:
        return {
            "source_path": str(self.source_path),
            "backup_path": str(self.backup_path),
            "group_type": self.group_type,
            "recommended_keep_path": str(self.recommended_keep_path),
            "reason": self.reason,
            "quality_score": self.quality_score,
        }


@dataclass(frozen=True)
class ImageCleanupPlan:
    """A safe cleanup plan before any file is moved."""

    source_folder: Path
    backup_folder: Path
    items: list[ImageCleanupItem]
    include_near_duplicates: bool

    @property
    def candidate_count(self) -> int:
        return len(self.items)

    def to_dict(self) -> dict[str, object]:
        return {
            "source_folder": str(self.source_folder),
            "backup_folder": str(self.backup_folder),
            "candidate_count": self.candidate_count,
            "include_near_duplicates": self.include_near_duplicates,
            "items": [item.to_dict() for item in self.items],
        }


@dataclass(frozen=True)
class ImageCleanupExecution:
    """Result after a cleanup plan is applied."""

    backup_folder: Path
    manifest_path: Path
    moved_items: list[ImageCleanupItem]

    @property
    def moved_count(self) -> int:
        return len(self.moved_items)


@dataclass(frozen=True)
class ImageRestoreResult:
    """Result after restoring files from a cleanup manifest."""

    manifest_path: Path
    restored_paths: list[Path]

    @property
    def restored_count(self) -> int:
        return len(self.restored_paths)


def _timestamp() -> str:
    """Return a filesystem-safe timestamp."""

    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _relative_backup_path(
    source_path: Path,
    source_folder: Path,
    backup_folder: Path,
) -> Path:
    """Create a backup path while preserving the original folder structure."""

    try:
        relative_path = source_path.relative_to(source_folder)
    except ValueError:
        relative_path = Path(source_path.name)

    return backup_folder / relative_path


def _make_unique_path(path: Path, planned_paths: set[Path]) -> Path:
    """Avoid backup filename collisions."""

    candidate = path
    counter = 1

    while candidate.exists() or candidate in planned_paths:
        candidate = path.with_name(f"{path.stem}_{counter}{path.suffix}")
        counter += 1

    planned_paths.add(candidate)
    return candidate


def _items_from_recommendations(
    report: ImageDuplicateReport,
    backup_folder: Path,
    group_type: CleanupGroupType,
    planned_backup_paths: set[Path],
) -> list[ImageCleanupItem]:
    """Convert duplicate recommendations into cleanup items."""

    if group_type == "exact":
        recommendations = report.exact_recommendations
    else:
        recommendations = report.near_recommendations

    cleanup_items: list[ImageCleanupItem] = []
    seen_source_paths: set[Path] = set()

    for recommendation in recommendations:
        for image in recommendation.remove_candidates:
            if image.path in seen_source_paths:
                continue

            backup_path = _relative_backup_path(
                source_path=image.path,
                source_folder=report.folder,
                backup_folder=backup_folder,
            )

            unique_backup_path = _make_unique_path(
                path=backup_path,
                planned_paths=planned_backup_paths,
            )

            cleanup_items.append(
                ImageCleanupItem(
                    source_path=image.path,
                    backup_path=unique_backup_path,
                    group_type=group_type,
                    recommended_keep_path=recommendation.keep.path,
                    reason=recommendation.reason,
                    quality_score=image.quality_score,
                )
            )

            seen_source_paths.add(image.path)

    return cleanup_items


def build_cleanup_plan(
    report: ImageDuplicateReport,
    include_near_duplicates: bool = False,
    backup_root: str | Path = ".inside_buddy_backups/image_duplicates",
    timestamp: str | None = None,
) -> ImageCleanupPlan:
    """Build a safe cleanup plan from an image duplicate report.

    Exact duplicates are included by default.
    Near duplicates are included only when explicitly requested.
    """

    backup_root_path = Path(backup_root).expanduser().resolve()
    backup_folder = backup_root_path / (timestamp or _timestamp())

    planned_backup_paths: set[Path] = set()

    items = _items_from_recommendations(
        report=report,
        backup_folder=backup_folder,
        group_type="exact",
        planned_backup_paths=planned_backup_paths,
    )

    if include_near_duplicates:
        existing_sources = {item.source_path for item in items}

        near_items = _items_from_recommendations(
            report=report,
            backup_folder=backup_folder,
            group_type="near",
            planned_backup_paths=planned_backup_paths,
        )

        items.extend(
            item
            for item in near_items
            if item.source_path not in existing_sources
        )

    return ImageCleanupPlan(
        source_folder=report.folder,
        backup_folder=backup_folder,
        items=items,
        include_near_duplicates=include_near_duplicates,
    )


def create_cleanup_plan_from_folder(
    folder: str | Path,
    recursive: bool = True,
    max_distance: int = 5,
    include_near_duplicates: bool = False,
    backup_root: str | Path = ".inside_buddy_backups/image_duplicates",
) -> ImageCleanupPlan:
    """Scan a folder and create a safe cleanup plan."""

    report = create_image_duplicate_report(
        folder=folder,
        recursive=recursive,
        max_distance=max_distance,
    )

    return build_cleanup_plan(
        report=report,
        include_near_duplicates=include_near_duplicates,
        backup_root=backup_root,
    )


def format_cleanup_plan_markdown(plan: ImageCleanupPlan) -> str:
    """Format a cleanup plan as readable Markdown."""

    lines = [
        "# Inside Buddy Image Cleanup Plan",
        "",
        f"Source folder: `{plan.source_folder}`",
        f"Backup folder: `{plan.backup_folder}`",
        f"Cleanup candidates: **{plan.candidate_count}**",
        f"Includes near duplicates: **{plan.include_near_duplicates}**",
        "",
        "> Safety note: this plan moves files to backup. It does not permanently delete images.",
        "",
    ]

    if not plan.items:
        lines.append("No cleanup candidates found.")
        return "\n".join(lines).rstrip() + "\n"

    lines.extend(["## Candidates", ""])

    for index, item in enumerate(plan.items, start=1):
        lines.extend(
            [
                f"### Candidate {index}",
                "",
                f"Type: **{item.group_type} duplicate**",
                f"Move from: `{item.source_path}`",
                f"Move to backup: `{item.backup_path}`",
                f"Recommended keep: `{item.recommended_keep_path}`",
                f"Candidate quality score: `{item.quality_score}`",
                f"Reason: {item.reason}",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def save_cleanup_plan_markdown(
    plan: ImageCleanupPlan,
    output_path: str | Path = "reports/image_cleanup_plan.md",
) -> Path:
    """Save a cleanup plan as Markdown."""

    final_output_path = Path(output_path).expanduser().resolve()
    final_output_path.parent.mkdir(parents=True, exist_ok=True)
    final_output_path.write_text(
        format_cleanup_plan_markdown(plan),
        encoding="utf-8",
    )

    return final_output_path


def _manifest_data(
    plan: ImageCleanupPlan,
    moved_items: list[ImageCleanupItem],
) -> dict[str, object]:
    """Create manifest data for restore support."""

    return {
        "version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "source_folder": str(plan.source_folder),
        "backup_folder": str(plan.backup_folder),
        "moved_count": len(moved_items),
        "items": [item.to_dict() for item in moved_items],
    }


def execute_cleanup_plan(
    plan: ImageCleanupPlan,
    confirm: bool = False,
) -> ImageCleanupExecution:
    """Move cleanup candidates into backup after explicit confirmation."""

    if not confirm:
        raise PermissionError(
            "Cleanup requires confirm=True. "
            "Inside Buddy will not move image files without explicit confirmation."
        )

    plan.backup_folder.mkdir(parents=True, exist_ok=True)

    moved_items: list[ImageCleanupItem] = []

    for item in plan.items:
        if not item.source_path.exists():
            raise FileNotFoundError(f"Source image not found: {item.source_path}")

        if item.backup_path.exists():
            raise FileExistsError(f"Backup path already exists: {item.backup_path}")

        item.backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(item.source_path), str(item.backup_path))
        moved_items.append(item)

    manifest_path = plan.backup_folder / "manifest.json"
    manifest_path.write_text(
        json.dumps(_manifest_data(plan, moved_items), indent=2),
        encoding="utf-8",
    )

    return ImageCleanupExecution(
        backup_folder=plan.backup_folder,
        manifest_path=manifest_path,
        moved_items=moved_items,
    )


def restore_from_manifest(
    manifest_path: str | Path,
    confirm: bool = False,
) -> ImageRestoreResult:
    """Restore moved image files from a cleanup manifest."""

    if not confirm:
        raise PermissionError(
            "Restore requires confirm=True. "
            "Inside Buddy will not restore files without explicit confirmation."
        )

    final_manifest_path = Path(manifest_path).expanduser().resolve()

    manifest = json.loads(final_manifest_path.read_text(encoding="utf-8"))
    restored_paths: list[Path] = []

    for item in manifest.get("items", []):
        backup_path = Path(str(item["backup_path"]))
        source_path = Path(str(item["source_path"]))

        if not backup_path.exists():
            raise FileNotFoundError(f"Backup image not found: {backup_path}")

        if source_path.exists():
            raise FileExistsError(
                f"Cannot restore because original path already exists: {source_path}"
            )

        source_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(backup_path), str(source_path))
        restored_paths.append(source_path)

    return ImageRestoreResult(
        manifest_path=final_manifest_path,
        restored_paths=restored_paths,
    )