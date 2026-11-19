#!/usr/bin/env bash
# Reset the demo between runs. --fallback also copies the saved report into review-out/.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf review-out
git checkout -- src tests
git clean -fdq -- src tests
if [[ "${1:-}" == "--fallback" ]]; then
  mkdir -p review-out && cp fallback/*.json fallback/REPORT.md review-out/
  echo "review-out/ restored from fallback/"
fi
git worktree list
echo "Reset done. Remove leftover worktrees with: git worktree remove <path>"
