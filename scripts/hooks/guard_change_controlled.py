#!/usr/bin/env python3
"""PreToolUse hook: block agent edits to change-controlled files.

A file is change-controlled when it contains the marker CHANGE-CONTROLLED.
Set DRS_CHANGE_REQUEST (for example CR-1234) to allow the edit.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

MARKER = "CHANGE-CONTROLLED"
PATH_KEYS = ("file_path", "path", "target_file", "filename")


def target(tool_input: dict) -> str | None:
    for key in PATH_KEYS:
        if isinstance(tool_input.get(key), str):
            return tool_input[key]
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    raw = target(payload.get("tool_input") or {})
    if not raw:
        return 0
    root = Path(os.environ.get("DEVIN_PROJECT_DIR", "."))
    path = Path(raw) if Path(raw).is_absolute() else root / raw
    try:
        controlled = MARKER in path.read_text(errors="ignore")
    except OSError:
        return 0
    if controlled and not os.environ.get("DRS_CHANGE_REQUEST"):
        print(json.dumps({
            "decision": "block",
            "reason": f"{raw} is change-controlled (it mirrors the ICD). Leave it unchanged, "
                      "or ask the user for an approved change request number.",
        }))
    return 0


if __name__ == "__main__":
    sys.exit(main())

