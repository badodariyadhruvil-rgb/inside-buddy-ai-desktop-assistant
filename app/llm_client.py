import os
from typing import Any, Dict, Optional

from app.usage_tracker import DailyUsageTracker


class LLMClient:
    """
    LLMClient connects Inside Buddy to Groq using an OpenAI-compatible API.

    It supports:
    - Groq API key through GROQ_API_KEY
    - Groq base URL
    - Daily token tracking
    - Rate-limit detection
    - Safe fallback when the API fails
    """

    def __init__(
        self,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        usage_tracker: Optional[DailyUsageTracker] = None,
    ):
        self.model = model or os.getenv("INSIDE_BUDDY_LLM_MODEL", "llama-3.1-8b-instant")
        self.base_url = base_url or os.getenv(
            "INSIDE_BUDDY_LLM_BASE_URL",
            "https://api.groq.com/openai/v1",
        )
        self.usage_tracker = usage_tracker or DailyUsageTracker()

        self.last_error = ""
        self.last_status_message = ""
        self.last_usage_status: Dict[str, Any] = {}
        self.last_rate_limit_headers: Dict[str, Any] = {}

    def is_available(self) -> bool:
        """
        Check whether Groq API key is available.
        """

        return bool(os.getenv("GROQ_API_KEY"))

    def generate_answer(self, question: str, context: str) -> Optional[str]:
        """
        Generate an answer using Groq.

        If Groq is unavailable or fails, return None.
        Then AnswerEngine will fallback to local extractive answer mode.
        """

        self.last_error = ""
        self.last_status_message = ""
        self.last_usage_status = self.usage_tracker.get_status()
        self.last_rate_limit_headers = {}

        if not self.is_available():
            self.last_status_message = "Groq API key not found. Using local extractive answer mode."
            return None

        if not context.strip():
            self.last_status_message = "No context available for Groq. Using local extractive answer mode."
            return None

        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=os.getenv("GROQ_API_KEY"),
                base_url=self.base_url,
            )

            raw_response = client.chat.completions.with_raw_response.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are Inside Buddy, a local-document question-answering assistant. "
                            "Answer only using the provided context. "
                            "Do not guess. "
                            "If the answer is not present in the context, say: "
                            "'I could not find this information in the indexed documents.' "
                            "Keep the answer clear and beginner-friendly. "
                            "Mention source numbers like [Source 1] when useful."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Question:\n{question}\n\n"
                            f"Context:\n{context}\n\n"
                            "Answer:"
                        ),
                    },
                ],
                temperature=0.2,
            )

            self.last_rate_limit_headers = self._extract_rate_limit_headers(raw_response.headers)

            response = raw_response.parse()
            answer_text = response.choices[0].message.content

            total_tokens = 0

            if response.usage:
                total_tokens = int(response.usage.total_tokens or 0)

            self.last_usage_status = self.usage_tracker.record_usage(total_tokens)

            if self.last_usage_status.get("warning_message"):
                self.last_status_message = self.last_usage_status["warning_message"]
            else:
                self.last_status_message = "Groq answer generated successfully."

            if not answer_text:
                self.last_status_message = "Groq returned an empty answer. Using local extractive answer mode."
                return None

            return answer_text.strip()

        except Exception as error:
            status_code = getattr(error, "status_code", None)
            self.last_error = str(error)

            if status_code == 429:
                self.last_status_message = (
                    "Groq rate limit reached. "
                    "Inside Buddy is using local extractive answer mode. "
                    "Try again after the reset time or tomorrow."
                )
            else:
                self.last_status_message = (
                    "Groq API call failed. "
                    "Inside Buddy is using local extractive answer mode."
                )

            return None

    def _extract_rate_limit_headers(self, headers) -> Dict[str, Any]:
        """
        Extract useful rate-limit headers when available.
        """

        useful_header_names = [
            "x-ratelimit-limit-requests",
            "x-ratelimit-remaining-requests",
            "x-ratelimit-reset-requests",
            "x-ratelimit-limit-tokens",
            "x-ratelimit-remaining-tokens",
            "x-ratelimit-reset-tokens",
        ]

        extracted_headers = {}

        for header_name in useful_header_names:
            value = headers.get(header_name)

            if value is not None:
                extracted_headers[header_name] = value

        return extracted_headers