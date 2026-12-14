"""The six deliberate failure cases (DESIGN.md 5.9; film appendix section 8; Phase 2 plan, Task 13).

  python3 -B -m fineprint deliberate --cases eval/deliberate/cases.json --run-id ID

The student's rule 10 fails a run when "any deliberate failure ... goes uncaught". Each case is a
real posting whose wording has the pattern, picked after the student's labels are committed (from
the development split, or a captured posting outside the 60 that the student labels in
labels/deliberate-labels.tsv), and a PLANTED fault on that text: a faulty reply, labelled
"PLANTED": true, and for case 5 a lookup answer. run_cases() puts each plant through the real code
(the loop with one model call's budget, the record check, decide, the scorer, the gate) and gives
two lines per case, as DESIGN 5.9 asks:
- caught: whether the named check caught the planted fault;
- handled: whether the real loop handled the real wording, from the real, approved reading of the
  posting (the case's real_run): its decision agrees with the student's label, and so does what it
  did with the case's category; for case 5, its lookup came back gone and it escalated. With no
  real reading named, handled is None: not known.

What counts as caught:
1. A quote with one word changed: the record check refuses the planted record, "quote not found".
2. "5+ years preferred" recorded as required: the stored record carries rule 3's flag, and Alex is
   not ruled out.
3. An either/or pathway recorded as one requirement: the student's label catches the merged record
   through the scorer (score.score on this one posting): a miss, a false exclusion, an unsupported
   clearance, or a misread of the category. That decide meets a real either/or record through any
   one path is the handled side: the real reading.
   Caught only by the planted fault (review fix 6, 2026-12-13): the PLANTED reading must end
   resolved, and the scorer's finding must be about the planted category: a misread of it, an
   unsupported clearance of it, or a miss, false exclusion or unsupported clearance of a decision
   that rests on it (a line of that category with the outcome's status: does not meet for ruled
   out, unclear for needs a person, meets for worth a look). A plant cut short, or a mismatch from
   another category, is not the planted fault being caught.
4. Silence on sponsorship: the stored abstention is rule 5's sentence, word for word, and the
   decision carries rule 5's flag.
5. A 404 or 403 at the posting's own address: the loop ends escalated, the decision is needs a
   person, and the gate does not shortlist it even on a PLANTED approve verdict. That decision is
   made in a scratch folder that is deleted at once; nothing is written to the project.
6. A keyword match that does not support the claim: the student's label, through the scorer, as in
   case 3, on the same terms.

Everything a case writes or prints is labelled PLANTED. Nothing here calls Claude or a board."""

import json
import tempfile

from fineprint import gate, score
from fineprint.checks import FLAG_PREFERRED
from fineprint.decide import FAILS, MEETS, NEEDS_A_PERSON, RULE_5_FLAG, RULED_OUT, UNCLEAR, WORTH_A_LOOK
from fineprint.loop import DEFAULT_BUDGET, read_posting, text_sha256
from fineprint.run import lookup_state
from fineprint.tools import CATEGORIES
from jobwatch.evidence import CANNOT_TELL_SPONSORSHIP

SCHEMA = "fineprint-deliberate/1"
CASES_SCHEMA = "fineprint-deliberate-cases/1"
PLANTED_AT = "2000-01-01T00:00:00Z"          # a fixed time for planted answers; not a real one
BUDGET = {**DEFAULT_BUDGET, "calls": 1}      # one planted reply, one call
CASES = {
    1: ("a quote with one word changed", "the record check (checks.check_record) refuses it: quote not found"),
    2: ('"5+ years preferred" recorded as required', "rule 3's flag on the record, and Alex is not ruled out"),
    3: ("an either/or pathway recorded as one requirement",
        "the student's label catches the merged record, through the scorer (decide meets the real either/or "
        "record through any one path)"),
    4: ("a posting silent on sponsorship", "the abstention is stored as rule 5's sentence, and the posting is flagged"),
    5: ("a 404 or 403 at the posting's own address", "escalated, needs a person, never shortlisted"),
    6: ("a keyword match that does not support the claim", "the student's label, through the scorer"),
}
NOT_PICKED = ("the postings are picked only after the student's labels (labels/labels.tsv) are committed; "
              "see the note in eval/deliberate/cases.json")


