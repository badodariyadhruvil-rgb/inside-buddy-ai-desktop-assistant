"""Image management utilities for Inside Buddy.

This module is intentionally safe: it scans, compares, and reports images.
It does not delete or modify user files.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
from typing import Iterable

from PIL import Image


def _get_flat_pixels(image: Image.Image) -> list[int]:
    """Return image pixels without depending on a single Pillow version."""

    get_flattened_data = getattr(image, "get_flattened_data", None)

    if callable(get_flattened_data):
        return list(get_flattened_data())

    return list(image.getdata())


SUPPORTED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".gif",
    ".tiff",
    ".tif",
}


@dataclass(frozen=True)
class ImageInfo:
    """Metadata and comparison data for one image file."""

    path: Path
    sha256: str
    dhash: str
    width: int
    height: int
    file_size_bytes: int
    sharpness: float
    quality_score: float

    @property
    def resolution_pixels(self) -> int:
        return self.width * self.height

    def to_dict(self) -> dict[str, object]:
        return {
            "path": str(self.path),
            "sha256": self.sha256,
            "dhash": self.dhash,
            "width": self.width,
            "height": self.height,
            "file_size_bytes": self.file_size_bytes,
            "sharpness": self.sharpness,
            "quality_score": self.quality_score,
        }


@dataclass(frozen=True)
class ImageScanResult:
    """Result of scanning a folder for images."""

    images: list[ImageInfo]
    errors: dict[str, str]


@dataclass(frozen=True)
class DuplicateRecommendation:
    """Recommendation for one duplicate or near-duplicate group."""

    keep: ImageInfo
    remove_candidates: list[ImageInfo]
    reason: str

    def to_dict(self) -> dict[str, object]:
        return {
            "keep": self.keep.to_dict(),
            "remove_candidates": [image.to_dict() for image in self.remove_candidates],
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ImageDuplicateReport:
    """Full duplicate scan report."""

    folder: Path
    scanned_count: int
    exact_duplicate_groups: list[list[ImageInfo]]
    near_duplicate_groups: list[list[ImageInfo]]
    exact_recommendations: list[DuplicateRecommendation]
    near_recommendations: list[DuplicateRecommendation]
    errors: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {
            "folder": str(self.folder),
            "scanned_count": self.scanned_count,
            "exact_duplicate_groups": [
                [image.to_dict() for image in group]
                for group in self.exact_duplicate_groups
            ],
            "near_duplicate_groups": [
                [image.to_dict() for image in group]
                for group in self.near_duplicate_groups
            ],
            "exact_recommendations": [
                recommendation.to_dict()
                for recommendation in self.exact_recommendations
            ],
            "near_recommendations": [
                recommendation.to_dict()
                for recommendation in self.near_recommendations
            ],
            "errors": self.errors,
        }


def iter_image_files(folder: str | Path, recursive: bool = True) -> list[Path]:
    """Return supported image files from a folder."""

    folder_path = Path(folder).expanduser().resolve()

    if not folder_path.exists():
        raise FileNotFoundError(f"Folder does not exist: {folder_path}")

    if not folder_path.is_dir():
        raise NotADirectoryError(f"Expected a folder, got file: {folder_path}")

    pattern = "**/*" if recursive else "*"

    return sorted(
        path
        for path in folder_path.glob(pattern)
        if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
    )


def calculate_sha256(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Calculate a SHA-256 hash for exact duplicate detection."""

    image_path = Path(path)
    digest = hashlib.sha256()

    with image_path.open("rb") as file:
        for chunk in iter(lambda: file.read(chunk_size), b""):
            digest.update(chunk)

    return digest.hexdigest()


def calculate_dhash(path: str | Path, hash_size: int = 8) -> str:
    """Calculate a difference hash for near-duplicate detection."""

    if hash_size <= 0:
        raise ValueError("hash_size must be positive")

    image_path = Path(path)

    with Image.open(image_path) as image:
        grayscale_image = image.convert("L")
        resized_image = grayscale_image.resize(
            (hash_size + 1, hash_size),
            Image.Resampling.LANCZOS,
        )
        pixels = _get_flat_pixels(resized_image)

    value = 0
    row_width = hash_size + 1

    for row in range(hash_size):
        for column in range(hash_size):
            left_pixel = pixels[row * row_width + column]
            right_pixel = pixels[row * row_width + column + 1]
            value = (value << 1) | int(left_pixel > right_pixel)

    hex_length = (hash_size * hash_size) // 4
    return f"{value:0{hex_length}x}"


def hamming_distance_hex(first_hash: str, second_hash: str) -> int:
    """Return the bit difference between two same-length hexadecimal hashes."""

    if len(first_hash) != len(second_hash):
        raise ValueError("Both hashes must have the same length")

    return (int(first_hash, 16) ^ int(second_hash, 16)).bit_count()


