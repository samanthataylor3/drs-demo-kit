"""Checks for the demo's hooks and the requirements MCP server."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str], payload: str, env: dict | None = None) -> str:
    full_env = {**os.environ, "DEVIN_PROJECT_DIR": str(ROOT), **(env or {})}
    full_env.pop("DRS_CHANGE_REQUEST", None) if env is None else None
    return subprocess.run(cmd, input=payload, capture_output=True, text=True, env=full_env, cwd=ROOT).stdout


def guard(path: str, env: dict | None = None) -> str:
    payload = json.dumps({"tool_name": "edit", "tool_input": {"file_path": path}})
    return run([sys.executable, "scripts/hooks/guard_change_controlled.py"], payload, env)


def test_guard_blocks_change_controlled_file() -> None:
    assert json.loads(guard("src/tracker/icd.py"))["decision"] == "block"


def test_guard_allows_ordinary_file() -> None:
    assert guard("src/tracker/coords.py") == ""


def test_guard_allows_with_change_request() -> None:
    assert guard("src/tracker/icd.py", {"DRS_CHANGE_REQUEST": "CR-1234"}) == ""


def test_requirements_mcp_round_trip() -> None:
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "trace_file", "arguments": {"path": "src/tracker/coords.py"}}},
    ]
    out = run([sys.executable, "tools/requirements_mcp/server.py"], "\n".join(json.dumps(m) for m in msgs) + "\n")
    replies = [json.loads(line) for line in out.splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3]
    assert {t["name"] for t in replies[1]["result"]["tools"]} == {"get_requirement", "search_requirements", "trace_file"}
    traced = json.loads(replies[2]["result"]["content"][0]["text"])
    assert {r["id"] for r in traced} == {"CRD-001", "CRD-002"}
