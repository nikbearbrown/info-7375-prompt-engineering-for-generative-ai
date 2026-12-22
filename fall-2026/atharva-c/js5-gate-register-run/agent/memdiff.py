"""Diff two memory versions: what the agent remembered before and after.

    python3 -m agent.memdiff state/history/seen-v0001.json state/history/seen-v0002.json

Writes out/two-day-diff.md. Every line shows the fact's value AND its source,
so "remembered" and "re-observed" are never mixed up.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def short(f):
    if not f:
        return "-"
    tag = " (seeded)" if f.get("seeded") else ""
    return f"`{f['value']}` from {f['source']} @ {f['observed_at']}{tag}"


def main(argv=None) -> int:
    a_path, b_path = (argv or sys.argv[1:])[:2]
    A, B = (json.loads(Path(p).read_text()) for p in (a_path, b_path))
    pa, pb = A["data"]["postings"], B["data"]["postings"]
    added = sorted(set(pb) - set(pa))
    flipped = sorted(u for u in pa if u in pb and pa[u]["listed"]["value"] != pb[u]["listed"]["value"])
    live = sorted(u for u in pb if "live" in pb[u])
    fresh_not_true = [u for u in live if pa.get(u, {}).get("listed", {}).get("value") is True
                      and pb[u]["live"]["value"] == "gone"]
    reobserved = sum(1 for u in pa if u in pb and pa[u]["listed"]["value"] and pb[u]["listed"]["value"]
                     and pa[u]["listed"]["observed_at"] != pb[u]["listed"]["observed_at"])
    L = [f"# Two-day memory diff: v{A['version']} → v{B['version']}", "",
         f"- v{A['version']}: written by `{A['written_by']}` at {A['written_at']}, from "
         f"{', '.join(r['run_id'] + (' (SEEDED)' if r['seeded'] else '') for r in A['data']['runs'])}",
         f"- v{B['version']}: written by `{B['written_by']}` at {B['written_at']}, adds run "
         f"`{B['data']['runs'][-1]['run_id']}` captured {B['data']['runs'][-1]['captured_at']}",
         f"- Gap between the two observations: {A['data']['runs'][-1]['captured_at']} → "
         f"{B['data']['runs'][-1]['captured_at']}", "",
         "| | count |", "| :--- | ---: |",
         f"| remembered in v{A['version']} | {len(pa)} |", f"| remembered in v{B['version']} | {len(pb)} |",
         f"| new uids (not in v{A['version']}) | {len(added)} |",
         f"| listed → not listed | {len(flipped)} |",
         f"| listed in both, re-observed (new observed_at) | {reobserved} |",
         f"| liveness facts added | {len(live)} |",
         f"| **fresh is not true**: listed in v{A['version']}, own page 404 now | {len(fresh_not_true)} |", "",
         "## Fresh is not true", "",
         f"Memory v{A['version']} said these were listed. Their own API pages returned 404 on Day 2.", ""]
    for u in fresh_not_true:
        L += [f"- `{u}` {pa[u]['title']['value']}",
              f"  - v{A['version']} listed: {short(pa[u]['listed'])}",
              f"  - v{B['version']} listed: {short(pb[u]['listed'])}",
              f"  - v{B['version']} live: {short(pb[u]['live'])}"]
    L += ["", "## Listed → not listed (all)", ""]
    for u in flipped:
        lv = pb[u].get("live")
        L += [f"- `{u}` {pa[u]['title']['value']} — live check: "
              + (f"{lv['value']} ({lv['source']})" if lv else "**not checked** (liveness budget); absent from list only")]
    L += ["", "## New on Day 2 (all)", ""]
    for u in added:
        L += [f"- `{u}` {pb[u]['title']['value']} ({pb[u]['location']['value']}) — A keep "
              f"`{pb[u]['a_keep']['value']}`, B keep `{pb[u]['b_keep']['value']}`"]
    L += ["", "## Example: one remembered posting, every fact with its source", "",
          "```json", json.dumps({u: pb[u] for u in live[:1]}, indent=2, ensure_ascii=False), "```", ""]
    out = Path("out/two-day-diff.md")
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"v{A['version']}->v{B['version']}: +{len(added)} new, {len(flipped)} listed->not listed, "
          f"{len(live)} liveness facts, {len(fresh_not_true)} fresh-is-not-true -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
