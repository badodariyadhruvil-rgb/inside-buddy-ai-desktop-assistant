from app.llm_client import LLMClient
from app.usage_tracker import DailyUsageTracker


def test_llm_client_returns_none_without_api_key(monkeypatch, tmp_path):
    """
    Test that LLMClient safely falls back when GROQ_API_KEY is missing.
    """

    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    usage_file = tmp_path / "groq_usage.json"

    tracker = DailyUsageTracker(
        usage_file_path=str(usage_file),
        daily_token_limit=1000,
    )

    client = LLMClient(
        model="llama-3.1-8b-instant",
        base_url="https://api.groq.com/openai/v1",
        usage_tracker=tracker,
    )

    answer = client.generate_answer(
        question="What is Inside Buddy?",
        context="Inside Buddy is a local document assistant.",
    )

    assert answer is None
    assert "Groq API key not found" in client.last_status_message


def test_llm_client_returns_none_without_context(monkeypatch, tmp_path):
    """
    Test that LLMClient does not call Groq when context is empty.
    """

    monkeypatch.setenv("GROQ_API_KEY", "fake-test-key")

    usage_file = tmp_path / "groq_usage.json"

    tracker = DailyUsageTracker(
        usage_file_path=str(usage_file),
        daily_token_limit=1000,
    )

    client = LLMClient(
        model="llama-3.1-8b-instant",
        base_url="https://api.groq.com/openai/v1",
        usage_tracker=tracker,
    )

    answer = client.generate_answer(
        question="What is Inside Buddy?",
        context="",
    )

    assert answer is None
    assert "No context available" in client.last_status_message