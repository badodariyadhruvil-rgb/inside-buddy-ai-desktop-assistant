from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from app.computer_automation import AutomationResult


@dataclass(frozen=True)
class AutomationHistoryEntry:
    timestamp: str
    action: str
    success: bool
    message: str
    user_command: str | None = None
    details: dict[str, object] = field(default_factory=dict)


class AutomationHistory:
    """
    Stores automation history as JSON Lines.

    JSONL means:
    - one automation action per line
    - easy to append
    - easy to read later
    - safe for logs
    """

    def __init__(self, history_path: Path | str = "storage/automation_history.jsonl") -> None:
        self.history_path = Path(history_path).expanduser().resolve()
        self.history_path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        result: AutomationResult,
        user_command: str | None = None,
    ) -> AutomationHistoryEntry:
        entry = AutomationHistoryEntry(
            timestamp=datetime.now(timezone.utc).isoformat(),
            action=result.action,
            success=result.success,
            message=result.message,
            user_command=user_command,
            details=result.details,
        )

        with self.history_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")

        return entry

    def read_recent(self, limit: int = 10) -> list[AutomationHistoryEntry]:
        if limit <= 0:
            return []

        if not self.history_path.exists():
            return []

        lines = self.history_path.read_text(encoding="utf-8").splitlines()
        recent_lines = lines[-limit:]

        entries: list[AutomationHistoryEntry] = []

        for line in recent_lines:
            if not line.strip():
                continue

            data = json.loads(line)
            entries.append(
                AutomationHistoryEntry(
                    timestamp=data["timestamp"],
                    action=data["action"],
                    success=bool(data["success"]),
                    message=data["message"],
                    user_command=data.get("user_command"),
                    details=data.get("details", {}),
                )
            )

        return entries

    def clear(self) -> None:
        self.history_path.write_text("", encoding="utf-8")
