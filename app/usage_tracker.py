import json
from datetime import date
from pathlib import Path
from typing import Any, Dict


class DailyUsageTracker:
    """
    Tracks approximate daily LLM token usage.

    Why approximate?
    The API returns token usage after each successful request.
    We save that total locally in storage/groq_usage.json.

    This helps Inside Buddy warn you before your daily free limit is finished.
    """

    def __init__(
        self,
        usage_file_path: str = "storage/groq_usage.json",
        daily_token_limit: int = 500_000,
        warning_threshold: float = 0.9,
    ):
        self.usage_file_path = Path(usage_file_path)
        self.daily_token_limit = daily_token_limit
        self.warning_threshold = warning_threshold

    def record_usage(self, tokens_used: int) -> Dict[str, Any]:
        """
        Add tokens used by one API call to today's usage.
        """

        usage_data = self._load_usage_data()
        today = self._today()

        if usage_data.get("date") != today:
            usage_data = {
                "date": today,
                "tokens_used": 0,
            }

        usage_data["tokens_used"] += max(0, int(tokens_used))
        self._save_usage_data(usage_data)

        return self.get_status()

    def get_status(self) -> Dict[str, Any]:
        """
        Return today's token usage status.
        """

        usage_data = self._load_usage_data()
        today = self._today()

        if usage_data.get("date") != today:
            tokens_used = 0
        else:
            tokens_used = int(usage_data.get("tokens_used", 0))

        remaining_tokens = max(0, self.daily_token_limit - tokens_used)
        usage_ratio = tokens_used / self.daily_token_limit

        warning_message = ""

        if tokens_used >= self.daily_token_limit:
            warning_message = (
                "Groq daily token limit is likely finished. "
                "Inside Buddy will use local extractive answers until the limit resets."
            )
        elif usage_ratio >= self.warning_threshold:
            warning_message = (
                "Warning: Groq daily token usage is above "
                f"{int(self.warning_threshold * 100)}%."
            )

        return {
            "date": today,
            "tokens_used": tokens_used,
            "daily_token_limit": self.daily_token_limit,
            "remaining_tokens": remaining_tokens,
            "usage_percent": round(usage_ratio * 100, 2),
            "warning_message": warning_message,
        }

    def _load_usage_data(self) -> Dict[str, Any]:
        """
        Load usage data from JSON file.
        """

        if not self.usage_file_path.exists():
            return {
                "date": self._today(),
                "tokens_used": 0,
            }

        try:
            with self.usage_file_path.open("r", encoding="utf-8") as file:
                return json.load(file)
        except json.JSONDecodeError:
            return {
                "date": self._today(),
                "tokens_used": 0,
            }

    def _save_usage_data(self, usage_data: Dict[str, Any]) -> None:
        """
        Save usage data to JSON file.
        """

        self.usage_file_path.parent.mkdir(parents=True, exist_ok=True)

        with self.usage_file_path.open("w", encoding="utf-8") as file:
            json.dump(usage_data, file, indent=2)

    def _today(self) -> str:
        """
        Return today's date as YYYY-MM-DD.
        """

        return date.today().isoformat()