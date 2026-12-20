"""The evaluation: the agent's outcomes compared with my labels (EVALUATION-DESIGN.md sections 1, 3.3, 3.5 and 6).

ADAPTED by Claude Code on 2026-12-18 from JS5 evaluation_set.py (commit 35e67247, sha256 9664071d40f5...): the way an
outcome is computed for one of JS5's 53 cases (outcome() there; js5_outcome() here). Everything else is new.

    python3 -B evaluation/evaluate.py --set js5       JS5's 53 cases, against my JS5 labels (JS5 evaluation/expected.csv,
                                                      pinned). Development set; a regression check, never held-out
    python3 -B evaluation/evaluate.py --set dev       the 10 new development cases, against evaluation/dev/labels.csv
    python3 -B evaluation/evaluate.py --set heldout   the 30 held-out cases, ONCE, only after unsealing (3.3, step 6)
    --print-only                                      js5 and dev only: print the results and write nothing
    python3 -B evaluation/evaluate.py --reread evaluation/results/heldout.json [--print-only]
                                                      a saved result's counts again, with the corrected denominators
                                                      (below). No agent outcome is computed and no label file is read;
                                                      the saved file is not changed. Writes reread-<set>-<UTC>.json

It refuses, and computes NO agent outcome, unless every check for the set passes first:
  heldout  evaluation/heldout/key_map.json and labels.csv exist and match their sealed SHA-256 (seal.check_unsealed);
           every case has a valid label (seal.label_problems); both files are committed in git with no uncommitted
           change; and no held-out result exists yet (3.3, step 7: the held-out results are reported once)
  dev      evaluation/dev/key_map.json exists and matches dev/key_map.sha256; every case has a valid label; both files
           are committed
  js5      JS5's cases.json and expected.csv match their pinned SHA-256; every case has a label propose/skip/escalate
  all      every raw posting file matches the SHA-256 recorded for it, and holds the posting at its JSON path
The git checks only read (ls-files, diff --quiet). Without git, nothing counts as committed, so dev and heldout refuse.

How an outcome is computed: proposal.classify(), the agent's own function, with the rules in rules/ and NO recorded
advice (the agent's outcome before any human advice). As in JS5, a JS5 case whose posting was no longer listed gets
`skip`: the agent never proposes a posting it did not observe.

What it reports (3.5: keep = propose, drop = skip, needs_advice = escalate; JS5's labels propose, skip and escalate are
read as keep, drop and needs_advice):
  confusion counts   my label x the agent's outcome, all nine cells
  misses             labeled keep, outcome skip (section 1)
  wrong keeps        outcome propose, labeled drop (section 1)
  reasons            outcomes that carry a reason and their evidence (raw file, SHA-256, JSON path)
  by group           the same counts per stratum (S1, S2, S3) or, for JS5's cases, per kind. Every rate is a count
                     ("0 of 16"); a zero count also shows the rule-of-three bound 3/n (section 6), per group only
Denominators (corrected 2026-12-19 after the independent audit, finding F9): misses are counted against the cases
labeled keep, and are "not measurable" when no case is labeled keep; wrong keeps are counted against the proposed
cases. Results saved before that date (heldout.json among them) divide both by all cases, and their pooled summary
shows a rule-of-three bound over strata that should not be pooled. Those files are kept as they are; --reread prints
their counts with these denominators.
  disagreements      every case where the outcome is not my label, with the agent's reason and mine
Results: evaluation/results/heldout.json (create-only, once) or evaluation/results/<set>-<UTC time>.json.
The held-out results carry the enrichment disclosure (3.2): they describe this sample, not the boards.
NOT here: the deliberate failure cases D1-D5 (section 4) and the authorization rewording tests (section 5).
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent                 # evaluation/
PROJECT = HERE.parent                                  # final-project/
SIBLINGS = Path(os.environ.get("FINAL_PROJECT_SIBLINGS") or PROJECT.parent)
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(HERE))

import proposal as PROP      # noqa: E402
import seal as SEAL          # noqa: E402

SETS = ("js5", "dev", "heldout")
LABEL_TO_OUTCOME = {"keep": "propose", "drop": "skip", "needs_advice": "escalate"}
OUTCOMES = ("propose", "skip", "escalate")
JS5_TO_LABEL = {v: k for k, v in LABEL_TO_OUTCOME.items()}
JS5_CASES = ("js5-gate-register-run/evaluation/cases.json",                                       # 35e67247
             "0a6bf8d13caa0ce28becc7388172691648ba076f86ba2f1ce87bae22c99f6c2a")
JS5_LABELS = ("js5-gate-register-run/evaluation/expected.csv",                                    # 1b8a5ecd
              "f1e5d090fbb8a9cba27955f88e882fd8dbe5ede70a30b3b6b600bf69eef8a76b")
JSON_PATH = re.compile(r"^jobs\[(\d+)\]$")
ENRICHED = ("ENRICHED SAMPLE (EVALUATION-DESIGN.md 3.2): the held-out set holds all 8 postings the JS5 agent proposed, "
            "16 of 187 skipped technical postings and 6 of 337 other skipped postings. Its overall rates describe this "
            "sample only, not either board. The per-stratum counts are the main result.")


class Refused(Exception):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)


def git_committed(path):
    """(True, "") if `path` is tracked by git and has no uncommitted change; else (False, why). Reads only."""
    path = Path(path)
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    try:
        tracked = subprocess.run(["git", "-C", str(path.parent), "ls-files", "--error-unmatch", "--", path.name],
                                 capture_output=True, env=env)
        if tracked.returncode != 0:
            return False, f"{path.name} is not committed in git"
        changed = subprocess.run(["git", "-C", str(path.parent), "diff", "--quiet", "HEAD", "--", path.name],
                                 capture_output=True, env=env)
    except OSError:
        return False, "git is not available, so it cannot be shown that the file is committed"
    if changed.returncode != 0:
        return False, f"{path.name} has changes that are not committed"
    return True, ""


# ------------------------------------------------------------------ the checks before anything is computed
def _key_map_cases(key_map_file, blind_file):
    km = json.loads(Path(key_map_file).read_text(encoding="utf-8"))
    blind = json.loads(Path(blind_file).read_text(encoding="utf-8"))
    ids = [c["case_id"] for c in km["cases"]]
    if sorted(ids) != sorted(c["case_id"] for c in blind["cases"]) or len(set(ids)) != len(ids):
        raise Refused("the key map and the blind case file do not list the same cases")
    return km["cases"]


def _read_labels(labels_file):
    with open(labels_file, newline="", encoding="utf-8") as f:
        return {r["case_id"]: {"label": r["label"], "reason": r["reason"]} for r in csv.DictReader(f)}


def preflight(which, root=PROJECT, committed=git_committed, siblings=SIBLINGS):
    """Every check for the set, before any outcome is computed. Returns (cases, labels, inputs); raises Refused."""
    ev = Path(root) / "evaluation"
    if which == "js5":
        out = {}
        for name, (rel, pin) in (("cases", JS5_CASES), ("labels", JS5_LABELS)):
            f = Path(siblings) / rel
            try:
                data = f.read_bytes()
            except OSError:
                raise Refused(f"{rel} is not on this machine (a sparse clone has no JS5 folder)")
            if sha256(data) != pin:
                raise Refused(f"{rel} does not match its pinned SHA-256 {pin[:12]}...")
            out[name] = (rel, data)
        cases = json.loads(out["cases"][1])["cases"]
        rows = {r["case_id"]: r for r in csv.DictReader(io.StringIO(out["labels"][1].decode("utf-8")))}
        bad = [c["case_id"] for c in cases if (rows.get(c["case_id"]) or {}).get("expected", "").strip() not in OUTCOMES]
        if bad:
            raise Refused(f"cases without a JS5 label propose/skip/escalate: {bad}")
        labels = {c["case_id"]: {"label": JS5_TO_LABEL[rows[c["case_id"]]["expected"].strip()],
                                 "reason": rows[c["case_id"]].get("my_reason", "")} for c in cases}
        inputs = {k: {"file": rel, "sha256": sha256(data)} for k, (rel, data) in out.items()}
        return cases, labels, inputs

    folder = ev / which
    key_map, labels_file, blind = folder / "key_map.json", folder / "labels.csv", folder / "blind_cases.json"
    if which == "heldout":
        if (ev / "results" / "heldout.json").exists():
            raise Refused("the held-out results already exist (evaluation/results/heldout.json). They are reported "
                          "once; the held-out set is not used again as evidence (3.3, step 7)")
        status = dict(SEAL.check_unsealed(ev))
        for rel in ("heldout/key_map.json", "heldout/labels.csv"):
            if status.get(rel) != "matches":
                raise Refused(f"evaluation/{rel}: {status.get(rel)}. The held-out set must be unsealed, and match its "
                              f"seals, before any agent outcome is computed for it (3.3)")
    else:
        if not key_map.exists():
            raise Refused("evaluation/dev/key_map.json is not committed yet (it is sealed until the development "
                          "labels are committed)")
        seal = folder / "key_map.sha256"
        if not seal.exists() or seal.read_text(encoding="utf-8").split()[0] != sha256(key_map.read_bytes()):
            raise Refused("evaluation/dev/key_map.json does not match evaluation/dev/key_map.sha256")
    if not labels_file.exists():
        raise Refused(f"evaluation/{which}/labels.csv does not exist")
    problems = SEAL.label_problems(labels_file, blind)
    if problems:
        raise Refused(f"evaluation/{which}/labels.csv: " + "; ".join(problems))
    for f in (key_map, labels_file):
        ok, why = committed(f)
        if not ok:
            raise Refused(f"evaluation/{which}/{f.name}: {why}. The evaluation uses only committed files (3.3)")
    cases = _key_map_cases(key_map, blind)
    labels = _read_labels(labels_file)
    missing = sorted(c["case_id"] for c in cases if c["case_id"] not in labels)       # checked here too, not only
    invalid = sorted(cid for cid, v in labels.items() if v["label"] not in LABEL_TO_OUTCOME)   # by seal.py
    if missing or invalid:
        raise Refused(f"evaluation/{which}/labels.csv: {len(missing)} cases have no label {missing}; "
                      f"invalid labels {invalid}")
    inputs = {"key_map": {"file": f"evaluation/{which}/key_map.json", "sha256": sha256(key_map.read_bytes())},
              "labels": {"file": f"evaluation/{which}/labels.csv", "sha256": sha256(labels_file.read_bytes())}}
    return cases, labels, inputs


# ------------------------------------------------------------------ outcomes
class RawFiles:
    """Raw listing files below `siblings`, each read once and checked against the SHA-256 recorded for it."""

    def __init__(self, siblings):
        self.siblings, self.docs = Path(siblings), {}

    def job(self, raw_file, raw_sha, json_path, key):
        if raw_file not in self.docs:
            f = self.siblings / raw_file
            if Path(raw_file).is_absolute() or ".." in Path(raw_file).parts:
                raise Refused(f"bad raw file path {raw_file!r}")
            try:
                data = f.read_bytes()
            except OSError:
                raise Refused(f"{raw_file} is not on this machine")
            if sha256(data) != raw_sha:
                raise Refused(f"{raw_file} does not match the SHA-256 recorded for it")
            self.docs[raw_file] = json.loads(data)
        doc = self.docs[raw_file]
        m = JSON_PATH.match(json_path or "")
        i = int(m.group(1)) if m else -1
        jobs = doc.get("jobs") or []
        if not 0 <= i < len(jobs) or f"{key.split(':', 1)[0]}:{jobs[i].get('id')}" != key:
            raise Refused(f"{json_path} in {raw_file} is not the posting {key}")
        return jobs[i], i, doc


def js5_outcome(case, raw, classify, rules):
    """JS5 evaluation_set.outcome(), adapted: an unlisted posting is skipped; otherwise the agent's classify()."""
    live = case.get("liveness") or {}
    if not live.get("listed"):
        why = "confirmed gone (404 lookup)" if live.get("lookup_status") == 404 else "not listed"
        return {"outcome": "skip", "reason": f"{why}: the agent never proposes a posting it did not observe",
                "evidence": {"liveness": live}}
    board = case["key"].split(":", 1)[0]
    if "job" in case:                                   # SYNTHETIC, inline in cases.json
        job, i = case["job"], 0
        doc, rel = {"jobs": [job]}, f"SYNTHETIC:{case['case_id']}"
        sha = sha256(json.dumps(job, sort_keys=True).encode("utf-8"))
    else:
        src = case["source"]
        job, i, doc = raw.job(src["file"], src["raw_sha256"], src["json_path"], case["key"])
        rel, sha = src["file"], src["raw_sha256"]
    return classify(job, board, i, doc, rel, sha, "evaluate-js5", rules, {})


