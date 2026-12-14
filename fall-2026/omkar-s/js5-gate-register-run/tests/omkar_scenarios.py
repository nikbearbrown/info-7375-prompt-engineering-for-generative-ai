"""Omkar's prediction-first gate cases: 10 CONSTRUCTED situations, each run once through the real gate code.

The protocol (README, "Omkar's parts"):
1. Omkar writes his predicted verdict and why for every case in evidence/PREDICTIONS-omkar-gate.md;
2. the file is frozen (sha256 + chmod a-w, evidence/TIMELINE.md);
3. then this runs. It refuses while any prediction cell is empty, so the result cannot be seen first.

python3 tests/omkar_scenarios.py      # prints the actual verdicts; saves evidence/outputs/omkar-scenarios-<utc>.txt
Offline, no Claude. The postings and the employer are CONSTRUCTED (tests/helpers.py).
"""
import copy
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from js5 import gate as G, proposal as P  # noqa: E402
from tests.helpers import Fixture, fake_get  # noqa: E402

PRED = os.path.join(os.path.dirname(HERE), "evidence", "PREDICTIONS-omkar-gate.md")
NOW, LATER, TOO_LATE = "2026-12-12T09:00:00Z", "2026-12-12T10:00:00Z", "2026-12-14T09:00:00Z"
ALLOW = {"greenhouse:acme", "lever:zeta"}


def yes(p, decision="approve", who="Omkar Salian", at=NOW):
    fp = P.fingerprint(p)
    return {"fingerprint": fp, "fp16": fp[:16], "run": p["scope"]["run"], "decision": decision,
            "approver": who, "reason": "scenario", "decided_utc": at, "via": "tty"}


def run_case(n):
    extra = {7: {1: "<p>Applicants must be U.S. citizens.</p>"}}.get(n)
    fx = Fixture(extra_text=extra)
    try:
        p = P.build(fx.run, now=NOW, base=fx.dir)
        jobs = {str(j["id"]): j for j in fx.jobs}
        get, now, decisions, paused, allow = fake_get(jobs), LATER, [yes(p)], None, ALLOW
        if n == 1:
            decisions = [yes(p, who="omkar salian")]
        elif n == 2:
            decisions = [yes(p), yes(p, "defer", at=LATER)]
        elif n == 3:
            decisions = [yes(p, "refuse"), yes(p, at=LATER)]
        elif n == 4:
            get = fake_get(jobs, status_by_id={str(fx.jobs[0]["id"]): 404})
        elif n == 5:
            get = fake_get(jobs, status_by_id={str(fx.jobs[0]["id"]): "timeout"})
        elif n == 6:
            j2 = copy.deepcopy(jobs)
            j2[str(fx.jobs[2]["id"])]["content"] += "<p>This position has been filled.</p>"
            get = fake_get(j2)
        elif n == 7:
            pass  # a posting in the proposal mentions citizenship; the persona's authorization is blank
        elif n == 8:
            now = TOO_LATE
        elif n == 9:
            decisions = [yes(p, who="Claude Code")]
        elif n == 10:
            paused = True
        if n == 10:
            open(os.path.join(fx.dir, "PAUSED"), "w").close()
        rc = G.recheck(p, fx.cfg, get)
        res = G.evaluate(p, decisions, fx.cfg, now, rc,
                         lambda: P.build(fx.run, now=p["created_utc"], base=fx.dir), allow,
                         paused=paused if paused else None)
        return res["verdict"], [f"{f['rule']} ({f['verdict']})" for f in res["fired"]]
    finally:
        fx.close()


def predictions():
    rows = {}
    with open(PRED, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\|\s*S(\d+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|", line)
            if m:
                rows[int(m.group(1))] = (m.group(3).strip(), m.group(4).strip())
    return rows


def main():
    rows = predictions()
    empty = [n for n in range(1, 11) if not rows.get(n, ("", ""))[0] or rows[n][0].startswith("[Omkar]")]
    if empty:
        print(f"refused: no prediction yet for S{', S'.join(map(str, empty))} in {os.path.relpath(PRED)}.")
        print("Predict every case first; the file is frozen before this runs.")
        return 2
    out, hits = [f"# python3 tests/omkar_scenarios.py   ({P.utcnow()})", ""], 0
    for n in range(1, 11):
        verdict, fired = run_case(n)
        pred = rows[n][0].upper()
        ok = verdict in pred
        hits += ok
        out.append(f"S{n:<2}  predicted {rows[n][0]:<10}  actual {verdict:<9}  {'MATCH' if ok else 'DIFFERENT'}   fired: {', '.join(fired) or '-'}")
    out += ["", f"{hits} of 10 predictions matched"]
    text = "\n".join(out)
    print(text)
    dest = os.path.join(os.path.dirname(HERE), "evidence", "outputs",
                        f"omkar-scenarios-{P.utcnow().replace(':', '-')}.txt")
    with open(dest, "x", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"-> {os.path.relpath(dest)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
