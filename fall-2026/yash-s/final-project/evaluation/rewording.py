"""The authorization rewording tests (EVALUATION-DESIGN.md section 5).

NEW, written by Claude Code on 2026-12-18. Claude Code wrote the development variants in rewording-dev.csv (author
`claude`) and left every expected outcome blank: the expected outcomes are Yash's. Claude Code writes no held-out
variant and does not open the sealed held-out file.

    python3 -B evaluation/rewording.py check                       the files that may be read: rewording-dev.csv, the
                                                                    seal, and the unsealed held-out file if committed
    python3 -B evaluation/rewording.py seal                         Yash: seal his held-out variants (prints the count
                                                                    and the SHA-256 only, never a sentence)
    python3 -B evaluation/rewording.py run --split dev [--print-only]
    python3 -B evaluation/rewording.py run --split heldout          once, after the pattern change is committed and the
                                                                    held-out file is unsealed

The SYNTHETIC base posting (BASE_LINES) has no authorization wording, and the agent proposes it (run checks this
first). Each variant inserts its one sentence as its own paragraph, before the last line. The outcome is computed
twice with the agent's own proposal.classify():
  before  JS5's two authorization patterns (JS5_AUTH_EXPLICIT, JS5_AUTH_UNCERTAIN, copied from JS5 proposal.py at
          af2c3230; a test checks them against the JS5 side of reuse/diffs/proposal.py.diff). Everything else is the
          current agent, so "before" isolates the patterns.
  after   the patterns in proposal.py now.
The agent's outcome is written in the design's words: propose -> none, skip -> skip, escalate -> escalate.

The variant files (columns VARIANT_COLUMNS; exactly 10 rows each; meaning groups MEANING_GROUPS only, because a new
group is an amendment, section 5):
  evaluation/rewording-dev.csv                   development variants, open. Authors `claude` or `yash`
  ~/info7375-final-sealed/rewording-heldout.csv  held-out variants, author `yash` only. SEALED: only
                                                 evaluation/rewording-heldout.sha256 is committed until the pattern
                                                 change is committed (section 5)
  evaluation/rewording-heldout.csv               the same file, committed at unsealing; it must equal the seal
`run` refuses, and computes no outcome, unless every check for the split passes first:
  dev      every row is valid and has Yash's expected outcome, and rewording-dev.csv is committed with no
           uncommitted change (so the expected outcomes are fixed before any outcome is seen)
  heldout  evaluation/rewording-heldout.csv equals its seal and is valid (author yash only); it and proposal.py are
           committed with no uncommitted change; evaluation/results/rewording-heldout.json does not exist yet (the
           held-out results are reported once)
Results: evaluation/results/rewording-heldout.json (create-only, once) or rewording-dev-<UTC time>.json.
"""
import argparse
import csv
import datetime
import hashlib
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent                 # evaluation/
PROJECT = HERE.parent                                  # final-project/
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(HERE))

import evaluate as EVAL        # noqa: E402
import proposal as PROP        # noqa: E402

SEALED_DIR = Path("~/info7375-final-sealed").expanduser()
SEALED_NAME = "rewording-heldout.csv"
VARIANT_COLUMNS = ["variant_id", "sentence", "meaning_group", "author", "split", "expected"]
MEANING_GROUPS = ("no_sponsorship", "citizenship_required", "clearance_required", "clearance_eligibility",
                  "export_control", "sponsorship_available")
EXPECTED = ("skip", "escalate", "none")
AUTHORS = {"dev": ("claude", "yash"), "heldout": ("yash",)}
VARIANTS_PER_SPLIT = 10
OUTCOME_WORD = {"propose": "none", "skip": "skip", "escalate": "escalate"}
VARIANT_ID = re.compile(r"^[A-Za-z0-9_-]{1,20}$")
MAX_SENTENCE = 400

