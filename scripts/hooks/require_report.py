"""Stop hook: once reviewer findings exist, the agent may not finish until REPORT.md is current.

Blocks at most once per stop attempt (honours stop_hook_active) so it cannot loop forever.
"""

import json
import os
import sys
from pathlib import Path

FINDINGS = ("concurrency.json", "correctness.json")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        payload = {}
    if payload.get("stop_hook_active"):
        return 0

    out = Path(os.environ.get("DEVIN_PROJECT_DIR", ".")) / "review-out"
    present = [out / name for name in FINDINGS if (out / name).exists()]
    if not present:
        return 0

    report = out / "REPORT.md"
    newest_finding = max(p.stat().st_mtime for p in present)
    if report.exists() and report.stat().st_mtime >= newest_finding:
        return 0

    missing = [name for name in FINDINGS if not (out / name).exists()]
    reason = "Reviewer findings exist but review-out/REPORT.md is missing or older than them. "
    if missing:
        reason += f"Still missing: {', '.join(missing)}; invoke the matching reviewer skill first. "
    reason += (
        "If you are the orchestrator, invoke the /review-present skill before stopping. "
        "If you are a reviewer subagent, you may stop."
    )
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
