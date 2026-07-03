"""OCR utilities for reading text from images.

Inside Buddy uses pytesseract as a Python wrapper.
The real OCR engine is the system program called tesseract.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil

from PIL import Image

from app.image_manager import SUPPORTED_IMAGE_EXTENSIONS, iter_image_files


@dataclass(frozen=True)
class ImageOcrResult:
    """OCR result for one image."""

    path: Path
    text: str
    error: str | None = None

    @property
    def has_text(self) -> bool:
        return bool(self.text.strip())

    def to_dict(self) -> dict[str, object]:
        return {
            "path": str(self.path),
            "text": self.text,
            "error": self.error,
            "has_text": self.has_text,
        }


def is_tesseract_available() -> bool:
    """Return True if the system OCR engine is installed."""

    return shutil.which("tesseract") is not None


def _load_pytesseract():
    """Import pytesseract only when OCR is actually used."""

    try:
        import pytesseract

        return pytesseract
    except ImportError as error:
        raise RuntimeError(
            "pytesseract is not installed. Run: python -m pip install pytesseract"
        ) from error


def extract_text_from_image(
    image_path: str | Path,
    language: str = "eng",
    allow_missing_engine: bool = True,
) -> ImageOcrResult:
    """Extract text from one image.

    If allow_missing_engine=True, missing Tesseract returns a safe result
    with an error message instead of crashing.
    """

    final_image_path = Path(image_path).expanduser().resolve()

    if not final_image_path.exists():
        raise FileNotFoundError(f"Image does not exist: {final_image_path}")

    if final_image_path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ValueError(f"Unsupported image type: {final_image_path.suffix}")

    if not is_tesseract_available():
        message = (
            "Tesseract OCR engine is not installed. "
            "On Mac, install it with: brew install tesseract"
        )

        if allow_missing_engine:
            return ImageOcrResult(
                path=final_image_path,
                text="",
                error=message,
            )

        raise RuntimeError(message)

    pytesseract = _load_pytesseract()

    try:
        with Image.open(final_image_path) as image:
            text = pytesseract.image_to_string(image, lang=language)

        return ImageOcrResult(
            path=final_image_path,
            text=text.strip(),
            error=None,
        )
    except Exception as error:
        return ImageOcrResult(
            path=final_image_path,
            text="",
            error=str(error),
        )


def extract_text_from_folder(
    folder: str | Path,
    recursive: bool = True,
    language: str = "eng",
    allow_missing_engine: bool = True,
) -> list[ImageOcrResult]:
    """Extract OCR text from every supported image in a folder."""

    return [
        extract_text_from_image(
            image_path=image_path,
            language=language,
            allow_missing_engine=allow_missing_engine,
        )
        for image_path in iter_image_files(folder, recursive=recursive)
    ]


def format_ocr_results_markdown(results: list[ImageOcrResult]) -> str:
    """Format OCR results as Markdown."""

    lines = [
        "# Inside Buddy Image OCR Report",
        "",
        f"Images processed: **{len(results)}**",
        "",
    ]

    if not results:
        lines.append("No images were processed.")
        return "\n".join(lines).rstrip() + "\n"

    for index, result in enumerate(results, start=1):
        lines.extend(
            [
                f"## Image {index}",
                "",
                f"Path: `{result.path}`",
                f"Has text: **{result.has_text}**",
            ]
        )

        if result.error:
            lines.append(f"Error: `{result.error}`")

        if result.text:
            lines.extend(["", "Text:", "", "```text", result.text, "```"])

        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def save_ocr_results_markdown(
    results: list[ImageOcrResult],
    output_path: str | Path = "reports/image_ocr_report.md",
) -> Path:
    """Save OCR results as Markdown."""

    final_output_path = Path(output_path).expanduser().resolve()
    final_output_path.parent.mkdir(parents=True, exist_ok=True)
    final_output_path.write_text(
        format_ocr_results_markdown(results),
        encoding="utf-8",
    )

    return final_output_path