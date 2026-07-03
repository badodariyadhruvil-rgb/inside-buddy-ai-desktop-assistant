"""Natural language-style image search for Inside Buddy.

This is a practical local search layer.
It searches filenames, folders, extensions, image dimensions, and optional OCR text.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

from app.image_manager import ImageInfo, analyze_image, iter_image_files
from app.image_ocr import extract_text_from_image


@dataclass(frozen=True)
class ImageSearchRecord:
    """Searchable metadata for one image."""

    image: ImageInfo
    ocr_text: str = ""
    ocr_error: str | None = None

    @property
    def searchable_text(self) -> str:
        return " ".join(
            [
                self.image.path.name,
                str(self.image.path.parent),
                self.image.path.suffix.lower().replace(".", ""),
                str(self.image.width),
                str(self.image.height),
                self.ocr_text,
            ]
        ).lower()

    def to_dict(self) -> dict[str, object]:
        data = self.image.to_dict()
        data["ocr_text"] = self.ocr_text
        data["ocr_error"] = self.ocr_error
        return data


@dataclass(frozen=True)
class ImageSearchResult:
    """One image search result."""

    record: ImageSearchRecord
    score: int
    matched_terms: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "score": self.score,
            "matched_terms": self.matched_terms,
            "record": self.record.to_dict(),
        }


def build_image_search_index(
    folder: str | Path,
    recursive: bool = True,
    include_ocr: bool = False,
    language: str = "eng",
) -> list[ImageSearchRecord]:
    """Build a searchable image index from a folder."""

    records: list[ImageSearchRecord] = []

    for image_path in iter_image_files(folder, recursive=recursive):
        image_info = analyze_image(image_path)
        ocr_text = ""
        ocr_error = None

        if include_ocr:
            ocr_result = extract_text_from_image(
                image_path=image_path,
                language=language,
                allow_missing_engine=True,
            )
            ocr_text = ocr_result.text
            ocr_error = ocr_result.error

        records.append(
            ImageSearchRecord(
                image=image_info,
                ocr_text=ocr_text,
                ocr_error=ocr_error,
            )
        )

    return records


def _query_terms(query: str) -> list[str]:
    """Extract useful lowercase search terms from a query."""

    terms = re.findall(r"[a-zA-Z0-9_+-]+", query.lower())

    stop_words = {
        "find",
        "show",
        "image",
        "images",
        "photo",
        "photos",
        "picture",
        "pictures",
        "with",
        "containing",
        "contains",
        "the",
        "a",
        "an",
        "and",
        "or",
        "in",
        "of",
        "to",
    }

    return [term for term in terms if term not in stop_words]


def _extract_min_size(query: str) -> int | None:
    """Read simple size filters like 'larger than 1000'."""

    match = re.search(r"(?:larger|bigger|wider|higher)\s+than\s+(\d+)", query.lower())

    if not match:
        return None

    return int(match.group(1))


def _record_matches_min_size(record: ImageSearchRecord, min_size: int | None) -> bool:
    """Return True if record matches the optional size filter."""

    if min_size is None:
        return True

    return record.image.width >= min_size or record.image.height >= min_size


def search_image_records(
    records: list[ImageSearchRecord],
    query: str,
    top_k: int = 10,
) -> list[ImageSearchResult]:
    """Search image records using a simple natural-language-style query."""

    terms = _query_terms(query)
    min_size = _extract_min_size(query)

    results: list[ImageSearchResult] = []

    for record in records:
        if not _record_matches_min_size(record, min_size):
            continue

        searchable_text = record.searchable_text
        matched_terms: list[str] = []
        score = 0

        for term in terms:
            if term in searchable_text:
                matched_terms.append(term)
                score += 2

            if term == record.image.path.suffix.lower().replace(".", ""):
                score += 3

            if term in record.image.path.stem.lower():
                score += 3

        if min_size is not None:
            matched_terms.append(f"larger_than_{min_size}")
            score += 1

        if score > 0 or not terms:
            results.append(
                ImageSearchResult(
                    record=record,
                    score=score,
                    matched_terms=matched_terms,
                )
            )

    return sorted(
        results,
        key=lambda result: (
            result.score,
            result.record.image.quality_score,
            result.record.image.resolution_pixels,
        ),
        reverse=True,
    )[:top_k]


def search_images(
    folder: str | Path,
    query: str,
    recursive: bool = True,
    include_ocr: bool = False,
    language: str = "eng",
    top_k: int = 10,
) -> list[ImageSearchResult]:
    """Build an index and search images from a folder."""

    records = build_image_search_index(
        folder=folder,
        recursive=recursive,
        include_ocr=include_ocr,
        language=language,
    )

    return search_image_records(
        records=records,
        query=query,
        top_k=top_k,
    )


def format_image_search_results_markdown(
    results: list[ImageSearchResult],
    query: str,
) -> str:
    """Format image search results as Markdown."""

    lines = [
        "# Inside Buddy Image Search Results",
        "",
        f"Query: `{query}`",
        f"Results found: **{len(results)}**",
        "",
    ]

    if not results:
        lines.append("No matching images found.")
        return "\n".join(lines).rstrip() + "\n"

    for index, result in enumerate(results, start=1):
        image = result.record.image

        lines.extend(
            [
                f"## Result {index}",
                "",
                f"Path: `{image.path}`",
                f"Score: **{result.score}**",
                f"Matched terms: `{', '.join(result.matched_terms)}`",
                f"Size: `{image.width}x{image.height}`",
                f"Extension: `{image.path.suffix.lower()}`",
                f"Quality score: `{image.quality_score}`",
            ]
        )

        if result.record.ocr_text:
            preview = result.record.ocr_text[:500]
            lines.extend(["", "OCR text preview:", "", "```text", preview, "```"])

        if result.record.ocr_error:
            lines.append(f"OCR note: `{result.record.ocr_error}`")

        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def save_image_search_results_markdown(
    results: list[ImageSearchResult],
    query: str,
    output_path: str | Path = "reports/image_search_results.md",
) -> Path:
    """Save image search results as Markdown."""

    final_output_path = Path(output_path).expanduser().resolve()
    final_output_path.parent.mkdir(parents=True, exist_ok=True)
    final_output_path.write_text(
        format_image_search_results_markdown(results, query=query),
        encoding="utf-8",
    )

    return final_output_path