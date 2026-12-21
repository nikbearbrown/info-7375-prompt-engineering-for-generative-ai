"""Fixture replay: run DataSentry again from a recorded run, with no model and no Claude login.

  .venv/bin/python -m datasentry.replay runs/<recorded run>

Each agent's tool calls are taken, in order and with their full inputs, from its recorded session stream
(<role>-round<n>-stream.jsonl), and sent through the same tools and the same gate. Everything else is the real code:
the plan check, the stop point, planting, the harness's scoring, decide and the held-out score for the gate. So a
replay of a run reproduces that run, and shows a stranger the loop, the tool calls, the refusals and the scores.
It refuses to run on development data whose sha256 differs from the recorded run's, and uses the recorded docs index
(or its absence). The replay is a new run folder marked "mode": "fixture" and "replayed_from".
"""
import json
import sys
from pathlib import Path

from datasentry import run
from datasentry.tools import TOOLS, Tools


def extract_calls(lines, role):
    """[(tool, input), ...] for this agent's own MCP tools, in the order the model asked for them."""
    calls, prefix = [], f"mcp__{role}__"
    for line in lines:
        line = line.strip()
        if not line.startswith("{"):
            continue
        e = json.loads(line)
        msg = e.get("message")
        if e.get("type") != "assistant" or not isinstance(msg, dict):
            continue
        for c in msg.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use" and str(c.get("name", "")).startswith(prefix):
                name = c["name"][len(prefix):]
                if name in TOOLS[role]:
                    calls.append((name, c.get("input") or {}))
    return calls


def session_from(recorded):
    recorded = Path(recorded)

    def replay_session(run_dir, role, prompt, rnd, dev_clean, docs_index, session, ablation, state):
        f = recorded / f"{role}-round{rnd}-stream.jsonl"
        calls = extract_calls(f.read_text().splitlines(), role) if f.exists() else []
        t = Tools(run.tool_config(role, run_dir, dev_clean, docs_index, rnd, ablation, state.get("search_version", 1),
                                  state.get("plan_kind"), run.version_of(state)))
        for tool, inp in calls:
            t.call(tool, inp)
        state["calls"].append({"role": role, "round": rnd, "mode": "fixture", "replayed_tool_calls": len(calls),
                               "from": f.name if f.exists() else None})
        return f"fixture-{role}", False

    return replay_session


def replay(recorded, dev_clean=None, runs_dir=None, heldout_dir=None):
    recorded = Path(recorded).resolve()
    rec = json.loads((recorded / "state.json").read_text())
    recorded_clean = Path(rec["dev_clean"]) if rec.get("dev_clean") else Path("data") / "clean.parquet"
    dev_clean = Path(dev_clean or (recorded_clean if recorded_clean.is_absolute() else run.ROOT / recorded_clean))
    if run._sha(dev_clean) != rec["dev_clean_sha256"]:
        sys.exit(f"refused: the development data differs from the recorded run's (sha256 {rec['dev_clean_sha256'][:12]}…); "
                 f"rebuild it with .venv/bin/python setup_data.py, which makes the same sample from the same public month")
    docs = Path(rec["docs_index"]).expanduser() if rec.get("docs_index") else run.ROOT / "docs_index" / "none-recorded"
    if rec.get("docs_index") and not docs.is_absolute():
        docs = run.ROOT / docs
    name = recorded.parent.name if recorded.name == "recorded" else recorded.name
    return run.live(label=f"fixture-of-{name}", ablation=rec.get("ablation", False), dev_clean=dev_clean,
                    docs_index=docs, max_rounds=rec.get("max_writer_rounds", run.MAX_ROUNDS),
                    session_fn=session_from(recorded), mode="fixture", replay_from=recorded.name, runs_dir=runs_dir,
                    heldout_dir=heldout_dir, search_version=rec.get("search_version", 1),
                    table=rec.get("table", "yellow"), version=run.version_of(rec),
                    no_categories=rec.get("no_categories", False))


if __name__ == "__main__":
    replay(sys.argv[1])