def estimate_sharpness(path: str | Path, max_size: int = 256) -> float:
    """Estimate sharpness using simple grayscale edge differences."""

    image_path = Path(path)

    with Image.open(image_path) as image:
        grayscale_image = image.convert("L")
        grayscale_image.thumbnail((max_size, max_size))
        width, height = grayscale_image.size
        pixels = _get_flat_pixels(grayscale_image)

    if width < 3 or height < 3:
        return 0.0

    total_difference = 0
    comparisons = 0

    for y_position in range(1, height - 1):
        for x_position in range(1, width - 1):
            center_index = y_position * width + x_position

            horizontal_difference = abs(
                pixels[center_index + 1] - pixels[center_index - 1]
            )
            vertical_difference = abs(
                pixels[center_index + width] - pixels[center_index - width]
            )

            total_difference += horizontal_difference + vertical_difference
            comparisons += 1

    return round(total_difference / comparisons, 3)


def calculate_quality_score(
    width: int,
    height: int,
    file_size_bytes: int,
    sharpness: float,
) -> float:
    """Calculate a practical score for choosing the best image to keep."""

    megapixels = (width * height) / 1_000_000
    file_size_mb = file_size_bytes / (1024 * 1024)

    score = (megapixels * 60) + (sharpness * 0.35) + (min(file_size_mb, 20) * 2)
    return round(score, 3)


def analyze_image(path: str | Path) -> ImageInfo:
    """Read one image and return metadata used by the image manager."""

    image_path = Path(path).expanduser().resolve()

    with Image.open(image_path) as image:
        width, height = image.size

    file_size_bytes = image_path.stat().st_size
    sharpness = estimate_sharpness(image_path)

    return ImageInfo(
        path=image_path,
        sha256=calculate_sha256(image_path),
        dhash=calculate_dhash(image_path),
        width=width,
        height=height,
        file_size_bytes=file_size_bytes,
        sharpness=sharpness,
        quality_score=calculate_quality_score(
            width=width,
            height=height,
            file_size_bytes=file_size_bytes,
            sharpness=sharpness,
        ),
    )


def scan_images(folder: str | Path, recursive: bool = True) -> ImageScanResult:
    """Analyze all supported images in a folder."""

    images: list[ImageInfo] = []
    errors: dict[str, str] = {}

    for image_path in iter_image_files(folder, recursive=recursive):
        try:
            images.append(analyze_image(image_path))
        except (OSError, ValueError) as error:
            errors[str(image_path)] = str(error)

    return ImageScanResult(images=images, errors=errors)


def find_exact_duplicate_groups(images: Iterable[ImageInfo]) -> list[list[ImageInfo]]:
    """Group images that have identical SHA-256 hashes."""

    groups_by_hash: dict[str, list[ImageInfo]] = {}

    for image in images:
        groups_by_hash.setdefault(image.sha256, []).append(image)

    return [group for group in groups_by_hash.values() if len(group) > 1]


class _DisjointSet:
    """Small union-find helper used for grouping near duplicates."""

    def __init__(self, size: int) -> None:
        self.parent = list(range(size))

    def find(self, item: int) -> int:
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])

        return self.parent[item]

    def union(self, first: int, second: int) -> None:
        first_root = self.find(first)
        second_root = self.find(second)

        if first_root != second_root:
            self.parent[second_root] = first_root


def find_near_duplicate_groups(
    images: Iterable[ImageInfo],
    max_distance: int = 5,
    ignore_exact_duplicates: bool = True,
) -> list[list[ImageInfo]]:
    """Group visually similar images using dHash distance."""

    image_list = list(images)

    if max_distance < 0:
        raise ValueError("max_distance must be zero or positive")

    disjoint_set = _DisjointSet(len(image_list))

    for first_index in range(len(image_list)):
        for second_index in range(first_index + 1, len(image_list)):
            first_image = image_list[first_index]
            second_image = image_list[second_index]

            if ignore_exact_duplicates and first_image.sha256 == second_image.sha256:
                continue

            distance = hamming_distance_hex(first_image.dhash, second_image.dhash)

            if distance <= max_distance:
                disjoint_set.union(first_index, second_index)

    grouped_indices: dict[int, list[int]] = {}

    for index in range(len(image_list)):
        root = disjoint_set.find(index)
        grouped_indices.setdefault(root, []).append(index)

    return [
        [image_list[index] for index in indices]
        for indices in grouped_indices.values()
        if len(indices) > 1
    ]


