"""Recall at k for search_docs (step 8). For each of Ethan's questions in eval/retrieval_questions.json, is the passage
he named in the top k that search_docs returns? Uses tools.rank, the same ranking the agents get. No model is called.

    python -m datasentry.recall [--k 5] [--out results/<dir>]
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

from datasentry.tools import rank

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "eval" / "retrieval_questions.json"


def measure(chunks, qs, k=5):
    ids = {c["id"] for c in chunks}
    bad = [q["answer"] for q in qs["questions"] if q["answer"] not in ids]
    if bad:
        raise ValueError(f"answer passages not in the corpus: {bad}")
    per = []
    for q in qs["questions"]:
        top = [r["id"] for r in rank(chunks, q["question"], k)]
        per.append({"id": q["id"], "question": q["question"], "answer": q["answer"], "top": top,
                    "rank": top.index(q["answer"]) + 1 if q["answer"] in top else None})
    found = sum(p["rank"] is not None for p in per)
    return {"k": k, "asked": len(per), "found": found, "recall": round(found / len(per), 3) if per else None,
            "per_question": per,
            "unanswerable": [{"id": q["id"], "question": q["question"],
                              "top": [r["id"] for r in rank(chunks, q["question"], k)]}
                             for q in qs.get("unanswerable", [])]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--out", default=str(ROOT / "results" / f"{date.today()}-retrieval"))
    a = ap.parse_args(argv)
    qs = json.loads(QUESTIONS.read_text())
    chunks = json.loads((ROOT / qs["corpus"]).read_text())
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
