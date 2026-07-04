#!/usr/bin/env python3
"""Final Inside Buddy desktop command center for Phase 21-30."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import tkinter as tk
from tkinter import filedialog, ttk
from tkinter.scrolledtext import ScrolledText

from app.pro_assistant import ProAssistantEngine, phase_21_30_completion_summary


class FinalDesktopApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Inside Buddy - Phase 21-30 Pro Assistant")
        self.root.geometry("1050x720")
        self.root.minsize(900, 600)

        self.engine = ProAssistantEngine(project_root=PROJECT_ROOT)

        self.folder_var = tk.StringVar(value=str(PROJECT_ROOT))
        self.command_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")

        self._build()
        self._write("Inside Buddy Phase 21-30 Pro Assistant is ready.\nType 'help' to see commands.\n")

    def _build(self) -> None:
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 10))

        ttk.Label(header, text="Inside Buddy", font=("Helvetica", 20, "bold")).pack(side="left")
        ttk.Label(header, text="Phase 21-30 Pro Assistant", font=("Helvetica", 12)).pack(
            side="left",
            padx=16,
        )
        ttk.Label(header, textvariable=self.status_var).pack(side="right")

        folder_row = ttk.LabelFrame(main, text="Working Folder", padding=8)
        folder_row.pack(fill="x", pady=(0, 10))

        ttk.Entry(folder_row, textvariable=self.folder_var).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8),
        )
        ttk.Button(folder_row, text="Choose", command=self.choose_folder).pack(side="left")

        command_row = ttk.LabelFrame(main, text="Command", padding=8)
        command_row.pack(fill="x", pady=(0, 10))

        entry = ttk.Entry(command_row, textvariable=self.command_var)
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        entry.bind("<Return>", lambda _event: self.run_command())

        ttk.Button(command_row, text="Run", command=self.run_command).pack(side="left")

        quick = ttk.Frame(main)
        quick.pack(fill="x", pady=(0, 10))

        ttk.Button(quick, text="Help", command=lambda: self.run_builtin("help")).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(quick, text="Diagnostics", command=lambda: self.run_builtin("diagnostics")).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(quick, text="Phase Status", command=self.show_phase_status).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(quick, text="Package Mac App", command=lambda: self.run_builtin("package app")).pack(
            side="left",
        )

        self.output = ScrolledText(main, wrap="word")
        self.output.pack(fill="both", expand=True)

    def choose_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.folder_var.get() or str(PROJECT_ROOT))

        if folder:
            self.folder_var.set(folder)

    def _write(self, text: str) -> None:
        self.output.insert("end", text + "\n")
        self.output.see("end")

    def run_builtin(self, command: str) -> None:
        self.command_var.set(command)
        self.run_command()

    def show_phase_status(self) -> None:
        self._write("\n".join(phase_21_30_completion_summary()))

    def run_command(self) -> None:
        command = self.command_var.get().strip()

        if not command:
            return

        self.status_var.set("Running...")
        self.root.update_idletasks()

        response = self.engine.handle(command, working_folder=self.folder_var.get())

        self._write(f"You: {command}\nInside Buddy: {response.message}\n")
        self.status_var.set("Done" if response.ok else "Needs attention")


def main() -> None:
    root = tk.Tk()
    FinalDesktopApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
