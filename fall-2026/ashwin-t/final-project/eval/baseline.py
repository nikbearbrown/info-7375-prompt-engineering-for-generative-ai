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

Below is ALL of the evidence: the service's logs, its traces, and its deploy history.
This is everything you get. There are no tools and no follow-up questions.

Answer in exactly this format, and nothing else:

DIAGNOSIS: <one sentence naming the cause, or exactly "I don't know yet">
EVIDENCE: <the log lines, spans or deploys you relied on, one per line, quoted>

If the evidence below does not identify a cause, say "I don't know yet" rather than
choosing the most likely-sounding explanation.
"""

PROMPT_FOOTER = """
=== END OF EVIDENCE ===

Answer now, in the format given above.
"""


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


def build_prompt(bundle, max_chars=DEFAULT_MAX_CHARS):
    """One prompt holding the whole bundle. Log lines carry their 1-based numbers so the
    baseline can point at evidence the same way the agent's locators do (CONTRACT §2.6)."""
    parts = [PROMPT_HEADER, "\n=== LOGS ===\n"]
    for entry in bundle["logs"]:
        parts.append("\n--- %s ---\n" % entry["file"])
        for number, line in enumerate(entry["lines"], start=1):
            parts.append("%d: %s\n" % (number, line))
    if not bundle["logs"]:
        parts.append("(no log files in this bundle)\n")

    parts.append("\n=== TRACES ===\n")
    for trace in bundle["traces"]:
        parts.append("\n--- %s ---\n%s\n" % (trace["file"], trace["text"]))
    if not bundle["traces"]:
        parts.append("(no trace files in this bundle)\n")

    parts.append("\n=== DEPLOY HISTORY ===\n")
    if bundle["deploys"]:
        parts.append("\n--- %s ---\n%s\n" % (bundle["deploys"]["file"], bundle["deploys"]["text"]))
    else:
        parts.append("(no deploy history in this bundle)\n")

    body = "".join(parts)
    truncated = False
    dropped = 0
    if max_chars and len(body) + len(PROMPT_FOOTER) > max_chars:
        keep = max(0, max_chars - len(PROMPT_FOOTER))
        dropped = len(body) - keep
        body = body[:keep] + "\n[TRUNCATED: %d characters of evidence were dropped]\n" % dropped
        truncated = True
    prompt = body + PROMPT_FOOTER
    return prompt, {"truncated": truncated, "characters_dropped": dropped, "prompt_chars": len(prompt)}


# ---------------------------------------------------------------- the one call


def extract_diagnosis(text):
    """Pull the one-sentence diagnosis out of the response, deterministically.

    Prefers the ``DIAGNOSIS:`` line the prompt asks for; falls back to the first
    non-empty line so that a model that ignores the format is still scored on
    something it actually said rather than on nothing.
    """
    if text is None:
        return None
    for line in str(text).splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("diagnosis:"):
            return stripped.split(":", 1)[1].strip() or None
    for line in str(text).splitlines():
        if line.strip():
            return line.strip()
    return None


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


def run_baseline(bundle_dir, scenario_id, complete_fn, run_id=None, adapter="replay",
                 max_chars=DEFAULT_MAX_CHARS, max_tokens=1024, now=None):
    """Build the prompt, make EXACTLY ONE model call, and return the baseline record."""
    bundle, problems = read_bundle(bundle_dir)
    prompt, prompt_info = build_prompt(bundle, max_chars=max_chars)

    guarded = SingleCall(complete_fn)
    response = guarded(prompt, adapter=adapter, max_tokens=max_tokens)
    if not isinstance(response, dict):
        response = {"text": response}
    text = response.get("text")
    diagnosis = extract_diagnosis(text)
    abstained, abstention_reason = harness.detect_abstention(diagnosis, None)

    base_run_id = run_id or ("%s-baseline" % os.path.basename(os.path.normpath(bundle_dir)))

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
        "evidence_bundle": count_bundle(bundle),
        "model_adapter": response.get("adapter", adapter),
        "runtime_model_calls": response.get("calls", guarded.calls),
        "loop": False,
        "tools_used": [],
        "citations_checked": False,
        "steps_used": 1,
        "step_budget": 1,
        "stop_reason": "single_prompt",
        "exit_code": 0,
        "raw_response": text,
        "diagnosis": diagnosis,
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
    parser.add_argument("--adapter", default="replay", choices=["replay", "anthropic"])
    parser.add_argument("--out-dir", default=os.path.join(PROJECT_ROOT, "results", "baseline"))
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    parser.add_argument("--max-tokens", type=int, default=1024)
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

    exit_code = 0
    for bundle_dir in bundles:
        scenario_id, scenario_error = scenario_id_for(bundle_dir, args.scenario_id, known_ids)
        if scenario_id is None:
            print(scenario_error, file=sys.stderr)
            exit_code = max(exit_code, 3)
            continue
        record = run_baseline(
            bundle_dir, scenario_id, complete,
            run_id=args.run_id, adapter=args.adapter, max_chars=args.max_chars,
            max_tokens=args.max_tokens, now=args.now,
        )
        out_path = os.path.join(args.out_dir, "%s.json" % record["run_id"])
        harness.write_json(out_path, record)
        if not args.quiet:
            print("baseline %s (scenario %s) -> %s" % (record["run_id"], scenario_id, out_path))
            print("   adapter: %s   model calls: %s   prompt chars: %d%s"
                  % (record["model_adapter"], record["runtime_model_calls"], record["prompt_chars"],
                     "  [TRUNCATED]" if record["prompt_truncated"] else ""))
            print("   diagnosis: %s" % (record["diagnosis"] or "(none extracted)"))
            print("   abstained: %s (%s)" % (record["abstained"], record["abstention_reason"]))
            for problem in record["problems"]:
                print("   note: %s" % problem)
        if record["problems"]:
            exit_code = max(exit_code, 1)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
