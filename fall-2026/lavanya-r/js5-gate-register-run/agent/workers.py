"""PLAN v1 S4 and S5: two workers, one notes file.

    python3 -B -m agent.workers A --diff v1-to-v2     # the rule (FILTER v1.1)
    python3 -B -m agent.workers B --diff v1-to-v2     # Claude (score-v2.md)

Both write memory/notes.json through compare-and-swap (agent/memory.py).
Worker B's prompt is built from the posting itself, never from the notes.
"""

import argparse
import collections
import concurrent.futures as cf
import json
import pathlib
import random
import sys

from agent import claude_call, corpus, evidence, filter as flt, js4, memory
from agent.policy import Policy

ROOT = js4.ROOT
PROMPT = "score-v2.md"
CONTEXT = "persona-summary.md"
MAX_TEXT = 6000            # JS3 score/claude_score.py, unchanged
B_VERDICTS = {"yes", "no", "cannot_tell"}
BOILERPLATE_SHARE = 0.5


def load_day(diff_name):
    diff = json.loads((ROOT / "memory" / "diffs" / f"{diff_name}.json")
                      .read_text())
    posts = {p["key"]: p for p in corpus.load(ROOT / diff["run"])}
    new = [k for b in diff["boards"].values() for k in b["new"]]
    return diff, posts, sorted(new)


# ---------------- worker A ----------------

def a_note(rec, diff, memory_version):
    words = sorted({w for k in ("S1", "S2", "S3") for w in rec["matched"][k]})
    why = (f"rejected_by {','.join(rec['rejected_by'])}"
           if rec["rejected_by"] else "") + f"; score {rec['score']}"
    if rec["cannot_tell_because"]:
        why += f"; cannot tell: {','.join(rec['cannot_tell_because'])}"
    return {"key": rec["key"], "worker": "A", "run": diff["run"],
            "memory_version": memory_version,
            "filter_or_prompt": f"filter-{rec['filter_version']}",
            "verdict": rec["verdict"], "reason": why.strip("; "),
            "quote": ", ".join(words),
            "source": {"score": rec["score"],
                       "rejected_by": rec["rejected_by"]}}


def write_notes(store, notes, known, out=print, label="?"):
    """Read, add, compare-and-swap. On StaleWrite: re-read the current
    version and re-apply ONLY these notes once (a different write: new base,
    recomputed). A second conflict is raised."""
    for attempt in (1, 2):
        cur = store.read()
        s = cur
        for n in notes:
            s = memory.add_note(s, n, known)
        try:
            v = store.write(s, base_version=cur["version"])
            out(f"worker {label}: {len(notes)} notes written, notes "
                f"v{cur['version']} -> v{v}")
            return v
        except memory.StaleWrite as e:
            out(f"worker {label}: REJECTED stale write ({e})")
            if attempt == 2:
                raise


def run_a(diff_name, store=None, out=print):
    diff, posts, new = load_day(diff_name)
    mem = js4.mem_store().read()
    store = store or js4.notes_store()
    recs = [flt.evaluate(posts[k]) for k in new]
    notes = [a_note(r, diff, mem["version"]) for r in recs]
    c = collections.Counter(r["verdict"] for r in recs)
    out(f"worker A on {len(new)} new postings ({diff_name}): {dict(c)}")
    return write_notes(store, notes, set(mem["postings"]), out, "A"), recs


# ---------------- worker B ----------------

def build_prompt(p):
    prompt = (ROOT / "score" / "prompts" / PROMPT).read_text()
    context = (ROOT / "score" / "context" / CONTEXT).read_text()
    loc = "; ".join(p["locations"])
    return (f"{prompt}\n\n## CANDIDATE\n{context}\n\n## POSTING\n"
            f"Title: {p['title'].strip()}\nLocation: {loc}\n\n"
            f"{p['text'][:MAX_TEXT]}\n")


def boilerplate_lines(posts, board_key, share=BOILERPLATE_SHARE):
    """Lines (normalized) that appear in at least `share` of a board's
    postings that day: an "About us" footer, an EEO statement."""
    mine = [p for p in posts.values()
            if f"{p['ats']}/{p['board']}" == board_key]
    counts = collections.Counter()
    for p in mine:
        counts.update({evidence.norm(l) for l in p["text"].splitlines()
                       if len(evidence.norm(l)) >= 20})
    return {l for l, n in counts.items() if mine and n / len(mine) >= share}


def judge_reply(raw, p, boiler):
    """PLAN v1 §4 S5->S6. Returns (verdict, reason, quote, checks)."""
    obj = claude_call.json_object(claude_call.result_text(raw))
    if not isinstance(obj, dict) or obj.get("verdict") not in B_VERDICTS:
        return "INVALID", "reply is not the contract's JSON", "", {}
    quote = obj.get("quote") or ""
    if not isinstance(quote, str):
        return "INVALID", "quote is not a string", "", {}
    found = bool(quote) and evidence.norm(quote) in evidence.posting_text(p)
    is_boiler = bool(quote) and any(evidence.norm(quote) in l
                                    for l in boiler)
    checks = {"quote_found": found, "quote_is_boilerplate": is_boiler}
    reason = str(obj.get("reason") or "")
    if obj["verdict"] == "yes":
        if not quote:
            return "INVALID", "yes with an empty quote: " + reason, quote, \
                checks
        if not found:
            return "INVALID", "yes, but quote not in posting: " + reason, \
                quote, checks
        if is_boiler:
            return "INVALID", "yes, but quote is board boilerplate: " + \
                reason, quote, checks
    return obj["verdict"], reason, quote, checks


