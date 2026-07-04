from app.super_phase_1_brain import AssistantBrain, IntentName, SafetyLevel, decide_command


def test_document_question_intent():
    decision = decide_command("Ask my robotics PDFs what DH parameters mean")
    assert decision.intent == IntentName.ASK_DOCUMENTS
    assert decision.safety_level == SafetyLevel.READ_ONLY
    assert decision.needs_confirmation is False
    assert decision.confidence > 0


def test_summarize_document_extracts_path():
    decision = decide_command("Summarize this file ~/Documents/robotics.pdf")
    assert decision.intent == IntentName.SUMMARIZE_DOCUMENTS
    assert "~/Documents/robotics.pdf" in decision.extracted_paths


def test_file_search_intent():
    brain = AssistantBrain()
    decision = brain.decide("Find files named internship CV in Downloads")
    assert decision.intent == IntentName.SEARCH_FILES
    assert decision.safety_level == SafetyLevel.READ_ONLY


def test_document_creation_intent():
    decision = decide_command("Create a Word report about my project progress")
    assert decision.intent == IntentName.CREATE_DOCUMENT
    assert decision.safety_level == SafetyLevel.SAFE


def test_document_editing_requires_confirmation():
    decision = decide_command("Replace text in my report.docx")
    assert decision.intent == IntentName.EDIT_DOCUMENT
    assert decision.needs_confirmation is True
    assert decision.safety_level == SafetyLevel.NEEDS_CONFIRMATION


def test_destructive_command_becomes_high_risk():
    decision = decide_command("Delete duplicate photos in ~/Pictures")
    assert decision.intent == IntentName.MANAGE_IMAGES
    assert decision.safety_level == SafetyLevel.HIGH_RISK
    assert decision.needs_confirmation is True
    assert decision.warnings


def test_memory_add_intent():
    decision = decide_command("Remember that my project folder is ~/inside-buddy")
    assert decision.intent == IntentName.MEMORY_ADD
    assert decision.safety_level == SafetyLevel.SAFE


def test_system_health_intent():
    decision = decide_command("Run health check and pytest")
    assert decision.intent == IntentName.SYSTEM_HEALTH
    assert decision.safety_level == SafetyLevel.READ_ONLY


def test_unknown_for_empty_command():
    decision = decide_command("")
    assert decision.intent == IntentName.UNKNOWN
    assert decision.safety_level == SafetyLevel.UNSUPPORTED


def test_examples_are_available():
    brain = AssistantBrain()
    assert len(brain.examples()) >= 5
    assert "ask_documents" in brain.available_intents()
