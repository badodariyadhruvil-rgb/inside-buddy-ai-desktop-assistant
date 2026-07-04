#!/usr/bin/env python3
"""Inside Buddy desktop app for Phase 13-20.

Run from project root:

    python scripts/inside_buddy_desktop.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText

from app.desktop_sprint import (
    DesktopDiagnostics,
    DesktopSprintError,
    FileManagerService,
    LocalSearchIndex,
    MemoryStore,
    SprintSettings,
    VoiceCommandService,
    create_launcher_files,
    phase_completion_summary,
    safe_log,
)


class InsideBuddyDesktopApp:
    """Phase 13-20 tab-based desktop interface."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Inside Buddy - Phase 13-20 Desktop Sprint")
        self.root.geometry("1120x760")
        self.root.minsize(980, 650)

        self.settings_store = SprintSettings()
        self.settings = self.settings_store.load()

        self.memory_store = MemoryStore()
        self.search_index = LocalSearchIndex()
        self.file_service = FileManagerService()
        self.voice_service = VoiceCommandService()
        self.diagnostics = DesktopDiagnostics(PROJECT_ROOT)

        self.file_results: List[Dict[str, Any]] = []

        self.status_var = tk.StringVar(value="Ready")
        self.assistant_name_var = tk.StringVar(
            value=str(self.settings.get("assistant_name", "Inside Buddy"))
        )
        self.speak_var = tk.BooleanVar(value=bool(self.settings.get("speak_responses", False)))
        self.safe_mode_var = tk.BooleanVar(value=bool(self.settings.get("safe_mode", True)))

        self._build_style()
        self._build_layout()
        self._log_dashboard("Inside Buddy Phase 13-20 desktop app started.")

    def _build_style(self) -> None:
        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("Title.TLabel", font=("Helvetica", 20, "bold"))
        style.configure("Subtitle.TLabel", font=("Helvetica", 12))
        style.configure("Section.TLabel", font=("Helvetica", 14, "bold"))
        style.configure("Status.TLabel", font=("Helvetica", 11))

    def _build_layout(self) -> None:
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 10))

        ttk.Label(header, text="Inside Buddy", style="Title.TLabel").pack(side="left")
        ttk.Label(
            header,
            text="Phase 13-20 Desktop Sprint",
            style="Subtitle.TLabel",
        ).pack(side="left", padx=16)
        ttk.Label(header, textvariable=self.status_var, style="Status.TLabel").pack(side="right")

        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill="both", expand=True)

        self._build_dashboard_tab()
        self._build_chat_tab()
        self._build_documents_tab()
        self._build_files_tab()
        self._build_voice_tab()
        self._build_memory_settings_tab()
        self._build_diagnostics_tab()

    def _new_tab(self, title: str) -> ttk.Frame:
        frame = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(frame, text=title)
        return frame

    def _build_dashboard_tab(self) -> None:
        frame = self._new_tab("Dashboard")

        ttk.Label(frame, text="Desktop Mission Control", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            frame,
            text=(
                "This is the upgraded Phase 13-20 desktop layer. "
                "Use the tabs to chat with indexed files, manage files safely, run voice-style "
                "commands, edit memory, and check project health."
            ),
            wraplength=980,
        ).pack(anchor="w", pady=(4, 12))

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(0, 10))

        ttk.Button(buttons, text="Run Diagnostics", command=self.run_diagnostics).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(buttons, text="Create Mac Launchers", command=self.create_launchers).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(buttons, text="Run Desktop Tests", command=self.run_desktop_tests).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(buttons, text="Open Project Folder", command=self.open_project_folder).pack(
            side="left",
        )

        ttk.Label(frame, text="Phase 13-20 Achievements", style="Section.TLabel").pack(
            anchor="w",
            pady=(8, 4),
        )

        self.achievement_box = ScrolledText(frame, height=10, wrap="word")
        self.achievement_box.pack(fill="x", pady=(0, 12))
        self.achievement_box.insert("end", "\n".join(phase_completion_summary()))
        self.achievement_box.configure(state="disabled")

        ttk.Label(frame, text="Activity Log", style="Section.TLabel").pack(anchor="w", pady=(8, 4))

        self.dashboard_log = ScrolledText(frame, height=16, wrap="word")
        self.dashboard_log.pack(fill="both", expand=True)

    def _build_chat_tab(self) -> None:
        frame = self._new_tab("Chat")

        ttk.Label(frame, text="Local Chat", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            frame,
            text="Ask questions from the currently indexed local text files.",
            wraplength=980,
        ).pack(anchor="w", pady=(4, 8))

        self.chat_output = ScrolledText(frame, height=24, wrap="word")
        self.chat_output.pack(fill="both", expand=True, pady=(0, 8))
        self.chat_output.insert(
            "end",
            "Inside Buddy: Build an index in the Documents tab, then ask me about your files.\n",
        )
        self.chat_output.configure(state="disabled")

        row = ttk.Frame(frame)
        row.pack(fill="x")

        self.chat_entry = ttk.Entry(row)
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.chat_entry.bind("<Return>", lambda _event: self.send_chat_message())

        ttk.Button(row, text="Send", command=self.send_chat_message).pack(side="left")

    def _build_documents_tab(self) -> None:
        frame = self._new_tab("Documents")

        ttk.Label(frame, text="Local Document Search", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            frame,
            text=(
                "This tab builds a fast local index for text-like files such as TXT, Markdown, "
                "CSV, JSON, Python, HTML, CSS, JS, YAML, and logs."
            ),
            wraplength=980,
        ).pack(anchor="w", pady=(4, 8))

        folder_row = ttk.Frame(frame)
        folder_row.pack(fill="x", pady=(0, 8))

        self.document_folder_var = tk.StringVar(
            value=str(self.settings.get("last_document_folder", ""))
        )

        ttk.Entry(folder_row, textvariable=self.document_folder_var).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8),
        )
        ttk.Button(folder_row, text="Choose Folder", command=self.choose_document_folder).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(folder_row, text="Build Index", command=self.build_document_index).pack(
            side="left",
        )

        search_row = ttk.Frame(frame)
        search_row.pack(fill="x", pady=(0, 8))

        self.document_query_var = tk.StringVar()

        ttk.Entry(search_row, textvariable=self.document_query_var).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8),
        )
        ttk.Button(search_row, text="Search", command=self.search_documents).pack(side="left")

        self.document_output = ScrolledText(frame, height=28, wrap="word")
        self.document_output.pack(fill="both", expand=True)

    def _build_files_tab(self) -> None:
        frame = self._new_tab("Files")

        ttk.Label(frame, text="Safe File Manager", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            frame,
            text=(
                "Search files, create folders, preview automatic organization, and open selected "
                "files in Finder."
            ),
            wraplength=980,
        ).pack(anchor="w", pady=(4, 8))

        folder_row = ttk.Frame(frame)
        folder_row.pack(fill="x", pady=(0, 8))

        self.file_folder_var = tk.StringVar(value=str(self.settings.get("last_file_folder", "")))

        ttk.Entry(folder_row, textvariable=self.file_folder_var).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8),
        )
        ttk.Button(folder_row, text="Choose Folder", command=self.choose_file_folder).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(folder_row, text="Open Folder", command=self.open_selected_file_folder).pack(
            side="left",
        )

        actions = ttk.Frame(frame)
        actions.pack(fill="x", pady=(0, 8))

        self.file_pattern_var = tk.StringVar(value="*")

        ttk.Entry(actions, textvariable=self.file_pattern_var, width=30).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(actions, text="Search Files", command=self.search_files).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(actions, text="Create Folder", command=self.create_folder).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(actions, text="Preview Organization", command=self.preview_organization).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(actions, text="Open Selected", command=self.open_selected_file).pack(
            side="left",
        )

        columns = ("name", "extension", "size", "path")

        self.file_tree = ttk.Treeview(frame, columns=columns, show="headings", height=18)
        self.file_tree.heading("name", text="Name")
        self.file_tree.heading("extension", text="Ext")
        self.file_tree.heading("size", text="Size")
        self.file_tree.heading("path", text="Path")
        self.file_tree.column("name", width=240)
        self.file_tree.column("extension", width=70)
        self.file_tree.column("size", width=90)
        self.file_tree.column("path", width=620)
        self.file_tree.pack(fill="both", expand=True, pady=(0, 8))

        self.file_output = ScrolledText(frame, height=7, wrap="word")
        self.file_output.pack(fill="x")

    def _build_voice_tab(self) -> None:
        frame = self._new_tab("Voice")

        ttk.Label(frame, text="Voice-Style Commands", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            frame,
            text=(
                "This phase uses typed voice-style commands and optional macOS speech output. "
                "Microphone wake-word mode can be added later."
            ),
            wraplength=980,
        ).pack(anchor="w", pady=(4, 8))

        command_row = ttk.Frame(frame)
        command_row.pack(fill="x", pady=(0, 8))

        self.voice_command_var = tk.StringVar()

        ttk.Entry(command_row, textvariable=self.voice_command_var).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8),
        )
        ttk.Button(command_row, text="Run Command", command=self.run_voice_command).pack(
            side="left",
        )

        ttk.Checkbutton(
            frame,
            text="Speak responses with macOS voice",
            variable=self.speak_var,
            command=self.save_settings_from_ui,
        ).pack(anchor="w", pady=(0, 8))

        ttk.Button(frame, text="Show Command Examples", command=self.show_voice_help).pack(
            anchor="w",
            pady=(0, 8),
        )

        self.voice_output = ScrolledText(frame, height=26, wrap="word")
        self.voice_output.pack(fill="both", expand=True)

    def _build_memory_settings_tab(self) -> None:
        frame = self._new_tab("Memory & Settings")

        settings_frame = ttk.LabelFrame(frame, text="Settings", padding=10)
        settings_frame.pack(fill="x", pady=(0, 12))

        ttk.Label(settings_frame, text="Assistant name").grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, 8),
            pady=4,
        )
        ttk.Entry(settings_frame, textvariable=self.assistant_name_var, width=32).grid(
            row=0,
            column=1,
            sticky="w",
            pady=4,
        )
        ttk.Checkbutton(settings_frame, text="Safe mode", variable=self.safe_mode_var).grid(
            row=1,
            column=1,
            sticky="w",
            pady=4,
        )
        ttk.Button(settings_frame, text="Save Settings", command=self.save_settings_from_ui).grid(
            row=2,
            column=1,
            sticky="w",
            pady=4,
        )

        memory_frame = ttk.LabelFrame(frame, text="Editable Desktop Memory", padding=10)
        memory_frame.pack(fill="both", expand=True)

        form = ttk.Frame(memory_frame)
        form.pack(fill="x", pady=(0, 8))

        self.memory_key_var = tk.StringVar()
        self.memory_value_var = tk.StringVar()

        ttk.Label(form, text="Key").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.memory_key_var, width=30).grid(
            row=0,
            column=1,
            padx=8,
            sticky="w",
        )
        ttk.Label(form, text="Value").grid(row=0, column=2, sticky="w")
        ttk.Entry(form, textvariable=self.memory_value_var, width=60).grid(
            row=0,
            column=3,
            padx=8,
            sticky="we",
        )
        ttk.Button(form, text="Add / Update", command=self.add_memory).grid(
            row=0,
            column=4,
            padx=(8, 0),
        )
        ttk.Button(form, text="Delete Key", command=self.delete_memory).grid(
            row=0,
            column=5,
            padx=(8, 0),
        )

        form.columnconfigure(3, weight=1)

        self.memory_output = ScrolledText(memory_frame, height=20, wrap="word")
        self.memory_output.pack(fill="both", expand=True)

        ttk.Button(memory_frame, text="Refresh Memory", command=self.refresh_memory).pack(
            anchor="w",
            pady=(8, 0),
        )

        self.refresh_memory()

    def _build_diagnostics_tab(self) -> None:
        frame = self._new_tab("Diagnostics")

        ttk.Label(frame, text="Project Diagnostics", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            frame,
            text="Run health checks for the Phase 13-20 desktop sprint.",
            wraplength=980,
        ).pack(anchor="w", pady=(4, 8))

        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(0, 8))

        ttk.Button(row, text="Run", command=self.run_diagnostics).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Export Report", command=self.export_diagnostics).pack(side="left")

        self.diagnostics_output = ScrolledText(frame, height=30, wrap="word")
        self.diagnostics_output.pack(fill="both", expand=True)

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)
        self.root.update_idletasks()

    def _log_dashboard(self, message: str) -> None:
        self.dashboard_log.configure(state="normal")
        self.dashboard_log.insert("end", f"{message}\n")
        self.dashboard_log.see("end")
        self.dashboard_log.configure(state="disabled")
        safe_log(message)

    def _replace_text(self, box: ScrolledText, text: str) -> None:
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("end", text)

    def send_chat_message(self) -> None:
        question = self.chat_entry.get().strip()

        if not question:
            return

        self.chat_entry.delete(0, "end")

        answer = self.search_index.answer(question)

        self.chat_output.configure(state="normal")
        self.chat_output.insert("end", f"\nYou: {question}\n")
        self.chat_output.insert("end", f"Inside Buddy: {answer}\n")
        self.chat_output.see("end")
        self.chat_output.configure(state="disabled")

        if self.speak_var.get():
            self.voice_service.speak(answer[:400])

        self._set_status("Chat response ready")

    def choose_document_folder(self) -> None:
        folder = filedialog.askdirectory(
            initialdir=self.document_folder_var.get() or str(PROJECT_ROOT),
        )

        if folder:
            self.document_folder_var.set(folder)
            self.settings_store.update(last_document_folder=folder)

    def build_document_index(self) -> None:
        folder = self.document_folder_var.get().strip()

        if not folder:
            messagebox.showwarning("Choose folder", "Please choose a document folder first.")
            return

        try:
            self._set_status("Building index...")
            stats = self.search_index.build(folder, recursive=True)

            output = (
                "Index built successfully.\n\n"
                f"Folder: {stats['folder']}\n"
                f"Documents indexed: {stats['documents']}\n"
                f"Files scanned: {stats['scanned']}\n"
                f"Files skipped: {stats['skipped']}\n"
            )

            self._replace_text(self.document_output, output)
            self._log_dashboard(f"Document index built for {folder}")
            self._set_status("Document index ready")

        except DesktopSprintError as exc:
            messagebox.showerror("Index error", str(exc))
            self._set_status("Index failed")

    def search_documents(self) -> None:
        query = self.document_query_var.get().strip()

        if not query:
            messagebox.showwarning("Search query", "Please type a search query.")
            return

        results = self.search_index.search(query, limit=10)

        if not results:
            self._replace_text(self.document_output, "No matching indexed text files found.")
            return

        lines = [f"Results for: {query}", ""]

        for index, item in enumerate(results, start=1):
            lines.append(f"{index}. {item['title']} | score={item['score']}")
            lines.append(f"Path: {item['path']}")
            lines.append(f"Snippet: {item['snippet']}")
            lines.append("")

        self._replace_text(self.document_output, "\n".join(lines))
        self._set_status("Document search complete")

    def choose_file_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.file_folder_var.get() or str(PROJECT_ROOT))

        if folder:
            self.file_folder_var.set(folder)
            self.settings_store.update(last_file_folder=folder)

    def open_selected_file_folder(self) -> None:
        folder = self.file_folder_var.get().strip()

        if not folder:
            return

        try:
            self.file_service.open_in_finder(folder)
        except DesktopSprintError as exc:
            messagebox.showerror("Open folder error", str(exc))

    def search_files(self) -> None:
        folder = self.file_folder_var.get().strip()
        pattern = self.file_pattern_var.get().strip() or "*"

        if not folder:
            messagebox.showwarning("Choose folder", "Please choose a file folder first.")
            return

        try:
            self.file_results = self.file_service.search_files(folder, pattern, limit=100)
        except DesktopSprintError as exc:
            messagebox.showerror("File search error", str(exc))
            return

        for item in self.file_tree.get_children():
            self.file_tree.delete(item)

        for index, result in enumerate(self.file_results):
            self.file_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    result["name"],
                    result["extension"],
                    result["size_bytes"],
                    result["path"],
                ),
            )

        self._replace_text(self.file_output, f"Found {len(self.file_results)} files.")
        self._set_status("File search complete")

    def create_folder(self) -> None:
        folder = self.file_folder_var.get().strip()

        if not folder:
            messagebox.showwarning("Choose folder", "Please choose a parent folder first.")
            return

        name = simpledialog.askstring("Create folder", "New folder name:")

        if not name:
            return

        try:
            target = self.file_service.create_folder(folder, name)
            self._replace_text(self.file_output, f"Created folder:\n{target}")
            self._set_status("Folder created")
        except DesktopSprintError as exc:
            messagebox.showerror("Create folder error", str(exc))

    def preview_organization(self) -> None:
        folder = self.file_folder_var.get().strip()

        if not folder:
            messagebox.showwarning("Choose folder", "Please choose a folder first.")
            return

        try:
            preview = self.file_service.organize_preview(folder)
        except DesktopSprintError as exc:
            messagebox.showerror("Preview error", str(exc))
            return

        if not preview:
            self._replace_text(self.file_output, "No files found directly inside this folder.")
            return

        lines = ["Organization preview only. No files were moved.", ""]

        for item in preview[:80]:
            lines.append(f"{item['file']} -> {item['category']}")

        self._replace_text(self.file_output, "\n".join(lines))
        self._set_status("Organization preview ready")

    def open_selected_file(self) -> None:
        selected = self.file_tree.selection()

        if not selected:
            messagebox.showinfo("Open selected", "Select a file from the table first.")
            return

        index = int(selected[0])
        path = self.file_results[index]["path"]

        try:
            self.file_service.open_in_finder(path)
        except DesktopSprintError as exc:
            messagebox.showerror("Open file error", str(exc))

    def run_voice_command(self) -> None:
        command = self.voice_command_var.get().strip()
        parsed = self.voice_service.parse(command)
        action = parsed["action"]
        value = parsed["value"]

        if action == "empty":
            response = "Please type a command."
        elif action == "say":
            response = value or "Nothing to say."
            self.voice_service.speak(response)
        elif action == "search":
            response = self.search_index.answer(value)
        elif action == "health":
            response = self.diagnostics.markdown_report()
        elif action == "memory":
            items = self.memory_store.list_items()
            response = "\n".join(
                [f"{item['key']}: {item['value']}" for item in items]
            ) or "No desktop memory saved yet."
        elif action == "open_project":
            self.file_service.open_in_finder(PROJECT_ROOT)
            response = f"Opened project folder: {PROJECT_ROOT}"
        elif action == "help":
            response = self.voice_service.help_text()
        else:
            response = (
                f"I understood the text, but I do not have a safe action for: {value}\n\n"
                f"{self.voice_service.help_text()}"
            )

        self.voice_output.insert("end", f"You: {command}\nInside Buddy: {response}\n\n")
        self.voice_output.see("end")

        if self.speak_var.get() and action != "say":
            self.voice_service.speak(response[:400])

        self._set_status("Voice command complete")

    def show_voice_help(self) -> None:
        self.voice_output.insert("end", self.voice_service.help_text() + "\n\n")
        self.voice_output.see("end")

    def save_settings_from_ui(self) -> None:
        self.settings = self.settings_store.update(
            assistant_name=self.assistant_name_var.get().strip() or "Inside Buddy",
            safe_mode=self.safe_mode_var.get(),
            speak_responses=self.speak_var.get(),
        )

        self._set_status("Settings saved")
        self._log_dashboard("Settings saved from desktop UI")

    def add_memory(self) -> None:
        try:
            self.memory_store.add_or_update(self.memory_key_var.get(), self.memory_value_var.get())
        except DesktopSprintError as exc:
            messagebox.showerror("Memory error", str(exc))
            return

        self.memory_key_var.set("")
        self.memory_value_var.set("")
        self.refresh_memory()
        self._set_status("Memory saved")

    def delete_memory(self) -> None:
        key = self.memory_key_var.get().strip()

        if not key:
            messagebox.showinfo("Delete memory", "Type the memory key first.")
            return

        deleted = self.memory_store.delete(key)
        self.refresh_memory()

        if deleted:
            self._set_status("Memory deleted")
        else:
            self._set_status("Memory key not found")

    def refresh_memory(self) -> None:
        items = self.memory_store.list_items()

        if not items:
            text = "No desktop memory saved yet."
        else:
            lines = []

            for item in items:
                lines.append(f"Key: {item['key']}")
                lines.append(f"Value: {item['value']}")
                lines.append(f"Updated: {item['updated_at']}")
                lines.append("")

            text = "\n".join(lines)

        self._replace_text(self.memory_output, text)

    def run_diagnostics(self) -> None:
        report = self.diagnostics.markdown_report()
        self._replace_text(self.diagnostics_output, report)
        self._log_dashboard("Diagnostics completed.")
        self._set_status("Diagnostics complete")

    def export_diagnostics(self) -> None:
        path = self.diagnostics.export_report()
        report = self.diagnostics.markdown_report()
        self._replace_text(self.diagnostics_output, report + f"\n\nExported to:\n{path}")
        self._set_status("Diagnostics exported")

    def create_launchers(self) -> None:
        launchers = create_launcher_files(PROJECT_ROOT)
        message = "Launchers created:\n" + "\n".join(launchers.values())

        self._log_dashboard(message)
        messagebox.showinfo("Launchers created", message)
        self._set_status("Launchers created")

    def run_desktop_tests(self) -> None:
        self._set_status("Running desktop tests...")

        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "tests/test_desktop_sprint.py"],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            output = result.stdout + "\n" + result.stderr
        except OSError as exc:
            output = f"Could not run tests: {exc}"

        self._log_dashboard(output.strip())
        self._set_status("Desktop tests finished")

    def open_project_folder(self) -> None:
        try:
            self.file_service.open_in_finder(PROJECT_ROOT)
            self._set_status("Project folder opened")
        except DesktopSprintError as exc:
            messagebox.showerror("Open project", str(exc))


def main() -> None:
    root = tk.Tk()
    InsideBuddyDesktopApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
