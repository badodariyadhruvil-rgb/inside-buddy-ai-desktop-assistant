from app.document_reader import read_folder


def start_assistant() -> None:
    """
    Start the Inside Buddy assistant.

    For this milestone, the assistant scans a folder recursively,
    reads all supported files, and prints source metadata.
    """
    print("Inside Buddy is starting...")

    folder_path = "data"
    result = read_folder(folder_path)

    print(f"\nScanned folder: {folder_path}")
    print(f"Successfully loaded document sections: {len(result.loaded_documents)}")
    print(f"Failed documents: {len(result.failed_documents)}")

    for document in result.loaded_documents:
        print(f"\nSource file: {document.file_path}")
        print(f"File name: {document.file_name}")
        print(f"File type: {document.file_extension}")
        print(f"Source location: {document.source_label}")
        print("-" * 40)
        print(document.content)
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