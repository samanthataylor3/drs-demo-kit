---
name: check-threading
description: Quick thread-safety check of one file against a specific change, using the concurrency reviewer profile. For use while developing, outside the review pipeline.
agent: concurrency-reviewer
---

A developer is changing $ARGUMENTS and wants a fast thread-safety check before committing.
The first word is the file. The rest describes the change and the threads involved.

- Review only that file, plus code under `src/` that touches the same shared state.
- Focus on interleavings the described change could introduce or expose. Skip issues that predate it.
- Report only high and medium findings.
- Write the findings to `review-out/scratch/threading-check.json`, not `review-out/concurrency.json`,
  so this check does not overwrite the pipeline's results.
