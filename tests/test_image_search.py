from __future__ import annotations

from PIL import Image

from app.image_search import (
    ImageSearchRecord,
    build_image_search_index,
    search_image_records,
    search_images,
)


def test_build_image_search_index_reads_image_metadata(tmp_path):
    Image.new("RGB", (120, 80), "white").save(tmp_path / "invoice_scan.png")

    records = build_image_search_index(
        folder=tmp_path,
        include_ocr=False,
    )

    assert len(records) == 1
    assert records[0].image.path.name == "invoice_scan.png"
    assert records[0].image.width == 120
    assert records[0].image.height == 80


def test_search_images_matches_filename_terms(tmp_path):
    Image.new("RGB", (120, 80), "white").save(tmp_path / "invoice_scan.png")
    Image.new("RGB", (120, 80), "blue").save(tmp_path / "holiday_photo.png")

    results = search_images(
        folder=tmp_path,
        query="invoice",
        include_ocr=False,
    )

    assert len(results) == 1
    assert results[0].record.image.path.name == "invoice_scan.png"


def test_search_image_records_matches_ocr_text(tmp_path):
    image_path = tmp_path / "document.png"
    Image.new("RGB", (120, 80), "white").save(image_path)

    records = build_image_search_index(
        folder=tmp_path,
        include_ocr=False,
    )

    record_with_text = ImageSearchRecord(
        image=records[0].image,
        ocr_text="registration number abc 123",
    )

    results = search_image_records(
        records=[record_with_text],
        query="registration",
    )

    assert len(results) == 1
    assert results[0].record.image.path.name == "document.png"


def test_search_images_supports_simple_size_filter(tmp_path):
    Image.new("RGB", (50, 50), "white").save(tmp_path / "small.png")
    Image.new("RGB", (200, 200), "white").save(tmp_path / "large.png")

    results = search_images(
        folder=tmp_path,
        query="larger than 100",
        include_ocr=False,
    )

    assert len(results) == 1
    assert results[0].record.image.path.name == "large.png"