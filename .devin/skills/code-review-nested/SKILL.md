---
name: code-review-nested
description: ANTI-PATTERN for the demo. Same orchestrator, but the orchestrator itself runs as a subagent, so the reviewer skills run inline in its context.
subagent: true
---

1. Create `review-out/` if it is missing.
2. Invoke the /review-concurrency skill on `src/`.
3. Invoke the /review-correctness skill on `src/`.
4. Invoke the /review-present skill.
