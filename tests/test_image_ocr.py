from __future__ import annotations

from PIL import Image

from app.image_ocr import (
    extract_text_from_folder,
    extract_text_from_image,
    format_ocr_results_markdown,
    is_tesseract_available,
)


def test_is_tesseract_available_returns_boolean():
    assert isinstance(is_tesseract_available(), bool)


def test_extract_text_from_image_returns_safe_result_without_crashing(tmp_path):
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (100, 40), "white").save(image_path)

    result = extract_text_from_image(
        image_path=image_path,
        allow_missing_engine=True,
    )

    assert result.path == image_path.resolve()
    assert isinstance(result.text, str)


def test_extract_text_from_folder_processes_supported_images(tmp_path):
    Image.new("RGB", (100, 40), "white").save(tmp_path / "one.png")
    Image.new("RGB", (100, 40), "white").save(tmp_path / "two.jpg")
    (tmp_path / "notes.txt").write_text("not an image", encoding="utf-8")

    results = extract_text_from_folder(
        folder=tmp_path,
        allow_missing_engine=True,
    )

    assert len(results) == 2


def test_format_ocr_results_markdown_contains_report_title(tmp_path):
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (100, 40), "white").save(image_path)

    result = extract_text_from_image(
        image_path=image_path,
        allow_missing_engine=True,
    )

    markdown = format_ocr_results_markdown([result])

    assert "Inside Buddy Image OCR Report" in markdown
    assert "Images processed: **1**" in markdown