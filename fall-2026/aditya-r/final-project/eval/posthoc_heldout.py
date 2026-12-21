#!/usr/bin/env python3
"""Post-hoc reading of the single held-out run. It changes no result and scores nothing.

    .venv/bin/python -B -m eval.posthoc_heldout <_private/final-eval-heldout-.../results-with-text.json>

Written after the frozen run (Claude, Opus 5.5, 2026-12-18), so nothing here is part of the frozen
protocol. Two things:

1. Cause of each workflow miss, read from the stored rows. The frozen script labelled a flagged
   positive that did not reach review "incorrect_suppression". For two rows no rule fired: the
   final status was "needs_review" because the vocabulary router (daythread/rules.route) found no
   concern word, and run_checks creates no review item for that status (INTERFACE.md, "How model
   and rules combine"). This file records the corrected cause. The frozen files are not edited.
2. The development shortcut probes, repeated as counts on the held-out rows: the phrases the
   development diagnostics flagged, keyword overlap and score saturation.

Writes eval/results/posthoc/heldout_posthoc.json (ids, counts and scores only; no sentence text).
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

from data.textutil import normalize

FP = Path(__file__).resolve().parents[1]
PHRASES = ["nothing else", "long after the dose was due", "without a single bite of anything",
           "still", "i didn't", "box", "dose", "was due"]


def main(argv: list[str]) -> int:
    d = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    fm = {p["id"]: p for p in d["model_only"]["finetuned"]["predictions"]}
    causes = []
    for r in d["workflow"]["rows"]:
        if r["outcome"] in ("caught", "correct_negative"):
            continue
        fired = sorted({x for s in r["sentences"] for x in s["rule_reasons"]})
        finals = [s["final"] for s in r["sentences"]]
        if r["outcome"] == "incorrect_suppression" and not fired and "needs_review" in finals:
            cause = "flagged but unroutable: no concern vocabulary, final needs_review, no review item (no rule fired)"
        elif r["outcome"] == "incorrect_suppression":
            cause = "suppressed by rule: " + ", ".join(fired)
        elif r["outcome"] == "rule_rescue":
            cause = "false flag suppressed by rule: " + ", ".join(fired)
        elif r["outcome"] == "false_alert":
            cause = "flagged, no rule fired, routed to " + ", ".join(r["review_concern_types"])
        else:
            cause = "model score below threshold"
        causes.append({"id": r["id"], "label": r["label"], "case_type": r["case_type"],
                       "concern_type": r["concern_type"], "frozen_outcome": r["outcome"],
                       "model_only_score": fm[r["id"]]["score"],
                       "workflow_sentence_scores": [s["model_score"] for s in r["sentences"]],
                       "finals": finals, "rules_fired": fired, "cause": cause})
    phrase_counts = {}
    for ph in PHRASES:
        rx = re.compile(r"(?<![a-z0-9'])" + re.escape(ph) + r"(?![a-z0-9'])")
        c = Counter(f"label{p['label']}_pred{p['pred']}" for p in fm.values() if rx.search(normalize(p["text"])))
        phrase_counts[ph] = dict(sorted(c.items()))
    neg = [p for p in fm.values() if p["label"] == 0]
    pos = [p for p in fm.values() if p["label"] == 1]
    out = {"schema": "daythread.heldout-posthoc/1",
           "label": "post-hoc reading after the single frozen run; not part of the frozen protocol; changes no result",
           "source_run": d["meta"]["started_at"], "source_commit": d["meta"]["head"],
           "workflow_miss_causes": causes,
           "corrected_counts": {
               "rule_suppressions_of_positives": sum(c["cause"].startswith("suppressed by rule") for c in causes),
               "unroutable_flagged_positives": sum(c["cause"].startswith("flagged but unroutable") for c in causes),
               "rule_rescues": sum(c["frozen_outcome"] == "rule_rescue" for c in causes)},
           "shortcut_probe": {
               "phrase_counts": phrase_counts,
               "negatives_keyword_fires": {"n": sum(bool(p["keyword_hits"]) for p in neg),
                                           "finetuned_fp": sum(p["pred"] for p in neg if p["keyword_hits"])},
               "negatives_keyword_silent": {"n": sum(not p["keyword_hits"] for p in neg),
                                            "finetuned_fp": sum(p["pred"] for p in neg if not p["keyword_hits"])},
               "positives_keyword_fires": {"n": sum(bool(p["keyword_hits"]) for p in pos),
                                           "finetuned_tp": sum(p["pred"] for p in pos if p["keyword_hits"])},
               "positives_keyword_silent": {"n": sum(not p["keyword_hits"] for p in pos),
                                            "finetuned_tp": sum(p["pred"] for p in pos if not p["keyword_hits"])},
               "score_saturation": {"negatives_ge_0.9": sum(float(p["score"]) >= 0.9 for p in neg),
                                    "negatives_flagged": sum(p["pred"] for p in neg),
                                    "positives_below_threshold": sum(not p["pred"] for p in pos),
                                    "positives_below_0.5": sum(float(p["score"]) < 0.5 for p in pos)}}}
    folder = FP / "eval" / "results" / "posthoc"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "heldout_posthoc.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"corrected_counts": out["corrected_counts"],
                      "causes": [(c["id"], c["case_type"], c["cause"]) for c in causes]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
