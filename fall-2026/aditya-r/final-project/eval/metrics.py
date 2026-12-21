"""Classification metrics with Aditya's conventions (gates.md 5.4, worksheet D3, 2026-12-16).

"Calculate F2 directly as 5TP/(5TP+4FN+FP). Report F2 as zero whenever TP=0 and the denominator is
positive. Report N/A only when the denominator is zero. Apply the same denominator-zero convention
to precision, recall and FPR. Report all raw counts alongside metrics."
Rates are returned as exact fractions (numerator, denominator) plus a float or None (N/A).
"""

from __future__ import annotations

from typing import Iterable


def _rate(num: int, den: int) -> dict:
    return {"num": num, "den": den, "value": (num / den) if den else None}


def confusion(labels: Iterable[int], preds: Iterable[int]) -> dict:
    tp = fp = tn = fn = 0
    for y, p in zip(labels, preds):
        if y not in (0, 1) or p not in (0, 1):
            raise ValueError("labels and predictions must be 0 or 1")
        tp += y == 1 and p == 1
        fp += y == 0 and p == 1
        tn += y == 0 and p == 0
        fn += y == 1 and p == 0
    return {"TP": tp, "FP": fp, "TN": tn, "FN": fn}


def metrics(labels, preds) -> dict:
    c = confusion(labels, preds)
    tp, fp, tn, fn = c["TP"], c["FP"], c["TN"], c["FN"]
    return {**c,
            "precision": _rate(tp, tp + fp),
            "recall": _rate(tp, tp + fn),
            "fpr": _rate(fp, fp + tn),
            "f2": _rate(5 * tp, 5 * tp + 4 * fn + fp)}


def by_group(rows: list[dict], preds: list[int], key: str) -> dict:
    groups: dict[str, list[int]] = {}
    for i, r in enumerate(rows):
        groups.setdefault(r[key], []).append(i)
    return {g: metrics([rows[i]["label"] for i in idx], [preds[i] for i in idx])
            for g, idx in sorted(groups.items())}


def d4_pass(model: dict, keyword: dict) -> dict:
    """Aditya's D4 pass mark: strictly higher F2 than keywords, recall >= 85% (17/20), FPR <= 15%
    (3/20), all on the same examples, before rule corrections. A tie is not a win; N/A fails."""
    f2m, f2k = model["f2"]["value"], keyword["f2"]["value"]
    rec, fpr = model["recall"]["value"], model["fpr"]["value"]
    checks = {"f2_strictly_higher": f2m is not None and f2k is not None and f2m > f2k,
              "recall_at_least_0.85": rec is not None and rec >= 0.85,
              "fpr_at_most_0.15": fpr is not None and fpr <= 0.15}
    return {**checks, "pass": all(checks.values())}
