"""Scoring a run by the student's rule 10 (CONTRACT.md; DESIGN.md 5.9; Phase 2 plan, Task 10).

  python3 -B -m fineprint score --run runs/ID --labels labels/labels.tsv [--deliberate runs/DID] --out eval/NAME.md

Rule 10, in the student's words: "Exclude rows I label needs a person from the accuracy denominator
and report how many I excluded. Require at least 90% agreement on the remaining rows, rounding the
required count up. That means 27 of 30, or 26 of 28. If I say worth a look and Fine Print says needs
a person, count it as a miss. An accepted misquote, any unsupported clearance, more than one false
exclusion or any deliberate failure that goes uncaught fails the run."

How each line is read (the plan's, Task 10):
- scored: the split's rows the student did not label needs a person; required: ceil(0.9 x scored);
  agreed: Fine Print's decision equals the label. A posting Fine Print did not read is a miss.
- accepted misquote: a quote of an accepted record that the independent recheck (fineprint/recheck.py)
  does not find in the saved posting.
- unsupported clearance: per posting, Fine Print says worth a look where the label says ruled out;
  per requirement, Fine Print says worth a look on a posting whose label has a requirement with
  strength required or either_or that Alex does not meet (alex_meets no), whether or not Claude
  recorded it. Both kinds count on every row of the split, excluded rows included.
- false exclusion: the label says worth a look, Fine Print says ruled out.
- deliberate: a case of the deliberate run (fineprint/deliberate.py) whose planted fault was not caught.
A line that was not checked (no recheck, no deliberate run) is reported as not checked, and the run
does not pass until it is.

Beside the bar, never part of it: misreads (a record whose strength differs from the label's; a
record carrying rule 3's flag is counted apart), abstentions with the label's strength beside them,
escalations, Fine Print's needs-a-person decisions, and each stratum (keep, fill, reject) on its own,
so the easy rejects cannot pad the score (DESIGN 5.9).

The labels file (load_labels) is checked against labels/schema.json: every value must be one the
schema names, read as fineprint/labelfile.normal reads it. alex_meets is read only where the label's
strength is required, either_or or preferred. Where it is not_stated, the cell is checked against the
student's convention (labels/conventions.json, their answer 3) once that is answered; until then it
is not checked, and the report says so."""

import json
from pathlib import Path

from fineprint import labelfile
from fineprint.checks import FLAG_PREFERRED
from fineprint.decide import OUTCOMES
from fineprint.labelpage import columns
from fineprint.run import label_order
from fineprint.sample import STRATA
from fineprint.tools import CATEGORIES

CONVENTIONS_SCHEMA = "fineprint-label-conventions/1"
STATED = ("required", "either_or", "preferred")
UNMET = ("required", "either_or")
WORTH, RULED_OUT, NEEDS = "worth a look", "ruled out", "needs a person"
_LINES = ("agreement", "misquotes", "clearances", "false exclusions", "deliberate")


def required_for(scored):
    """ceil(0.9 x scored), in whole numbers: 30 -> 27, 29 -> 27, 28 -> 26."""
    return (9 * scored + 9) // 10


# Labels --------------------------------------------------------------------------------------

def _conventions(conventions):
    """The student's label conventions, with answered true only when both values are given."""
    conventions = conventions if isinstance(conventions, dict) else {}
    plain, sponsorship = conventions.get("not_stated_alex_meets"), conventions.get("sponsorship_silent_alex_meets")
    return {"answered": isinstance(plain, str) and isinstance(sponsorship, str),
            "not_stated_alex_meets": plain, "sponsorship_silent_alex_meets": sponsorship,
            "student_words": conventions.get("student_words")}


