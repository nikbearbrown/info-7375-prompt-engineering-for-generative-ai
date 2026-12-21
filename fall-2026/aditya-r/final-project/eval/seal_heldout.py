#!/usr/bin/env python3
"""Validate, seal or verify the held-out file without printing any of its sentences.

Usage (run by Aditya, from final-project/):
    python3 -B eval/seal_heldout.py validate ~/DayThread-sealed/heldout-v1.jsonl
    python3 -B eval/seal_heldout.py seal     ~/DayThread-sealed/heldout-v1.jsonl
    python3 -B eval/seal_heldout.py verify   ~/DayThread-sealed/heldout-v1.jsonl

validate: checks the schema and the frozen held-out protocol (eval/heldout/SCHEMA.md):
          40 rows, distribution, label/case-type consistency, unique ids and
          normalized texts, 20 paired families, allowed written_by values,
          excluded phrases. Changes nothing. Prints only counts, field names,
          line numbers and list item numbers, never text.
seal:     runs the same checks, refuses a file inside this repository, makes the
          file read-only, and appends one entry to eval/heldout/SEAL.md: date,
          file name, byte count, SHA-256 and row counts by label / concern_type /
          case_type / written_by.
verify:   recomputes the SHA-256 and compares it with the last SEAL.md entry.
          Prints MATCH or MISMATCH only. Safe for Claude to run.

The development assistant never runs validate or seal on the real file.

Standard library only. Scaffolding drafted by Claude (Opus 5.5), 2026-12-16;
protocol checks added 2026-12-17 for Aditya's isolated-generation decision.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import unicodedata
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SEAL = HERE / "heldout" / "SEAL.md"
REQUIRED = ("id", "text", "speaker", "label", "concern_type", "case_type", "family", "written_by")
CONCERN_TYPES = {"fall", "medication", "confusion", "not_eating", "none"}
SLUG = re.compile(r"^[a-z][a-z0-9_]{0,40}$")
SPEAKER = re.compile(r"^(client|other:[a-z][a-z_]{0,30})$")

# Frozen held-out protocol (eval/heldout/SCHEMA.md; Aditya's H1 and D2, 2026-12-16/17).
EXPECTED_ROWS = 40
EXPECTED_IDS = {f"HO-{n:03d}" for n in range(1, EXPECTED_ROWS + 1)}
POSITIVE_CASES = {"true_concern": 3, "unfamiliar_wording": 2}          # per concern type
NEGATIVE_CASES = {"negation": 5, "other_person": 5, "near_match": 5, "hard_negative": 5}
CONCERNS = ("fall", "medication", "confusion", "not_eating")
ALLOWED_WRITTEN_BY = (
    "isolated-claude-session",                                 # generated, wording unchanged
    "isolated-claude-session; text edited by Aditya Raj",      # generated, wording edited by Aditya
    "Aditya Raj",                                              # written by hand by Aditya
)
FAMILY = re.compile(r"^ho_[a-z0-9_]{1,40}$")
# Numbered as in SCHEMA.md "Excluded phrases"; matched on whole words of the normalized text.
EXCLUDED = (
    (1, r"took a spill"), (2, r"legs? gave out"), (3, r"didn't fall|did not fall"),
    (4, r"neighbou?r fell"), (5, r"fell asleep"), (6, r"fell behind"),
    (7, r"might have slipped"), (8, r"kitchens?"), (9, r"kettles?"),
    (10, r"tumbl[a-z]*"), (11, r"porridge"), (12, r"peg|hollis"),
)
EXCLUDED_RE = [(k, re.compile(r"(?<![a-z0-9'])(?:" + p + r")(?![a-z0-9'])")) for k, p in EXCLUDED]
NEAR_DUPLICATE = 0.80


def normalize(text: str) -> str:
    """NFKC, straight quotes, casefold, collapse whitespace, strip trailing .!? (gates.md 5.4)."""
    t = unicodedata.normalize("NFKC", text)
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"')):
        t = t.replace(a, b)
    t = " ".join(t.casefold().split())
    return t.rstrip(".!?").rstrip()


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9']+", normalize(text)))


def check_protocol(path: Path) -> tuple[list[str], list[str], Counter]:
    """Protocol checks on a schema-valid file. Returns (problems, warnings, written_by counts)."""
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                rows.append((n, json.loads(line)))
    problems, warnings, authors = [], [], Counter()
    if len(rows) != EXPECTED_ROWS:
        problems.append(f"file: {len(rows)} rows; the protocol requires {EXPECTED_ROWS}")
    ids = {r["id"] for _, r in rows}
    if ids != EXPECTED_IDS:
        problems.append(f"file: ids must be exactly HO-001 ... HO-{EXPECTED_ROWS:03d} "
                        f"({len(EXPECTED_IDS - ids)} missing, {len(ids - EXPECTED_IDS)} unexpected)")
    positives, negatives, seen_norm = Counter(), Counter(), {}
    families: dict[str, list[tuple[int, dict]]] = {}
    for n, r in rows:
        if r["speaker"] != "client":
            problems.append(f"line {n}: speaker must be 'client' in the held-out set")
        if r["written_by"] in ALLOWED_WRITTEN_BY:
            authors[r["written_by"]] += 1
        else:
            problems.append(f"line {n}: written_by is not one of the {len(ALLOWED_WRITTEN_BY)} allowed values")
        if r["label"] == 1:
            if r["concern_type"] == "none" or r["case_type"] not in POSITIVE_CASES:
                problems.append(f"line {n}: label 1 needs a concern_type other than none and "
                                f"case_type true_concern or unfamiliar_wording")
            else:
                positives[(r["concern_type"], r["case_type"])] += 1
        else:
            if r["concern_type"] != "none" or r["case_type"] not in NEGATIVE_CASES:
                problems.append(f"line {n}: label 0 needs concern_type none and case_type "
                                f"negation, other_person, near_match or hard_negative")
            else:
                negatives[r["case_type"]] += 1
        norm = normalize(r["text"])
        if norm in seen_norm:
            problems.append(f"line {n}: normalized text duplicates line {seen_norm[norm]}")
        seen_norm.setdefault(norm, n)
        for k, rx in EXCLUDED_RE:
            if rx.search(norm):
                problems.append(f"line {n}: contains excluded phrase item {k} (SCHEMA.md)")
        if "\n" in r["text"] or "\r" in r["text"]:
            problems.append(f"line {n}: text must be a single line")
        if not FAMILY.match(r["family"]):
            problems.append(f"line {n}: family must be a slug starting with 'ho_'")
        families.setdefault(r["family"], []).append((n, r))
    for c in CONCERNS:
        for case, want in POSITIVE_CASES.items():
            got = positives[(c, case)]
            if got != want:
                problems.append(f"distribution: {c}/{case} has {got} positives; requires {want}")
    for case, want in NEGATIVE_CASES.items():
        if negatives[case] != want:
            problems.append(f"distribution: {case} has {negatives[case]} negatives; requires {want}")
    if len(families) != EXPECTED_ROWS // 2:
        problems.append(f"families: {len(families)} distinct; requires {EXPECTED_ROWS // 2}")
    topic_cases: dict[str, set[str]] = {c: set() for c in CONCERNS}
    for fam, members in families.items():
        labels = sorted(r["label"] for _, r in members)
        if labels != [0, 1]:
            lines = ",".join(str(n) for n, _ in members)
            problems.append(f"family on lines {lines}: needs exactly one positive and one negative")
            continue
        pos = next(r for _, r in members if r["label"] == 1)
        neg = next(r for _, r in members if r["label"] == 0)
        if pos["concern_type"] in topic_cases:
            topic_cases[pos["concern_type"]].add(neg["case_type"])
    for c, cases in topic_cases.items():
        missing = set(NEGATIVE_CASES) - cases
        if missing:
            problems.append(f"families: the five {c} families' negatives lack case type(s) {sorted(missing)}")
    toks = [(n, words(r["text"])) for n, r in rows]
    for i in range(len(toks)):
        for j in range(i + 1, len(toks)):
            a, b = toks[i][1], toks[j][1]
            if a and b:
                score = len(a & b) / len(a | b)
                if score >= NEAR_DUPLICATE:
                    warnings.append(f"lines {toks[i][0]} and {toks[j][0]}: word-set Jaccard {score:.2f} (inspect)")
    return problems, warnings, authors


def run_checks(path: Path) -> tuple[list[str], list[str], Counter, Counter, Counter, Counter, int]:
    problems, labels, concerns, cases, rows = check_schema(path)
    warnings, authors = [], Counter()
    if not problems:
        problems, warnings, authors = check_protocol(path)
    return problems, warnings, labels, concerns, cases, authors, rows


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def inside_repo(path: Path) -> bool:
    repo = PROJECT
    while repo != repo.parent and not (repo / ".git").exists():
        repo = repo.parent
    try:
        path.relative_to(repo if (repo / ".git").exists() else PROJECT)
        return True
    except ValueError:
        return False


def check_schema(path: Path) -> tuple[list[str], Counter, Counter, Counter, int]:
    problems, labels, concerns, cases = [], Counter(), Counter(), Counter()
    seen, rows = set(), 0
    with path.open("r", encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            rows += 1
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                problems.append(f"line {n}: not valid JSON")
                continue
            if not isinstance(row, dict):
                problems.append(f"line {n}: not a JSON object")
                continue
            for key in REQUIRED:
                if key not in row:
                    problems.append(f"line {n}: missing field '{key}'")
            extra = set(row) - set(REQUIRED)
            if extra:
                problems.append(f"line {n}: unexpected field(s) {sorted(extra)}")
            if row.get("id") in seen:
                problems.append(f"line {n}: duplicate id")
            seen.add(row.get("id"))
            if not isinstance(row.get("text"), str) or not row.get("text", "").strip():
                problems.append(f"line {n}: 'text' must be a non-empty string")
            if not isinstance(row.get("speaker"), str) or not SPEAKER.match(row.get("speaker", "")):
                problems.append(f"line {n}: 'speaker' must be 'client' or 'other:<role>'")
            if row.get("label") not in (0, 1) or isinstance(row.get("label"), bool):
                problems.append(f"line {n}: 'label' must be the integer 0 or 1")
            if row.get("concern_type") not in CONCERN_TYPES:
                problems.append(f"line {n}: 'concern_type' must be one of {sorted(CONCERN_TYPES)}")
            for key in ("case_type", "family"):
                if not isinstance(row.get(key), str) or not SLUG.match(row.get(key, "")):
                    problems.append(f"line {n}: '{key}' must be a lowercase slug (a-z, 0-9, _)")
            if not isinstance(row.get("written_by"), str) or not row.get("written_by", "").strip():
                problems.append(f"line {n}: 'written_by' must be a non-empty string")
            labels[str(row.get("label"))] += 1
            concerns[str(row.get("concern_type"))] += 1
            cases[str(row.get("case_type"))] += 1
    return problems, labels, concerns, cases, rows


def last_sealed_hash() -> str | None:
    if not SEAL.exists():
        return None
    found = re.findall(r"^SHA-256: ([0-9a-f]{64})$", SEAL.read_text(encoding="utf-8"), re.M)
    return found[-1] if found else None


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in ("validate", "seal", "verify"):
        print(__doc__.split("\n\n")[1])
        return 2
    path = Path(argv[2]).expanduser().resolve()
    if not path.is_file():
        print("No such file.")
        return 2
    if inside_repo(path):
        print("Refused: the held-out file must live outside this repository.")
        return 2
    digest = sha256(path)
    if argv[1] == "verify":
        expected = last_sealed_hash()
        if expected is None:
            print("No seal recorded in eval/heldout/SEAL.md.")
            return 2
        print("MATCH" if digest == expected else "MISMATCH")
        return 0 if digest == expected else 1
    problems, warnings, labels, concerns, cases, authors, rows = run_checks(path)
    if argv[1] == "validate" or problems:
        print(f"Rows: {rows}")
        print(f"By label: {dict(sorted(labels.items()))}")
        print(f"By concern_type: {dict(sorted(concerns.items()))}")
        print(f"By case_type: {dict(sorted(cases.items()))}")
        if authors:
            print(f"By written_by: {dict(sorted(authors.items()))}")
        for w in warnings[:50]:
            print("  warning: " + w)
    if problems:
        print(f"Problems ({len(problems)}); {'not valid' if argv[1] == 'validate' else 'nothing sealed'}:")
        for p in problems[:50]:
            print("  " + p)
        return 1
    if argv[1] == "validate":
        print(f"VALID: schema and protocol checks passed ({len(warnings)} similarity warning(s) to inspect). Nothing changed.")
        return 0
    os.chmod(path, stat.S_IRUSR | stat.S_IRGRP)  # read-only (0440)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    entry = (
        f"\n## Seal — {now}\n\n"
        f"Date: {now}\n"
        f"File name: {path.name} (stored outside the repository; not committed until unsealing)\n"
        f"Bytes: {path.stat().st_size}\n"
        f"SHA-256: {digest}\n"
        f"Rows: {rows}\n"
        f"By label: {dict(sorted(labels.items()))}\n"
        f"By concern_type: {dict(sorted(concerns.items()))}\n"
        f"By case_type: {dict(sorted(cases.items()))}\n"
        f"By written_by: {dict(sorted(authors.items()))}\n"
        f"Protocol checks: passed (eval/heldout/SCHEMA.md); similarity warnings: {len(warnings)}\n"
        f"Sealed by: run of eval/seal_heldout.py (the person who ran it is recorded in the commit and FRICTIONAL.md)\n"
    )
    SEAL.parent.mkdir(parents=True, exist_ok=True)
    if not SEAL.exists():
        SEAL.write_text("# Held-out seal manifest\n\nAppend-only. Each entry was written by "
                        "`eval/seal_heldout.py seal`. Contents were not printed.\n", encoding="utf-8")
    with SEAL.open("a", encoding="utf-8") as f:
        f.write(entry)
    print(f"Sealed. Rows: {rows}. SHA-256: {digest}")
    print("Entry appended to eval/heldout/SEAL.md. File set to read-only. Commit SEAL.md now.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
