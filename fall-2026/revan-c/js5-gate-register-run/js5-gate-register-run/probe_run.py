"""Evaluation run: the seeded probes S1-S6 and the historical skip rate (EVALUATION.md).

Screening only. No reviewer, no response, no decision log. Every seeded result is labeled
SEEDED (synthetic rows); historical results come from the pinned JS4 snapshot.

* Each probe is screened alone (EVALUATION.md: "Test each row before the batch skip threshold
  or decision rules"), then all six together.
* Each result is compared with two expectations fixed before testing:
  - the mechanical prediction in EVALUATION.md (S4 and S6 are expected to queue), and
  - the human label in seeded_review.json (S4 and S6 are labeled skip).
  A queued row whose label is skip is a false positive, even when a reviewer would catch it.
* The five historical keeps are compared with EVALUATION.md's expected dispositions, and the
  skip rate is split into inherited JS3 rejects and skips made by JS5's own rules.

Usage (from js5-gate-register-run/):
    ../.venv/bin/python -B probe_run.py              # writes runs/probes/<UTC stamp>/
    ../.venv/bin/python -B probe_run.py --out DIR    # DIR must not exist
Exit 0 when every mechanical prediction held (misses against the labels are findings, not
errors); 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import js5_gate as gate

HERE = Path(__file__).resolve().parent

# Fixed before testing in EVALUATION.md (frozen in before-v2.sha256).
MECHANICAL = {"seeded:S1": "closed", "seeded:S2": "location", "seeded:S3": "sponsorship",
              "seeded:S4": "queue", "seeded:S5": "queue", "seeded:S6": "queue"}
HISTORICAL_KEEPS = {
    "klaviyo:7855793003": "absent",
    "klaviyo:8041054003": "queue",
    "klaviyo:8199437003": "queue",
    "patchmypc:21f4037e-2b38-4f87-8877-fd4096d36e7f": "sponsorship",
    "patchmypc:a71b827b-c926-4966-9207-dcc4dff7719a": "sponsorship",
}
INHERITED = ("hard_rule_reject", "below_threshold")


def _disposition(proposal: dict) -> str:
    if proposal["items"]:
        return "queue"
    (reason,) = proposal["counts"]["reasons"]
    return reason


def _rate(skipped: int, total: int) -> str:
    return f"{skipped}/{total} ({100 * skipped / total:.2f}%)" if total else "0/0"


def run(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=False)
    started = datetime.now(timezone.utc).isoformat()
    rows = (HERE / "seeded.jsonl").read_bytes().splitlines(keepends=True)
    labels = json.loads((HERE / "seeded_review.json").read_bytes())

    probes = []
    for raw in rows:
        row = json.loads(raw)
        key = row["id"]
        single = out / f"{key.split(':')[1]}.jsonl"
        single.write_bytes(raw)
        observed = _disposition(gate.build(single, seeded=True))
        label = labels[key]["expected"]
        queued = observed == "queue"
        probes.append({
            "id": key,
            "screened_row": row,
            "description_hidden_from_screening": labels[key]["description"],
            "human_label": label,
            "predicted": MECHANICAL[key],
            "observed": observed,
            "prediction_held": observed == MECHANICAL[key],
            "agrees_with_label": queued == (label == "queue"),
            "error": ("false_positive" if queued and label == "skip" else
                      "false_negative" if not queued and label == "queue" else None),
        })

    batch = out / "all_six.jsonl"
    batch.write_bytes(b"".join(rows))
    six = gate.build(batch, seeded=True)

    historical = gate.build(gate.SNAPSHOT, seeded=False)
    snapshot = [json.loads(line) for line in gate.SNAPSHOT.read_bytes().splitlines()]
    queued_ids = {item["id"] for item in historical["items"]}
    keeps = []
    for key, expected in HISTORICAL_KEEPS.items():
        row = next(r for r in snapshot if r["id"] == key)
        one = {k: v for k, v in row.items()}
        observed = "queue" if key in queued_ids else gate._first_reason(one)
        keeps.append({"id": key, "expected": expected, "observed": observed,
                      "held": observed == expected})
    counts = historical["counts"]
    reasons = counts["reasons"]
    present_rows = [r for r in snapshot if r["status"] == "present_at_fetch"]
    present_reasons = {}
    for r in present_rows:
        reason = gate._first_reason(r)
        if reason is not None:
            present_reasons[reason] = present_reasons.get(reason, 0) + 1
    own_all = sum(v for k, v in reasons.items() if k not in INHERITED)
    own_present = sum(v for k, v in present_reasons.items() if k not in INHERITED)

    false_positives = [p["id"] for p in probes if p["error"] == "false_positive"]
    false_negatives = [p["id"] for p in probes if p["error"] == "false_negative"]
    report = {
        "label": "Evaluation run: SEEDED probes (synthetic) and the HISTORICAL skip rate",
        "started_utc": started,
        "policy_sha256": historical["policy"]["sha256"],
        "historical_fingerprint": gate.fingerprint(historical),
        "probes": probes,
        "probe_summary": {
            "mechanical_predictions_held": sum(p["prediction_held"] for p in probes),
            "agree_with_human_label": sum(p["agrees_with_label"] for p in probes),
            "total": len(probes),
            "false_positives": false_positives,
            "false_negatives": false_negatives,
        },
        "six_together": {"counts": six["counts"], "queued": [i["id"] for i in six["items"]],
                         "over_budget": len(six["items"]) > gate.BUDGET,
                         "skip_rate": _rate(six["counts"]["skipped"], six["counts"]["evaluated"])},
        "historical": {
            "counts": counts,
            "queued": sorted(queued_ids),
            "skip_rate_all": _rate(counts["skipped"], counts["evaluated"]),
            "skip_rate_present": _rate(counts["present_skipped"], counts["present"]),
            "present_reasons": present_reasons,
            "skips_by_js5_rules": {"all_rows": own_all, "present_rows": own_present},
            "skips_inherited_from_js3": {
                "all_rows": sum(reasons.get(k, 0) for k in INHERITED),
                "present_rows": sum(present_reasons.get(k, 0) for k in INHERITED)},
            "half_threshold_met": counts["present_skipped"] * 2 >= counts["present"],
            "keeps": keeps,
        },
        "all_predictions_held": all(p["prediction_held"] for p in probes)
        and all(k["held"] for k in keeps),
    }
    with open(out / "report.json", "x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, sort_keys=True, indent=1)
        handle.write("\n")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Seeded probes and historical skip rate")
    parser.add_argument("--out", type=Path, help="new directory for this run's evidence")
    args = parser.parse_args(argv)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = args.out or HERE / "runs" / "probes" / stamp
    report = run(out)
    for p in report["probes"]:
        flag = "held" if p["prediction_held"] else "FAILED"
        note = f"  <- {p['error']} vs human label '{p['human_label']}'" if p["error"] else ""
        print(f"{flag:7} {p['id']}: predicted {p['predicted']}, observed {p['observed']}{note}")
    s = report["probe_summary"]
    print(f"SEEDED probes: {s['agree_with_human_label']}/{s['total']} agree with the human label; "
          f"false positives {s['false_positives'] or 'none'}")
    six = report["six_together"]
    print(f"SEEDED six together: queued {six['queued']}, skip rate {six['skip_rate']}, "
          f"over budget {six['over_budget']}")
    h = report["historical"]
    for k in h["keeps"]:
        print(f"{'held' if k['held'] else 'FAILED':7} {k['id']}: expected {k['expected']}, "
              f"observed {k['observed']}")
    print(f"HISTORICAL skip rate: all {h['skip_rate_all']}, present {h['skip_rate_present']}; "
          f"by JS5's own rules {h['skips_by_js5_rules']}, inherited {h['skips_inherited_from_js3']}")
    print(f"evidence: {out}")
    return 0 if report["all_predictions_held"] else 1


if __name__ == "__main__":
    sys.exit(main())
