"""Recall at k for search_docs (step 8). For each of Ethan's questions in eval/retrieval_questions.json, is the passage
he named in the top k that search_docs returns? Uses tools.rank, the same ranking the agents get. No model is called.

    python -m datasentry.recall [--k 5] [--out results/<dir>]
    python -m datasentry.recall --compare --out results/<dir>     # search versions 1 and 2, both sets of questions
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

from datasentry.tools import rank

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "eval" / "retrieval_questions.json"


def measure(chunks, qs, k=5, version=1):
    ids = {c["id"] for c in chunks}
    bad = [q["answer"] for q in qs["questions"] if q["answer"] not in ids]
    if bad:
        raise ValueError(f"answer passages not in the corpus: {bad}")
    per = []
    for q in qs["questions"]:
        top = [r["id"] for r in rank(chunks, q["question"], k, version=version)]
        per.append({"id": q["id"], "question": q["question"], "answer": q["answer"], "top": top,
                    "rank": top.index(q["answer"]) + 1 if q["answer"] in top else None})
    found = sum(p["rank"] is not None for p in per)
    return {"k": k, "asked": len(per), "found": found, "recall": round(found / len(per), 3) if per else None,
            "per_question": per,
            "unanswerable": [{"id": q["id"], "question": q["question"],
                              "top": [r["id"] for r in rank(chunks, q["question"], k, version=version)]}
                             for q in qs.get("unanswerable", [])]}


def compare(chunks, qs, k=5):
    """Both search versions on both sets of Ethan's questions: the first set (written before any search was run) and
    the second (written after version 1 was measured, before version 2 was built)."""
    first = {"questions": qs["questions"], "unanswerable": qs.get("unanswerable", [])}
    return {"k": k, "second_set_written": qs["second_set"]["written_by"],
            "versions": {str(v): {"first_set": measure(chunks, first, k, v),
                                  "second_set": measure(chunks, qs["second_set"], k, v)} for v in (1, 2)}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--out", default=str(ROOT / "results" / f"{date.today()}-retrieval"))
    ap.add_argument("--compare", action="store_true", help="both search versions on both sets of questions")
    a = ap.parse_args(argv)
    qs = json.loads(QUESTIONS.read_text())
    chunks = json.loads((ROOT / qs["corpus"]).read_text())
    if a.compare:
        r = compare(chunks, qs, a.k)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "recall-v1-v2.json").write_text(json.dumps(r, indent=1) + "\n")
        for v, sets in r["versions"].items():
            for name, m in sets.items():
                print(f"version {v}, {name}: {m['found']}/{m['asked']}  missed: "
                      f"{[p['id'] for p in m['per_question'] if not p['rank']]}")
        print(f"written: {out / 'recall-v1-v2.json'}")
        return 0
    r = measure(chunks, qs, a.k)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "recall.json").write_text(json.dumps(r, indent=1) + "\n")
    print(f"recall at {a.k}: {r['found']}/{r['asked']}")
    for p in r["per_question"]:
        print(f"  {p['id']} {'rank ' + str(p['rank']) if p['rank'] else 'MISSED'}  {p['answer']}  top: {p['top']}")
    for u in r["unanswerable"]:
        print(f"  {u['id']} (unanswerable) top: {u['top']}")
    print(f"written: {out / 'recall.json'}")


if __name__ == "__main__":
    sys.exit(main())
