"""Disk to JSON-able dicts.  Pure reads, no HTTP, no writing, no clock of its own.

Split from ``server`` so the shapes the client depends on can be tested
without binding a socket, and so that "does this write anything" is a
question about one short module rather than about a request handler.

Every function takes ``root`` and defaults it to the project root.  Nothing
here caches: an evidence browser whose whole point is to show you what is on
disk *now* must not serve you what was on disk a minute ago.  The files are
4 MB in total and the reads are milliseconds.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Mapping, Optional, Tuple

from agent import checker, gate, policy
from api import API_VERSION, provenance

PROJECT_ROOT = gate.PROJECT_ROOT

RUNS_DIR = os.path.join("evidence", "runs")
CATALOGUE = os.path.join("faults", "catalogue.json")
RUN_MANIFEST = os.path.join("eval", "RUN-MANIFEST.json")
GATE_LOG = os.path.join("evidence", "approvals", "gate-log.jsonl")
RESULTS_DIR = "results"
CONTROLLED_FAILURE_DIR = os.path.join("evidence", "controlled-failure")

#: Bytes of a resolved locator we will send to a browser.  A log line is tens
#: of bytes and a span is hundreds; anything far larger is a sign the locator
#: resolved to something unexpected, and truncating is better than streaming a
#: surprise into the client.
MAX_RESOLVED_BYTES = 64 * 1024

#: Lines of surrounding context returned with a cited log line, so a citation
#: reads as a pointer into a file rather than as a quotation.
CONTEXT_LINES = 4


class NotFound(Exception):
    """No such run, record or file.  The server turns this into a 404."""


def _root(root: Any = None) -> str:
    return str(root or PROJECT_ROOT)


def scrub_home(text: str) -> str:
    """Collapse this machine's home directory to ``~`` anywhere in a string.

    Applied to the whole serialized response at the boundary, so a payload
    cannot carry a person's name out of the API by way of some report's
    prose.  Nothing on disk changes.
    """
    # Also cover paths captured on another machine before this checkout.
    text = re.sub(r'/(?:Users|home)/[^/"\s]+(?=/)', "~", text)
    home = os.path.expanduser("~")
    if not home or home == os.sep:
        return text
    return text.replace(home + os.sep, "~" + os.sep).replace(
        '"%s"' % home, '"~"'
    )


def _iso(epoch_seconds: float) -> str:
    """A filesystem mtime as UTC ISO-8601, to the second."""
    return (
        datetime.fromtimestamp(epoch_seconds, tz=timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def display_path(path: Any) -> str:
    """A path fit to be shown to someone who is not the person who ran it.

    Every absolute path on this machine begins with a home directory whose
    name is a person's name.  That is not a measurement, it is not evidence,
    and it has no business travelling in a payload that gets screenshotted
    into a report.  The home prefix collapses to ``~``; the rest of the path
    is kept verbatim, because WHICH checkout answered is a real question and
    hiding it would be the other kind of dishonesty.
    """
    text = str(path)
    home = os.path.expanduser("~")
    if home and home != os.sep and (text == home or text.startswith(home + os.sep)):
        return "~" + text[len(home) :]
    return text


def _read_json(path: str, what: str) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        raise NotFound("no %s at %s" % (what, path)) from None
    except ValueError as exc:
        raise NotFound("%s is not valid JSON: %s" % (what, exc)) from None


def _maybe_json(path: str) -> Optional[Any]:
    try:
        return _read_json(path, "file")
    except NotFound:
        return None


def _run_folder(run_id: str, root: Any = None) -> str:
    folder = gate.run_dir(run_id, _root(root))
    if not os.path.isdir(folder):
        raise NotFound("no run %r" % (run_id,))
    return folder


def _seconds_between(start: Optional[str], end: Optional[str]) -> Optional[float]:
    if not isinstance(start, str) or not isinstance(end, str):
        return None
    try:
        a = gate.parse_iso(start)
        b = gate.parse_iso(end)
    except Exception:
        return None
    return round((b - a).total_seconds(), 3)


# ---------------------------------------------------------------------------
# catalogue
# ---------------------------------------------------------------------------


def catalogue(root: Any = None) -> List[Dict[str, Any]]:
    data = _read_json(os.path.join(_root(root), CATALOGUE), "catalogue")
    return [dict(entry) for entry in data] if isinstance(data, list) else []


def scenario_index(root: Any = None) -> Dict[str, Dict[str, Any]]:
    return {
        entry["scenario_id"]: entry
        for entry in catalogue(root)
        if isinstance(entry.get("scenario_id"), str)
    }


# ---------------------------------------------------------------------------
# runs
# ---------------------------------------------------------------------------


def run_selection(root: Any = None) -> Dict[str, Any]:
    """Which runs were SELECTED for the evaluation, and which were not.

    Read from eval/RUN-MANIFEST.json, which is the declaration, rather than
    inferred from what happens to be on disk.  The distinction matters and is
    easy to lose: there are eighteen run folders under evidence/runs/ and
    eighteen scenarios in faults/catalogue.json, and those two eighteens are
    NOT the same eighteen.  Eleven runs are selected (dev split, experiment A,
    agent arm); seven are preserved development attempts, failures and the
    gate demonstration, each excluded here with a stated reason.  Seven
    held-out scenarios have no run at all.

    A UI that shows the run list without this is showing a development log
    labelled as an evaluation.
    """
    path = os.path.join(_root(root), RUN_MANIFEST)
    data = _maybe_json(path)
    if not isinstance(data, Mapping):
        return {
            "available": False,
            "detail": "no %s; every run is shown as UNDECLARED" % RUN_MANIFEST,
            "frozen": None,
            "by_run": {},
            "counts": {"selected": 0, "excluded": 0, "undeclared": 0},
        }

    by_run: Dict[str, Dict[str, Any]] = {}
    for entry in data.get("entries") or []:
        if not isinstance(entry, Mapping):
            continue
        run_id = entry.get("run_id")
        if isinstance(run_id, str):
            by_run[run_id] = {
                "status": "selected",
                "scenario_id": entry.get("scenario_id"),
                "arm": entry.get("arm"),
                "experiment": entry.get("experiment"),
                "reason": None,
            }
    for entry in data.get("excluded") or []:
        if not isinstance(entry, Mapping):
            continue
        run_id = entry.get("run_id")
        if isinstance(run_id, str):
            by_run[run_id] = {
                "status": "excluded",
                "scenario_id": entry.get("scenario_id"),
                "arm": None,
                "experiment": None,
                "reason": entry.get("reason"),
            }

    on_disk = run_ids(root)
    present = set(on_disk)
    undeclared = [r for r in on_disk if r not in by_run]
    # Counted over RUN FOLDERS, not over manifest entries. The manifest also
    # declares the baseline arms, whose records live in results/ and have no
    # folder under evidence/runs/ -- 44 entries, 22 of which are baseline. A
    # count of entries would report more "selected runs" than there are runs,
    # which is how the console came to claim 44 selected out of 31 on disk.
    # What the console is describing is the run list, so the run list is what
    # gets counted.
    return {
        "available": True,
        "manifest_version": data.get("manifest_version"),
        "policy": data.get("policy"),
        "frozen": data.get("frozen"),
        "note": data.get("note"),
        "by_run": by_run,
        "undeclared": undeclared,
        "counts": {
            "selected": sum(
                1
                for run_id, v in by_run.items()
                if v["status"] == "selected" and run_id in present
            ),
            "excluded": sum(
                1
                for run_id, v in by_run.items()
                if v["status"] == "excluded" and run_id in present
            ),
            "undeclared": len(undeclared),
            # Declared but with no folder under evidence/runs/: the baseline
            # arms. Reported rather than dropped, so the two numbers reconcile.
            "declared_without_a_run_folder": sum(
                1 for run_id in by_run if run_id not in present
            ),
        },
    }


def run_ids(root: Any = None) -> List[str]:
    base = os.path.join(_root(root), RUNS_DIR)
    if not os.path.isdir(base):
        return []
    return sorted(
        name
        for name in os.listdir(base)
        if os.path.isdir(os.path.join(base, name)) and not name.startswith(".")
    )


def run_summary(
    run_id: str, root: Any = None, selection: Optional[Mapping[str, Any]] = None
) -> Dict[str, Any]:
    """One row in the Investigations table.  Cheap: no evidence is read.

    ``selection`` is the index from :func:`run_selection`, passed in by
    :func:`list_runs` so eighteen rows do not re-read one manifest eighteen
    times.  Omitted, it is read here.
    """
    folder = _run_folder(run_id, root)
    manifest = _read_json(os.path.join(folder, "manifest.json"), "manifest")
    config = _maybe_json(os.path.join(folder, "run-config.json")) or {}
    draft = _maybe_json(os.path.join(folder, "draft.json"))
    scenarios = scenario_index(root)
    scenario_id = manifest.get("scenario_id")
    scenario = scenarios.get(scenario_id)

    # `dev-stale-cache-01` is not a catalogue id -- four preserved live runs
    # carry it (declared in eval/RUN-MANIFEST.json, not edited in the run
    # folders, because those folders are evidence).  Fall back to the
    # catalogue id the prefix implies, and say that is what happened.
    scenario_note = None
    if scenario is None and isinstance(scenario_id, str) and scenario_id.startswith("dev-"):
        candidate = scenario_id[len("dev-") :]
        if candidate in scenarios:
            scenario = scenarios[candidate]
            scenario_note = (
                "manifest records scenario_id %r, which is not a catalogue id; "
                "matched to %r. Declared in eval/RUN-MANIFEST.json and left "
                "uncorrected in the run folder, which is preserved evidence."
                % (scenario_id, candidate)
            )

    wall = _seconds_between(manifest.get("started_at"), manifest.get("ended_at"))
    model_s = _model_seconds(folder)

    return {
        "run_id": run_id,
        "scenario_id": scenario_id,
        "catalogue_scenario_id": (scenario or {}).get("scenario_id"),
        "scenario_note": scenario_note,
        "title": (scenario or {}).get("title"),
        "family": (scenario or {}).get("family"),
        "split": (scenario or {}).get("split"),
        "started_at": manifest.get("started_at"),
        "ended_at": manifest.get("ended_at"),
        "steps_used": manifest.get("steps_used"),
        "step_budget": manifest.get("step_budget"),
        "evidence_count": manifest.get("evidence_count"),
        "stop_reason": manifest.get("stop_reason"),
        "exit_code": manifest.get("exit_code"),
        "proposal_id": manifest.get("proposal_id"),
        # Three outcomes, not two. A run can conclude and still be refused by
        # the gate -- three of the eighteen did -- and collapsing that into
        # "no proposal" would make a refusal look like a run that gave up.
        "has_proposal": os.path.exists(os.path.join(folder, gate.PROPOSAL_FILE)),
        "has_draft": draft is not None,
        "gate_refusal_reason": _gate_refusal_reason(run_id, root) if draft else None,
        # Whether this run's latest approval is spent, which `gate_refusal_reason`
        # does NOT cover: that reports what the SHOW path objects to, and the
        # show path has no objection to a run whose evidence matches. Release
        # does. Without this field dev-stale-cache-01-live-06 appears in the
        # run list as "ready for the gate" -- it has a proposal, a draft and
        # no refusal -- when in fact its approval is permanently dead and
        # release refuses (C-018).
        "approval_spent": _approval_spent(run_id, root) if draft else None,
        "action": (draft or {}).get("action"),
        "diagnosis": (draft or {}).get("diagnosis"),
        "repeats_suppressed": config.get("repeats_suppressed"),
        "any_step_truncated": config.get("any_step_truncated"),
        "duration": provenance.duration_provenance(wall, model_s),
        "provenance": provenance.adapter_provenance(
            manifest.get("model_adapter"), config.get("model_requested")
        ),
        "scenario_provenance": provenance.scenario_provenance(scenario),
        # Whether this run counts for the evaluation, declared not inferred.
        # UNDECLARED is a real state and is shown as one: a run on disk that
        # the manifest neither selects nor excludes is an unanswered question,
        # not a selected run.
        "selection": _selection_for(run_id, root, selection),
    }


def _selection_for(
    run_id: str, root: Any, selection: Optional[Mapping[str, Any]]
) -> Dict[str, Any]:
    index = selection if selection is not None else run_selection(root)
    entry = (index.get("by_run") or {}).get(run_id)
    if entry is None:
        return {
            "status": "undeclared",
            "scenario_id": None,
            "arm": None,
            "experiment": None,
            "reason": (
                "not named in %s. A run on disk is not an evaluation result until "
                "the manifest says which scenario it answers." % RUN_MANIFEST
            ),
            "counts_toward_evaluation": False,
        }
    return dict(entry, counts_toward_evaluation=entry["status"] == "selected")


def _approval_spent(run_id: str, root: Any = None) -> Optional[bool]:
    """Whether the latest approval on this run has been spent (C-015).

    None when there is no approval to ask about -- which is not False.  A run
    nobody has approved is not a run whose approval is intact.
    """
    try:
        state = gate_state(run_id, root)
    except Exception:  # noqa: BLE001 -- an unassemblable gate is not a crash
        return None
    approval = state.get("approval")
    if not approval:
        return None
    return bool(approval.get("spent"))


def _gate_refusal_reason(run_id: str, root: Any = None) -> Optional[str]:
    """Why the gate would refuse this draft, or None if it would not.

    Uses ``gate._assemble``, which returns a refusal rather than raising it,
    so asking the question costs nothing and writes nothing.
    """
    try:
        context = gate._assemble(run_id, _root(root), datetime.now(timezone.utc))
    except Exception:
        return None
    return context.get("refusal_reason")


def _model_seconds(folder: str) -> Optional[float]:
    steps = _maybe_json(os.path.join(folder, "steps.json"))
    if not isinstance(steps, list):
        return None
    total = 0.0
    seen = False
    for step in steps:
        telemetry = step.get("telemetry") if isinstance(step, Mapping) else None
        value = (telemetry or {}).get("latency_s")
        if isinstance(value, (int, float)):
            total += float(value)
            seen = True
    return round(total, 3) if seen else None


def list_runs(root: Any = None) -> List[Dict[str, Any]]:
    selection = run_selection(root)
    out = []
    for run_id in run_ids(root):
        try:
            out.append(run_summary(run_id, root, selection))
        except NotFound as exc:
            out.append({"run_id": run_id, "unreadable": str(exc)})
    return out


def run_detail(run_id: str, root: Any = None) -> Dict[str, Any]:
    folder = _run_folder(run_id, root)
    detail = run_summary(run_id, root)
    detail.update(
        {
            "manifest": _read_json(os.path.join(folder, "manifest.json"), "manifest"),
            "run_config": _maybe_json(os.path.join(folder, "run-config.json")),
            "draft": _maybe_json(os.path.join(folder, "draft.json")),
            "claims": _maybe_json(os.path.join(folder, "claims.json")) or [],
            "proposal": _maybe_json(os.path.join(folder, gate.PROPOSAL_FILE)),
            "tools": {
                name: dict(spec, module=spec["module"])
                for name, spec in policy.ALLOW_LIST.items()
            },
        }
    )
    return detail


def run_steps(run_id: str, root: Any = None) -> Dict[str, Any]:
    folder = _run_folder(run_id, root)
    steps = _maybe_json(os.path.join(folder, "steps.json")) or []
    latencies = [
        (s.get("telemetry") or {}).get("latency_s")
        for s in steps
        if isinstance(s, Mapping)
    ]
    finite = [v for v in latencies if isinstance(v, (int, float))]
    return {
        "run_id": run_id,
        "steps": steps,
        "step_gaps_s": _step_gaps(steps),
        "latency_max_s": max(finite) if finite else None,
        "latency_total_s": round(sum(finite), 3) if finite else None,
        "telemetry_present": any(
            isinstance(s, Mapping) and s.get("telemetry") for s in steps
        ),
    }


def _step_gaps(steps: Any) -> List[Optional[float]]:
    """Wall seconds between consecutive step timestamps.

    Derived from ``at``, which every run records, including the ones written
    before per-step telemetry existed. This is where machine sleep is
    visible: in ``dev-stale-cache-01-live-02`` one gap is 3,788 seconds. It is
    wall time between steps and nothing else -- in particular it is NOT model
    latency, and the client must not label it as such.
    """
    out: List[Optional[float]] = []
    previous = None
    for step in steps if isinstance(steps, list) else []:
        at = step.get("at") if isinstance(step, Mapping) else None
        gap = _seconds_between(previous, at) if previous else None
        out.append(gap)
        if isinstance(at, str):
            previous = at
    return out


# ---------------------------------------------------------------------------
# evidence
# ---------------------------------------------------------------------------


def _evidence_records(folder: str) -> List[Dict[str, Any]]:
    raw = _maybe_json(os.path.join(folder, "evidence.json"))
    records = raw.get("records") if isinstance(raw, Mapping) else raw
    if not isinstance(records, list):
        return []
    return [dict(r) for r in records if isinstance(r, Mapping)]


def _cited_by(folder: str) -> Dict[str, List[str]]:
    claims = _maybe_json(os.path.join(folder, "claims.json")) or []
    out: Dict[str, List[str]] = {}
    for claim in claims if isinstance(claims, list) else []:
        for evidence_id in claim.get("cites") or []:
            out.setdefault(evidence_id, []).append(claim.get("claim_id"))
    return out


def _level_of(record: Mapping[str, Any]) -> Optional[str]:
    """Severity, when the record's content is JSON that carries one."""
    content = record.get("content")
    if not isinstance(content, str):
        return None
    try:
        parsed = json.loads(content)
    except ValueError:
        return None
    if not isinstance(parsed, Mapping):
        return None
    for key in ("level", "severity", "lvl"):
        value = parsed.get(key)
        if isinstance(value, str):
            return value.lower()
    return None