# JS5's patterns, unchanged (JS5 js5-gate-register-run/proposal.py, commit af2c3230, sha256 ac5b82785fb0...).
JS5_AUTH_EXPLICIT = re.compile(
    r"U\.?S\.? citizenship (?:is )?required|must be (?:a )?U\.?S\.? citizens?|U\.?S\.? citizens? only"
    r"|requires? (?:U\.?S\.? )?citizenship|(?:active|current) (?:TS(?:/SCI)?|top secret|secret) (?:security )?clearance"
    r"|security clearance (?:is )?required|must (?:hold|have|possess|obtain|be able to obtain) (?:an? )?(?:active )?"
    r"(?:U\.?S\.? )?(?:government )?security clearance", re.I)
JS5_AUTH_UNCERTAIN = re.compile(
    r"\bU\.?S\.? persons?\b|\bITAR\b|deemed exports?|without (?:the need for )?(?:current or future |future )?(?:visa )?sponsorship"
    r"|(?:will|can|do|does)\s?not (?:provide |offer )?(?:visa )?sponsor|unable to (?:provide |offer )?(?:visa )?sponsor"
    r"|\bno (?:visa )?sponsorship\b|not eligible for (?:visa )?sponsorship|permanent residen(?:t|cy) (?:status )?required"
    r"|\bgreen card\b", re.I)

BASE_ID = 990001
BASE_TITLE = "Machine Learning Engineer"
BASE_LOCATION = "San Francisco, CA"
BASE_LINES = [
    "SYNTHETIC base posting for the authorization rewording tests (EVALUATION-DESIGN.md section 5). Constructed "
    "test data, not a real job.",
    "Machine Learning Engineer",
    "You will build, train and evaluate machine learning models and the data pipelines behind them.",
    "You will work in Python and SQL with a small team of engineers and researchers.",
    "Requirements: a degree in computer science or a related field, and 0-2 years of professional experience in "
    "machine learning or data engineering.",
    "Experience with PyTorch, pandas and cloud data warehouses is a plus.",
    "Location: {location}.",
]


class RewordingError(Exception):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)


# ------------------------------------------------------------------ the posting
def base_job(sentence=None, location=BASE_LOCATION):
    """The SYNTHETIC base posting in the Greenhouse form, with `sentence` as its own paragraph before the last line."""
    lines = [line.format(location=location) for line in BASE_LINES]
    if sentence is not None:
        lines.insert(len(lines) - 1, sentence)
    content = html.escape("".join(f"<p>{html.escape(x)}</p>" for x in lines))
    return {"id": BASE_ID, "title": BASE_TITLE, "location": {"name": location},
            "absolute_url": f"https://synthetic.invalid/rewording/{BASE_ID}", "content": content,
            "updated_at": "2026-12-18T12:00:00Z", "data_label": "SYNTHETIC"}


def outcome(job, rules, auth):
    """The agent's classify() for one SYNTHETIC posting, with the given (explicit, uncertain) patterns."""
    doc = {"jobs": [job]}
    digest = sha256(json.dumps(job, sort_keys=True).encode("utf-8"))
    return PROP.classify(job, "anthropic", 0, doc, "SYNTHETIC:rewording", digest, "rewording", rules, {}, auth=auth)


def patterns():
    return {"before": (JS5_AUTH_EXPLICIT, JS5_AUTH_UNCERTAIN), "after": (PROP.AUTH_EXPLICIT, PROP.AUTH_UNCERTAIN)}


