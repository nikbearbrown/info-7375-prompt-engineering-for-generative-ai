"""Where every number came from, attached to the number.

The interface this feeds shows figures that look alike and are not alike: a
citation count computed by code, a claim-support score that no human has
given yet, a fault that was injected on purpose, a latency measured against a
7B model running locally, and a wall clock that once contained an hour of
machine sleep.  Rendered without their origin they read as one kind of thing.

So origin travels with the payload rather than being inferred in the client.
Nothing here guesses: every label is derived from a file on disk, and when a
file cannot say, the label is ``unknown`` rather than a default that happens
to look reasonable.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Mapping, Optional, Sequence

#: Adapters, and what a reader should understand by each.
ADAPTERS = {
    "replay": {
        "label": "replay",
        "live": False,
        "means": "a recorded transcript from evidence/transcripts/; no model was called",
    },
    "ollama": {
        "label": "live",
        "live": True,
        "means": "a model was called over HTTP at localhost and answered in real time",
    },
    "anthropic": {
        "label": "live",
        "live": True,
        "means": "a model was called over the network and answered in real time",
    },
}

UNSCORED = "unscored"
NOT_RUN = "not_run"

#: Gate-log entries carrying a correction that the entry itself cannot state.
#: Keyed by (at, event, run_id).  Declared here, as data, rather than detected,
#: because the thing being recorded is *who wrote it and why* -- which no field
#: in the entry holds.  Nothing is removed from the log on the strength of
#: this; the annotation sits beside the entry.
GATE_LOG_PROVENANCE = os.path.join(
    "evidence", "approvals", "gate-log-provenance.json"
)


def _not_person_driven(root: Any = None) -> Dict[tuple, Dict[str, Any]]:
    """Gate-log entries a tool wrote in real time, read from data beside the log.

    ``annotate_gate_log`` catches entries written by a fixed-clock test,
    because those have out-of-order timestamps -- a property of the data, which
    will catch the next one too.  It cannot catch an entry a TOOL wrote in real
    time, because that is indistinguishable from a person at the gate.

    On 2026-12-19, verifying that README.md's gate walkthrough produced the
    output it claimed, Claude Code appended seven such entries -- three
    ``show`` and four ``refused``.  None of them is an approval and none could
    have been: ``agent/gate.py`` refuses when stdin is not a tty, which is why
    two of the four refusals say exactly that.  But six of them were being
    counted as genuine refusals, and "N refusals" read as N times the gate
    stopped a person.

    ``agent/gate.py`` is inside ``freeze-1-2026-12-18`` and cannot be changed
    to record who drove it.  So the annotation lives in a JSON file beside the
    log -- reviewable, diffable, and outside the counting logic -- rather than
    as a list of suspects hard-coded here.  Nothing is removed from the log.
    """
    base = root if isinstance(root, str) else os.getcwd()
    path = os.path.join(base, GATE_LOG_PROVENANCE)
    try:
        with open(path, encoding="utf-8") as handle:
            body = json.load(handle)
    except (OSError, ValueError):
        return {}
    out: Dict[tuple, Dict[str, Any]] = {}
    for item in body.get("not_person_driven") or []:
        key = (item.get("at"), item.get("event"),
               item.get("run_id"), item.get("reason"))
        out[key] = {
            "kind": "tool_written",
            "note": (
                "Appended in real time by a tool, not by a person at the gate. "
                "%s Retained because the log is append-only."
                % (item.get("why_listed") or "")
            ),
            "see": "docs/CONTRACT-CHANGES.md C-025",
        }
    return out


ANNOTATED_ENTRIES = {
    ("2026-12-17T16:40:07Z", "show", "dev-stale-cache-01-live-06"): {
        "kind": "machine_written",
        "note": (
            "Written by a `gate evidence` test run, not by a person. It rebuilt "
            "proposal.json and so restarted the 30-minute approval window, "
            "extending it by 2m24s past the 16:37:43Z show that a person did "
            "perform. The cause is fixed (gate evidence is now read-only); the "
            "entry stays."
        ),
        "see": "docs/CONTRACT-CHANGES.md C-012",
    },
}


def adapter_provenance(adapter: Optional[str], model: Optional[str] = None) -> Dict[str, Any]:
    """How a run's output was produced."""
    known = ADAPTERS.get(adapter or "")
    if known is None:
        return {
            "adapter": adapter,
            "label": "unknown",
            "live": None,
            "model": model,
            "means": "the run manifest does not name an adapter this build knows",
        }
    return {
        "adapter": adapter,
        "label": known["label"],
        "live": known["live"],
        "model": model,
        "means": known["means"],
    }


