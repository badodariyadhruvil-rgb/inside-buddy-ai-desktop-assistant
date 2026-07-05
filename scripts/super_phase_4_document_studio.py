#!/usr/bin/env python3
"""CLI wrapper for Inside Buddy Super Phase 4 Document Studio."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.super_phase_4_document_studio import main


if __name__ == "__main__":
    raise SystemExit(main())
