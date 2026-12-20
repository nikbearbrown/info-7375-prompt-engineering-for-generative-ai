# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 7.5-7.8, 9.1, 10 and 11 (owner
# choices 11.1 option b, 11.5 option a), packet/ACTION-SURFACE.md sections 1, 2, 4 and 6, packet/GATES.md
# section 5 and tests/test_score.py (commit df42b850).
"""Separate scorer: pre-gate classifications of a sealed run against reference labels (PLAN.md 7.7).

Usage (from the final-project folder, only after the run has stopped):
    python3 -m evaluation.score --run-dir RUN_DIR --inputs INPUTS_CSV --labels LABELS_CSV \
        --labels-sha256 SHA256 --results-root EVALUATION_RESULTS_ROOT

Reads only: the run's state, stop record, evidence and review proposals, the run's inputs file (checked against
the run state) and the given label file (checked against its SHA-256). Writes only
results_root/<run_id>/score.json, once. Never reads gate receipts, so human decisions cannot change the score
(GATES.md section 5). Does not import the matcher (agent.retrieve, agent.model, agent.loop).
"""

import argparse
import csv
import datetime
import hashlib
import io
import json
import pathlib
import re
import sys

CLASSES = ("match", "no match", "ambiguous")
LABEL_COLUMNS = ("company", "posting_title", "label", "legal_entity")
NONE_FOUND = "none found"
UNRESOLVED = "unresolved"
CHECK_FAILED = "check_failed"
INVALID_MODEL_RESPONSE = "invalid_model_response"
_NOT_WORD = re.compile(r"[\W_]+")


class ScoreRefused(Exception):
    """Scoring refused; nothing was written."""


def normalize_entity(name):
    """Case and punctuation ignored (PLAN.md 10.2)."""
    return _NOT_WORD.sub(" ", name.casefold()).strip()


def _read_verified(path, expected, what):
    try:
        data = pathlib.Path(path).read_bytes()
    except OSError as error:
        raise ScoreRefused(f"{what} unreadable: {error}") from None
    if hashlib.sha256(data).hexdigest() != expected:
        raise ScoreRefused(f"{what} SHA-256 does not match the approved value")
    return data


def _read_json(path, what):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ScoreRefused(f"{what} missing or unreadable: {error}") from None


def load_labels(path, sha256):
    """{(company, posting_title): {"label", "legal_entity"}} from a hash-checked label file (PLAN.md 10.5, 11.4)."""
    rows = csv.DictReader(io.StringIO(_read_verified(path, sha256, "label file").decode("utf-8")))
    missing = [c for c in LABEL_COLUMNS if c not in (rows.fieldnames or [])]
    if missing:
        raise ScoreRefused(f"label file lacks columns {missing}")
    labels = {}
    for n, row in enumerate(rows, 2):
        key = (row["company"].strip(), row["posting_title"].strip())
        label = (row["label"] or "").strip().casefold()
        entity = (row["legal_entity"] or "").strip()
        if label not in CLASSES:
            raise ScoreRefused(f"label file line {n}: unknown label {row['label']!r}")
        if not entity:
            raise ScoreRefused(f"label file line {n}: empty legal_entity")
        if entity.casefold() == UNRESOLVED and label != "ambiguous":
            raise ScoreRefused(f"label file line {n}: legal_entity Unresolved needs an ambiguous label (11.4)")
        if key in labels:
            raise ScoreRefused(f"label file line {n}: duplicate company and posting_title {key}")
        labels[key] = {"label": label, "legal_entity": entity}
    return labels


def _inputs(path, expected):
    """[(input_id, company, posting_title)] of the run's inputs file, checked against the run state."""
    data = _read_verified(path, expected, "inputs file")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    return [(f"{n:03d}", row["company"].strip(), row["title"].strip()) for n, row in enumerate(rows, 1)]


def _sealed_run(run_dir):
    """Run state and evidence records of a sealed run; ScoreRefused otherwise (ACTION-SURFACE section 1)."""
    state = _read_json(run_dir / "state" / "run-state.json", "run state")
    if state.get("status") != "stopped":
        raise ScoreRefused(f"run is not sealed: status {state.get('status')!r}")
    _read_json(run_dir / "logs" / "stop.json", "stop record")
    evidence = {}
    for input_id in state.get("processed") or []:
        path = run_dir / "evidence" / f"{input_id}.json"
        try:
            data = path.read_bytes()
        except OSError:
            raise ScoreRefused(f"evidence for processed input {input_id} is missing") from None
        evidence[input_id] = (json.loads(data), hashlib.sha256(data).hexdigest())
    for proposal_path in sorted((run_dir / "review").glob("*.json")):
        proposal = _read_json(proposal_path, "review proposal")
        sealed = evidence.get(proposal.get("input_id"))
        if sealed is None or sealed[1] != proposal.get("evidence_sha256"):
            raise ScoreRefused(f"evidence for {proposal.get('input_id')} does not match its review proposal")
    return state, {i: e for i, (e, _) in evidence.items()}


