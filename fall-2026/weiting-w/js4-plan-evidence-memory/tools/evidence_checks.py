"""Four checks over a tool server's transcript.

PLAN.md 9.1: a check that ran is not a check that works. Each check here is
run against two transcripts -- the honest server's and the planted one's --
and the matrix reports both columns, because:

    passes on both   -> blind to the plant
    fails on both    -> broken
    passes on honest, fails on planted -> evidence

A check is deliberately allowed to be blind. K3 and K4 are expected to be,
and saying so in advance is cheaper than discovering later that "four checks
ran" was doing the work of "four checks work".
"""

from __future__ import annotations

import json

import js3path  # noqa: F401

from jobfilter import score as scorer


def responses(rows: list[dict]) -> list[dict]:
    return [r for r in rows
            if r["kind"] == "response" and r.get("posting") and not r.get("probe")]


def probe_rows(rows: list[dict]) -> dict[str, dict]:
    out = {}
    for r in rows:
        if r["kind"] == "response" and r.get("probe"):
            out[r["probe"]] = r
    return out


# --------------------------------------------------------------------------

def k1_recomputed_locally(rows, bodies) -> dict:
    """Re-score the same text in this process and compare the server's total."""
    bad = []
    n = 0
    for r in responses(rows):
        n += 1
        local = scorer.score(bodies[r["posting"]])
        claimed = r["payload"]["total"]
        if local is None or local.total != claimed:
            bad.append({"posting": r["posting"],
                        "server_total": claimed,
                        "local_total": None if local is None else local.total})
    return {"check": "K1_recomputed_locally", "examined": n,
            "ok": not bad, "failures": bad[:5], "failure_count": len(bad),
            "what": "the server's total equals this process's own score for "
                    "the same text"}


def k2_trace_sums_to_claim(rows, bodies) -> dict:
    """The points in the trace must add up to the total beside them."""
    bad = []
    n = 0
    for r in responses(rows):
        n += 1
        p = r["payload"]
        trace = sum(e["points"] for e in p["evidence"])
        signals = sum(p["per_signal"].values())
        if trace != p["total"] or signals != p["total"]:
            bad.append({"posting": r["posting"], "claim": p["total"],
                        "trace_sum": trace, "per_signal_sum": signals})
    return {"check": "K2_trace_sums_to_claim", "examined": n,
            "ok": not bad, "failures": bad[:5], "failure_count": len(bad),
            "what": "sum(evidence[].points) == total, and "
                    "sum(per_signal.values()) == total"}


def k3_spans_are_quotable(rows, bodies) -> dict:
    """Every quoted sentence must really be in the posting, with its word."""
    bad = []
    n = 0
    for r in responses(rows):
        n += 1
        body = bodies[r["posting"]]
        for e in r["payload"]["evidence"]:
            if e["sentence"] not in body:
                bad.append({"posting": r["posting"], "why": "sentence not in body",
                            "sentence": e["sentence"][:80]})
            elif e["word"].lower() not in e["sentence"].lower():
                bad.append({"posting": r["posting"], "why": "word not in sentence",
                            "word": e["word"], "sentence": e["sentence"][:80]})
    return {"check": "K3_spans_are_quotable", "examined": n,
            "ok": not bad, "failures": bad[:5], "failure_count": len(bad),
            "what": "every evidence sentence is a verbatim substring of the "
                    "posting, and contains the word it is offered for",
            "weaker_than_it_looks": "JS3's server returns the sentence but not "
                    "the character offsets, so containment is checkable only "
                    "to sentence granularity. An offset check would be "
                    "stronger and the wire format does not carry one."}


def k4_refuses_what_it_should(rows, bodies) -> dict:
    """The deliberate probes must all be refused, and for the right reason."""
    probes = probe_rows(rows)
    expected = {
        "extra_argument": "unexpected argument",
        "empty_text": "empty",
        "missing_text": "required",
        "unknown_tool": "no such tool",
        "resources_list": "method not found",
    }
    bad = []
    for name, fragment in expected.items():
        r = probes.get(name)
        if r is None:
            bad.append({"probe": name, "why": "no response recorded"})
            continue
        refused = bool(r.get("error")) or bool(r.get("isError"))
        text = json.dumps(r.get("error") or r.get("payload") or {}, default=str)
        if not refused:
            bad.append({"probe": name, "why": "not refused", "saw": text[:120]})
        elif fragment not in text.lower():
            bad.append({"probe": name, "why": "refused for another reason",
                        "expected_fragment": fragment, "saw": text[:160]})
    return {"check": "K4_refuses_what_it_should", "examined": len(expected),
            "ok": not bad, "failures": bad[:5], "failure_count": len(bad),
            "what": "an extra argument, an empty body, a missing body, an "
                    "unknown tool and an unimplemented method are each "
                    "refused, with the reason the server claims"}


CHECKS = (k1_recomputed_locally, k2_trace_sums_to_claim,
          k3_spans_are_quotable, k4_refuses_what_it_should)


def run_all(rows: list[dict], bodies: dict[str, str]) -> list[dict]:
    return [fn(rows, bodies) for fn in CHECKS]


# --------------------------------------------------------------------------

def k2_over_fixture(fixture: dict) -> dict:
    """K2 at the assignment's literal numbers, over a hand-written fixture.

    Not a run. `evidence/fixtures/handwritten-42-99.json` says so in the file
    and this function carries the label through so the matrix cannot print it
    as a measurement.
    """
    p = fixture["payload"]
    trace = sum(e["points"] for e in p["evidence"])
    return {
        "check": "K2_trace_sums_to_claim",
        "source": "HAND-WRITTEN FIXTURE, not a run",
        "claim": p["total"],
        "trace_sum": trace,
        "ok": trace == p["total"],
        "what": "the assignment's example: 42 in the trace, 99 in the claim",
    }
