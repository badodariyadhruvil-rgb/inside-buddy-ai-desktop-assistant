from app.knowledge_index import build_knowledge_index, load_chunks_from_json


def start_assistant() -> None:
    """
    Start the Inside Buddy assistant.

    For this milestone, the assistant:
    1. scans the data folder
    2. reads supported files
    3. chunks the extracted text
    4. saves chunks into a local JSON knowledge index
    5. loads the saved index back for verification
    """
    print("Inside Buddy is starting...")

    folder_path = "data"
    index_path = "storage/knowledge_index.json"

    result = build_knowledge_index(
        folder_path=folder_path,
        output_path=index_path,
        chunk_size=300,
        chunk_overlap=50,
    )

    saved_chunks = load_chunks_from_json(index_path)

    print(f"\nScanned folder: {folder_path}")
    print(f"Index saved to: {result.index_path}")
    print(f"Successfully loaded document sections: {result.total_loaded_sections}")
    print(f"Failed documents: {result.total_failed_documents}")
    print(f"Generated and saved chunks: {result.total_chunks}")
    print(f"Loaded chunks from saved index: {len(saved_chunks)}")

    print("\nPreview of saved chunks:")
    print("-" * 40)

    for chunk in saved_chunks[:3]:
        print(f"Chunk ID: {chunk.chunk_id}")
        print(f"Source file: {chunk.file_path}")
        print(f"Source location: {chunk.source_label}")
        print(f"Content preview: {chunk.content[:150]}...")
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