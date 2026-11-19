#!/usr/bin/env python3
"""Minimal MCP server (stdio, JSON-RPC 2.0) for requirements traceability.

Standard library only, so it runs on an air-gapped workstation.
Reads docs/requirements.json from the repository root.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQS = ROOT / "docs" / "requirements.json"

TOOLS = [
    {
        "name": "get_requirement",
        "description": "Return one requirement by ID, for example CRD-001.",
        "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]},
    },
    {
        "name": "search_requirements",
        "description": "Find requirements whose ID, title or text contains the query.",
        "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    },
    {
        "name": "trace_file",
        "description": "List the requirements a source file implements and the tests that verify them.",
        "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
    },
]


def load() -> list[dict]:
    return json.loads(REQS.read_text())["requirements"]


def call(name: str, args: dict) -> object:
    reqs = load()
    if name == "get_requirement":
        rid = args["id"].strip().upper()
        return next((r for r in reqs if r["id"] == rid), {"error": f"no requirement {rid}"})
    if name == "search_requirements":
        q = args["query"].lower()
        return [r for r in reqs if q in (r["id"] + " " + r["title"] + " " + r["text"]).lower()]
    if name == "trace_file":
        path = args["path"].lstrip("./")
        return [r for r in reqs if path in r["implemented_in"]]
    raise KeyError(name)


def handle(msg: dict) -> dict | None:
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:
        return None
    if method == "initialize":
        version = msg.get("params", {}).get("protocolVersion", "2025-06-18")
        result = {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "requirements", "version": "0.1.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = msg.get("params", {})
        try:
            data = call(params.get("name", ""), params.get("arguments") or {})
        except KeyError as exc:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"unknown tool or argument: {exc}"}}
        result = {"content": [{"type": "text", "text": json.dumps(data, indent=2)}], "isError": False}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        reply = handle(json.loads(line))
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()

