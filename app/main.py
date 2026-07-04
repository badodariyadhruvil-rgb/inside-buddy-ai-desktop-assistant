"""
Inside Buddy main application entry point.

This file connects the main terminal menu with:
- Phase 1: Knowledge base indexing
- Phase 4: Document creation
- Phase 5: Document editing
- Phase 6: Image management
"""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
import sys
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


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


def run_image_management_menu() -> None:
    """
    Run the Phase 6 image management menu.

    This connects:
    - duplicate scanning
    - safe cleanup
    - safe organization
    - OCR
    - image search
    """

    while True:
        print("\nPhase 6 - Image Management")
        print("----------------------------------------")
        print("1. Scan image duplicates")
        print("2. Create duplicate cleanup plan")
        print("3. Apply duplicate cleanup")
        print("4. Restore duplicate cleanup from manifest")
        print("5. Organize images safely")
        print("6. Restore organized images from manifest")
        print("7. Read text from image or folder using OCR")
        print("8. Search images")
        print("9. Back to main menu")

        choice = input("\nEnter choice 1-9: ").strip()

        try:
            if choice == "1":
                from app.image_manager import (
                    create_image_duplicate_report,
                    format_report_markdown,
                    save_report_markdown,
                )

                folder = input("Enter image folder path: ").strip()
                output = input(
                    "Enter report path [reports/image_duplicate_report.md]: "
                ).strip()

                report = create_image_duplicate_report(folder)
                print(format_report_markdown(report))

                saved_path = save_report_markdown(
                    report=report,
                    output_path=output or "reports/image_duplicate_report.md",
                )

                print(f"Report saved to: {saved_path}")

            elif choice == "2":
                from app.image_cleanup import (
                    create_cleanup_plan_from_folder,
                    format_cleanup_plan_markdown,
                    save_cleanup_plan_markdown,
                )

                folder = input("Enter image folder path: ").strip()
                include_near = input(
                    "Include near duplicates? Type yes or no [no]: "
                ).strip()
                output = input(
                    "Enter plan path [reports/image_cleanup_plan.md]: "
                ).strip()

                plan = create_cleanup_plan_from_folder(
                    folder=folder,
                    include_near_duplicates=include_near.lower() == "yes",
                )

                print(format_cleanup_plan_markdown(plan))

                saved_path = save_cleanup_plan_markdown(
                    plan=plan,
                    output_path=output or "reports/image_cleanup_plan.md",
                )

                print(f"Cleanup plan saved to: {saved_path}")
                print("No files were moved. This was only a dry run.")

            elif choice == "3":
                from app.image_cleanup import (
                    create_cleanup_plan_from_folder,
                    execute_cleanup_plan,
                    format_cleanup_plan_markdown,
                )

                folder = input("Enter image folder path: ").strip()
                include_near = input(
                    "Include near duplicates? Type yes or no [no]: "
                ).strip()
                confirm = input(
                    "Type APPLY to move duplicate candidates to backup: "
                ).strip()

                if confirm != "APPLY":
                    print("Cleanup cancelled. Nothing was moved.")
                    continue

                plan = create_cleanup_plan_from_folder(
                    folder=folder,
                    include_near_duplicates=include_near.lower() == "yes",
                )

                print(format_cleanup_plan_markdown(plan))

                execution = execute_cleanup_plan(
                    plan=plan,
                    confirm=True,
                )

                print(f"Moved images to backup: {execution.moved_count}")
                print(f"Backup folder: {execution.backup_folder}")
                print(f"Restore manifest: {execution.manifest_path}")

            elif choice == "4":
                from app.image_cleanup import restore_from_manifest

                manifest_path = input("Enter duplicate cleanup manifest path: ").strip()
                confirm = input("Type RESTORE to restore files: ").strip()

                if confirm != "RESTORE":
                    print("Restore cancelled. Nothing was moved.")
                    continue

                result = restore_from_manifest(
                    manifest_path=manifest_path,
                    confirm=True,
                )

                print(f"Restored images: {result.restored_count}")
                print(f"Manifest used: {result.manifest_path}")

            elif choice == "5":
                from app.image_organizer import (
                    build_image_organization_plan,
                    execute_image_organization_plan,
                    format_image_organization_plan_markdown,
                    save_image_organization_plan_markdown,
                )

                folder = input("Enter image folder path: ").strip()
                destination = input(
                    "Enter destination folder [source/organized_images]: "
                ).strip()
                strategy = input(
                    "Strategy: date, extension, or date_extension [date]: "
                ).strip()
                apply_choice = input(
                    "Type APPLY to move images, or press Enter for dry run: "
                ).strip()

                plan = build_image_organization_plan(
                    source_folder=folder,
                    destination_root=destination or None,
                    strategy=strategy or "date",
                )

                print(format_image_organization_plan_markdown(plan))

                saved_path = save_image_organization_plan_markdown(plan)
                print(f"Organization plan saved to: {saved_path}")

                if apply_choice != "APPLY":
                    print("Dry run only. No files were moved.")
                    continue

                execution = execute_image_organization_plan(
                    plan=plan,
                    confirm=True,
                )

                print(f"Moved images: {execution.moved_count}")
                print(f"Destination root: {execution.destination_root}")
                print(f"Restore manifest: {execution.manifest_path}")

            elif choice == "6":
                from app.image_organizer import restore_image_organization_from_manifest

                manifest_path = input("Enter organization manifest path: ").strip()
                confirm = input("Type RESTORE to restore organized images: ").strip()

                if confirm != "RESTORE":
                    print("Restore cancelled. Nothing was moved.")
                    continue

                result = restore_image_organization_from_manifest(
                    manifest_path=manifest_path,
                    confirm=True,
                )

                print(f"Restored images: {result.restored_count}")
                print(f"Manifest used: {result.manifest_path}")

            elif choice == "7":
                from app.image_ocr import (
                    extract_text_from_folder,
                    extract_text_from_image,
                    format_ocr_results_markdown,
                    save_ocr_results_markdown,
                )

                path_text = input("Enter image file or folder path: ").strip()
                language = input("OCR language [eng]: ").strip() or "eng"
                output = input("Enter OCR report path [reports/image_ocr_report.md]: ").strip()

                path = Path(path_text)

                if path.is_dir():
                    results = extract_text_from_folder(
                        folder=path,
                        language=language,
                        allow_missing_engine=True,
                    )
                else:
                    results = [
                        extract_text_from_image(
                            image_path=path,
                            language=language,
                            allow_missing_engine=True,
                        )
                    ]

                print(format_ocr_results_markdown(results))

                saved_path = save_ocr_results_markdown(
                    results=results,
                    output_path=output or "reports/image_ocr_report.md",
                )

                print(f"OCR report saved to: {saved_path}")

            elif choice == "8":
                from app.image_search import (
                    format_image_search_results_markdown,
                    save_image_search_results_markdown,
                    search_images,
                )

                folder = input("Enter image folder path: ").strip()
                query = input("Enter search query: ").strip()
                include_ocr = input("Include OCR text search? yes/no [no]: ").strip()
                output = input(
                    "Enter search report path [reports/image_search_results.md]: "
                ).strip()

                results = search_images(
                    folder=folder,
                    query=query,
                    include_ocr=include_ocr.lower() == "yes",
                )

                print(format_image_search_results_markdown(results, query=query))

                saved_path = save_image_search_results_markdown(
                    results=results,
                    query=query,
                    output_path=output or "reports/image_search_results.md",
                )

                print(f"Search report saved to: {saved_path}")

            elif choice == "9":
                break

            else:
                print("Invalid choice. Please enter a number from 1 to 9.")

        except Exception as error:
            print(f"Image management failed: {error}")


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
        print("5. Image management")
        print("6. Exit")

        choice = input("\nEnter choice 1, 2, 3, 4, 5, or 6: ").strip()

        if choice == "1":
            run_index_folder_mode()
        elif choice == "2":
            run_index_file_mode()
        elif choice == "3":
            run_document_creation_menu_safely()
        elif choice == "4":
            run_document_editing_menu()
        elif choice == "5":
            run_image_management_menu()
        elif choice == "6":
            print("Goodbye.")
            break
        else:
            print("Invalid choice. Please enter 1, 2, 3, 4, 5, or 6.")


if __name__ == "__main__":
    main()


def open_phase7_computer_automation_from_main() -> None:
    """Open Phase 7 computer automation menu from the main app."""
    from app.computer_automation_menu import run_computer_automation_menu

    project_root = Path(__file__).resolve().parents[1]
    run_computer_automation_menu(project_root=project_root)
