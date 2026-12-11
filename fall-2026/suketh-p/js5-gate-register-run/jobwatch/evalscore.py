"""Sets the student's labels beside the agent's screening verdicts (jobwatch.postingchecks) and
counts the verdicts over the whole live run: skipped ÷ evaluated, with the escalated and deferred
counts, false keeps and false skips beside the rate (APPROVAL.md, "Evaluation and change test").
It reads saved files only and makes no request.

Claude Code's readings (2026-12-11), open to the student's revision in APPROVAL.md:
- An outcome compares a label with the agent's verdict. The same decision is "agree"; a posting
  the agent keeps and the label skips is a "false keep"; one the agent skips and the label keeps
  is a "false skip". An escalated or deferred posting is counted as such whatever its label,
  because a person decides it.
- The whole live run is every posting the agent holds on the day: each one the capture lists,
  and each one the memory lists at its latest capture of a board that the capture does not list,
  whether a lookup checked it or not. A remembered posting with no lookup is deferred.
- "At least half skipped" is met when skipped × 2 ≥ evaluated, with at least one evaluated.
"""

import argparse
import hashlib
import json
from pathlib import Path

from jobwatch import lookup, postingchecks

SCHEMA = "js5-eval-results/1"
KINDS = (("skip", "skipped"), ("escalate", "escalated"), ("defer", "deferred"), ("keep", "kept"))
ROWS = ("listed in the capture", "remembered, not in the capture, looked up",
        "remembered, not in the capture, not looked up")
FATES = ("kept", "review", "rejected", "not in the capture")


def outcome(label, verdict):
    if verdict == "escalate":
        return "escalated"
    if verdict == "defer":
        return "deferred"
    if label == verdict:
        return "agree"
    return "false keep" if verdict == "keep" else "false skip"


def tally(verdicts):
    verdicts = list(verdicts)
    counts = {"evaluated": len(verdicts)}
    counts.update({name: verdicts.count(kind) for kind, name in KINDS})
    counts["target_met"] = bool(verdicts) and counts["skipped"] * 2 >= len(verdicts)
    return counts


