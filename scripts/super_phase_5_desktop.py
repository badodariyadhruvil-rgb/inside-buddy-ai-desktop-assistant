#!/usr/bin/env python3
"""
Simple desktop command window for Inside Buddy Super Phase 5.

This is not the final polished UI.
It is a safe desktop bridge so you can test Inside Buddy from a window
instead of only from the terminal.
"""

from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import scrolledtext


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.super_phase_5_command_center import CommandCenter, CommandCenterConfig


class InsideBuddyDesktop:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Inside Buddy - Super Phase 5 Command Center")
        self.root.geometry("900x650")

        self.output_queue: queue.Queue[str] = queue.Queue()

        config = CommandCenterConfig(project_root=PROJECT_ROOT)
        self.center = CommandCenter(config)

        self._build_ui()
        self._poll_output_queue()

    def _build_ui(self) -> None:
        title = tk.Label(
            self.root,
            text="Inside Buddy Command Center",
            font=("Arial", 22, "bold"),
        )
        title.pack(pady=(18, 6))

        subtitle = tk.Label(
            self.root,
            text="Type a command like: ask, search, status, explain, or create note",
            font=("Arial", 13),
        )
        subtitle.pack(pady=(0, 12))

        self.command_entry = tk.Entry(self.root, font=("Arial", 14))
        self.command_entry.pack(fill="x", padx=24, pady=(0, 10))
        self.command_entry.insert(0, "status")
        self.command_entry.bind("<Return>", lambda event: self.run_command())

        button_frame = tk.Frame(self.root)
        button_frame.pack(fill="x", padx=24, pady=(0, 10))

        run_button = tk.Button(
            button_frame,
            text="Run Command",
            command=self.run_command,
            font=("Arial", 13),
        )
        run_button.pack(side="left")

        help_button = tk.Button(
            button_frame,
            text="Help",
            command=lambda: self.run_specific_command("help"),
            font=("Arial", 13),
        )
        help_button.pack(side="left", padx=(10, 0))

        status_button = tk.Button(
            button_frame,
            text="Status",
            command=lambda: self.run_specific_command("status"),
            font=("Arial", 13),
        )
        status_button.pack(side="left", padx=(10, 0))

        clear_button = tk.Button(
            button_frame,
            text="Clear",
            command=self.clear_output,
            font=("Arial", 13),
        )
        clear_button.pack(side="right")

        self.output_box = scrolledtext.ScrolledText(
            self.root,
            wrap=tk.WORD,
            font=("Menlo", 12),
        )
        self.output_box.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._append_output(
            "# Inside Buddy Super Phase 5\n\n"
            "Command window is ready.\n\n"
            "Try:\n\n"
            "status\n"
            "ask What can Inside Buddy do with documents?\n"
            "search source citations\n"
            "explain delete old PDFs from Downloads\n"
            "create note Inside Buddy desktop bridge works --output demo_super_phase_5/desktop_note.md\n"
        )

    def run_specific_command(self, command: str) -> None:
        self.command_entry.delete(0, tk.END)
        self.command_entry.insert(0, command)
        self.run_command()

    def run_command(self) -> None:
        command = self.command_entry.get().strip()

        if not command:
            command = "help"

        self._append_output(f"\n\n$ {command}\n\n")

        thread = threading.Thread(
            target=self._run_command_in_thread,
            args=(command,),
            daemon=True,
        )
        thread.start()

    def _run_command_in_thread(self, command: str) -> None:
        try:
            result = self.center.handle(command)
            self.output_queue.put(result.to_markdown())
        except Exception as exc:
            self.output_queue.put(f"ERROR: {exc}")

    def _poll_output_queue(self) -> None:
        try:
            while True:
                message = self.output_queue.get_nowait()
                self._append_output(message)
        except queue.Empty:
            pass

        self.root.after(100, self._poll_output_queue)

    def _append_output(self, text: str) -> None:
        self.output_box.insert(tk.END, text)
        self.output_box.insert(tk.END, "\n")
        self.output_box.see(tk.END)

    def clear_output(self) -> None:
        self.output_box.delete("1.0", tk.END)

    def run(self) -> None:
        self.root.mainloop()


def main() -> int:
    app = InsideBuddyDesktop()
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
