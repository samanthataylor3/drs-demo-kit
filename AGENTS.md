# Project rules

- Code under review lives in `src/tracker/`: a toy radar track processor (CA-CFAR detection, polar-to-ENU conversion, gated association, M-of-N confirmation, one ingest thread per radar).
- Units at every interface: metres, seconds, and degrees with azimuth clockwise from true north. Radians only inside trig calls.
- Review agents never modify `src/tracker/`.
- Review artifacts go in `review-out/` only. That folder is the contract between agents:
  - `review-out/concurrency.json` and `review-out/correctness.json` from the reviewers
  - `review-out/REPORT.md` from the presenter
- Findings JSON shape: `{"reviewer": str, "status": "complete", "findings": [{"id": str, "severity": "high"|"medium"|"low", "file": str, "line": int, "title": str, "evidence": str, "fix": str}]}`
- Cite file paths and line numbers for every finding. No finding without evidence.
- Files marked `CHANGE-CONTROLLED` (for example `src/tracker/icd.py`) mirror the ICD. Do not edit them without an approved change request; a PreToolUse hook enforces this.
- Look up requirements with the `requirements` MCP server before fixing a finding. Use the /fix-finding skill for fixes: test first, then the smallest change.
- Finding IDs: `CONC-1`, `CONC-2`, ... from the concurrency reviewer; `CORR-1`, `CORR-2`, ... from the correctness reviewer, numbered by severity (highest first).
