"""Super Phase 4 - Inside Buddy Document Studio.

This module gives Inside Buddy a safe, deterministic document creation engine.
It can create Markdown, text, HTML, JSON, CSV, DOCX, and simple PDF files
from notes, selected source files, or prepared snippets.

Design goals:
- No cloud dependency.
- No required third-party package.
- Safe local file writing.
- Source-aware output so the assistant can cite where content came from.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import textwrap
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Sequence
from xml.sax.saxutils import escape as xml_escape


SUPPORTED_FORMATS = {"md", "txt", "html", "json", "csv", "docx", "pdf"}
READABLE_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".csv",
    ".json",
    ".py",
    ".js",
    ".ts",
    ".html",
    ".css",
    ".yml",
    ".yaml",
}
DEFAULT_MAX_FILES = 12
DEFAULT_MAX_CHARS_PER_FILE = 2500


@dataclass(frozen=True)
class SourceSnippet:
    """Small source-backed text item used to build a document."""

    title: str
    text: str
    path: str = ""
    page: str = ""
    section: str = ""

    def label(self) -> str:
        parts = [self.title.strip() or "Untitled source"]
        if self.page:
            parts.append(f"page {self.page}")
        if self.section:
            parts.append(f"section {self.section}")
        return " — ".join(parts)


@dataclass(frozen=True)
class DocumentRequest:
    """Request object for creating one document."""

    title: str
    output_path: Path
    format: str = ""
    purpose: str = "Create a clear, useful document from the available information."
    audience: str = "General reader"
    tone: str = "Clear, professional, beginner-friendly"
    extra_notes: str = ""
    snippets: Sequence[SourceSnippet] = field(default_factory=list)


@dataclass(frozen=True)
class GeneratedDocument:
    """Metadata returned after a document is created."""

    output_path: Path
    format: str
    title: str
    sources_used: int
    word_count: int
    preview: str


def normalize_format(output_path: Path, requested_format: str = "") -> str:
    """Return a supported file format from explicit input or output suffix."""

    fmt = (requested_format or output_path.suffix.lstrip(".")).lower().strip()
    if not fmt:
        fmt = "md"
    if fmt not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format '{fmt}'. Supported formats: {', '.join(sorted(SUPPORTED_FORMATS))}"
        )
    return fmt


def slugify(value: str, fallback: str = "inside-buddy-document") -> str:
    """Convert text into a safe filename slug."""

    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return slug or fallback


def safe_output_path(path: Path) -> Path:
    """Resolve and validate an output path before writing."""

    resolved = path.expanduser().resolve()
    if resolved.exists() and resolved.is_dir():
        raise IsADirectoryError(f"Output path is a directory: {resolved}")
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


def read_text_file(path: Path, max_chars: int = DEFAULT_MAX_CHARS_PER_FILE) -> str:
    """Read a file as text with safe fallback decoding."""

    data = path.read_bytes()
    text = data.decode("utf-8", errors="replace")
    text = text.replace("\x00", "")
    if len(text) > max_chars:
        return text[:max_chars].rstrip() + "\n\n[Content truncated for document generation.]"
    return text


def collect_snippets_from_folder(
    source_folder: Path,
    max_files: int = DEFAULT_MAX_FILES,
    max_chars_per_file: int = DEFAULT_MAX_CHARS_PER_FILE,
) -> list[SourceSnippet]:
    """Collect readable files recursively from a folder as source snippets."""

    folder = source_folder.expanduser().resolve()
    if not folder.exists():
        raise FileNotFoundError(f"Source folder does not exist: {folder}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Source path is not a folder: {folder}")

    snippets: list[SourceSnippet] = []
    for path in sorted(folder.rglob("*")):
        if len(snippets) >= max_files:
            break
        if not path.is_file():
            continue
        if path.name.startswith("."):
            continue
        if path.suffix.lower() not in READABLE_EXTENSIONS:
            continue
        text = read_text_file(path, max_chars=max_chars_per_file).strip()
        if not text:
            continue
        snippets.append(
            SourceSnippet(
                title=path.name,
                path=str(path),
                section="file excerpt",
                text=text,
            )
        )
    return snippets


def collect_snippet_from_file(path: Path, max_chars: int = DEFAULT_MAX_CHARS_PER_FILE) -> SourceSnippet:
    """Create one source snippet from a readable file."""

    source = path.expanduser().resolve()
    if not source.exists():
        raise FileNotFoundError(f"Source file does not exist: {source}")
    if not source.is_file():
        raise ValueError(f"Source path is not a file: {source}")
    if source.suffix.lower() not in READABLE_EXTENSIONS:
        raise ValueError(
            f"Unsupported source file type '{source.suffix}'. "
            f"Readable extensions: {', '.join(sorted(READABLE_EXTENSIONS))}"
        )
    return SourceSnippet(
        title=source.name,
        path=str(source),
        section="file excerpt",
        text=read_text_file(source, max_chars=max_chars).strip(),
    )


def split_sentences(text: str) -> list[str]:
    """Small sentence splitter without external NLP dependencies."""

    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    return [sentence.strip() for sentence in sentences if sentence.strip()]


def important_points(snippets: Sequence[SourceSnippet], limit: int = 8) -> list[str]:
    """Extract simple key points from snippets."""

    points: list[str] = []
    seen: set[str] = set()

    for snippet in snippets:
        for sentence in split_sentences(snippet.text):
            sentence = sentence.strip("-• \t")
            if len(sentence) < 35:
                continue
            compact = sentence.lower()
            if compact in seen:
                continue
            seen.add(compact)
            points.append(sentence)
            if len(points) >= limit:
                return points

    if not points and snippets:
        for snippet in snippets[:limit]:
            short = re.sub(r"\s+", " ", snippet.text).strip()
            if short:
                points.append(short[:220])
    return points[:limit]


def source_table(snippets: Sequence[SourceSnippet]) -> list[dict[str, str]]:
    """Return source metadata in a stable structure."""

    rows: list[dict[str, str]] = []
    for index, snippet in enumerate(snippets, start=1):
        rows.append(
            {
                "id": str(index),
                "title": snippet.title,
                "path": snippet.path,
                "page": snippet.page,
                "section": snippet.section,
            }
        )
    return rows


def build_document_model(request: DocumentRequest, fmt: str) -> dict[str, object]:
    """Build a format-neutral document model."""

    created_at = datetime.now().astimezone().isoformat(timespec="seconds")
    points = important_points(request.snippets)

    executive_summary: list[str] = []
    if request.extra_notes.strip():
        executive_summary.append(request.extra_notes.strip())
    if points:
        executive_summary.append(
            "The document below is generated from the selected source material and organized into practical sections."
        )
    else:
        executive_summary.append(
            "This document is prepared from the information currently provided. Add source files or notes for richer output."
        )

    details: list[dict[str, str]] = []
    for index, snippet in enumerate(request.snippets, start=1):
        excerpt = re.sub(r"\s+", " ", snippet.text).strip()
        if len(excerpt) > 700:
            excerpt = excerpt[:700].rstrip() + "..."
        details.append(
            {
                "source_id": str(index),
                "heading": snippet.label(),
                "excerpt": excerpt,
            }
        )

    next_actions = [
        "Review the generated document for accuracy.",
        "Add missing context, examples, or final formatting as needed.",
        "Keep source citations if this document is used for academic or professional work.",
    ]

    return {
        "title": request.title,
        "created_at": created_at,
        "format": fmt,
        "purpose": request.purpose,
        "audience": request.audience,
        "tone": request.tone,
        "executive_summary": executive_summary,
        "key_points": points,
        "source_backed_details": details,
        "next_actions": next_actions,
        "sources": source_table(request.snippets),
    }


def render_markdown(model: dict[str, object]) -> str:
    """Render the document model as Markdown."""

    lines: list[str] = [
        f"# {model['title']}",
        "",
        f"Created: `{model['created_at']}`",
        "",
        "## Purpose",
        "",
        str(model["purpose"]),
        "",
        "## Audience and Tone",
        "",
        f"- Audience: {model['audience']}",
        f"- Tone: {model['tone']}",
        "",
        "## Executive Summary",
        "",
    ]

    for paragraph in model["executive_summary"]:  # type: ignore[index]
        lines.extend([str(paragraph), ""])

    lines.extend(["## Key Points", ""])
    key_points = model["key_points"]  # type: ignore[assignment]
    if key_points:
        for point in key_points:  # type: ignore[union-attr]
            lines.append(f"- {point}")
    else:
        lines.append("- No source-backed key points were available.")
    lines.append("")

    lines.extend(["## Source-Backed Details", ""])
    details = model["source_backed_details"]  # type: ignore[assignment]
    if details:
        for detail in details:  # type: ignore[union-attr]
            lines.extend(
                [
                    f"### Source {detail['source_id']}: {detail['heading']}",
                    "",
                    detail["excerpt"],
                    "",
                ]
            )
    else:
        lines.extend(["No source excerpts were provided.", ""])

    lines.extend(["## Recommended Next Actions", ""])
    for action in model["next_actions"]:  # type: ignore[index]
        lines.append(f"- {action}")
    lines.append("")

    lines.extend(["## Sources", ""])
    sources = model["sources"]  # type: ignore[assignment]
    if sources:
        lines.append("| ID | Title | Section | Page | Path |")
        lines.append("|---|---|---|---|---|")
        for source in sources:  # type: ignore[union-attr]
            lines.append(
                "| {id} | {title} | {section} | {page} | {path} |".format(
                    id=source["id"],
                    title=str(source["title"]).replace("|", "\\|"),
                    section=str(source["section"]).replace("|", "\\|"),
                    page=str(source["page"]).replace("|", "\\|"),
                    path=str(source["path"]).replace("|", "\\|"),
                )
            )
    else:
        lines.append("No external sources were used.")
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_text(model: dict[str, object]) -> str:
    """Render the model as plain text."""

    markdown = render_markdown(model)
    text = re.sub(r"^#+\s*", "", markdown, flags=re.MULTILINE)
    text = text.replace("`", "")
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = text.replace("|", " ")
    return text


def render_html(model: dict[str, object]) -> str:
    """Render the model as a simple standalone HTML page."""

    def p(value: object) -> str:
        return f"<p>{html.escape(str(value))}</p>"

    parts = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{html.escape(str(model['title']))}</title>",
        "<style>",
        "body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;line-height:1.6;max-width:900px;margin:40px auto;padding:0 20px;color:#1f2937;}",
        "h1,h2,h3{line-height:1.25;color:#111827;}",
        "code{background:#f3f4f6;padding:2px 4px;border-radius:4px;}",
        "table{border-collapse:collapse;width:100%;}",
        "td,th{border:1px solid #d1d5db;padding:8px;text-align:left;vertical-align:top;}",
        "th{background:#f9fafb;}",
        "</style>",
        "</head>",
        "<body>",
        f"<h1>{html.escape(str(model['title']))}</h1>",
        p(f"Created: {model['created_at']}"),
        "<h2>Purpose</h2>",
        p(model["purpose"]),
        "<h2>Audience and Tone</h2>",
        "<ul>",
        f"<li>Audience: {html.escape(str(model['audience']))}</li>",
        f"<li>Tone: {html.escape(str(model['tone']))}</li>",
        "</ul>",
        "<h2>Executive Summary</h2>",
    ]

    for paragraph in model["executive_summary"]:  # type: ignore[index]
        parts.append(p(paragraph))

    parts.extend(["<h2>Key Points</h2>", "<ul>"])
    key_points = model["key_points"]  # type: ignore[assignment]
    if key_points:
        for point in key_points:  # type: ignore[union-attr]
            parts.append(f"<li>{html.escape(str(point))}</li>")
    else:
        parts.append("<li>No source-backed key points were available.</li>")
    parts.append("</ul>")

    parts.append("<h2>Source-Backed Details</h2>")
    details = model["source_backed_details"]  # type: ignore[assignment]
    if details:
        for detail in details:  # type: ignore[union-attr]
            parts.append(
                f"<h3>Source {html.escape(detail['source_id'])}: {html.escape(detail['heading'])}</h3>"
            )
            parts.append(p(detail["excerpt"]))
    else:
        parts.append(p("No source excerpts were provided."))

    parts.extend(["<h2>Recommended Next Actions</h2>", "<ul>"])
    for action in model["next_actions"]:  # type: ignore[index]
        parts.append(f"<li>{html.escape(str(action))}</li>")
    parts.append("</ul>")

    parts.extend(
        [
            "<h2>Sources</h2>",
            "<table>",
            "<thead><tr><th>ID</th><th>Title</th><th>Section</th><th>Page</th><th>Path</th></tr></thead>",
            "<tbody>",
        ]
    )
    sources = model["sources"]  # type: ignore[assignment]
    if sources:
        for source in sources:  # type: ignore[union-attr]
            parts.append(
                "<tr>"
                f"<td>{html.escape(source['id'])}</td>"
                f"<td>{html.escape(source['title'])}</td>"
                f"<td>{html.escape(source['section'])}</td>"
                f"<td>{html.escape(source['page'])}</td>"
                f"<td>{html.escape(source['path'])}</td>"
                "</tr>"
            )
    else:
        parts.append('<tr><td colspan="5">No external sources were used.</td></tr>')
    parts.extend(["</tbody>", "</table>", "</body>", "</html>"])
    return "\n".join(parts) + "\n"


def render_json(model: dict[str, object]) -> str:
    """Render the model as pretty JSON."""

    return json.dumps(model, indent=2, ensure_ascii=False) + "\n"


def write_csv(model: dict[str, object], output_path: Path) -> None:
    """Write a compact CSV representation."""

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["section", "item", "value"])

        writer.writerow(["metadata", "title", model["title"]])
        writer.writerow(["metadata", "created_at", model["created_at"]])
        writer.writerow(["metadata", "purpose", model["purpose"]])
        writer.writerow(["metadata", "audience", model["audience"]])
        writer.writerow(["metadata", "tone", model["tone"]])

        for index, paragraph in enumerate(model["executive_summary"], start=1):  # type: ignore[index]
            writer.writerow(["executive_summary", index, paragraph])

        for index, point in enumerate(model["key_points"], start=1):  # type: ignore[index]
            writer.writerow(["key_point", index, point])

        for detail in model["source_backed_details"]:  # type: ignore[index]
            writer.writerow(
                [
                    "source_backed_detail",
                    f"source_{detail['source_id']}",
                    f"{detail['heading']} — {detail['excerpt']}",
                ]
            )

        for source in model["sources"]:  # type: ignore[index]
            writer.writerow(
                [
                    "source",
                    source["id"],
                    f"title={source['title']}; section={source['section']}; page={source['page']}; path={source['path']}",
                ]
            )


def _docx_paragraph(text: str, style: str | None = None) -> str:
    """Return a minimal WordprocessingML paragraph."""

    style_xml = ""
    if style:
        style_xml = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>'
    runs = []
    for line_index, line in enumerate(str(text).splitlines() or [""]):
        if line_index:
            runs.append("<w:r><w:br/></w:r>")
        runs.append(f"<w:r><w:t xml:space=\"preserve\">{xml_escape(line)}</w:t></w:r>")
    return f"<w:p>{style_xml}{''.join(runs)}</w:p>"


def write_docx(model: dict[str, object], output_path: Path) -> None:
    """Write a minimal DOCX file without third-party dependencies."""

    paragraphs: list[str] = []
    paragraphs.append(_docx_paragraph(str(model["title"]), "Title"))
    paragraphs.append(_docx_paragraph(f"Created: {model['created_at']}"))
    paragraphs.append(_docx_paragraph("Purpose", "Heading1"))
    paragraphs.append(_docx_paragraph(str(model["purpose"])))
    paragraphs.append(_docx_paragraph("Audience and Tone", "Heading1"))
    paragraphs.append(_docx_paragraph(f"Audience: {model['audience']}"))
    paragraphs.append(_docx_paragraph(f"Tone: {model['tone']}"))
    paragraphs.append(_docx_paragraph("Executive Summary", "Heading1"))
    for paragraph in model["executive_summary"]:  # type: ignore[index]
        paragraphs.append(_docx_paragraph(str(paragraph)))

    paragraphs.append(_docx_paragraph("Key Points", "Heading1"))
    key_points = model["key_points"]  # type: ignore[assignment]
    if key_points:
        for point in key_points:  # type: ignore[union-attr]
            paragraphs.append(_docx_paragraph(f"• {point}"))
    else:
        paragraphs.append(_docx_paragraph("No source-backed key points were available."))

    paragraphs.append(_docx_paragraph("Source-Backed Details", "Heading1"))
    details = model["source_backed_details"]  # type: ignore[assignment]
    if details:
        for detail in details:  # type: ignore[union-attr]
            paragraphs.append(_docx_paragraph(f"Source {detail['source_id']}: {detail['heading']}", "Heading2"))
            paragraphs.append(_docx_paragraph(detail["excerpt"]))
    else:
        paragraphs.append(_docx_paragraph("No source excerpts were provided."))

    paragraphs.append(_docx_paragraph("Recommended Next Actions", "Heading1"))
    for action in model["next_actions"]:  # type: ignore[index]
        paragraphs.append(_docx_paragraph(f"• {action}"))

    paragraphs.append(_docx_paragraph("Sources", "Heading1"))
    sources = model["sources"]  # type: ignore[assignment]
    if sources:
        for source in sources:  # type: ignore[union-attr]
            paragraphs.append(
                _docx_paragraph(
                    f"[{source['id']}] {source['title']} | {source['section']} | {source['page']} | {source['path']}"
                )
            )
    else:
        paragraphs.append(_docx_paragraph("No external sources were used."))

    document_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    {''.join(paragraphs)}
    <w:sectPr>
      <w:pgSz w:w="12240" w:h="15840"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/>
    </w:sectPr>
  </w:body>
</w:document>
"""

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/></w:style>
  <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style>
  <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/></w:style>
