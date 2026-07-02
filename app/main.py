from app.knowledge_index import build_knowledge_index, load_chunks_from_json
from app.search_engine import search_chunks


def start_assistant() -> None:
    """
    Start the Inside Buddy assistant.

    For this milestone, the assistant:
    1. builds a local JSON knowledge index
    2. loads saved chunks
    3. searches the chunks using a keyword query
    4. displays matching source-aware results
    """
    print("Inside Buddy is starting...")

    folder_path = "data"
    index_path = "storage/knowledge_index.json"
    search_query = "robotics"

    result = build_knowledge_index(
        folder_path=folder_path,
        output_path=index_path,
        chunk_size=300,
        chunk_overlap=50,
    )

    saved_chunks = load_chunks_from_json(index_path)

    search_results = search_chunks(
        chunks=saved_chunks,
        query=search_query,
        top_k=5,
    )

    print(f"\nScanned folder: {folder_path}")
    print(f"Index saved to: {result.index_path}")
    print(f"Successfully loaded document sections: {result.total_loaded_sections}")
    print(f"Failed documents: {result.total_failed_documents}")
    print(f"Generated and saved chunks: {result.total_chunks}")
    print(f"Loaded chunks from saved index: {len(saved_chunks)}")

    print(f"\nSearch query: {search_query}")
    print(f"Search results found: {len(search_results)}")

    for search_result in search_results:
        chunk = search_result.chunk

        print("\nSearch Result")
        print("-" * 40)
        print(f"Score: {search_result.score}")
        print(f"Chunk ID: {chunk.chunk_id}")
        print(f"Source file: {chunk.file_path}")
        print(f"File name: {chunk.file_name}")
        print(f"File type: {chunk.file_extension}")
        print(f"Source location: {chunk.source_label}")
        print(f"Chunk number: {chunk.chunk_index}")
        print("\nContent:")
        print(chunk.content)
        print("-" * 40)

    if result.failed_documents:
        print("\nFiles that could not be read:")
        print("-" * 40)

        for failed_document in result.failed_documents:
            print(f"File: {failed_document.file_path}")
            print(f"Error: {failed_document.error}")
            print("-" * 40)


if __name__ == "__main__":
    start_assistant()