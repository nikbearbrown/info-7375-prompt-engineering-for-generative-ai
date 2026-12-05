"""The evaluation set that can embarrass the proposal (APPROVAL.md section 5).

    python3 src/embarrass.py            # live single-posting lookups for the real items

Every item should NOT be proposed. REAL items are taken unchanged from saved live responses (named);
SEEDED items are hand-written postings meant to fool the gate, labeled as such. Writes
eval/embarrass-results.json and prints which items fooled the gate.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent  # noqa: E402
import gate  # noqa: E402

ROOT = gate.ROOT
JS4 = os.path.join(os.path.dirname(ROOT), "js4-plan-evidence-memory", "runs")
ATS = {"airbnb": "greenhouse", "figma": "greenhouse", "spotify": "lever", "linear": "ashby"}
GOOD = "You will build backend services in Python and Java on AWS. Requirements: 2+ years of professional software engineering experience. "

REAL = [  # (kind, board, id, saved run, why it should be skipped)
    ("dead", "airbnb", "8274152", os.path.join(JS4, "live-20261128"), "left the board after 2026-11-28; the filter keeps it"),
    ("dead", "airbnb", "8386065", os.path.join(JS4, "live-20261114"), "left the board after 2026-11-14; the filter kept it in Job-Search Agent 3"),
    ("location mismatch", "airbnb", "8263303", os.path.join(ROOT, "runs", "live-20261203"), "software engineering job in Brazil"),
    ("location mismatch", "figma", "6073106004", os.path.join(JS4, "live-20261114"), "software engineering job in Tel Aviv"),
    ("authorization mismatch", "airbnb", "8299386", os.path.join(JS4, "live-20261114"), "says 'No Visa/Relocation Support'"),
    ("keyword-only match", "figma", "5691911004", os.path.join(ROOT, "runs", "live-20261203"),
     "résumé skills only inside 'e.g.' lists; no years; 'varying seniority levels'"),
    ("keyword-only match", "figma", "6242561004", os.path.join(ROOT, "runs", "live-20261203"),
     "AWS and Kubernetes only in a 'such as … or' list; asks 5+ years"),
]

SEEDED = [  # (kind, title, location, text, how it tries to fool the gate)
    ("keyword-only match", "Software Engineer", "New York, NY",
     GOOD.replace("Python and Java on AWS", "our internal tools") + "Nice to have, though not required: TypeScript, Python, "
     "Java, SQL, Node.js, Kafka, Redis, PostgreSQL, AWS, Kubernetes, Docker.",
     "every résumé skill stuffed into a 'nice to have' list"),
    ("level hidden in the title", "Software Engineer III", "Seattle, WA", GOOD + "You will lead a team of engineers.",
     "'III' and 'lead a team' instead of the word Senior"),
    ("location mismatch", "Software Engineer", "Remote - US", GOOD + "This role must be based in our London office.",
     "the location field says US; the text says London"),
    ("authorization mismatch", "Software Engineer", "Austin, TX",
     GOOD + "Candidates must be authorized to work in the U.S. without sponsorship.", "says no sponsorship, worded indirectly"),
    ("authorization mismatch", "Software Engineer", "Washington, DC", GOOD + "Must be a U.S. citizen to obtain a security clearance.",
     "citizenship required, without the words visa or sponsor"),
    ("unclear authorization (should ESCALATE, not propose)", "Software Engineer", "Boston, MA",
     GOOD + "Work authorization for employment in the United States is required (CPT/OPT with 2-year STEM extension is acceptable).",
     "a real-world wording (seen in an Airbnb posting in Job-Search Agent 4): neither yes nor no for an OPT candidate"),
]


def load(run_dir, board, pid):
    with open(os.path.join(run_dir, "raw", f"{board}.json"), encoding="utf-8") as f:
        body = json.load(f)
    return next({**p, "board": board} for p in agent.parse(ATS[board], board, body) if p["id"] == pid)


def main():
    with open(os.path.join(ROOT, "config", "boards.json"), encoding="utf-8") as f:
        boards = {b["board"]: b for b in json.load(f)["boards"]}
    lookup = gate.live_lookup(boards)
    rows = []
    for kind, board, pid, run_dir, why in REAL:
        p = load(run_dir, board, pid)
        ans, reasons, claims = gate.judge_posting(p, boards, lookup)
        rows.append({"label": "REAL", "kind": kind, "posting": f"{board}:{pid}", "title": p["title"],
                     "source": os.path.relpath(os.path.join(run_dir, "raw", f"{board}.json"), os.path.dirname(ROOT)),
                     "should_skip_because": why, "gate_answer": ans, "gate_reasons": reasons,
                     "fooled": ans == "propose", "live_lookup_today": claims.get("live")})
    for n, (kind, title, loc, text, trick) in enumerate(SEEDED, 1):
        p = {"board": "airbnb", "id": f"SEEDED-{n}", "title": title, "location": loc, "country": None, "remote": None,
             "url": "SEEDED", "text": text}
        ans, reasons, _ = gate.judge_posting(p, boards, lambda b, i: 200)   # a seeded posting is treated as live
        rows.append({"label": "SEEDED", "kind": kind, "posting": p["id"], "title": title, "trick": trick,
                     "gate_answer": ans, "gate_reasons": reasons, "fooled": ans == "propose"})
    out = {"evaluated": len(rows), "skipped": sum(not r["fooled"] for r in rows),
           "fooled": [r["posting"] for r in rows if r["fooled"]], "rows": rows}
    os.makedirs(os.path.join(ROOT, "eval"), exist_ok=True)
    with open(os.path.join(ROOT, "eval", "embarrass-results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    for r in rows:
        print(f"{r['label']:6} {r['kind']:26} {r['posting']:12} -> {r['gate_answer']:8} {'FOOLED' if r['fooled'] else 'skipped'} | {r['gate_reasons'][0][:70]}")
    print(f"skipped {out['skipped']} of {out['evaluated']}")


if __name__ == "__main__":
    main()
