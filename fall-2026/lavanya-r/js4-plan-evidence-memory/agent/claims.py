"""PLAN v1 S6: the generator. Claude states location, remote, sponsorship
and pay for each shortlisted posting (A kept AND B said yes), each with a
quote. Raw replies are saved verbatim; nothing here checks them (that is
S7, agent/checks.py).

    python3 -B -m agent.claims --diff v1-to-v2
"""

import argparse
import json
import sys

from agent import claude_call, js4, workers
from agent.policy import Policy

ROOT = js4.ROOT
FIELDS = ("location", "remote", "sponsorship", "pay")
PROMPT = "claims-v1.md"


def shortlist(notes, run):
    """Keys A kept and B said yes to in this run, in §2a order (A's score,
    high first, then key)."""
    out = []
    for k, v in notes["notes"].items():
        a = [n for n in v.get("A", []) if n["run"] == run]
        b = [n for n in v.get("B", []) if n["run"] == run]
        if a and b and a[0]["verdict"] == "keep" and b[0]["verdict"] == "yes":
            out.append((-a[0]["source"]["score"], k))
    return [k for _, k in sorted(out)]


def build_prompt(p):
    prompt = (ROOT / "prompts" / PROMPT).read_text()
    return (f"{prompt}\n\n## POSTING\nTitle: {p['title'].strip()}\n"
            f"Location: {'; '.join(p['locations'])}\n\n"
            f"{p['text'][:workers.MAX_TEXT]}\n")


def parse_claims(raw, key):
    """S6->S7 edge: each claim {key, field, value, quote}, field from the
    four; anything else is INVALID (per item)."""
    obj = claude_call.json_object(claude_call.result_text(raw))
    if not isinstance(obj, dict) or not isinstance(obj.get("claims"), list):
        return [{"key": key, "field": f, "value": None, "quote": "",
                 "status": "INVALID", "why": "reply is not the contract"}
                for f in FIELDS]
    out = []
    for c in obj["claims"]:
        ok = (isinstance(c, dict) and c.get("field") in FIELDS
              and isinstance(c.get("quote", ""), str))
        out.append({"key": key, "field": c.get("field") if ok else None,
                    "value": c.get("value") if ok else None,
                    "quote": c.get("quote", "") if ok else "",
                    "status": "ok" if ok else "INVALID"})
    return out


def run(diff_name, call=claude_call.call, out=print):
    policy = Policy(ROOT)
    _, js4lim, info = js4.gate(policy, live=None, need_claude=True)
    diff, posts, _ = workers.load_day(diff_name)
    notes = js4.notes_store().read()
    keys = shortlist(notes, diff["run"])
    sample = json.loads((ROOT / "out/judge/_sample.json").read_text())
    used = sample["calls"] + 1           # B's calls + this gate's probe
    if used + len(keys) > js4lim["claude_calls"]:
        raise SystemExit(f"HALT S6: budget {js4lim['claude_calls']} would "
                         f"be exceeded ({used} used, {len(keys)} needed)")
    out(f"S6: {len(keys)} shortlisted posting(s): {keys}")
    claims = []
    for k in keys:
        raw = call(build_prompt(posts[k]))
        name = k.replace("/", "__")
        policy.write_bytes(f"out/claims/{name}.json",
                           (json.dumps(raw, indent=1) + "\n").encode())
        claims += parse_claims(raw, k)
    policy.write_bytes("out/claims/_claims.json", (json.dumps(
        {"diff": diff_name, "run": diff["run"], "prompt": PROMPT,
         "probe_started": info["probe"]["started"], "shortlist": keys,
         "claude_calls_so_far": used + len(keys), "claims": claims},
        indent=1, ensure_ascii=False) + "\n").encode())
    for c in claims:
        out(f"  {c['key']} {c['field']}: {c['value']!r} | {c['quote']!r}")
    return claims


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--diff", required=True)
    a = ap.parse_args(argv)
    try:
        run(a.diff)
    except js4.GateRefused as e:
        print(f"REFUSING (S0 gate): {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
