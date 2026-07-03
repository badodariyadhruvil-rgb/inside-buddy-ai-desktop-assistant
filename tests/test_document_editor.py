from pathlib import Path

import pytest
from docx import Document
from openpyxl import Workbook, load_workbook
from pptx import Presentation
from pypdf import PdfReader, PdfWriter

from app.document_editor import (
    add_slide_to_pptx,
    append_excel_row,
    append_text_to_docx,
    merge_pdfs,
    remove_docx_paragraphs_containing,
    replace_text_in_docx,
    split_pdf_pages,
    update_excel_cell,
)


def create_sample_docx(path: Path) -> None:
    document = Document()
    document.add_paragraph("Hello Inside Buddy")
    document.add_paragraph("Remove this draft paragraph")
    document.save(path)


def create_sample_xlsx(path: Path) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Sheet1"
    worksheet["A1"] = "Name"
    worksheet["B1"] = "Score"
    worksheet.append(["Dhruvil", 90])
    workbook.save(path)


def create_sample_pptx(path: Path) -> None:
    presentation = Presentation()
    slide_layout = presentation.slide_layouts[0]
    slide = presentation.slides.add_slide(slide_layout)
    slide.shapes.title.text = "Original Title"
    presentation.save(path)


def create_sample_pdf(path: Path, page_count: int = 2) -> None:
    writer = PdfWriter()

    for _ in range(page_count):
        writer.add_blank_page(width=200, height=200)

    with path.open("wb") as output_file:
        writer.write(output_file)


def test_append_text_to_docx(tmp_path):
    file_path = tmp_path / "sample.docx"
    create_sample_docx(file_path)

    result = append_text_to_docx(file_path, "New appended paragraph")

    assert result.success is True
    assert result.backup_path is not None
    assert result.backup_path.exists()

    document = Document(file_path)
    paragraph_texts = [paragraph.text for paragraph in document.paragraphs]

    assert "New appended paragraph" in paragraph_texts


def test_replace_text_in_docx(tmp_path):
    file_path = tmp_path / "sample.docx"
    create_sample_docx(file_path)

    result = replace_text_in_docx(file_path, "Inside Buddy", "Inside Buddy Phase 5")

    assert result.success is True

    document = Document(file_path)
    paragraph_texts = [paragraph.text for paragraph in document.paragraphs]

    assert "Hello Inside Buddy Phase 5" in paragraph_texts
    assert "Hello Inside Buddy" not in paragraph_texts

def test_remove_docx_paragraphs_containing(tmp_path):
    file_path = tmp_path / "sample.docx"
    create_sample_docx(file_path)

    result = remove_docx_paragraphs_containing(file_path, "draft")

    assert result.success is True

    document = Document(file_path)
    full_text = "\n".join(paragraph.text for paragraph in document.paragraphs)

    assert "Remove this draft paragraph" not in full_text
    assert "Hello Inside Buddy" in full_text


def test_update_excel_cell(tmp_path):
    file_path = tmp_path / "sample.xlsx"
    create_sample_xlsx(file_path)

    result = update_excel_cell(file_path, "Sheet1", "B2", 95)

    assert result.success is True
    assert result.backup_path is not None
    assert result.backup_path.exists()

    workbook = load_workbook(file_path)
    worksheet = workbook["Sheet1"]

    assert worksheet["B2"].value == 95


def test_append_excel_row(tmp_path):
    file_path = tmp_path / "sample.xlsx"
    create_sample_xlsx(file_path)

    result = append_excel_row(file_path, "Sheet1", ["Aarya", 88])

    assert result.success is True

    workbook = load_workbook(file_path)
    worksheet = workbook["Sheet1"]

    assert worksheet["A3"].value == "Aarya"
    assert worksheet["B3"].value == 88


def test_add_slide_to_pptx(tmp_path):
    file_path = tmp_path / "sample.pptx"
    create_sample_pptx(file_path)

    result = add_slide_to_pptx(
        file_path,
        title="Phase 5",
        content="Document editing is now supported.",
    )

    assert result.success is True

    presentation = Presentation(file_path)

    assert len(presentation.slides) == 2
    assert presentation.slides[1].shapes.title.text == "Phase 5"


def test_merge_pdfs(tmp_path):
    pdf_one = tmp_path / "one.pdf"
    pdf_two = tmp_path / "two.pdf"
    output_pdf = tmp_path / "merged.pdf"

    create_sample_pdf(pdf_one, page_count=1)
    create_sample_pdf(pdf_two, page_count=2)

    result = merge_pdfs([pdf_one, pdf_two], output_pdf)

    assert result.success is True
    assert output_pdf.exists()

    reader = PdfReader(str(output_pdf))

    assert len(reader.pages) == 3


def test_split_pdf_pages(tmp_path):
    source_pdf = tmp_path / "source.pdf"
    output_pdf = tmp_path / "pages_2_to_3.pdf"

    create_sample_pdf(source_pdf, page_count=4)

    result = split_pdf_pages(
        file_path=source_pdf,
        output_path=output_pdf,
        start_page=2,
        end_page=3,
    )

    assert result.success is True
    assert output_pdf.exists()

    reader = PdfReader(str(output_pdf))

    assert len(reader.pages) == 2


def test_update_excel_cell_missing_sheet_raises_error(tmp_path):
    file_path = tmp_path / "sample.xlsx"
    create_sample_xlsx(file_path)

    with pytest.raises(ValueError):
        update_excel_cell(file_path, "WrongSheet", "A1", "Test")