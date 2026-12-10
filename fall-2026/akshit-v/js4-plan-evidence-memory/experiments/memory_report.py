"""Memory: the stale-write rejection on the real state.json, the two-day diff, and fresh-is-not-true.

    python -B experiments/memory_report.py
1. A slow run that read memory v1 tries to write now that v2 exists (based_on=1). It must be refused,
   and state.json must be byte-identical before and after.
2. The diff between memory v1 (from the real 2026-11-24 run) and v2 (the 2026-12-06 run), per board and status.
3. Fresh is not true: postings v1 remembers as live whose own URL answered 404 on day 2, with every
   fact's source; and the honest limit (postings that vanished but were never checked).
Writes out/memory/REPORT.md and report.json.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent4 import memory, policy, store  # noqa: E402

M = policy.OUT / "memory"


def fact(e: dict) -> str:
    return (f"`{e['status']}` (evidence: {e['evidence']}; run {e['source_run']}; observed {e['observed_at']}; "
            f"source {e['source_url']}; sha256 {e['source_sha256'][:12]}…)")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    before = (M / "state.json").read_bytes()
    cur = store.read(M / "state.json")
    try:
        store.write(M / "state.json", {"entries": {}, "boards": {}, "runs_applied": ["a slow run"]}, based_on=1,
                    who="slow-run-demo")
        stale = {"refused": False}
    except store.StaleWrite as e:
        stale = {"refused": True, "message": str(e), "based_on": e.based_on, "on_disk": e.on_disk}
    stale["state_json_unchanged"] = (M / "state.json").read_bytes() == before
    stale["version_now"] = store.read(M / "state.json")["version"]

    v1 = json.loads((M / "state.v1.json").read_text(encoding="utf-8"))
    v2 = json.loads((M / "state.v2.json").read_text(encoding="utf-8"))
    e1, e2 = v1["data"]["entries"], v2["data"]["entries"]
    trans = Counter((e2[k]["board"], e1.get(k, {}).get("status", "(not in v1)"), e2[k]["status"]) for k in e2)
    gone = [k for k in e2 if e1.get(k, {}).get("status") == "live" and e2[k]["status"] == "gone"]
    unchecked = [k for k in e2 if e1.get(k, {}).get("status") == "live" and e2[k]["status"] == "absent_from_list"]
    no_prov = [k for k, e in e2.items() if not all(e.get(f) for f in memory.PROVENANCE)]

    lines = ["# Memory: versions, a stale write refused, the two-day diff, and fresh-is-not-true", "",
             "## Versions", "",
             "| version | written by | based on | when (UTC) | entries | live |", "|---|---|---|---|---|---|"]
    for v in (v1, v2):
        lines.append(f"| v{v['version']} | {v['written_by']} | v{v['based_on']} | {v['written_at']} | "
                     f"{len(v['data']['entries'])} | {sum(1 for e in v['data']['entries'].values() if e['status'] == 'live')} |")
    lines += ["", f"Every entry in v2 carries all four provenance fields ({', '.join(memory.PROVENANCE)}): "
                  f"**{'yes' if not no_prov else f'no, {len(no_prov)} missing'}**.", "",
              "## A stale write, refused", "",
              f"A run that read memory **v1** tried to write after the day-2 run had made **v{cur['version']}**.",
              f"- refused: **{stale['refused']}**: {stale.get('message', '')}",
              f"- `state.json` byte-identical before and after: **{stale['state_json_unchanged']}**; version still v{stale['version_now']}.",
              "- The same refusal between two real processes, with the wrong version for comparison: `out/premortem/report.md`.", "",
              "## The two-day diff (v1 = the 2026-11-24 run, v2 = the 2026-12-06 run)", "",
              "| board | v1 status | v2 status | postings |", "|---|---|---|---:|"]
    for (b, s1, s2), n in sorted(trans.items()):
        if s1 != s2:
            lines.append(f"| {b} | {s1} | {s2} | {n} |")
    lines.append(f"\nUnchanged (same status in both): {sum(n for (b, s1, s2), n in trans.items() if s1 == s2)} postings.")
    lines += ["", "## Fresh is not true", "",
              f"**{len(gone)} postings memory v1 lists as live are gone:** each was in the 11-24 board list, and its own URL "
              "answered 404 on day 2. One, with every fact labeled by its source:", ""]
    if gone:
        k = gone[0]
        lines += [f"- `{k}` ({e2[k]['title']})", f"  - memory v1 says: {fact(e1[k])}", f"  - memory v2 says: {fact(e2[k])}"]
    lines += ["", f"**The honest limit:** {len(unchecked)} more postings v1 lists as live are missing from day 2's lists but "
                  "were **not** checked at their own URL (Ashby has no per-posting check; Greenhouse/Lever hit the 10-request cap). "
                  "v2 records them as `absent_from_list`, not `gone`: memory says only what was observed.",
              "", "Lever `01b41b49-7d43-4933-9ba7-06ebe0a2a749`, the case found before the plan, is one of these: unchecked "
                  "by the run (cap), so v2 says `absent_from_list`. The 404 that showed it gone came from my pre-plan probe, "
                  "which is not part of the run's evidence, so memory does not use it."]
    rec = {"stale_write": stale, "transitions": {f"{b}|{s1}|{s2}": n for (b, s1, s2), n in trans.items()},
           "gone": gone, "absent_unchecked": unchecked, "missing_provenance": no_prov}
    policy.write_bytes(M / "report.json", (json.dumps(rec, indent=1) + "\n").encode("utf-8"))
    policy.write_bytes(M / "REPORT.md", ("\n".join(lines) + "\n").encode("utf-8"))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
