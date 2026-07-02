# Inside Buddy — Phase 1 Summary

## Phase 1 Goal

Phase 1 builds the local knowledge base foundation for Inside Buddy.

## Completed Capabilities

Inside Buddy can now:

- Read TXT files
- Read Markdown files
- Read PDF files with selectable text
- Read Word .docx files
- Read CSV files
- Read Excel .xlsx files
- Read JSON files
- Read code files
- Read PowerPoint .pptx files
- Scan folders recursively
- Index a single file
- Keep source metadata
- Split documents into chunks
- Save chunks into a local JSON index
- Search the saved index using keywords
- Run continuous terminal search
- Watch folders for file changes
- Run automated tests with pytest

## Important Folders

app/      Main source code
data/     Private test documents, ignored by Git
storage/  Generated knowledge index, ignored by Git
tests/    Automated tests
docs/     Documentation

## How to Run

source .venv/bin/activate
python -m app.main

## How to Run File Watcher

python -m app.file_watcher

## How to Run Tests

python -m pytest

## Known Limitations

- Scanned image PDFs are not supported yet.
- Search is keyword-based, not semantic yet.
- RAG answer generation is not added yet.
- Voice assistant is not added yet.

## Next Phase

Phase 2 will add RAG question answering using embeddings and source citations.
