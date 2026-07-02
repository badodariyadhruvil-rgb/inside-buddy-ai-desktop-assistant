import time
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from app.config import CHUNK_OVERLAP, CHUNK_SIZE, DATA_FOLDER, INDEX_PATH
from app.document_reader import SUPPORTED_EXTENSIONS
from app.knowledge_index import build_knowledge_index


class KnowledgeIndexChangeHandler(FileSystemEventHandler):
    def __init__(self, folder_path: str) -> None:
        self.folder_path = folder_path
        self.last_rebuild_time = 0.0

    def should_ignore_event(self, event: FileSystemEvent) -> bool:
        if event.is_directory:
            return True

        changed_path = Path(event.src_path)

        if "storage" in changed_path.parts:
            return True

        if changed_path.name.startswith("."):
            return True

        if changed_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return True

        return False

    def rebuild_index(self) -> None:
        result = build_knowledge_index(
            source_path=self.folder_path,
            source_type="folder",
            output_path=INDEX_PATH,
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )

        print("\nKnowledge index rebuilt.")
        print(f"Files scanned: {result.total_files_scanned}")
        print(f"Supported files: {result.total_supported_files}")
        print(f"Generated chunks: {result.total_chunks}")

    def on_any_event(self, event: FileSystemEvent) -> None:
        if self.should_ignore_event(event):
            return

        current_time = time.time()

        if current_time - self.last_rebuild_time < 1.0:
            return

        self.last_rebuild_time = current_time

        print(f"\nChange detected: {event.src_path}")
        self.rebuild_index()


def start_file_watcher() -> None:
    folder_path = input(f"Enter folder to watch [{DATA_FOLDER}]: ").strip()

    if not folder_path:
        folder_path = DATA_FOLDER

    folder = Path(folder_path)

    if not folder.exists() or not folder.is_dir():
        print(f"Invalid folder: {folder_path}")
        return

    print(f"Watching folder: {folder_path}")
    print("Press Control + C to stop.")

    event_handler = KnowledgeIndexChangeHandler(folder_path=folder_path)
    observer = Observer()
    observer.schedule(event_handler, folder_path, recursive=True)

    event_handler.rebuild_index()

    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("\nFile watcher stopped.")

    observer.join()


if __name__ == "__main__":
    start_file_watcher()