</w:styles>
"""

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>
"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", content_types)
        docx.writestr("_rels/.rels", root_rels)
        docx.writestr("word/document.xml", document_xml)
        docx.writestr("word/styles.xml", styles_xml)


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_pdf_lines(text: str, width: int = 92) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines():
        if not paragraph.strip():
            lines.append("")
            continue
        lines.extend(textwrap.wrap(paragraph, width=width, replace_whitespace=False))
    return lines


def write_pdf(model: dict[str, object], output_path: Path) -> None:
    """Write a simple text-based PDF without third-party dependencies."""

    text = render_text(model)
    wrapped = _wrap_pdf_lines(text)
    lines_per_page = 48
    pages = [wrapped[index : index + lines_per_page] for index in range(0, len(wrapped), lines_per_page)]
    if not pages:
        pages = [[""]]

    objects: list[bytes] = []

    def add_object(content: str) -> int:
        objects.append(content.encode("latin-1", errors="replace"))
        return len(objects)

    font_obj = add_object("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    page_object_numbers: list[int] = []
    content_object_numbers: list[int] = []

    for page_lines in pages:
        commands = ["BT", "/F1 11 Tf", "50 770 Td", "14 TL"]
        for line_index, line in enumerate(page_lines):
            safe_line = _pdf_escape(line[:110])
            if line_index == 0:
                commands.append(f"({safe_line}) Tj")
            else:
                commands.append(f"T* ({safe_line}) Tj")
        commands.append("ET")
        stream = "\n".join(commands)
        content_obj = add_object(f"<< /Length {len(stream.encode('latin-1', errors='replace'))} >>\nstream\n{stream}\nendstream")
        content_object_numbers.append(content_obj)
        page_obj = add_object("")
        page_object_numbers.append(page_obj)

    kids_placeholder = " ".join(f"{page} 0 R" for page in page_object_numbers)
    pages_obj = add_object(f"<< /Type /Pages /Kids [ {kids_placeholder} ] /Count {len(page_object_numbers)} >>")
    catalog_obj = add_object(f"<< /Type /Catalog /Pages {pages_obj} 0 R >>")

    for page_obj, content_obj in zip(page_object_numbers, content_object_numbers):
        objects[page_obj - 1] = (
            f"<< /Type /Page /Parent {pages_obj} 0 R "
            f"/MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_obj} 0 R >> >> "
            f"/Contents {content_obj} 0 R >>"
        ).encode("latin-1", errors="replace")

    output = bytearray()
    output.extend(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode("ascii"))
        output.extend(obj)
        output.extend(b"\nendobj\n")

    xref_position = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        (
            "trailer\n"
            f"<< /Size {len(objects) + 1} /Root {catalog_obj} 0 R >>\n"
            "startxref\n"
            f"{xref_position}\n"
            "%%EOF\n"
        ).encode("ascii")
    )

    output_path.write_bytes(bytes(output))


def write_model(model: dict[str, object], output_path: Path, fmt: str) -> None:
    """Write a model to disk in the requested format."""

    if fmt == "md":
        output_path.write_text(render_markdown(model), encoding="utf-8")
    elif fmt == "txt":
        output_path.write_text(render_text(model), encoding="utf-8")
    elif fmt == "html":
        output_path.write_text(render_html(model), encoding="utf-8")
    elif fmt == "json":
        output_path.write_text(render_json(model), encoding="utf-8")
    elif fmt == "csv":
        write_csv(model, output_path)
    elif fmt == "docx":
        write_docx(model, output_path)
    elif fmt == "pdf":
        write_pdf(model, output_path)
    else:
        raise ValueError(f"Unsupported format: {fmt}")


def count_words_for_model(model: dict[str, object]) -> int:
    """Count words from the text representation."""

    return len(re.findall(r"\b\w+\b", render_text(model)))


def create_document(request: DocumentRequest) -> GeneratedDocument:
    """Create a document and return metadata."""

    output_path = safe_output_path(request.output_path)
    fmt = normalize_format(output_path, request.format)
    if not output_path.suffix:
        output_path = output_path.with_suffix(f".{fmt}")

    model = build_document_model(request, fmt)
    write_model(model, output_path, fmt)

    preview = render_text(model)
    preview = preview[:500].rstrip()
    return GeneratedDocument(
        output_path=output_path,
        format=fmt,
        title=request.title,
        sources_used=len(request.snippets),
        word_count=count_words_for_model(model),
        preview=preview,
    )


def demo_snippets() -> list[SourceSnippet]:
    """Return demo snippets so the feature can be tested immediately."""

    return [
        SourceSnippet(
            title="Inside Buddy Architecture Note",
            section="Super Phase 4 demo",
            text=(
                "Inside Buddy needs a document studio that can turn selected files and notes into useful reports. "
                "The first version should work offline, create multiple output formats, and preserve source references."
            ),
        ),
        SourceSnippet(
            title="Safety Requirement",
            section="Local file writing",
            text=(
                "Document creation should write only to an explicit output path. "
                "The assistant should create parent folders when needed and avoid modifying existing source files."
            ),
        ),
    ]


def print_generated(result: GeneratedDocument) -> None:
    """Print a human-friendly CLI result."""

    print("# Super Phase 4 Document Created")
    print()
    print(f"Title: {result.title}")
    print(f"Output: `{result.output_path}`")
    print(f"Format: `{result.format}`")
    print(f"Sources used: **{result.sources_used}**")
    print(f"Word count: **{result.word_count}**")
    print()
    print("## Preview")
    print()
    print(result.preview)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inside Buddy Super Phase 4 document creation studio."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    formats = subparsers.add_parser("formats", help="Show supported output formats.")
    formats.set_defaults(func=command_formats)

    demo = subparsers.add_parser("demo", help="Create a demo document.")
    demo.add_argument("--output", default="demo_super_phase_4/inside_buddy_document_studio.md")
    demo.add_argument("--format", default="")
    demo.set_defaults(func=command_demo)

    create = subparsers.add_parser("create", help="Create a document from notes and/or files.")
    create.add_argument("--title", required=True)
    create.add_argument("--output", required=True)
    create.add_argument("--format", default="")
    create.add_argument("--purpose", default="Create a clear, useful document from the available information.")
    create.add_argument("--audience", default="General reader")
    create.add_argument("--tone", default="Clear, professional, beginner-friendly")
    create.add_argument("--notes", default="")
    create.add_argument("--source-file", action="append", default=[])
    create.add_argument("--source-folder", default="")
    create.add_argument("--max-files", type=int, default=DEFAULT_MAX_FILES)
    create.set_defaults(func=command_create)

    return parser


def command_formats(_args: argparse.Namespace) -> None:
    print("Supported Super Phase 4 formats:")
    for fmt in sorted(SUPPORTED_FORMATS):
        print(f"- {fmt}")


def command_demo(args: argparse.Namespace) -> None:
    request = DocumentRequest(
        title="Inside Buddy Super Phase 4 Demo Report",
        output_path=Path(args.output),
        format=args.format,
        purpose="Demonstrate safe local document generation.",
        audience="Inside Buddy developer",
        tone="Clear, practical, beginner-friendly",
        extra_notes="This is a demo generated without internet access or cloud services.",
        snippets=demo_snippets(),
    )
    print_generated(create_document(request))


def command_create(args: argparse.Namespace) -> None:
    snippets: list[SourceSnippet] = []

    for source_file in args.source_file:
        snippets.append(collect_snippet_from_file(Path(source_file)))

    if args.source_folder:
        snippets.extend(collect_snippets_from_folder(Path(args.source_folder), max_files=args.max_files))

    if args.notes.strip():
        snippets.insert(
            0,
            SourceSnippet(
                title="User notes",
                section="manual input",
                text=args.notes.strip(),
            ),
        )

    request = DocumentRequest(
        title=args.title,
        output_path=Path(args.output),
        format=args.format,
        purpose=args.purpose,
        audience=args.audience,
        tone=args.tone,
        extra_notes=args.notes,
        snippets=snippets,
    )
    print_generated(create_document(request))


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
