from __future__ import annotations

from PIL import Image
import pytest

from app.image_organizer import (
    build_image_organization_plan,
    execute_image_organization_plan,
    restore_image_organization_from_manifest,
)


def test_build_image_organization_plan_by_extension(tmp_path):
    image_folder = tmp_path / "images"
    image_folder.mkdir()

    Image.new("RGB", (50, 50), "red").save(image_folder / "red.png")
    Image.new("RGB", (50, 50), "blue").save(image_folder / "blue.jpg")

    plan = build_image_organization_plan(
        source_folder=image_folder,
        destination_root=tmp_path / "organized",
        strategy="extension",
    )

    assert plan.move_count == 2
    assert {item.category for item in plan.items} == {"png", "jpg"}


def test_execute_image_organization_plan_requires_confirmation(tmp_path):
    image_folder = tmp_path / "images"
    image_folder.mkdir()

    Image.new("RGB", (50, 50), "red").save(image_folder / "red.png")

    plan = build_image_organization_plan(
        source_folder=image_folder,
        destination_root=tmp_path / "organized",
        strategy="extension",
    )

    with pytest.raises(PermissionError):
        execute_image_organization_plan(plan)


def test_execute_image_organization_plan_moves_images_and_creates_manifest(tmp_path):
    image_folder = tmp_path / "images"
    image_folder.mkdir()

    source_image = image_folder / "red.png"
    Image.new("RGB", (50, 50), "red").save(source_image)

    plan = build_image_organization_plan(
        source_folder=image_folder,
        destination_root=tmp_path / "organized",
        strategy="extension",
    )

    execution = execute_image_organization_plan(
        plan=plan,
        confirm=True,
        manifest_name="manifest.json",
    )

    assert execution.moved_count == 1
    assert not source_image.exists()
    assert (tmp_path / "organized" / "png" / "red.png").exists()
    assert execution.manifest_path.exists()


def test_restore_image_organization_from_manifest(tmp_path):
    image_folder = tmp_path / "images"
    image_folder.mkdir()

    source_image = image_folder / "red.png"
    Image.new("RGB", (50, 50), "red").save(source_image)

    plan = build_image_organization_plan(
        source_folder=image_folder,
        destination_root=tmp_path / "organized",
        strategy="extension",
    )

    execution = execute_image_organization_plan(
        plan=plan,
        confirm=True,
        manifest_name="manifest.json",
    )

    result = restore_image_organization_from_manifest(
        manifest_path=execution.manifest_path,
        confirm=True,
    )

    assert result.restored_count == 1
    assert source_image.exists()