def drawn_outcome(case, raw, classify, rules, which):
    job, i, doc = raw.job(case["raw_file"], case["raw_sha256"], case["json_path"], case["key"])
    return classify(job, case["key"].split(":", 1)[0], i, doc, case["raw_file"], case["raw_sha256"],
                    f"evaluate-{which}", rules, {})


def agent_reason(o):
    if o.get("outcome") == "propose":
        return "; ".join(o.get("reasons") or []) or (f"proposed as {o['category']}" if o.get("category") else "")
    return o.get("reason") or ""


def has_reason_and_evidence(o):
    ev = o.get("evidence") or {}
    evidence = bool(ev.get("liveness")) or all(ev.get(k) for k in ("raw_file", "raw_sha256", "json_path"))
    return bool(agent_reason(o).strip()) and evidence


# ------------------------------------------------------------------ the numbers
def count_text(k, n, bound=True):
    text = f"{k} of {n}"
    if bound and k == 0 and n > 3:                      # below 4 cases the bound is 100% or more: it says nothing
        text += f" (rule of three: consistent with a rate up to about {100 * 3 / n:.0f}%)"
    return text


NOT_MEASURABLE = "not measurable: no case is labeled keep"


def summarize(rows, pooled=False):
    """pooled=True for the summary over every group: counts only, no rule-of-three bound (the strata of the
    held-out sample, and JS5's kinds, were not drawn to be pooled)."""
    n = len(rows)
    confusion = {lab: {out: sum(1 for r in rows if r["label"] == lab and r["outcome"] == out) for out in OUTCOMES}
                 for lab in LABEL_TO_OUTCOME}
    keep = [r for r in rows if r["label"] == "keep"]
    proposed = [r for r in rows if r["outcome"] == "propose"]
    misses = [r["case_id"] for r in keep if r["outcome"] == "skip"]
    wrong = [r["case_id"] for r in proposed if r["label"] == "drop"]
    skipped = sum(1 for r in rows if r["outcome"] == "skip")
    agree = sum(1 for r in rows if r["agree"])
    reasons = sum(1 for r in rows if r["reason_and_evidence"])
    return {
        "cases": n,
        "agreements": count_text(agree, n, not pooled),
        "confusion": confusion,
        "misses": {"count": len(misses), "labeled_keep": len(keep), "skipped": skipped,
                   "of_labeled_keep": count_text(len(misses), len(keep), not pooled) if keep else NOT_MEASURABLE,
                   "case_ids": misses},
        "wrong_keeps": {"count": len(wrong), "proposed": len(proposed),
                        "of_proposed": count_text(len(wrong), len(proposed), not pooled) if proposed else "none proposed",
                        "case_ids": wrong},
        "reasons": {"with_reason_and_evidence": count_text(reasons, n, not pooled),
                    "missing": [r["case_id"] for r in rows if not r["reason_and_evidence"]]},
    }


