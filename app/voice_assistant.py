"""
Phase 8 - Voice Assistant for Inside Buddy.

This module provides a safe voice-assistant foundation:
- command normalization
- voice-style command parsing
- text-to-speech output using system tools when available
- standalone interactive voice assistant mode

The first version is dependency-free and reliable on macOS.
Microphone speech-to-text can be connected later without changing the command layer.
"""

from __future__ import annotations

import platform
import re
import shutil
import subprocess
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class VoiceAssistantSettings:
    """Settings for voice assistant behavior."""

    tts_enabled: bool = True
    max_spoken_chars: int = 600
    confirm_before_automation: bool = True


@dataclass(frozen=True)
class VoiceIntent:
    """Parsed meaning of a voice-style command."""

    name: str
    argument: str = ""
    requires_confirmation: bool = False
    description: str = ""


def normalize_command(command: str) -> str:
    """
    Normalize a spoken or typed voice command.

    Example:
        "  Open   Calculator please " -> "open calculator please"
    """

    cleaned = command.strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def _remove_polite_suffix(text: str) -> str:
    """Remove common polite words from the end of a command."""

    polite_words = [
        " please",
        " please buddy",
        " inside buddy",
        " buddy",
    ]

    result = text.strip()
    changed = True

    while changed:
        changed = False
        for suffix in polite_words:
            if result.endswith(suffix):
                result = result[: -len(suffix)].strip()
                changed = True

    return result


def _argument_after_prefix(text: str, prefixes: list[str]) -> str:
    """Return command argument after the first matching prefix."""

    for prefix in prefixes:
        if text.startswith(prefix):
            return text[len(prefix) :].strip()
    return ""


def parse_voice_command(command: str) -> VoiceIntent:
    """
    Parse a voice-style command into a safe intent.

    This parser does not directly execute risky actions.
    It only understands what the user wants.
    """

    text = _remove_polite_suffix(normalize_command(command))

    if not text:
        return VoiceIntent(
            name="empty",
            description="No command was provided.",
        )

    exit_commands = {
        "exit",
        "quit",
        "close",
        "stop",
        "goodbye",
        "close voice assistant",
        "stop voice assistant",
    }
    if text in exit_commands:
        return VoiceIntent(
            name="exit",
            description="Close voice assistant mode.",
        )

    help_commands = {
        "help",
        "what can you do",
        "show help",
        "voice help",
        "commands",
        "show commands",
    }
    if text in help_commands:
        return VoiceIntent(
            name="help",
            description="Show voice assistant help.",
        )

    status_commands = {
        "status",
        "project status",
        "assistant status",
        "inside buddy status",
    }
    if text in status_commands:
        return VoiceIntent(
            name="status",
            description="Show basic assistant status.",
        )

    speak_argument = _argument_after_prefix(
        text,
        [
            "say ",
            "speak ",
            "read aloud ",
            "voice ",
        ],
    )
    if speak_argument:
        return VoiceIntent(
            name="speak",
            argument=speak_argument,
            description="Speak the given text aloud.",
        )

    search_argument = _argument_after_prefix(
        text,
        [
            "search file ",
            "search files ",
            "find file ",
            "find files ",
            "look for file ",
            "look for files ",
        ],
    )
    if search_argument:
        return VoiceIntent(
            name="search_files",
            argument=search_argument,
            description="Search files by keyword.",
        )

    automation_prefixes = [
        "open ",
        "launch ",
        "start ",
        "create folder ",
        "make folder ",
        "organize ",
        "set volume ",
        "empty trash",
        "show downloads",
        "open downloads",
    ]

    if any(text.startswith(prefix) for prefix in automation_prefixes):
        return VoiceIntent(
            name="computer_automation",
            argument=text,
            requires_confirmation=True,
            description="Route command to computer automation safely.",
        )

    return VoiceIntent(
        name="general_question",
        argument=text,
        description="General question or assistant request.",
    )


def build_help_text() -> str:
    """Return simple user-facing help text."""

    return (
        "Voice Assistant mode is ready. "
        "You can say commands like: help, status, search files resume, "
        "open calculator, launch google, say hello, or exit."
    )


