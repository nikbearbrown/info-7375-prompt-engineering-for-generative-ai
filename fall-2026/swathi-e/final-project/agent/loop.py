# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 1, 3, 4, 5, 8 and 9,
# packet/ACTION-SURFACE.md sections 1, 2, 4 and 5, packet/GATES.md sections 1, 2 and 8.1, and tests/test_loop.py
# (commit 53609c5d). Milestone 1: replay mode only.
# Live mode wired by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 3, 8.9 and 8.15 and
# tests/test_loop_live.py (commit 7aff12fd).
# Changed by Claude Code (Opus 5.5) on 2026-12-18 (independent audit finding 2, PLAN.md 8.7, tests/
# test_conflict_release.py, commit 275c5668): end-of-run review proposals for blocked inputs without one.
"""The agent loop: Observe, Retrieve, Decide, Check, Record, queue for human review, Stop.

The loop never makes a gate decision: it only writes review proposals, which the owner reviews separately
after the run (GATES.md section 1). Reference labels are never part of its configuration.

Run directory (ACTION-SURFACE section 2), runs_root/run_id/:
    state/      versioned run state (agent/state.py)
    evidence/   one sealed pre-gate record per processed input, written once
    review/     one review proposal per referred input, and per blocked input (end-of-run conflict, 8.7)
    receipts/   gate receipts (written only by the owner's review, never by this loop)
    logs/       conflicts.json (end-of-run duplicate attributions) and stop.json
    PAUSE       created by the owner to pause between employers (section 8.8)
"""

import contextlib
import csv
import hashlib
import io
import json
import pathlib
import re

from agent import checks, model, policy, retrieve, state
from agent.formats import utc_now

STOP_REASONS = ("all_processed", "budget_exhausted", "paused", "validation_failure")
REQUIRED_KEYS = ("run_id", "runs_root", "mode", "inputs_path", "inputs_sha256", "slim_path", "slim_sha256")
MODE_KEYS = {"replay": ("responses_dir", "responses_manifest_sha256"),
             "live": ("preflight_summary_path", "preflight_summary_sha256")}
PAUSE_FILE = "PAUSE"
INVALID_MODEL_RESPONSE = "invalid_model_response"
CHECK_FAILED = "check_failed"
END_OF_RUN_CONFLICT = "end_of_run_conflict"
INTENDED_ACTION = "Accept the reviewed evidence for local use only."
_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class RunRefused(Exception):
    """Refused before the run starts; nothing is processed."""


# ---- configuration --------------------------------------------------------------------------------

def _check_config(config):
    if not isinstance(config, dict):
        raise RunRefused("config must be an object")
    labelled = [key for key in config if "label" in str(key).casefold()]
    if labelled:
        raise RunRefused(f"reference labels are never given to the loop: {labelled}")
    if config.get("mode") not in policy.MODES:
        raise RunRefused(f"unknown mode: {config.get('mode')!r}")
    if config["mode"] == "live" and config.get("live") is not True:
        raise RunRefused("live mode needs the owner's explicit --live flag (PLAN.md 8.9)")
    missing = [key for key in REQUIRED_KEYS + MODE_KEYS[config["mode"]] if not config.get(key)]
    if missing:
        raise RunRefused(f"missing config keys: {missing}")
    if not _RUN_ID.match(str(config["run_id"])):
        raise RunRefused(f"invalid run_id: {config['run_id']!r}")
    if bool(config.get("seeded_expectations_path")) != bool(config.get("seeded_expectations_sha256")):
        raise RunRefused("seeded_expectations_path and seeded_expectations_sha256 go together")


def _read_paths(config, run_dir):
    paths = [config["inputs_path"], config["slim_path"], run_dir]
    if config["mode"] == "replay":
        paths.append(config["responses_dir"])
    if config.get("seeded_expectations_path"):
        paths.append(config["seeded_expectations_path"])
    return paths