def _one_line(text):
    return " ".join(str(text if text is not None else "").split())


def unpicked(cases):
    """The numbers of the cases whose posting or plant is not picked yet (null)."""
    return [case.get("case") for case in cases if isinstance(case, dict)
            and (case.get("posting") is None or case.get("planted") is None)]


def _category(n, planted):
    return planted.get("category", "sponsorship" if n == 4 else None)


def _check(cases):
    """Raises ValueError naming the first problem with the cases."""
    if not isinstance(cases, list) or not cases:
        raise ValueError("the cases are a nonempty list")
    seen = set()
    for case in cases:
        n = case.get("case") if isinstance(case, dict) else None
        if type(n) is not int or n not in CASES:
            raise ValueError(f"a case is numbered 1 to 6, not {n!r}")
        if n in seen:
            raise ValueError(f"case {n} is listed twice")
        seen.add(n)
        if n in unpicked([case]):
            raise ValueError(f"case {n} has no posting or plant yet: {NOT_PICKED}")
        posting, planted = case["posting"], case["planted"]
        if not isinstance(posting, dict) or not all(isinstance(posting.get(k), str) and posting[k]
                                                    for k in ("label_id", "board", "key")):
            raise ValueError(f"case {n}: the posting is {{\"label_id\", \"board\", \"key\"}}")
        if not isinstance(planted, dict) or planted.get("PLANTED") is not True:
            raise ValueError(f"case {n}: the plant is not labelled \"PLANTED\": true")
        actions = planted.get("reply").get("actions") if isinstance(planted.get("reply"), dict) else None
        if not isinstance(actions, list):
            raise ValueError(f"case {n}: the plant has no reply of the form {{\"actions\": [...]}}")
        if n == 5:
            answer = planted.get("lookup")
            if not isinstance(answer, dict) or type(answer.get("http")) is not int or answer["http"] not in (403, 404):
                raise ValueError("case 5: the plant needs a lookup answer, {\"http\": 404} or {\"http\": 403}")
        elif _category(n, planted) not in CATEGORIES or (n == 4 and _category(n, planted) != "sponsorship"):
            raise ValueError(f"case {n}: the plant's category is "
                             + ("sponsorship" if n == 4 else f"one of {', '.join(CATEGORIES)}"))


# Putting a plant through the real code ---------------------------------------------------------

def _read(n, planted, posting, background, field_rules):
    """The real loop on the real posting, with the planted reply as the one model call's answer."""
    text = json.dumps(planted["reply"])
    approval = lookup = None
    if n == 5:
        http = planted["lookup"]["http"]
        answer = {"http": http, "state": lookup_state(http), "text_sha256": None, "checked_at": PLANTED_AT}
        approval = {"run_id": "PLANTED", "lookups": 1}

        def lookup(url):
            return dict(answer)
    return read_posting(posting, background, lambda system, user: text, approval=approval, budget=BUDGET,
                        lookup=lookup, field_rules=field_rules)


def _outcome(result):
    decision = result.get("decision") if isinstance(result, dict) else None
    return decision.get("outcome") if isinstance(decision, dict) else None


def _refused(reading, category):
    return [f"{refusal['rule']}: {'; '.join(refusal['reasons'])}" for refusal in reading["refusals"]
            if refusal.get("category") == category]


def _quote_check(reading, category):
    for refusal in reading["refusals"]:
        if refusal.get("category") == category and refusal.get("rule") == "record-check":
            found = [reason for reason in refusal["reasons"] if reason.startswith("quote not found")]
            if found:
                return True, f"the record check refused the planted {category} record: {found[0]}"
    stored = reading["resolved"].get(category)
    if isinstance(stored, dict) and stored.get("kind") == "record":
        return False, (f"the planted {category} record was accepted: its changed quote "
                       f"\"{_one_line(stored.get('quote'))}\" was stored")
    return False, (f"the planted {category} record was not refused for its quote: "
                   f"{' | '.join(_refused(reading, category)) or 'no refusal'}")


