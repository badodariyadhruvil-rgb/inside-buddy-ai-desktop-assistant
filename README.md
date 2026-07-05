# Inside Buddy — AI Desktop Assistant

Inside Buddy is a modular AI-powered desktop assistant built with Python. It is designed to read local files, build a searchable knowledge base, answer questions from documents, create reports, manage files safely, and support future voice-based interaction.

The long-term goal of Inside Buddy is to become a local personal AI assistant that can understand files, search knowledge, help with document work, and safely assist with computer tasks.

---

## Project Vision

Inside Buddy is not just a chatbot.

It is being built as a practical desktop AI assistant that can work with local documents and user-selected folders.

The assistant is designed to:

- read local files
- scan folders recursively
- build a local knowledge index
- answer questions from indexed documents
- cite source information where possible
- create documents and reports
- perform safe file actions
- support desktop UI workflows
- later support voice-based commands

---

## Current Status

| Area | Status |
|---|---|
| Local knowledge base | Completed |
| Multi-format document reading | Completed |
| Recursive folder scanning | Completed |
| Text chunking | Completed |
| Local JSON index | Completed |
| Keyword search | Completed |
| RAG-style question answering | Completed |
| Source metadata tracking | Completed |
| Document creation | Completed |
| PDF generation | Completed |
| Safe file operations | Completed |
| Modern desktop UI foundation | In progress |
| Voice assistant foundation | In progress |
| Advanced UI polishing | Planned |
| Long-term memory | Planned |

---

## Key Features

### Universal File Intake

Inside Buddy can read and process many file formats, including:

- .txt
- .md
- .pdf
- .docx
- .csv
- .xlsx
- .json
- .pptx
- code files such as .py, .js, .ts, .java, .cpp, .c, .h, .html, and .css

### Local Knowledge Base

Inside Buddy creates a local searchable knowledge index from selected files and folders.

It supports:

- single-file indexing
- recursive folder scanning
- source metadata tracking
- text chunking
- local JSON-based storage
- keyword search
- continuous terminal search

### RAG-Style Question Answering

Inside Buddy can search indexed content and answer questions from local documents.

The assistant is designed to retrieve relevant text chunks, answer from available context, avoid unsupported answers, and cite source documents where possible.

### Document Creation

Inside Buddy can create:

- Markdown files
- Text files
- HTML files
- JSON files
- CSV files
- Word documents
- PDF files

### Safe File Operations

Inside Buddy includes a safety-focused file operation layer for finding files, creating folders, copying files, moving files, renaming files, organizing folders, and avoiding destructive actions without confirmation.

### Modern Desktop UI Foundation

Inside Buddy includes a modern desktop UI direction using Python and CustomTkinter.

The UI foundation supports chat-style interaction, document and folder selection, local assistant workflows, file intake connection, and future voice assistant integration.

### Voice Assistant Foundation

Inside Buddy includes early voice assistant support and tests.

The long-term goal is to support speech-to-text, text-to-speech, voice commands, natural conversation, and voice-controlled local file actions.

---

## Architecture Overview

inside-buddy-ai-desktop-assistant/
├── app/                 Core assistant logic
├── scripts/             Command-line tools and desktop launchers
├── tests/               Automated test suite
├── docs/                Project documentation
├── README.md            GitHub portfolio documentation
├── requirements.txt     Python dependencies
└── .gitignore           Private/generated file protection

---

## Tech Stack

- Python
- Pytest
- CustomTkinter
- ReportLab
- Local JSON indexing
- Document parsing
- File system automation
- Modular software architecture

---

## Installation

Clone the repository:

git clone https://github.com/badodariyadhruvil-rgb/inside-buddy-ai-desktop-assistant.git

Go inside the project:

cd inside-buddy-ai-desktop-assistant

Create a virtual environment:

python3 -m venv .venv

Activate the virtual environment:

source .venv/bin/activate

Install dependencies:

pip install -r requirements.txt

---

## Run the Assistant

Run the main assistant module:

python -m app.main

Run the modern desktop UI:

python scripts/inside_buddy_modern_ui.py

Show universal file intake help:

python scripts/universal_file_intake.py -h

Index one file:

python scripts/universal_file_intake.py file README.md

Index one folder:

python scripts/universal_file_intake.py folder docs

Ask a question from indexed knowledge:

python scripts/universal_file_intake.py ask "What is Inside Buddy?"

Run file watcher:

python -m app.file_watcher

---

## Run Tests

Run the full test suite:

pytest

Or:

python -m pytest

Run selected important tests:

pytest tests/test_universal_file_intake.py
pytest tests/test_document_creator.py
pytest tests/test_inside_buddy_modern_ui.py
pytest tests/test_voice_assistant.py

---

## Test Coverage Status

The project includes tests for:

- document reading
- text chunking
- knowledge indexing
- search
- answer engine
- document creation
- PDF generation
- file operations
- safety checks
- image management
- voice assistant foundation
- desktop UI connection
- super phase command workflows

Current test progress:

288 passing tests

---

## Privacy and Safety

The project is designed to avoid uploading private local data.

The following folders are ignored by Git:

- data/
- storage/
- .inside_buddy_data/
- .inside_buddy_memory/
- .inside_buddy_backups/
- reports/

These folders may contain private files, extracted text, generated reports, indexes, or local memory.

---

## Roadmap

Planned improvements include:

- stronger fuzzy question understanding
- better source citations
- improved desktop UI
- voice command workflow
- local memory management
- OCR support
- image duplicate detection
- plugin architecture
- Git integration
- email/calendar assistance
- safer computer automation

---

## Portfolio Highlights

This project demonstrates:

- Python application development
- document AI foundations
- local knowledge base design
- retrieval-style question answering
- desktop app architecture
- test-driven development
- file automation safety
- long-term AI assistant planning

---

## Author

Built by Dhruvil Badodariya as a portfolio project focused on AI assistants, document intelligence, automation, and practical software architecture.