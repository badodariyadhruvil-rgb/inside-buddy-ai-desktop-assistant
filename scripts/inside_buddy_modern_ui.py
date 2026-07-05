#!/usr/bin/env python3
"""
Inside Buddy Modern Chat UI
Connected to Universal File Intake Engine

Features:
- Modern CustomTkinter chat UI
- Upload one file
- Upload multiple files
- Select folder to index
- Upload image for OCR
- Ask questions from uploaded/selected files
- Citation chips from real extracted sources
- Safe action confirmation cards

Safety:
- File intake is read-only.
- Files are not modified.
- Destructive actions are only shown as confirmation cards.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Optional

import customtkinter as ctk


# ============================================================
# Project import setup
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.universal_file_intake import (  # noqa: E402
    DEFAULT_MAX_FILE_SIZE_BYTES,
    ExtractedChunk,
    FileExtractionResult,
    SearchHit,
    answer_question_from_index,
    extract_file,
    extract_folder,
    load_index,
    save_index,
    search_chunks,
    summarize_extraction_results,
)


# ============================================================
# CustomTkinter setup
# ============================================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


# ============================================================
# Data models used by UI
# ============================================================

@dataclass(frozen=True)
class Citation:
    title: str
    path: str


@dataclass(frozen=True)
class ActionRequest:
    action_name: str
    description: str
    items: list[str]
    risk_level: str = "Medium"


@dataclass(frozen=True)
class AssistantReply:
    text: str
    citations: list[Citation]
    action_request: Optional[ActionRequest] = None


@dataclass(frozen=True)
class FolderSearchHit:
    """
    Compatibility helper for earlier UI folder-search tests.
    """

    title: str
    path: str
    snippet: str
    score: int


# ============================================================
# Pure helper functions
# These remain outside the UI class so tests can run safely.
# ============================================================

def extract_possible_file_names(user_message: str) -> list[str]:
    """
    Extract simple filenames from a user message.

    Example:
    "Delete old_notes.txt and research_summary.pdf"
    returns:
    ["old_notes.txt", "research_summary.pdf"]
    """

    file_pattern = r"(?<![\w.-])[A-Za-z0-9_.-]+\.(?:txt|md|pdf|docx|xlsx|csv|json|png|jpg|jpeg|py)\b"
    matches = re.findall(file_pattern, user_message, flags=re.IGNORECASE)

    cleaned_items: list[str] = []
    for match in matches:
        item = match.strip(" .,\"'")
        if item and item not in cleaned_items:
            cleaned_items.append(item)

    return cleaned_items


def detect_action_request(user_message: str) -> Optional[ActionRequest]:
    """
    Detect whether the message looks like a risky file action.
    """

    message = user_message.lower()

    destructive_keywords = [
        "delete",
        "remove",
        "trash",
        "erase",
    ]

    file_operation_keywords = [
        "move",
        "copy",
        "rename",
        "organize",
    ]

    if any(keyword in message for keyword in destructive_keywords):
        items = extract_possible_file_names(user_message)

        if not items:
            items = [
                "duplicate_notes.txt",
                "old_summary.pdf",
            ]

        return ActionRequest(
            action_name="Delete files",
            description=(
                "Inside Buddy detected a destructive file action. "
                "Confirmation is required before anything happens."
            ),
            items=items,
            risk_level="High",
        )

    if any(keyword in message for keyword in file_operation_keywords):
        items = extract_possible_file_names(user_message)

        if not items:
            items = [
                "project_notes.md",
                "research_summary.docx",
            ]

        return ActionRequest(
            action_name="File operation",
            description=(
                "Inside Buddy detected a file-management action. "
                "Please review the selected items before continuing."
            ),
            items=items,
            risk_level="Medium",
        )

    return None


def build_assistant_reply(user_message: str, mode: str) -> AssistantReply:
    """
    Demo fallback reply.

    The real file-aware answer is handled by build_reply_from_intake_index().
    This fallback is kept for UI states where no files are indexed yet.
    """

    action_request = detect_action_request(user_message)

    if action_request is not None:
        return AssistantReply(
            text=(
                "I found an action that may change your local files. "
                "For safety, I will not perform it directly. "
                "Please review the action card below."
            ),
            citations=[],
            action_request=action_request,
        )

    if mode == "Search Only":
        return AssistantReply(
            text=(
                "Search Only mode is active, but no uploaded/selected file index is ready yet. "
                "Click + and upload a file or select a folder first."
            ),
            citations=[
                Citation(
                    title="modern_chat_ui.md",
                    path="docs/modern_chat_ui.md",
                ),
            ],
        )

    if mode == "Document Studio":
        return AssistantReply(
            text=(
                "Document Studio mode is active. "
                "Later this mode will generate reports, summaries, Word files, PDFs, Markdown files, CSV files, and JSON files."
            ),
            citations=[
                Citation(
                    title="super_phase_4_document_studio.md",
                    path="docs/super_phase_4_document_studio.md",
                ),
            ],
        )

    if mode == "Safe Action":
        return AssistantReply(
            text=(
                "Safe Action mode is active. "
                "You can ask me to rename, move, copy, organize, or delete files. "
                "Risky operations will always require confirmation first."
            ),
            citations=[
                Citation(
                    title="super_phase_3_safe_actions.md",
                    path="docs/super_phase_3_safe_actions.md",
                ),
            ],
        )

    return AssistantReply(
        text=(
            "I understand. To answer from your files, click + and upload a file, upload multiple files, "
            "or select a folder to index."
        ),
        citations=[],
    )


def citation_title_from_hit(hit: SearchHit) -> str:
    """
    Build readable citation title from a search hit.
    """

    title = hit.source_name

    if hit.page_number is not None:
        title += f" · page {hit.page_number}"

    if hit.section is not None:
        title += f" · {hit.section}"

    return title


def build_reply_from_intake_index(
    user_message: str,
    index_path: str | Path,
) -> AssistantReply:
    """
    Build a real answer from the Universal File Intake index.
    """

    answer_result = answer_question_from_index(
        question=user_message,
        index_path=index_path,
    )

    citations = [
        Citation(
            title=citation_title_from_hit(hit),
            path=hit.source_path,
        )
        for hit in answer_result.hits[:5]
    ]

    return AssistantReply(
        text=answer_result.answer,
        citations=citations,
    )


def append_results_to_index(
    results: list[FileExtractionResult],
    index_path: str | Path,
) -> list[ExtractedChunk]:
    """
    Append newly extracted chunks to existing UI index.

    This allows:
    - upload one file
    - then upload another file
    - then select a folder

    All successful chunks stay available in the same chat knowledge index.
    """

    existing_chunks = load_index(index_path)
    new_chunks: list[ExtractedChunk] = []

    for result in results:
        if result.success:
            new_chunks.extend(result.chunks)

    combined_chunks = existing_chunks + new_chunks
    save_index(combined_chunks, index_path=index_path)

    return new_chunks


# ============================================================
# Compatibility folder search helpers
# These support earlier tests if you added them.
# ============================================================

def search_selected_folder(
    question: str,
    folder_path: Path,
    max_files: int = 300,
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> list[FolderSearchHit]:
    """
    Search selected folder using the Universal File Intake extractor.
    """

    results = extract_folder(
        folder_path=folder_path,
        max_files=max_files,
        max_file_size_bytes=max_file_size_bytes,
    )

    chunks: list[ExtractedChunk] = []

    for result in results:
        if result.success:
            chunks.extend(result.chunks)

    hits = search_chunks(
        question=question,
        chunks=chunks,
        limit=5,
    )

    return [
        FolderSearchHit(
            title=hit.source_name,
            path=hit.source_path,
            snippet=hit.text,
            score=hit.score,
        )
        for hit in hits
    ]


def extract_candidate_expiry_date(
    question: str,
    hits: list[FolderSearchHit],
) -> Optional[str]:
    """
    Compatibility helper for old folder-search test.
    """

    question_lower = question.lower()

    asks_expiry = any(
        word in question_lower
        for word in [
            "expiry",
            "expiration",
            "expire",
            "expires",
            "valid until",
            "expresion",
        ]
    )

    if not asks_expiry:
        return None

    date_patterns = [
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b",
        r"\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b",
        r"\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{4}\b",
    ]

    for hit in hits:
        text_lower = hit.snippet.lower()

        if not any(
            word in text_lower
            for word in [
                "expiry",
                "expiration",
                "expire",
                "expires",
                "valid",
            ]
        ):
            continue

        for pattern in date_patterns:
            match = re.search(pattern, hit.snippet, flags=re.IGNORECASE)
            if match:
                return match.group(0)

    return None


# ============================================================
# Main UI application
# ============================================================

class InsideBuddyModernUI(ctk.CTk):
    """
    Main desktop application.
    """

    def __init__(self) -> None:
        super().__init__()

        self.title("Inside Buddy")
        self.geometry("1440x900")
        self.minsize(1100, 720)

        # App state
        self.sidebar_visible = True
        self.current_mode = "Chat"
        self.voice_active = False
        self.voice_pulse_on = False
        self.attachment_popup: Optional[ctk.CTkToplevel] = None

        # UI-specific intake index
        self.intake_index_path = Path("data/ui_universal_file_intake_index.json")
        self.indexed_chunk_count = len(load_index(self.intake_index_path))

        # Colors
        self.colors = {
            "app_bg": "#0B0F19",
            "sidebar": "#111827",
            "panel": "#111827",
            "panel_2": "#172033",
            "panel_3": "#1E293B",
            "border": "#2B3648",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "accent": "#4F46E5",
            "accent_hover": "#4338CA",
            "accent_blue": "#38BDF8",
            "user_bubble": "#2563EB",
            "assistant_bubble": "#172033",
            "chip": "#1E293B",
            "warning_bg": "#241915",
            "warning_border": "#F59E0B",
            "warning_text": "#FDE68A",
            "danger": "#EF4444",
            "danger_hover": "#DC2626",
            "success": "#22C55E",
            "idle": "#F59E0B",
        }

        self.configure(fg_color=self.colors["app_bg"])

        # Fonts
        self.font_title = ctk.CTkFont(family="Helvetica", size=18, weight="bold")
        self.font_sidebar_title = ctk.CTkFont(family="Helvetica", size=20, weight="bold")
        self.font_body = ctk.CTkFont(family="Helvetica", size=14)
        self.font_body_bold = ctk.CTkFont(family="Helvetica", size=14, weight="bold")
        self.font_small = ctk.CTkFont(family="Helvetica", size=11)
        self.font_small_bold = ctk.CTkFont(family="Helvetica", size=11, weight="bold")
        self.font_button = ctk.CTkFont(family="Helvetica", size=13, weight="bold")

        # Root layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_sidebar()
        self._build_main_area()
        self._add_welcome_message()

    # ========================================================
    # Layout
    # ========================================================

    def _build_sidebar(self) -> None:
        self.sidebar = ctk.CTkFrame(
            self,
            width=292,
            corner_radius=0,
            fg_color=self.colors["sidebar"],
        )
        self.sidebar.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.sidebar.grid_propagate(False)

        top = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(18, 10))

        title = ctk.CTkLabel(
            top,
            text="Inside Buddy",
            text_color=self.colors["text"],
            font=self.font_sidebar_title,
        )
        title.pack(side="left")

        collapse_button = ctk.CTkButton(
            top,
            text="−",
            width=38,
            height=36,
            corner_radius=12,
            fg_color=self.colors["panel_2"],
            hover_color=self.colors["panel_3"],
            text_color=self.colors["text"],
            font=self.font_body_bold,
            command=self.toggle_sidebar,
        )
        collapse_button.pack(side="right")

        new_chat_button = ctk.CTkButton(
            self.sidebar,
            text="+  New Chat",
            height=46,
            corner_radius=15,
            fg_color=self.colors["accent"],
            hover_color=self.colors["accent_hover"],
            text_color="white",
            font=self.font_button,
            command=self.start_new_chat,
        )
        new_chat_button.pack(fill="x", padx=18, pady=(8, 18))

        history_container = ctk.CTkScrollableFrame(
            self.sidebar,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=self.colors["panel_3"],
            scrollbar_button_hover_color=self.colors["border"],
        )
        history_container.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        self._sidebar_section_label(history_container, "Today")
        self._history_button(history_container, "Modern UI redesign")
        self._history_button(history_container, "Universal intake test")

        self._sidebar_section_label(history_container, "Previous 7 Days")
        self._history_button(history_container, "Document Studio report")
        self._history_button(history_container, "Knowledge base search")

        bottom = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom.pack(fill="x", padx=18, pady=(8, 18))

        status_title = ctk.CTkLabel(
            bottom,
            text="SYSTEM STATUS",
            text_color=self.colors["muted"],
            font=self.font_small_bold,
        )
        status_title.pack(anchor="w", pady=(0, 8))

        self._status_row(bottom, "Memory", "Ready", self.colors["success"])
        self._status_row(bottom, "LLM", "Connected", self.colors["success"])

        self.local_index_status = self._status_row(
            bottom,
            "File Index",
            f"{self.indexed_chunk_count} chunks",
            self.colors["success"] if self.indexed_chunk_count else self.colors["idle"],
        )

        settings_button = ctk.CTkButton(
            bottom,
            text="⚙  Settings",
            height=42,
            corner_radius=14,
            fg_color=self.colors["panel_2"],
            hover_color=self.colors["panel_3"],
            text_color=self.colors["text"],
            font=self.font_body,
            command=self.open_settings_placeholder,
        )
        settings_button.pack(fill="x", pady=(14, 0))

    def _build_main_area(self) -> None:
        self.main = ctk.CTkFrame(
            self,
            fg_color=self.colors["app_bg"],
            corner_radius=0,
        )
        self.main.grid(row=0, column=1, rowspan=3, sticky="nsew")
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_chat_area()
        self._build_input_area()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self.main,
            fg_color="transparent",
            height=68,
        )
        header.grid(row=0, column=0, sticky="ew", padx=34, pady=(16, 8))
        header.grid_columnconfigure(1, weight=1)

        self.header_toggle_button = ctk.CTkButton(
            header,
            text="☰",
            width=40,
            height=40,
            corner_radius=13,
            fg_color=self.colors["panel_2"],
            hover_color=self.colors["panel_3"],
            text_color=self.colors["text"],
            font=self.font_body_bold,
            command=self.toggle_sidebar,
        )
        self.header_toggle_button.grid(row=0, column=0, padx=(0, 12), sticky="w")

        title = ctk.CTkLabel(
            header,
            text="Modern Local AI Chat",
            text_color=self.colors["text"],
            font=self.font_title,
        )
        title.grid(row=0, column=1, sticky="w")

        badge = ctk.CTkLabel(
            header,
            text="Universal File Intake",
            width=170,
            height=32,
            corner_radius=12,
            fg_color=self.colors["panel_2"],
            text_color=self.colors["accent_blue"],
            font=self.font_small_bold,
        )
        badge.grid(row=0, column=2, sticky="e")

    def _build_chat_area(self) -> None:
        self.chat_frame = ctk.CTkScrollableFrame(
            self.main,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=self.colors["panel_3"],
            scrollbar_button_hover_color=self.colors["border"],
        )
        self.chat_frame.grid(row=1, column=0, sticky="nsew", padx=34, pady=(0, 10))

    def _build_input_area(self) -> None:
        outer = ctk.CTkFrame(self.main, fg_color="transparent")
        outer.grid(row=2, column=0, sticky="ew", padx=110, pady=(0, 22))
        outer.grid_columnconfigure(0, weight=1)

        input_card = ctk.CTkFrame(
            outer,
            fg_color=self.colors["panel"],
            corner_radius=24,
            border_width=1,
            border_color=self.colors["border"],
        )
        input_card.grid(row=0, column=0, sticky="ew")
        input_card.grid_columnconfigure(1, weight=1)

        self.attach_button = ctk.CTkButton(
            input_card,
            text="+",
            width=48,
            height=48,
            corner_radius=16,
            fg_color=self.colors["panel_2"],
            hover_color=self.colors["panel_3"],
            text_color=self.colors["text"],
            font=ctk.CTkFont(size=22, weight="bold"),
            command=self.open_attachment_menu,
        )
        self.attach_button.grid(row=0, column=0, padx=(14, 10), pady=14, sticky="s")

        self.input_text = ctk.CTkTextbox(
            input_card,
            height=58,
            corner_radius=16,
            fg_color=self.colors["panel_2"],
            border_width=1,
            border_color=self.colors["border"],
            text_color=self.colors["text"],
            font=self.font_body,
            wrap="word",
        )
        self.input_text.grid(row=0, column=1, padx=0, pady=14, sticky="ew")

        self.send_button = ctk.CTkButton(
            input_card,
            text="➜",
            width=48,
            height=48,
            corner_radius=16,
            fg_color=self.colors["accent"],
            hover_color=self.colors["accent_hover"],
            text_color="white",
            font=ctk.CTkFont(size=18, weight="bold"),
            command=self.send_current_message,
        )
        self.send_button.grid(row=0, column=2, padx=(10, 8), pady=14, sticky="s")

        self.voice_button = ctk.CTkButton(
            input_card,
            text="🎙",
            width=48,
            height=48,
            corner_radius=16,
            fg_color=self.colors["panel_2"],
            hover_color=self.colors["panel_3"],
            text_color=self.colors["text"],
            font=ctk.CTkFont(size=18),
            command=self.toggle_voice,
        )
        self.voice_button.grid(row=0, column=3, padx=(0, 14), pady=14, sticky="s")

        mode_row = ctk.CTkFrame(outer, fg_color="transparent")
        mode_row.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        mode_row.grid_columnconfigure(2, weight=1)

        mode_label = ctk.CTkLabel(
            mode_row,
            text="Brain Mode",
            text_color=self.colors["muted"],
            font=self.font_small_bold,
        )
        mode_label.grid(row=0, column=0, sticky="w")

        self.mode_selector = ctk.CTkSegmentedButton(
            mode_row,
            values=["Chat", "Search Only", "Document Studio", "Safe Action"],
            height=34,
            corner_radius=14,
            fg_color=self.colors["panel_2"],
            selected_color=self.colors["accent"],
            selected_hover_color=self.colors["accent_hover"],
            unselected_color=self.colors["panel_2"],
            unselected_hover_color=self.colors["panel_3"],
            text_color=self.colors["text"],
            font=self.font_small,
            command=self.set_mode,
        )
        self.mode_selector.grid(row=0, column=1, sticky="w", padx=(12, 0))
        self.mode_selector.set(self.current_mode)

        hint = ctk.CTkLabel(
            mode_row,
            text="Press Enter to send · Shift+Enter for new line",
            text_color=self.colors["muted"],
            font=self.font_small,
        )
        hint.grid(row=0, column=2, sticky="e")

        self.input_text.bind("<Shift-Return>", self._handle_shift_return)
        self.input_text.bind("<Return>", self._handle_return_key)
        self.input_text.bind("<KeyRelease>", self._auto_resize_input)

    # ========================================================
    # Sidebar helpers
    # ========================================================

    def _sidebar_section_label(self, parent: ctk.CTkFrame, text: str) -> None:
        label = ctk.CTkLabel(
            parent,
            text=text.upper(),
            text_color=self.colors["muted"],
            font=self.font_small_bold,
        )
        label.pack(anchor="w", padx=8, pady=(14, 6))

    def _history_button(self, parent: ctk.CTkFrame, text: str) -> None:
        button = ctk.CTkButton(
            parent,
            text=text,
            height=38,
            corner_radius=13,
            fg_color=self.colors["panel_2"],
            hover_color=self.colors["panel_3"],
            text_color=self.colors["text"],
            anchor="w",
            font=self.font_body,
            command=lambda value=text: self.load_history_item(value),
        )
        button.pack(fill="x", padx=6, pady=4)

    def _status_row(
        self,
        parent: ctk.CTkFrame,
        name: str,
        value: str,
        color: str,
    ) -> ctk.CTkLabel:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4)

        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left")

        dot = ctk.CTkLabel(
            left,
            text="●",
            text_color=color,
            font=self.font_small_bold,
        )
        dot.pack(side="left")

        name_label = ctk.CTkLabel(
            left,
            text=f" {name}",
            text_color=self.colors["text"],
            font=self.font_small,
        )
        name_label.pack(side="left")

        value_label = ctk.CTkLabel(
            row,
            text=value,
            text_color=self.colors["muted"],
            font=self.font_small,
        )
        value_label.pack(side="right")

        return value_label

    def _refresh_index_status(self) -> None:
        self.indexed_chunk_count = len(load_index(self.intake_index_path))

        try:
            self.local_index_status.configure(
                text=f"{self.indexed_chunk_count} chunks",
                text_color=self.colors["muted"],
            )
        except Exception:
            pass

    # ========================================================
    # General app actions
    # ========================================================

    def toggle_sidebar(self) -> None:
        if self.sidebar_visible:
            self.sidebar.grid_remove()
            self.sidebar_visible = False
        else:
            self.sidebar.grid()
            self.sidebar_visible = True

    def start_new_chat(self) -> None:
        for child in self.chat_frame.winfo_children():
            child.destroy()

        self._add_welcome_message()

    def load_history_item(self, title: str) -> None:
        self.start_new_chat()
        self.add_assistant_message(
            text=(
                f"You opened the previous chat: {title}. "
                "In the final app, this will load the full saved conversation."
            ),
            citations=[
                Citation(
                    title="chat_history.json",
                    path="memory/chat_history.json",
                ),
            ],
        )

    def open_settings_placeholder(self) -> None:
        messagebox.showinfo(
            "Settings",
            "Settings panel will be connected in a later UI milestone.",
        )

    def set_mode(self, mode: str) -> None:
        self.current_mode = mode
        self.add_assistant_message(
            text=f"Brain Mode changed to {mode}.",
            citations=[],
        )

    def _return_focus_to_input(self) -> None:
        def focus_later() -> None:
            try:
                self.lift()
                self.focus_force()
                self.input_text.focus_set()
            except Exception:
                pass

        self.after(100, focus_later)

    # ========================================================
    # Attachment and intake
    # ========================================================

    def open_attachment_menu(self) -> None:
        if self.attachment_popup is not None and self.attachment_popup.winfo_exists():
            self.attachment_popup.destroy()

        self.attachment_popup = ctk.CTkToplevel(self)
        self.attachment_popup.title("Add files")
        self.attachment_popup.geometry("320x238")
        self.attachment_popup.resizable(False, False)
        self.attachment_popup.attributes("-topmost", True)
        self.attachment_popup.configure(fg_color=self.colors["panel"])

        try:
            x = self.attach_button.winfo_rootx()
            y = self.attach_button.winfo_rooty() - 250
            self.attachment_popup.geometry(f"320x238+{x}+{y}")
        except Exception:
            pass

        frame = ctk.CTkFrame(self.attachment_popup, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=14, pady=14)

        title = ctk.CTkLabel(
            frame,
            text="Add knowledge to Inside Buddy",
            text_color=self.colors["text"],
            font=self.font_small_bold,
        )
        title.pack(anchor="w", pady=(0, 10))

        actions = [
            ("Upload one file", self.upload_one_file),
            ("Upload multiple files", self.upload_multiple_files),
            ("Select folder to index", self.select_folder_to_index),
            ("Upload image for OCR", self.upload_image_for_ocr),
        ]

        for label, command in actions:
            button = ctk.CTkButton(
                frame,
                text=label,
                height=36,
                corner_radius=12,
                fg_color=self.colors["panel_2"],
                hover_color=self.colors["panel_3"],
                text_color=self.colors["text"],
                font=self.font_small_bold,
                command=command,
            )
            button.pack(fill="x", pady=(0, 8))

    def _close_attachment_popup(self) -> None:
        if self.attachment_popup is not None and self.attachment_popup.winfo_exists():
            self.attachment_popup.destroy()

    def upload_one_file(self) -> None:
        self._close_attachment_popup()

        file_path = filedialog.askopenfilename(
            title="Upload file to Inside Buddy",
            filetypes=[
                ("Supported files", "*.txt *.md *.csv *.json *.py *.html *.xml *.log *.yaml *.yml *.pdf *.docx *.xlsx *.pptx *.png *.jpg *.jpeg *.webp *.bmp *.tiff *.tif"),
                ("All files", "*.*"),
            ],
        )

        if file_path:
            self.add_user_message(f"Uploaded file: {file_path}")
            self._intake_files_from_paths([Path(file_path)])

        self._return_focus_to_input()

    def upload_multiple_files(self) -> None:
        self._close_attachment_popup()

        file_paths = filedialog.askopenfilenames(
            title="Upload multiple files to Inside Buddy",
            filetypes=[
                ("Supported files", "*.txt *.md *.csv *.json *.py *.html *.xml *.log *.yaml *.yml *.pdf *.docx *.xlsx *.pptx *.png *.jpg *.jpeg *.webp *.bmp *.tiff *.tif"),
                ("All files", "*.*"),
            ],
        )

        if file_paths:
            paths = [Path(item) for item in file_paths]
            self.add_user_message(f"Uploaded {len(paths)} files.")
            self._intake_files_from_paths(paths)

        self._return_focus_to_input()

    def upload_image_for_ocr(self) -> None:
        self._close_attachment_popup()

        file_path = filedialog.askopenfilename(
            title="Upload image for OCR",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.webp *.bmp *.tiff *.tif"),
                ("All files", "*.*"),
            ],
        )

        if file_path:
            self.add_user_message(f"Uploaded image for OCR: {file_path}")
            self._intake_files_from_paths([Path(file_path)])

        self._return_focus_to_input()

    def select_folder_to_index(self) -> None:
        self._close_attachment_popup()

        folder_path = filedialog.askdirectory(
            title="Select folder for Inside Buddy to index",
        )

        if folder_path:
            self.add_user_message(f"Selected folder to index: {folder_path}")
            self._intake_folder_from_path(Path(folder_path))

        self._return_focus_to_input()

    def select_image_for_ocr(self) -> None:
        """
        Backward-compatible alias used by older UI actions.
        """

        self.upload_image_for_ocr()

    def select_folder_to_read(self) -> None:
        """
        Backward-compatible alias used by older UI actions.
        """

        self.select_folder_to_index()

    def _intake_files_from_paths(self, paths: list[Path]) -> None:
        """
        Extract and index selected files.
        """

        self.add_assistant_message(
            text="Indexing selected file(s). This may take a moment for PDFs, scanned PDFs, images, Word, Excel, or PowerPoint files.",
            citations=[],
        )

        results: list[FileExtractionResult] = []

        for path in paths:
            results.append(extract_file(path))

        new_chunks = append_results_to_index(
            results=results,
            index_path=self.intake_index_path,
        )

        self._refresh_index_status()

        summary = summarize_extraction_results(results)
        message = (
            f"{summary}\n"
            f"New chunks added: {len(new_chunks)}\n"
            f"Total indexed chunks: {self.indexed_chunk_count}\n\n"
            "You can now ask questions from these uploaded files."
        )

        citations = [
            Citation(
                title=result.source_name,
                path=result.source_path,
            )
            for result in results
            if result.success
        ][:5]

        self.add_assistant_message(
            text=message,
            citations=citations,
        )

    def _intake_folder_from_path(self, folder_path: Path) -> None:
        """
        Extract and index a selected folder.
        """

        self.add_assistant_message(
            text=(
                "Indexing selected folder. This may take time if the folder contains many PDFs, "
                "images, Word files, Excel files, or PowerPoint files."
            ),
            citations=[],
        )

        results = extract_folder(folder_path)
        new_chunks = append_results_to_index(
            results=results,
            index_path=self.intake_index_path,
        )

        self._refresh_index_status()

        summary = summarize_extraction_results(results)
        message = (
            f"{summary}\n"
            f"New chunks added: {len(new_chunks)}\n"
            f"Total indexed chunks: {self.indexed_chunk_count}\n\n"
            "You can now ask questions from this folder."
        )

        citations = [
            Citation(
                title=result.source_name,
                path=result.source_path,
            )
            for result in results
            if result.success
        ][:5]

        self.add_assistant_message(
            text=message,
            citations=citations,
        )

    # ========================================================
    # Voice UI
    # ========================================================

    def toggle_voice(self) -> None:
        self.voice_active = not self.voice_active

        if self.voice_active:
            self.add_assistant_message(
                text=(
                    "Voice listening UI is active. "
                    "The microphone animation is running. "
                    "Actual speech-to-text will be connected later."
                ),
                citations=[],
            )
            self._pulse_voice_button()
        else:
            self.voice_button.configure(
                text="🎙",
                fg_color=self.colors["panel_2"],
                text_color=self.colors["text"],
            )

    def _pulse_voice_button(self) -> None:
        if not self.voice_active:
            return

        self.voice_pulse_on = not self.voice_pulse_on

        if self.voice_pulse_on:
            self.voice_button.configure(
                text="●",
                fg_color=self.colors["danger"],
                text_color="white",
            )
        else:
            self.voice_button.configure(
                text="🎙",
                fg_color=self.colors["panel_2"],
                text_color=self.colors["accent_blue"],
            )

        self.after(500, self._pulse_voice_button)

    # ========================================================
    # Input events
    # ========================================================

    def _handle_return_key(self, event) -> str:
        self.send_current_message()
        return "break"

    def _handle_shift_return(self, event) -> str:
        self.input_text.insert("insert", "\n")
        self._auto_resize_input()
        return "break"

    def _auto_resize_input(self, event=None) -> None:
        content = self.input_text.get("1.0", "end-1c")
        line_count = max(1, content.count("\n") + 1)
        target_height = min(160, max(58, 26 * line_count + 32))
        self.input_text.configure(height=target_height)

    def send_current_message(self) -> None:
        user_message = self.input_text.get("1.0", "end-1c").strip()

        if not user_message:
            return

        self.input_text.delete("1.0", "end")
        self._auto_resize_input()

        self.add_user_message(user_message)

        reply = self._build_contextual_reply(user_message)

        self.add_assistant_message(
            text=reply.text,
            citations=reply.citations,
            action_request=reply.action_request,
        )

        self._return_focus_to_input()

    def _build_contextual_reply(self, user_message: str) -> AssistantReply:
        """
        Main chat router.

        Priority:
        1. Safe action detection
        2. Document Studio fallback
        3. Safe Action fallback
        4. Universal File Intake answer
        5. Demo fallback
        """

        action_request = detect_action_request(user_message)

        if action_request is not None:
            return AssistantReply(
                text=(
                    "I found an action that may change your local files. "
                    "For safety, I will not perform it directly. "
                    "Please review the action card below."
                ),
                citations=[],
                action_request=action_request,
            )

        if self.current_mode == "Document Studio":
            return build_assistant_reply(
                user_message=user_message,
                mode=self.current_mode,
            )

        if self.current_mode == "Safe Action":
            return build_assistant_reply(
                user_message=user_message,
                mode=self.current_mode,
            )

        chunks = load_index(self.intake_index_path)

        if chunks:
            return build_reply_from_intake_index(
                user_message=user_message,
                index_path=self.intake_index_path,
            )

        return build_assistant_reply(
            user_message=user_message,
            mode=self.current_mode,
        )

    # ========================================================
    # Chat rendering
    # ========================================================

    def _add_welcome_message(self) -> None:
        self.add_assistant_message(
            text=(
                "Welcome to Inside Buddy. "
                "Click + to upload a file, upload multiple files, upload an image for OCR, "
                "or select a folder. After indexing, ask questions from your files."
            ),
            citations=[
                Citation(
                    title="universal_file_intake.md",
                    path="docs/universal_file_intake.md",
                ),
            ],
        )

    def add_user_message(self, text: str) -> None:
        self._add_message(
            role="user",
            text=text,
            citations=[],
            action_request=None,
        )

    def add_assistant_message(
        self,
        text: str,
        citations: list[Citation],
        action_request: Optional[ActionRequest] = None,
    ) -> None:
        self._add_message(
            role="assistant",
            text=text,
            citations=citations,
            action_request=action_request,
        )

    def _add_message(
        self,
        role: str,
        text: str,
        citations: list[Citation],
        action_request: Optional[ActionRequest],
    ) -> None:
        is_user = role == "user"

        row = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=12)

        content = ctk.CTkFrame(row, fg_color="transparent")
        content.pack(anchor="e" if is_user else "w")

        author = ctk.CTkLabel(
            content,
            text="You" if is_user else "Inside Buddy",
            text_color=self.colors["muted"],
            font=self.font_small_bold,
        )
        author.pack(anchor="e" if is_user else "w", padx=5, pady=(0, 6))

        bubble = ctk.CTkFrame(
            content,
            fg_color=self.colors["user_bubble"] if is_user else self.colors["assistant_bubble"],
            corner_radius=18,
        )
        bubble.pack(anchor="e" if is_user else "w")

        text_label = ctk.CTkLabel(
            bubble,
            text=text,
            justify="left",
            wraplength=760,
            text_color="white" if is_user else self.colors["text"],
            font=self.font_body,
        )
        text_label.pack(padx=16, pady=14, anchor="w")

        if citations:
            self._add_citation_chips(
                parent=content,
                citations=citations,
                align_right=is_user,
            )

        if action_request is not None:
            self._add_action_card(
                parent=content,
                action_request=action_request,
            )

        self.after(60, self._scroll_chat_to_bottom)

    def _add_citation_chips(
        self,
        parent: ctk.CTkFrame,
        citations: list[Citation],
        align_right: bool,
    ) -> None:
        chips_frame = ctk.CTkFrame(parent, fg_color="transparent")
        chips_frame.pack(anchor="e" if align_right else "w", pady=(8, 0))

        for citation in citations:
            chip = ctk.CTkButton(
                chips_frame,
                text=f"📄  {citation.title}",
                height=30,
                corner_radius=15,
                fg_color=self.colors["chip"],
                hover_color=self.colors["panel_3"],
                text_color=self.colors["accent_blue"],
                font=self.font_small_bold,
                command=lambda item=citation: self.open_citation(item),
            )
            chip.pack(side="left", padx=(0, 8), pady=2)

    def _add_action_card(
        self,
        parent: ctk.CTkFrame,
        action_request: ActionRequest,
    ) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=self.colors["warning_bg"],
            corner_radius=18,
            border_width=1,
            border_color=self.colors["warning_border"],
        )
        card.pack(anchor="w", fill="x", pady=(12, 0))

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(14, 8))

        title = ctk.CTkLabel(
            top,
            text=f"⚠  {action_request.action_name}",
            text_color=self.colors["warning_text"],
            font=self.font_body_bold,
        )
        title.pack(side="left")

        risk = ctk.CTkLabel(
            top,
            text=f"Risk: {action_request.risk_level}",
            width=98,
            height=28,
            corner_radius=10,
            fg_color="#3A2A12",
            text_color=self.colors["warning_text"],
            font=self.font_small_bold,
        )
        risk.pack(side="right")

        description = ctk.CTkLabel(
            card,
            text=action_request.description,
            justify="left",
            wraplength=760,
            text_color=self.colors["text"],
            font=self.font_body,
        )
        description.pack(anchor="w", padx=16, pady=(0, 8))

        items_frame = ctk.CTkFrame(card, fg_color="transparent")
        items_frame.pack(fill="x", padx=16, pady=(0, 10))

        for item in action_request.items:
            item_label = ctk.CTkLabel(
                items_frame,
                text=f"• {item}",
                text_color=self.colors["text"],
                font=self.font_body,
            )
            item_label.pack(anchor="w", pady=2)

        button_row = ctk.CTkFrame(card, fg_color="transparent")
        button_row.pack(fill="x", padx=16, pady=(6, 16))

        cancel_button = ctk.CTkButton(
            button_row,
            text="Cancel",
            width=112,
            height=38,
            corner_radius=13,
            fg_color=self.colors["panel_2"],
            hover_color=self.colors["panel_3"],
            text_color=self.colors["text"],
            font=self.font_small_bold,
            command=lambda request=action_request: self.cancel_action(request),
        )
        cancel_button.pack(side="right", padx=(8, 0))

        confirm_color = (
            self.colors["danger"]
            if action_request.risk_level == "High"
            else self.colors["accent"]
        )

        confirm_hover = (
            self.colors["danger_hover"]
            if action_request.risk_level == "High"
            else self.colors["accent_hover"]
        )

        confirm_button = ctk.CTkButton(
            button_row,
            text="Confirm",
            width=112,
            height=38,
            corner_radius=13,
            fg_color=confirm_color,
            hover_color=confirm_hover,
            text_color="white",
            font=self.font_small_bold,
            command=lambda request=action_request: self.confirm_action(request),
        )
        confirm_button.pack(side="right")

    def open_citation(self, citation: Citation) -> None:
        messagebox.showinfo(
            "Citation",
            f"Source document:\n\n{citation.title}\n\nPath:\n{citation.path}",
        )

    def confirm_action(self, action_request: ActionRequest) -> None:
        self.add_assistant_message(
            text=(
                f"Confirmed: {action_request.action_name}. "
                "This UI prototype did not modify real files. "
                "In the final connected version, this button will call the Safe Action Executor."
            ),
            citations=[],
        )

    def cancel_action(self, action_request: ActionRequest) -> None:
        self.add_assistant_message(
            text=f"Cancelled: {action_request.action_name}. No changes were made.",
            citations=[],
        )

    def _scroll_chat_to_bottom(self) -> None:
        try:
            self.chat_frame._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass


def main() -> None:
    app = InsideBuddyModernUI()
    app.mainloop()


if __name__ == "__main__":
    main()