def build_status_text() -> str:
    """Return basic status text."""

    return (
        "Inside Buddy Voice Assistant is active. "
        "Text to speech is available when supported by your system. "
        "Automation commands are understood but kept safe with confirmation."
    )


def speak_text(
    text: str,
    settings: Optional[VoiceAssistantSettings] = None,
) -> bool:
    """
    Speak text aloud using the operating system when possible.

    macOS:
        Uses built-in `say`.

    Windows:
        Uses PowerShell SpeechSynthesizer when available.

    Linux:
        Uses `spd-say` or `espeak` when available.

    Returns:
        True if a speech command was attempted successfully.
        False if speech is disabled or no supported tool is available.
    """

    active_settings = settings or VoiceAssistantSettings()

    if not active_settings.tts_enabled:
        return False

    spoken_text = text.strip()
    if not spoken_text:
        return False

    spoken_text = spoken_text[: active_settings.max_spoken_chars]

    system_name = platform.system().lower()

    try:
        if system_name == "darwin":
            say_path = shutil.which("say")
            if not say_path:
                return False

            subprocess.run(
                [say_path, spoken_text],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
            return True

        if system_name == "windows":
            powershell_path = shutil.which("powershell") or shutil.which("pwsh")
            if not powershell_path:
                return False

            escaped = spoken_text.replace("'", "''")
            command = (
                "Add-Type -AssemblyName System.Speech; "
                "$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                f"$speaker.Speak('{escaped}');"
            )

            subprocess.run(
                [powershell_path, "-Command", command],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
            return True

        for tool in ["spd-say", "espeak"]:
            tool_path = shutil.which(tool)
            if tool_path:
                subprocess.run(
                    [tool_path, spoken_text],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=30,
                )
                return True

    except Exception:
        return False

    return False


class VoiceAssistantSession:
    """Interactive voice assistant session."""

    def __init__(
        self,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
        speaker: Callable[[str, Optional[VoiceAssistantSettings]], bool] = speak_text,
        settings: Optional[VoiceAssistantSettings] = None,
    ) -> None:
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.speaker = speaker
        self.settings = settings or VoiceAssistantSettings()

    def say(self, message: str) -> None:
        """Print and optionally speak a message."""

        self.output_fn(f"Assistant: {message}")
        self.speaker(message, self.settings)

    def handle_command(self, command: str) -> bool:
        """
        Handle one voice-style command.

        Returns:
            True to continue session.
            False to exit session.
        """

        intent = parse_voice_command(command)

        if intent.name == "empty":
            self.say("I did not receive a command.")
            return True

        if intent.name == "exit":
            self.say("Closing Voice Assistant mode.")
            return False

        if intent.name == "help":
            self.say(build_help_text())
            return True

        if intent.name == "status":
            self.say(build_status_text())
            return True

        if intent.name == "speak":
            self.say(intent.argument)
            return True

        if intent.name == "search_files":
            self.say(
                "I understood that you want to search files for: "
                f"{intent.argument}. Use this with the file search feature in the main app."
            )
            return True

        if intent.name == "computer_automation":
            self.say(
                "I understood this as a computer automation command: "
                f"{intent.argument}. For safety, run it through the Computer Automation menu."
            )
            return True

        self.say(
            "I understood your request as a general assistant question: "
            f"{intent.argument}. Please use the main assistant mode for a full answer."
        )
        return True

    def run(self) -> None:
        """Run the interactive assistant loop."""

        self.say(build_help_text())

        while True:
            try:
                command = self.input_fn("Voice command> ")
            except (EOFError, KeyboardInterrupt):
                self.say("Closing Voice Assistant mode.")
                break

            should_continue = self.handle_command(command)
            if not should_continue:
                break


def run_voice_assistant_mode() -> None:
    """Entry point used by app/main.py or standalone module execution."""

    session = VoiceAssistantSession()
    session.run()


if __name__ == "__main__":
    run_voice_assistant_mode()
