"""Deterministic review pipeline driven from outside the agent (the LangGraph-style option).

Each stage is a separate headless `devin -p` run, so each reviewer gets a fresh context by
construction. The script, not a model, decides the order and checks every stage's output.

    Orchestrator (this script) -+- concurrency  -+
                                +- correctness  -+-> presenter -> review-out/REPORT.md

Usage:
    python scripts/orchestrate.py            # run the pipeline
    python scripts/orchestrate.py --dry-run  # print the stage commands only
Env:
    DEVIN_BIN               CLI binary (default: devin)
    DEVIN_PERMISSION_MODE   default: accept-edits
    DEVIN_MODEL             optional --model for every stage
"""

import argparse
import json
import os
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "review-out"
REVIEWERS = {"concurrency": OUT / "concurrency.json", "correctness": OUT / "correctness.json"}
REPORT = OUT / "REPORT.md"
RETRIES = 1


def command(stage: str) -> list[str]:
    cmd = [os.environ.get("DEVIN_BIN", "devin")]
    if model := os.environ.get("DEVIN_MODEL"):
        cmd += ["--model", model]
    cmd += [
        "--permission-mode", os.environ.get("DEVIN_PERMISSION_MODE", "accept-edits"),
        "--respect-workspace-trust", "false",
        "--export", str(OUT / f"{stage}.atif.json"),
        "--prompt-file", str(ROOT / "prompts" / f"{stage}.md"),
        "-p",
    ]
    return cmd


def valid_findings(path: Path) -> bool:
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return False
    return data.get("status") == "complete" and isinstance(data.get("findings"), list)


def run_stage(stage: str, check, dry_run: bool) -> bool:
    cmd = command(stage)
    for attempt in range(1 + RETRIES):
        print(f"[{stage}] attempt {attempt + 1}: {shlex.join(cmd)}", flush=True)
        if dry_run:
            return True
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        (OUT / f"{stage}.log").write_text(result.stdout + result.stderr)
        if result.returncode == 0 and check():
            print(f"[{stage}] ok", flush=True)
            return True
        print(f"[{stage}] failed (exit {result.returncode}); see review-out/{stage}.log", flush=True)
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    OUT.mkdir(exist_ok=True)
    if not args.dry_run:
        for stale in [*REVIEWERS.values(), REPORT]:
            stale.unlink(missing_ok=True)

    with ThreadPoolExecutor(max_workers=len(REVIEWERS)) as pool:
        futures = {
            name: pool.submit(run_stage, name, lambda p=path: valid_findings(p), args.dry_run)
            for name, path in REVIEWERS.items()
        }
        failed = [name for name, f in futures.items() if not f.result()]
    if failed:
        print(f"Stopping before the presenter: {', '.join(failed)} produced no valid findings.")
        return 1

    if not run_stage("present", REPORT.exists, args.dry_run):
        print("Presenter did not write review-out/REPORT.md.")
        return 1
    print("Done:", REPORT if not args.dry_run else "(dry run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
