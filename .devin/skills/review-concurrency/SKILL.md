---
name: review-concurrency
description: Run the concurrency reviewer in its own subagent
agent: concurrency-reviewer
---

Review $ARGUMENTS for concurrency defects (default: all of `src/`) and write
`review-out/concurrency.json`.
