#!/usr/bin/env python3
"""Tiny OTLP/HTTP receiver for viewing Devin CLI telemetry on one machine.

Run it, then point the CLI at it (see otel/config.example.json). Prints one line per
log record. Use OTEL_EXPORTER_OTLP_PROTOCOL=http/json so the payload is readable;
protobuf payloads are counted, not decoded. Not a production collector.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 4318


def attrs(items: list[dict]) -> dict:
    out = {}
    for a in items or []:
        v = a.get("value", {})
        out[a.get("key")] = next(iter(v.values()), None) if v else None
    return out


def summarize(path: str, body: dict) -> list[str]:
    lines = []
    if path.endswith("/v1/logs"):
        for rl in body.get("resourceLogs", []):
            for sl in rl.get("scopeLogs", []):
                for rec in sl.get("logRecords", []):
                    a = attrs(rec.get("attributes"))
                    name = a.get("event.name") or rec.get("body", {}).get("stringValue", "log")
                    keep = {k: a[k] for k in ("session.id", "tool_name", "model", "success") if k in a}
                    lines.append(f"log    {name}  {json.dumps(keep)}")
    elif path.endswith("/v1/metrics"):
        for rm in body.get("resourceMetrics", []):
            for sm in rm.get("scopeMetrics", []):
                for m in sm.get("metrics", []):
                    lines.append(f"metric {m.get('name')}")
    return lines


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if "json" in (self.headers.get("Content-Type") or ""):
            for line in summarize(self.path, json.loads(raw or b"{}")):
                print(line, flush=True)
        else:
            print(f"{self.path}: {len(raw)} bytes (protobuf; set http/json to decode)", flush=True)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *args) -> None:
        pass


if __name__ == "__main__":
    print(f"OTLP sink on http://localhost:{PORT}", flush=True)
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
