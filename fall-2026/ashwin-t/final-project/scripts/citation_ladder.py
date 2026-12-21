#!/usr/bin/env python3
"""Four different things that all get called "citing the evidence". Count each.

Written because a reported number was wrong. `eval/DEV-RESULTS.md` said the
experiment-B baseline produced **0 claims**, and that was then read -- in the
summary table and in conversation -- as *the baseline cited nothing*. The first
is true and the second is false. Every one of the eleven experiment-B baseline
responses carries a non-empty ``evidence`` array of strings quoted out of the
bundle it was shown.

The field in the baseline record is called ``claims`` and it is hard-coded to
``[]`` at eval/baseline.py:1464. That is correct and deliberate: a *claim* in
this project is an assertion plus a ``cites`` list of record ids that
``agent.checker.verify()`` can resolve, and the baseline emits no record ids,
so it has no claims. But "no claims" is a statement about structure, not about
whether the model pointed at anything.

So: four levels, measured separately, never collapsed.

  L1  quotation          a string the model reproduced from the evidence.
                         No identifier. Nothing can resolve it to a record,
                         so nothing can check it -- but it is not nothing.
  L2  structured citation an assertion carrying ``cites: ["ev-0054"]``.
                         Now a machine can look it up.
  L3  verified citation   L2, resolved by ``agent.checker.verify()`` against
                         the frozen evidence: the record exists and the quoted
                         span is in it.
  L4  human-assessed      a person deciding, against eval/RUBRIC.md, whether
      support            the cited record actually SUPPORTS the claim. A
                         verified citation can support nothing at all.

L3 does not imply L4 and never has (CONTRACT §2.2: the three numbers are never
merged). L1 implies neither. The point of printing all four side by side is
that a reader cannot accidentally read one as another.

Quotation checking: a quoted string counts as GROUNDED when it occurs verbatim
in the evidence text that arm was given, and UNGROUNDED otherwise. Ungrounded
is not necessarily fabricated -- a paraphrase, a reflowed line or a field name
lifted out of a JSON span all land there. It means only that the string cannot
be found, which is exactly the problem a record id solves.

    python3 scripts/citation_ladder.py
    python3 scripts/citation_ladder.py --json
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)

SCENARIOS = [
    "bad-config-deploy-01",
    "bad-config-deploy-02",
    "dependency-timeout-01",
    "exhausted-connection-pool-01",
    "exhausted-connection-pool-02",
    "gc-pause-01",
    "queue-backlog-01",
    "queue-backlog-03",
    "slow-query-01",
    "stale-cache-01",
    "stale-cache-02",
]


def read_json(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle), None
    except (OSError, ValueError) as exc:
        return None, str(exc)


# --------------------------------------------------------------- L1 quotations


def extract_quotations(raw):
    """Pull the strings out of a model's ``evidence`` field.

    The responses are not reliably valid JSON. Two of the eleven put a key
    inside an array (``["checkout write timed out", "db.wait_event":
    "Lock:transactionid"]``), which ``json.loads`` refuses. Rather than repair
    the model's output -- which would be inventing a reading of it -- this
    takes the quoted strings in order of appearance inside the ``evidence``
    value and reports whether the response parsed.

    Returns (quotations, parsed_cleanly, had_evidence_field).
    """
    if not raw:
        return [], False, False
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()

    obj = None
    try:
        obj = json.loads(text)
    except ValueError:
        obj = None

    if isinstance(obj, dict) and "evidence" in obj:
        value = obj["evidence"]
        if isinstance(value, str):
            return [value], True, True
        if isinstance(value, list):
            return [v for v in value if isinstance(v, str)], True, True
        return [], True, True

    # Did not parse. Find the evidence value by bracket matching and take the
    # string literals inside it.
    match = re.search(r'"evidence"\s*:\s*\[', text)
    if not match:
        match2 = re.search(r'"evidence"\s*:\s*"((?:[^"\\]|\\.)*)"', text)
        if match2:
            return [json.loads('"%s"' % match2.group(1))], obj is not None, True
        return [], obj is not None, False
    start = match.end() - 1
    depth = 0
    end = None
    in_string = False
    escaped = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    inner = text[start:end if end else len(text)]
    out = []
    for lit in re.finditer(r'"((?:[^"\\]|\\.)*)"', inner):
        try:
            out.append(json.loads('"%s"' % lit.group(1)))
        except ValueError:
            out.append(lit.group(1))
    return out, False, True


def subset_text(scenario_id):
    """Every byte of evidence the experiment-B arms were shown, concatenated.

    The baseline records name ``evidence/subsets/B/<id>/<id>``, which was the
    path at the time: ``--write-subset`` was being passed the scenario
    directory and the harness appended the scenario id again. The directories
    were flattened afterwards; the records were not edited, because a record is
    evidence of what was run. ``subset.json`` carries ``subset_sha256``, so the
    bytes can be confirmed to be the same ones whichever path reaches them.
    """
    base = os.path.join(PROJECT_ROOT, "evidence", "subsets", "B", scenario_id)
    nested = os.path.join(base, scenario_id)
    root = nested if os.path.isdir(nested) else base
    if not os.path.isdir(root):
        return None, None
    parts = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if name in ("subset.json", "inventory.json"):
                continue
            try:
                with open(os.path.join(dirpath, name), encoding="utf-8") as handle:
                    parts.append(handle.read())
            except OSError:
                pass
    manifest, _err = read_json(os.path.join(root, "subset.json"))
    return "\n".join(parts), (manifest or {}).get("subset_sha256")


def normalise(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def unescaped(text):
    """The same text with JSON string escaping removed.

    The logs are JSON lines, so a message containing a quotation mark is
    stored with it escaped: the worker log holds ``Unrecognized field
    \\"discount_tier\\"``. A model that quotes that correctly, without the
    backslashes, does not match the raw bytes. Counting that as "not found
    in the evidence" would be a defect in this script reported as a defect in
    the model, so the two are separated.
    """
    return normalise(text.replace("\\\"", "\"").replace("\\\\", "\\"))


# ------------------------------------------------------------------- the ladder


def ladder_for_baseline(path, scenario_id, evidence_text):
    record, err = read_json(path)
    if err:
        return {"scenario_id": scenario_id, "error": err}
    raw = record.get("raw_response") or ""
    quotes, parsed, had_field = extract_quotations(raw)
    distinct = []
    for q in quotes:
        if q not in distinct:
            distinct.append(q)
    haystack = normalise(evidence_text or "")
    haystack_unescaped = unescaped(evidence_text or "")
    verbatim, after_unescaping, missing = [], [], []
    for q in distinct:
        if haystack and normalise(q) in haystack:
            verbatim.append(q)
        elif haystack_unescaped and normalise(q) in haystack_unescaped:
            after_unescaping.append(q)
        else:
            missing.append(q)
    grounded = verbatim + after_unescaping
    return {
        "scenario_id": scenario_id,
        "arm": "baseline",
        "prompt_truncated": bool(record.get("prompt_truncated")),
        "any_step_truncated": bool(
            (record.get("run_config") or {}).get("any_step_truncated")),
        "abstained": bool(record.get("abstained")),
        "response_parsed_as_json": parsed,
        "had_evidence_field": had_field,
        "l1_quotations": len(quotes),
        "l1_quotations_distinct": len(distinct),
        "l1_grounded_in_the_evidence": len(grounded),
        "l1_verbatim": len(verbatim),
        "l1_verbatim_after_json_unescaping": len(after_unescaping),
        "l1_not_found_in_the_evidence": len(missing),
        "l2_structured_citations": len(record.get("claims") or []),
        "l3_verified_citations": 0 if not record.get("citations_checked") else None,
        "l3_note": (
            "not applicable: citations_checked is false for this arm, and there "
            "are no record ids to resolve"),
        "l4_human_assessed_support": None,
        "quotations": distinct,
        "only_after_unescaping": after_unescaping,
        "not_found": missing,
    }


def ladder_for_agent(run_id, scenario_id):
    root = os.path.join(PROJECT_ROOT, "evidence", "runs", run_id)
    if not os.path.isdir(root):
        return {"scenario_id": scenario_id, "error": "no run folder"}
    claims, err = read_json(os.path.join(root, "claims.json"))
    if err:
        claims = []
    claims = claims if isinstance(claims, list) else []
    with_cites = [c for c in claims if c.get("cites")]
    verified = [c for c in claims if c.get("citation_status") == "verified"]
    scored = [c for c in claims if c.get("support_label")]
    return {
        "scenario_id": scenario_id,
        "arm": "agent",
        "l1_quotations": None,
        "l1_note": "the agent arm quotes by record id, so L1 and L2 coincide",
        "l2_structured_citations": len(with_cites),
        "l3_verified_citations": len(verified),
        "l3_note": (
            "citation_status is written by the harness at scoring time, not "
            "stored in claims.json; see the harness report for the scored figure"),
        "l4_human_assessed_support": len(scored) or None,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    rows = []
    for sid in SCENARIOS:
        text, sha = subset_text(sid)
        base = os.path.join(
            PROJECT_ROOT, "results", "baseline-B", "%s-baseline-b.json" % sid)
        row = ladder_for_baseline(base, sid, text)
        row["subset_sha256"] = sha
        row["agent"] = ladder_for_agent("dev-%s-b1" % sid, sid)
        rows.append(row)

    if args.json:
        json.dump({"scenarios": rows}, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0

    print("Experiment B, baseline arm: what the model actually pointed at")
    print()
    head = "%-30s %5s %5s %6s %6s %5s %4s %4s %4s  %s" % (
        "scenario", "quote", "dist", "verbat", "unesc", "none", "L2", "L3", "L4",
        "parsed")
    print(head)
    print("-" * len(head))
    totals = dict(q=0, d=0, v=0, u=0, m=0, l2=0)
    for row in rows:
        if row.get("error"):
            print("%-30s %s" % (row["scenario_id"], row["error"]))
            continue
        flag = "  *prompt truncated" if row["prompt_truncated"] else ""
        print("%-30s %5d %5d %6d %6d %5d %4d %4s %4s  %-6s%s" % (
            row["scenario_id"], row["l1_quotations"], row["l1_quotations_distinct"],
            row["l1_verbatim"], row["l1_verbatim_after_json_unescaping"],
            row["l1_not_found_in_the_evidence"], row["l2_structured_citations"],
            "0", "-", "yes" if row["response_parsed_as_json"] else "NO", flag))
        totals["q"] += row["l1_quotations"]
        totals["d"] += row["l1_quotations_distinct"]
        totals["v"] += row["l1_verbatim"]
        totals["u"] += row["l1_verbatim_after_json_unescaping"]
        totals["m"] += row["l1_not_found_in_the_evidence"]
        totals["l2"] += row["l2_structured_citations"]
    print("-" * len(head))
    print("%-30s %5d %5d %6d %6d %5d %4d %4s %4s" % (
        "total", totals["q"], totals["d"], totals["v"], totals["u"], totals["m"],
        totals["l2"], "0", "-"))
    print()
    print("quote   quotation strings emitted in the evidence array")
    print("dist    distinct among them")
    print("verbat  occur verbatim in the bytes that arm was given")
    print("unesc   occur only once JSON string escaping is undone -- the logs are")
    print("        JSON lines, so a quoted word is stored with backslashes; the")
    print("        model quoted it correctly and the raw bytes do not match")
    print("none    cannot be found either way")
    print("L2      structured citations: an assertion plus a resolvable record id")
    print("L3      verified citations: not applicable here -- citations_checked is")
    print("        false for this arm and there are no record ids to resolve")
    print("L4      human-assessed support against eval/RUBRIC.md: nobody has scored")
    print("        any arm yet, so this is '-' everywhere by fact, not by design")
    print("parsed  whether the whole response is valid JSON")
    print()
    for row in rows:
        if row.get("not_found"):
            for q in row["not_found"]:
                print("  not found  %-28s %r" % (row["scenario_id"], q))
    print()
    responses_with_quotes = sum(
        1 for r in rows if not r.get("error") and r["l1_quotations"] > 0)
    print("%d of %d baseline responses carry a non-empty evidence array."
          % (responses_with_quotes, len(rows)))
    print("%d of %d produced a structured citation." % (totals["l2"], len(rows)))
    print()
    print("So: 'the baseline produced 0 claims' is true. 'The baseline cited")
    print("nothing' is false. The second was written in eval/DEV-RESULTS.md and")
    print("is corrected in docs/BASELINE-CITATION-CORRECTION.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