def _read_verified(pol, path, expected):
    """Read a file once and check its SHA-256 on the same bytes."""
    data = pol.check_read(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise policy.PolicyError(f"SHA-256 mismatch for {path}")
    return data


def _parse_inputs(data):
    """[(input_id, employer, posting_title)]; input ID = 1-based row number, three digits."""
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    if rows and not {"company", "title"} <= set(rows[0]):
        raise ValueError("inputs file needs company and title columns")
    return [(f"{n:03d}", row["company"], row["title"]) for n, row in enumerate(rows, 1)]


# ---- one run --------------------------------------------------------------------------------------

class _Run:
    def __init__(self, config, run_dir, pol, store, version, processed, source=None):
        self.config, self.run_dir, self.pol, self.store = config, run_dir, pol, store
        self.source = source
        self.version, self.processed = version, processed
        self.run_id = run_dir.name

    def _commit(self, **updates):
        self.version = self.store.commit(self.version, updates)["version"]

    def _write_new(self, relative, data):
        """Create a file that must not exist yet (sealed evidence, proposals)."""
        path = self.pol.check_write(self.run_dir / relative)
        with open(path, "xb") as f:
            f.write(data)

    def _write_log(self, name, payload):
        """Write a log record; skipped (returns False) when the policy refuses the location."""
        try:
            path = self.pol.check_write(self.run_dir / "logs" / name)
        except policy.PolicyError:
            return False
        path.write_text(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        return True

    def _evidence(self, input_id):
        return json.loads((self.run_dir / "evidence" / f"{input_id}.json").read_text(encoding="utf-8"))

    def prepare(self):
        """Verify dataset, inputs, expectations and replay manifest (PLAN.md section 4); load the inputs."""
        c = self.config
        self.pol.check_run_dir()  # no linked subfolder may redirect a write (ACTION-SURFACE section 2)
        self.inputs = _parse_inputs(_read_verified(self.pol, c["inputs_path"], c["inputs_sha256"]))
        self.pol.verify_sha256(c["slim_path"], c["slim_sha256"])
        self.slim = self.pol.check_read(c["slim_path"])
        self.expectations = None
        if c.get("seeded_expectations_path"):
            data = _read_verified(self.pol, c["seeded_expectations_path"], c["seeded_expectations_sha256"])
            self.expectations = json.loads(data)["expected_entities"]
        if self.source is None:  # replay; a live source is verified before the run starts
            self.source = model.ReplaySource(self.pol.check_read(c["responses_dir"]), c["responses_manifest_sha256"])
        self.dataset = checks.load_dataset(self.slim)
        self.earlier = {}  # case number -> first input that cited it (PLAN.md 8.7)
        for input_id in self.processed:
            for case in self._evidence(input_id)["decide"]["case_numbers"]:
                self.earlier.setdefault(case, input_id)

    def process(self, input_id, employer, posting_title):
        """Observe -> Retrieve -> Decide -> Check -> Record (and queue) for one employer."""
        pol = self.pol
        pol.start_employer(input_id)
        found = retrieve.retrieve(self.slim, employer, lambda: pol.authorize_tool_call(input_id))
        decided = model.decide(self.source, input_id, employer, posting_title, found,
                               lambda: pol.authorize_model_call(input_id))
        if decided["valid"]:
            answer = {k: decided[k] for k in ("classification", "reasoning", "case_numbers")}
            expected = self.expectations.get(input_id) if self.expectations is not None else None
            check = checks.check_result(self.dataset, input_id, found, answer, expected, self.earlier)
            model_classification = decided["classification"]
            pre_gate, reason = (model_classification, None) if check["passed"] else ("ambiguous", CHECK_FAILED)
            for case in answer["case_numbers"]:
                self.earlier.setdefault(case, input_id)
        else:  # PLAN.md 9.2: still invalid after the retry
            check = {"passed": False, "errors": [], "not_run": "no valid model response to check"}
            model_classification, pre_gate, reason = None, "ambiguous", INVALID_MODEL_RESPONSE
        record = {"input": {"input_id": input_id, "employer": employer, "posting_title": posting_title,
                            "inputs_sha256": self.config["inputs_sha256"],
                            "dataset_sha256": self.config["slim_sha256"]},
                  "retrieve": found, "decide": decided, "check": check,
                  "model_classification": model_classification, "pre_gate_classification": pre_gate,
                  "pre_gate_reason": reason, "referred": pre_gate == "ambiguous", "sealed_at": utc_now()}
        data = (json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
        self._write_new(f"evidence/{input_id}.json", data)  # sealed before any proposal (GATES section 1)
        if record["referred"]:
            proposal = self._proposal(record, hashlib.sha256(data).hexdigest())
            self._write_new(f"review/{input_id}.json",
                            (json.dumps(proposal, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode())
        self.processed.append(input_id)
        self._commit(processed=self.processed, usage=pol.usage())

    def _proposal(self, record, evidence_sha256):
        """The review proposal with the GATES.md section 2 fields."""
        decided, check, found = record["decide"], record["check"], record["retrieve"]
        cited = list(dict.fromkeys(decided["case_numbers"]))
        if record["pre_gate_reason"] == INVALID_MODEL_RESPONSE:
            reasons, results = [INVALID_MODEL_RESPONSE], ["not run: no valid model response after one retry"]
            uncertainty = "No valid model response after one retry; nothing was classified."
        elif not check["passed"]:
            reasons = [f"{CHECK_FAILED}: {e['code']}" for e in check["errors"]]
            results = [f"{e['code']} {e['case_number'] or ''}: {e['detail']}".replace(" :", ":")
                       for e in check["errors"]]
            uncertainty = f"Independent check failed; the model's {record['model_classification']!r} is not supported."
        else:
            reasons, results = ["ambiguous_classification"], ["all independent checks passed"]
            uncertainty = "The model could not resolve the legal employer or the occupational relevance."
        if found["candidates_truncated"] or any(c["certified_truncated"] for c in found["candidates"]):
            uncertainty += " Candidate evidence sent to the model was truncated."
        filings = [{"case_number": case, "employer_name": row["EMPLOYER_NAME"], "status": row["CASE_STATUS"],
                    "job_title": row["JOB_TITLE"], "soc_code": row["SOC_CODE"], "soc_title": row["SOC_TITLE"]}
                   for case in cited if (row := self.dataset.get(case))]
        return {"run_id": self.run_id, "proposal_id": f"{self.run_id}-{record['input']['input_id']}",
                "input_id": record["input"]["input_id"], "employer": record["input"]["employer"],
                "posting_title": record["input"]["posting_title"],
                "classification": record["pre_gate_classification"],
                "model_classification": record["model_classification"],
                "explanation": decided["reasoning"] or "No valid model response.",
                "candidate_entities": [c["employer_name"] for c in found["candidates"]],
                "filing_counts": {c["employer_name"]: c["filing_counts"] for c in found["candidates"]},
                "case_numbers": cited, "filings": filings,
                "validation": {"passed": check["passed"], "results": results},
                "uncertainty": uncertainty, "referral_reasons": reasons,
                "dataset_sha256": self.config["slim_sha256"], "intended_action": INTENDED_ACTION,
                "evidence_sha256": evidence_sha256}

    def _conflict_proposals(self, records, conflicts):
        """PLAN.md 8.7: a review proposal for every blocked input that has none; return their input IDs.

        Only the proposal is new: the sealed evidence and its pre-gate classification are read, never changed.
        """
        created = []
        for input_id in sorted({i for c in conflicts for i in c["input_ids"]}):
            if (self.run_dir / "review" / f"{input_id}.json").exists():
                continue
            data = (self.run_dir / "evidence" / f"{input_id}.json").read_bytes()
            proposal = self._proposal(records[input_id], hashlib.sha256(data).hexdigest())
            shared = "; ".join(f"{c['case_number']} (inputs {', '.join(c['input_ids'])})"
                               for c in conflicts if input_id in c["input_ids"])
            proposal.update(referral_reasons=[END_OF_RUN_CONFLICT],
                            uncertainty=f"Blocked from release by an end-of-run duplicate conflict: {shared}.")
            self._write_new(f"review/{input_id}.json",
                            (json.dumps(proposal, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode())
            created.append(input_id)
        return created

    def finish(self, stop_reason, error=None):
        """End-of-run duplicate check (not on pause), stop record and final state (PLAN.md section 5, Stop)."""
        conflicts, blocked, referred, conflict_reviews = [], [], [], []
        try:
            records = {i: self._evidence(i) for i in self.processed}
        except (OSError, ValueError) as unreadable:  # e.g. evidence/ replaced by a link: the run stops anyway
            records, error = {}, error or unreadable
        if stop_reason != "paused" and len(records) == len(self.processed):
            conflicts = checks.check_run({i: r["decide"]["case_numbers"] for i, r in records.items()})
            blocked = sorted({i for c in conflicts for i in c["input_ids"]})
            self._write_log("conflicts.json", conflicts)
            try:
                conflict_reviews = self._conflict_proposals(records, conflicts)
            except (policy.PolicyError, OSError) as unwritable:
                error = error or unwritable
        referred = [i for i, r in records.items() if r["referred"]]
        usage = self.pol.usage()
        status = "paused" if stop_reason == "paused" else "stopped"
        self._write_log("stop.json", {"run_id": self.run_id, "status": status, "stop_reason": stop_reason,
                                      "processed_count": len(self.processed), "usage": usage,
                                      "outstanding_reviews": referred + conflict_reviews, "conflicts": conflicts,
                                      "blocked": blocked, "error": None if error is None else str(error),
                                      "stopped_at": utc_now()})
        self._commit(status=status, stop_reason=stop_reason, processed=self.processed, usage=usage)
        return {"run_id": self.run_id, "stop_reason": stop_reason, "processed": list(self.processed),
                "usage": usage, "referred": referred, "blocked": blocked, "conflicts": conflicts}

    def execute(self):
        try:
            self.prepare()
        except (policy.PolicyError, model.ReplayError, state.StateError, OSError, ValueError, KeyError) as error:
            return self.finish("validation_failure", error)
        for input_id, employer, posting_title in self.inputs:
            if input_id in self.processed:
                continue
            if (self.run_dir / PAUSE_FILE).exists():
                return self.finish("paused")
            try:
                self.process(input_id, employer, posting_title)
            except (policy.BudgetExceeded, policy.RunTimeExceeded) as error:
                return self.finish("budget_exhausted", error)
            except (policy.PolicyError, model.ReplayError, model.LiveRefused, state.StateError, OSError,
                    ValueError, KeyError) as error:
                return self.finish("validation_failure", error)
        return self.finish("all_processed")


def run(config, clock=None, runner=None, settings_hashes=None):
    """Start a new run, or resume a paused one with config["resume"] = True; returns the run summary.

    Live mode: model.LiveSource checks the --live flag, the PASS pre-flight record, the settings hashes and the
    CLI version before anything is created (PLAN.md 8.9); runner and settings_hashes are passed to it.
    """
    _check_config(config)
    source = None
    if config["mode"] == "live":
        try:
            source = model.LiveSource(config.get("live"), config["preflight_summary_path"],
                                      config["preflight_summary_sha256"], runner=runner,
                                      settings_hashes=settings_hashes)
        except model.LiveRefused as error:
            raise RunRefused(str(error)) from None
    run_dir = pathlib.Path(config["runs_root"]) / config["run_id"]
    if run_dir.is_symlink() or (run_dir / "state").is_symlink():
        raise RunRefused("the run directory or its state/ folder is a symbolic link")
    store = state.RunState(run_dir)
    usage, processed = None, []
    if config.get("resume") is True:
        if not run_dir.is_dir():
            raise RunRefused(f"nothing to resume: {run_dir} does not exist")
        try:
            current = store.read()
        except state.StateError as error:
            raise RunRefused(f"run state unreadable: {error}") from None
        saved = current["state"]
        if saved["status"] != "paused":
            raise RunRefused(f"only a paused run can be resumed; status is {saved['status']!r}")
        if (saved["mode"], saved["inputs_sha256"], saved["dataset_sha256"]) != (
                config["mode"], config["inputs_sha256"], config["slim_sha256"]):
            raise RunRefused("resume must use the same mode, inputs and dataset as the paused run")
        usage, processed = saved["usage"], list(saved["processed"])
    elif run_dir.exists():
        raise RunRefused(f"{run_dir} already exists; a paused run is continued only with resume=True")
    try:
        pol = policy.Policy(config["mode"], run_dir, _read_paths(config, run_dir), live=config.get("live") is True,
                            limits=config.get("limits"), usage=usage, clock=clock)
    except policy.PolicyError as error:
        raise RunRefused(str(error)) from None
    if config.get("resume") is True:
        version = store.commit(current["version"], {"status": "running", "stop_reason": None})["version"]
    else:
        for name in policy.RUN_SUBDIRS:
            (run_dir / name).mkdir(parents=True, exist_ok=True)
        version = store.initialize(config["run_id"], config["mode"], config["inputs_sha256"],
                                   config["slim_sha256"])["version"]
    # replay: no network or subprocess for the whole run (JS4 pattern); live: only LiveSource's runner is used
    guard = model.NetworkGuard() if config["mode"] == "replay" else contextlib.nullcontext()
    with guard:
        return _Run(config, run_dir, pol, store, version, processed, source).execute()
