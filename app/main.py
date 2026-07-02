from app.document_reader import read_folder
from app.text_chunker import chunk_loaded_documents


def start_assistant() -> None:
    """
    Start the Inside Buddy assistant.

    For this milestone, the assistant:
    1. scans a folder
    2. reads supported files
    3. safely reports failed files
    4. splits loaded content into RAG-ready chunks
    """
    print("Inside Buddy is starting...")

    folder_path = "data"
    result = read_folder(folder_path)

    chunks = chunk_loaded_documents(
        documents=result.loaded_documents,
        chunk_size=300,
        chunk_overlap=50,
    )

    print(f"\nScanned folder: {folder_path}")
    print(f"Successfully loaded document sections: {len(result.loaded_documents)}")
    print(f"Failed documents: {len(result.failed_documents)}")
    print(f"Generated text chunks: {len(chunks)}")

    for chunk in chunks:
        print(f"\nChunk ID: {chunk.chunk_id}")
        print(f"Source file: {chunk.file_path}")
        print(f"Source location: {chunk.source_label}")
        print(f"Chunk number: {chunk.chunk_index}")
        print("-" * 40)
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