def sample(a_recs, seed, budget, reserve=1):
    """PLAN v1 §2a. Returns (kept_order, rejects, not_judged_budget)."""
    kept = sorted((r for r in a_recs if r["verdict"] == "keep"),
                  key=lambda r: (-r["score"], r["key"]))
    rej = sorted(r["key"] for r in a_recs if r["verdict"] != "keep")
    rejects = random.Random(seed).sample(rej, min(10, len(rej)))
    k = len(kept)
    # 1 probe + K (B on kept) + R (B on rejects) + K (S6 worst case) +
    # `reserve` (the planted-instruction posting) must fit the budget
    while k and 1 + 2 * k + len(rejects) + reserve > budget:
        k -= 1
    return ([r["key"] for r in kept[:k]], sorted(rejects),
            [r["key"] for r in kept[k:]])


def run_b(diff_name, store=None, out=print, call=claude_call.call,
          probe=claude_call.probe):
    policy = Policy(ROOT)
    _, js4lim, info = js4.gate(policy, live=None, need_claude=True,
                               probe=probe)
    policy.write_bytes("out/judge/_probe.json",
                       (json.dumps(info["probe"], indent=1) + "\n").encode())
    diff, posts, new = load_day(diff_name)
    mem = js4.mem_store().read()
    store = store or js4.notes_store()
    snap = store.read()
    a_mine = {k: v for k, v in snap["notes"].items()
              for n in v.get("A", []) if n["run"] == diff["run"]}
    if set(a_mine) != set(new):
        raise SystemExit(f"HALT S5 (PLAN §4 S4->S5): A has notes for "
                         f"{len(a_mine)} of {len(new)} new postings")
    a_recs = [flt.evaluate(posts[k]) for k in new]
    seed = int((ROOT / "config" / "seed-js4.txt").read_text().split()[0])
    kept, rejects, cut = sample(a_recs, seed, js4lim["claude_calls"])
    todo = kept + rejects
    out(f"worker B: sampled from notes v{snap['version']}: {len(kept)} A-kept "
        f"+ {len(rejects)} A-rejected (seed {seed}); not judged (budget): "
        f"{len(cut)}")
    boiler = {}

    def one(k):
        p = posts[k]
        bk = f"{p['ats']}/{p['board']}"
        if bk not in boiler:
            boiler[bk] = boilerplate_lines(posts, bk)
        raw = call(build_prompt(p))
        name = k.replace("/", "__")
        policy.write_bytes(f"out/judge/{name}.json",
                           (json.dumps(raw, indent=1) + "\n").encode())
        v, reason, quote, checks = judge_reply(raw, p, boiler[bk])
        return {"key": k, "worker": "B", "run": diff["run"],
                "memory_version": mem["version"],
                "filter_or_prompt": f"{PROMPT}+{CONTEXT}",
                "sampled_from_notes_version": snap["version"],
                "verdict": v, "reason": reason, "quote": quote,
                "source": dict(checks, raw=f"out/judge/{name}.json",
                               started=raw["started"])}
    for bk in {f"{posts[k]['ats']}/{posts[k]['board']}" for k in todo}:
        boiler[bk] = boilerplate_lines(posts, bk)
    with cf.ThreadPoolExecutor(4) as ex:
        notes = list(ex.map(one, todo))
    # S5->S6: A's notes for this run must be what B sampled from
    now = store.read()
    a_now = {k: [n for n in v.get("A", []) if n["run"] == diff["run"]]
             for k, v in now["notes"].items()}
    a_then = {k: [n for n in v.get("A", []) if n["run"] == diff["run"]]
              for k, v in snap["notes"].items()}
    if {k: v for k, v in a_now.items() if v} != \
            {k: v for k, v in a_then.items() if v}:
        raise SystemExit("HALT S6: A's notes changed after B sampled them")
    v = write_notes(store, notes, set(mem["postings"]), out, "B")
    c = collections.Counter(n["verdict"] for n in notes)
    out(f"worker B verdicts: {dict(c)}")
    policy.write_bytes("out/judge/_sample.json", (json.dumps(
        {"diff": diff_name, "seed": seed, "sampled_from_notes_version":
         snap["version"], "kept_order": kept, "rejects": rejects,
         "not_judged_budget": cut, "notes_version_after": v,
         "calls": 1 + len(todo)}, indent=1) + "\n").encode())
    return v, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("worker", choices=["A", "B"])
    ap.add_argument("--diff", required=True)
    a = ap.parse_args(argv)
    try:
        if a.worker == "A":
            run_a(a.diff)
        else:
            run_b(a.diff)
    except js4.GateRefused as e:
        print(f"REFUSING (S0 gate): {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
