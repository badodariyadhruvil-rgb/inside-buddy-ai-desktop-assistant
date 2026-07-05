# Super Phase 4 — Document Studio

Super Phase 4 gives Inside Buddy a local document creation engine.

## Goal

Inside Buddy should be able to create useful documents from:

- manual notes,
- selected text files,
- selected folders,
- source-backed snippets from earlier knowledge/search phases.

## Supported output formats

- Markdown `.md`
- Text `.txt`
- HTML `.html`
- JSON `.json`
- CSV `.csv`
- Word `.docx`
- PDF `.pdf`

## Why this matters

Earlier super phases helped Inside Buddy understand, search, answer, and safely act.

This phase lets Inside Buddy produce final usable artifacts such as:

- reports,
- summaries,
- project notes,
- source-backed documents,
- simple Word files,
- simple PDFs,
- structured JSON/CSV outputs.

## Safety design

The engine:

- writes only to an explicit output path,
- creates parent folders when needed,
- does not modify source files,
- preserves source references,
- works offline,
- requires no third-party dependency.

## Main files

### `app/super_phase_4_document_studio.py`

Core implementation.

It contains:

- data models,
- source snippet collection,
- document model builder,
- format renderers,
- DOCX writer,
- PDF writer,
- CLI command logic.

### `scripts/super_phase_4_document_studio.py`

Terminal wrapper.

### `tests/test_super_phase_4_document_studio.py`

Automated tests for all supported formats and CLI commands.

## Commands

Show supported formats:

```bash
python scripts/super_phase_4_document_studio.py formats