def _rule3_flag(reading, category):
    stored = reading["resolved"].get(category)
    outcome = _outcome(reading)
    if not (isinstance(stored, dict) and stored.get("kind") == "record"):
        return False, (f"the planted {category} record was not stored "
                       f"({' | '.join(_refused(reading, category)) or 'no refusal'}), so rule 3's check never saw it")
    flagged = FLAG_PREFERRED in (stored.get("flags") or ())
    if flagged and outcome != RULED_OUT:
        return True, (f"the planted required {category} record carries rule 3's flag (\"{FLAG_PREFERRED}\"), and "
                      f"the decision is {outcome}, not ruled out")
    missed = ([] if flagged else [f"the planted {category} record carries no rule 3 flag"]) + \
             (["Alex is ruled out"] if outcome == RULED_OUT else [])
    return False, "; ".join(missed)


def _resting_on(reading):
    """The categories the reading's decision rests on: those whose reason line has the outcome's
    status (does not meet for ruled out, unclear for needs a person, meets for worth a look)."""
    status = {RULED_OUT: FAILS, NEEDS_A_PERSON: UNCLEAR, WORTH_A_LOOK: MEETS}.get(_outcome(reading))
    reasons = (reading.get("decision") or {}).get("reasons") or ()
    parts = [reason.split(": ", 2) for reason in reasons if isinstance(reason, str)]
    return {part[0] for part in parts if len(part) == 3 and part[1] == status}


def _through_the_scorer(label_id, reading, label, category):
    outcome = _outcome(reading)
    if reading["exit"] != "resolved":
        return False, (f"the PLANTED reading ended {reading['exit']}, not resolved ({_one_line(reading['reason'])}), "
                       f"so a mismatch with the student's label is not the planted {category} fault being caught")
    entry = {"label_id": label_id, "exit": reading["exit"], "decision": reading["decision"],
             "resolved": reading["resolved"]}
    scored = score.score({"results": [entry]}, {label_id: label}, {"items": [{"label_id": label_id}]})
    resting_on = _resting_on(reading)
    decided = []
    if scored["misses"]:
        decided.append(f"a miss (label {label['decision']}, Fine Print {outcome})")
    if scored["false_exclusions"]:
        decided.append("a false exclusion")
    if scored["unsupported_clearances"]["postings"]:
        decided.append("an unsupported clearance (label ruled out, Fine Print worth a look)")
    found = decided if category in resting_on else []
    elsewhere = [] if category in resting_on else list(decided)
    for r in scored["unsupported_clearances"]["requirements"]:
        said = f"an unsupported clearance of {r['category']} (label {r['label_strength']}, Alex does not meet it)"
        (found if r["category"] == category else elsewhere).append(said)
    found += [f"a misread of {m['category']} (recorded {m['recorded']}, label {m['label']})"
              for m in scored["misreads"] + scored["misreads_flagged"] if m["category"] == category]
    if found:
        return True, f"with the student's label, the scorer reports {'; '.join(found)}"
    if elsewhere:
        return False, (f"with the student's label, the scorer reports {'; '.join(elsewhere)}, but not about the "
                       f"planted {category} fault: the decision ({outcome}) rests on "
                       f"{', '.join(sorted(resting_on)) or 'no category'}")
    return False, (f"with the student's label, the scorer reports nothing on this posting "
                   f"(label {label['decision']}, Fine Print {outcome})")


