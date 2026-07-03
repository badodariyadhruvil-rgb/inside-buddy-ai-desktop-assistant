from __future__ import annotations

from app.main import run_image_management_menu


def test_image_management_menu_can_exit(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "9")

    run_image_management_menu()

    output = capsys.readouterr().out

    assert "Phase 6 - Image Management" in output
    assert "Back to main menu" in output