# ------------------------------------------------------------------ the variant files
def read_variants(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def variant_problems(path, split, require_expected=True, other_sentences=()):
    """Every problem with a variant file. Messages name lines and columns, never a sentence's text."""
    columns, rows = read_variants(path)
    if columns != VARIANT_COLUMNS:
        return [f"the columns are {columns}, not {VARIANT_COLUMNS}"]
    problems, seen = [], set()
    others = {" ".join(s.split()).lower() for s in other_sentences}
    if len(rows) != VARIANTS_PER_SPLIT:
        problems.append(f"{len(rows)} variants, not {VARIANTS_PER_SPLIT} (section 5)")
    for n, r in enumerate(rows, 2):
        vid, sentence = r.get("variant_id") or "", r.get("sentence") or ""
        if not VARIANT_ID.match(vid):
            problems.append(f"line {n}: the variant_id is empty or not letters, digits, '-' and '_'")
        if vid in seen:
            problems.append(f"line {n}: the variant_id appears twice")
        seen.add(vid)
        if not sentence.strip() or "\n" in sentence or "\r" in sentence or len(sentence) > MAX_SENTENCE:
            problems.append(f"line {n}: the sentence must be one non-empty line of at most {MAX_SENTENCE} characters")
        elif " ".join(sentence.split()).lower() in others:
            problems.append(f"line {n}: the sentence is the same as a development variant's")
        if r.get("meaning_group") not in MEANING_GROUPS:
            problems.append(f"line {n}: the meaning_group is not one of section 5's groups (a new group is an amendment)")
        if r.get("author") not in AUTHORS[split]:
            problems.append(f"line {n}: the author must be {' or '.join(AUTHORS[split])} for the {split} split")
        if r.get("split") != split:
            problems.append(f"line {n}: the split is not {split}")
        exp = (r.get("expected") or "").strip()
        if exp and exp not in EXPECTED:
            problems.append(f"line {n}: expected must be skip, escalate or none")
        elif not exp and require_expected:
            problems.append(f"line {n}: expected is blank (Yash writes the expected outcome)")
    return problems


def groups_missing(path):
    _, rows = read_variants(path)
    return [g for g in MEANING_GROUPS if g not in {r.get("meaning_group") for r in rows}]


def dev_sentences(evaluation_dir):
    f = Path(evaluation_dir) / "rewording-dev.csv"
    return [r.get("sentence") or "" for r in read_variants(f)[1]] if f.exists() else []


# ------------------------------------------------------------------ the seal (run by Yash)
def seal_heldout(evaluation_dir=HERE, sealed_dir=SEALED_DIR):
    """Validates Yash's held-out variants in the sealed folder and writes rewording-heldout.sha256 (create-only)."""
    src = Path(sealed_dir) / SEALED_NAME
    out = Path(evaluation_dir) / "rewording-heldout.sha256"
    if out.exists():
        raise RewordingError("already sealed: evaluation/rewording-heldout.sha256 exists")
    if not src.exists():
        raise RewordingError(f"there is no {SEALED_NAME} in the sealed folder")
    problems = variant_problems(src, "heldout", other_sentences=dev_sentences(evaluation_dir))
    if problems:
        raise RewordingError("not sealed: " + "; ".join(problems))
    digest = sha256(src.read_bytes())
    with open(out, "x", encoding="utf-8") as f:
        f.write(f"{digest}  {SEALED_NAME}\n")
    return digest, len(read_variants(src)[1])


def seal_status(evaluation_dir=HERE):
    """Reads only evaluation/: 'not sealed yet', 'sealed, not unsealed yet', 'matches', 'MISMATCH' or 'NO SEAL'."""
    seal = Path(evaluation_dir) / "rewording-heldout.sha256"
    unsealed = Path(evaluation_dir) / SEALED_NAME
    if not seal.exists():
        return "NO SEAL" if unsealed.exists() else "not sealed yet"
    if not unsealed.exists():
        return "sealed, not unsealed yet"
    sealed_hash, sealed_name = seal.read_text(encoding="utf-8").split()
    return "matches" if sealed_name == SEALED_NAME and sha256(unsealed.read_bytes()) == sealed_hash else "MISMATCH"


# ------------------------------------------------------------------ the run
def preflight(split, root=PROJECT, committed=EVAL.git_committed):
    """Every check for the split, before any outcome is computed. Returns (rows, inputs); raises RewordingError."""
    ev = Path(root) / "evaluation"
    if split == "dev":
        f = ev / "rewording-dev.csv"
        if not f.exists():
            raise RewordingError("evaluation/rewording-dev.csv does not exist")
        needs = [f]
    elif split == "heldout":
        if (ev / "results" / "rewording-heldout.json").exists():
            raise RewordingError("the held-out rewording results already exist; they are reported once")
        status = seal_status(ev)
        if status != "matches":
            raise RewordingError(f"evaluation/{SEALED_NAME}: {status}. The held-out variants must be unsealed, and "
                                 "match the seal, before any outcome is computed for them (section 5)")
        f = ev / SEALED_NAME
        needs = [f, Path(root) / "proposal.py"]
    else:
        raise RewordingError(f"unknown split {split!r}")
    problems = variant_problems(f, split)
    if problems:
        raise RewordingError(f"evaluation/{f.name}: " + "; ".join(problems))
    for path in needs:
        ok, why = committed(path)
        if not ok:
            raise RewordingError(f"{path.name}: {why}. The rewording run uses only committed files")
    return read_variants(f)[1], {"variants": {"file": f"evaluation/{f.name}", "sha256": sha256(f.read_bytes())}}


def agreement(rows, when):
    n = len(rows)
    return EVAL.count_text(sum(1 for r in rows if r[f"{when}_agrees"]), n)


def run(split, root=PROJECT, committed=EVAL.git_committed, now=None):
    variants, inputs = preflight(split, root, committed)              # every check comes first
    rules = PROP.load_rules(root)
    pats = patterns()
    for when, auth in pats.items():
        o = outcome(base_job(), rules, auth)
        if o["outcome"] != "propose":
            raise RewordingError(f"the base posting is not proposed with the {when} patterns ({o['outcome']}: "
                                 f"{o.get('reason')}); a variant's effect could not be seen")
    rows = []
    for v in variants:
        row = {"variant_id": v["variant_id"], "meaning_group": v["meaning_group"], "author": v["author"],
               "expected": v["expected"].strip()}
        if split == "dev":
            row["sentence"] = v["sentence"]
        for when, auth in pats.items():
            o = outcome(base_job(v["sentence"]), rules, auth)
            row[when] = OUTCOME_WORD[o["outcome"]]
            row[f"{when}_reason"] = o.get("reason") or ""
            row[f"{when}_agrees"] = row[when] == row["expected"]
        rows.append(row)
    groups = {g: {"variants": len([r for r in rows if r["meaning_group"] == g]),
                  "before": agreement([r for r in rows if r["meaning_group"] == g], "before"),
                  "after": agreement([r for r in rows if r["meaning_group"] == g], "after")}
              for g in MEANING_GROUPS}
    pat_sha = {"before": sha256((JS5_AUTH_EXPLICIT.pattern + "\n" + JS5_AUTH_UNCERTAIN.pattern).encode("utf-8")),
               "after": sha256((PROP.AUTH_EXPLICIT.pattern + "\n" + PROP.AUTH_UNCERTAIN.pattern).encode("utf-8"))}
    return {"record": "rewording_results", "split": split, "data_label": "SYNTHETIC",
            "computed_at": (now or utc_now()).isoformat(timespec="seconds"), "inputs": inputs,
            "proposal_py_sha256": sha256((Path(root) / "proposal.py").read_bytes()), "patterns_sha256": pat_sha,
            "meaning": "before = JS5's patterns, after = the patterns in proposal.py now; the rest of the agent is the "
                       "same in both. Outcomes: propose -> none, skip -> skip, escalate -> escalate.",
            "summary": {"variants": len(rows), "before": agreement(rows, "before"), "after": agreement(rows, "after"),
                        "changed": [r["variant_id"] for r in rows if r["before"] != r["after"]],
                        "disagree_after": [r["variant_id"] for r in rows if not r["after_agrees"]]},
            "by_group": groups, "variants": rows}


def write_results(doc, root=PROJECT):
    folder = Path(root) / "evaluation" / "results"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = doc["computed_at"].replace("-", "").replace(":", "").replace("+0000", "Z")
    name = "rewording-heldout.json" if doc["split"] == "heldout" else f"rewording-dev-{stamp}.json"
    data = (json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    with open(folder / name, "xb") as f:                # create-only: a result is never overwritten
        f.write(data)
    return f"evaluation/results/{name}", sha256(data)


def report(doc):
    s = doc["summary"]
    lines = [f"rewording, {doc['split']} split, {s['variants']} SYNTHETIC variants. {doc['meaning']}",
             f"agreements with the expected outcome: before {s['before']}; after {s['after']}",
             f"changed by the new patterns: {s['changed'] or 'none'}; still disagreeing after: "
             f"{s['disagree_after'] or 'none'}"]
    for g, c in doc["by_group"].items():
        lines.append(f"  {g:22} {c['variants']:2} variants  before {c['before']:>8}  after {c['after']:>8}")
    for r in doc["variants"]:
        lines.append(f"  {r['variant_id']:8} {r['meaning_group']:22} expected {r['expected']:9} before {r['before']:9} "
                     f"after {r['after']}")
    return "\n".join(lines)


def check_report(evaluation_dir=HERE):
    """What `check` prints. It never reads the sealed folder."""
    ev = Path(evaluation_dir)
    lines, ok = [], True
    dev = ev / "rewording-dev.csv"
    if dev.exists():
        problems = variant_problems(dev, "dev", require_expected=False)
        rows = read_variants(dev)[1] if not problems or not problems[0].startswith("the columns") else []
        filled = sum(1 for r in rows if (r.get("expected") or "").strip())
        lines.append(f"evaluation/rewording-dev.csv: {len(rows)} variants; expected outcomes written: {filled} of "
                     f"{len(rows)}; meaning groups not covered: {groups_missing(dev) or 'none'}")
        lines += [f"  PROBLEM {p}" for p in problems]
        ok = ok and not problems
    else:
        lines.append("evaluation/rewording-dev.csv: does not exist")
        ok = False
    status = seal_status(ev)
    lines.append(f"held-out variants: {status}")
    if status == "matches":
        problems = variant_problems(ev / SEALED_NAME, "heldout")
        lines += [f"  PROBLEM {p}" for p in problems]
        ok = ok and not problems
    ok = ok and status in ("not sealed yet", "sealed, not unsealed yet", "matches")
    return "\n".join(lines), ok


def main(argv=None):
    ap = argparse.ArgumentParser(description="The authorization rewording tests (EVALUATION-DESIGN.md section 5).")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="check the variant files that may be read (never the sealed folder)")
    sub.add_parser("seal", help="Yash: seal the held-out variants in ~/info7375-final-sealed/")
    r = sub.add_parser("run", help="compute before/after outcomes for one split")
    r.add_argument("--split", choices=["dev", "heldout"], required=True)
    r.add_argument("--print-only", action="store_true", help="dev only: print, write nothing")
    a = ap.parse_args(argv)
    try:
        if a.command == "check":
            text, ok = check_report()
            print(text)
            return 0 if ok else 1
        if a.command == "seal":
            digest, n = seal_heldout()
            print(f"sealed: {digest}  {SEALED_NAME} ({n} variants) -> evaluation/rewording-heldout.sha256 "
                  "(commit only this file)")
            return 0
        if a.print_only and a.split == "heldout":
            print("REFUSED: the held-out results are written once, not printed and recomputed", file=sys.stderr)
            return 2
        doc = run(a.split)
    except (RewordingError, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(report(doc))
    if not a.print_only:
        rel, digest = write_results(doc)
        print(f"\nwrote {rel} ({digest[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
