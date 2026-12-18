"""Unseal the held-out mapping and run the final agent ONCE on Nishant U's committed labels (task E).

    python -m heldout.evaluate_final --guess 2 --labels-commit <hash>

Checks the sealed mapping's sha256 against SEAL.json and that every kit id has a label (heldout.kit.check),
then judges each posting with agent5.final_judge from its saved capture body (listed at capture time counts
as live; no new request). Writes EVALUATION-FINAL.md and heldout/evaluation-final.json, and refuses to run
again once either exists. Genuine fits are reported separately, from development and known cases (JS3 audit
"yes" postings, E11, E12, DELIBERATE-FAILURES F4), never as held-out evidence. No tuning after this run.
"""
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent3.filter import make_posting
from agent5 import final_judge
from agent5.review_page import SPONSOR, YEARS, _sentence_spans
from heldout import kit as kit_mod

ROOT = Path(__file__).resolve().parent.parent
OUTCOMES = ("keep", "skip", "defer")
LABELS = ("fit", "fit, sponsorship not stated", "not fit", "unknown")
KNOWN_E = {"greenhouse:faire:8833031002": "E11", "greenhouse:instacart:7793089": "E12"}


class EvaluationRefused(Exception):
    pass


def _labels(root, kit_dir):
    report = kit_mod.check(root)
    if not report["complete"]:
        raise EvaluationRefused(f"refused: {report['blank']} of {report['postings']} kit ids have no label")
    out = {}
    with (kit_dir / "answers.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            out[row["kit_id"].strip()] = (kit_mod.LABELS[row["label"].strip().lower()], (row.get("note") or "").strip())
    return out


def _jobs(root, run_id):
    found = {}
    for body in sorted((root / "runs" / run_id / "raw").glob("*.body")):
        system, board = body.name.split("-", 1)[1][:-len(".body")].split("-", 1)
        for job in json.loads(body.read_bytes()).get("jobs") or []:
            found[f"{system}:{board}:{job['id']}"] = (system, board, job)
    return found


def excerpt(text, limit=320):
    text = text or ""
    parts = [text[a:b] for a, b in _sentence_spans(text, YEARS, 2) + _sentence_spans(text, SPONSOR, 2)]
    head = text[:limit] + ("…" if len(text) > limit else "")
    return " | ".join([head] + [p for p in parts if p not in head])


def known_fits(root):
    """Development / known cases, NOT held-out: JS3 audit 'yes' postings, E11, E12 (from memory, judged the way
    the E1-E12 evaluation judges them) and DELIBERATE-FAILURES F4 (constructed)."""
    from agent5 import cli, evaluate
    memory = json.loads((root / "memory" / "memory.json").read_text(encoding="utf-8"))
    sources = {}
    with (root / "audit" / "audit.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("my_relevant", "").strip().lower() == "yes":
                sources.setdefault(row["posting_id"], []).append("JS3 audit: my_relevant=yes")
    for k, name in KNOWN_E.items():
        sources.setdefault(k, []).append(f"{name} (JS5 evaluation, expected keep)")
    out = []
    keys = [k for k in sorted(sources) if k in memory["postings"]]
    for cand in cli.candidates_from_memory(root, keys, memory):
        r = evaluate.judge(cand)
        out.append({"key": cand["key"], "title": cand["title"], "source": "; ".join(sources[cand["key"]]),
                    "memory_status": cand["status"], "outcome": r["outcome"], "check": r.get("check"),
                    "reason": r["reason"], "label": "development/known (not held-out)"})
    for k in sorted(set(sources) - set(keys)):
        out.append({"key": k, "source": "; ".join(sources[k]), "outcome": None, "reason": "not in memory",
                    "label": "development/known (not held-out)"})
    f4 = root / "runs" / "2026-12-17-deliberate" / "results.json"
    if f4.exists():
        r = next((x for x in json.loads(f4.read_text(encoding="utf-8"))["results"] if x["id"] == "F4"), None)
        if r:
            out.append({"key": r["actual"]["key"], "title": r["actual"].get("title"), "source": "DELIBERATE-FAILURES F4",
                        "outcome": r["actual"]["outcome"], "check": r["actual"].get("check"),
                        "reason": r["actual"]["reason"], "label": "CONSTRUCTED genuine fit (not held-out)"})
    return out


def run(root=ROOT, guess=None, include_known=True, labels_commit=None, now=None):
    root = Path(root)
    out_md, out_json = root / "EVALUATION-FINAL.md", root / "heldout" / "evaluation-final.json"
    if out_md.exists() or out_json.exists():
        raise EvaluationRefused("refused: the held-out evaluation already ran (EVALUATION-FINAL.md or "
                                "heldout/evaluation-final.json exists); it runs once")
    rules = json.loads((root / "heldout" / "rules.json").read_text(encoding="utf-8"))
    kit_dir = root / rules["kit"]["dir"]
    seal = json.loads((kit_dir / "SEAL.json").read_text(encoding="utf-8"))
    mapping_bytes = (root / seal["sealed_mapping_path"]).read_bytes()
    mapping_sha = hashlib.sha256(mapping_bytes).hexdigest()
    if mapping_sha != seal["sealed_mapping_sha256"]:
        raise EvaluationRefused("refused: the sealed mapping does not match the sha256 in SEAL.json")
    labels = _labels(root, kit_dir)
    answers_sha = hashlib.sha256((kit_dir / "answers.csv").read_bytes()).hexdigest()
    mapping = json.loads(mapping_bytes)
    jobs = _jobs(root, mapping["c1_run"]) | _jobs(root, mapping["c2_run"])
    names = rules.get("company_names", {})

    rows = []
    for kid in sorted(mapping["kit"]):
        key, group = mapping["kit"][kid]["key"], mapping["kit"][kid]["group"]
        system, board, job = jobs[key]
        j = final_judge.judge_posting(system, board, job)
        label, note = labels[kid]
        expected = rules["label_to_verdict"][label]
        rows.append({"kit_id": kid, "key": key, "group": group, "company": names.get(board, board),
                     "title": j["title"], "location": j["location"], "label": label, "note": note,
                     "expected": expected, "outcome": j["outcome"], "check": j.get("check"), "checks": j["checks"],
                     "reason": j["reason"], "filter": j["filter"], "agrees": j["outcome"] == expected,
                     "excerpt": excerpt(make_posting(system, board, job)["text"])})
    confusion = {o: {l: 0 for l in LABELS} for o in OUTCOMES}
    for r in rows:
        confusion[r["outcome"]][r["label"]] += 1
    disagreements = [r for r in rows if not r["agrees"]]
    result = {"ran_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
              "labels_commit": labels_commit, "answers_sha256": answers_sha, "sealed_mapping_sha256": mapping_sha,
              "total": len(rows), "agree": len(rows) - len(disagreements), "disagree": len(disagreements),
              "confusion": confusion, "rows": rows, "disagreements": disagreements,
              "by_group": {g: {"total": sum(r["group"] == g for r in rows),
                               "agree": sum(r["group"] == g and r["agrees"] for r in rows)}
                           for g in sorted({r["group"] for r in rows})},
              "guess": None if guess is None else {"disagreements": guess, "of": len(rows), "actual": len(disagreements)},
              "known_fits": known_fits(root) if include_known else None}
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    out_md.write_text(render(result), encoding="utf-8")
    return result


def _cell(s):
    return str(s if s is not None else "—").replace("|", "/").replace("\n", " ")


def render(r):
    n = r["total"]
    present = {row["label"] for row in r["rows"]}
    lines = ["# EVALUATION-FINAL — the held-out run", "",
             f"Run once on {r['ran_at']} by Claude Code at Nishant U's request, with `python -m heldout.evaluate_final`. "
             f"The labels are Nishant U's, committed before unsealing"
             + (f" (commit `{r['labels_commit']}`)" if r.get("labels_commit") else "") + "; "
             f"answers.csv sha256 `{r['answers_sha256'][:12]}…`. The sealed mapping matched SEAL.json "
             f"(`{r['sealed_mapping_sha256'][:12]}…`). The agent is `agent5.final_judge`: FILTER v2, then the evaluate "
             "skip checks. It judged each posting from its saved capture body (listed on 2026-12-17 counts as live); "
             "no new request was sent.", "",
             "**No tuning after this.** Any change to the agent from here on is development; these numbers stay as they are.", "",
             "## What this set can and cannot measure", ""]
    if present == {"not fit"}:
        lines += [f"All {n} of Nishant U's labels are **not fit**. So this held-out set **can only measure wrong keeps** "
                  "(the agent keeping a posting Nishant U labeled not fit), **not missed fits** (the agent skipping a posting Nishant U "
                  "would keep). It says nothing about whether the agent finds real fits. How the agent handles genuine "
                  "fits is shown separately below, from development and known cases. Those are not held-out evidence.", ""]
    else:
        lines += [f"Labels present: {', '.join(sorted(present))}.", ""]
    lines += ["## Confusion counts", "",
              "Rows: the agent's verdict. Columns: Nishant U's label. A label maps to a verdict (fit and "
              "'fit, sponsorship not stated' → keep; not fit → skip; unknown → defer).", "",
              "| Agent \\ label | " + " | ".join(LABELS) + " | total |", "|---|" + "---:|" * (len(LABELS) + 1)]
    for o in OUTCOMES:
        row = r["confusion"][o]
        lines.append(f"| {o} | " + " | ".join(str(row[l]) for l in LABELS) + f" | {sum(row.values())} |")
    lines += ["", f"**Agree: {r['agree']} of {n}. Disagree: {r['disagree']} of {n}.**", "",
              "By group: " + "; ".join(f"{g} {v['agree']}/{v['total']} agree" for g, v in r["by_group"].items())
              + " (A = the two new boards, the transfer test; B = new since 2026-12-12 on the three existing boards; "
                "C = untouched Instacart data-titled postings).", "",
              "Which check produced each verdict (the first check that skipped it; FILTER rule in brackets):", "",
              "| Group | Check | FILTER v2 | Postings |", "|---|---|---|---:|"]
    from collections import Counter
    for (g, c, v, rule), k in sorted(Counter((row["group"], row["check"], row["filter"]["verdict"], row["filter"]["rule"])
                                         for row in r["rows"]).items(), key=lambda x: tuple(map(str, x[0]))):
        lines.append(f"| {g} | {_cell(c)} | {_cell(v)} ({_cell(rule)}) | {k} |")
    f1 = sum(row["filter"]["rule"] == "F1" for row in r["rows"])
    lines += ["", f"{f1} of {n} were FILTER rejects under F1 (no target role word in the title). Agreement on postings that "
              "plainly sit outside the target roles is weak evidence. The set tests few borderline cases.", "",
              "## Every disagreement", ""]
    if not r["disagreements"]:
        lines += ["None.", ""]
    for d in r["disagreements"]:
        lines += [f"### {d['kit_id']} — {_cell(d['title'])} ({_cell(d['company'])}, group {d['group']})", "",
                  f"- Posting: `{d['key']}`; location: {_cell(d['location'])}",
                  f"- Nishant U's label: **{d['label']}**" + (f"; note: \"{_cell(d['note'])}\"" if d["note"] else ""),
                  f"- Agent: **{d['outcome']}** (the label maps to {d['expected']}). Reason: {_cell(d['reason'])}",
                  f"- FILTER v2: {_cell(d['filter']['verdict'])} — {_cell(d['filter']['reason'])}",
                  f"- Excerpt: {_cell(d['excerpt'])}", ""]
    lines += ["## My guess vs the actual", ""]
    if r.get("guess"):
        g = r["guess"]
        lines += [f"Before the run, Nishant U guessed {g['disagreements']} of {g['of']} disagreements, \"mostly borderline "
                  f"roles with overlapping AI/ML skills\" (CONTRACT-FINAL.md item 4). Actual: **{g['actual']} of {g['of']}**.",
                  "Disagreement titles: " + ("; ".join(_cell(d["title"]) for d in r["disagreements"]) or "none") + ".", ""]
    if r.get("known_fits") is not None:
        lines += ["## Genuine fits — development and known cases, NOT held-out evidence", "",
                  "These postings were used while building the agent, or constructed for testing. They show how it treats "
                  "postings judged as fits. They are **not** held-out results and are not counted above.", "",
                  "| Posting | Title | Source | Agent | Reason |", "|---|---|---|---|---|"]
        for k in r["known_fits"]:
            lines.append(f"| `{k['key']}` | {_cell(k.get('title'))} | {_cell(k['source'])} | {_cell(k.get('outcome'))} | {_cell(k.get('reason'))} |")
        lines.append("")
    lines += ["## Limits", "",
              f"- **{n} postings, one labeler.** A difference of one posting is {100 / n:.0f} percentage points. "
              "Nothing here estimates a rate for the wider job market.",
              "- **Sizes set after the capture.** The sample was cut from 35 to 20 after the capture and after Claude Code had "
              "built and scanned the superseded 35-posting kit (heldout/RULES.md amendment). The 20 were drawn by rule only, "
              "with the same seed.",
              "- **The Instacart leak.** Group C (heldout/pool_c.json) comes from Instacart postings already saved in the "
              "development memory. They were never touched by hand, but every one already had the FILTER v2 verdict "
              "'reject' there, and the filter was built on these same boards. So group C is not independent of development "
              "(RULES.md).",
              "- **Company shown.** The kit showed each posting's company name, so labels may carry what Nishant U already "
              "knew about Faire, Instacart and Poshmark.",
              "- **A text quirk.** FILTER v2's HTML stripping drops text after a literal '<' in a posting "
              "(seen 2026-12-17). It was not fixed, and the run used the filter as it is.",
              "- **Labels only of one kind** (see above): the set cannot show missed fits.",
              "- **Liveness at capture time only.** Postings listed on 2026-12-17 count as live; no per-job check was made.",
              "- **Known gaps going in.** DELIBERATE-FAILURES.md showed before this run that the agent has no seniority rule, "
              "and reads people-manager words in titles only.",
              "- **No tuning after this run.** Any change to the agent from here is development, not held-out.", ""]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", default=str(ROOT))
    p.add_argument("--guess", type=int, required=True, help="the disagreements guessed before the run")
    p.add_argument("--labels-commit")
    a = p.parse_args(argv)
    try:
        r = run(a.root, guess=a.guess, labels_commit=a.labels_commit)
    except EvaluationRefused as e:
        sys.exit(str(e))
    print(f"agree {r['agree']} of {r['total']}, disagree {r['disagree']}; confusion {json.dumps(r['confusion'])}")


if __name__ == "__main__":
    sys.exit(main())
