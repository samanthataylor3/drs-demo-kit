---
name: fix-finding
description: Fix one finding from review-out/REPORT.md test-first, traced to its requirement. Use after /code-review, ideally in Plan mode and a new worktree.
---

Fix the finding $ARGUMENTS (a finding ID such as `C-1`, or a short title) from `review-out/REPORT.md`.

1. Read the finding in `review-out/REPORT.md` and the matching entry in the reviewer JSON.
2. Call the `requirements` MCP tool `trace_file` on the finding's file, then `get_requirement`
   on the requirement the finding breaks. Quote the requirement ID and text in the plan.
3. Write a test in `tests/` that fails because of the finding. Run `python3 -m pytest -q` and
   confirm it fails for the expected reason.
4. Make the smallest fix in `src/tracker/` that makes the test pass. Do not edit files marked
   CHANGE-CONTROLLED; a hook blocks it.
5. Run the full suite. The PostToolUse hook also reports test results after each edit.
6. Reply with the requirement ID, the test name, the diff summary and the test result.
