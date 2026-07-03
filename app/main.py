"""
Inside Buddy main application entry point.

This file connects the main terminal menu with:
- Phase 1: Knowledge base indexing
- Phase 4: Document creation
- Phase 5: Document editing
"""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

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


def _get_config_value(name: str, default: Any) -> Any:
    """
    Safely read a value from app.config.

    This keeps main.py stable even if a config value is missing.
    """

    try:
        import app.config as config

        return getattr(config, name, default)
    except Exception:
        return default


def _print_index_summary(summary: Any) -> None:
    """
    Print an indexing summary in a beginner-friendly format.

    The summary may be a dictionary, dataclass, or simple object.
    """

    print("\nIndex Summary")
    print("----------------------------------------")

    if summary is None:
        print("Indexing completed.")
        print("----------------------------------------")
        return

    if is_dataclass(summary):
        summary_data = asdict(summary)
    elif isinstance(summary, dict):
        summary_data = summary
    elif hasattr(summary, "__dict__"):
        summary_data = vars(summary)
    else:
        print(summary)
        print("----------------------------------------")
        return

    for key, value in summary_data.items():
        readable_key = key.replace("_", " ").title()
        print(f"{readable_key}: {value}")

    print("----------------------------------------")


def _build_knowledge_index(source_path: Path) -> Any:
    """
    Build the knowledge index using the existing Phase 1 index function.

    This wrapper tries a few safe call styles because the project evolved
    across phases.
    """

    from app.knowledge_index import build_knowledge_index

    index_path = _get_config_value("INDEX_PATH", Path("storage/knowledge_index.json"))
    chunk_size = _get_config_value("CHUNK_SIZE", 300)
    chunk_overlap = _get_config_value("CHUNK_OVERLAP", 50)

    try:
        return build_knowledge_index(
            source_path=source_path,
            index_path=index_path,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
    except TypeError:
        try:
            return build_knowledge_index(
                source_path=source_path,
                index_path=index_path,
            )
        except TypeError:
            try:
                return build_knowledge_index(source_path)
            except TypeError:
                return build_knowledge_index()


def _load_index_chunks() -> list[Any]:
    """
    Load indexed chunks from storage.
    """

    from app.knowledge_index import load_chunks_from_json

    index_path = _get_config_value("INDEX_PATH", Path("storage/knowledge_index.json"))

    try:
        return load_chunks_from_json(index_path)
    except TypeError:
        return load_chunks_from_json()


def _search_chunks(chunks: list[Any], query: str) -> list[Any]:
    """
    Search indexed chunks using the existing Phase 1 search function.
    """

    from app.search_engine import search_chunks

    top_k = _get_config_value("TOP_K_RESULTS", 5)

    try:
        return search_chunks(chunks=chunks, query=query, top_k=top_k)
    except TypeError:
        try:
            return search_chunks(chunks, query, top_k)
        except TypeError:
            return search_chunks(chunks, query)


def _get_value(item: Any, key: str, default: Any = None) -> Any:
    """
    Read a value from either a dictionary or an object.
    """

    if isinstance(item, dict):
        return item.get(key, default)

    return getattr(item, key, default)


def _result_to_display_text(result: Any) -> str:
    """
    Convert a search result into readable terminal text.
    """

    chunk = _get_value(result, "chunk", result)

    score = _get_value(result, "score", None)
    source_path = (
        _get_value(chunk, "source_path", None)
        or _get_value(chunk, "file_path", None)
        or _get_value(chunk, "source", None)
    )
    chunk_id = _get_value(chunk, "chunk_id", None) or _get_value(chunk, "id", None)
    text = (
        _get_value(chunk, "text", None)
        or _get_value(chunk, "content", None)
        or str(chunk)
    )

    lines = []

    if source_path:
        lines.append(f"Source: {source_path}")

    if chunk_id is not None:
        lines.append(f"Chunk ID: {chunk_id}")

    if score is not None:
        lines.append(f"Score: {score}")

    lines.append("Content:")
    lines.append(str(text)[:1000])

    return "\n".join(lines)


def _print_search_results(results: list[Any]) -> None:
    """
    Print search results after a user query.
    """

    if not results:
        print("\nNo matching results found.")
        return

    print("\nSearch Results")
    print("----------------------------------------")

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print(_result_to_display_text(result))
        print("----------------------------------------")


def run_search_loop() -> None:
    """
    Run the continuous search loop after indexing is complete.
    """

    try:
        chunks = _load_index_chunks()
    except Exception as error:
        print(f"Could not load knowledge index: {error}")
        return

    while True:
        query = input("\nEnter search query, or type 'exit' to stop: ").strip()

        if query.lower() == "exit":
            print("Goodbye.")
            break

        if not query:
            print("Please enter a search query.")
            continue

        try:
            results = _search_chunks(chunks, query)
            _print_search_results(results)
        except Exception as error:
            print(f"Search failed: {error}")


def run_index_folder_mode() -> None:
    """
    Index a folder and then start the search loop.
    """

    default_folder = _get_config_value("DATA_FOLDER", Path("data"))
    folder_input = input(f"Enter folder path to index [{default_folder}]: ").strip()

    folder_path = Path(folder_input) if folder_input else Path(default_folder)

    try:
        summary = _build_knowledge_index(folder_path)
        _print_index_summary(summary)
        run_search_loop()
    except Exception as error:
        print(f"Folder indexing failed: {error}")


def run_index_file_mode() -> None:
    """
    Index a single file and then start the search loop.
    """

    file_input = input("Enter file path to index: ").strip()

    if not file_input:
        print("No file path entered.")
        return

    file_path = Path(file_input)

    try:
        summary = _build_knowledge_index(file_path)
        _print_index_summary(summary)
        run_search_loop()
    except Exception as error:
        print(f"File indexing failed: {error}")


def run_document_creation_menu_safely() -> None:
    """
    Run the Phase 4 document creation menu.
    """

    try:
        from app.document_creation_menu import run_document_creation_menu

        run_document_creation_menu()
    except Exception as error:
        print(f"Document creation menu failed: {error}")


def run_document_editing_menu() -> None:
    """
    Run the Phase 5 document editing menu.

    Word, Excel, and PowerPoint edits create backups automatically.
    PDF merge and split create new output files.
    """

    while True:
        print("\nPhase 5 - Document Editing")
        print("----------------------------------------")
        print("1. Append text to Word document")
        print("2. Replace text in Word document")
        print("3. Remove Word paragraphs containing text")
        print("4. Update Excel cell")
        print("5. Append row to Excel sheet")
        print("6. Add slide to PowerPoint")
        print("7. Merge PDFs")
        print("8. Split PDF pages")
        print("9. Back to main menu")

        choice = input("\nEnter choice 1-9: ").strip()

        try:
            if choice == "1":
                file_path = input("Enter .docx file path: ").strip()
                text = input("Enter text to append: ").strip()

                result = append_text_to_docx(file_path, text)
                print(result.message)

                if result.backup_path:
                    print(f"Backup created: {result.backup_path}")

            elif choice == "2":
                file_path = input("Enter .docx file path: ").strip()
                old_text = input("Enter text to replace: ").strip()
                new_text = input("Enter new text: ").strip()

                result = replace_text_in_docx(file_path, old_text, new_text)
                print(result.message)

                if result.backup_path:
                    print(f"Backup created: {result.backup_path}")

            elif choice == "3":
                file_path = input("Enter .docx file path: ").strip()
                search_text = input("Remove paragraphs containing this text: ").strip()

                result = remove_docx_paragraphs_containing(file_path, search_text)
                print(result.message)

                if result.backup_path:
                    print(f"Backup created: {result.backup_path}")

            elif choice == "4":
                file_path = input("Enter .xlsx file path: ").strip()
                sheet_name = input("Enter sheet name: ").strip()
                cell = input("Enter cell address, for example B2: ").strip()
                value = input("Enter new value: ").strip()

                result = update_excel_cell(file_path, sheet_name, cell, value)
                print(result.message)

                if result.backup_path:
                    print(f"Backup created: {result.backup_path}")

            elif choice == "5":
                file_path = input("Enter .xlsx file path: ").strip()
                sheet_name = input("Enter sheet name: ").strip()
                row_text = input("Enter row values separated by comma: ").strip()

                row_values = [item.strip() for item in row_text.split(",")]

                result = append_excel_row(file_path, sheet_name, row_values)
                print(result.message)

                if result.backup_path:
                    print(f"Backup created: {result.backup_path}")

            elif choice == "6":
                file_path = input("Enter .pptx file path: ").strip()
                title = input("Enter slide title: ").strip()
                content = input("Enter slide content: ").strip()

                result = add_slide_to_pptx(file_path, title, content)
                print(result.message)

                if result.backup_path:
                    print(f"Backup created: {result.backup_path}")

            elif choice == "7":
                pdf_paths_text = input(
                    "Enter PDF paths separated by comma, in merge order: "
                ).strip()
                output_path = input("Enter output PDF path: ").strip()

                pdf_paths = [path.strip() for path in pdf_paths_text.split(",")]

                result = merge_pdfs(pdf_paths, output_path)
                print(result.message)

            elif choice == "8":
                file_path = input("Enter source PDF path: ").strip()
                output_path = input("Enter output PDF path: ").strip()
                start_page = int(input("Enter start page number: ").strip())
                end_page = int(input("Enter end page number: ").strip())

                result = split_pdf_pages(
                    file_path=file_path,
                    output_path=output_path,
                    start_page=start_page,
                    end_page=end_page,
                )
                print(result.message)

            elif choice == "9":
                break

            else:
                print("Invalid choice. Please enter a number from 1 to 9.")

        except Exception as error:
            print(f"Document editing failed: {error}")


def main() -> None:
    """
    Main Inside Buddy menu.
    """

    print("Inside Buddy is starting...")

    while True:
        print("\nChoose mode:")
        print("1. Index a folder")
        print("2. Index a single file")
        print("3. Document creation")
        print("4. Document editing")
        print("5. Exit")

        choice = input("\nEnter choice 1, 2, 3, 4, or 5: ").strip()

        if choice == "1":
            run_index_folder_mode()
        elif choice == "2":
            run_index_file_mode()
        elif choice == "3":
            run_document_creation_menu_safely()
        elif choice == "4":
            run_document_editing_menu()
        elif choice == "5":
            print("Goodbye.")
            break
        else:
            print("Invalid choice. Please enter 1, 2, 3, 4, or 5.")


if __name__ == "__main__":
    main()
