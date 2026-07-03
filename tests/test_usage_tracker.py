from app.usage_tracker import DailyUsageTracker


def test_usage_tracker_records_tokens(tmp_path):
    """
    Test that DailyUsageTracker stores token usage for today.
    """

    usage_file = tmp_path / "groq_usage.json"

    tracker = DailyUsageTracker(
        usage_file_path=str(usage_file),
        daily_token_limit=1000,
    )

    status = tracker.record_usage(250)

    assert status["tokens_used"] == 250
    assert status["daily_token_limit"] == 1000
    assert status["remaining_tokens"] == 750
    assert status["usage_percent"] == 25.0


def test_usage_tracker_warns_near_limit(tmp_path):
    """
    Test that DailyUsageTracker warns when usage crosses the warning threshold.
    """

    usage_file = tmp_path / "groq_usage.json"

    tracker = DailyUsageTracker(
        usage_file_path=str(usage_file),
        daily_token_limit=1000,
        warning_threshold=0.9,
    )

    status = tracker.record_usage(950)

    assert status["tokens_used"] == 950
    assert status["remaining_tokens"] == 50
    assert "Warning" in status["warning_message"]


def test_usage_tracker_warns_when_limit_finished(tmp_path):
    """
    Test that DailyUsageTracker warns when the daily limit is finished.
    """

    usage_file = tmp_path / "groq_usage.json"

    tracker = DailyUsageTracker(
        usage_file_path=str(usage_file),
        daily_token_limit=1000,
    )

    status = tracker.record_usage(1200)

    assert status["tokens_used"] == 1200
    assert status["remaining_tokens"] == 0
    assert "daily token limit" in status["warning_message"]