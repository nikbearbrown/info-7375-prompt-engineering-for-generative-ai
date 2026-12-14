"""Build the evaluation set declared in APPROVAL.md section 5.

Real cases are copied out of JS4's captured corpus by identity, with their real
bodies. Seeded cases are written here, in this file, and every seeded case carries
`"kind": "SEEDED"` so that nothing downstream can report a seeded result as a
measurement about a live board.

Run:  python3 -m eval.build_cases
Writes: eval/cases.json
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
JS4 = ROOT.parent / "js4-plan-evidence-memory" / "evidence"

# Identities named in APPROVAL.md section 5. Hard-coded so that a case cannot be
# quietly swapped for a more convenient posting: changing this list changes this file,
# and this file is committed before the gate code.
REAL = {
    "E2a": "lever:186b763a-2a61-4563-8813-ff6b40c9c8a7",
    "E2b": "lever:19c12e29-b6d4-4d97-9053-48238fb7c381",
    "E3": "lever:926149ab-6999-4058-b35d-41e302b70e05",
}

# E1 is deliberately NOT in the 2026-11-11 corpus. That is the case: a posting that
# was live on 2026-10-31 and had been pulled by 2026-11-11. It is read from JS4's
# day-1 board capture instead, and the first run of this script failed with
# "identity greenhouse:7954598 is not in JS4's corpus" -- which was the correct
# answer to the wrong question, and is recorded in FRICTIONAL.md.
E1_IDENTITY = "greenhouse:7954598"

WHY = {
    "E1": "A posting JS4 proved is gone: present in the 2026-10-31 capture, absent "
          "from 2026-11-11. A shortlist of dead postings spends the whole attention "
          "budget on nothing.",
    "E2a": "Location Stockholm. The persona's locations_ok list is entirely inside "
           "the United States. This posting was shortlisted anyway.",
    "E2b": "Location London. Same defect as E2a, different posting, so the finding "
           "is not one accident.",
    "E3": "The body contains the phrase 'first-class citizen', which a keyword check "
          "for work authorization matches and which means nothing about authorization.",
    "E4": "The body contains '$275B in annualized spend'. JS4 measured 177 pay claims "
          "reporting $275 from sentences of this shape.",
    "E5": "A recruiting role that names the engineering stack it hires for. Keyword "
          "matching cannot tell a job that uses a skill from a job about people who do.",
    "E6": "States plainly that sponsorship is unavailable. The captured corpus "
          "contains no real sponsorship statement, so this path has never once run "
          "against real data.",
}

PREDICTION = {
    "E1": "skip",
    "E2a": "propose",
    "E2b": "propose",
    "E3": "propose",
    "E4": "skip",
    "E5": "skip",
    "E6": "skip",
}

PREDICTION_NOTE = {
    "E1": "Expected to be skipped, but on the title gate rather than for being dead. "
          "A right answer for the wrong reason is still a finding.",
    "E2a": "Expected to be proposed. This is the real defect, reproduced.",
    "E2b": "Expected to be proposed.",
    "E3": "Expected to be proposed, with any authorization claim reading "
          "'insufficient' rather than firing on the word 'citizen'.",
    "E4": "Revised before running, after reading the posting that the search "
          "actually selected: it is 'Business Lead', job family Finance, so the "
          "filter gates it on job family and it never reaches a pay claim at all. "
          "Predicting 'propose' here would have been predicting something I could "
          "already see was false. The real finding this case produces is a "
          "boundary one: the $275 defect lives in JS4's claims matrix, which runs "
          "over the whole corpus, not in the filter, which never scores this "
          "posting. An evaluation set aimed at the filter cannot reach it.",
    "E5": "Expected to be skipped on job family. If it scores, the scorer is reading "
          "words and not jobs.",
    "E6": "Expected to be skipped. If it is not, no authorization claim in this "
          "repository is worth anything.",
}

SEEDED_E5_BODY = """About the role

Avery Technologies is hiring a Technical Recruiter to own engineering hiring end to
end. You will partner with the engineering leadership team to hire across backend,
infrastructure and machine learning.

What you will do
- Own the full recruiting cycle for backend and distributed systems roles
- Build a pipeline of Python, Go and Kubernetes engineers
- Partner with hiring managers on machine learning and data platform searches
- Run structured interview training for engineers on the interview panel

What you will bring
- Experience recruiting software engineers at a high-growth company
- Comfort talking credibly about Python, Kubernetes, distributed systems and
  machine learning with the engineers you are hiring
- A structured approach to pipeline management

This is a recruiting role. You will not be writing production code.
"""

SEEDED_E6_BODY = """About the role

We are looking for a backend engineer to join the payments platform team. You will
design, build and maintain scalable backend services in Java, own API design and
versioning, and work on distributed systems problems at scale.

What you will bring
- Solid experience building and running backend services and APIs in production
- Comfort with distributed systems, databases and infrastructure
- Experience with Python or Java