def run_evidence(run_id: str, root: Any = None) -> Dict[str, Any]:
    """Every record, with whether any claim cites it.

    The ``cited`` flag is the column that matters.  For
    ``dev-stale-cache-01-live-06`` it shows at a glance that 56 of 58 records
    were collected and never used, ``ev-0057`` -- the only record carrying the
    catalogue price beside the charged price -- among them.
    """
    folder = _run_folder(run_id, root)
    records = _evidence_records(folder)
    cited_by = _cited_by(folder)
    kinds: Dict[str, int] = {}
    levels: Dict[str, int] = {}
    out = []
    for record in records:
        evidence_id = record.get("evidence_id")
        level = _level_of(record)
        kinds[record.get("kind")] = kinds.get(record.get("kind"), 0) + 1
        if level:
            levels[level] = levels.get(level, 0) + 1
        out.append(
            dict(
                record,
                cited_by=cited_by.get(evidence_id, []),
                cited=bool(cited_by.get(evidence_id)),
                level=level,
            )
        )
    return {
        "run_id": run_id,
        "records": out,
        "total": len(out),
        "cited": sum(1 for r in out if r["cited"]),
        "uncited": sum(1 for r in out if not r["cited"]),
        "by_kind": kinds,
        "by_level": levels,
        # WHAT WAS THERE, beside what was taken.
        #
        # A reviewer of dev-stale-cache-01-live-06 observed that the agent
        # "missed all 39 warning-level records". That is not visible from
        # the collected evidence alone -- all 50 log records it collected
        # are `info`, so the console would have shown "warnings: 0" and a
        # reader would have concluded there were none. There are 39.
        #
        # So the run folder's own logs are counted too. The gap between the
        # two columns is the agent's reading, and it is the kind of thing a
        # console exists to make visible rather than leave to someone who
        # thinks to grep.
        "available": _available_levels(folder),
    }


