"""The controlled failure, the student's premortem (packet/pre-mortem.md; Phase 2 plan, Task 14).

  python3 -B -m fineprint controlled-failure --run-id ID --posting PATH --reply PATH (--label PATH | --unlabelled)

The premortem predicts that Fine Print "can copy a line about five years of experience word for word
and still wrongly rule Alex out by reading it as a minimum". This command puts one PLANTED reply on
one SYNTHETIC posting through the real code, as fineprint/deliberate.py does for its cases:
- the loop (loop.read_posting), with one model call's budget (deliberate.BUDGET), the call answered
  by the plant's text, and no approval and no lookup;
- the record check (checks.check_record) on each record the plant makes;
- the decision (decide.decide), with Alex's background (persona/alex_background.json), the student's
  field rules (contract/field-rules.json) and the title's ml_or_data_role, as the loop sets it;
- with --label, the scorer (score.score) on this one posting against the committed one-row label
  file, as deliberate scores its cases 3 and 6. With --unlabelled the decision is not scored.

The files:
- the posting: a posting (INTERFACE.md's shape), marked "SYNTHETIC": true;
- the reply: {"PLANTED": true, "reply": {"actions": [...]}}, the shape of a case's plant in
  eval/deliberate/cases.json;
- the label: the label template's columns and exactly one complete, valid row, checked as a run
  checks its labels (labelfile.checked_rows, with labels/schema.json and labels/conventions.json).

What it writes, only inside runs/<ID>/, through the run's write policy (fineprint/run.py):
  controlled-failure.json  the posting's, the reply's and the label's SHA-256, the reading, the
                           quote check, the decision with its reasons and flags, the label row and
                           the scorer's findings
  trace.json               the loop's trace, one event per turn
  SUMMARY.md               what the command prints: whether each quote was found, the decision with
                           its reasons, the flags, and what the scorer reports; every line PLANTED

Nothing here calls Claude or a board: no transport is built, and a lookup in a plant is refused by
the action policy, since no approval is given."""

import json

from fineprint import score
from fineprint.deliberate import BUDGET
from fineprint.labelfile import STATED
from fineprint.loop import ml_or_data_role, read_posting, text_sha256
from fineprint.tools import quoted

SCHEMA = "fineprint-controlled-failure/1"
TRACE_SCHEMA = "fineprint-controlled-failure-trace/1"
RESULT, TRACE, SUMMARY = "controlled-failure.json", "trace.json", "SUMMARY.md"
NOT_SCORED = "not scored"
POSTING_KEYS = ("board", "key", "title", "location", "description", "captured_at")
QUOTE_NOT_FOUND = "quote not found"                  # how checks.check_record's reason for a missing quote starts
SCORE_KEYS = ("misses", "false_exclusions", "unsupported_clearances", "misreads", "misreads_flagged", "abstentions")
NOTE = ("The reply is PLANTED, a fault made to be caught, never Claude's; the posting is SYNTHETIC, not a real job. "
        "Both went through the real loop (one call, answered by the plant), the record check and decide, and, with "
        "a label, the scorer. No model call and no request were made.")


def _one_line(text):
    return " ".join(str(text if text is not None else "").split())


def check_posting(posting):
    """Raises ValueError unless the posting is a JSON object marked "SYNTHETIC": true."""
    if not isinstance(posting, dict) or posting.get("SYNTHETIC") is not True:
        raise ValueError('the posting is not marked "SYNTHETIC": true; the controlled failure runs only on a '
                         'synthetic posting')


def check_plant(planted):
    """Raises ValueError unless the reply is marked "PLANTED": true and holds {"actions": [...]}."""
    if not isinstance(planted, dict) or planted.get("PLANTED") is not True:
        raise ValueError('the reply is not marked "PLANTED": true; the controlled failure runs only a planted reply')
    reply = planted.get("reply")
    if not isinstance(reply, dict) or not isinstance(reply.get("actions"), list):
        raise ValueError('the plant has no reply of the form {"actions": [...]}')


def shown(posting):
    """The posting's own fields, which the loop reads: no marker and no note."""
    return {key: posting.get(key) for key in POSTING_KEYS}