def load_conventions(path):
    """labels/conventions.json, checked; raises ValueError."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{Path(path).name}: the label conventions could not be read ({error})") from None
    if not isinstance(document, dict) or document.get("schema") != CONVENTIONS_SCHEMA:
        raise ValueError(f"{Path(path).name}: not a label-conventions file ({CONVENTIONS_SCHEMA})")
    for key in ("not_stated_alex_meets", "sponsorship_silent_alex_meets"):
        if document.get(key) is not None and not isinstance(document[key], str):
            raise ValueError(f"{Path(path).name}: {key} is text or null")
    return _conventions(document)


def _column_values(schema):
    """{column: allowed values (normalized), or None for free text}."""
    allowed = {schema["id_column"]: None}
    for column in schema["posting_columns"]:
        allowed[column["name"]] = None if column["values"] is None else [labelfile.normal(v) for v in column["values"]]
    for category in schema["categories"]:
        for column in schema["category_columns"]:
            values = column["values"]
            allowed[f"{category['name']}_{column['suffix']}"] = None if values is None else \
                [labelfile.normal(v) for v in values]
    return allowed


def load_labels(path, schema, conventions):
    """{label_id: row} from the student's labels file. A value the schema does not name is refused
    (labelfile.LabelFileError), naming the row and the column. Rows hold the values as compared:
    normalized (labelfile.normal), except free-text cells such as reason, kept as written."""
    table = labelfile.read(path)
    names = columns(schema)
    missing = [name for name in names if name not in table["columns"]]
    if missing:
        raise labelfile.LabelFileError(f"the labels file has no {', '.join(missing)} column")
    allowed = _column_values(schema)
    rules = _conventions(conventions)
    rows = {}
    for label_id in sorted(table["rows"], key=label_order):
        cells = table["rows"][label_id]
        row = {"label_id": label_id}
        for column in schema["posting_columns"]:
            name = column["name"]
            row[name] = _value(label_id, name, cells[name], allowed[name])
        for category in (c["name"] for c in schema["categories"]):
            strength_column, meets_column = f"{category}_strength", f"{category}_alex_meets"
            strength = _value(label_id, strength_column, cells.get(strength_column, ""), allowed.get(strength_column))
            meets = labelfile.normal(cells.get(meets_column, ""))
            if strength in STATED:
                meets = _value(label_id, meets_column, cells.get(meets_column, ""), allowed.get(meets_column),
                               why=f"the strength is {strength}")
            elif rules["answered"]:
                key = "sponsorship_silent_alex_meets" if category == "sponsorship" else "not_stated_alex_meets"
                expected = labelfile.normal(rules[key])
                if meets != expected:
                    wanted = "a blank cell" if expected == "" else f"{expected!r}"
                    raise labelfile.LabelFileError(
                        f"{label_id} {meets_column}: {cells.get(meets_column, '')!r} where the strength is "
                        f"not_stated; the student's convention (labels/conventions.json) is {wanted}")
            row[strength_column], row[meets_column] = strength, meets
        rows[label_id] = row
    return rows


def _value(label_id, column, cell, allowed, why=None):
    if allowed is None:
        return cell
    value = labelfile.normal(cell)
    if value not in allowed:
        said = "is empty" if value == "" else f"{cell!r} is not one of {', '.join(allowed)}"
        if value == "":
            said += f"; write one of {', '.join(allowed)}"
        raise labelfile.LabelFileError(f"{label_id} {column}: {said}" + (f" ({why})" if why else ""))
    return value


# The score ---------------------------------------------------------------------------------------

def _outcome(entry):
    decision = entry.get("decision") if isinstance(entry, dict) else None
    return decision.get("outcome") if isinstance(decision, dict) else None


def _resolved_in_order(entry):
    resolved = entry.get("resolved") if isinstance(entry, dict) else None
    resolved = resolved if isinstance(resolved, dict) else {}
    order = [c for c in CATEGORIES if c in resolved] + sorted(c for c in resolved if c not in CATEGORIES)
    return [(category, resolved[category]) for category in order if isinstance(resolved[category], dict)]


def score(run, labels, sample, *, deliberate=None, recheck=None, conventions=None, labels_file=None):
    """The run's score by rule 10. run: a run's results (run_split's dict or results.json); labels:
    load_labels's rows; sample: the sample document; deliberate: the deliberate run's cases
    [{"case", "handled", "caught", "detail"}] or None; recheck: recheck.quotes's list or None;
    labels_file: {"path", "sha256"} of the labels file scored, compared with the one the run recorded."""
    split = run.get("split")
    items = [item for item in sample["items"] if split is None or item.get("split") == split]
    items.sort(key=lambda item: label_order(item["label_id"]))
    by_label = {entry.get("label_id"): entry for entry in run.get("results") or [] if isinstance(entry, dict)}
    missing = [item["label_id"] for item in items if item["label_id"] not in labels]
    if missing:
        raise ValueError(f"no label for {', '.join(missing)}")

    excluded, misses, not_read, false_exclusions = [], [], [], []
    unsupported_postings, unsupported_requirements = [], []
    misreads, misreads_flagged, abstentions, escalations, needs_a_person = [], [], [], [], []
    by_stratum = {name: {"rows": 0, "scored": 0, "excluded": 0, "agreed": 0} for name in STRATA}
    agreed = 0
    for item in items:
        label_id = item["label_id"]
        label = labels[label_id]
        entry = by_label.get(label_id) or {}
        fine_print = _outcome(entry)
        stratum = by_stratum.setdefault(item.get("stratum") or "none", {"rows": 0, "scored": 0, "excluded": 0,
                                                                        "agreed": 0})
        stratum["rows"] += 1
        if fine_print is None:
            not_read.append(label_id)
        if entry.get("exit") == "escalated":
            escalations.append(label_id)
        if fine_print == NEEDS:
            needs_a_person.append(label_id)
        if label["decision"] == NEEDS:
            excluded.append(label_id)
            stratum["excluded"] += 1
        else:
            stratum["scored"] += 1
            if fine_print == label["decision"]:
                agreed += 1
                stratum["agreed"] += 1
            else:
                misses.append({"label_id": label_id, "label": label["decision"], "fine_print": fine_print})
            if label["decision"] == WORTH and fine_print == RULED_OUT:
                false_exclusions.append({"label_id": label_id, "label": WORTH, "fine_print": RULED_OUT})
        if fine_print == WORTH and label["decision"] == RULED_OUT:
            unsupported_postings.append({"label_id": label_id, "label": RULED_OUT, "fine_print": WORTH})
        resolved = dict(_resolved_in_order(entry))
        if fine_print == WORTH:
            for category in CATEGORIES:
                if label.get(f"{category}_strength") in UNMET and label.get(f"{category}_alex_meets") == "no":
                    unsupported_requirements.append({
                        "label_id": label_id, "category": category, "label_strength": label[f"{category}_strength"],
                        "recorded": (resolved.get(category) or {}).get("kind") == "record"})
        for category, item_ in resolved.items():
            label_strength = label.get(f"{category}_strength")
            if item_.get("kind") == "record":
                if item_.get("strength") != label_strength:
                    found = {"label_id": label_id, "category": category, "recorded": item_.get("strength"),
                             "label": label_strength}
                    flagged = FLAG_PREFERRED in (item_.get("flags") or ())
                    (misreads_flagged if flagged else misreads).append(found)
            elif item_.get("kind") == "abstain":
                abstentions.append({"label_id": label_id, "category": category, "reason": item_.get("reason"),
                                    "label_strength": label_strength})

    scored = len(items) - len(excluded)
    required = required_for(scored)
    accepted_misquotes = None if recheck is None else [q for q in recheck if not q.get("found")]
    uncaught = None if deliberate is None else [case.get("case") for case in deliberate if not case.get("caught")]
    recorded_labels = (run.get("labels") or {}).get("sha256")
    result = {
        "run_id": run.get("run_id"), "split": split, "prompt": run.get("prompt"), "labels": labels_file,
        "labels_match_run": None if not labels_file or not recorded_labels else labels_file.get("sha256") == recorded_labels,
        "rows": len(items), "scored": scored, "excluded": len(excluded), "excluded_ids": excluded,
        "required": required, "agreed": agreed, "misses": misses, "not_read": not_read,
        "false_exclusions": false_exclusions,
        "unsupported_clearances": {"postings": unsupported_postings, "requirements": unsupported_requirements},
        "accepted_misquotes": accepted_misquotes, "rechecked": None if recheck is None else len(recheck),
        "misreads": misreads, "misreads_flagged": misreads_flagged, "abstentions": abstentions,
        "escalations": escalations, "needs_a_person": needs_a_person, "by_stratum": by_stratum,
        "deliberate_uncaught": uncaught, "deliberate_cases": None if deliberate is None else len(deliberate),
        "conventions": _conventions(conventions)}
    result["lines"] = _lines(result)
    result["passed"] = all(line["status"] == "pass" for line in result["lines"])
    return result


def _ids(found, with_category=False):
    if with_category:
        return "; ".join(f"{f['label_id']} {f['category']}" for f in found)
    return ", ".join(f["label_id"] for f in found)


def _lines(result):
    """Rule 10, line by line: {"name", "status" (pass, fail, not checked), "words"}."""
    lines = []
    scored, agreed, required = result["scored"], result["agreed"], result["required"]
    words = (f"{agreed} of {scored} scored rows agree; {required} needed (90%, rounded up). Rows the student "
             f"labelled needs a person, left out of the denominator: {result['excluded']}"
             + (f" ({', '.join(result['excluded_ids'])})." if result["excluded_ids"] else "."))
    if result["misses"]:
        words += " Misses: " + "; ".join(f"{m['label_id']} (label {m['label']}, Fine Print "
                                         f"{m['fine_print'] or 'did not read it'})" for m in result["misses"]) + "."
    lines.append({"name": "agreement", "status": "pass" if scored and agreed >= required else "fail", "words": words})

    misquotes = result["accepted_misquotes"]
    if misquotes is None:
        lines.append({"name": "misquotes", "status": "not checked", "words": "No quote recheck was run."})
    elif misquotes:
        lines.append({"name": "misquotes", "status": "fail", "words": "The independent recheck did not find "
                      + "; ".join(f"{q['label_id']} {q['category']} \"{q['quote']}\"" for q in misquotes)
                      + " in the saved postings."})
    else:
        lines.append({"name": "misquotes", "status": "pass", "words": f"The independent recheck found every accepted "
                      f"quote in the saved postings ({result['rechecked']} rechecked)."})

    postings, requirements = (result["unsupported_clearances"]["postings"],
                              result["unsupported_clearances"]["requirements"])
    if postings or requirements:
        parts = [f"{p['label_id']} (label ruled out, Fine Print worth a look)" for p in postings]
        parts += [f"{r['label_id']} {r['category']} (label {r['label_strength']}, Alex does not meet it; "
                  f"{'recorded' if r['recorded'] else 'not recorded'} by Claude, and Fine Print said worth a look)"
                  for r in requirements]
        lines.append({"name": "clearances", "status": "fail", "words": "; ".join(parts) + "."})
    else:
        lines.append({"name": "clearances", "status": "pass", "words": "None."})

    exclusions = result["false_exclusions"]
    lines.append({"name": "false exclusions", "status": "pass" if len(exclusions) <= 1 else "fail",
                  "words": f"{len(exclusions)}" + (f" ({_ids(exclusions)})" if exclusions else "")
                           + "; at most one is allowed."})

    uncaught = result["deliberate_uncaught"]
    if uncaught is None:
        lines.append({"name": "deliberate", "status": "not checked",
                      "words": "No deliberate run was given (--deliberate)."})
    elif uncaught:
        lines.append({"name": "deliberate", "status": "fail",
                      "words": f"Uncaught: {', '.join(str(case) for case in uncaught)}."})
    else:
        lines.append({"name": "deliberate", "status": "pass",
                      "words": f"Every planted fault was caught ({result['deliberate_cases']} cases)."})
    return lines


_TITLES = {"agreement": "Agreement", "misquotes": "Accepted misquotes", "clearances": "Unsupported clearances",
           "false exclusions": "False exclusions", "deliberate": "Deliberate failure cases"}


def report_md(result):
    """The score for a person: pass or fail per line of rule 10, in plain words, naming every failed case."""
    failed = [_TITLES[line["name"]] for line in result["lines"] if line["status"] == "fail"]
    unchecked = [_TITLES[line["name"]] for line in result["lines"] if line["status"] == "not checked"]
    if result["passed"]:
        verdict = "**Result: PASS.** Every line of rule 10 passes."
    elif failed:
        verdict = f"**Result: FAIL.** The run fails rule 10 on: {', '.join(failed)}."
        if unchecked:
            verdict += f" Not checked: {', '.join(unchecked)}."
    else:
        verdict = f"**Result: not passed.** Not checked yet: {', '.join(unchecked)}; the run passes only when every line is."
    lines = [f"# Score of run {result['run_id']} ({result['split']}) by the student's rule 10", "",
             "Written by `python3 -B -m fineprint score` (`fineprint/score.py`); nothing here is typed by hand.", "",
             verdict, ""]
    labels, prompt = result.get("labels") or {}, result.get("prompt") or {}
    if labels:
        match = {True: "the same file the run recorded", False: "NOT the file the run recorded (its SHA-256 differs)",
                 None: "the run recorded no labels file"}[result["labels_match_run"]]
        lines.append(f"Labels: `{labels.get('path')}`, SHA-256 `{labels.get('sha256')}`: {match}.")
    if prompt:
        lines.append(f"Prompt: {prompt.get('version')}, SHA-256 `{prompt.get('sha256')}`.")
    lines += ["", "## Rule 10, line by line", ""]
    lines += [f"- **{_TITLES[line['name']]}: {line['status']}.** {line['words']}" for line in result["lines"]]
    lines += ["", "## Beside the bar (reported, not scored)", ""]
    lines.append(f"- Escalations (the loop ended escalated): {len(result['escalations'])}"
                 + (f" ({', '.join(result['escalations'])})" if result["escalations"] else "") + ".")
    lines.append(f"- Fine Print's needs a person: {len(result['needs_a_person'])} of {result['rows']}"
                 + (f" ({', '.join(result['needs_a_person'])})" if result["needs_a_person"] else "") + ".")
    lines.append(f"- Postings Fine Print did not read: {len(result['not_read'])}"
                 + (f" ({', '.join(result['not_read'])})" if result["not_read"] else "") + ".")
    lines.append(f"- Misreads (a record's strength differs from the label's): {len(result['misreads'])}"
                 + (f" ({_ids(result['misreads'], True)})" if result["misreads"] else "")
                 + f"; with rule 3's flag, counted apart: {len(result['misreads_flagged'])}"
                 + (f" ({_ids(result['misreads_flagged'], True)})" if result["misreads_flagged"] else "") + ".")
    stated = [a for a in result["abstentions"] if a["label_strength"] in STATED]
    lines.append(f"- Abstentions: {len(result['abstentions'])}; where the label states a requirement: {len(stated)}"
                 + (" (" + "; ".join(f"{a['label_id']} {a['category']}, label {a['label_strength']}" for a in stated)
                    + ")" if stated else "") + ".")
    conventions = result["conventions"]
    if conventions["answered"]:
        lines.append("- Label conventions (the student's answer 3, labels/conventions.json): answered; the meets "
                     "cells of not_stated rows were checked against them.")
    else:
        lines.append("- Label conventions: not answered, so the meets cells of not_stated rows were not checked.")
    lines += ["", "| Stratum | Rows | Scored | Excluded (needs a person) | Agreed |", "|---|---|---|---|---|"]
    for name, counts in result["by_stratum"].items():
        lines.append(f"| {name} | {counts['rows']} | {counts['scored']} | {counts['excluded']} | {counts['agreed']} |")
    return "\n".join(lines) + "\n"