def _available_levels(folder: str) -> Dict[str, Any]:
    """Level histogram of the log files in the run folder, read fresh.

    Counts lines on disk; it does not consult evidence.json. A record the
    agent never collected is exactly what this is for.
    """
    logs_dir = os.path.join(folder, "logs")
    levels: Dict[str, int] = {}
    files = 0
    total = 0
    if os.path.isdir(logs_dir):
        for name in sorted(os.listdir(logs_dir)):
            if not name.endswith(".log"):
                continue
            files += 1
            try:
                with open(os.path.join(logs_dir, name), "r", encoding="utf-8") as handle:
                    for line in handle:
                        line = line.strip()
                        if not line:
                            continue
                        total += 1
                        try:
                            parsed = json.loads(line)
                            level = parsed.get("level") if isinstance(parsed, Mapping) else None
                        except ValueError:
                            level = None
                        key = str(level).lower() if isinstance(level, str) else "info"
                        levels[key] = levels.get(key, 0) + 1
            except OSError:
                continue
    return {
        "log_files": files,
        "log_lines": total,
        "by_level": levels,
        "note": (
            "Log lines present in the run folder, counted from disk. The "
            "agent chose which of these to collect; the difference between "
            "this and by_level above is what it did not read."
        ),
    }


def resolve_evidence(run_id: str, evidence_id: str, root: Any = None) -> Dict[str, Any]:
    """The record, plus the bytes its locator resolves to *right now*.

    This is the same read ``gate._live_evidence_version`` performs, through
    the same ``checker`` functions, so what the browser shows and what the
    gate hashes cannot drift apart.
    """
    folder = _run_folder(run_id, root)
    records = {r.get("evidence_id"): r for r in _evidence_records(folder)}
    record = records.get(evidence_id)
    if record is None:
        raise NotFound("run %s has no evidence %s" % (run_id, evidence_id))

    recorded = record.get("sha256")
    try:
        raw = checker.resolve_locator(record, folder)
        resolved_error = None
    except checker.LocatorError as exc:
        raw = None
        resolved_error = str(exc)

    live = hashlib.sha256(raw).hexdigest() if raw is not None else None
    if live is None:
        status = checker.MISSING
    elif live != recorded:
        status = checker.MISMATCHED
    else:
        status = checker.VERIFIED

    truncated = False
    text = None
    if raw is not None:
        if len(raw) > MAX_RESOLVED_BYTES:
            raw = raw[:MAX_RESOLVED_BYTES]
            truncated = True
        text = raw.decode("utf-8", errors="replace")

    return {
        "run_id": run_id,
        "record": dict(record, cited_by=_cited_by(folder).get(evidence_id, [])),
        "recorded_sha256": recorded,
        "live_sha256": live,
        "status": status,
        "resolved_text": text,
        "resolved_truncated": truncated,
        "resolve_error": resolved_error,
        "context": _log_context(folder, record),
        "note": (
            "live_sha256 is computed by re-reading the locator from disk on this "
            "request, exactly as gate.release would. recorded_sha256 was frozen "
            "when the record was collected and is never rewritten."
        ),
    }


