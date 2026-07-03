from __future__ import annotations

import shutil

from PIL import Image
import pytest

from app.image_cleanup import (
    build_cleanup_plan,
    execute_cleanup_plan,
    restore_from_manifest,
)
from app.image_manager import create_image_duplicate_report


def _create_gradient_image(path, size=(64, 64)):
    image = Image.new("RGB", size)
    pixels = image.load()

    for y_position in range(size[1]):
        for x_position in range(size[0]):
            value = int((x_position / max(size[0] - 1, 1)) * 255)
            pixels[x_position, y_position] = (value, value, value)

    image.save(path)


def test_build_cleanup_plan_includes_exact_duplicates_by_default(tmp_path):
    first_image = tmp_path / "first.png"
    second_image = tmp_path / "second.png"

    Image.new("RGB", (40, 40), "red").save(first_image)
    shutil.copy2(first_image, second_image)

    report = create_image_duplicate_report(tmp_path)
    plan = build_cleanup_plan(
        report=report,
        backup_root=tmp_path / "backup",
        timestamp="fixed",
    )

    assert plan.candidate_count == 1
    assert plan.items[0].group_type == "exact"
    assert plan.backup_folder == tmp_path / "backup" / "fixed"


def test_build_cleanup_plan_excludes_near_duplicates_by_default(tmp_path):
    original = tmp_path / "original.png"
    near_copy = tmp_path / "near-copy.png"

    _create_gradient_image(original)
    shutil.copy2(original, near_copy)

    image = Image.open(near_copy)
    image.putpixel((0, 0), (255, 0, 0))
    image.save(near_copy)

    report = create_image_duplicate_report(tmp_path, max_distance=5)
    plan = build_cleanup_plan(
        report=report,
        backup_root=tmp_path / "backup",
        timestamp="fixed",
    )

    assert plan.candidate_count == 0


def test_build_cleanup_plan_can_include_near_duplicates_when_requested(tmp_path):
    original = tmp_path / "original.png"
    near_copy = tmp_path / "near-copy.png"

    _create_gradient_image(original)
    shutil.copy2(original, near_copy)

    image = Image.open(near_copy)
    image.putpixel((0, 0), (255, 0, 0))
    image.save(near_copy)

    report = create_image_duplicate_report(tmp_path, max_distance=5)
    plan = build_cleanup_plan(
        report=report,
        include_near_duplicates=True,
        backup_root=tmp_path / "backup",
        timestamp="fixed",
    )

    assert plan.candidate_count == 1
    assert plan.items[0].group_type == "near"


def test_execute_cleanup_plan_requires_confirmation(tmp_path):
    first_image = tmp_path / "first.png"
    second_image = tmp_path / "second.png"

    Image.new("RGB", (40, 40), "blue").save(first_image)
    shutil.copy2(first_image, second_image)

    report = create_image_duplicate_report(tmp_path)
    plan = build_cleanup_plan(
        report=report,
        backup_root=tmp_path / "backup",
        timestamp="fixed",
    )

    with pytest.raises(PermissionError):
        execute_cleanup_plan(plan)


def test_execute_cleanup_plan_moves_candidates_to_backup(tmp_path):
    first_image = tmp_path / "first.png"
    second_image = tmp_path / "second.png"

    Image.new("RGB", (40, 40), "green").save(first_image)
    shutil.copy2(first_image, second_image)

    report = create_image_duplicate_report(tmp_path)
    plan = build_cleanup_plan(
        report=report,
        backup_root=tmp_path / "backup",
        timestamp="fixed",
    )

    moved_source = plan.items[0].source_path
    backup_path = plan.items[0].backup_path

    execution = execute_cleanup_plan(plan, confirm=True)

    assert execution.moved_count == 1
    assert not moved_source.exists()
    assert backup_path.exists()
    assert execution.manifest_path.exists()


def test_restore_from_manifest_restores_moved_images(tmp_path):
    first_image = tmp_path / "first.png"
    second_image = tmp_path / "second.png"

    Image.new("RGB", (40, 40), "purple").save(first_image)
    shutil.copy2(first_image, second_image)

    report = create_image_duplicate_report(tmp_path)
    plan = build_cleanup_plan(
        report=report,
        backup_root=tmp_path / "backup",
        timestamp="fixed",
    )

    moved_source = plan.items[0].source_path

    execution = execute_cleanup_plan(plan, confirm=True)
    restore_result = restore_from_manifest(
        manifest_path=execution.manifest_path,
        confirm=True,
    )

    assert restore_result.restored_count == 1
    assert moved_source.exists()