from app.voice_assistant import (
    VoiceAssistantSession,
    VoiceAssistantSettings,
    build_help_text,
    build_status_text,
    normalize_command,
    parse_voice_command,
    speak_text,
)


def test_normalize_command_removes_extra_spaces_and_lowercases():
    assert normalize_command("  Open   Calculator PLEASE  ") == "open calculator please"


def test_parse_empty_command():
    intent = parse_voice_command("   ")
    assert intent.name == "empty"


def test_parse_exit_command():
    intent = parse_voice_command("exit")
    assert intent.name == "exit"


def test_parse_help_command():
    intent = parse_voice_command("what can you do")
    assert intent.name == "help"


def test_parse_status_command():
    intent = parse_voice_command("inside buddy status")
    assert intent.name == "status"


def test_parse_speak_command():
    intent = parse_voice_command("say hello inside buddy")
    assert intent.name == "speak"
    assert intent.argument == "hello"


def test_parse_search_files_command():
    intent = parse_voice_command("search files resume")
    assert intent.name == "search_files"
    assert intent.argument == "resume"


def test_parse_computer_automation_open_command():
    intent = parse_voice_command("open calculator")
    assert intent.name == "computer_automation"
    assert intent.argument == "open calculator"
    assert intent.requires_confirmation is True


def test_parse_general_question():
    intent = parse_voice_command("summarize my robotics notes")
    assert intent.name == "general_question"
    assert intent.argument == "summarize my robotics notes"


def test_help_text_is_user_friendly():
    text = build_help_text()
    assert "Voice Assistant mode is ready" in text
    assert "open calculator" in text


def test_status_text_mentions_voice_assistant():
    text = build_status_text()
    assert "Voice Assistant" in text


def test_speak_text_disabled_returns_false():
    settings = VoiceAssistantSettings(tts_enabled=False)
    assert speak_text("hello", settings) is False


def test_session_handles_help_command():
    outputs = []
    spoken = []

    session = VoiceAssistantSession(
        output_fn=outputs.append,
        speaker=lambda text, settings=None: spoken.append(text) or True,
        settings=VoiceAssistantSettings(tts_enabled=False),
    )

    keep_running = session.handle_command("help")

    assert keep_running is True
    assert any("Voice Assistant mode is ready" in item for item in outputs)
    assert any("Voice Assistant mode is ready" in item for item in spoken)


def test_session_handles_exit_command():
    outputs = []

    session = VoiceAssistantSession(
        output_fn=outputs.append,
        speaker=lambda text, settings=None: True,
        settings=VoiceAssistantSettings(tts_enabled=False),
    )

    keep_running = session.handle_command("exit")

    assert keep_running is False
    assert any("Closing Voice Assistant mode" in item for item in outputs)
