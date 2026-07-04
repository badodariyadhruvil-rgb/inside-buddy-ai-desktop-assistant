"""
Phase 12 - Inside Buddy Desktop App.

This is the first real desktop window for Inside Buddy.

The desktop app is intentionally simple and safe:
- It does not delete files.
- It does not modify documents.
- It only runs safe project commands.
- It keeps the old terminal assistant available.
"""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from app.desktop_actions import (
    DesktopAction,
    build_default_actions,
    format_action_result,
    launch_terminal_assistant,
    open_path_in_finder,
    resolve_project_root,
    run_desktop_action,
)


class InsideBuddyDesktopApp:
    """
    Main Tkinter desktop app for Inside Buddy.

    Tkinter concept:
    - root window: the main app window
    - frame: a container
    - button: clickable command
    - text widget: large output box
    """

    def __init__(self, root: tk.Tk, project_root: str | Path | None = None) -> None:
        self.root = root
        self.project_root = resolve_project_root(project_root)
        self.actions = build_default_actions(self.project_root)

        self.result_queue: queue.Queue[str] = queue.Queue()
        self.action_buttons: list[ttk.Button] = []

        self.root.title("Inside Buddy - Desktop Assistant")
        self.root.geometry("1100x720")
        self.root.minsize(900, 600)

        self._configure_style()
        self._build_layout()
        self._poll_result_queue()

    def _configure_style(self) -> None:
        """
        Configure simple Tkinter styling.

        We keep this minimal because default macOS styling already looks clean.
        """
        style = ttk.Style()

        try:
            style.theme_use("aqua")
        except tk.TclError:
            pass

        style.configure("Title.TLabel", font=("Helvetica", 22, "bold"))
        style.configure("Subtitle.TLabel", font=("Helvetica", 12))
        style.configure("Section.TLabel", font=("Helvetica", 13, "bold"))
        style.configure("Status.TLabel", font=("Helvetica", 11))

    def _build_layout(self) -> None:
        """
        Build the full desktop window layout.
        """
        main_frame = ttk.Frame(self.root, padding=18)
        main_frame.pack(fill=tk.BOTH, expand=True)

        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X)

        title_label = ttk.Label(
            header_frame,
            text="Inside Buddy",
            style="Title.TLabel",
        )
        title_label.pack(anchor=tk.W)

        subtitle_label = ttk.Label(
            header_frame,
            text="Phase 12 Desktop App Interface for MacBook Air M2",
            style="Subtitle.TLabel",
        )
        subtitle_label.pack(anchor=tk.W, pady=(2, 10))

        project_label = ttk.Label(
            header_frame,
            text=f"Project root: {self.project_root}",
            style="Status.TLabel",
        )
        project_label.pack(anchor=tk.W, pady=(0, 12))

        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)

        left_panel = ttk.Frame(content_frame, width=290)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 16))
        left_panel.pack_propagate(False)

        output_panel = ttk.Frame(content_frame)
        output_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self._build_left_panel(left_panel)
        self._build_output_panel(output_panel)

    def _build_left_panel(self, parent: ttk.Frame) -> None:
        """
        Build the left-side action buttons.
        """
        section_label = ttk.Label(parent, text="Safe Actions", style="Section.TLabel")
        section_label.pack(anchor=tk.W, pady=(0, 8))

        for action in self.actions:
            button = ttk.Button(
                parent,
                text=action.title,
                command=lambda selected_action=action: self._start_action(selected_action),
            )
            button.pack(fill=tk.X, pady=4)
            self.action_buttons.append(button)

            description = ttk.Label(
                parent,
                text=action.description,
                wraplength=260,
                justify=tk.LEFT,
            )
            description.pack(anchor=tk.W, pady=(0, 8))

        separator = ttk.Separator(parent)
        separator.pack(fill=tk.X, pady=14)

        launcher_label = ttk.Label(parent, text="Launchers", style="Section.TLabel")
        launcher_label.pack(anchor=tk.W, pady=(0, 8))

        terminal_button = ttk.Button(
            parent,
            text="Open Terminal Assistant",
            command=self._open_terminal_assistant,
        )
        terminal_button.pack(fill=tk.X, pady=4)

        finder_button = ttk.Button(
            parent,
            text="Open Project in Finder",
            command=self._open_project_folder,
        )
        finder_button.pack(fill=tk.X, pady=4)

        docs_button = ttk.Button(
            parent,
            text="Open Docs Folder",
            command=self._open_docs_folder,
        )
        docs_button.pack(fill=tk.X, pady=4)

        separator_2 = ttk.Separator(parent)
        separator_2.pack(fill=tk.X, pady=14)

        utility_label = ttk.Label(parent, text="Utilities", style="Section.TLabel")
        utility_label.pack(anchor=tk.W, pady=(0, 8))

        clear_button = ttk.Button(parent, text="Clear Output", command=self._clear_output)
        clear_button.pack(fill=tk.X, pady=4)

        quit_button = ttk.Button(parent, text="Quit", command=self.root.destroy)
        quit_button.pack(fill=tk.X, pady=4)

    def _build_output_panel(self, parent: ttk.Frame) -> None:
        """
        Build the output area on the right side.
        """
        output_label = ttk.Label(parent, text="Output", style="Section.TLabel")
        output_label.pack(anchor=tk.W)

        text_frame = ttk.Frame(parent)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(8, 8))

        self.output_text = tk.Text(
            text_frame,
            wrap=tk.WORD,
            font=("Menlo", 12),
            height=20,
            padx=12,
            pady=12,
        )
        self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(
            text_frame,
            orient=tk.VERTICAL,
            command=self.output_text.yview,
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.output_text.configure(yscrollcommand=scrollbar.set)

        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(
            parent,
            textvariable=self.status_var,
            style="Status.TLabel",
        )
        status_label.pack(anchor=tk.W)

        self._write_output(
            "Welcome to Inside Buddy Phase 12 Desktop App.\n\n"
            "Use the buttons on the left to run safe project actions.\n"
            "The existing terminal assistant is still available from this window.\n"
        )

    def _set_buttons_enabled(self, enabled: bool) -> None:
        """
        Enable or disable action buttons.

        We disable buttons while a command is running to avoid accidental double runs.
        """
        state = tk.NORMAL if enabled else tk.DISABLED

        for button in self.action_buttons:
            button.configure(state=state)

    def _start_action(self, action: DesktopAction) -> None:
        """
        Start one desktop action in a background thread.
        """
        self._set_buttons_enabled(False)
        self.status_var.set(f"Running: {action.title}")
        self._write_output(f"\n\n>>> Running: {action.title}\n")

        worker = threading.Thread(
            target=self._run_action_worker,
            args=(action,),
            daemon=True,
        )
        worker.start()

    def _run_action_worker(self, action: DesktopAction) -> None:
        """
        Background worker that runs a command.

        Important:
        Tkinter widgets must only be updated from the main thread.
        That is why this method puts text into a queue instead of writing directly.
        """
        timeout = 900 if action.long_running else 300

        result = run_desktop_action(
            action=action,
            project_root=self.project_root,
            timeout_seconds=timeout,
        )

        formatted = format_action_result(result)
        self.result_queue.put(formatted)
        self.result_queue.put("__ACTION_DONE__")

    def _poll_result_queue(self) -> None:
        """
        Check whether background workers have sent new output.

        This method repeats every 150 milliseconds.
        """
        try:
            while True:
                message = self.result_queue.get_nowait()

                if message == "__ACTION_DONE__":
                    self.status_var.set("Ready")
                    self._set_buttons_enabled(True)
                else:
                    self._write_output(message)

        except queue.Empty:
            pass

        self.root.after(150, self._poll_result_queue)

    def _write_output(self, text: str) -> None:
        """
        Write text to the output box.
        """
        self.output_text.insert(tk.END, text)
        self.output_text.see(tk.END)

    def _clear_output(self) -> None:
        """
        Clear the output box.
        """
        self.output_text.delete("1.0", tk.END)
        self.status_var.set("Output cleared")

    def _open_project_folder(self) -> None:
        """
        Open the project root in Finder.
        """
        try:
            open_path_in_finder(self.project_root)
            self.status_var.set("Opened project folder in Finder")
        except Exception as exc:
            messagebox.showerror("Finder Error", str(exc))

    def _open_docs_folder(self) -> None:
        """
        Open the docs folder in Finder.
        """
        docs_path = self.project_root / "docs"

        try:
            open_path_in_finder(docs_path)
            self.status_var.set("Opened docs folder in Finder")
        except Exception as exc:
            messagebox.showerror("Finder Error", str(exc))

    def _open_terminal_assistant(self) -> None:
        """
        Open the existing terminal assistant in a new macOS Terminal window.
        """
        try:
            launch_terminal_assistant(self.project_root)
            self.status_var.set("Opened terminal assistant")
        except Exception as exc:
            messagebox.showerror("Terminal Error", str(exc))


def main() -> None:
    """
    Start the desktop app.
    """
    root = tk.Tk()
    InsideBuddyDesktopApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
