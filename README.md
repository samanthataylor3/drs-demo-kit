# Orchestrated code review with Devin Local: demo kit

A small repo that shows three ways to control a multi-agent review in **Devin Local (Desktop + CLI)**,
using only repo files. No Devin Cloud, no plugins, no marketplace.

```
Orchestrator ─┬─ Concurrency ─┐
              └─ Correctness ─┴─→ Presenter → review-out/REPORT.md → human
```

| Problem | Control in this kit | Files |
|---|---|---|
| Reviewers run inside the orchestrator's context | Each reviewer skill is bound to its own subagent profile with `agent:`. The orchestrator is a normal (root) skill, never a subagent. | `.devin/agents/*.md`, `.devin/skills/*/SKILL.md` |
| Presentation step is skipped | `Stop` hook refuses to let the agent finish while findings exist without a current `REPORT.md` | `.devin/hooks.v1.json`, `scripts/hooks/require_report.py` |
| Need a fixed graph (LangGraph-style) | A script runs each stage as its own `devin -p` process, in a fixed order, and validates each output | `scripts/orchestrate.py`, `prompts/*.md` |
| Already standardised on LangGraph | The same stages as a LangGraph graph: parallel reviewers, a join, a conditional edge to the presenter, optional human approval | `scripts/orchestrate_langgraph.py` |

Reset between runs with `bash scripts/reset_demo.sh` (`--fallback` restores a saved report from `fallback/`).

## What's in the repo

- `src/tracker/`: a toy radar track processor (textbook, unclassified) with planted bugs: CA-CFAR detection over range bins, polar-to-ENU conversion, gated nearest-neighbour association, M-of-N confirmation and a track table fed by one thread per radar.
  - Correctness: azimuth difference not wrapped across north (`coords.azimuth_delta`), degrees passed to `math.sin`/`math.cos` (`coords.to_enu`), guard cells averaged into the CFAR noise estimate (`detection.ca_cfar`), off-by-one M-of-N confirmation (`track_table.m_of_n`), instrumented range that drops its endpoints (`association.in_instrumented_range`).
  - Concurrency: track number allocated outside the lock (duplicate numbers); check-then-act in `update`; `prune` scans the table without the lock.
- `tests/`: happy-path tests that pass, so the bugs are not obvious from CI.
- `scripts/prove_bugs.py`: shows every planted bug with no agent involved (backup for the demo).
- `AGENTS.md`: the shared contract (output paths and findings JSON shape).
- `.devin/agents/`: `concurrency-reviewer`, `correctness-reviewer`, `presenter`. Each has its own prompt and tool list. Add `model:` to pin a model per reviewer.
- `.devin/skills/`:
  - `code-review`: the orchestrator. Run `/code-review` from the main agent.
  - `review-concurrency`, `review-correctness`, `review-present`: one stage each, bound with `agent:`.
  - `check-threading`: a second skill on the same `concurrency-reviewer` profile, for a quick check of one file while developing. Shows what belongs in a profile versus a skill.
  - `code-review-nested`: the anti-pattern (`subagent: true` on the orchestrator). Use it to reproduce "reviewers ran in the orchestrator's context".
- `.devin/config.json`: project permission rules (allow tests and read-only git, ask before commit/push/pip, deny `.env*`, `curl`, `wget`, `rm -rf` and edits to `docs/requirements.json`). Admin-enforced rules in the portal still win.
- `.devin/hooks.v1.json`: three hooks.
  - `PreToolUse` on `edit|write` runs `scripts/hooks/guard_change_controlled.py`, which blocks edits to any file containing `CHANGE-CONTROLLED` (here `src/tracker/icd.py`) unless `DRS_CHANGE_REQUEST` is set.
  - `PostToolUse` on `edit|write` runs `scripts/hooks/run_tests.py`, which runs pytest after each Python edit and returns the result to the agent as context.
  - `Stop` runs `scripts/hooks/require_report.py` (see below).
- `.devin/mcp_config.json` + `tools/requirements_mcp/server.py`: a local stdio MCP server (standard library only) with `get_requirement`, `search_requirements` and `trace_file` over `docs/requirements.json`.
- `.devin/skills/fix-finding`: turns a report finding into a failing test plus the smallest fix, citing the requirement it breaks.
- `scripts/otel_sink.py` + `otel/config.example.json`: a throwaway OTLP/HTTP receiver to show CLI telemetry live. Real deployments point `otel.endpoint` at their own collector or SIEM.

## Why reviewers ended up in the orchestrator's context

From the Devin docs on skills: a skill that runs as a subagent does not spawn further subagents when it
invokes other skills; those run inline in its context. So an orchestrator marked `subagent: true`
(or invoked from inside another subagent) runs every reviewer in its own context window. Other causes
to rule out: subagents switched off (Desktop **Subagents (Preview)** toggle, or an admin setting the
default subagent model to *None*), and leaving delegation to the model's judgment instead of naming the
skill or profile. A skill's own `allowed-tools` does not restrict the subagent; put tool limits on the
profile in `.devin/agents/`.

## Setup

```bash
git clone <this repo> && cd drs-orchestration-demo-kit
python3 -m pip install pytest && python3 -m pytest -q   # 11 passed
python3 scripts/prove_bugs.py                           # shows the planted bugs
devin doctor                                            # lists the 3 custom profiles, flags bad frontmatter
```

Desktop: open the folder, check **Customize** shows the three agents and four skills, and confirm
**Subagents (Preview)** is on.

## Run it

1. **Orchestrated, in-agent (CLI or Desktop):** `/code-review src/`
   Expect three subagents (concurrency, correctness, presenter) and `review-out/REPORT.md`.
   In the CLI, press ↓ then Enter to open the subagent list and inspect each one's own conversation.
2. **Anti-pattern:** `/code-review-nested`. Expect one subagent doing all the work in one context.
3. **Gate:** in a fresh session, ask: *"Run only /review-concurrency and /review-correctness, then stop."*
   The `Stop` hook blocks the stop and tells the agent to run `/review-present`.
4. **Deterministic pipeline:** `python3 scripts/orchestrate.py` (or `--dry-run` to print commands).
   Each stage is a separate CLI process with a fresh context; stage logs and ATIF exports land in `review-out/`.
5. **External orchestrator:** LangGraph or any other framework can drive the same stages by calling
   `devin -p` per node (as `orchestrate.py` does) or by talking to `devin acp` over the Agent Client Protocol.
   `scripts/orchestrate_langgraph.py` is that pattern in LangGraph (`python3 -m pip install langgraph`;
   `--draw` prints the graph, `--approve` pauses before the presenter).

Reset between runs: `rm -rf review-out`.

## Federal notes

- Everything here is repo-scoped (`.devin/`, `AGENTS.md`), so it ships with `git` and works the same for every developer. Plugins are not used.
- The public MCP Marketplace is disabled on federal; the requirements server is configured manually in the repo, which federal supports. Admins can allowlist it or add it to a private registry.
- Fusion and per-profile models: pick from the models your team allows in the portal.
- Custom subagent profiles and skills-as-subagents are marked experimental in the docs. Check behavior on the deployed Desktop/CLI version.
- Background subagents only get permissions already granted in the session. If a reviewer is denied `write`, approve it once in the foreground or use `--permission-mode accept-edits`.
- The `Stop` hook gives one nudge per stop attempt (`stop_hook_active`), so it can't loop. If your build also fires `Stop` for subagents, reviewers see one extra nudge and then stop.