def _log_context(folder: str, record: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    """Surrounding lines for a log_line citation, so it reads as a pointer."""
    if record.get("kind") != "log_line":
        return None
    locator = record.get("locator") or {}
    rel = locator.get("file")
    line_no = locator.get("line")
    if not isinstance(rel, str) or not isinstance(line_no, int):
        return None
    path = os.path.join(folder, *rel.split("/"))
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            lines = handle.read().split("\n")
    except OSError:
        return None
    if lines and lines[-1] == "":
        lines.pop()
    first = max(1, line_no - CONTEXT_LINES)
    last = min(len(lines), line_no + CONTEXT_LINES)
    return {
        "file": rel,
        "cited_line": line_no,
        "first_line": first,
        "lines": [
            {"number": n, "text": lines[n - 1], "cited": n == line_no}
            for n in range(first, last + 1)
        ],
        "total_lines": len(lines),
    }


# ---------------------------------------------------------------------------
# gate state -- the fingerprint strip
# ---------------------------------------------------------------------------


def gate_state(run_id: str, root: Any = None, now: Optional[datetime] = None) -> Dict[str, Any]:
    """Approved fingerprint against live, broken into its four inputs.

    Calls ``gate._assemble`` -- the pure half of ``show``, extracted in C-012
    -- and never ``show`` itself, so asking this question does not rebuild
    proposal.json or restart anybody's approval window.
    """
    folder = _run_folder(run_id, root)
    at = now or datetime.now(timezone.utc)
    proposal = _maybe_json(os.path.join(folder, gate.PROPOSAL_FILE))

    try:
        context = gate._assemble(run_id, _root(root), at)
    except Exception as exc:  # a run with no draft at all
        return {
            "run_id": run_id,
            "has_proposal": proposal is not None,
            "state": "no_proposal",
            "detail": str(exc),
            "inputs": [],
            "citations": [],
        }

    live_evidence = context["evidence_version"]
    live_world = context["world_version"]
    draft = context["draft"] or {}
    live_fingerprint = gate.fingerprint(
        draft.get("diagnosis", ""), draft.get("action") or {}, live_evidence, live_world
    )

    approved = proposal or {}
    approved_fp = approved.get("fingerprint")

    inputs = [
        _input_row("diagnosis", approved.get("diagnosis"), draft.get("diagnosis")),
        _input_row("action", approved.get("action"), draft.get("action")),
        _input_row("evidence_version", approved.get("evidence_version"), live_evidence),
        _input_row("world_version", approved.get("world_version"), live_world),
    ]

    approval = _latest_approval(run_id, approved.get("proposal_id"), root)
    # Whether that approval is still USABLE, which is not the same question as
    # whether the fingerprint matches and must not be inferred from it. After
    # Ashwin restored the planted evidence on 2026-12-18 this run's fingerprint
    # matches again and `gate_refusal` is null -- the show path has nothing to
    # object to -- while `gate release` still refuses, because the approval was
    # spent at the first refusal. A page that rendered only the fingerprint
    # would show this run as approved and valid.
    if approval:
        approval = dict(approval)
        approval_id = approval.get("approval_id")
        spent = False
        if isinstance(approval_id, str):
            try:
                spent = bool(gate.approval_is_spent(run_id, approval_id, root=_root(root)))
            except Exception:  # noqa: BLE001 -- an unreadable log is not a crash
                spent = False
        approval["spent"] = spent
        approval["usable"] = not spent
        log = gate_log(root)
        approval["refusals"] = [
            {"at": e.get("at"), "step": e.get("step"), "reason": e.get("reason")}
            for e in log["entries"]
            if e.get("event") == "refused"
            and e.get("approval_id") == approval_id
            and not e.get("_annotation")
        ]
    window = _window(approved, approval, at)

    citations = [
        {
            "evidence_id": evidence_id,
            "status": checker._status_for(
                next(
                    (
                        r
                        for r in context["evidence"]
                        if r.get("evidence_id") == evidence_id
                    ),
                    None,
                ),
                folder,
            ),
        }
        for evidence_id in context["cited"]
    ]

    matches = approved_fp is not None and approved_fp == live_fingerprint
    if approved_fp is None:
        state = "no_proposal"
    elif matches:
        state = "valid"
    else:
        state = "invalid"

    return {
        "run_id": run_id,
        "state": state,
        "has_proposal": proposal is not None,
        "proposal_id": approved.get("proposal_id"),
        "approved_fingerprint": approved_fp,
        "live_fingerprint": live_fingerprint,
        "matches": matches,
        "inputs": inputs,
        "changed": [row["name"] for row in inputs if row["changed"]],
        "citations": citations,
        "approval": approval,
        "window": window,
        "gate_refusal": (
            {
                "reason": context.get("refusal_reason"),
                "message": str(context["refusal"]),
                "claims": context.get("refusal_claims"),
            }
            if context.get("refusal") is not None
            else None
        ),
        "formula": "sha256(diagnosis + action + evidence_version + world_version)",
        "note": (
            "Recomputed on this request from the bytes on disk, the same way "
            "gate.release recomputes it. Nothing was written to produce it."
        ),
    }


def _input_row(name: str, approved: Any, live: Any) -> Dict[str, Any]:
    same = json.dumps(approved, sort_keys=True) == json.dumps(live, sort_keys=True)
    return {
        "name": name,
        "approved": approved,
        "live": live,
        "changed": not same,
    }


def _latest_approval(
    run_id: str, proposal_id: Optional[str], root: Any = None
) -> Optional[Dict[str, Any]]:
    if not isinstance(proposal_id, str):
        return None
    try:
        return gate._latest_approval(_root(root), run_id, proposal_id)
    except Exception:
        return None


def _window(
    proposal: Mapping[str, Any], approval: Optional[Mapping[str, Any]], at: datetime
) -> Dict[str, Any]:
    """When the approval window closes, and on whose clock.

    Before an approval exists the window is the proposal's: ``built_at`` plus
    ``gate.WINDOW``.  Afterwards the approval carries its own expiry, and that
    is the one release checks.
    """
    expires_raw = None
    basis = None
    if approval is not None and isinstance(approval.get("window_expires_at"), str):
        expires_raw = approval["window_expires_at"]
        basis = "approval"
    elif isinstance(proposal.get("built_at"), str):
        try:
            expires_raw = (
                gate.parse_iso(proposal["built_at"]) + gate.WINDOW
            ).strftime("%Y-%m-%dT%H:%M:%SZ")
            basis = "proposal built_at"
        except Exception:
            expires_raw = None
    if expires_raw is None:
        return {"state": "unknown", "expires_at": None, "basis": None, "seconds_left": None}
    try:
        expires = gate.parse_iso(expires_raw)
    except Exception:
        return {"state": "unknown", "expires_at": expires_raw, "basis": basis, "seconds_left": None}
    left = (expires - at).total_seconds()
    return {
        "state": "open" if left > 0 else "expired",
        "expires_at": expires_raw,
        "basis": basis,
        "seconds_left": int(left),
        "window_seconds": int(gate.WINDOW.total_seconds()),
    }


# ---------------------------------------------------------------------------
# controlled failure
# ---------------------------------------------------------------------------


def controlled_failure(run_id: str, root: Any = None) -> Dict[str, Any]:
    folder = os.path.join(_root(root), CONTROLLED_FAILURE_DIR, run_id)
    plant = _maybe_json(os.path.join(folder, "plant.json"))
    history: List[Dict[str, Any]] = []
    path = os.path.join(folder, "history.jsonl")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    try:
                        history.append(json.loads(line))
                    except ValueError:
                        pass
    return {
        "run_id": run_id,
        "planted": plant is not None,
        "plant": plant,
        "history": history,
        "restore_command": "python3 -m tracecase change-demo %s --restore" % run_id,
        "plant_command": "python3 -m tracecase change-demo %s" % run_id,
        "note": (
            "Planting and restoring happen at the terminal. This adapter has no "
            "write path and cannot do either (C-014)."
        ),
    }


# ---------------------------------------------------------------------------
# gate log
# ---------------------------------------------------------------------------


def gate_log(root: Any = None) -> Dict[str, Any]:
    path = os.path.join(_root(root), GATE_LOG)
    entries: List[Dict[str, Any]] = []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except ValueError:
                        entries.append({"_unparseable": line})
    annotated = provenance.annotate_gate_log(entries, _root(root))
    split = provenance.partition_gate_log(annotated)
    genuine, flagged = split["genuine"], split["flagged"]
    counts_genuine = provenance.gate_counts(genuine)
    counts_flagged = provenance.gate_counts(flagged)
    return {
        # Every entry, in file order, nothing removed. This is the log.
        "entries": annotated,
        "total": len(annotated),
        # Counts come in three, and the client is never handed one number
        # called "refusals" that it has to guess the provenance of. The
        # headline figure anywhere in the UI is the GENUINE one; the flagged
        # count is shown beside it, never folded into it and never dropped.
        "counts": counts_genuine,
        "counts_flagged": counts_flagged,
        "counts_all": provenance.gate_counts(annotated),
        "total_genuine": len(genuine),
        "flagged": len(flagged),
        "refusals_genuine": provenance.refusal_total(counts_genuine),
        "refusals_flagged": provenance.refusal_total(counts_flagged),
        "note": (
            "Append-only: %d entries on disk, none removed. %d were not written "
            "by a person at the gate -- %d by test runs holding a fixed clock "
            "(C-012), caught because their timestamps go backwards, and %d by a "
            "tool running in real time (C-025), which no property of the data "
            "can distinguish from a person and which are therefore listed by "
            "hand in evidence/approvals/gate-log-provenance.json. %d of the %d "
            "are refusals. Counts cover %d unflagged entries. The "
            "flagged ones are reported separately and remain in the log. A log "
            "that gets tidied when its contents are inconvenient is worth "
            "nothing. No approval is flagged. A terminal check alone cannot "
            "establish who used the terminal."
            % (
                len(annotated),
                len(flagged),
                sum(1 for e in flagged
                    if (e.get("_annotation") or {}).get("kind") == "machine_written"),
                sum(1 for e in flagged
                    if (e.get("_annotation") or {}).get("kind") == "tool_written"),
                provenance.refusal_total(counts_flagged),
                len(flagged),
                len(genuine),
            )
        ),
    }


# ---------------------------------------------------------------------------
# approvals -- every decision a person has made, and what became of it
# ---------------------------------------------------------------------------


def approvals(root: Any = None) -> Dict[str, Any]:
    """Every approval in the gate log, with its current standing.

    FOUR STANDINGS, and the fourth is the one this endpoint exists for:

      live        approved, fingerprint still matches, window still open
      expired     approved, but the window closed before release
      invalidated approved, but the evidence moved; release refuses
      spent       already refused at release once; permanently dead

    ``evidence_state`` and ``standing`` are REPORTED SEPARATELY and a reader
    must not derive either from the other.  ``restored_after_spend`` marks
    the combination that proves the point: evidence ``matches``, standing
    ``spent``.

    ``spent`` is permanent (C-015).  Restoring the evidence puts the live
    fingerprint back where it was and the approval STILL does not work,
    because a signature is bound to the state it was given, and a person
    looking again is the only thing that can replace a person looking.
    A console that showed a spent approval as merely "invalidated" would
    imply it could come back.

    Read-only throughout: ``gate.approval_is_spent`` reads the append-only
    log and ``gate._assemble`` returns a refusal rather than raising one, so
    asking these questions writes nothing.
    """
    log = gate_log(root)
    out: List[Dict[str, Any]] = []
    for entry in log["entries"]:
        if entry.get("event") != "approve":
            continue
        run_id = entry.get("run_id")
        approval_id = entry.get("approval_id")
        record: Dict[str, Any] = {
            "approval_id": approval_id,
            "run_id": run_id,
            "proposal_id": entry.get("proposal_id"),
            "approver": entry.get("approver"),
            "statement": entry.get("statement"),
            "at": entry.get("at"),
            "fingerprint": entry.get("fingerprint"),
        }
        spent = False
        if isinstance(run_id, str) and isinstance(approval_id, str):
            try:
                spent = bool(gate.approval_is_spent(run_id, approval_id, root=_root(root)))
            except Exception:  # noqa: BLE001 -- an unreadable log is not a crash
                spent = False
        record["spent"] = spent

        state = None
        if isinstance(run_id, str):
            try:
                state = gate_state(run_id, root)
            except Exception:  # noqa: BLE001
                state = None
        matches = None if state is None else state.get("matches")
        window = (state or {}).get("window") or {}
        # The person's own words live in the approval record, not the log
        # line. They are the point of the whole mechanism and are shown
        # verbatim, never summarised.
        signed = (state or {}).get("approval") or {}
        if signed.get("approval_id") == approval_id:
            record["statement"] = signed.get("statement") or record["statement"]
            record["approver"] = signed.get("approver") or record["approver"]
        record["fingerprint_matches"] = matches
        record["changed"] = (state or {}).get("changed") or []
        record["window_state"] = window.get("state")
        record["window_expires_at"] = window.get("expires_at")

        if spent:
            standing = "spent"
        elif matches is False:
            standing = "invalidated"
        elif window.get("state") == "expired":
            standing = "expired"
        elif matches is True:
            standing = "live"
        else:
            standing = "unknown"
        record["standing"] = standing
        record["permanent"] = standing == "spent"

        # WHERE THE EVIDENCE STANDS, reported separately from where the
        # AUTHORIZATION stands. Until 2026-12-18 these two always moved
        # together -- every spent approval also had a mismatched fingerprint
        # -- so the console was able to describe "spent" as "the evidence
        # moved" and be right every time. Ashwin then restored the planted
        # files and the pairing came apart: same bytes as were approved, and
        # the approval still dead. One field each, so no reader has to infer
        # one from the other again.
        record["evidence_state"] = (
            "matches" if matches is True else "moved" if matches is False else "unknown"
        )
        # The state the restoration produced: the evidence is back, the
        # authorization is not coming back. This is the whole demonstration.
        record["restored_after_spend"] = bool(spent and matches is True)

        # Every refusal the log holds against THIS approval, in order. Both
        # are kept: the first names a changed fingerprint, the second -- made
        # after the restore, when the fingerprint matched again -- names the
        # first. Showing only the latest would hide why the approval died.
        record["refusals"] = [
            {
                "at": e.get("at"),
                "step": e.get("step"),
                "reason": e.get("reason"),
                "spent_by": e.get("spent_by"),
            }
            for e in log["entries"]
            if e.get("event") == "refused"
            and e.get("approval_id") == approval_id
            and not e.get("_annotation")
        ]
        out.append(record)

    # Genuine only. Three of the refusals in the raw log were written by a
    # test run, and an approvals page that counts them is reporting the test
    # harness as a reviewer.
    live_entries = [e for e in log["entries"] if not e.get("_annotation")]
    releases = [e for e in live_entries if e.get("event") == "release"]
    refusals = [e for e in live_entries if e.get("event") == "refused"]
    refusals_flagged = [
        e
        for e in log["entries"]
        if e.get("event") == "refused" and e.get("_annotation")
    ]
    return {
        "approvals": out,
        "total": len(out),
        "by_standing": {
            key: sum(1 for a in out if a["standing"] == key)
            for key in ("live", "invalidated", "spent", "expired", "unknown")
        },
        "releases": len(releases),
        "refusals": len(refusals),
        "refusals_flagged": len(refusals_flagged),
        "refusal_reasons": sorted({str(e.get("step")) for e in refusals if e.get("step")}),
        "note": (
            "Approval happens in the terminal, never here. This adapter has no "
            "write path: it reports decisions a person already made, read from "
            "the append-only gate log. Releases and refusals count unflagged gate "
            "activity only; %d further refusal(s) in the log were written by a "
            "test or tool (C-012, C-025) and are excluded from these figures, not from the "
            "log." % len(refusals_flagged)
        ),
    }


# ---------------------------------------------------------------------------
# evaluation -- a frozen report, never a harness invocation
# ---------------------------------------------------------------------------


def _harness_report(body: Any) -> bool:
    """Check the report fields consumed by the console before indexing a file."""
    if not isinstance(body, dict) or body.get("split") not in ("dev", "held-out"):
        return False
    if body.get("experiment") not in ("A", "B"):
        return False
    if not all(isinstance(body.get(k), str) and body[k] for k in ("harness_version", "rubric_version")):
        return False
    if type(body.get("reportable_as_clean")) is not bool or not isinstance(body.get("freeze"), dict) or not isinstance(body.get("arms"), dict):
        return False
    if "correction" in body and not isinstance(body["correction"], dict):
        return False
    for key in ("problems", "caveats"):
        if not isinstance(body.get(key), list) or any(not isinstance(x, str) for x in body[key]):
            return False
    for name in ("agent", "baseline"):
        arm = body["arms"].get(name)
        if not isinstance(arm, dict) or not isinstance(arm.get("diagnosis"), dict):
            return False
        if not all(type(arm.get(k)) is int and arm[k] >= 0 for k in ("runs_found", "scenarios_in_set")):
            return False
        if not all(type(n) is int and n >= 0 for n in arm["diagnosis"].values()):
            return False
        if not {"correct", "incorrect", "unscored", "no_answer"} <= arm["diagnosis"].keys():
            return False
    agent = body["arms"]["agent"]
    return all(isinstance(agent.get(k), dict) and type(agent[k].get(field)) is int
               for k, field in (("claim_support", "unscored"), ("citation_validity", "verified")))


def evaluation(root: Any = None) -> Dict[str, Any]:
    """Every harness report in ``results/``, or honest absence.

    There is more than one now -- one per experiment per split -- and WHICH ONE
    the console shows first is a question with a wrong answer.  This once took
    ``sorted(...)[-1]``, so the arrival of ``dev-B.json`` beside ``dev-A.json``
    silently changed what the evaluation page was describing, on no better
    grounds than B sorting after A.  That is the exact rule ``eval/RUN-POLICY.md``
    was written to abolish for runs: "Alphabetical order is not a reason to
    prefer one experimental result over another."  It is no better a reason
    here.

    So every report is returned, each labelled with its split and experiment,
    and the console carries a selector over all eight combinations.  What no
    client may do is show one and call it "the" evaluation.

    CORRECTED COMPANIONS, and why modification time alone is not a rule.
    C-023 added ``results/<name>-corrected.json`` beside each frozen report:
    two reporting defects in ``eval/harness.py`` that cannot be fixed in place
    because the file is inside ``freeze-1-2026-12-18``.  A corrected companion
    is written AFTER the report it corrects, by construction, so a
    most-recently-written rule would always have picked it -- silently
    rendering a corrected report as the frozen one, which is the single thing
    the two-file arrangement exists to prevent.  Ashwin caught that on
    2026-12-19 before it shipped.

    The rule now: the default is the first ORIGINAL under a total order on
    ``(split, experiment, corrected, file)`` -- deterministic, and derived from
    no timestamp at all.  Corrections are reachable, labelled
    ``corrected: true``, and linked both ways via ``corrected_by``/``corrects``.
    A reader always knows which of the two they are looking at.

    Each row also carries a ``summary``: the aggregate fields the console
    renders, so a selector over eight reports does not ship eight whole
    reports.  ``_harness_report`` decides what is a report at all -- by shape,
    not by filename, because ``results/`` also holds things that are not
    harness output and labelling those "frozen harness report" would be a
    small lie told by a dropdown.
    """
    base = os.path.join(_root(root), RESULTS_DIR)
    reports = []
    if os.path.isdir(base):
        for name in sorted(n for n in os.listdir(base) if n.endswith(".json")):
            full = os.path.join(base, name)
            body = _maybe_json(full)
            if body is None:
                continue
            # results/ also holds things that are not harness reports at all --
            # results/heldout-2-sleep-audit.json, for one. Labelling those
            # "frozen harness report" would be a small lie told by a dropdown.
            if not _harness_report(body):
                continue
            # THREE VERSIONS OF THE SAME RUN, and a reader must always know
            # which one is on screen. Ashwin's instruction, 2026-12-19:
            # preserve the frozen originals and the corrected companions, and
            # distinguish all three explicitly once the scored reports exist.
            #
            #   frozen    what eval/harness.py emitted. Inside the freeze.
            #   corrected a C-023 companion. Same runs, two reporting defects
            #             repaired OUTSIDE the frozen harness, which cannot be
            #             edited in place.
            #   scored    written after the human passes close, carrying the
            #             claim-support and diagnosis numbers a person
            #             produced. Different NUMBERS, not a different run.
            #
            # The distinction is by shape first and filename second, so a file
            # renamed by hand cannot change what it claims to be.
            is_scored = bool(body.get("scoring")) or name.endswith("-scored.json")
            is_corrected = (
                not is_scored
                and (bool(body.get("correction")) or name.endswith("-corrected.json"))
            )
            version = "scored" if is_scored else "corrected" if is_corrected else "frozen"
            rel = os.path.relpath(full, _root(root))
            derives_from = None
            if is_corrected:
                derives_from = rel.replace("-corrected.json", ".json")
            elif is_scored:
                derives_from = (body.get("scoring") or {}).get("derives_from") \
                    or rel.replace("-scored.json", ".json")
            reports.append(
                {
                    "file": rel,
                    "experiment": body.get("experiment"),
                    "split": body.get("split"),
                    "modified_at": _iso(os.path.getmtime(full)),
                    "problems": len(body.get("problems") or []),
                    "version": version,
                    # Kept for clients written before `version` existed. It
                    # means "not the frozen original", which is what every
                    # existing caller used it for.
                    "corrected": version != "frozen",
                    "kind": {
                        "frozen": "frozen harness report",
                        "corrected": "corrected companion (C-023)",
                        "scored": "scored report (human passes applied)",
                    }[version],
                    "corrects": derives_from,
                    "correction_notes": (
                        (body.get("correction") or {}).get("notes") if is_corrected
                        else (body.get("scoring") or {}).get("notes") if is_scored
                        else None
                    ),
                    "report": body,
                }
            )

    # Link each frozen report to its correction, so a reader of one is told the
    # other exists rather than having to notice the filename.
    by_file = {row["file"]: row for row in reports}
    ORDER = _VERSION_ORDER
    for row in reports:
        row["corrected_by"] = None
        row["scored_by_file"] = None
    for row in reports:
        parent = by_file.get(row["corrects"])
        if parent is None:
            continue
        if row["version"] == "corrected":
            parent["corrected_by"] = row["file"]
        elif row["version"] == "scored":
            parent["scored_by_file"] = row["file"]

    reports.sort(key=lambda row: (row["split"], row["experiment"],
                                  ORDER[row["version"]], row["file"]))
    originals = [row for row in reports if row["version"] == "frozen"]
    chosen = originals[0] if originals else None
    return {
        # Kept for clients that want one. It is NOT "the" evaluation and the
        # payload says so.
        "report": chosen["report"] if chosen else None,
        "chosen_file": chosen["file"] if chosen else None,
        "chosen_experiment": chosen["experiment"] if chosen else None,
        "chosen_is_corrected": False if chosen else None,
        "chosen_corrected_by": chosen["corrected_by"] if chosen else None,
        "chosen_because": (
            "first of the %d FROZEN reports in %s under a total order on "
            "(split, experiment, corrected, file) -- by rule, never by date. "
            "%d corrected companion(s) are excluded from this choice because a "
            "companion is always newer than what it corrects. Splits and "
            "experiments are scored separately and their numbers are never "
            "combined."
            % (len(originals), RESULTS_DIR, len(reports) - len(originals))
            if chosen
            else None
        ),
        "versions_present": sorted({row["version"] for row in reports}),
        "scored_reports": [
            {k: v for k, v in row.items() if k != "report"}
            for row in reports if row["version"] == "scored"
        ],
        "corrected_companions": [
            {k: v for k, v in row.items() if k != "report"}
            for row in reports if row["version"] == "corrected"
        ],
        "reports": [
            dict({k: v for k, v in row.items() if k != "report"},
                 summary={**{key: row["report"][key] for key in (
                     "split", "experiment", "harness_version", "rubric_version",
                     "problems", "caveats", "reportable_as_clean")},
                     "arms": {arm: {key: value for key, value in fields.items()
                                    if key in ("runs_found", "scenarios_in_set", "diagnosis",
                                               "reportable_as_clean", "model", "claim_support",
                                               "citation_validity")}
                              for arm, fields in row["report"]["arms"].items()}})
            for row in reports
        ],
        "available": sorted(os.listdir(base)) if os.path.isdir(base) else [],
        "provenance": provenance.evaluation_provenance(
            chosen["report"] if chosen else None,
            chosen["file"] if chosen else None,
        ),
    }


# ---------------------------------------------------------------------------
# overview
# ---------------------------------------------------------------------------


def overview(root: Any = None) -> Dict[str, Any]:
    runs = list_runs(root)
    log = gate_log(root)
    scenarios = catalogue(root)
    selection = run_selection(root)
    stops: Dict[str, int] = {}
    for run in runs:
        stops[run.get("stop_reason")] = stops.get(run.get("stop_reason"), 0) + 1
    reports = evaluation(root)
    covered = {
        (run.get("selection") or {}).get("scenario_id")
        for run in runs
        if (run.get("selection") or {}).get("status") == "selected"
    }
    covered.discard(None)
    return {
        "api_version": API_VERSION,
        # THE TWO EIGHTEENS ARE DIFFERENT EIGHTEENS. There are 18 scenarios in
        # the catalogue and 18 run folders on disk, and the coincidence has
        # already misled one reader of this dashboard. `runs` counts folders.
        # `runs_selected` counts the ones the manifest says answer a scenario.
        # `scenarios_with_a_selected_run` counts scenarios, and is the only one
        # of the three that may ever be read as evaluation coverage.
        "counts": {
            "scenarios": len(scenarios),
            "scenarios_dev": sum(1 for s in scenarios if s.get("split") == "dev"),
            "scenarios_held_out": sum(1 for s in scenarios if s.get("split") == "held-out"),
            "scenarios_with_a_selected_run": len(covered),
            "scenarios_with_no_run": len(scenarios) - len(covered),
            "runs": len(runs),
            "runs_selected": selection["counts"]["selected"],
            "runs_excluded": selection["counts"]["excluded"],
            "runs_undeclared": selection["counts"]["undeclared"],
            "runs_live": sum(1 for r in runs if (r.get("provenance") or {}).get("live")),
            "runs_replay": sum(
                1 for r in runs if (r.get("provenance") or {}).get("live") is False
            ),
            # Genuine gate activity. log["counts"] already excludes the
            # flagged entries; the contaminated figures travel beside
            # them under their own names so neither can be mistaken for the
            # other.
            "approvals": log["counts"].get("approve", 0),
            "releases": log["counts"].get("release", 0),
            "refusals": log["refusals_genuine"],
            "refusals_flagged": log["refusals_flagged"],
            "gate_entries": log["total_genuine"],
            "gate_entries_flagged": log["flagged"],
        },
        "stop_reasons": stops,
        "selection": {
            "available": selection["available"],
            "frozen": selection.get("frozen"),
            "manifest": RUN_MANIFEST,
            "policy": selection.get("policy"),
            "note": (
                "%d run folders on disk; %d selected as evaluation results, %d "
                "preserved and excluded with a reason, %d undeclared. %d of %d "
                "catalogue scenarios have a selected run. The run list is a "
                "history of both splits, including excluded runs. It is not the evaluation set."
                % (
                    len(runs),
                    selection["counts"]["selected"],
                    selection["counts"]["excluded"],
                    selection["counts"]["undeclared"],
                    len(covered),
                    len(scenarios),
                )
            ),
        },
        "not_measured": _not_measured(root, reports),
    }


#: frozen < corrected < scored. One definition, shared by the report linker
#: and by _not_measured, because two copies of a ranking are a defect waiting
#: for someone to add a fourth version to one of them.
_VERSION_ORDER = {"frozen": 0, "corrected": 1, "scored": 2}


def _not_measured(root: Any, reports: Dict[str, Any]) -> List[Dict[str, Any]]:
    """What this project does not know, given the same weight as what it does."""
    evaluation_state = reports["provenance"]["state"]
    rows = reports["reports"]

    def latest(candidates):
        """The most-scored version of each (split, experiment).

        Human scoring lands in results/<name>-scored.json; the frozen report
        and its corrected companion are preserved records of what was known
        before those labels existed. Counting outstanding work off the frozen
        report is how this page kept saying "11 claim(s) still carry no human
        label" after the eleventh had been labelled. The frozen numbers are
        still true of 2026-12-18 and are still shown on the Evaluation page --
        they are just not the answer to "what is left to do".
        """
        best = {}
        for row in candidates:
            key = (row["split"], row["experiment"])
            rank = _VERSION_ORDER.get(row.get("version"), 0)
            if key not in best or rank > _VERSION_ORDER.get(best[key].get("version"), 0):
                best[key] = row
        return [best[key] for key in sorted(best)]

    held = latest([r for r in rows if r["split"] == "held-out"])
    completed = {r["experiment"] for r in held if all(
        a["runs_found"] == a["scenarios_in_set"] > 0 for a in r["summary"]["arms"].values())}
    # COVERAGE IS NOT A RESULT. A run folder for every scenario says the
    # scenarios ran, nothing more: held-out experiment A's baseline arm has a
    # record for all 7 and every one of them truncated. So a split is only
    # "reported" when every arm also declares itself reportable as clean AND
    # no human judgement is still outstanding on it. Otherwise "partial",
    # which is the honest word for "it ran and you may not quote it yet".
    clean = all(r["summary"]["reportable_as_clean"] for r in held)
    # BOTH arms. Appendix A judges the baseline under the same rules as the
    # agent, and counting only the agent is how four baseline diagnoses sat
    # unscored while every tool reported the pass complete (C-026).
    pending_held = sum(
        arm[field]["unscored"]
        for r in held for arm in r["summary"]["arms"].values()
        for field in ("claim_support", "diagnosis")
        if isinstance(arm.get(field), dict) and "unscored" in arm[field]
    )
    if not held:
        status = provenance.NOT_RUN
    elif len(completed) == 2 and clean and not pending_held:
        status = "reported"
    else:
        status = "partial"
    current = [r["summary"] for r in latest(rows)]
    # Every arm of the most-scored version of every report, not just the agent.
    arms = [arm for report in current for arm in report["arms"].values()]

    def outstanding(field):
        return sum(
            arm[field]["unscored"] for arm in arms
            if isinstance(arm.get(field), dict) and "unscored" in arm[field]
        )

    def progress(field):
        if not arms:
            return provenance.NOT_RUN
        return "partial" if outstanding(field) else "reported"

    return [
        {"what": "claim support", "state": progress("claim_support"),
         "detail": "Judged by a person against eval/RUBRIC.md and NEVER computed by "
                   "the harness. %d claim(s) still carry no human label; unscored is "
                   "not a pass. See Evaluation, per split."
                   % outstanding("claim_support")},
        {"what": "diagnosis accuracy", "state": progress("diagnosis"),
         "detail": "Judged by a person against the catalogue's true_cause, in a "
                   "second pass after claim support. The harness grades only "
                   "abstentions, mechanically. %d verdict(s) outstanding; unscored "
                   "is not a pass."
                   % outstanding("diagnosis")},
        {"what": "baseline arm", "state": "reported" if current else provenance.NOT_RUN,
         "detail": "Present in every report, and present is not sound: experiment A's "
                   "baseline truncated on all 11 dev runs and all 7 held-out runs at "
                   "the 8192-token ceiling, so its comparison does not hold. "
                   "Experiment B's does. See eval/DEV-RESULTS.md."},
        {"what": "held-out evaluation", "state": status,
         "detail": "%d of 2 experiments have a record for every scenario in both arms. "
                   "Coverage is not a result: it does not imply a clean comparison or "
                   "a completed human pass." % len(completed)},
        {
            "what": "evaluation report",
            "state": evaluation_state,
            "detail": "The adapter reads a frozen report and never runs the harness.",
        },
    ]
