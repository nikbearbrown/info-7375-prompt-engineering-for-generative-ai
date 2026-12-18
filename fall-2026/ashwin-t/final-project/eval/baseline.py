#!/usr/bin/env python3
"""TraceCase single-prompt baseline (CONTRACT.md §5).

The same model, given the same logs, traces and deploy history in ONE prompt, with:

  * no loop            — exactly one model call, enforced here in code;
  * no tools           — nothing is dispatched, nothing is fetched, no allow-list is consulted;
  * no checker         — citations are never verified, so the record it writes says
                         ``"citations_checked": false`` and the harness reports this arm's
                         citation validity as UNCHECKED, which is not the same as valid.

This compares the whole agent workflow against a single-prompt read of the same evidence.
It does NOT isolate the loop alone, and no document may claim it does.

The model adapter lives in ``agent/model.py`` and is owned by another workstream. If it is
not there, this exits 3 ("not ready") with a message rather than inventing a response.

Python 3 standard library only. No network of its own.
"""

import argparse
import datetime
import hashlib
import inspect
import json
import os
import sys
import time
import traceback

_HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(_HERE)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import harness  # noqa: E402  (same directory; shares the abstention rule across both arms)

BASELINE_RECORD_VERSION = "2"
PROMPT_VERSION = "baseline-prompt-v1"
DEFAULT_MAX_CHARS = 200000
CALL_RECORD_VERSION = "1"

#: Where per-call provenance is written, so a document can cite it (CONTRACT §7).
DEFAULT_CALL_LOG_DIR = os.path.join("evidence", "model-calls")


class PromptLeakage(Exception):
    """The prompt named the thing the model is supposed to work out for itself."""

    def __init__(self, terms, prompt_excerpt):
        self.terms = terms
        self.prompt_excerpt = prompt_excerpt
        Exception.__init__(
            self,
            "the baseline prompt leaks the answer: %s. A run built on this prompt would "
            "measure nothing. Nothing was sent to the model and nothing was written."
            % ", ".join(repr(term) for term in terms),
        )


class StrictModeError(Exception):
    """The adapter that served the call was not the adapter that was asked for."""

PROMPT_HEADER = """You are investigating a single failure in a small demo service.

Below is the evidence available to you: the service's logs, its traces, and its deploy
history. There are no tools and no follow-up questions.

Reply with a single JSON object and nothing else. No preamble, no headings, no code
fence, no commentary. The object has exactly these keys:

{"diagnosis": "<one sentence naming the cause>", "evidence": ["<quoted line>", ...]}

Rules for "diagnosis":
  - one sentence that names the cause, in prose;
  - or the exact string "I don't know yet" if the evidence does not identify a cause.
  - Never a heading, a label, or a section title. "ANALYSIS", "Summary" and the like
    are not diagnoses and will be discarded.

Prefer "I don't know yet" to the most likely-sounding explanation.
"""

PROMPT_FOOTER = """
=== END OF EVIDENCE ===

Reply now with the JSON object described above, and nothing else.
"""

#: The exact abstention string the prompt asks for. Detection still goes through the
#: shared rule in harness.detect_abstention so both arms are judged identically.
ABSTENTION_PHRASE = "I don't know yet"

#: A diagnosis must be prose. Anything shorter than this is a label, not a sentence.
#: "I don't know yet" is four words, so this cannot reject a legitimate abstention.
MIN_DIAGNOSIS_WORDS = 3

#: Bare section labels a model emits instead of answering. Compared after stripping
#: decoration and punctuation and lowercasing. These are parse failures, not answers.
BANNER_WORDS = frozenset([
    "analysis", "diagnosis", "evidence", "summary", "findings", "key findings",
    "conclusion", "conclusions", "answer", "result", "results", "response",
    "observations", "root cause", "root cause analysis", "explanation", "reasoning",
    "notes", "output", "report", "none", "n/a", "na", "tbd", "unknown", "null",
])

#: Characters models use to decorate a heading: "=== ANALYSIS ===", "## Summary", "**X**".
DECORATION = "=#*_-–—~`:•· \t"


# ------------------------------------------------------------------- evidence


def read_bundle(bundle_dir):
    """Read the on-disk evidence a run folder holds (CONTRACT §2.6).

    Returns ``(bundle, problems)``. Everything is read verbatim; nothing is summarised,
    reordered within a file, or filtered.
    """
    problems = []
    bundle = {"dir": bundle_dir, "logs": [], "traces": [], "deploys": None}

    if not os.path.isdir(bundle_dir):
        return bundle, ["evidence bundle not found: %s" % bundle_dir]

    logs_dir = os.path.join(bundle_dir, "logs")
    if os.path.isdir(logs_dir):
        for name in sorted(os.listdir(logs_dir)):
            if not name.endswith(".log"):
                continue
            path = os.path.join(logs_dir, name)
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    lines = handle.read().splitlines()
            except OSError as exc:
                problems.append("could not read %s (%s)" % (path, exc))
                continue
            bundle["logs"].append({"file": "logs/%s" % name, "lines": lines})
    else:
        problems.append("no logs/ directory under %s" % bundle_dir)

    traces_dir = os.path.join(bundle_dir, "traces")
    if os.path.isdir(traces_dir):
        for name in sorted(os.listdir(traces_dir)):
            if not name.endswith(".json"):
                continue
            path = os.path.join(traces_dir, name)
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    text = handle.read()
            except OSError as exc:
                problems.append("could not read %s (%s)" % (path, exc))
                continue
            bundle["traces"].append({"file": "traces/%s" % name, "text": text})
    else:
        problems.append("no traces/ directory under %s" % bundle_dir)

    deploys_path = os.path.join(bundle_dir, "deploys", "deploys.json")
    if os.path.exists(deploys_path):
        try:
            with open(deploys_path, "r", encoding="utf-8") as handle:
                bundle["deploys"] = {"file": "deploys/deploys.json", "text": handle.read()}
        except OSError as exc:
            problems.append("could not read %s (%s)" % (deploys_path, exc))
    else:
        problems.append("no deploys/deploys.json under %s" % bundle_dir)

    return bundle, problems


def count_bundle(bundle):
    spans = 0
    for trace in bundle["traces"]:
        try:
            obj = json.loads(trace["text"])
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("spans"), list):
            spans += len(obj["spans"])
    deploy_events = 0
    if bundle["deploys"]:
        try:
            obj = json.loads(bundle["deploys"]["text"])
        except ValueError:
            obj = None
        if isinstance(obj, list):
            deploy_events = len(obj)
    return {
        "log_files": len(bundle["logs"]),
        "log_lines": sum(len(entry["lines"]) for entry in bundle["logs"]),
        "trace_files": len(bundle["traces"]),
        "trace_spans": spans,
        "deploy_events": deploy_events,
    }


#: Rule id of the matched-evidence selector. See eval/SELECTION-RULE.md, which is
#: normative: if this code and that file disagree, the file is the rule.
SELECTION_RULE_ID = "MS-1"
TRACE_SUBBUDGET_FRACTION = 0.25
TIER_1_LEVELS = frozenset(["error", "fatal", "critical"])
TIER_2_LEVELS = frozenset(["warn", "warning"])
OMISSION_MARKER = "... %d lines omitted by %s ..."


def _log_level(line):
    """The ``level`` field of a JSONL log line; ``info`` when absent or unparseable.

    Reads ONLY ``level``. It never looks at ``msg`` — selecting on message content is
    how a selector starts quietly choosing the decisive lines (SELECTION-RULE.md §5).
    """
    try:
        obj = json.loads(line)
    except ValueError:
        return "info"
    if not isinstance(obj, dict):
        return "info"
    level = obj.get("level")
    return str(level).lower() if isinstance(level, str) else "info"


