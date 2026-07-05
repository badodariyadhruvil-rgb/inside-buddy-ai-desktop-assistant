from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from app.super_phase_4_document_studio import (
    SUPPORTED_FORMATS,
    DocumentRequest,
    SourceSnippet,
    collect_snippets_from_folder,
    create_document,
    demo_snippets,
    normalize_format,
)


def test_all_supported_formats_are_created(tmp_path: Path) -> None:
    for fmt in SUPPORTED_FORMATS:
        output = tmp_path / f"report.{fmt}"
        result = create_document(
            DocumentRequest(
                title="Inside Buddy Test Report",
                output_path=output,
                snippets=demo_snippets(),
            )
        )

        assert result.output_path.exists()
        assert result.output_path.stat().st_size > 0
        assert result.format == fmt

        if fmt == "json":
            data = json.loads(output.read_text(encoding="utf-8"))
            assert data["title"] == "Inside Buddy Test Report"

        if fmt == "docx":
            assert zipfile.is_zipfile(output)

        if fmt == "pdf":
            assert output.read_bytes().startswith(b"%PDF")


def test_markdown_contains_sources_and_key_points(tmp_path: Path) -> None:
    output = tmp_path / "report.md"

    create_document(
        DocumentRequest(
            title="Source Test",
            output_path=output,
            snippets=[
                SourceSnippet(
                    title="notes.md",
                    path="/fake/path/notes.md",
                    section="demo section",
                    text="Inside Buddy can generate documents from source-backed notes and preserve references.",
                )
            ],
        )
    )

    content = output.read_text(encoding="utf-8")

    assert "# Source Test" in content
    assert "## Sources" in content
    assert "notes.md" in content
    assert "/fake/path/notes.md" in content


def test_collect_snippets_from_folder_reads_supported_files(tmp_path: Path) -> None:
    folder = tmp_path / "sources"
    folder.mkdir()

    (folder / "one.md").write_text("This is a markdown source file for testing.", encoding="utf-8")
    (folder / "two.txt").write_text("This is a text source file for testing.", encoding="utf-8")
    (folder / "ignored.bin").write_bytes(b"\x00\x01\x02")

    snippets = collect_snippets_from_folder(folder)

    titles = {snippet.title for snippet in snippets}

    assert "one.md" in titles
    assert "two.txt" in titles
    assert "ignored.bin" not in titles


def test_invalid_format_raises_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        normalize_format(tmp_path / "report.unknown")


def test_cli_formats_command_runs() -> None:
    script = Path("scripts/super_phase_4_document_studio.py")

    result = subprocess.run(
        [sys.executable, str(script), "formats"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert "Supported Super Phase 4 formats" in result.stdout
    assert "md" in result.stdout


def test_cli_demo_command_creates_file(tmp_path: Path) -> None:
    script = Path("scripts/super_phase_4_document_studio.py")
    output = tmp_path / "demo.md"

    result = subprocess.run(
        [sys.executable, str(script), "demo", "--output", str(output)],
        capture_output=True,
        text=True,
        check=True,
    )

    assert output.exists()
    assert "# Super Phase 4 Document Created" in result.stdout
    assert "Inside Buddy Super Phase 4 Demo Report" in output.read_text(encoding="utf-8")