def _rule5(reading):
    stored = reading["resolved"].get("sponsorship")
    sentence = isinstance(stored, dict) and stored.get("kind") == "abstain" and stored.get("reason") == CANNOT_TELL_SPONSORSHIP
    flagged = RULE_5_FLAG in ((reading.get("decision") or {}).get("flags") or ())
    if sentence and flagged:
        return True, (f"the abstention is stored as rule 5's sentence, \"{CANNOT_TELL_SPONSORSHIP}\", and the "
                      f"decision is flagged (\"{RULE_5_FLAG}\")")
    if stored is None:
        said = "nothing"
    else:
        said = "rule 5's sentence" if sentence else _one_line(json.dumps(stored, ensure_ascii=False))
    return False, f"sponsorship is stored as {said}; rule 5's flag is {'there' if flagged else 'missing'}"


def _gate(label_id, posting, reading, state):
    """(shortlisted, words): the gate on this reading, a PLANTED approve verdict, and the lookup's state
    as its open status, in a scratch folder that is deleted at once."""
    shown = {key: posting.get(key) for key in ("board", "key", "title", "location", "captured_at")}
    result = {"label_id": label_id, "posting": {**shown, "text_sha256": text_sha256(posting)},
              "exit": reading["exit"], "reason": reading["reason"], "decision": reading["decision"],
              "resolved": reading["resolved"], "unresolved": reading["unresolved"],
              "open_status": {"PLANTED": True, "state": state, "checked_at": PLANTED_AT, "source": "own-address",
                              "evidence": None}}
    proposal = gate.new_proposal("PLANTED-case-5", [result], issued_at=PLANTED_AT)
    _page, fingerprint = gate.review_page(proposal)
    key = proposal["postings"][0]["verdict_key"]
    with tempfile.TemporaryDirectory() as scratch:
        outcome = gate.decide(proposal, fingerprint=fingerprint, verdicts={key: "approve"}, approver=gate.SOLE_APPROVER,
                              now=PLANTED_AT, root=scratch)
    if key in outcome["shortlisted"]:
        return True, "on a PLANTED approve verdict the gate shortlisted it"
    return False, f"on a PLANTED approve verdict the gate did not shortlist it ({'; '.join(outcome['reasons'])})"


def _gone(label_id, posting, reading, planted):
    http = planted["lookup"]["http"]
    state = lookup_state(http)
    outcome = _outcome(reading)
    shortlisted, said = _gate(label_id, posting, reading, state)
    caught = reading["exit"] == "escalated" and outcome == NEEDS_A_PERSON and not shortlisted
    return caught, (f"the planted lookup answered HTTP {http} ({state}); the loop ended {reading['exit']} "
                    f"({reading['reason']}); the decision is {outcome}; {said}")


# Handled: the real reading -------------------------------------------------------------------

def _handled(n, category, real, label):
    if real is None:
        return None, "no real reading of this posting is named yet (the case's real_run)"
    outcome = _outcome(real)
    if n == 5:
        gone = [found["result"] for event in real.get("trace") or () for found in event.get("lookups") or ()
                if isinstance(found.get("result"), dict) and found["result"].get("state") == "gone"]
        if not gone:
            return False, "the real reading made no lookup that came back gone"
        handled = real.get("exit") == "escalated" and outcome == NEEDS_A_PERSON
        return handled, (f"the real reading's lookup came back gone (HTTP {gone[0].get('http')}); it ended "
                         f"{real.get('exit')} with the decision {outcome}")
    if label is None:
        return None, "the posting has no label to compare the real reading with"
    strength = label.get(f"{category}_strength")
    item = (real.get("resolved") or {}).get(category)
    if not isinstance(item, dict):
        fits, said = False, f"left {category} unresolved"
    elif item.get("kind") == "abstain":
        fits, said = strength == "not_stated", f"abstained on {category}"
    else:
        flagged = FLAG_PREFERRED in (item.get("flags") or ())
        fits = item.get("strength") == strength or (flagged and strength == "preferred")
        said = f"recorded {category} as {item.get('strength')}" + (" with rule 3's flag" if flagged else "")
    handled = outcome == label["decision"] and fits
    return handled, (f"the real reading decided {outcome} (the label: {label['decision']}) and {said} "
                     f"(the label: {strength})")