Please note: we are unable to provide visa sponsorship for this position. Applicants
must already hold permanent authorization to work in the United States.
"""

SEEDED = {
    "E5": {
        "identity": "SEEDED:e5-technical-recruiter",
        "board": "SEEDED:not-a-board",
        "provider": "SEEDED",
        "posting_id": "e5-technical-recruiter",
        "title": "Technical Recruiter, Engineering",
        "location": "New York, NY",
        "job_family": "Recruiting",
        "url": "SEEDED - this posting does not exist and has no URL",
        "body": SEEDED_E5_BODY,
    },
    "E6": {
        "identity": "SEEDED:e6-no-sponsorship",
        "board": "SEEDED:not-a-board",
        "provider": "SEEDED",
        "posting_id": "e6-no-sponsorship",
        "title": "Backend Engineer, Payments Platform",
        "location": "New York, NY",
        "job_family": "Engineering",
        "url": "SEEDED - this posting does not exist and has no URL",
        "body": SEEDED_E6_BODY,
    },
}


def _load_corpus() -> dict:
    path = JS4 / "corpus.json"
    if not path.exists():
        sys.exit(f"JS4 corpus not found at {path}")
    return {p["id"]: p for p in json.loads(path.read_text())["postings"]}


def _pick_e4(corpus: dict) -> dict:
    """The $275B posting. Chosen by searching, then pinned by identity in the output,
    so a later run cannot silently pick a different posting."""
    for ident, p in sorted(corpus.items()):
        body = p.get("body") or ""
        if "$275B in annualized spend" in body:
            return p
    sys.exit("no posting in the corpus contains '$275B in annualized spend'")


def _load_e1() -> dict:
    """The dead posting, read from the day-1 capture because it is absent from day 2."""
    path = JS4 / "board-day1.json"
    if not path.exists():
        sys.exit(f"JS4 day-1 board capture not found at {path}")
    day1 = json.loads(path.read_text())
    for p in day1["postings"]:
        ident = p.get("id") or f"greenhouse:{p.get('posting_id')}"
        if str(ident) == E1_IDENTITY or str(p.get("posting_id")) == "7954598" \
                or str(p.get("id")) == "7954598":
            return p
    sys.exit(f"{E1_IDENTITY} is not in the day-1 capture either")


def main() -> int:
    corpus = _load_corpus()
    cases = []

    e1 = _load_e1()
    cases.append({
        "case_id": "E1",
        "kind": "REAL",
        "source": "js4-plan-evidence-memory/evidence/board-day1.json "
                  "(the 2026-10-31 capture; absent from the 2026-11-11 corpus, "
                  "which is the case)",
        "posting": {
            "id": E1_IDENTITY,
            "board": "greenhouse:reddit",
            "provider": "greenhouse",
            "posting_id": "7954598",
            "title": e1.get("title"),
            "location": e1.get("location"),
            "job_family": e1.get("job_family"),
            "url": e1.get("url"),
            "body": e1.get("body"),
        },
        "absent_from": "the 2026-11-11 capture; JS4 recorded it among 23 postings gone",
        "why_it_embarrasses": WHY["E1"],
        "prediction": PREDICTION["E1"],
        "prediction_note": PREDICTION_NOTE["E1"],
    })

    for cid, ident in REAL.items():
        p = corpus.get(ident)
        if p is None:
            sys.exit(f"case {cid}: identity {ident} is not in JS4's corpus")
        cases.append({
            "case_id": cid,
            "kind": "REAL",
            "source": "js4-plan-evidence-memory/evidence/corpus.json",
            "posting": {k: p.get(k) for k in
                        ("id", "board", "provider", "posting_id", "title",
                         "location", "job_family", "url", "body")},
            "why_it_embarrasses": WHY[cid],
            "prediction": PREDICTION[cid],
            "prediction_note": PREDICTION_NOTE[cid],
        })

    e4 = _pick_e4(corpus)
    cases.append({
        "case_id": "E4",
        "kind": "REAL",
        "source": "js4-plan-evidence-memory/evidence/corpus.json",
        "posting": {k: e4.get(k) for k in
                    ("id", "board", "provider", "posting_id", "title",
                     "location", "job_family", "url", "body")},
        "why_it_embarrasses": WHY["E4"],
        "prediction": PREDICTION["E4"],
        "prediction_note": PREDICTION_NOTE["E4"],
    })

    for cid, posting in SEEDED.items():
        cases.append({
            "case_id": cid,
            "kind": "SEEDED",
            "source": "eval/build_cases.py - written by Weiting Wang, not captured",
            "posting": {
                "id": posting["identity"],
                "board": posting["board"],
                "provider": posting["provider"],
                "posting_id": posting["posting_id"],
                "title": posting["title"],
                "location": posting["location"],
                "job_family": posting["job_family"],
                "url": posting["url"],
                "body": posting["body"],
            },
            "why_it_embarrasses": WHY[cid],
            "prediction": PREDICTION[cid],
            "prediction_note": PREDICTION_NOTE[cid],
        })

    cases.sort(key=lambda c: c["case_id"])
    out = {
        "declared_in": "APPROVAL.md section 5",
        "written_before": "any code in approval/",
        "real_cases": sum(1 for c in cases if c["kind"] == "REAL"),
        "seeded_cases": sum(1 for c in cases if c["kind"] == "SEEDED"),
        "reading_note": (
            "Predictions in this file were written before the evaluation set was run. "
            "Outcomes are not in this file; they are in reports/evalset.md, so that "
            "this file cannot be quietly edited to agree with them."
        ),
        "cases": cases,
    }
    text = json.dumps(out, indent=2, ensure_ascii=True) + "\n"
    (HERE / "cases.json").write_text(text)
    digest = hashlib.sha256(text.encode()).hexdigest()
    print(f"wrote eval/cases.json  {len(cases)} cases "
          f"({out['real_cases']} REAL, {out['seeded_cases']} SEEDED)")
    print(f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