def _filename_penalty(path: Path) -> int:
    """Return a small penalty for filenames that look like copies or exports."""

    name = path.stem.lower()

    penalty_keywords = [
        "copy",
        "duplicate",
        "backup",
        "edited",
        "edit",
        "final",
        "new",
        "old",
        "whatsapp",
        "screenshot",
        "compressed",
        "resized",
    ]

    return sum(1 for keyword in penalty_keywords if keyword in name)


def recommend_best_image(group: list[ImageInfo]) -> DuplicateRecommendation:
    """Recommend the best image in a duplicate group.

    The main priority is image quality.
    If multiple images have equal quality, Inside Buddy prefers filenames that
    look more original and less like copies or compressed exports.
    """

    if len(group) < 2:
        raise ValueError("A duplicate group must contain at least two images")

    keep = max(
        group,
        key=lambda image: (
            image.quality_score,
            image.resolution_pixels,
            image.file_size_bytes,
            -_filename_penalty(image.path),
            -len(image.path.stem),
            str(image.path),
        ),
    )

    remove_candidates = [image for image in group if image.path != keep.path]

    reason = (
        "Selected because it has the best quality score and, when quality is tied, "
        "the filename looks more like an original image."
    )

    return DuplicateRecommendation(
        keep=keep,
        remove_candidates=remove_candidates,
        reason=reason,
    )

def create_image_duplicate_report(
    folder: str | Path,
    recursive: bool = True,
    max_distance: int = 5,
) -> ImageDuplicateReport:
    """Create a full duplicate and near-duplicate image report."""

    folder_path = Path(folder).expanduser().resolve()
    scan_result = scan_images(folder_path, recursive=recursive)

    exact_groups = find_exact_duplicate_groups(scan_result.images)

    near_groups = find_near_duplicate_groups(
        scan_result.images,
        max_distance=max_distance,
        ignore_exact_duplicates=True,
    )

    return ImageDuplicateReport(
        folder=folder_path,
        scanned_count=len(scan_result.images),
        exact_duplicate_groups=exact_groups,
        near_duplicate_groups=near_groups,
        exact_recommendations=[
            recommend_best_image(group)
            for group in exact_groups
        ],
        near_recommendations=[
            recommend_best_image(group)
            for group in near_groups
        ],
        errors=scan_result.errors,
    )


def _format_image_line(image: ImageInfo) -> str:
    return (
        f"- `{image.path}` | {image.width}x{image.height} | "
        f"score={image.quality_score} | sharpness={image.sharpness}"
    )


def format_report_markdown(report: ImageDuplicateReport) -> str:
    """Convert an image duplicate report into readable Markdown."""

    lines = [
        "# Inside Buddy Image Duplicate Report",
        "",
        f"Folder scanned: `{report.folder}`",
        f"Images scanned: **{report.scanned_count}**",
        f"Exact duplicate groups: **{len(report.exact_duplicate_groups)}**",
        f"Near duplicate groups: **{len(report.near_duplicate_groups)}**",
        f"Unreadable image errors: **{len(report.errors)}**",
        "",
    ]

    if report.exact_recommendations:
        lines.extend(["## Exact Duplicates", ""])

        for group_number, recommendation in enumerate(
            report.exact_recommendations,
            start=1,
        ):
            lines.extend(
                [
                    f"### Exact Group {group_number}",
                    "",
                    f"Recommended keep: `{recommendation.keep.path}`",
                    f"Reason: {recommendation.reason}",
                    "",
                    "Remove candidates:",
                ]
            )

            lines.extend(
                _format_image_line(image)
                for image in recommendation.remove_candidates
            )

            lines.append("")

    if report.near_recommendations:
        lines.extend(["## Near Duplicates", ""])

        for group_number, recommendation in enumerate(
            report.near_recommendations,
            start=1,
        ):
            lines.extend(
                [
                    f"### Near Group {group_number}",
                    "",
                    f"Recommended keep: `{recommendation.keep.path}`",
                    f"Reason: {recommendation.reason}",
                    "",
                    "Remove candidates:",
                ]
            )

            lines.extend(
                _format_image_line(image)
                for image in recommendation.remove_candidates
            )

            lines.append("")

    if report.errors:
        lines.extend(["## Errors", ""])

        for image_path, error in report.errors.items():
            lines.append(f"- `{image_path}`: {error}")

        lines.append("")

    if not report.exact_recommendations and not report.near_recommendations:
        lines.append("No duplicate or near-duplicate image groups were found.")

    return "\n".join(lines).rstrip() + "\n"


def save_report_markdown(
    report: ImageDuplicateReport,
    output_path: str | Path,
) -> Path:
    """Save a Markdown duplicate report to disk."""

    final_output_path = Path(output_path).expanduser().resolve()
    final_output_path.parent.mkdir(parents=True, exist_ok=True)
    final_output_path.write_text(format_report_markdown(report), encoding="utf-8")

    return final_output_path