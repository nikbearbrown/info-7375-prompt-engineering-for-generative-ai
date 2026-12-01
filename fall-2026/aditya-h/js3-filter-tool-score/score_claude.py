"""Claude as a second scorer (a labeled judgment). One call per posting: `claude -p`, fresh conversation,
no tools unless the experiment's tool-list variant gives it jobscore, run from an empty temp folder.
The validator rejects anything outside the JSON contract, and every evidence quote must appear
verbatim in the context Claude was given (grounding), else the reply is invalid.
"""
import datetime as dt
import json
import pathlib
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
VERDICTS = {"Y", "N", "cannot_tell"}
CONTEXT_CHARS = 3000  # hand-set (Claude Code): enough for title + the first role sections; keeps calls cheap


def context(p, mode):
    head = f"title: {p['title']}\nlocation: {p['location_name']}\nUS office/country field: {p['us_office']}"
    if mode == "title_location":
        return head
    return head + "\ntext: " + (p.get("text") or "")[:CONTEXT_CHARS]


def render(prompt_text, p, mode):
    return prompt_text.replace("{{CONTEXT}}", context(p, mode)).replace("{{POSTING_ID}}", p["id"])


FOLD = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2014": "-", "\u2013": "-",
                      "\u00a0": " "})  # validator v2 (after the TA-style review): typographic marks fold to ASCII


def norm(s):
    return " ".join(s.translate(FOLD).split()).lower()


def validate(text, p, ctx):
    try:
        d = json.loads(text.strip())
    except (ValueError, AttributeError):
        return {"status": "invalid", "errors": ["not a single JSON object"], "raw": text}
    errs = []
    if not isinstance(d, dict) or set(d) != {"posting_id", "verdict", "evidence", "reason"}:
        return {"status": "invalid", "errors": ["keys must be posting_id, verdict, evidence, reason"], "raw": text}
    if d["posting_id"] != p["id"]:
        errs.append("posting_id mismatch")
    if d["verdict"] not in VERDICTS:
        errs.append(f"verdict {d['verdict']!r} not in {sorted(VERDICTS)}")
    if not isinstance(d["evidence"], list) or not all(isinstance(q, str) and q.strip() for q in d["evidence"]):
        errs.append("evidence must be a list of non-empty quotes")
    else:
        bad = [q for q in d["evidence"] if norm(q) not in norm(ctx)]
        if bad:
            errs.append(f"quotes not found verbatim in the given context: {bad[:2]}")
    if not isinstance(d["reason"], str) or not d["reason"].strip():
        errs.append("empty reason")
    if errs:
        return {"status": "invalid", "errors": errs, "raw": text}
    return {"status": "valid", "verdict": d["verdict"], "evidence": d["evidence"], "reason": d["reason"], "raw": text}


def cli_runner(prompt, model, mcp_config=None, timeout=240):
    with tempfile.TemporaryDirectory() as empty:
        cmd = ["claude", "-p", "--model", model, "--no-session-persistence", "--output-format", "json"]
        if mcp_config:
            cmd += ["--mcp-config", mcp_config, "--strict-mcp-config", "--allowedTools", "mcp__jobscore__score_posting",
                    "--tools", ""]
        else:
            cmd += ["--tools", ""]
        out = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout, cwd=empty)
    d = json.loads(out.stdout)
    if d.get("is_error"):
        raise RuntimeError(d.get("result"))
    used = list((d.get("modelUsage") or {}).keys())
    return d.get("result", ""), (used[0] if used else model), d.get("num_turns")


def judge(p, prompt_path, mode="title_location_text", model="sonnet", runner=cli_runner, mcp_config=None):
    ctx = context(p, mode)
    prompt = render(pathlib.Path(prompt_path).read_text(), p, mode)
    meta = {"posting_id": p["id"], "prompt": pathlib.Path(prompt_path).name, "context_mode": mode, "model": model,
            "tools": "jobscore" if mcp_config else "none", "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    try:
        text, used, turns = runner(prompt, model, mcp_config) if mcp_config else runner(prompt, model)
    except Exception as e:  # noqa: BLE001 - any runner failure is an invalid reply, never a verdict
        return {**meta, "status": "invalid", "errors": [f"runner: {e}"], "raw": None}
    return {**meta, "model_reported": used, "turns": turns, **validate(text, p, ctx)}
