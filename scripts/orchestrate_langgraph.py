"""The same review pipeline as scripts/orchestrate.py, written as a LangGraph graph.

Reference for teams that already use LangGraph. Devin does the work in each node;
LangGraph owns the control flow. The stage commands, output checks and retries are
reused from orchestrate.py, so both scripts run identical `devin -p` stages.

    START -> reset -+-> concurrency -+-> validate --(both ok)--> present -> END
                    +-> correctness -+            \\--(missing)--> END

Usage:
    python3 -m pip install langgraph
    python3 scripts/orchestrate_langgraph.py --dry-run         print the stage commands only
    python3 scripts/orchestrate_langgraph.py                   run the pipeline
    python3 scripts/orchestrate_langgraph.py --approve         pause for a human before the presenter
    python3 scripts/orchestrate_langgraph.py --draw            print the graph as Mermaid
"""

from __future__ import annotations

import argparse
import operator
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from orchestrate import OUT, REPORT, REVIEWERS, run_stage, valid_findings  # noqa: E402

try:
    with warnings.catch_warnings(record=True):
        from typing_extensions import Annotated, TypedDict
        from langgraph.checkpoint.memory import MemorySaver
        from langgraph.graph import END, START, StateGraph
except ImportError:
    sys.exit("LangGraph is not installed. Run: python3 -m pip install langgraph")


class State(TypedDict):
    dry_run: bool
    reviewers_ok: Annotated[dict, operator.or_]
    report_ok: bool


def reset(state: State) -> dict:
    OUT.mkdir(exist_ok=True)
    if not state["dry_run"]:
        for stale in [*REVIEWERS.values(), REPORT]:
            stale.unlink(missing_ok=True)
    return {}


def reviewer(name: str):
    path = REVIEWERS[name]

    def node(state: State) -> dict:
        ok = run_stage(name, lambda: valid_findings(path), state["dry_run"])
        return {"reviewers_ok": {name: ok}}

    return node


def validate(state: State) -> dict:
    failed = [name for name in REVIEWERS if not state["reviewers_ok"].get(name)]
    if failed:
        print(f"Stopping before the presenter: {', '.join(failed)} produced no valid findings.")
    return {}


def route(state: State) -> str:
    return "present" if all(state["reviewers_ok"].get(n) for n in REVIEWERS) else END


def present(state: State) -> dict:
    return {"report_ok": run_stage("present", REPORT.exists, state["dry_run"])}


def build(approve: bool):
    graph = StateGraph(State)
    graph.add_node("reset", reset)
    for name in REVIEWERS:
        graph.add_node(name, reviewer(name))
    graph.add_node("validate", validate)
    graph.add_node("present", present)

    graph.add_edge(START, "reset")
    for name in REVIEWERS:
        graph.add_edge("reset", name)
    graph.add_edge(list(REVIEWERS), "validate")
    graph.add_conditional_edges("validate", route, ["present", END])
    graph.add_edge("present", END)

    if approve:
        return graph.compile(checkpointer=MemorySaver(), interrupt_before=["present"])
    return graph.compile()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--approve", action="store_true", help="pause for approval before the presenter")
    parser.add_argument("--draw", action="store_true", help="print the graph as Mermaid and exit")
    args = parser.parse_args()

    app = build(args.approve)
    if args.draw:
        print(app.get_graph().draw_mermaid())
        return 0

    config = {"configurable": {"thread_id": "review"}}
    state = app.invoke({"dry_run": args.dry_run, "reviewers_ok": {}, "report_ok": False}, config)
    if args.approve and app.get_state(config).next:
        input("Reviewers finished. Press Enter to run the presenter, or Ctrl+C to stop. ")
        state = app.invoke(None, config)

    if not state.get("report_ok"):
        print("Presenter did not run or did not write review-out/REPORT.md.")
        return 1
    print("Done:", REPORT if not args.dry_run else "(dry run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
