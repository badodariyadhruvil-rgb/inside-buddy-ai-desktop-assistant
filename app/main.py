from app.document_reader import read_folder


def start_assistant() -> None:
    """
    Start the Inside Buddy assistant.

    For this milestone, the assistant scans a folder recursively
    and reads all supported files inside it.
    """
    print("Inside Buddy is starting...")

    folder_path = "data"
    loaded_documents = read_folder(folder_path)

    print(f"\nScanned folder: {folder_path}")
    print(f"Supported documents found: {len(loaded_documents)}")

    for document in loaded_documents:
        print(f"\nReading file: {document.file_path}")
        print("-" * 40)
        print(document.content)
        print("-" * 40)


if __name__ == "__main__":
    start_assistant()