# Inside Buddy

Inside Buddy is a personal AI desktop assistant project.

## Current Status

Phase 1: Local Knowledge Base foundation.

## Features

- Multi-format document reading
- Recursive folder scanning
- Single-file indexing
- Source metadata tracking
- Text chunking
- Local JSON knowledge index
- Keyword search
- Continuous terminal search
- File change watcher
- Automated tests

## Supported File Types

- .txt
- .md
- .pdf
- .docx
- .csv
- .xlsx
- .json
- .pptx
- code files such as .py, .js, .ts, .java, .cpp, .c, .h, .html, .css

## Run the Assistant

source .venv/bin/activate
python -m app.main

## Run File Watcher

python -m app.file_watcher

## Run Tests

python -m pytest

## Privacy Note

The data/ and storage/ folders are ignored by Git because they may contain private documents and extracted text.
