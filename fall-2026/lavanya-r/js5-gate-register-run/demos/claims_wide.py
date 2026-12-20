"""JS5: Claude's claims on EVERY posting worker A kept, not only the
shortlist (JS4 checked claims on one posting). Same prompt (claims-v1.md),
same claude_call path and the same C3/C4/C5 checks as agent/claims.py and
agent/checks.py, imported unchanged; writes only to out/claims-wide/ so
out/claims/ (the shortlist evidence) is untouched.

    python3 -B demos/claims_wide.py --diff v2-to-v3          # real Claude calls
    python3 -B demos/claims_wide.py --diff v2-to-v3 --check-only

Kept in demos/ rather than agent/: the JS4 S0 gate refuses any run while
agent/ has uncommitted changes, and this file was written before it could
be committed.
"""

import argparse
import gzip
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent import checks, claims, claude_call, js4, workers  # noqa: E402
from agent.policy import Policy  # noqa: E402

OUT = "out/claims-wide"


class BudgetRefused(SystemExit):
    pass


def kept_keys(notes, run):
    """Keys worker A kept in this run, A's score high first, then key."""
    out = []
    for k, v in notes["notes"].items():
        a = [n for n in v.get("A", []) if n["run"] == run]
        if a and a[0]["verdict"] == "keep":
            out.append((-a[0]["source"]["score"], k))
    return [k for _, k in sorted(out)]


def budget_check(used_so_far, needed, limit):
    """used_so_far = calls already made today + this gate's probe."""
    if used_so_far + needed > limit:
        raise BudgetRefused(f"HALT: claude_calls budget {limit} would be "
                            f"exceeded ({used_so_far} used, {needed} needed)")
    return used_so_far + needed


def extract(diff_name, *, call=claude_call.call, gate=js4.gate, out=print,
            policy=None):
    policy = policy or Policy(ROOT)
    _, js4lim, info = gate(policy, live=None, need_claude=True)
    diff, posts, _ = workers.load_day(diff_name)
    keys = kept_keys(js4.notes_store().read(), diff["run"])
    prior = json.loads((ROOT / "out/claims/_claims.json").read_text())
    used = prior["claude_calls_so_far"] + 1            # + this gate's probe
    total = budget_check(used, len(keys), js4lim["claude_calls"])
    out(f"wide claims: {len(keys)} worker-A-kept posting(s); Claude calls "
        f"{used} used before, {len(keys)} now, {total} total of "
        f"{js4lim['claude_calls']}")
    found = []
    for k in keys:
        raw = call(claims.build_prompt(posts[k]))
        policy.write_bytes(f"{OUT}/{k.replace('/', '__')}.json",
                           (json.dumps(raw, indent=1) + "\n").encode())
        found += claims.parse_claims(raw, k)
    policy.write_bytes(f"{OUT}/_claims.json", (json.dumps(
        {"diff": diff_name, "run": diff["run"], "prompt": claims.PROMPT,
         "probe_started": (info.get("probe") or {}).get("started"),
         "kept": keys, "claude_calls_so_far": total, "claims": found},
        indent=1, ensure_ascii=False) + "\n").encode())
    for c in found:
        out(f"  {c['key']} {c['field']}: {c['value']!r} | {c['quote']!r}")
    return found


def raw_by_key(run_dir):
    """Same construction as agent/checks.py run(): Lever and Ashby raw jobs."""
    out = {}
    raw = pathlib.Path(run_dir) / "raw"
    for f in raw.glob("lever-*.body.gz"):
        board = f.name.split("-")[1]
        for j in json.loads(gzip.decompress(f.read_bytes())):
            out[f"lever/{board}/{j['id']}"] = j
    for f in raw.glob("ashby-*http200.body.gz"):
        board = f.name.split("-")[1]
        for j in json.loads(gzip.decompress(f.read_bytes())).get("jobs", []):
            out[f"ashby/{board}/{j['id']}"] = j
    return out


def check_claims(found, posts, raws):
    """C3/C4/C5 on each claim, offline. Returns (results, totals)."""
    res = []
    for c in found:
        p = posts[c["key"]]
        if c["status"] != "ok":
            res.append(checks.v(c, "-", "-", "withdrawn", "INVALID claim"))
        elif c["field"] in ("location", "remote"):
            res.append(checks.v(c, "C3", "ATS structured location fields",
                                *checks.c3(c, p, raws.get(c["key"]))))
        elif c["field"] == "sponsorship":
            res.append(checks.v(c, "C4", "posting text", *checks.c4(c, p)))
        elif c["field"] == "pay":
            res.append(checks.v(c, "C5", "posting text, numbers",
                                *checks.c5(c, p)))
    totals = {"claims": len(res),
              "postings": len({r["key"] for r in res}),
              "checked": sum(r["verdict"] == "checked" for r in res),
              "withdrawn": sum(r["verdict"] == "withdrawn" for r in res),
              "unchecked": sum(r["verdict"].startswith("unchecked")
                               for r in res)}
    return res, totals


def to_md(res, totals, meta):
    L = ["# Claude's claims on every worker-A-kept posting (JS5)", "",
         f"Run `{meta['run']}`, diff `{meta['diff']}`, prompt "
         f"`{meta['prompt']}`. Generated by `python3 -B demos/claims_wide.py "
         f"--diff {meta['diff']} --check-only`; offline checks C3/C4/C5.", "",
         f"**{totals['claims']} claims on {totals['postings']} postings: "
         f"{totals['checked']} checked, {totals['withdrawn']} withdrawn, "
         f"{totals['unchecked']} unchecked.**", "",
         "| posting | field | value | check | verdict | detail |",
         "|---|---|---|---|---|---|"]
    for r in res:
        cell = lambda s: str(s).replace("|", "\\|").replace("\n", " ")  # noqa
        L.append(f"| `{r['key']}` | {r['field']} | `{cell(r['value'])}` | "
                 f"{r['check']} | **{r['verdict']}** | {cell(r['detail'])} |")
    return "\n".join(L) + "\n"


def check(diff_name, out=print, policy=None):
    policy = policy or Policy(ROOT)
    meta = json.loads((ROOT / OUT / "_claims.json").read_text())
    _, posts, _ = workers.load_day(diff_name)
    res, totals = check_claims(meta["claims"], posts,
                               raw_by_key(ROOT / meta["run"]))
    policy.write_bytes(f"{OUT}/checked.json", (json.dumps(
        {"totals": totals, "results": res}, indent=1, ensure_ascii=False)
        + "\n").encode())
    md = to_md(res, totals, meta)
    policy.write_bytes(f"{OUT}/checked.md", md.encode())
    out(md)
    return totals


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--diff", required=True)
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        if not a.check_only:
            extract(a.diff)
    except js4.GateRefused as e:
        print(f"REFUSING (S0 gate): {e}")
        return 1
    check(a.diff)
    return 0


if __name__ == "__main__":
    sys.exit(main())