def evaluate(which, root=PROJECT, committed=git_committed, siblings=SIBLINGS, classify=None, now=None):
    """The results document for one set. Raises Refused before computing any outcome if a check fails."""
    if which not in SETS:
        raise Refused(f"unknown set {which!r}; one of {SETS}")
    cases, labels, inputs = preflight(which, root, committed, siblings)          # every check comes first
    classify = classify or PROP.classify
    rules = PROP.load_rules(root)
    raw = RawFiles(siblings)
    rows = []
    for case in cases:
        o = (js5_outcome(case, raw, classify, rules) if which == "js5"
             else drawn_outcome(case, raw, classify, rules, which))
        lab = labels[case["case_id"]]
        rows.append({"case_id": case["case_id"], "group": case.get("kind") if which == "js5" else case.get("stratum"),
                     "label": lab["label"], "outcome": o["outcome"],
                     "agree": LABEL_TO_OUTCOME[lab["label"]] == o["outcome"],
                     "agent_reason": agent_reason(o), "my_reason": lab["reason"],
                     "reason_and_evidence": has_reason_and_evidence(o)})
    groups = sorted({r["group"] for r in rows if r["group"] is not None})
    code = {p.name: sha256(p.read_bytes()) for p in (Path(root) / "proposal.py", Path(root) / "job_filter.py",
                                                     Path(root) / "evaluation" / "evaluate.py") if p.exists()}
    code.update({f"rules/{p.name}": sha256(p.read_bytes()) for p in sorted((Path(root) / "rules").glob("*.json"))})
    doc = {"record": "evaluation_results", "set": which, "computed_at": (now or utc_now()).isoformat(timespec="seconds"),
           "data_label": "SYNTHETIC/HISTORICAL/LIVE as recorded in JS5's cases" if which == "js5" else "HISTORICAL",
           "inputs": inputs, "code_and_rules_sha256": code,
           "mapping": "keep = propose, drop = skip, needs_advice = escalate (EVALUATION-DESIGN.md 3.5)",
           "summary": summarize(rows, pooled=True), "by_group": {g: summarize([r for r in rows if r["group"] == g]) for g in groups},
           "disagreements": [r for r in rows if not r["agree"]], "cases": rows,
           "not_included": "The deliberate failure cases D1-D5 (section 4) and the authorization rewording tests "
                           "(section 5) are not part of this evaluation."}
    if which == "heldout":
        doc["disclosure"] = ENRICHED
    elif which == "js5":
        doc["disclosure"] = ("JS5's 53 cases were chosen by kind, so their rates describe these cases only. They are "
                             "development cases: never held-out evidence (EVALUATION-DESIGN.md 3.2).")
    else:
        doc["disclosure"] = "Development cases, used for tuning: never held-out evidence (EVALUATION-DESIGN.md 3.2)."
    return doc


