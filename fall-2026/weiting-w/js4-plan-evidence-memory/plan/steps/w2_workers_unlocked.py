"""W2 -- the same two workers without the lock. Premortem P3, on purpose.

P3 predicted this would NOT tear on the first attempt: a single `write(2)`
to a file opened `O_APPEND` is atomic with respect to other appenders on
Linux, and a short notes line is far under the size where that stops holding.
So the step makes three attempts, in the order P3 named, and records all
three -- including the ones that do not tear.

PLAN.md 6.1: one pass per attempt, recorded either way. The step does not
loop until something tears.
"""

from __future__ import annotations

import json

from plan.steps.w1_workers_locked import WORKER, pair, read_notes

ATTEMPTS = (
    {"name": "short record, one write",
     "notes": "notes/unlocked-1-short.jsonl",
     "extra": [], "limit": 0,
     "p3_predicted": "no tearing: one short write to O_APPEND is atomic"},
    {"name": "record padded past a page, one write",
     "notes": "notes/unlocked-2-padded.jsonl",
     "extra": ["--pad", "8192"], "limit": 60,
     "p3_predicted": "tearing: 8192 bytes is past the size at which a single "
                     "append stays atomic"},
    {"name": "short record, payload and newline as two writes",
     "notes": "notes/unlocked-3-split.jsonl",
     "extra": ["--split-write"], "limit": 0,
     "p3_predicted": "tearing or interleaving: two write() calls per record "
                     "give the other worker a window between them"},
)


def run(caps, plan, step) -> dict:
    results = []
    for n, a in enumerate(ATTEMPTS, 1):
        extra = list(a["extra"])
        if a["limit"]:
            extra += ["--limit", str(a["limit"])]
        procs = pair(caps, a["notes"], control=0, extra=extra)
        rows, torn = read_notes(caps, a["notes"])
        claimed = sum(json.loads(p["stdout"])["written"] for p in procs)
        text = caps.read_text(a["notes"])
        results.append({
            "attempt": n,
            "name": a["name"],
            "notes": a["notes"],
            "record_bytes": 8192 if "--pad" in a["extra"] else "about 200",
            "writes_per_record": 2 if "--split-write" in a["extra"] else 1,
            "p3_predicted": a["p3_predicted"],
            "findings_written": claimed,
            "lines_in_file": len(rows) + len(torn),
            "parsed": len(rows),
            "torn_lines": torn,
            "records_lost": claimed - (len(rows) + len(torn)),
            "first_torn_excerpt": _excerpt(text, torn),
        })

    tore = [r for r in results if r["torn_lines"]]
    report = {
        "what": "the same two workers, no lock, three record shapes",
        "attempts": results,
        "p3_verdict": _verdict(results),
        "engineered": bool(tore) and all(r["attempt"] > 1 for r in tore),
    }
    caps.write_text("evidence/workers-unlocked.txt", _render(report))
    return {"attempts": len(results),
            "attempts_that_tore": [r["attempt"] for r in tore],
            "p3": "reproduced" if tore else "did not reproduce"}


def _excerpt(text: str, torn: list[int], width: int = 220) -> str | None:
    if not torn:
        return None
    lines = text.splitlines()
    line = lines[torn[0] - 1]
    if len(line) <= width:
        return line
    half = width // 2
    return f"{line[:half]}  …[{len(line) - width} bytes]…  {line[-half:]}"


def _verdict(results: list[dict]) -> str:
    first = results[0]
    tore = [r["attempt"] for r in results if r["torn_lines"]]
    if not first["torn_lines"] and tore:
        wrong = [r for r in results[1:]
                 if not r["torn_lines"] and "tearing" in r["p3_predicted"]]
        out = (f"P3 reproduced on the point it was about. The short "
               f"single-write append did not tear "
               f"({first['parsed']} of {first['lines_in_file']} lines parse, "
               f"0 torn), which is what P3 predicted: one write(2) to an "
               f"O_APPEND file is atomic with respect to other appenders on "
               f"this platform, and \"two processes appending without a lock\" "
               f"is widely treated as obviously broken when at this record "
               f"size it is not. Tearing appeared at attempt(s) {tore}.")
        if wrong:
            shapes = ", ".join(f"attempt {r['attempt']} ({r['name']})"
                               for r in wrong)
            out += (f" P3 was WRONG about {shapes}: a single write of "
                    f"{wrong[0]['record_bytes']} bytes -- well past a 4096-byte "
                    f"page -- did not tear either. So the boundary is not the "
                    f"page size I assumed; what tore was the two-write record, "
                    f"where the other worker gets a window between the payload "
                    f"and the newline. The prediction was right about the "
                    f"direction and wrong about the mechanism, and the "
                    f"mechanism is the part worth knowing.")
        return out
    if not tore:
        return ("P3 did not reproduce at all: none of the three attempts tore "
                "a line. PLAN.md 6.1 says to record that rather than loop, so "
                "the W2->R1 condition fails and the run stops. The premortem "
                "was wrong about the second and third shapes too.")
    if first["torn_lines"]:
        return ("P3 was wrong in the other direction: the short single-write "
                "append DID tear, so the atomicity I was relying on does not "
                "hold here. That is worth more than the prediction was.")
    return "see the attempts table"


def _render(r: dict) -> str:
    L = ["evidence/workers-unlocked.txt",
         "two workers, one notes file, NO lock. Premortem P3, triggered on "
         "purpose.",
         "",
         r["what"],
         ""]
    for a in r["attempts"]:
        L += [f"attempt {a['attempt']}: {a['name']}",
              f"  record bytes        : {a['record_bytes']}",
              f"  write() per record  : {a['writes_per_record']}",
              f"  P3 predicted        : {a['p3_predicted']}",
              f"  findings written    : {a['findings_written']}",
              f"  lines in the file   : {a['lines_in_file']}",
              f"  lines that parse    : {a['parsed']}",
              f"  torn lines          : {len(a['torn_lines'])}"
              + (f"  (first at line {a['torn_lines'][0]})" if a["torn_lines"] else ""),
              f"  records lost        : {a['records_lost']}"]
        if a["first_torn_excerpt"]:
            L += ["  the first torn line, abridged:",
                  f"    {a['first_torn_excerpt']}"]
        L.append("")
    L += ["VERDICT", "", "  " + r["p3_verdict"].replace(". ", ".\n  "), ""]
    if r["engineered"]:
        L += ["  The tearing in this file is tearing I engineered. It is not",
              "  evidence that the default shape of this program is unsafe; it",
              "  is evidence about where the atomicity boundary is. Reporting",
              "  attempt 2 or 3 without attempt 1 beside it would have been the",
              "  dishonest version.",
              ""]
    L += ["--- json ---", json.dumps(r, indent=1, default=str)]
    return "\n".join(L) + "\n"
