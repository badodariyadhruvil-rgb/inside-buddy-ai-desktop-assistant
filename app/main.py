from app.config import CHUNK_OVERLAP, CHUNK_SIZE, DATA_FOLDER, INDEX_PATH, TOP_K_RESULTS
from app.knowledge_index import build_knowledge_index, load_chunks_from_json
from app.search_engine import search_chunks


def print_index_summary(result) -> None:
    print("\nIndex Summary")
    print("-" * 40)
    print(f"Source type: {result.source_type}")
    print(f"Source path: {result.source_path}")
    print(f"Index path: {result.index_path}")
    print(f"Files scanned: {result.total_files_scanned}")
    print(f"Supported files: {result.total_supported_files}")
    print(f"Unsupported files ignored: {result.total_unsupported_files}")
    print(f"Loaded document sections: {result.total_loaded_sections}")
    print(f"Failed documents: {result.total_failed_documents}")
    print(f"Generated chunks: {result.total_chunks}")
    print("-" * 40)


def print_search_results(search_results) -> None:
    print(f"\nSearch results found: {len(search_results)}")

    if not search_results:
        print("No matching chunks found.")
        return

    for result_number, search_result in enumerate(search_results, start=1):
        chunk = search_result.chunk

        print(f"\nResult {result_number}")
        print("-" * 40)
        print(f"Score: {search_result.score}")
        print(f"Source file: {chunk.file_path}")
        print(f"File name: {chunk.file_name}")
        print(f"File type: {chunk.file_extension}")
        print(f"Source location: {chunk.source_label}")
        print(f"Chunk number: {chunk.chunk_index}")
        print("\nContent:")
        print(chunk.content)
        print("-" * 40)


def choose_index_source() -> tuple[str, str]:
    print("\nChoose indexing mode:")
    print("1. Index a folder")
    print("2. Index a single file")
    print("3. Exit")

    choice = input("\nEnter choice 1, 2, or 3: ").strip()

    if choice == "1":
        folder_path = input(f"Enter folder path to index [{DATA_FOLDER}]: ").strip()

        if not folder_path:
            folder_path = DATA_FOLDER

        return folder_path, "folder"

    if choice == "2":
        file_path = input("Enter file path to index: ").strip()

        if not file_path:
            raise ValueError("File path cannot be empty.")

        return file_path, "file"

    if choice == "3":
        return "", "exit"

    raise ValueError("Invalid choice. Please enter 1, 2, or 3.")


def search_loop() -> None:
    saved_chunks = load_chunks_from_json(INDEX_PATH)

    while True:
        query = input("\nEnter search query, or type 'exit' to stop: ").strip()

        if query.lower() in {"exit", "quit", "q"}:
            print("Goodbye.")
            break

        if not query:
            print("Search query cannot be empty.")
            continue

        search_results = search_chunks(
            chunks=saved_chunks,
            query=query,
            top_k=TOP_K_RESULTS,
        )

        print(f"\nSearch query: {query}")
        print_search_results(search_results)


def start_assistant() -> None:
    print("Inside Buddy is starting...")

    try:
        source_path, source_type = choose_index_source()

        if source_type == "exit":
            print("Goodbye.")
            return

        result = build_knowledge_index(
            source_path=source_path,
            source_type=source_type,
            output_path=INDEX_PATH,
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )

        print_index_summary(result)

        if result.failed_documents:
            print("\nFiles that could not be read:")
            print("-" * 40)

            for failed_document in result.failed_documents:
                print(f"File: {failed_document.file_path}")
                print(f"Error: {failed_document.error}")
                print("-" * 40)

        if result.total_chunks == 0:
            print("\nNo chunks were created, so search cannot start.")
            return

        search_loop()

    except Exception as error:
        print(f"\nError: {error}")


if __name__ == "__main__":
    start_assistant()