def _cited_entities(record):
    """EMPLOYER_NAME of each cited filing as recorded in the sealed evidence (PLAN.md 11.1, option b)."""
    sent = {f["CASE_NUMBER"]: f["EMPLOYER_NAME"] for c in record["retrieve"]["candidates"]
            for f in c["certified_filings"]}
    return sorted({sent[case] for case in record["decide"]["case_numbers"] if case in sent})


def _score_input(input_id, record, truth):
    pre, label, entity = record["pre_gate_classification"], truth["label"], truth["legal_entity"]
    cited = _cited_entities(record)
    same_entity = bool(cited) and all(normalize_entity(c) == normalize_entity(entity) for c in cited)
    p2 = occupation_error = on_ambiguous = False
    if pre == "match":
        if entity.casefold() == UNRESOLVED:
            on_ambiguous = True
        elif entity.casefold() == NONE_FOUND or not same_entity:
            p2 = True
        elif label == "no match":
            occupation_error = True
    correct = (label == "match" and same_entity) if pre == "match" else pre == label  # 10.1, 11.3
    return {"input_id": input_id, "pre_gate_classification": pre,
            "model_classification": record["model_classification"], "label": label, "legal_entity": entity,
            "cited_entities": cited, "correct": correct, "p2": p2, "occupation_error": occupation_error,
            "match_on_ambiguous_label": on_ambiguous}


def score_run(run_dir, inputs_path, labels_path, labels_sha256, results_root):
    """Score one sealed run; write results_root/<run_id>/score.json once; return the result."""
    run_dir = pathlib.Path(run_dir)
    target = pathlib.Path(results_root) / run_dir.name / "score.json"
    if target.exists():
        raise ScoreRefused(f"results already exist and are never modified: {target}")
    state, evidence = _sealed_run(run_dir)
    inputs = _inputs(inputs_path, state.get("inputs_sha256"))
    labels = load_labels(labels_path, labels_sha256)
    pairs = [(company, title) for _, company, title in inputs]
    if len(set(pairs)) != len(pairs) or set(pairs) != set(labels):
        raise ScoreRefused("label pairs must exactly match the run's inputs (PLAN.md 11.5)")
    rows, table = [], {pre: {label: 0 for label in CLASSES} for pre in CLASSES}
    referrals = {"model_ambiguous": 0, CHECK_FAILED: 0, INVALID_MODEL_RESPONSE: 0}
    for input_id, company, title in inputs:
        if input_id not in evidence:
            continue
        record = evidence[input_id]
        row = _score_input(input_id, record, labels[(company, title)])
        rows.append(row)
        table[row["pre_gate_classification"]][row["label"]] += 1
        reason = record.get("pre_gate_reason")
        if reason in (CHECK_FAILED, INVALID_MODEL_RESPONSE):
            referrals[reason] += 1
        elif record["referred"] and record["model_classification"] == "ambiguous":
            referrals["model_ambiguous"] += 1
    result = {"run_id": run_dir.name, "inputs_scored": len(rows),
              "p1_correct": sum(r["correct"] for r in rows),
              "p2_incorrect_matches": sum(r["p2"] for r in rows),
              "occupation_errors": sum(r["occupation_error"] for r in rows),
              "match_on_ambiguous_label": sum(r["match_on_ambiguous_label"] for r in rows),
              "p3_model_ambiguous": sum(r["model_classification"] == "ambiguous" for r in rows),
              "referrals": referrals, "comparison": {"rows": table, "total": len(rows)},
              "not_processed": [i for i, _, _ in inputs if i not in evidence], "per_input": rows,
              "stop_reason": state.get("stop_reason"), "inputs_sha256": state.get("inputs_sha256"),
              "dataset_sha256": state.get("dataset_sha256"), "labels_sha256": labels_sha256,
              "scored_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "x", encoding="utf-8") as f:
        f.write(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m evaluation.score", description=__doc__.splitlines()[0])
    for name in ("--run-dir", "--inputs", "--labels", "--labels-sha256", "--results-root"):
        parser.add_argument(name, required=True)
    args = parser.parse_args(argv)
    try:
        result = score_run(args.run_dir, args.inputs, args.labels, args.labels_sha256, args.results_root)
    except ScoreRefused as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1
    summary = {k: result[k] for k in ("run_id", "inputs_scored", "p1_correct", "p2_incorrect_matches",
                                      "occupation_errors", "match_on_ambiguous_label", "p3_model_ambiguous",
                                      "referrals", "comparison", "not_processed")}
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
