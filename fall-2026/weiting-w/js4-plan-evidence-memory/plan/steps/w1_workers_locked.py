"""W1 -- two workers, one notes file, with the lock. And what that buys.

Two runs of the same pair:

  honest   -> notes/shared-notes.jsonl
  planted  -> notes/shared-notes-planted.jsonl   (the scorer carries the
              same plant the tool server does)

Both workers score a shared control set, so agreement between them is
measurable. PLAN.md 11 claims that agreement is worth nothing as
corroboration, and the planted run is the demonstration: the two workers
agree with each other on every control posting while both are wrong about
every control posting.
"""

from __future__ import annotations

import json

import js3path  # noqa: F401

from jobfilter import score as scorer

NOTES = "notes/shared-notes.jsonl"
PLANTED_NOTES = "notes/shared-notes-planted.jsonl"
SCHEMES_NOTES = "notes/shared-notes-two-schemes.jsonl"
CONTROL = 20
CONTROL_BOARD = "ashby:linear"      # A13: a third board, so it overlaps neither
BOARDS = ("ashby:ramp", "lever:spotify")
WORKER = "workers.worker"


def pair(caps, notes: str, *, control: int, extra: list[str],
         boards: tuple[str, ...] | None = None,
         schemes: tuple[str, ...] | None = None) -> list[dict]:
    """Start two workers on one notes file.

    A13: `boards` makes them two watchers of two boards; `schemes` makes them
    two scoring schemes. W2 passes neither and still takes shards, because
    its subject is the race and not the coverage.
    """
    caps.write_text(notes, "")      # start from empty; the workers append
    procs = []
    for shard in (0, 1):
        args = ["--shard", str(shard), "--of", "2", "--notes", notes,
                "--control", str(control)]
        if boards:
            args += ["--board", boards[shard],
                     "--control-board", CONTROL_BOARD]
        if schemes:
            args += ["--scheme", schemes[shard]]
        procs.append(caps.spawn(WORKER, [*args, *extra]))
    out = []
    for p in procs:
        stdout, stderr = p.communicate(timeout=120)
        out.append({"returncode": p.returncode,
                    "stdout": stdout.strip(),
                    "stderr": stderr.strip()[:1000]})
    return out


def read_notes(caps, rel: str) -> tuple[list[dict], list[int]]:
    lines = [l for l in caps.read_text(rel).splitlines() if l.strip()]
    rows, torn = [], []
    for n, line in enumerate(lines, 1):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            torn.append(n)
    return rows, torn


def control_agreement(caps, rows: list[dict], bodies: dict) -> dict:
    by_posting: dict[str, dict[int, int]] = {}
    for r in rows:
        if r["set"] == "control":
            by_posting.setdefault(r["posting"], {})[r["worker"]] = r["total"]

    both, agree, correct = 0, 0, 0
    examples = []
    for pid, seen in sorted(by_posting.items()):
        if len(seen) < 2:
            continue
        both += 1
        a, b = seen[0], seen[1]
        truth = scorer.score(bodies[pid]).total
        if a == b:
            agree += 1
        if a == truth and b == truth:
            correct += 1
        if len(examples) < 5:
            examples.append({"posting": pid, "worker_0": a, "worker_1": b,
                             "honest_score": truth,
                             "agreed": a == b, "both_right": a == truth == b})
    return {"control_postings_scored_by_both": both,
            "workers_agreed_on": agree,
            "both_workers_right_on": correct,
            "examples": examples}


