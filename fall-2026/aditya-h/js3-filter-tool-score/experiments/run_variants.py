"""What moves the score (Chapter 9): one change to one object at a time, measured on Aditya's 30 held-out
labels (audit/heldout.csv, drawn and labeled before any change was measured).

Filter-file variants are deterministic (no Claude). Claude variants each change ONE object from the
baseline B = {prompt p1, context title+location+text, model sonnet, tools none}.
Usage: python3 experiments/run_variants.py filter          # deterministic part
       python3 experiments/run_variants.py claude [names]   # live Claude calls (needs `claude` login)
       python3 experiments/run_variants.py score            # recompute every number from saved replies
       python3 experiments/run_variants.py rescore-v2       # re-validate saved replies with validator v2
"""
import concurrent.futures as cf
import csv
import json
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import filter as F  # noqa: E402
import score_claude as SC  # noqa: E402
from evidence import _role_sentence, sentences  # noqa: E402

RUN = HERE / "runs" / "20261201T003105Z-daac8f"
OUT = HERE / "experiments" / "results"
LABELS = {r["id"]: r["hand_verdict"] for r in csv.DictReader((HERE / "audit" / "heldout.csv").open())}
V11 = ("product manager", "product analyst", "product operations", "product strategy", "product owner",
       "growth manager", "business analyst", "ai product")

CLAUDE = {
    "B-baseline": dict(prompt="judge_p1.txt", mode="title_location_text", model="sonnet", tools=False),
    "prompt-p2": dict(prompt="judge_p2.txt", mode="title_location_text", model="sonnet", tools=False),
    "context-title-only": dict(prompt="judge_p1.txt", mode="title_location", model="sonnet", tools=False),
    "setting-model-haiku": dict(prompt="judge_p1.txt", mode="title_location_text", model="haiku", tools=False),
    "tools-jobscore": dict(prompt="judge_p1.txt", mode="title_location_text", model="sonnet", tools=True),
}


def postings():
    P = {p["id"]: p for p in F.load_collection(RUN)[0]}
    return [P[i] for i in LABELS]


def role_sentence_topics(p):
    """Candidate v1.3 (not adopted): topic points only from sentences about the role (the payments false friend)."""
    q = dict(p)
    q["text"] = " ".join(s for s in sentences(p["text"]) if _role_sentence(s)) or " "
    s = F.score(q)
    if s["decision"] == "cannot-tell" and p["text"].strip():
        s = {**F.score({**p, "text": "x"}), "groups": {}, "topic_points": 0}
        s["score"] = s["role_points"]
        s["decision"] = "keep" if s["role_word"] and s["us"] and s["score"] >= F.THRESHOLD else "reject"
    return s


def filter_variants():
    ps = postings()
    variants = {"filter-v1.1": lambda p: F.score(p, role_words=V11),
                "filter-v1.2 (role words from audit)": F.score,
                "filter-v1.2 + role-sentence topics (candidate v1.3)": role_sentence_topics}
    out = {}
    for name, fn in variants.items():
        out[name] = [{"posting_id": p["id"], "verdict": "Y" if fn(p)["decision"] == "keep" else "N"} for p in ps]
    (OUT / "filter_variants.json").write_text(json.dumps(out, indent=1))
    return out


def mcp_config(pid):
    safe = pid.replace("/", "__").replace(":", "_")
    cfg = {"mcpServers": {"jobscore": {"command": sys.executable, "args": [
        str(HERE / "mcp_server.py"), "--run", str(RUN), "--transcript", str(HERE / "runs" / "mcp" / "claude" / f"{safe}.jsonl")]}}}
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump(cfg, f)
    f.close()
    return f.name


def claude_variant(name):
    v = CLAUDE[name]
    path = OUT / f"{name}.jsonl"
    done = {json.loads(l)["posting_id"] for l in path.read_text().splitlines()} if path.exists() else set()
    todo = [p for p in postings() if p["id"] not in done]

    def one(p):
        return SC.judge(p, HERE / "prompts" / v["prompt"], v["mode"], v["model"],
                        mcp_config=mcp_config(p["id"]) if v["tools"] else None)

    with cf.ThreadPoolExecutor(4) as ex, path.open("a") as f:
        for r in ex.map(one, todo):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            print(name, r["posting_id"], r["status"], r.get("verdict"))


def metrics(rows):
    got = {r["posting_id"]: (r.get("verdict") if r.get("status", "valid") == "valid" else "invalid") for r in rows}
    tp = sum(1 for i, y in LABELS.items() if y == "Y" and got.get(i) == "Y")
    fp = sum(1 for i, y in LABELS.items() if y == "N" and got.get(i) == "Y")
    fn = sum(1 for i, y in LABELS.items() if y == "Y" and got.get(i) != "Y")
    agree = sum(1 for i, y in LABELS.items() if got.get(i) == y)
    other = sum(1 for i in LABELS if got.get(i) in ("cannot_tell", "invalid", None))
    return {"n": len(LABELS), "agree": agree, "tp": tp, "fp": fp, "fn": fn, "cannot_tell_or_invalid": other}


def rescore_validator_v2():
    """Re-validate the SAVED raw replies with the current validator (no new Claude calls)."""
    P = {p["id"]: p for p in postings()}
    print("| variant | agree /30 (as run, validator v1) | agree /30 (re-validated, validator v2) | invalid v1 -> v2 |")
    print("|---|---|---|---|")
    for name, v in CLAUDE.items():
        rows = [json.loads(l) for l in (OUT / f"{name}.jsonl").read_text().splitlines()]
        new = []
        for r in rows:
            if r.get("raw") is None:
                new.append(r)
                continue
            p = P[r["posting_id"]]
            new.append({**r, **SC.validate(r["raw"], p, SC.context(p, v["mode"]))})
        a, b = metrics(rows), metrics(new)
        inv = lambda rs: sum(1 for r in rs if r["status"] != "valid")
        print(f"| {name} | {a['agree']} | {b['agree']} | {inv(rows)} -> {inv(new)} |")


def score_all():
    table = []
    fv = json.loads((OUT / "filter_variants.json").read_text())
    for name, rows in fv.items():
        table.append((name, "filter file", metrics(rows)))
    for name in CLAUDE:
        p = OUT / f"{name}.jsonl"
        if p.exists():
            rows = [json.loads(l) for l in p.read_text().splitlines()]
            m = metrics(rows)
            m["tool_called"] = sum(1 for r in rows if (r.get("turns") or 1) > 1) if CLAUDE[name]["tools"] else None
            table.append((name, "claude", m))
    print("| variant | object | agree /30 | Y found (tp) /10 | false Y (fp) | missed Y (fn) | cannot_tell or invalid |")
    print("|---|---|---|---|---|---|---|")
    for name, kind, m in table:
        print(f"| {name} | {kind} | {m['agree']} | {m['tp']} | {m['fp']} | {m['fn']} | {m['cannot_tell_or_invalid']} |")
    (OUT / "scores.json").write_text(json.dumps([{"variant": n, "kind": k, **m} for n, k, m in table], indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "filter":
        filter_variants()
        score_all()
    elif cmd == "claude":
        for name in sys.argv[2:] or CLAUDE:
            claude_variant(name)
    elif cmd == "score":
        score_all()
    elif cmd == "rescore-v2":
        rescore_validator_v2()
