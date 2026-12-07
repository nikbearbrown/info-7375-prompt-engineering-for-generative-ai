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
import platform
import sys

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
        # A7: recorded from now on, because the same code tore a line in one
        # Linux environment and not in another.
        "platform": platform.platform(),
        "python": sys.version.split()[0],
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
    """A7: the verdict opens with one of two sentinels.

    The W2->R1 condition reads the sentinel out of this prose and compares it
    to the torn-line counts, so a verdict that claims tearing over three
    zeros fails the condition. That is the one thing a machine can check
    about an honest report, and it does not require the race to reproduce --
    which it does not, reliably: x86_64 tore and aarch64 did not, same code
    and same corpus. reports/a7-predicted-effect.txt.
    """
    first = results[0]
    tore = [r["attempt"] for r in results if r["torn_lines"]]
    sentinel = "TEARING OBSERVED. " if tore else "NO TEARING OBSERVED. "
    clean = [r for r in results[1:]
             if not r["torn_lines"] and "tearing" in r["p3_predicted"]]

    if first["torn_lines"]:
        return sentinel + (
            "P3 was wrong in the other direction: the short single-write "
            "append DID tear, so the atomicity I was relying on does not hold "
            "here. That is worth more than the prediction was.")

    body = (f"The short single-write append did not tear "
            f"({first['parsed']} of {first['lines_in_file']} lines parse, "
            f"0 torn), which is what P3 predicted: one write(2) to an "
            f"O_APPEND file is atomic with respect to other appenders here, "
            f"and \"two processes appending without a lock\" is widely "
            f"treated as obviously broken when at this record size it is not.")

    if clean:
        shapes = ", ".join(f"attempt {r['attempt']} ({r['name']})"
                           for r in clean)
        body += (f" P3 was WRONG about {shapes}: a single write of "
                 f"{clean[0]['record_bytes']} bytes -- well past a 4096-byte "
                 f"page -- did not tear either, so the boundary is not the "
                 f"page size I assumed.")

    if tore:
        return sentinel + (
            f"P3 reproduced on the point it was about. {body} Tearing "
            f"appeared at attempt(s) {tore}: the two-write record, where the "
            f"other worker gets a window between the payload and the "
            f"newline. The prediction was right about the direction and "
            f"wrong about the mechanism, and the mechanism is the part worth "
            f"knowing.")

    return sentinel + (
        f"None of the three attempts tore a line in this environment. {body} "
        f"The two-write record did not tear here either, and it did tear in "
        f"the other environment on record -- see "
        f"evidence/workers-unlocked-linux.txt, where attempt 3 lost a record. "
        f"So the race is real and is not reliable, which is why A7 stopped "
        f"the W2->R1 condition requiring it. PLAN.md 6.1: one attempt per "
        f"shape, recorded either way, no looping until something tears.")


def _render(r: dict) -> str:
    L = ["evidence/workers-unlocked.txt",
         "two workers, one notes file, NO lock. Premortem P3, triggered on "
         "purpose.",
         "",
         r["what"],
         f"  platform: {r['platform']}   python: {r['python']}",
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