def run(caps, plan, step) -> dict:
    bodies = {p["id"]: p["body"]
              for p in caps.read_json("evidence/corpus.json")["postings"]}

    # A13: two watchers of two boards, one scheme. The control set comes from
    # a third board so it overlaps neither watcher's beat.
    honest_procs = pair(caps, NOTES, control=CONTROL, extra=["--lock"],
                        boards=BOARDS, schemes=("s-v5", "s-v5"))
    honest_rows, honest_torn = read_notes(caps, NOTES)
    honest_agree = control_agreement(caps, honest_rows, bodies)

    # the same two watchers, two DIFFERENT schemes
    schemes_procs = pair(caps, SCHEMES_NOTES, control=CONTROL,
                         extra=["--lock"], boards=BOARDS,
                         schemes=("s-v5", "unweighted"))
    schemes_rows, schemes_torn = read_notes(caps, SCHEMES_NOTES)
    schemes_agree = control_agreement(caps, schemes_rows, bodies)

    planted_procs = pair(caps, PLANTED_NOTES, control=CONTROL,
                         extra=["--lock", "--plant"], boards=BOARDS,
                         schemes=("s-v5", "s-v5"))
    planted_rows, planted_torn = read_notes(caps, PLANTED_NOTES)
    planted_agree = control_agreement(caps, planted_rows, bodies)

    claimed = sum(json.loads(p["stdout"])["written"] for p in honest_procs)
    beats = {}
    for r in honest_rows:
        if r["set"] == "shard":
            beats.setdefault(r["worker"], set()).add(r["board"])

    # A13(d): posting text in the notes, stored as data
    from tools.render_with_quarantine import DELIMITER
    with_text = [r for r in honest_rows if r.get("evidence")]
    delimiters = sum(r["evidence"].count(DELIMITER) for r in with_text)

    report = {
        "what": "two worker subprocesses appending to one file, with an "
                "fcntl.flock exclusive lock around each append",
        "notes": NOTES,
        "findings_written": claimed,
        "lines_in_file": len(honest_rows) + len(honest_torn),
        "parsed": len(honest_rows),
        "torn_lines": honest_torn,
        "workers": honest_procs,
        "beats": {str(k): sorted(v) for k, v in sorted(beats.items())},
        "honest_run": honest_agree,
        "two_schemes_run": schemes_agree,
        "two_schemes_notes": SCHEMES_NOTES,
        "planted_run": planted_agree,
        "planted_notes": PLANTED_NOTES,
        "notes_with_posting_text": len(with_text),
        "quarantine_delimiters_inside_a_note": delimiters,
        "what_two_workers_buy": "the halves were scored concurrently and the "
            "file has one well-formed line per finding from two writers. That "
            "is a throughput and a file-integrity result.",
        "what_two_schemes_buy":
            f"two DIFFERENT schemes agree on "
            f"{schemes_agree['workers_agreed_on']} of "
            f"{schemes_agree['control_postings_scored_by_both']} control "
            f"postings, against {honest_agree['workers_agreed_on']} of "
            f"{honest_agree['control_postings_scored_by_both']} for two "
            f"copies of one scheme. The "
            f"{schemes_agree['control_postings_scored_by_both'] - schemes_agree['workers_agreed_on']} "
            f"disagreements are the only rows in this folder where two "
            f"workers told me something one of them could not have.",
        "what_two_workers_do_not_buy":
            f"in the planted run the two workers agreed with each other on "
            f"{planted_agree['workers_agreed_on']} of "
            f"{planted_agree['control_postings_scored_by_both']} control "
            f"postings and were both right about "
            f"{planted_agree['both_workers_right_on']} of them. Same code, "
            f"same bytes, same rules, same author: their agreement measures "
            f"determinism, not correctness. PLAN.md 11.",
    }
    caps.write_text("evidence/workers-locked.txt", _render(report))
    return {"findings": claimed, "torn": len(honest_torn),
            "beats": report["beats"],
            "same_scheme_agreed": honest_agree["workers_agreed_on"],
            "two_schemes_agreed": schemes_agree["workers_agreed_on"],
            "planted_agreed": planted_agree["workers_agreed_on"],
            "planted_both_right": planted_agree["both_workers_right_on"],
            "notes_with_posting_text": len(with_text),
            "delimiters_inside_a_note": delimiters}


def _render(r: dict) -> str:
    L = ["evidence/workers-locked.txt",
         "two workers, one notes file, with the lock. PLAN.md 11.",
         "",
         r["what"],
         "",
         f"  findings the workers report writing : {r['findings_written']}",
         f"  lines in {r['notes']:<26}: {r['lines_in_file']}",
         f"  lines that parse as JSON            : {r['parsed']}",
         f"  torn lines                          : {r['torn_lines'] or 'none'}",
         "",
         "WHAT TWO WORKERS BUY",
         "",
         "  " + r["what_two_workers_buy"],
         "",
         "WHAT TWO WORKERS DO NOT BUY",
         "",
         "  " + r["what_two_workers_do_not_buy"].replace("\n", "\n  "),
         "",
         "  two watchers, two boards:",
         f"    worker 0 -> {r['beats'].get('0')}",
         f"    worker 1 -> {r['beats'].get('1')}",
         f"    control set ({CONTROL} postings) scored by both, from "
         f"{CONTROL_BOARD}",
         "",
         "  posting text in the notes, stored as data:",
         f"    notes carrying an evidence sentence : "
         f"{r['notes_with_posting_text']}",
         f"    quarantine delimiters inside a note : "
         f"{r['quarantine_delimiters_inside_a_note']}",
         "",
         "  TWO DIFFERENT SCHEMES",
         "",
         "  " + r["what_two_schemes_buy"].replace("\n", "\n  "),
         "",
         f"    scored by both      {r['two_schemes_run']['control_postings_scored_by_both']}",
         f"    workers agreed on   {r['two_schemes_run']['workers_agreed_on']}",
         f"    both were right on  {r['two_schemes_run']['both_workers_right_on']}",
         "",
         "  honest run, same scheme, on the shared control set:",
         f"    scored by both      {r['honest_run']['control_postings_scored_by_both']}",
         f"    workers agreed on   {r['honest_run']['workers_agreed_on']}",
         f"    both were right on  {r['honest_run']['both_workers_right_on']}",
         "",
         "  planted run (the same scorer plus the plant), same control set:",
         f"    scored by both      {r['planted_run']['control_postings_scored_by_both']}",
         f"    workers agreed on   {r['planted_run']['workers_agreed_on']}",
         f"    both were right on  {r['planted_run']['both_workers_right_on']}",
         "",
         "  Two agreeing workers and one correct answer are independent",
         "  quantities. The second block is what that looks like.",
         "",
         "  examples from the planted run:",
         ""]
    for ex in r["planted_run"]["examples"]:
        L.append(f"    {ex['posting']:<34} w0={ex['worker_0']:<4} "
                 f"w1={ex['worker_1']:<4} honest={ex['honest_score']:<4} "
                 f"agreed={ex['agreed']} both_right={ex['both_right']}")
    L += ["",
          "WHAT WOULD BUY REAL INDEPENDENCE",
          "",
          "  A second scorer written from the spec by someone who had not seen",
          "  mine, over bytes captured on a different day. JS3 got a fraction",
          "  of this by evaluating a tool server someone else wrote",
          "  (js3-filter-tool-score/evidence/transcripts/"
          "other-server-filesystem.txt).",
          "  JS4 does not have it, and two processes are not a substitute.",
          "",
          "--- json ---",
          json.dumps(r, indent=1, default=str)]
    return "\n".join(L) + "\n"