def scenario_provenance(scenario: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Every incident in this project is injected on purpose.  Say so."""
    if scenario is None:
        return {"synthetic": None, "note": "no catalogue entry for this scenario"}
    return {
        "synthetic": True,
        "injector": scenario.get("injector"),
        "split": scenario.get("split"),
        "answerable": scenario.get("answerable"),
        "deliberate_failure": scenario.get("deliberate_failure"),
        "note": (
            "A fault injected from faults/catalogue.json. Not a real incident, "
            "and the ground truth is known in advance."
        ),
    }


def duration_provenance(
    wall_seconds: Optional[float], model_seconds: Optional[float]
) -> Dict[str, Any]:
    """Wall clock and model time, never collapsed into one figure.

    C-011 exists because they were collapsed once: a run was reported as 68
    minutes when roughly 61 of those were the machine asleep between two
    blocking calls.  ``time.monotonic()`` stops during macOS sleep and the
    wall clock does not, so the two numbers genuinely disagree and the
    disagreement is the interesting part.
    """
    gap = None
    if wall_seconds is not None and model_seconds is not None:
        gap = round(wall_seconds - model_seconds, 3)

    if model_seconds is None:
        note = (
            "Model time was not recorded for this run: it predates per-step "
            "telemetry. Only the wall clock is known, and the wall clock is "
            "not a measure of how long the model worked."
        )
    elif gap is not None and gap < 0:
        note = (
            "Summed call latencies slightly exceed the wall clock. The two come "
            "from different clocks: the manifest's start and end are whole "
            "seconds, while each latency is measured to the millisecond. The "
            "difference is rounding, not work happening outside the run."
        )
    elif gap is not None and gap > 1.0:
        note = (
            "Wall clock includes time the machine spent asleep or idle between "
            "model calls. Model time is the sum of measured call latencies. "
            "Reporting only the first overstates how long the work took."
        )
    else:
        note = None

    return {
        "wall_s": wall_seconds,
        "model_s": model_seconds,
        "unaccounted_s": gap,
        "telemetry_recorded": model_seconds is not None,
        "note": note,
    }


def score_provenance(value: Any, source: str) -> Dict[str, Any]:
    """A number, or an honest statement that there is no number.

    ``source`` is one of ``code``, ``human`` or ``ground_truth``.  The three
    are never merged (CONTRACT 3.3, 4.2), so they are never returned in a
    shape that would let a client average them: each carries its own
    ``scored`` flag and the client renders unscored as a state, not a zero.
    """
    return {
        "value": value,
        "source": source,
        "scored": value is not None,
        "note": None if value is not None else "no one has scored this; it is not a pass",
    }


def annotate_gate_log(
    entries: Sequence[Mapping[str, Any]], root: Any = None
) -> List[Dict[str, Any]]:
    """Flag entries that were not appended in real time, and known corrections.

    An append-only log written by a running system has non-decreasing
    timestamps.  An entry stamped earlier than the one before it was therefore
    written by something holding a fixed clock -- a test.  That is a property
    of the data rather than a hard-coded list of suspects, which matters: it
    will catch the next one too.

    Three entries fail this check (C-012), written into the real log by a test
    whose ``root`` pointed at the repository.  They are flagged, never removed.
    Deleting entries from an append-only audit log because they are
    embarrassing is the exact move the log exists to prevent.
    """
    not_person_driven = _not_person_driven(root)
    out: List[Dict[str, Any]] = []
    high_water = None
    for index, entry in enumerate(entries):
        item = dict(entry)
        at = entry.get("at")
        out_of_order = bool(high_water is not None and isinstance(at, str) and at < high_water)
        if isinstance(at, str) and (high_water is None or at > high_water):
            high_water = at
        item["_index"] = index
        item["_out_of_order"] = out_of_order
        item["_annotation"] = None
        if out_of_order:
            item["_annotation"] = {
                "kind": "machine_written",
                "note": (
                    "Timestamp precedes an earlier entry, so this was not appended "
                    "in real time. Written into the real log by a test run with a "
                    "fixed clock. Retained because the log is append-only."
                ),
                "see": "docs/CONTRACT-CHANGES.md C-012",
            }
        known = ANNOTATED_ENTRIES.get((at, entry.get("event"), entry.get("run_id")))
        if known is not None:
            item["_annotation"] = dict(known)
        tool = not_person_driven.get(
            (at, entry.get("event"), entry.get("run_id"), entry.get("reason"))
        )
        if tool is not None and item["_annotation"] is None:
            item["_annotation"] = dict(tool)
        out.append(item)
    return out


def partition_gate_log(
    annotated: Sequence[Mapping[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    """Split annotated gate-log entries into genuine gate activity and not.

    The log is append-only and nothing is ever removed from it.  But a count
    taken over the whole file is not a count of what the gate did: four of its
    entries were written by test runs whose ``root`` pointed at the repository
    (C-012), and three of those are refusals.  Reporting "8 refusals" counts
    the test harness as if it were a reviewer.

    An entry is genuine when ``annotate_gate_log`` attached no annotation to
    it.  That is the only rule, and it lives here rather than at each call
    site so the headline figure and the audit page cannot drift apart.
    """
    genuine: List[Dict[str, Any]] = []
    flagged: List[Dict[str, Any]] = []
    for entry in annotated:
        (flagged if entry.get("_annotation") else genuine).append(dict(entry))
    return {"genuine": genuine, "flagged": flagged}


def gate_counts(entries: Sequence[Mapping[str, Any]]) -> Dict[str, int]:
    """Events by kind, with refusals broken out by the step that refused."""
    counts: Dict[str, int] = {}
    for entry in entries:
        key = entry.get("event")
        if key == "refused":
            key = "refused:%s" % entry.get("step")
        counts[str(key)] = counts.get(str(key), 0) + 1
    return counts


def refusal_total(counts: Mapping[str, int]) -> int:
    """How many refusals a ``gate_counts`` mapping holds."""
    return sum(v for k, v in counts.items() if str(k).startswith("refused"))


def evaluation_provenance(report: Optional[Mapping[str, Any]], path: Optional[str]) -> Dict[str, Any]:
    """Whether there is a report at all, and how stale it is allowed to be."""
    if report is None:
        return {
            "state": NOT_RUN,
            "path": path,
            "note": (
                "No frozen harness report on disk. The adapter does not run the "
                "harness: it has no write path (C-014). Generate one with "
                "`python3 -m eval.harness --split dev --experiment A "
                "--run-manifest eval/RUN-MANIFEST.json --out results/<name>.json`."
            ),
        }
    return {
        "state": "frozen_report",
        "path": path,
        "generated_at": report.get("generated_at"),
        "freeze_id": (report.get("freeze") or {}).get("freeze_id"),
        "freeze_fingerprint": (report.get("freeze") or {}).get("fingerprint"),
        "harness_version": report.get("harness_version"),
        "rubric_version": report.get("rubric_version"),
        "note": (
            "Read from a file the CLI wrote. It is exactly as fresh as the last "
            "harness run and does not update on its own."
        ),
    }