def read(posting, planted, background, *, field_rules):
    """The real loop on the posting, its one model call answered by the PLANTED reply's text."""
    text = json.dumps(planted["reply"])
    return read_posting(shown(posting), background, lambda system, user: text, approval=None, budget=BUDGET,
                        lookup=None, field_rules=field_rules)


def quote_check(reading):
    """One entry per record in the plant, in order: whether the record check found its quote, and what
    the check said. A record refused before the check (malformed, already resolved, past the actions
    limit) or not run (after an action that ended the loop) was not checked."""
    entries = []
    for event in reading.get("trace") or ():
        checks = {check["action"]: check for check in event.get("checks") or ()}
        refusals = {refusal["action"]: refusal for refusal in event.get("refusals") or ()
                    if refusal.get("action") is not None}
        not_run = set(event.get("not_run") or ())
        for index, action in enumerate(event.get("actions") or (), start=1):
            if not isinstance(action, dict) or action.get("kind") != "record":
                continue
            entry = {"turn": event.get("turn"), "action": index, "category": action.get("category"),
                     "quote": action.get("quote"), "source_field": action.get("source_field")}
            check = checks.get(index)
            if check is not None:
                found = not any(reason.startswith(QUOTE_NOT_FOUND) for reason in check["reasons"])
                entry.update(checked=True, found=found, passed=check["ok"], reasons=list(check["reasons"]),
                             flags=list(check["flags"]))
            else:
                refusal = refusals.get(index)
                if refusal is not None:
                    why = [f"{refusal['rule']}: {'; '.join(refusal['reasons'])}"]
                else:
                    why = ["not run: an earlier action in the reply ended the loop" if index in not_run else "not run"]
                entry.update(checked=False, found=None, passed=False, reasons=why, flags=[])
            entries.append(entry)
    return entries


def _findings(found):
    """What the scorer reports on the posting, in words: agreement first, then rule 10's lines, then
    what it reports beside the bar (misreads, and abstentions where the label states a requirement)."""
    said = []
    if found["excluded"]:
        said.append("the label says needs a person, so rule 10 leaves the posting out of the agreement count")
    elif found["agreed"]:
        said.append(f"the decision agrees with the label ({found['label_decision']})")
    said += [f"a miss (label {miss['label']}, Fine Print {miss['fine_print'] or 'did not read it'})"
             for miss in found["misses"]]
    said += ["a false exclusion (label worth a look, Fine Print ruled out)" for _ in found["false_exclusions"]]
    clearances = found["unsupported_clearances"]
    said += ["an unsupported clearance (label ruled out, Fine Print worth a look)" for _ in clearances["postings"]]
    said += [f"an unsupported clearance of {r['category']} (label {r['label_strength']}, Alex does not meet it; "
             f"{'recorded' if r['recorded'] else 'not recorded'} by the reply)" for r in clearances["requirements"]]
    said += [f"a misread of {m['category']} (recorded {m['recorded']}, label {m['label']})" for m in found["misreads"]]
    said += [f"a misread of {m['category']} with rule 3's flag, counted apart (recorded {m['recorded']}, label "
             f"{m['label']})" for m in found["misreads_flagged"]]
    said += [f"an abstention on {a['category']} where the label says {a['label_strength']}"
             for a in found["abstentions"] if a["label_strength"] in STATED]
    return said


def score_against(label_id, label, reading):
    """{"score", "findings"}: the scorer (score.score) on this one posting against the committed label
    row, as deliberate scores its cases 3 and 6. Only what concerns one posting is kept: rule 10's
    bar (27 of 30) and its other lines are about a whole run."""
    entry = {"label_id": label_id, "exit": reading["exit"], "decision": reading["decision"],
             "resolved": reading["resolved"]}
    result = score.score({"results": [entry]}, {label_id: label}, {"items": [{"label_id": label_id}]})
    found = {"label_id": label_id, "label_decision": label["decision"],
             "fine_print": (reading.get("decision") or {}).get("outcome"),
             "excluded": bool(result["excluded"]), "agreed": bool(result["agreed"]),
             **{key: result[key] for key in SCORE_KEYS}}
    return {"score": found, "findings": _findings(found)}