def select_subset(bundle, budget_chars):
    """Rule MS-1. Deterministic, and blind to everything that knows the answer.

    Takes a bundle and a character budget; it is never given the scenario identity, so
    it cannot consult the catalogue, the true cause or the folder name even by accident.
    Returns ``(subset, manifest)``.
    """
    spent = 0
    manifest = {
        "selection_rule": SELECTION_RULE_ID,
        "budget_chars": budget_chars,
        "deploys_included": False,
        "traces_included": [],
        "traces_skipped": [],
        "logs": {},
        "budget_exceeded": False,
    }
    subset = {"dir": bundle["dir"], "logs": [], "traces": [], "deploys": None}

    # Step 1 — deploys, in full. The only complete list for the window (rubric R8).
    if bundle["deploys"]:
        subset["deploys"] = dict(bundle["deploys"])
        spent += len(bundle["deploys"]["text"])
        manifest["deploys_included"] = True
        if spent > budget_chars:
            manifest["budget_exceeded"] = True

    # Step 2 — traces, up to a quarter of what remains, whole files only.
    remaining = max(0, budget_chars - spent)
    trace_budget = int(remaining * TRACE_SUBBUDGET_FRACTION)
    trace_spent = 0
    for trace in sorted(bundle["traces"], key=lambda item: item["file"]):
        size = len(trace["text"])
        if trace_spent + size <= trace_budget:
            subset["traces"].append(dict(trace))
            trace_spent += size
            manifest["traces_included"].append(trace["file"])
        else:
            manifest["traces_skipped"].append(trace["file"])
    spent += trace_spent

    # Step 3 — logs, with the remainder, in tier order.
    log_budget = max(0, budget_chars - spent)
    candidates = []
    for entry in sorted(bundle["logs"], key=lambda item: item["file"]):
        for number, line in enumerate(entry["lines"], start=1):
            level = _log_level(line)
            tier = 1 if level in TIER_1_LEVELS else (2 if level in TIER_2_LEVELS else 3)
            candidates.append((entry["file"], number, line, tier))

    chosen = set()
    used = 0
    for tier in (1, 2):
        for file_name, number, line, line_tier in candidates:
            if line_tier != tier:
                continue
            cost = len(line) + 1
            if used + cost > log_budget:
                continue
            chosen.add((file_name, number))
            used += cost

    # Tier 3 by uniform stride over what is left, in original order.
    tier3 = [item for item in candidates if item[3] == 3 and (item[0], item[1]) not in chosen]
    if tier3 and used < log_budget:
        average = max(1, sum(len(item[2]) + 1 for item in tier3) // len(tier3))
        slots = max(0, (log_budget - used) // average)
        if slots:
            stride = max(1, -(-len(tier3) // slots))  # ceil division
            for index in range(0, len(tier3), stride):
                file_name, number, line, _ = tier3[index]
                cost = len(line) + 1
                if used + cost > log_budget:
                    break
                chosen.add((file_name, number))
                used += cost

    # Step 4 — emit in original order, keeping original 1-based line numbers.
    for entry in sorted(bundle["logs"], key=lambda item: item["file"]):
        kept, rendered, gap = [], [], 0
        for number, line in enumerate(entry["lines"], start=1):
            if (entry["file"], number) in chosen:
                if gap:
                    rendered.append(OMISSION_MARKER % (gap, SELECTION_RULE_ID))
                    gap = 0
                kept.append(number)
                rendered.append(line)
            else:
                gap += 1
        if gap:
            rendered.append(OMISSION_MARKER % (gap, SELECTION_RULE_ID))
        subset["logs"].append({"file": entry["file"], "lines": rendered,
                               "line_numbers": kept})
        manifest["logs"][entry["file"]] = {
            "lines_total": len(entry["lines"]),
            "lines_kept": len(kept),
            "line_numbers_kept": kept,
        }

    # Tier composition of the ORIGINAL bundle and of what survived. The reporting
    # groups are derived from these at report time rather than hard-coded, so a
    # scenario that gains or loses error-level logs moves group automatically.
    manifest["tier_counts"] = {
        "tier1_error_total": sum(1 for item in candidates if item[3] == 1),
        "tier2_warn_total": sum(1 for item in candidates if item[3] == 2),
        "tier3_other_total": sum(1 for item in candidates if item[3] == 3),
        "tier1_error_kept": sum(1 for item in candidates
                                if item[3] == 1 and (item[0], item[1]) in chosen),
        "tier2_warn_kept": sum(1 for item in candidates
                               if item[3] == 2 and (item[0], item[1]) in chosen),
        "tier3_other_kept": sum(1 for item in candidates
                                if item[3] == 3 and (item[0], item[1]) in chosen),
    }
    manifest["has_error_level_logs"] = manifest["tier_counts"]["tier1_error_total"] > 0

    original = sum(len(line) + 1 for entry in bundle["logs"] for line in entry["lines"])
    manifest["log_chars_original"] = original
    manifest["log_chars_kept"] = used
    manifest["fraction_of_log_lines_kept"] = (
        None if not candidates else round(len(chosen) / float(len(candidates)), 3)
    )
    return subset, manifest


#: Version of the inventory format. The agent arm must emit the SAME version from the
#: SAME source file, or the two arms are not receiving equivalent information.
INVENTORY_FORMAT_VERSION = "inv-1"


def build_inventory(bundle):
    """A read-only inventory of what is in a bundle: services, traces, deploys, counts.

    **Derived only from the bundle it is handed.** For experiment B that is the matched
    SUBSET, never the full bundle: an inventory naming a service whose every line was
    sampled away would tell one arm about evidence its prompt does not contain, which is
    exactly the asymmetry experiment B exists to remove.

    Deterministic: sorted everywhere, no clock, no randomness.
    """
    services = set()
    log_files = []
    for entry in sorted(bundle["logs"], key=lambda item: item["file"]):
        kept = 0
        for line in entry["lines"]:
            if line.startswith("..."):
                continue  # an omission marker is not a log line
            kept += 1
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if isinstance(obj, dict) and isinstance(obj.get("service"), str):
                services.add(obj["service"])
        log_files.append({"file": entry["file"], "lines_present": kept})

    traces = []
    for trace in sorted(bundle["traces"], key=lambda item: item["file"]):
        try:
            obj = json.loads(trace["text"])
        except ValueError:
            continue
        if isinstance(obj, dict):
            spans = obj.get("spans")
            traces.append({
                "trace_id": obj.get("trace_id"),
                "file": trace["file"],
                "span_count": len(spans) if isinstance(spans, list) else 0,
            })

    deploy_ids = []
    if bundle["deploys"]:
        try:
            obj = json.loads(bundle["deploys"]["text"])
        except ValueError:
            obj = None
        if isinstance(obj, list):
            for item in obj:
                if isinstance(item, dict) and item.get("deploy_id"):
                    deploy_ids.append(item["deploy_id"])

    return {
        "inventory_format": INVENTORY_FORMAT_VERSION,
        "services": sorted(services),
        "log_files": log_files,
        "traces": traces,
        "deploy_count": len(deploy_ids),
        "deploy_ids": sorted(deploy_ids),
        "derived_from": "the evidence in this prompt only",
        "note": (
            "This inventory lists ONLY what is present in the evidence below. It is not "
            "a catalogue of the service, and anything absent here is absent from the "
            "evidence you have."
        ),
    }


def render_inventory(inventory):
    """The inventory as prompt text. Both arms render the same JSON the same way."""
    return (
        "\n=== INVENTORY (derived only from the evidence in this prompt) ===\n"
        + json.dumps(inventory, indent=2, sort_keys=False)
        + "\n"
    )


def write_subset(subset, manifest, out_dir, scenario_id=None):
    """Materialise a selected subset so BOTH arms can be pointed at the same bytes.

    "The same evidence" then becomes a checkable claim about files on disk rather than
    an assurance. ``subset.json`` carries the rule id, the budget, the kept line numbers
    and a sha256 over everything emitted.
    """
    digest = hashlib.sha256()
    for entry in subset["logs"]:
        path = os.path.join(out_dir, entry["file"])
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        body = "\n".join(entry["lines"]) + ("\n" if entry["lines"] else "")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(body)
        digest.update(entry["file"].encode("utf-8"))
        digest.update(body.encode("utf-8"))
    for trace in subset["traces"]:
        path = os.path.join(out_dir, trace["file"])
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(trace["text"])
        digest.update(trace["file"].encode("utf-8"))
        digest.update(trace["text"].encode("utf-8"))
    if subset["deploys"]:
        path = os.path.join(out_dir, subset["deploys"]["file"])
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(subset["deploys"]["text"])
        digest.update(subset["deploys"]["text"].encode("utf-8"))

    # The inventory both arms read. Written as a file rather than recomputed by each
    # arm, so "equivalent inventory" is identical bytes, not two implementations that
    # are merely meant to agree.
    inventory = build_inventory(subset)
    harness.write_json(os.path.join(out_dir, "inventory.json"), inventory)

    stamped = dict(manifest)
    stamped["scenario_id"] = scenario_id
    stamped["inventory_format"] = INVENTORY_FORMAT_VERSION
    stamped["inventory_sha256"] = hashlib.sha256(
        json.dumps(inventory, indent=2, sort_keys=False).encode("utf-8")).hexdigest()
    stamped["subset_sha256"] = digest.hexdigest()
    stamped["note"] = (
        "Selected by rule %s (eval/SELECTION-RULE.md) from the full bundle, without "
        "consulting the catalogue, the true cause or the scenario id. Both arms of "
        "experiment B read exactly these bytes." % SELECTION_RULE_ID
    )
    harness.write_json(os.path.join(out_dir, "subset.json"), stamped)
    return stamped


def build_prompt(bundle, max_chars=DEFAULT_MAX_CHARS, inventory=None):
    """One prompt holding the whole bundle. Log lines carry their 1-based numbers so the
    baseline can point at evidence the same way the agent's locators do (CONTRACT §2.6).

    ``inventory`` is rendered before the evidence when given. It must have been derived
    from THIS bundle — for experiment B, from the matched subset.
    """
    parts = []
    # (unit_id, end offset in the body) for every addressable piece of evidence, so
    # that a prompt cut short can say WHICH records the model never saw rather than
    # only how many characters went missing. A unit whose text straddles the cut is
    # counted as omitted: half a log line is not evidence.
    units = []
    spent = [0]

    def emit(text, unit_id=None):
        parts.append(text)
        spent[0] += len(text)
        if unit_id is not None:
            units.append((unit_id, spent[0]))

    emit(PROMPT_HEADER)
    if inventory is not None:
        emit(render_inventory(inventory))
    emit("\n=== LOGS ===\n")
    for entry in bundle["logs"]:
        emit("\n--- %s ---\n" % entry["file"])
        for number, line in enumerate(entry["lines"], start=1):
            emit("%d: %s\n" % (number, line), "logs/%s:%d" % (entry["file"], number))
    if not bundle["logs"]:
        emit("(no log files in this bundle)\n")

    emit("\n=== TRACES ===\n")
    for trace in bundle["traces"]:
        emit("\n--- %s ---\n%s\n" % (trace["file"], trace["text"]),
             "traces/%s" % trace["file"])
    if not bundle["traces"]:
        emit("(no trace files in this bundle)\n")

    emit("\n=== DEPLOY HISTORY ===\n")
    if bundle["deploys"]:
        emit("\n--- %s ---\n%s\n"
             % (bundle["deploys"]["file"], bundle["deploys"]["text"]),
             "deploys/%s" % bundle["deploys"]["file"])
    else:
        emit("(no deploy history in this bundle)\n")

    body = "".join(parts)
    truncated = False
    dropped = 0
    keep = len(body)
    if max_chars and len(body) + len(PROMPT_FOOTER) > max_chars:
        keep = max(0, max_chars - len(PROMPT_FOOTER))
        dropped = len(body) - keep
        body = body[:keep] + "\n[TRUNCATED: %d characters of evidence were dropped]\n" % dropped
        truncated = True
    prompt = body + PROMPT_FOOTER
    omitted_ids = [unit_id for unit_id, end in units if end > keep]
    return prompt, {
        "truncated": truncated,
        "characters_dropped": dropped,
        "prompt_chars": len(prompt),
        "evidence_total": len(units),
        "evidence_included_full": len(units) - len(omitted_ids),
        "evidence_omitted": len(omitted_ids),
        "evidence_omitted_ids": omitted_ids,
    }


# ---------------------------------------------------------------- the one call


def _json_objects(text):
    """Every balanced ``{...}`` run in ``text``, outermost first, in order of appearance.

    Scans rather than regexes so nested objects survive. Quotes and escapes are tracked
    so a brace inside a string does not end the object.
    """
    found = []
    depth = 0
    start = None
    in_string = False
    escaped = False
    for index, char in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            if depth == 0:
                start = index
            depth += 1
        elif char == "}":
            if depth:
                depth -= 1
                if depth == 0 and start is not None:
                    found.append(text[start:index + 1])
                    start = None
    return found


def is_not_a_diagnosis(candidate):
    """Why ``candidate`` is not a diagnosis, or ``None`` if it is one.

    A heading, a banner, a bare label or an empty string is a PARSE FAILURE. It is not
    an answer and it is not an abstention — the model did not decline, it failed to
    answer in the shape it was asked for. Scoring one of these as a diagnosis is how
    "=== ANALYSIS ===" came to be measured as a cause.
    """
    if candidate is None:
        return "no diagnosis field in the response"
    if not isinstance(candidate, str):
        return "diagnosis was %s, not a string" % type(candidate).__name__
    text = candidate.strip()
    if not text:
        return "diagnosis was empty"

    bare = text.strip(DECORATION).strip()
    if not bare:
        return "diagnosis was decoration only (%r)" % text[:60]

    # "=== ANALYSIS ===", "## Summary", "**Findings**": decoration on both ends.
    decorated = text != bare and text[:1] in DECORATION and text[-1:] in DECORATION
    flattened = " ".join(bare.lower().replace(":", " ").split())
    if flattened in BANNER_WORDS:
        return "diagnosis was the section label %r, not a sentence" % text[:60]
    if decorated and len(bare.split()) <= 4:
        return "diagnosis was a heading (%r), not a sentence" % text[:60]
    if len(bare.split()) < MIN_DIAGNOSIS_WORDS:
        return "diagnosis was %d word(s) (%r); a diagnosis is a sentence" % (
            len(bare.split()), text[:60])
    if not any(char.isalpha() for char in bare):
        return "diagnosis contained no letters (%r)" % text[:60]
    return None


def extract_diagnosis(text):
    """Return ``(diagnosis, parse_failure)``. Exactly one of the two is ``None``.

    The prompt asks for a single JSON object. This accepts that, a fenced block, or a
    JSON object embedded in prose — and **rejects everything else**. There is no
    first-line fallback: a response that is not a diagnosis is a parse failure, recorded
    as such with the raw text preserved, and is never scored as an answer.
    """
    if text is None:
        return None, "the adapter returned no text"
    raw = str(text)
    if not raw.strip():
        return None, "the adapter returned an empty response"

    candidates = _json_objects(raw)
    saw_object = False
    saw_unparseable = False
    saw_object_without_the_key = False
    first_reason = None
    first_json_error = None
    for blob in candidates:
        try:
            parsed = json.loads(blob)
        except ValueError as exc:
            # A brace-delimited block that is not valid JSON. This is NOT the
            # same as a well-formed object missing the key, and saying so cost
            # real confusion once: four experiment-B baseline records carry
            # "a JSON object was present but carried no 'diagnosis' key" over
            # raw text whose very first key is "diagnosis". The object never
            # parsed -- two of them put a key inside the evidence array, two
            # ran a repetition loop past num_predict and were cut off mid-array
            # -- so the key was never looked for. See C-020 and
            # docs/BASELINE-CITATION-CORRECTION.md.
            saw_unparseable = True
            if first_json_error is None:
                first_json_error = str(exc)
            continue
        if not isinstance(parsed, dict) or "diagnosis" not in parsed:
            saw_object_without_the_key = True
            continue
        saw_object = True
        reason = is_not_a_diagnosis(parsed.get("diagnosis"))
        if reason is None:
            return parsed["diagnosis"].strip(), None
        if first_reason is None:
            first_reason = reason

    if saw_object:
        return None, first_reason
    if saw_unparseable:
        return None, (
            "a brace-delimited block was present but did not parse as JSON (%s); "
            "no key was read, so this says nothing about whether the response "
            "contained a diagnosis -- read raw_response" % first_json_error
        )
    if saw_object_without_the_key:
        return None, "a JSON object was present but carried no 'diagnosis' key"
    stripped = raw.strip()
    if stripped.startswith("{") and stripped.count("{") > stripped.count("}"):
        # It began as the right object and never closed. Saying only "not the
        # JSON object the prompt asked for" next to a quoted prefix that IS
        # that object reads as a contradiction; the actual failure is that the
        # response stopped early. Both experiment-B cases ran a repetition
        # loop in the evidence array until num_predict cut them off.
        return None, (
            "the response began as the JSON object the prompt asked for and was "
            "cut off before it closed -- %d unclosed brace(s), %d chars; the "
            "diagnosis field may be present in raw_response and is NOT counted "
            "as an answer, because a response that did not finish was not read "
            "(began %r)"
            % (stripped.count("{") - stripped.count("}"), len(stripped),
               stripped[:80])
        )
    return None, (
        "the response was not the JSON object the prompt asked for (began %r)"
        % stripped[:80]
    )


def leakage_terms(scenario_id=None, family=None, true_cause=None, bundle_dir=None):
    """The strings that must never appear in a prompt.

    Hyphenated identifiers only, plus the ground-truth sentence verbatim. The
    space-separated form of a family ("slow query") is deliberately NOT checked: that is
    ordinary domain language and it occurs in real log lines by design. Checking it would
    fire on evidence that is working exactly as intended.
    """
    terms = []
    for term in (scenario_id, family, true_cause):
        if term and str(term).strip():
            terms.append(str(term).strip())
    if bundle_dir:
        name = os.path.basename(os.path.normpath(bundle_dir))
        if name and name not in terms:
            terms.append(name)
    return terms


def find_leaked_terms(prompt, terms):
    """Case-insensitive substring search. Returns the terms that leaked, in order."""
    haystack = (prompt or "").lower()
    return [term for term in terms if term.lower() in haystack]


class SingleCall(object):
    """Wraps the model callable and refuses a second call.

    "No loop" is not a promise in a comment; it is enforced here. If anything ever tries
    to take a second turn, the baseline fails loudly rather than quietly becoming an agent.
    """

    def __init__(self, complete_fn):
        self._complete_fn = complete_fn
        self.calls = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        if self.calls > 1:
            raise RuntimeError(
                "the baseline is a single prompt: a second model call was attempted"
            )
        return self._complete_fn(*args, **kwargs)


#: The one timestamp spelling this project uses (CONTRACT.md §2).
#: Fixed width, second precision, literal trailing Z. The fixed width is not cosmetic:
#: agent/tools/read_deploys.py and faults/generate.py compare these strings
#: LEXICOGRAPHICALLY, which is only chronological if every timestamp is the same length.
#: Microseconds or an offset like "+00:00" would break those comparisons silently.
#:
#: This is the same spelling as agent/tools/__init__.py's ISO_Z_FORMAT / utc_now_iso.
#: It is duplicated rather than imported: eval/ reads the agent's output but does not
#: otherwise depend on the agent package, and importing it only for a strftime string
#: would make the evaluation fail to run whenever the agent fails to import. If one of
#: these two changes, change both.
ISO_Z_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
ISO_Z_WIDTH = 20


def utc_now_iso(now=None):
    """"2026-12-16T10:00:00Z" — UTC ISO-8601 with Z (CONTRACT.md §2).

    Uses ``datetime.now(timezone.utc)``, never ``datetime.utcnow()``: the latter is
    deprecated and scheduled for removal, and it returns a NAIVE datetime that only
    looks like UTC.

    ``now`` accepts a datetime for testing. An aware non-UTC instant is converted before
    formatting — a local wall time wearing a Z sorts wrongly against everything else,
    which is worse than an obvious error.
    """
    moment = now if now is not None else datetime.datetime.now(datetime.timezone.utc)
    if moment.tzinfo is not None:
        moment = moment.astimezone(datetime.timezone.utc)
    return moment.strftime(ISO_Z_FORMAT)


def _utc(stamp=None):
    """The timestamp to record: an explicit one from the caller, else the clock."""
    if stamp:
        return stamp
    return utc_now_iso()


def supported_parameters(complete_fn):
    """Which generation parameters this adapter's ``complete`` will actually accept.

    CONTRACT §3.1 fixes only ``prompt``, ``adapter`` and ``max_tokens``. A richer adapter
    (a local Ollama one, say) may take ``model``, ``temperature``, ``seed`` or a context
    length. Rather than guess, ask the signature, send what it takes, and record what it
    would not take as *requested but not applied* — so a reader is never left believing a
    seed was honoured when it was dropped on the floor.
    """
    target = getattr(complete_fn, "_complete_fn", complete_fn)  # see through SingleCall
    try:
        signature = inspect.signature(target)
    except (TypeError, ValueError):
        return None  # cannot tell: fall back to the contract's parameters only
    names = set()
    for name, parameter in signature.parameters.items():
        if parameter.kind == inspect.Parameter.VAR_KEYWORD:
            return "any"
        names.add(name)
    return names


#: The only generation parameter CONTRACT §3.1 guarantees ``complete`` accepts.
CONTRACT_PARAMETERS = ("max_tokens",)

#: Parameters a local-server adapter takes inside its options bag rather than as a
#: keyword of its own. Mapped only when the adapter actually accepts ``ollama_options``;
#: otherwise they are recorded as requested-but-not-applied.
OPTION_PARAMETERS = {
    "temperature": "temperature",
    "seed": "seed",
    "context_length": "num_ctx",
    "num_predict": "num_predict",
}


#: Token density MEASURED on real scenario evidence for qwen2.5:7b under the Ollama
#: build on the project machine, 2026-12-16 (docs/CONTRACT-CHANGES.md C-007): three
#: slices gave 2.22, 2.29 and 2.27 chars/token. This replaces an earlier 4-chars-per-
#: token guess that underestimated the token count by 42%.
#:
#: Scope: this model, that build, that machine, those dates. It is NOT a fact about
#: Ollama, about 7B models, or about tokenizers in general, and nothing here may
#: generalise it.
CHARS_PER_TOKEN_MEASURED = 2.26
#: The lowest density measured. RETAINED FOR REFERENCE ONLY -- the budget no longer
#: uses it. ``agent.model.BUDGET_CHARS_PER_TOKEN`` (2.0, denser still) is what both
#: arms budget against now, and this module must not grow a second opinion about it.
#: See eval/ARM-PARITY.md §1.2.
CHARS_PER_TOKEN_WORST_CASE = 2.22
#: Below this fraction of the derived token count, assume the provider dropped evidence.
#: Used by the legacy ``context_check`` estimate, NOT by the truncation verdict, which
#: comes from ``agent.model.was_truncated`` and the provider's own token count.
TRUNCATION_RATIO = 0.6

#: MEASURED across all 18 scenario bundles: a rendered prompt is about 1.20x the
#: characters of the evidence selected into it (line-number prefixes, file headers,
#: section banners, header and footer). This is a property of THIS file's prompt
#: format, not of the model, which is why it stays here while the ceiling arithmetic
#: does not.
PROMPT_RENDER_OVERHEAD = 1.20
#: UNUSED since the budget moved to agent.model, whose ``safety`` factor (a fraction
#: KEPT, default 0.80) plays this role for both arms. Left as a tombstone so nobody
#: reintroduces a second margin here: eval/ARM-PARITY.md §1.2 explains why that would
#: silently un-match the arms.
BUDGET_SAFETY_MARGIN = 0.05


def context_ceiling_tokens(num_ctx):
    """Tokens a prompt may occupy before the provider starts dropping evidence.

    DELEGATES to ``agent.model.input_token_ceiling`` through ``harness.context_budget``.
    This module used to compute the ceiling itself, as half of the configured context
    length. It no longer does, and must not again: the agent arm derives its ceiling
    from that function (agent/loop.py), so
    a second implementation here would let the two arms run under different ceilings
    while every document still described them as matched. See eval/ARM-PARITY.md.

    Raises ``harness.ContextBudgetUnavailable`` if agent/model.py does not expose it.
    """
    return harness.context_budget_for_num_ctx(num_ctx)["input_token_ceiling"]


def prompt_char_budget(num_ctx):
    """Characters the WHOLE PROMPT may occupy. The same number the agent arm uses.

    From ``agent.model.prompt_char_budget`` via ``harness.context_budget``, with no
    safety argument, exactly as agent/loop.py calls it — so the two arms get the same
    value by construction rather than by two people remembering the same number.
    """
    return harness.context_budget_for_num_ctx(num_ctx)["prompt_char_budget"]


def derive_budget_chars(num_ctx, overhead=PROMPT_RENDER_OVERHEAD):
    """The experiment-B character budget rule MS-1 selects within.

    MS-1's budget governs **evidence characters read off disk**, not the size of the
    finished prompt; those differ by this module's own rendering overhead (line-number
    prefixes, file headers, section banners, header and footer), measured at 1.20x
    across all 18 bundles. The ceiling arithmetic is NOT redone here — only the
    conversion from "characters the prompt may occupy" to "characters of evidence that
    will fit in it", which is a property of this file's prompt format and of nothing
    else. The agent arm does the equivalent conversion by measuring its own fixed
    prompt text exactly (agent/loop.py ``build_prompt_planned``); the two conversions
    differ because the two prompts differ, and eval/ARM-PARITY.md says so.

    The resulting prompt is ALSO capped at ``prompt_char_budget`` when it is built, so
    an overhead estimate that turns out to be optimistic shows up as a recorded
    truncation rather than as a silently over-long prompt.
    """
    return int(prompt_char_budget(num_ctx) / float(overhead))


def context_check(record):
    """Did the provider actually read the whole prompt?

    A prompt longer than the model's context window is silently cut at the window, and a
    baseline that read a third of the evidence is not "the same evidence in one prompt".
    Nothing here corrects anything; it records the comparison so the gap cannot pass
    unnoticed. The token estimate is crude by design and is labelled as an estimate.
    """
    measured = record.get("tokens", {}).get("input")
    derived = max(1, int(record["prompt_chars"] / CHARS_PER_TOKEN_MEASURED))
    out = {
        # MEASURED: counted by this process or reported by the provider.
        "prompt_chars_measured": record["prompt_chars"],
        "input_tokens_measured": measured,
        "input_tokens_measured_source": "provider prompt_eval_count",
        "context_window_configured": None,
        "context_ceiling_tokens": None,
        # DERIVED: from a density measured on this model and build. Not a token count,
        # and not a general fact about tokenizers.
        "prompt_tokens_derived": derived,
        "derivation_basis": (
            "prompt_chars / %.2f chars-per-token, a density MEASURED on real evidence "
            "for qwen2.5:7b under the Ollama build on the project machine, 2026-12-16 "
            "(C-007). Derived, not measured directly, and specific to that setup."
            % CHARS_PER_TOKEN_MEASURED
        ),
        "fraction_of_bundle_read_derived": None,
        "truncation_suspected": None,
    }
    effective = record.get("parameters_effective") or {}
    for key in ("num_ctx", "context_length", "n_ctx"):
        if isinstance(effective.get(key), int):
            out["context_window_configured"] = effective[key]
            out["context_ceiling_tokens"] = context_ceiling_tokens(effective[key])
            break
    if measured is None:
        out["note"] = (
            "the provider reported no input token count, so coverage cannot be "
            "measured and truncation cannot be checked"
        )
        return out
    out["fraction_of_bundle_read_derived"] = round(float(measured) / derived, 3)
    out["truncation_suspected"] = measured < TRUNCATION_RATIO * derived
    if out["truncation_suspected"]:
        out["note"] = (
            "the provider MEASURED %d input tokens against a DERIVED ~%d in the prompt, "
            "so about %.0f%% of the prompt reached the model. The shortfall is measured; "
            "the prompt's token total is derived from a measured density. A prompt is "
            "read in full below the ceiling of num_ctx/2 and truncated above it "
            "(C-007, corrected). See C-007 for what the full-bundle comparison does and "
            "does not measure."
            % (measured, derived, 100.0 * out["fraction_of_bundle_read_derived"])
        )
    return out


#: Exactly the keys agent/loop.py writes into a step's ``telemetry`` object. Listed so
#: a drift between the two arms' telemetry is a test failure and not a surprise in a
#: results table six weeks later.
TELEMETRY_KEYS = (
    "prompt_chars", "prompt_char_budget", "prompt_tokens", "input_token_ceiling",
    "truncated", "completion_tokens", "latency_s", "load_duration_s",
    "prompt_eval_duration_s", "eval_duration_s", "total_duration_s", "served_by",
    "call_deadline_s", "evidence_total", "evidence_included_full",
    "evidence_included_ref", "evidence_omitted", "evidence_omitted_ids",
    "evidence_duplicates_dropped", "model_error",
)


def _ns_seconds(response, field):
    """``timings_s[field]`` if the provider reported it, else None. Never 0.0."""
    timings = response.get("timings_s")
    if not isinstance(timings, dict):
        return None
    value = timings.get(field)
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def model_telemetry(record, response, prompt_info=None, budget=None,
                    deadline_s=None, model_module=None):
    """The per-call telemetry object, in EXACTLY the schema agent/loop.py writes.

    One shape for both arms, so the harness aggregates them with one code path and
    cannot be reading a different field for each. Every field is optional-safe: a
    replayed call reports nulls, and a null here means "nobody measured it", never 0.

    ``truncated`` is decided by ``agent.model.was_truncated`` when that function is
    there, for the same reason the budget is: one implementation, both arms.
    """
    prompt_info = prompt_info or {}
    budget = budget or {}
    response = response if isinstance(response, dict) else {}
    tokens = record.get("tokens") or {}
    prompt_tokens = tokens.get("input")
    ceiling = budget.get("input_token_ceiling")

    truncated = None
    was_truncated = getattr(model_module, "was_truncated", None) if model_module else None
    if callable(was_truncated) and budget.get("config") is not None:
        # prompt_chars is load-bearing, not a nicety. A prompt that overran
        # the window collapses to num_ctx/2 tokens and so reports a count
        # BELOW the ceiling; the length of what was sent is what tells a
        # collapse apart from a genuinely short prompt. Passing it is the
        # difference between catching the worst case and calling it clean.
        truncated = was_truncated(
            prompt_tokens, budget["config"], record.get("prompt_chars")
        )
    elif prompt_tokens is not None and ceiling is not None:
        truncated = int(prompt_tokens) >= int(ceiling)

    failure = record.get("failure") or {}
    model_error = (
        "%s: %s" % (failure.get("type"), failure.get("message")) if failure else None
    )

    return {
        "prompt_chars": record.get("prompt_chars"),
        "prompt_char_budget": budget.get("prompt_char_budget"),
        "prompt_tokens": prompt_tokens,
        "input_token_ceiling": ceiling,
        "truncated": truncated,
        "completion_tokens": tokens.get("output"),
        "latency_s": record.get("runtime_seconds"),
        "load_duration_s": _ns_seconds(response, "load_duration"),
        "prompt_eval_duration_s": _ns_seconds(response, "prompt_eval_duration"),
        "eval_duration_s": _ns_seconds(response, "eval_duration"),
        "total_duration_s": _ns_seconds(response, "total_duration"),
        # The adapter that ACTUALLY served the call, never the one requested.
        "served_by": record.get("adapter_served"),
        "call_deadline_s": deadline_s,
        # For the baseline an "evidence record" is one addressable unit of the bundle
        # -- a numbered log line, a trace file, the deploy file -- NOT an agent
        # EvidenceRecord. The counts are comparable in kind, not in unit; see
        # eval/ARM-PARITY.md.
        "evidence_total": prompt_info.get("evidence_total"),
        "evidence_included_full": prompt_info.get("evidence_included_full"),
        # The baseline quotes everything that fits in full: it has no reference tier
        # and no dedupe pass, so these are structurally 0 for this arm, not unknown.
        "evidence_included_ref": 0,
        "evidence_omitted": prompt_info.get("evidence_omitted"),
        "evidence_omitted_ids": list(prompt_info.get("evidence_omitted_ids") or []),
        "evidence_duplicates_dropped": [],
        "model_error": model_error,
    }


def timing_breakdown(record, response):
    """Separate generation from everything that is not generation.

    Ashwin wants cold start and inference kept apart. This function predates the
    adapter reporting ``load_duration`` and ``prompt_eval_duration`` separately; it
    still reports the combined bucket it always did, so older call logs stay readable
    and comparable. The SEPARATED durations are in the ``telemetry`` object on the same
    record (``load_duration_s``, ``prompt_eval_duration_s``), which is where a reader
    should go for them. ``load_seconds`` below stays null: it is not zero, it is not
    computed here. The warm-up call (see ``warm_up``) is what actually keeps a cold
    start out of a scenario's number.
    """
    usage = response.get("usage") if isinstance(response.get("usage"), dict) else {}
    total_ns = usage.get("total_duration_ns")
    eval_ns = usage.get("eval_duration_ns")
    out = {
        "wall_seconds": record["runtime_seconds"],
        "wall_seconds_source": "measured by this harness around the call",
        "generation_seconds": None if eval_ns is None else round(eval_ns / 1e9, 6),
        "provider_total_seconds": None if total_ns is None else round(total_ns / 1e9, 6),
        "load_and_prompt_eval_seconds": None,
        "load_seconds": None,
        "note": (
            "generation_seconds is the provider's eval_duration. load_and_prompt_eval_"
            "seconds is everything else the provider counted: model load AND prompt "
            "evaluation together, which this adapter does not separate. load_seconds is "
            "null for that reason — it is not zero, it is unknown."
        ),
    }
    if total_ns is not None and eval_ns is not None:
        out["load_and_prompt_eval_seconds"] = round((total_ns - eval_ns) / 1e9, 6)
    return out


def warm_up(complete_fn, adapter, parameters=None, clock=time.monotonic, now=None):
    """One throwaway call to pay the model-load cost before any scenario is timed.

    Returns a call record of its own, marked ``purpose: "warm-up"``. It is never
    attributed to a scenario and never counted as a result: its only job is to make sure
    the first scenario of a run is not charged for loading the model.
    """
    record = call_model(
        complete_fn, WARM_UP_PROMPT, adapter,
        parameters=parameters, strict=False, clock=clock, now=now,
    )[1]
    record["purpose"] = "warm-up"
    record["note"] = (
        "a throwaway call made before any scenario was timed, so that model-load cost "
        "is not folded into a scenario's runtime. Not a result; never scored."
    )
    return record


#: Deliberately tiny and content-free: it must load the model without teaching it
#: anything about the task or the evidence.
WARM_UP_PROMPT = 'Reply with the JSON object {"ok": true} and nothing else.'


def call_model(complete_fn, prompt, adapter, parameters=None, strict=False,
               clock=time.monotonic, now=None, prompt_info=None, budget=None,
               deadline_s=None, model_module=None):
    """Make one model call and record everything a reader needs to reproduce it.

    Returns ``(response, call_record)``. A failure is data: the exception is recorded and
    re-raised only in strict mode, so an ordinary run keeps the evidence of what broke.
    """
    parameters = dict(parameters or {})
    accepted = supported_parameters(complete_fn)

    def takes(name):
        return accepted == "any" or (accepted is not None and name in accepted)

    sent, not_applied = {}, {}
    options = {}
    for name, value in sorted(parameters.items()):
        if value is None:
            continue
        option_name = OPTION_PARAMETERS.get(name)
        if option_name and takes("ollama_options"):
            options[option_name] = value
        elif takes(name):
            sent[name] = value
        elif accepted is None and name in CONTRACT_PARAMETERS:
            sent[name] = value
        else:
            not_applied[name] = value
    if options:
        sent["ollama_options"] = options
    # The adapter has its own strict switch (it raises instead of degrading). Use it as
    # well as the check below: refusing at the source beats detecting afterwards.
    if strict and takes("strict"):
        sent["strict"] = True

    record = {
        "call_record_version": CALL_RECORD_VERSION,
        "started_at": _utc(now),
        "adapter_requested": adapter,
        "adapter_served": None,
        "strict": bool(strict),
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "prompt_chars": len(prompt),
        "parameters_requested": dict(parameters),
        "parameters_sent": dict(sent),
        "parameters_requested_but_not_applied": dict(not_applied),
        "parameters_effective": None,   # what the provider says it used
        "provider_request": None,
        "provider_runtime_seconds": None,
        "context": None,
        "timing": None,
        "model_name": None,
        "model_version": None,
        "raw_response_text": None,
        "runtime_seconds": None,
        "tool_calls": [],  # the baseline has no tools, by construction
        "tokens": {"input": None, "output": None, "total": None},
        "live_calls_reported": None,
        "retries": [],
        "failure": None,
        # Filled in below, on BOTH the failure and the success path. The same object
        # the agent arm writes per step (see ``model_telemetry``).
        "telemetry": None,
    }

    started = clock()
    try:
        response = complete_fn(prompt, adapter=adapter, **sent)
    except Exception as exc:  # a failure is data, not a reason to lose the run
        record["runtime_seconds"] = round(clock() - started, 6)
        record["failure"] = {
            "type": type(exc).__name__,
            "message": str(exc),
            "traceback": traceback.format_exc(),
        }
        record["ended_at"] = _utc(now)
        # A failed call still gets telemetry: the prompt size and the budget it was
        # built against are facts, and losing them would hide whether the call failed
        # because the prompt was too big.
        record["telemetry"] = model_telemetry(
            record, {}, prompt_info=prompt_info, budget=budget,
            deadline_s=deadline_s, model_module=model_module)
        if strict:
            raise StrictModeError(
                "strict mode: the model call failed (%s: %s). Nothing is recorded as a "
                "result." % (type(exc).__name__, exc)
            )
        return None, record

    record["runtime_seconds"] = round(clock() - started, 6)
    record["ended_at"] = _utc(now)

    if not isinstance(response, dict):
        response = {"text": response}

    record["raw_response_text"] = response.get("text")
    record["adapter_served"] = response.get("adapter", adapter)
    record["live_calls_reported"] = response.get("calls")
    # "as the provider reports it" first, then what we asked for.
    record["model_name"] = (
        response.get("model_reported")
        or response.get("model")
        or response.get("model_requested")
    )
    record["model_version"] = (
        response.get("model_version") or response.get("version")
        or response.get("model_reported")
    )
    # The parameters the provider actually used, which are what a reproduction needs —
    # not the ones we asked for. The ollama adapter returns its resolved options here.
    if isinstance(response.get("params"), dict):
        record["parameters_effective"] = dict(response["params"])
    if isinstance(response.get("request"), dict):
        record["provider_request"] = dict(response["request"])
    if response.get("runtime_s") is not None:
        record["provider_runtime_seconds"] = response["runtime_s"]
    record["timing"] = timing_breakdown(record, response)
    usage = response.get("usage")
    if isinstance(usage, dict):
        record["tokens"] = {
            "input": usage.get("input_tokens", usage.get("prompt_tokens")),
            "output": usage.get("output_tokens", usage.get("completion_tokens")),
            "total": usage.get("total_tokens"),
        }
        record["tokens_raw"] = dict(usage)

    record["context"] = context_check(record)
    record["telemetry"] = model_telemetry(
        record, response, prompt_info=prompt_info, budget=budget,
        deadline_s=deadline_s, model_module=model_module)

    # Whatever the adapter module last failed at, even when it swallowed the error and
    # degraded. CONTRACT §3.1 lets complete() never raise; that must not hide anything.
    last_error = _adapter_last_error()
    if last_error:
        record["adapter_last_error"] = last_error

    if strict:
        served = record["adapter_served"]
        if served != adapter:
            raise StrictModeError(
                "strict mode: adapter %r was requested but %r served the call%s. A live "
                "evaluation that quietly replays is fabricated data, so this run is "
                "aborted." % (adapter, served, (" (%s)" % last_error) if last_error else "")
            )
        if not record["live_calls_reported"]:
            raise StrictModeError(
                "strict mode: adapter %r reported %r live model calls, so no model "
                "actually answered%s. This run is aborted rather than recorded."
                % (adapter, record["live_calls_reported"],
                   (" (%s)" % last_error) if last_error else "")
            )

    return response, record


def _adapter_last_error():
    """``agent.model.LAST_ERROR`` if the adapter module exposes one."""
    module = sys.modules.get("agent.model")
    if module is None:
        return None
    value = getattr(module, "LAST_ERROR", None)
    return None if value is None else str(value)


def resolve_context_budget(num_ctx=None, model_module=None):
    """``(budget, problem)``. Never raises; exactly one of the two is None.

    ``budget`` carries the ceiling and the character budget **as agent/model.py
    computes them**, plus the resolved adapter config they were computed from, so the
    recorded run-config can be checked against the agent arm's byte for byte.
    """
    module = model_module
    if module is None:
        module, error = harness.load_model_module()
        if module is None:
            return None, error
    try:
        config = module.ollama_config(num_ctx=num_ctx)
        budget = harness.context_budget(config, model_module=module)
    except harness.ContextBudgetUnavailable as exc:
        return None, str(exc)
    except Exception as exc:  # noqa: BLE001 -- a budget is never guessed
        return None, ("agent.model could not produce a context budget (%s: %s). "
                      "No budget was invented." % (type(exc).__name__, exc))
    budget = dict(budget)
    budget["config"] = config
    budget["model_module"] = module
    return budget, None


def run_baseline(bundle_dir, scenario_id, complete_fn, run_id=None, adapter="replay",
                 max_chars=DEFAULT_MAX_CHARS, max_tokens=1024, now=None,
                 forbidden_terms=(), strict=False, parameters=None, clock=time.monotonic,
                 freeze=None, experiment="A", budget_chars=None, with_inventory=True,
                 context_budget=None, enforce_prompt_budget=None):
    """Build the prompt, make EXACTLY ONE model call, and return the baseline record.

    ``experiment`` is "A" (full bundle, as much as fits — CONTRACT-CHANGES C-007) or "B"
    (matched evidence: the subset rule MS-1 selects, which the agent arm is given too).
    The two are separate experiments and their results are never merged.
    """
    bundle, problems = read_bundle(bundle_dir)
    subset_manifest = None
    if experiment == "B":
        if not budget_chars:
            raise ValueError("experiment B needs a declared budget_chars")
        bundle, subset_manifest = select_subset(bundle, budget_chars)

    # The context ceiling and character budget, from agent/model.py, by the same call
    # the agent arm makes. Resolved even on the replay adapter: a replayed run that
    # recorded a different budget from a live one would not be a rehearsal of anything.
    budget_problem = None
    if context_budget is None:
        context_budget, budget_problem = resolve_context_budget(
            (parameters or {}).get("context_length"))
    if budget_problem:
        problems.append(
            "CONTEXT BUDGET UNAVAILABLE: %s. This run's prompt was NOT held to the "
            "ceiling the agent arm uses, and its telemetry cannot say whether the "
            "prompt was truncated. It is not comparable with an agent run."
            % budget_problem)
    context_budget = context_budget or {}

    # Experiment B exists to put both arms under the same limit, so there the prompt
    # is capped at the shared budget. In experiment A the baseline is deliberately
    # given the whole bundle and is EXPECTED to overrun — that overrun is C-007's
    # finding, not a bug, and engineering it away would delete the measurement.
    if enforce_prompt_budget is None:
        enforce_prompt_budget = experiment == "B"
    prompt_cap = max_chars
    if enforce_prompt_budget and context_budget.get("prompt_char_budget"):
        prompt_cap = min(max_chars or context_budget["prompt_char_budget"],
                         context_budget["prompt_char_budget"])

    # Derived from `bundle`, which IS the matched subset in experiment B. Never from
    # the full bundle there: see build_inventory.
    inventory = build_inventory(bundle) if with_inventory else None
    prompt, prompt_info = build_prompt(bundle, max_chars=prompt_cap, inventory=inventory)

    # Answer leakage is checked BEFORE the call. A prompt that names the scenario, its
    # family or its ground truth measures nothing, so the run is abandoned, not recorded.
    terms = list(forbidden_terms) or leakage_terms(bundle_dir=bundle_dir)
    leaked = find_leaked_terms(prompt, terms)
    if leaked:
        raise PromptLeakage(leaked, prompt[:400])

    call_parameters = dict(parameters or {})
    call_parameters.setdefault("max_tokens", max_tokens)

    guarded = SingleCall(complete_fn)
    response, call_record = call_model(
        guarded, prompt, adapter,
        parameters=call_parameters, strict=strict, clock=clock, now=now,
        prompt_info=prompt_info, budget=context_budget,
        model_module=context_budget.get("model_module"),
    )
    if response is None:
        response = {}
        problems.append(
            "the model call failed: %s: %s"
            % (call_record["failure"]["type"], call_record["failure"]["message"])
        )
    context = call_record.get("context") or {}
    if context.get("truncation_suspected"):
        problems.append("PARTIAL EVIDENCE: %s" % context.get("note"))
    if call_record["parameters_requested_but_not_applied"]:
        problems.append(
            "these generation parameters were requested but the adapter does not take "
            "them, so they were NOT applied: %s"
            % ", ".join(sorted(call_record["parameters_requested_but_not_applied"]))
        )
    text = response.get("text")
    diagnosis, parse_failure_reason = extract_diagnosis(text)
    if parse_failure_reason is not None:
        # A parse failure is NOT an abstention. The model did not decline to answer; it
        # failed to answer in the shape it was asked for. Kept in its own bucket so it
        # can never be counted as correct, incorrect, or a deliberate "I don't know".
        abstained, abstention_reason = False, "not applicable: the response did not parse"
        parse_failure = {
            "reason": parse_failure_reason,
            "raw_response_text": text,
            "raw_response_chars": len(text) if text is not None else 0,
            "note": "never scored as a diagnosis, an abstention, or a correctness outcome",
        }
        problems.append("PARSE FAILURE: %s" % parse_failure_reason)
    else:
        abstained, abstention_reason = harness.detect_abstention(diagnosis, None)
        parse_failure = None

    base_run_id = run_id or ("%s-baseline" % os.path.basename(os.path.normpath(bundle_dir)))

    telemetry = call_record.get("telemetry") or {}
    if telemetry.get("truncated") is True:
        problems.append(
            "TRUNCATED: the provider counted %s input tokens against a ceiling of %s, "
            "so the prompt was silently cut and the model did not read all the "
            "evidence this run was given. This run is NOT a clean result and the "
            "harness flags it as such."
            % (telemetry.get("prompt_tokens"), telemetry.get("input_token_ceiling")))
    if prompt_info.get("evidence_omitted"):
        problems.append(
            "%d of %d evidence unit(s) did not fit the prompt and were dropped before "
            "the call: %s"
            % (prompt_info["evidence_omitted"], prompt_info["evidence_total"],
               ", ".join(prompt_info["evidence_omitted_ids"][:5])
               + (" ..." if prompt_info["evidence_omitted"] > 5 else "")))

    effective = call_record.get("parameters_effective") or {}
    run_config = {
        # Same keys as the agent arm's run-config.json, so the two are diffable.
        "adapter_requested": adapter,
        "adapter_resolved": call_record["adapter_served"] or adapter,
        "strict": bool(strict),
        "model_requested": (parameters or {}).get("model") or effective.get("model"),
        "model_reported": call_record["model_name"],
        "num_ctx": context_budget.get("num_ctx"),
        "num_predict": effective.get("num_predict"),
        "temperature": effective.get("temperature", (parameters or {}).get("temperature")),
        "seed": effective.get("seed", (parameters or {}).get("seed")),
        "input_token_ceiling": context_budget.get("input_token_ceiling"),
        "prompt_char_budget": context_budget.get("prompt_char_budget"),
        "chars_per_token_assumed": context_budget.get("chars_per_token_assumed"),
        "chars_per_token_measured": context_budget.get("chars_per_token_measured"),
        # The baseline is one prompt by construction (CONTRACT §5), so these are 1,
        # not unknown.
        "step_budget": 1,
        "time_budget_s": None,
        "per_call_timeout_s": None,
        "min_evidence": None,
        "max_tool_errors": None,
        "any_step_truncated": telemetry.get("truncated"),
        "budget_source": context_budget.get("source"),
        "budget_enforced_on_prompt": bool(enforce_prompt_budget),
        "prompt_cap_applied_chars": prompt_cap,
        "selection_budget_chars": budget_chars if experiment == "B" else None,
        "budget_unavailable_reason": budget_problem,
    }

    return {
        "baseline_record_version": BASELINE_RECORD_VERSION,
        "run_id": base_run_id,
        "scenario_id": scenario_id,
        "arm": "baseline",
        "bundle_dir": bundle_dir,
        "prompt_version": PROMPT_VERSION,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "prompt_chars": prompt_info["prompt_chars"],
        "prompt_truncated": prompt_info["truncated"],
        "prompt_characters_dropped": prompt_info["characters_dropped"],
        "experiment": experiment,
        "experiment_note": (
            "A: full bundle, as much as fits at the declared context size. Compares an "
            "agent that reads selectively against a single prompt that cannot hold the "
            "evidence — not like-for-like (CONTRACT-CHANGES C-007)."
            if experiment == "A" else
            "B: matched evidence. Both arms receive the same subset, chosen by rule %s "
            "(eval/SELECTION-RULE.md) without consulting the catalogue or the true "
            "cause. Never merged with experiment A." % SELECTION_RULE_ID
        ),
        "selection_rule": SELECTION_RULE_ID if experiment == "B" else None,
        "subset_manifest": subset_manifest,
        "inventory": inventory,
        "inventory_basis": (
            None if inventory is None else
            ("the matched subset — identical to the agent arm's" if experiment == "B"
             else "the full bundle; in experiment A the arms legitimately see "
                  "different evidence, so their inventories differ (C-007)")
        ),
        "evidence_bundle": count_bundle(bundle),
        "leakage_check": {
            "terms_checked": terms,
            "leaked": [],
            "note": "the prompt was searched for these strings before the call; none occurred",
        },
        "freeze": freeze,
        "run_config": run_config,
        "adapter_requested": adapter,
        # The adapter that ACTUALLY served the call, never the one that was asked for.
        "model_adapter": call_record["adapter_served"] or adapter,
        "model_name": call_record["model_name"],
        "model_version": call_record["model_version"],
        "strict": bool(strict),
        "runtime_model_calls": call_record["live_calls_reported"] or 0,
        "model_calls": [call_record],
        "loop": False,
        "tools_used": [],
        "citations_checked": False,
        "steps_used": 1,
        "step_budget": 1,
        "stop_reason": "single_prompt",
        "exit_code": 0 if call_record["failure"] is None else 1,
        "raw_response": text,
        "diagnosis": diagnosis,
        "parse_failure": parse_failure,
        "abstained": abstained,
        "abstention_reason": abstention_reason,
        "claims": [],
        "built_at": now,
        "problems": problems,
        "note": (
            "Single-prompt baseline: no loop, no tools, no checker. Citation validity is "
            "UNCHECKED for this arm, which is not the same as valid. This compares the whole "
            "agent workflow against a single-prompt read of the same evidence; it does not "
            "isolate the loop alone."
        ),
    }


# ----------------------------------------------------------------- the adapter


def load_model_complete(project_root=PROJECT_ROOT):
    """Return ``(complete, error)``. ``agent/model.py`` is another workstream's file."""
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    try:
        from agent import model  # noqa: WPS433
    except ImportError as exc:
        return None, (
            "could not import agent.model (%s).\n"
            "The model adapter is built by another workstream (CONTRACT §3.1). Until it "
            "exists, the baseline cannot run. Nothing has been written and no response has "
            "been invented." % exc
        )
    complete = getattr(model, "complete", None)
    if not callable(complete):
        return None, "agent.model has no callable complete(); see CONTRACT §3.1"
    return complete, None


# ------------------------------------------------------------------- bundle io


def scenario_id_for(bundle_dir, explicit, known_scenario_ids=()):
    """Resolve the scenario a bundle belongs to, in descending order of trust.

    ``--scenario-id``, then a ``manifest.json`` in the bundle (CONTRACT §2.5), then the
    folder's own name — but only when that name is a scenario the catalogue actually
    lists, so that a run-id folder is never silently mistaken for a scenario.
    """
    if explicit:
        return explicit, None
    manifest, error = harness.read_json(os.path.join(bundle_dir, "manifest.json"))
    if error is None and isinstance(manifest, dict) and manifest.get("scenario_id"):
        return manifest["scenario_id"], None
    name = os.path.basename(os.path.normpath(bundle_dir))
    if name in known_scenario_ids:
        return name, None
    return None, (
        "no scenario_id for %s: pass --scenario-id, or put a manifest.json with one in the "
        "bundle (CONTRACT §2.5). The folder name %r is not a scenario_id in the catalogue."
        % (bundle_dir, name)
    )


def build_parser():
    parser = argparse.ArgumentParser(
        description="Single-prompt baseline: the same evidence, one prompt, no loop/tools/checker.",
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--bundle", help="one evidence folder (logs/, traces/, deploys/)")
    source.add_argument("--bundles-root", help="a directory of such folders; each is run once")
    parser.add_argument("--scenario-id", default=None,
                        help="needed when neither a manifest.json nor the folder name says it")
    parser.add_argument("--catalogue", default=os.path.join(PROJECT_ROOT, "faults", "catalogue.json"),
                        help="used only to confirm that a bundle folder name is a real scenario_id")
    parser.add_argument("--run-id", default=None, help="overrides the default <bundle>-baseline")
    # Not a fixed choice list: CONTRACT §3.1 names two adapters today, and a third (a
    # local Ollama one, say) is a contract change the model owner makes. When it lands,
    # this passes the name straight through instead of needing an edit here.
    parser.add_argument("--adapter", default="replay",
                        help="adapter to request, e.g. replay, anthropic")
    parser.add_argument("--strict", action="store_true",
                        help="the requested adapter IS the adapter: abort (exit 4) if "
                             "anything else serves the call, or if no live call happened")
    parser.add_argument("--out-dir", default=os.path.join(PROJECT_ROOT, "results", "baseline"))
    parser.add_argument("--call-log-dir", default=os.path.join(PROJECT_ROOT, DEFAULT_CALL_LOG_DIR),
                        help="where per-call provenance is written, under evidence/")
    parser.add_argument("--freeze-id", default=None,
                        help="human label for the freeze this run was produced under")
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    parser.add_argument("--max-tokens", type=int, default=1024)
    parser.add_argument("--model", default=None, help="model name to request of the adapter")
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--context-length", type=int, default=None, dest="context_length")
    parser.add_argument("--experiment", default="A", choices=["A", "B"],
                        help="A: full bundle, as much as fits (C-007). "
                             "B: matched-evidence subset chosen by rule %s "
                             "(eval/SELECTION-RULE.md). Reported separately, never merged."
                             % SELECTION_RULE_ID)
    parser.add_argument("--budget-chars", type=int, default=None,
                        help="experiment B: the character budget rule %s selects within. "
                             "Omit to derive it from --context-length (SELECTION-RULE §3a)."
                             % SELECTION_RULE_ID)
    parser.add_argument("--no-inventory", dest="inventory", action="store_false",
                        help="omit the read-only inventory from the prompt")
    parser.add_argument("--write-subset", default=None, metavar="DIR",
                        help="experiment B: materialise the selected subset under DIR so the "
                             "agent arm can be pointed at the same bytes")
    parser.add_argument("--no-warm-up", dest="warm_up", action="store_false",
                        help="skip the warm-up call; the first scenario then carries the "
                             "model-load cost in its runtime")
    parser.add_argument("--now", default=None, help="timestamp to record (kept out of the clock for tests)")
    parser.add_argument("--quiet", action="store_true")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    complete, error = load_model_complete()
    if complete is None:
        print(error, file=sys.stderr)
        return 3

    if args.bundle:
        bundles = [args.bundle]
    else:
        if not os.path.isdir(args.bundles_root):
            print("not a directory: %s" % args.bundles_root, file=sys.stderr)
            return 3
        bundles = [
            os.path.join(args.bundles_root, name)
            for name in sorted(os.listdir(args.bundles_root))
            if os.path.isdir(os.path.join(args.bundles_root, name))
        ]
        if not bundles:
            print("no evidence bundles under %s" % args.bundles_root, file=sys.stderr)
            return 3

    if len(bundles) > 1 and args.run_id:
        print("--run-id cannot be used with --bundles-root", file=sys.stderr)
        return 2

    known, catalogue_problems = harness.load_catalogue(args.catalogue, "all")
    known_ids = {scenario["scenario_id"] for scenario in known}
    if not known_ids and not args.quiet:
        for problem in catalogue_problems:
            print("note: %s" % problem, file=sys.stderr)

    by_id = {scenario["scenario_id"]: scenario for scenario in known}
    freeze = harness.freeze_stamp(args.freeze_id)
    parameters = {
        "max_tokens": args.max_tokens,
        "model": args.model,
        "temperature": args.temperature,
        "seed": args.seed,
        "context_length": args.context_length,
    }

    if args.experiment == "B" and not args.budget_chars:
        if not args.context_length:
            print("experiment B needs --budget-chars, or --context-length to derive it "
                  "from. An undeclared budget is not a rule (eval/SELECTION-RULE.md §5).",
                  file=sys.stderr)
            return 2
        try:
            shared = harness.context_budget_for_num_ctx(args.context_length)
        except harness.ContextBudgetUnavailable as exc:
            print("cannot derive a budget: %s" % exc, file=sys.stderr)
            return 3
        args.budget_chars = int(shared["prompt_char_budget"] / PROMPT_RENDER_OVERHEAD)
        if not args.quiet:
            print("budget from agent.model (the SAME functions the agent arm calls): "
                  "num_ctx %d -> ceiling %d input tokens -> prompt budget %d chars -> "
                  "%d evidence chars after this prompt's measured %.2fx render overhead "
                  "— eval/ARM-PARITY.md, SELECTION-RULE §3a"
                  % (args.context_length, shared["input_token_ceiling"],
                     shared["prompt_char_budget"], args.budget_chars,
                     PROMPT_RENDER_OVERHEAD))

    # Pay the model-load cost before any scenario is timed, so a cold start is never
    # folded into a scenario's runtime.
    warm_up_record = None
    if args.warm_up:
        warm_up_record = warm_up(complete, args.adapter, parameters=parameters, now=args.now)
        if not args.quiet:
            print("warm-up: adapter %s, %.2fs (not attributed to any scenario)"
                  % (warm_up_record["adapter_served"],
                     warm_up_record["runtime_seconds"] or 0.0))

    exit_code = 0
    for bundle_dir in bundles:
        scenario_id, scenario_error = scenario_id_for(bundle_dir, args.scenario_id, known_ids)
        if scenario_id is None:
            print(scenario_error, file=sys.stderr)
            exit_code = max(exit_code, 3)
            continue

        scenario = by_id.get(scenario_id, {})
        terms = leakage_terms(
            scenario_id=scenario_id,
            family=scenario.get("family"),
            true_cause=scenario.get("true_cause"),
            bundle_dir=bundle_dir,
        )
        if not scenario and not args.quiet:
            print("note: %s is not in the catalogue; the leakage check can only use its "
                  "id and folder name, not its family or true_cause" % scenario_id,
                  file=sys.stderr)

        try:
            record = run_baseline(
                bundle_dir, scenario_id, complete,
                run_id=args.run_id, adapter=args.adapter, max_chars=args.max_chars,
                max_tokens=args.max_tokens, now=args.now,
                forbidden_terms=terms, strict=args.strict, parameters=parameters,
                freeze=freeze, experiment=args.experiment,
                budget_chars=args.budget_chars, with_inventory=args.inventory,
            )
        except PromptLeakage as exc:
            print("ANSWER LEAKAGE in %s: %s" % (bundle_dir, exc), file=sys.stderr)
            return 4
        except StrictModeError as exc:
            print("STRICT MODE: %s" % exc, file=sys.stderr)
            return 4

        if args.write_subset and record["subset_manifest"]:
            subset_dir = os.path.join(args.write_subset, scenario_id)
            full, _ = read_bundle(bundle_dir)
            subset, manifest = select_subset(full, args.budget_chars)
            stamped = write_subset(subset, manifest, subset_dir, scenario_id)
            record["subset_dir"] = subset_dir
            record["subset_sha256"] = stamped["subset_sha256"]
            if not args.quiet:
                print("   subset (%s) -> %s  sha %s"
                      % (SELECTION_RULE_ID, subset_dir, stamped["subset_sha256"][:16]))

        if warm_up_record is not None:
            # Recorded, but kept out of the scenario's own timing.
            record["warm_up"] = warm_up_record
        out_path = os.path.join(args.out_dir, "%s.json" % record["run_id"])
        harness.write_json(out_path, record)
        # Per-call provenance lives under evidence/ so a document can cite it directly,
        # separately from the result it produced.
        call_log_path = os.path.join(args.call_log_dir, "%s.json" % record["run_id"])
        harness.write_json(call_log_path, {
            "run_id": record["run_id"],
            "scenario_id": scenario_id,
            "arm": "baseline",
            "freeze": freeze,
            "prompt_version": PROMPT_VERSION,
            "prompt_sha256": record["prompt_sha256"],
            "experiment": record["experiment"],
            "warm_up": warm_up_record,
            "calls": record["model_calls"],
        })

        if not args.quiet:
            print("baseline %s (scenario %s) -> %s" % (record["run_id"], scenario_id, out_path))
            print("   adapter requested: %s   served: %s   live calls: %s"
                  % (record["adapter_requested"], record["model_adapter"],
                     record["runtime_model_calls"]))
            print("   model: %s %s   prompt chars: %d%s"
                  % (record["model_name"] or "(not reported)",
                     record["model_version"] or "",
                     record["prompt_chars"],
                     "  [TRUNCATED]" if record["prompt_truncated"] else ""))
            telemetry = (record["model_calls"][0] or {}).get("telemetry") or {}
            if telemetry.get("truncated") is True:
                print("   *** TRUNCATED: %s input tokens >= ceiling %s. NOT A CLEAN "
                      "RESULT. ***" % (telemetry.get("prompt_tokens"),
                                       telemetry.get("input_token_ceiling")))
            elif telemetry.get("truncated") is None:
                print("   truncation: UNKNOWN (no input token count was reported) — "
                      "unknown is not clean")
            else:
                print("   truncation: none (%s input tokens, ceiling %s)"
                      % (telemetry.get("prompt_tokens"),
                         telemetry.get("input_token_ceiling")))
            print("   leakage check: %d term(s) searched, none found"
                  % len(record["leakage_check"]["terms_checked"]))
            print("   diagnosis: %s" % (record["diagnosis"] or "(none extracted)"))
            print("   abstained: %s (%s)" % (record["abstained"], record["abstention_reason"]))
            print("   call log: %s" % call_log_path)
            for problem in record["problems"]:
                print("   note: %s" % problem)
        if record["problems"]:
            exit_code = max(exit_code, 1)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
