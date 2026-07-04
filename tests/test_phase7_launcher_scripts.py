from __future__ import annotations

from pathlib import Path


def test_phase7_launcher_script_exists() -> None:
    assert Path("scripts/run_inside_buddy_phase7.py").exists()


def test_phase7_main_connector_script_exists() -> None:
    assert Path("scripts/connect_phase7_to_main.py").exists()
