#!/usr/bin/env python3
"""PostToolUse hook: after the agent edits a Python file, run the tests and feed back the result."""

import json
import os
import subprocess
import sys

PATH_KEYS = ("file_path", "path", "target_file", "filename")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    tool_input = payload.get("tool_input") or {}
    path = next((tool_input[k] for k in PATH_KEYS if isinstance(tool_input.get(k), str)), "")
    if not path.endswith(".py"):
        return 0
    root = os.environ.get("DEVIN_PROJECT_DIR", ".")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-x", "--no-header"],
        cwd=root, capture_output=True, text=True, timeout=110,
    )
    tail = "\n".join(proc.stdout.strip().splitlines()[-15:])
    status = "passed" if proc.returncode == 0 else "FAILED"
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": f"Test run after editing {path}: {status}\n{tail}",
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
