from typing import Any

from app.answer_engine import AnswerEngine
from app.config import CHUNK_OVERLAP, CHUNK_SIZE, DATA_FOLDER, INDEX_PATH, TOP_K_RESULTS
from app.knowledge_index import build_knowledge_index, load_chunks_from_json
from app.search_engine import search_chunks


def print_index_summary(result) -> None:
    """
    Print a summary after indexing files or folders.
    """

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
    """
    Print raw search results.

    This is useful for debugging because it shows exactly which chunks
    were found before the answer engine creates the final answer.
    """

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


def convert_search_results_for_answer(search_results) -> list[dict[str, Any]]:
    """
    Convert SearchResult objects into dictionaries that AnswerEngine can use.

    SearchEngine gives us objects.
    AnswerEngine works with dictionaries.
    This function connects both parts cleanly.
    """

    answer_ready_results = []

    for search_result in search_results:
        chunk = search_result.chunk

        answer_ready_results.append(
            {
                "text": chunk.content,
                "source": chunk.file_path,
                "metadata": {
                    "file_name": chunk.file_name,
                    "file_extension": chunk.file_extension,
                    "source_label": chunk.source_label,
                    "chunk_index": chunk.chunk_index,
                    "score": search_result.score,
                },
            }
        )

    return answer_ready_results


def print_answer_result(answer_result: dict[str, Any]) -> None:
    """
    Print final answer, answer mode, API status, usage, and citations.
    """

    print("\nAnswer")
    print("-" * 40)
    print(answer_result["answer"])

    print("\nAnswer mode")
    print("-" * 40)
    print(answer_result.get("answer_mode", "unknown"))

    api_status = answer_result.get("llm_status", "")
    llm_error = answer_result.get("llm_error", "")
    llm_usage = answer_result.get("llm_usage", {})
    llm_rate_limits = answer_result.get("llm_rate_limits", {})

    if api_status:
        print("\nAPI status")
        print("-" * 40)
        print(api_status)

    if llm_error:
        print("\nAPI error")
        print("-" * 40)
        print(llm_error)

    if llm_usage:
        print("\nGroq usage estimate")
        print("-" * 40)
        print(f"Date: {llm_usage.get('date')}")
        print(f"Tokens used today: {llm_usage.get('tokens_used')}")
        print(f"Daily token limit estimate: {llm_usage.get('daily_token_limit')}")
        print(f"Remaining tokens estimate: {llm_usage.get('remaining_tokens')}")
        print(f"Usage percent: {llm_usage.get('usage_percent')}%")

        warning_message = llm_usage.get("warning_message")

        if warning_message:
            print(f"Warning: {warning_message}")

    if llm_rate_limits:
        print("\nGroq rate-limit headers")
        print("-" * 40)

        for header_name, header_value in llm_rate_limits.items():
            print(f"{header_name}: {header_value}")

    print("\nSources")
    print("-" * 40)

    citations = answer_result.get("citations", [])
    sources = answer_result.get("sources", [])

    if citations:
        for source_number, citation in enumerate(citations, start=1):
            print(f"{source_number}. {citation}")
    elif sources:
        for source_number, source in enumerate(sources, start=1):
            print(f"{source_number}. {source}")
    else:
        print("No sources found.")

    print("-" * 40)


def choose_index_source() -> tuple[str, str]:
    """
    Ask user whether to index a folder, a single file, or exit.
    """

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
    """
    Start the question-answering loop.

    This supports:
    - local document search
    - raw search result display
    - clean extractive answers
    - Groq LLM answers
    - fallback when Groq fails
    - API usage display
    """

    saved_chunks = load_chunks_from_json(INDEX_PATH)

    answer_engine = AnswerEngine(
        max_context_chunks=3,
        max_chunk_characters=700,
        max_context_characters=3500,
        use_llm=True,
    )

    while True:
        query = input("\nEnter question, or type 'exit' to stop: ").strip()

        if query.lower() in {"exit", "quit", "q"}:
            print("Goodbye.")
            break

        if not query:
            print("Question cannot be empty.")
            continue

        search_results = search_chunks(
            chunks=saved_chunks,
            query=query,
            top_k=TOP_K_RESULTS,
        )

        print(f"\nQuestion: {query}")

        print_search_results(search_results)

        answer_ready_results = convert_search_results_for_answer(search_results)

        answer_result = answer_engine.answer_question(
            question=query,
            search_results=answer_ready_results,
        )

        print_answer_result(answer_result)


def start_assistant() -> None:
    """
    Start Inside Buddy.
    """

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
            print("\nNo chunks were created, so question answering cannot start.")
            return

        search_loop()

    except Exception as error:
        print(f"\nError: {error}")


if __name__ == "__main__":
    start_assistant()