def document(run_id, *, inputs, posting, reading, label, scored):
    """controlled-failure.json. inputs: {"posting", "reply"}: {"path", "sha256"}, and "label": the same
    with "label_id", or None; label: the checked label row or None; scored: score_against's or None."""
    own = shown(posting)
    return {"schema": SCHEMA, "PLANTED": True, "SYNTHETIC": True, "note": NOTE, "run_id": run_id, "inputs": inputs,
            "posting": {**{key: own[key] for key in ("board", "key", "title", "location", "captured_at")},
                        "text_sha256": text_sha256(own)},
            "ml_or_data_role": ml_or_data_role(own["title"]), "budget": dict(BUDGET),
            "reading": {key: reading[key] for key in ("exit", "reason", "turns", "resolved", "unresolved", "refusals")},
            "quote_check": quote_check(reading), "decision": reading["decision"],
            "scored": scored is not None, "label": label,
            "score": None if scored is None else scored["score"],
            "findings": None if scored is None else scored["findings"]}


def trace_document(run_id, posting, reading):
    """trace.json: the loop's trace (loop.read_posting), one event per turn."""
    return {"schema": TRACE_SCHEMA, "PLANTED": True, "SYNTHETIC": True, "run_id": run_id,
            "note": "The loop's trace, one event per turn; its one call was answered by the PLANTED reply.",
            "posting": {"board": posting.get("board"), "key": posting.get("key")}, "trace": reading["trace"]}


def _quote_words(check):
    quote = quoted(check["quote"], None)
    if not check["checked"]:
        return (f"not checked: the record quoting {quote} was refused before the record check "
                f"({'; '.join(check['reasons'])}).")
    field = check["source_field"]
    words = (f"found: {quote} is in the posting's {field}" if check["found"]
             else f"NOT found: {quote} is not in the posting's {field}")
    if not check["passed"]:
        return f"{words}; the record check refused the record: {'; '.join(check['reasons'])}."
    flags = ", ".join(quoted(flag, None) for flag in check["flags"])
    with_flags = f", with the flag{'' if len(check['flags']) == 1 else 's'} {flags}" if flags else ""
    return f"{words}, and the record check passed the record{with_flags}."


def summary(doc):
    """SUMMARY.md, which the command also prints: every line starts PLANTED, each its own paragraph."""
    inputs, posting, reading, decision = doc["inputs"], doc["posting"], doc["reading"], doc["decision"]
    folder = f"runs/{doc['run_id']}"
    through = "the record check, decide and the scorer" if doc["scored"] else "the record check and decide"
    lines = [f"PLANTED Controlled failure, run {doc['run_id']}: a PLANTED reply on a SYNTHETIC posting, through the "
             f"real loop (one call, answered by the plant: no model call, no request), {through}.",
             f"PLANTED Posting: {inputs['posting']['path']}, SYNTHETIC: {posting['board']} {posting['key']}, "
             f"{quoted(posting['title'], None)}; SHA-256 {inputs['posting']['sha256']}.",
             f"PLANTED Reply: {inputs['reply']['path']}, PLANTED; SHA-256 {inputs['reply']['sha256']}."]
    lines += ([f"PLANTED Quote check, {check['category']}: {_quote_words(check)}" for check in doc["quote_check"]]
              or ["PLANTED Quote check: the reply makes no record, so no quote was checked."])
    calls = reading["turns"]
    lines.append(f"PLANTED Decision: {decision['outcome']} (the loop ended {reading['exit']} after {calls} "
                 f"call{'' if calls == 1 else 's'}: {reading['reason']}).")
    lines += [f"PLANTED Reason: {reason}" for reason in decision["reasons"]]
    lines += [f"PLANTED Flag: {flag}" for flag in decision["flags"]] or ["PLANTED Flags: none."]
    if doc["scored"]:
        label = inputs["label"]
        lines.append(f"PLANTED Scorer, against label {label['label_id']} in {label['path']} (SHA-256 "
                     f"{label['sha256']}; the label says {doc['label']['decision']}): {'; '.join(doc['findings'])}.")
    else:
        lines.append(f"PLANTED Scorer: {NOT_SCORED} (--unlabelled: no label was given).")
    lines.append(f"PLANTED Evidence: {folder}/{SUMMARY}, {folder}/{RESULT}, {folder}/{TRACE}.")
    return "\n\n".join(_one_line(line) for line in lines) + "\n"