def write_results(doc, root=PROJECT):
    folder = Path(root) / "evaluation" / "results"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = doc["computed_at"].replace("-", "").replace(":", "").replace("+0000", "Z")
    name = "heldout.json" if doc["set"] == "heldout" else f"{doc['set']}-{stamp}.json"
    data = (json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    with open(folder / name, "xb") as f:                # create-only: a result is never overwritten
        f.write(data)
    return f"evaluation/results/{name}", sha256(data)


def report(doc):
    s = doc["summary"]
    lines = [f"set {doc['set']}: {s['cases']} cases. {doc['disclosure']}",
             f"agreements: {s['agreements']}",
             f"misses (keep -> skip), of the cases labeled keep: {s['misses']['of_labeled_keep']} "
             f"{s['misses']['case_ids']} ({s['misses']['skipped']} cases skipped)",
             f"wrong keeps (propose -> drop), of the proposed cases: {s['wrong_keeps']['of_proposed']} "
             f"{s['wrong_keeps']['case_ids']}",
             f"reasons with evidence: {s['reasons']['with_reason_and_evidence']}",
             "confusion (label: propose / skip / escalate):"]
    lines += [f"  {lab:13} {c['propose']:3} {c['skip']:3} {c['escalate']:3}" for lab, c in s["confusion"].items()]
    for g, gs in doc["by_group"].items():
        lines.append(f"  group {g}: agreements {gs['agreements']}; misses {gs['misses']['of_labeled_keep']}; "
                     f"wrong keeps {gs['wrong_keeps']['of_proposed']}")
    for r in doc["disagreements"]:
        lines.append(f"  DISAGREE {r['case_id']} ({r['group']}): label {r['label']}, agent {r['outcome']}: "
                     f"{r['agent_reason'][:120]}")
    return "\n".join(lines)


def reread(path, root=PROJECT, now=None):
    """A saved result's counts again, from its saved case rows, with the current summarize(). Computes no agent
    outcome, reads no label file and never writes to the saved file (audit finding F9, 2026-12-19)."""
    path = Path(path)
    data = path.read_bytes()
    doc = json.loads(data)
    if doc.get("record") != "evaluation_results":
        raise ValueError(f"{path.name} is not a saved evaluation result")
    rows = doc["cases"]
    groups = sorted({r["group"] for r in rows if r["group"] is not None})
    try:
        source = path.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        source = path.name
    return {"record": "evaluation_reread", "set": doc["set"],
            "computed_at": (now or utc_now()).isoformat(timespec="seconds"),
            "source": source, "source_sha256": sha256(data), "source_computed_at": doc.get("computed_at"),
            "what": ("The counts of the source file again, from its saved case rows, with the denominators corrected "
                     "on 2026-12-19 after the independent audit (finding F9): misses of the cases labeled keep, wrong "
                     "keeps of the proposed cases, no rule-of-three bound on the pooled summary. No agent outcome was "
                     "computed, no label file was read, and the source file is unchanged."),
            "evaluate_py_sha256": sha256(Path(__file__).read_bytes()),
            "disclosure": doc.get("disclosure", ""),
            "summary": summarize(rows, pooled=True),
            "by_group": {g: summarize([r for r in rows if r["group"] == g]) for g in groups},
            "disagreements": [r for r in rows if not r["agree"]]}


def write_reread(doc, root=PROJECT):
    folder = Path(root) / "evaluation" / "results"
    stamp = doc["computed_at"].replace("-", "").replace(":", "").replace("+0000", "Z")
    name = f"reread-{doc['set']}-{stamp}.json"
    data = (json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    with open(folder / name, "xb") as f:                # create-only
        f.write(data)
    return f"evaluation/results/{name}", sha256(data)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare the agent's outcomes with my labels (EVALUATION-DESIGN.md).")
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--set", choices=SETS)
    which.add_argument("--reread", metavar="RESULT_FILE", help="a saved result's counts with the corrected denominators")
    ap.add_argument("--print-only", action="store_true", help="js5, dev and --reread only: print, write nothing")
    a = ap.parse_args(argv)
    if a.reread:
        try:
            doc = reread(a.reread)
        except (OSError, ValueError, KeyError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
        print(f"REREAD of {doc['source']} (sha256 {doc['source_sha256'][:12]}, computed {doc['source_computed_at']}). "
              f"{doc['what']}")
        print(report(doc))
        if not a.print_only:
            rel, digest = write_reread(doc)
            print(f"\nwrote {rel} ({digest[:12]})")
        return 0
    if a.print_only and a.set == "heldout":
        print("REFUSED: the held-out results are written once, not printed and recomputed (3.3, step 7)",
              file=sys.stderr)
        return 2
    try:
        doc = evaluate(a.set)
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(report(doc))
    if not a.print_only:
        rel, digest = write_results(doc)
        print(f"\nwrote {rel} ({digest[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
