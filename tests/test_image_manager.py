from __future__ import annotations

import shutil

from PIL import Image

from app.image_manager import (
    calculate_dhash,
    create_image_duplicate_report,
    find_exact_duplicate_groups,
    find_near_duplicate_groups,
    hamming_distance_hex,
    recommend_best_image,
    scan_images,
)


def _create_gradient_image(path, size=(64, 64)):
    image = Image.new("RGB", size)
    pixels = image.load()

    for y_position in range(size[1]):
        for x_position in range(size[0]):
            value = int((x_position / max(size[0] - 1, 1)) * 255)
            pixels[x_position, y_position] = (value, value, value)

    image.save(path)


def test_scan_images_reads_supported_files_and_ignores_other_files(tmp_path):
    image_path = tmp_path / "photo.png"
    text_path = tmp_path / "notes.txt"

    Image.new("RGB", (20, 20), "white").save(image_path)
    text_path.write_text("not an image", encoding="utf-8")

    result = scan_images(tmp_path)

    assert len(result.images) == 1
    assert result.images[0].path == image_path.resolve()
    assert result.errors == {}


def test_find_exact_duplicate_groups_uses_file_hash(tmp_path):
    first_image = tmp_path / "first.png"
    copied_image = tmp_path / "copied.png"
    different_image = tmp_path / "different.png"

    Image.new("RGB", (30, 30), "red").save(first_image)
    shutil.copy2(first_image, copied_image)
    Image.new("RGB", (30, 30), "blue").save(different_image)

    result = scan_images(tmp_path)
    groups = find_exact_duplicate_groups(result.images)

    assert len(groups) == 1
    assert {image.path.name for image in groups[0]} == {"first.png", "copied.png"}


def test_find_near_duplicate_groups_uses_visual_hash(tmp_path):
    original = tmp_path / "original.png"
    near_copy = tmp_path / "near-copy.png"

    _create_gradient_image(original)
    shutil.copy2(original, near_copy)

    image = Image.open(near_copy)
    image.putpixel((0, 0), (255, 0, 0))
    image.save(near_copy)

    assert hamming_distance_hex(calculate_dhash(original), calculate_dhash(near_copy)) <= 5

    result = scan_images(tmp_path)
    groups = find_near_duplicate_groups(result.images, max_distance=5)

    assert len(groups) == 1
    assert {image.path.name for image in groups[0]} == {"original.png", "near-copy.png"}


def test_recommend_best_image_prefers_higher_quality_score(tmp_path):
    small_image = tmp_path / "small.png"
    large_image = tmp_path / "large.png"

    Image.new("RGB", (20, 20), "green").save(small_image)
    Image.new("RGB", (200, 200), "green").save(large_image)

    result = scan_images(tmp_path)
    recommendation = recommend_best_image(result.images)

    assert recommendation.keep.path.name == "large.png"
    assert [image.path.name for image in recommendation.remove_candidates] == ["small.png"]


def test_create_image_duplicate_report_contains_recommendations(tmp_path):
    first_image = tmp_path / "a.png"
    second_image = tmp_path / "b.png"

    Image.new("RGB", (50, 50), "yellow").save(first_image)
    shutil.copy2(first_image, second_image)

    report = create_image_duplicate_report(tmp_path)

    assert report.scanned_count == 2
    assert len(report.exact_duplicate_groups) == 1
    assert len(report.exact_recommendations) == 1
    assert len(report.near_duplicate_groups) == 0