def _file(path):
    return {"path": Path(path).as_posix(), "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _filter(record):
    if record is None:
        return "not in the capture"
    if record["fate"] == "rejected":
        return f"rejected ({', '.join(record['reasons'])})"
    if record["fate"] == "review":
        return f"review ({', '.join(record['review_reasons'])})"
    return record["fate"]


def _labelled(labels, candidates):
    """-> (candidates by eval ID, labels by eval ID), refusing labels made for other candidates."""
    found = _json(labels)
    if found["candidates"]["sha256"] != _file(candidates)["sha256"]:
        raise ValueError(f"the labels were made for other candidates than {Path(candidates).as_posix()} "
                         "(the SHA-256 differs)")
    chosen = {c["eval_id"]: c for c in _json(candidates)["candidates"]}
    marks = {m["eval_id"]: m for m in found["labels"]}
    if set(marks) != set(chosen):
        raise ValueError("the labels and the candidates have different eval IDs")
    for eval_id, mark in marks.items():
        if (mark["board"], mark["key"]) != (chosen[eval_id]["board"], chosen[eval_id]["key"]):
            raise ValueError(f"{eval_id}: the label and the candidate name different postings")
    return chosen, marks


def _remembered(memory, postings):
    boards = sorted({f["board"] for f in memory.get("facts", []) if f.get("fact_type") == "listed"})
    found = set()
    for board in boards:
        found |= {(board, key) for key in lookup.remembered_on_latest_capture(memory, board)[1]}
    return found - set(postings)


def score(*, labels, candidates, capture, audit, lookups, memory):
    chosen, marks = _labelled(labels, candidates)
    postings = postingchecks.read_capture(capture)
    records = {}
    for line in Path(audit).read_text(encoding="utf-8").splitlines():
        if line.strip():
            found = json.loads(line)
            records[(found["board"], found["key"])] = found
    if set(records) != set(postings):
        raise ValueError(f"the audit {Path(audit).as_posix()} and the capture list different postings")
    looked_up = postingchecks.read_lookups(lookups)

    def judge(where):
        checks = postingchecks.checks_for(where[0], postings.get(where), looked_up.get(where))
        return postingchecks.verdict(records.get(where), checks)

    items = []
    for eval_id in sorted(chosen):
        where = (chosen[eval_id]["board"], chosen[eval_id]["key"])
        found = judge(where)
        items.append({"eval_id": eval_id, "board": where[0], "key": where[1], "title": chosen[eval_id]["title"],
                      "label": marks[eval_id]["label"], "filter": _filter(records.get(where)),
                      "verdict": found["verdict"], "reasons": found["reasons"],
                      "outcome": outcome(marks[eval_id]["label"], found["verdict"])})
    fates = {i["eval_id"]: records[(i["board"], i["key"])]["fate"] if (i["board"], i["key"]) in records
             else "not in the capture" for i in items}
    alone = {fate: [e for e in sorted(fates) if fates[e] == fate] for fate in FATES}
    alone["false_keeps"] = [i["eval_id"] for i in items if i["label"] == "skip" and fates[i["eval_id"]] == "kept"]
    alone["false_skips"] = [i["eval_id"] for i in items if i["label"] == "keep" and fates[i["eval_id"]] == "rejected"]

    def named(name):
        return [i["eval_id"] for i in items if i["outcome"] == name]

    challenge = {"items": items, "counts": tally(i["verdict"] for i in items), "agree": named("agree"),
                 "false_keeps": named("false keep"), "false_skips": named("false skip"),
                 "escalated": named("escalated"), "deferred": named("deferred"), "filter_alone": alone}

    remembered = _remembered(_json(memory), postings)
    groups = (sorted(postings), sorted(w for w in remembered if w in looked_up),
              sorted(w for w in remembered if w not in looked_up))
    verdicts = {where: judge(where) for group in groups for where in group}
    screened = [w for w in groups[0] if records[w]["fate"] != "rejected"]
    screened.sort(key=lambda w: records[w]["rank"])
    run = {"rows": [dict(postings=name, **tally(verdicts[w]["verdict"] for w in group))
                    for name, group in zip(ROWS, groups)],
           "total": tally(v["verdict"] for v in verdicts.values()),
           "skipped_beyond_the_filter": [
               {"board": w[0], "key": w[1], "title": postings[w]["title"], "reasons": verdicts[w]["reasons"]}
               for w in screened if verdicts[w]["verdict"] == "skip"],
           "not_skipped": [
               {"rank": records[w]["rank"], "board": w[0], "key": w[1], "title": postings[w]["title"],
                "verdict": verdicts[w]["verdict"], "reasons": verdicts[w]["reasons"]}
               for w in groups[0] if verdicts[w]["verdict"] != "skip"]}
    run["not_skipped"].sort(key=lambda p: p["rank"])
    versions = ", ".join(sorted({r["filter_version"] for r in records.values()}))
    return {"schema": SCHEMA,
            "inputs": {"labels": _file(labels), "candidates": _file(candidates), "capture": Path(capture).as_posix(),
                       "audit": dict(_file(audit), filter_version=versions),
                       "lookups": [Path(p).as_posix() for p in lookups], "memory": _file(memory)},
            "challenge": challenge, "run": run}


def _ratio(counts):
    if not counts["evaluated"]:
        return "none evaluated"
    return f"{counts['skipped']} of {counts['evaluated']} ({100 * counts['skipped'] / counts['evaluated']:.1f}%)"


def _cell(text):
    return str(text).replace("|", "\\|")


def _names(ids):
    return ", ".join(ids) or "none"


def _met(counts):
    return "met" if counts["target_met"] else "not met"


def markdown(results):
    inputs, challenge, run = results["inputs"], results["challenge"], results["run"]
    counts, version = challenge["counts"], inputs["audit"]["filter_version"]
    alone = challenge["filter_alone"]
    lines = [
        "# Eval results: the student's labels and the agent's screening verdicts", "",
        "Written by `python3 -B -m jobwatch.evalscore` from saved files only; it makes no request. "
        f"Labels: `{inputs['labels']['path']}` (SHA-256 `{inputs['labels']['sha256']}`), made for "
        f"`{inputs['candidates']['path']}`. Capture: `{inputs['capture']}`. Filter {version}: "
        f"`{inputs['audit']['path']}`. Lookups: {', '.join(f'`{p}`' for p in inputs['lookups'])}. "
        f"Memory: `{inputs['memory']['path']}`. The verdict rules are in `jobwatch/postingchecks.py`, and "
        "the counting rules in `jobwatch/evalscore.py`; both docstrings state the readings they rest on.",
        "", "## The challenge set", "",
        f"Skipped ÷ evaluated: {_ratio(counts)}. Target, at least half skipped: {_met(counts)}.",
        f"Escalated {counts['escalated']}, deferred {counts['deferred']}, kept {counts['kept']}. "
        f"False keeps: {_names(challenge['false_keeps'])}. False skips: {_names(challenge['false_skips'])}.",
        "", f"| ID | Posting | Title | Label (the student) | Filter {version} | Agent verdict | Outcome |",
        "|---|---|---|---|---|---|---|"]
    lines += [f"| {i['eval_id']} | {i['board']} {i['key']} | {_cell(i['title'])} | {i['label']} | "
              f"{_cell(i['filter'])} | {i['verdict']} | {i['outcome']} |" for i in challenge["items"]]
    lines += ["", "The agent's reasons:", ""]
    lines += [f"- {i['eval_id']}: {'; '.join(i['reasons']) or 'none'}" for i in challenge["items"]]
    lines += ["", f"The filter alone kept {_names(alone['kept'])}, held {_names(alone['review'])} for review and "
                  f"rejected {_names(alone['rejected'])}; not in the capture: {_names(alone['not in the capture'])}. "
                  f"Labelled skip but kept by the filter: {_names(alone['false_keeps'])}. Labelled keep but "
                  f"rejected by the filter: {_names(alone['false_skips'])}.",
              "", "## The whole live run", "",
              "Every posting the agent holds on the day: each one the capture lists, and each one the memory "
              "lists at its latest capture of a board that the capture does not list.", "",
              "| Postings | Evaluated | Skipped | Escalated | Deferred | Kept | Skipped ÷ evaluated |",
              "|---|---|---|---|---|---|---|"]
    for row in run["rows"] + [dict(run["total"], postings="The whole live run")]:
        lines.append(f"| {row['postings']} | {row['evaluated']} | {row['skipped']} | {row['escalated']} | "
                     f"{row['deferred']} | {row['kept']} | {_ratio(row)} |")
    beyond = run["skipped_beyond_the_filter"]
    lines += ["", f"Target, at least half skipped: {_met(run['total'])}.", "",
              f"Skipped by a check after the filter kept them or held them for review: {len(beyond)}."]
    lines += [f"- {p['board']} {p['key']} {p['title']}: {'; '.join(p['reasons'])}" for p in beyond]
    lines += ["", "Postings in the capture that the agent does not skip, in the filter's rank order:", "",
              "| Rank | Posting | Title | Agent verdict | Reasons |", "|---|---|---|---|---|"]
    lines += [f"| {p['rank']} | {p['board']} {p['key']} | {_cell(p['title'])} | {p['verdict']} | "
              f"{_cell('; '.join(p['reasons']) or 'none')} |" for p in run["not_skipped"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -B -m jobwatch.evalscore",
                                     description="Score the agent's screening verdicts against the labels.")
    for name in ("--labels", "--candidates", "--capture", "--audit", "--memory", "--out"):
        parser.add_argument(name, required=True)
    parser.add_argument("--lookups", action="append", required=True)
    args = parser.parse_args(argv)
    results = score(labels=args.labels, candidates=args.candidates, capture=args.capture, audit=args.audit,
                    lookups=args.lookups, memory=args.memory)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                                      encoding="utf-8")
    (out / "RESULTS.md").write_text(markdown(results), encoding="utf-8")
    counts, total = results["challenge"]["counts"], results["run"]["total"]
    print(f"eval: {_ratio(counts)} skipped; escalated {counts['escalated']}, deferred {counts['deferred']}, "
          f"kept {counts['kept']}; false keeps {len(results['challenge']['false_keeps'])}, "
          f"false skips {len(results['challenge']['false_skips'])}")
    print(f"run: {_ratio(total)} skipped; escalated {total['escalated']}, deferred {total['deferred']}, "
          f"kept {total['kept']}")
    print(f"  written: {out.as_posix()}/results.json, {out.as_posix()}/RESULTS.md")


if __name__ == "__main__":
    main()
