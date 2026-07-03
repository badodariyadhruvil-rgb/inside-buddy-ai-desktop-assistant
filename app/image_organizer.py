"""Safe image organization utilities for Inside Buddy.

This module creates plans before moving images.
It never permanently deletes files.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import shutil
from typing import Literal

from PIL import ExifTags, Image

from app.image_manager import SUPPORTED_IMAGE_EXTENSIONS, iter_image_files


OrganizationStrategy = Literal["date", "extension", "date_extension"]


@dataclass(frozen=True)
class ImageOrganizationItem:
    """One planned image move."""

    source_path: Path
    target_path: Path
    category: str
    reason: str

    def to_dict(self) -> dict[str, str]:
        return {
            "source_path": str(self.source_path),
            "target_path": str(self.target_path),
            "category": self.category,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ImageOrganizationPlan:
    """A safe plan for organizing images."""

    source_folder: Path
    destination_root: Path
    strategy: OrganizationStrategy
    recursive: bool
    items: list[ImageOrganizationItem]

    @property
    def move_count(self) -> int:
        return len(self.items)

    def to_dict(self) -> dict[str, object]:
        return {
            "source_folder": str(self.source_folder),
            "destination_root": str(self.destination_root),
            "strategy": self.strategy,
            "recursive": self.recursive,
            "move_count": self.move_count,
            "items": [item.to_dict() for item in self.items],
        }


@dataclass(frozen=True)
class ImageOrganizationExecution:
    """Result after applying an organization plan."""

    destination_root: Path
    manifest_path: Path
    moved_items: list[ImageOrganizationItem]

    @property
    def moved_count(self) -> int:
        return len(self.moved_items)


@dataclass(frozen=True)
class ImageOrganizationRestoreResult:
    """Result after restoring organized images."""

    manifest_path: Path
    restored_paths: list[Path]

    @property
    def restored_count(self) -> int:
        return len(self.restored_paths)


def _timestamp() -> str:
    """Return a filesystem-safe timestamp."""

    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _is_relative_to(path: Path, parent: Path) -> bool:
    """Return True if path is inside parent."""

    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _read_exif_datetime(path: Path) -> datetime | None:
    """Read EXIF capture datetime if available."""

    try:
        with Image.open(path) as image:
            exif_data = image.getexif()

            if not exif_data:
                return None

            tag_lookup = {
                ExifTags.TAGS.get(tag_id, tag_id): value
                for tag_id, value in exif_data.items()
            }

            raw_datetime = (
                tag_lookup.get("DateTimeOriginal")
                or tag_lookup.get("DateTimeDigitized")
                or tag_lookup.get("DateTime")
            )

            if not raw_datetime:
                return None

            return datetime.strptime(str(raw_datetime), "%Y:%m:%d %H:%M:%S")

    except Exception:
        return None


def get_image_datetime(path: str | Path) -> datetime:
    """Return image date from EXIF, falling back to file modified time."""

    image_path = Path(path).expanduser().resolve()
    exif_datetime = _read_exif_datetime(image_path)

    if exif_datetime is not None:
        return exif_datetime

    return datetime.fromtimestamp(image_path.stat().st_mtime)


def _category_for_image(path: Path, strategy: OrganizationStrategy) -> tuple[Path, str]:
    """Return target subfolder and readable category for an image."""

    image_datetime = get_image_datetime(path)
    extension = path.suffix.lower().replace(".", "")

    year = f"{image_datetime.year:04d}"
    month = f"{image_datetime.month:02d}"

    if strategy == "date":
        return Path(year) / month, f"{year}/{month}"

    if strategy == "extension":
        return Path(extension), extension

    if strategy == "date_extension":
        return Path(year) / month / extension, f"{year}/{month}/{extension}"

    raise ValueError(f"Unsupported organization strategy: {strategy}")


def _make_unique_path(path: Path, planned_paths: set[Path]) -> Path:
    """Avoid overwriting files when organizing images."""

    candidate = path
    counter = 1

    while candidate.exists() or candidate in planned_paths:
        candidate = path.with_name(f"{path.stem}_{counter}{path.suffix}")
        counter += 1

    planned_paths.add(candidate)
    return candidate


def build_image_organization_plan(
    source_folder: str | Path,
    destination_root: str | Path | None = None,
    recursive: bool = True,
    strategy: OrganizationStrategy = "date",
) -> ImageOrganizationPlan:
    """Build a safe organization plan for images."""

    source_folder_path = Path(source_folder).expanduser().resolve()

    if destination_root is None:
        destination_root_path = source_folder_path / "organized_images"
    else:
        destination_root_path = Path(destination_root).expanduser().resolve()

    if not source_folder_path.exists():
        raise FileNotFoundError(f"Source folder does not exist: {source_folder_path}")

    if not source_folder_path.is_dir():
        raise NotADirectoryError(f"Expected folder, got file: {source_folder_path}")

    planned_paths: set[Path] = set()
    items: list[ImageOrganizationItem] = []

    for image_path in iter_image_files(source_folder_path, recursive=recursive):
        resolved_image_path = image_path.resolve()

        if _is_relative_to(resolved_image_path, destination_root_path):
            continue

        subfolder, category = _category_for_image(resolved_image_path, strategy)
        target_folder = destination_root_path / subfolder
        target_path = _make_unique_path(
            target_folder / resolved_image_path.name,
            planned_paths=planned_paths,
        )

        if resolved_image_path == target_path:
            continue

        items.append(
            ImageOrganizationItem(
                source_path=resolved_image_path,
                target_path=target_path,
                category=category,
                reason=(
                    f"Organized using '{strategy}' strategy into category "
                    f"'{category}'."
                ),
            )
        )

    return ImageOrganizationPlan(
        source_folder=source_folder_path,
        destination_root=destination_root_path,
        strategy=strategy,
        recursive=recursive,
        items=items,
    )


def format_image_organization_plan_markdown(
    plan: ImageOrganizationPlan,
) -> str:
    """Format organization plan as Markdown."""

    lines = [
        "# Inside Buddy Image Organization Plan",
        "",
        f"Source folder: `{plan.source_folder}`",
        f"Destination root: `{plan.destination_root}`",
        f"Strategy: **{plan.strategy}**",
        f"Recursive: **{plan.recursive}**",
        f"Images to move: **{plan.move_count}**",
        "",
        "> Safety note: this plan moves files only after confirmation.",
        "",
    ]

    if not plan.items:
        lines.append("No image organization moves are needed.")
        return "\n".join(lines).rstrip() + "\n"

    lines.extend(["## Planned Moves", ""])

    for index, item in enumerate(plan.items, start=1):
        lines.extend(
            [
                f"### Move {index}",
                "",
                f"From: `{item.source_path}`",
                f"To: `{item.target_path}`",
                f"Category: `{item.category}`",
                f"Reason: {item.reason}",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def save_image_organization_plan_markdown(
    plan: ImageOrganizationPlan,
    output_path: str | Path = "reports/image_organization_plan.md",
) -> Path:
    """Save organization plan as Markdown."""

    final_output_path = Path(output_path).expanduser().resolve()
    final_output_path.parent.mkdir(parents=True, exist_ok=True)
    final_output_path.write_text(
        format_image_organization_plan_markdown(plan),
        encoding="utf-8",
    )

    return final_output_path


def _manifest_data(
    plan: ImageOrganizationPlan,
    moved_items: list[ImageOrganizationItem],
) -> dict[str, object]:
    """Create restore manifest data."""

    return {
        "version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "source_folder": str(plan.source_folder),
        "destination_root": str(plan.destination_root),
        "strategy": plan.strategy,
        "moved_count": len(moved_items),
        "items": [item.to_dict() for item in moved_items],
    }


def execute_image_organization_plan(
    plan: ImageOrganizationPlan,
    confirm: bool = False,
    manifest_name: str | None = None,
) -> ImageOrganizationExecution:
    """Apply image organization plan after explicit confirmation."""

    if not confirm:
        raise PermissionError(
            "Image organization requires confirm=True. "
            "Inside Buddy will not move files without explicit confirmation."
        )

    moved_items: list[ImageOrganizationItem] = []

    for item in plan.items:
        if not item.source_path.exists():
            raise FileNotFoundError(f"Source image not found: {item.source_path}")

        if item.target_path.exists():
            raise FileExistsError(f"Target image already exists: {item.target_path}")

        item.target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(item.source_path), str(item.target_path))
        moved_items.append(item)

    plan.destination_root.mkdir(parents=True, exist_ok=True)

    final_manifest_name = manifest_name or f"organization_manifest_{_timestamp()}.json"
    manifest_path = plan.destination_root / final_manifest_name
    manifest_path.write_text(
        json.dumps(_manifest_data(plan, moved_items), indent=2),
        encoding="utf-8",
    )

    return ImageOrganizationExecution(
        destination_root=plan.destination_root,
        manifest_path=manifest_path,
        moved_items=moved_items,
    )


def restore_image_organization_from_manifest(
    manifest_path: str | Path,
    confirm: bool = False,
) -> ImageOrganizationRestoreResult:
    """Restore images moved by an organization manifest."""

    if not confirm:
        raise PermissionError(
            "Restore requires confirm=True. "
            "Inside Buddy will not restore files without explicit confirmation."
        )

    final_manifest_path = Path(manifest_path).expanduser().resolve()
    manifest = json.loads(final_manifest_path.read_text(encoding="utf-8"))

    restored_paths: list[Path] = []

    for item in manifest.get("items", []):
        source_path = Path(str(item["source_path"]))
        target_path = Path(str(item["target_path"]))

        if not target_path.exists():
            raise FileNotFoundError(f"Organized image not found: {target_path}")

        if source_path.exists():
            raise FileExistsError(
                f"Cannot restore because original path already exists: {source_path}"
            )

        source_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(target_path), str(source_path))
        restored_paths.append(source_path)

    return ImageOrganizationRestoreResult(
        manifest_path=final_manifest_path,
        restored_paths=restored_paths,
    )