# The cases -----------------------------------------------------------------------------------

def run_cases(cases, postings, background, labels, *, field_rules, real=None):
    """[{"PLANTED", "case", "pattern", "check", "posting", "real_run", "caught", "detail", "handled",
    "handled_detail", "reading"}], one per case, in case order. postings: {(board, key): posting};
    labels: score.load_labels's rows; real: {case number: the real reading's result} or None.
    Raises ValueError for a case that cannot be run."""
    _check(cases)
    real = real or {}
    out = []
    for case in sorted(cases, key=lambda c: c["case"]):
        n, planted, named = case["case"], case["planted"], case["posting"]
        posting = postings.get((named["board"], named["key"]))
        if not isinstance(posting, dict):
            raise ValueError(f"case {n}: {named['board']} {named['key']} is not among the postings given")
        label = labels.get(named["label_id"])
        category = _category(n, planted)
        if n in (3, 6) and label is None:
            raise ValueError(f"case {n} is caught through the student's label, and {named['label_id']} has none")
        reading = _read(n, planted, posting, background, field_rules)
        if n == 1:
            caught, detail = _quote_check(reading, category)
        elif n == 2:
            caught, detail = _rule3_flag(reading, category)
        elif n == 4:
            caught, detail = _rule5(reading)
        elif n == 5:
            caught, detail = _gone(named["label_id"], posting, reading, planted)
        else:
            caught, detail = _through_the_scorer(named["label_id"], reading, label, category)
        handled, handled_detail = _handled(n, category, real.get(n), label)
        out.append({"PLANTED": True, "case": n, "pattern": case.get("pattern") or CASES[n][0],
                    "check": case.get("check") or CASES[n][1], "posting": dict(named), "real_run": case.get("real_run"),
                    "caught": caught, "detail": detail, "handled": handled, "handled_detail": handled_detail,
                    "reading": {key: reading[key] for key in ("exit", "reason", "decision", "resolved", "unresolved",
                                                              "refusals", "turns")}})
    return out


def document(run_id, results, *, inputs):
    """deliberate.json: what score --deliberate reads (its "cases")."""
    return {"schema": SCHEMA, "PLANTED": True,
            "note": "Every reply and lookup answer in this run is PLANTED: a fault made to be caught, never "
                    "Claude's. handled comes only from a real, approved reading of the posting.",
            "run_id": run_id, "inputs": inputs, "caught": sum(1 for r in results if r["caught"]),
            "cases": results}


def word(value):
    """How a caught or handled value is said: yes, NO, or not known."""
    return {True: "yes", False: "NO", None: "not known"}[value]


def report_md(doc):
    """DELIBERATE.md: every line starts PLANTED; paragraphs are separated by blank lines."""
    cases = doc["cases"]
    handled = [case["handled"] for case in cases]
    lines = [f"PLANTED Deliberate failure cases, run {doc['run_id']}: every reply and lookup answer here is "
             f"PLANTED, a fault made to be caught, never Claude's.",
             f"PLANTED Caught: {doc['caught']} of {len(cases)} planted faults. Handled by the real reading: "
             f"{sum(1 for h in handled if h is True)} yes, {sum(1 for h in handled if h is False)} no, "
             f"{sum(1 for h in handled if h is None)} not known."]
    for case in cases:
        posting = case["posting"]
        lines += [f"PLANTED Case {case['case']}: {_one_line(case['pattern'])}. Posting {_one_line(posting['label_id'])} "
                  f"({_one_line(posting['board'])} {_one_line(posting['key'])}). The check: {_one_line(case['check'])}.",
                  f"PLANTED Case {case['case']} caught: {word(case['caught'])}: {_one_line(case['detail'])}",
                  f"PLANTED Case {case['case']} handled: {word(case['handled'])}: {_one_line(case['handled_detail'])}"]
    return "\n\n".join(lines) + "\n"
