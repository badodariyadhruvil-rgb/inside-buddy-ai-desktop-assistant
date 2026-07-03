from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def log_file_action(
    action: str,
    details: dict[str, Any],
    log_path: str | Path = "storage/file_actions.log",
) -> Path:
    log_file = Path(log_path).expanduser()
    log_file.parent.mkdir(parents=True, exist_ok=True)

    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "action": action,
        "details": details,
    }

    with log_file.open("a", encoding="utf-8") as opened_log:
        opened_log.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return log_file.resolve()