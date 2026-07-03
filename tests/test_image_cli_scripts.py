from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image


def _create_demo_images(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)

    Image.new("RGB", (100, 100), "red").save(folder / "red.png")
    shutil.copy2(folder / "red.png", folder / "red_copy.png")
    Image.new("RGB", (100, 100), "blue").save(folder / "blue.png")


def test_image_scan_script_runs_from_project_root(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    image_folder = tmp_path / "images"
    output_path = tmp_path / "duplicate_report.md"

    _create_demo_images(image_folder)

    result = subprocess.run(
        [
            sys.executable,
            str(project_root / "scripts" / "image_scan.py"),
            str(image_folder),
            "--output",
            str(output_path),
        ],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Images scanned: **3**" in result.stdout
    assert output_path.exists()


def test_image_cleanup_script_runs_from_project_root_in_dry_mode(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    image_folder = tmp_path / "images"
    output_path = tmp_path / "cleanup_plan.md"
    backup_root = tmp_path / "backups"

    _create_demo_images(image_folder)

    result = subprocess.run(
        [
            sys.executable,
            str(project_root / "scripts" / "image_cleanup.py"),
            str(image_folder),
            "--output",
            str(output_path),
            "--backup-root",
            str(backup_root),
        ],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Cleanup candidates: **1**" in result.stdout
    assert "Dry run only. No files were moved." in result.stdout
    assert output_path.exists()
    assert (image_folder / "red_copy.png").exists()