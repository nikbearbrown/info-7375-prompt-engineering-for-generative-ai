"""S7: the generator. Claude (claude -p, no tools) reads one posting and returns claims as JSON. Every raw reply is
saved with its date. Budget: at most N calls, and no call if spent + previous cost would pass the cap (PLAN v1.1 §10.10)."""
import json, re, shutil, subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPT = (ROOT / "prompts" / "claims_prompt.txt")


def order(decisions):
    return sorted(decisions, key=lambda d: (-d["score"], d["id"]))


def may_call(spent, last_cost, cap):
    return spent + (last_cost or 0) <= cap


def build(posting):
    data = json.dumps({"title": posting["title"], "text": posting["text"]}, ensure_ascii=False)
    return PROMPT.read_text().replace("{posting}", data)


def parse(result_text):
    m = re.search(r"\{.*\}", result_text or "", re.S)
    if not m: return None
    try: c = json.loads(m.group(0))
    except ValueError: return None
    need = ("location", "remote", "work_authorization", "pay")
    for k in need:                                                  # day-2 regression: Claude wrote "pay": null
        if k in c and c[k] is None: c[k] = {"value": None, "quote": None}
    return c if all(k in c and isinstance(c[k], dict) and "value" in c[k] for k in need) else None


def available():
    """PLAN §2 condition 4 / v1.3 §12.3: S7 needs the claude CLI on PATH."""
    return shutil.which("claude") is not None


def ask(posting, model="sonnet"):
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    r = subprocess.run(["claude", "-p", build(posting), "--model", model, "--output-format", "json", "--tools", ""],
                       capture_output=True, text=True, timeout=300)
    try: res = json.loads(r.stdout)
    except ValueError: res = {"raw_stdout": r.stdout[-2000:], "stderr": r.stderr[-500:]}
    return {"id": posting["id"], "date": at, "model_flag": model, "cost_usd": res.get("total_cost_usd"),
            "models_reported": list((res.get("modelUsage") or {}).keys()), "result_text": res.get("result"),
            "claims": parse(res.get("result"))}
