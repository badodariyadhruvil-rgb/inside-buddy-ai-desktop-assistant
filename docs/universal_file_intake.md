# Universal File Intake Engine

## Goal

The Universal File Intake Engine lets Inside Buddy read files and folders, extract text, create searchable chunks, and answer questions with citations.

## Supported file types

Current supported groups:

- Text files: `.txt`, `.md`, `.csv`, `.json`, `.py`, `.html`, `.xml`, `.log`, `.yaml`, `.yml`
- PDFs: `.pdf`
- Images with OCR: `.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`, `.tiff`
- Word: `.docx`
- Excel: `.xlsx`
- PowerPoint: `.pptx`

Videos are intentionally skipped for now.

## OCR

OCR is used for:

- photos/images
- scanned PDFs

On macOS, OCR requires:

```bash
brew install tesseract poppler
pip install pytesseract pdf2image pillow
