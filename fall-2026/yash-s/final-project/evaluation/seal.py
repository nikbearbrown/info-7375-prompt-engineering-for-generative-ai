"""Sealing and unsealing checks (EVALUATION-DESIGN.md section 3.3). Run by Yash.

NEW, written by Claude Code on 2026-12-17.

    python3 -B evaluation/seal.py labels     step 3: seal my held-out labels. Checks that every held-out case has a
                                             valid label, then writes evaluation/heldout/labels.sha256 (create-only).
                                             Prints the SHA-256 and the count only, never a label.
    python3 -B evaluation/seal.py check      step 5, unsealing: every unsealed file committed in evaluation/
                                             (heldout/key_map.json, heldout/labels.csv, dev/key_map.json) must equal
                                             its sealed SHA-256. Exits 1 on any mismatch or missing seal.

The label file and the key maps stay in ~/info7375-final-sealed/ until unsealing. Unsealing (step 5) means copying
them into evaluation/heldout/ and evaluation/dev/ under the names below and committing them, after the tuning commits.
"""
import csv
import datetime
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEALED_DIR = Path("~/info7375-final-sealed").expanduser()
LABELS = ("keep", "drop", "needs_advice")
FACTORS = ("", "role", "location", "experience", "authorization", "other")
COLUMNS = ["case_id", "label", "reason", "main_factor", "labeled_on"]
UNSEALED = [  # (file committed at unsealing, its seal file, the name inside the seal file)
    ("heldout/key_map.json", "heldout/key_map.sha256", "heldout-key_map.json"),
    ("heldout/labels.csv", "heldout/labels.sha256", "heldout-labels.csv"),
    ("dev/key_map.json", "dev/key_map.sha256", "dev-key_map.json"),
]


class SealError(Exception):
    pass


def label_problems(labels_file, cases_file):
    """Every problem with a label file, compared with its blind case file. [] means complete and valid."""
    case_ids = {c["case_id"] for c in json.loads(Path(cases_file).read_text(encoding="utf-8"))["cases"]}
    with open(labels_file, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            return [f"the columns are {reader.fieldnames}, not {COLUMNS}"]
        rows = list(reader)
    problems, seen = [], set()
    for n, r in enumerate(rows, 2):
        cid = r["case_id"]
        if cid in seen:
            problems.append(f"line {n}: case {cid} appears twice")
        seen.add(cid)
        if cid not in case_ids:
            problems.append(f"line {n}: {cid!r} is not a case of this set")
        if r["label"] not in LABELS:
            problems.append(f"line {n}: the label is not keep, drop or needs_advice")
        if not (r["reason"] or "").strip():
            problems.append(f"line {n}: the reason is empty")
        if r["main_factor"] not in FACTORS:
            problems.append(f"line {n}: unknown main_factor")
        try:
            datetime.date.fromisoformat(r["labeled_on"])
        except (TypeError, ValueError):
            problems.append(f"line {n}: labeled_on is not YYYY-MM-DD")
    missing = case_ids - seen
    if missing:
        problems.append(f"{len(missing)} of {len(case_ids)} cases have no label")
    return problems


def seal_labels(evaluation_dir=HERE, sealed_dir=SEALED_DIR):
    labels = Path(sealed_dir) / "heldout-labels.csv"
    out = Path(evaluation_dir) / "heldout" / "labels.sha256"
    if out.exists():
        raise SealError("already sealed: evaluation/heldout/labels.sha256 exists")
    if not labels.exists():
        raise SealError("there is no heldout-labels.csv in the sealed folder")
    problems = label_problems(labels, Path(evaluation_dir) / "heldout" / "blind_cases.json")
    if problems:
        raise SealError("not sealed: " + "; ".join(problems))
    digest = hashlib.sha256(labels.read_bytes()).hexdigest()
    with open(out, "x", encoding="utf-8") as f:
        f.write(f"{digest}  heldout-labels.csv\n")
    return digest


def check_unsealed(evaluation_dir=HERE):
    """[(file, status)] for every unsealed file. status: 'matches', 'MISMATCH', 'not unsealed yet' or 'NO SEAL'."""
    out = []
    for rel, seal_rel, name in UNSEALED:
        f, seal = Path(evaluation_dir) / rel, Path(evaluation_dir) / seal_rel
        if not f.exists():
            out.append((rel, "not unsealed yet"))
            continue
        if not seal.exists():
            out.append((rel, "NO SEAL"))
            continue
        sealed_hash, sealed_name = seal.read_text(encoding="utf-8").split()
        ok = sealed_name == name and hashlib.sha256(f.read_bytes()).hexdigest() == sealed_hash
        out.append((rel, "matches" if ok else "MISMATCH"))
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["labels"]:
        try:
            digest = seal_labels()
        except (OSError, ValueError, KeyError, SealError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 1
        print(f"sealed: {digest}  heldout-labels.csv -> evaluation/heldout/labels.sha256 (commit only this file)")
        return 0
    if argv == ["check"]:
        results = check_unsealed()
        for rel, status in results:
            print(f"{status:17} evaluation/{rel}")
        return 0 if all(s in ("matches", "not unsealed yet") for _, s in results) else 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
