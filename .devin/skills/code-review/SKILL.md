---
name: code-review
description: Orchestrated review. Concurrency and correctness reviewers in isolated subagents, then the presenter. Invoke from the main agent.
---

You are the orchestrator. You coordinate; you do not review code yourself.

1. Delete any old files in `review-out/` and create the folder if it is missing.
2. Invoke the /review-concurrency skill on $ARGUMENTS (default: `src/`).
3. Invoke the /review-correctness skill on the same target.
4. Confirm both `review-out/concurrency.json` and `review-out/correctness.json` exist and parse.
   If one is missing, invoke that reviewer skill once more. Do not write findings yourself.
5. Invoke the /review-present skill.
6. Confirm `review-out/REPORT.md` exists, then reply with its summary paragraph and path.

Never do steps 2, 3 or 5 inline. Each one runs as its own subagent through its skill.
