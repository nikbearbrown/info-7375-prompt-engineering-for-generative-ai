#!/usr/bin/env python3
"""TraceCase evaluation harness.

Reads a scenario set (``faults/catalogue.json``), the agent's run folders
(``evidence/runs/<run_id>/``) and, optionally, single-prompt baseline records
(``results/baseline/<run_id>.json``), and reports THREE NUMBERS THAT ARE NEVER MERGED
(CONTRACT.md §5):

  1. citation validity   computed here, in code, from the checker's ``citation_status``.
  2. claim support       READ from a human label file scored against eval/RUBRIC.md.
                         This module never computes it, never infers it, and never
                         defaults it to a pass. No label -> "unscored".
  3. diagnosis accuracy  the run's diagnosis against the scenario's ``true_cause``.
                         Adjudicated by a person, except for the two cases that follow
                         from the catalogue itself and are therefore done in code:
                         abstentions (split by ``answerable``), and a confident answer
                         on an ``answerable: false`` scenario (rule D4: incorrect).

Also reported separately: refused actions, steps used, and abstentions split into
(a) abstentions on ``answerable: false`` scenarios, which count as CORRECT, and
(b) abstentions on answerable scenarios, which are NEVER counted as correct.

The report deliberately contains no single headline percentage. Correct, incorrect,
abstained, unscored and no-run are five separate counts and stay that way.

Python 3 standard library only. No network. Deterministic given its inputs.
Every other module may be absent; that is reported, not crashed on.
"""

import argparse
import hashlib
import json
import os
import sys

RUBRIC_VERSION = "rubric-v1"
HARNESS_VERSION = "harness-v1"
LABEL_FILE_VERSION = "1"

SUPPORT_LABELS = ("supported", "partial", "unsupported", "unscorable")
DIAGNOSIS_VERDICTS = ("correct", "incorrect")
CITATION_STATUSES = ("verified", "missing", "mismatched")

#: Abstention markers, applied to the one-sentence diagnosis only (never to a whole
#: response body) and applied identically to the agent arm and the baseline arm, so
#: that neither is advantaged. A human may override per run via ``abstained_override``
#: in the label file; see eval/RUBRIC.md Appendix A, rule D3.
ABSTENTION_MARKERS = (
    "i don't know",
    "i do not know",
    "i dont know",
    "insufficient evidence",
    "not enough evidence",
    "cannot determine",
    "can't determine",
    "cant determine",
    "unable to determine",
    "no cause identified",
    "cause not identified",
    "unknown cause",
)

#: ``stop_reason`` values in a RunManifest that are an abstention outright.
ABSTAINING_STOP_REASONS = ("insufficient_evidence",)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: The files whose contents define "the evaluation as it was run". Ashwin's protocol is
#: dev cases first, then FREEZE prompts, model configuration, scoring rules and
#: implementation, and only then the held-out set. A result that cannot say what it was
#: run against is not evidence, so every report carries a fingerprint over these.
#:
#: Widened at the 2026-12-18 freeze (C-022). The original three files covered the
#: scoring rubric and the two evaluation programs, which is what a *harness* fingerprint
#: needs. It did not cover the prompt, the model configuration, the agent loop or the
#: gate -- so the same fingerprint could have been produced by two runs using different
#: prompts. Since the whole point of the freeze is that a held-out number was produced
#: by the same system as the development numbers, every input to that system is now in.
#:
#: Grouped by what Ashwin named when he authorised the freeze.
FROZEN_FILES = (
    # the scoring rubric
    os.path.join("eval", "RUBRIC.md"),
    # the evaluation methodology
    os.path.join("eval", "harness.py"),
    os.path.join("eval", "baseline.py"),
    os.path.join("eval", "RUN-POLICY.md"),
    # the selection rule (MS-1)
    os.path.join("eval", "SELECTION-RULE.md"),
    # the prompts -- P-1 and P-2 both live here, and the worked example with them
    os.path.join("agent", "loop.py"),
    # the model configuration: adapters, num_ctx, num_predict, temperature, seed
    os.path.join("agent", "model.py"),
    os.path.join("agent", "context.py"),
    # the implementation the three numbers depend on
    os.path.join("agent", "checker.py"),
    os.path.join("agent", "gate.py"),
    os.path.join("agent", "fingerprint.py"),
    os.path.join("agent", "canon.py"),
    os.path.join("agent", "policy.py"),
    os.path.join("agent", "__main__.py"),
    os.path.join("agent", "tools", "__init__.py"),
    os.path.join("agent", "tools", "read_logs.py"),
    os.path.join("agent", "tools", "query_traces.py"),
    os.path.join("agent", "tools", "read_deploys.py"),
    # the contract the whole thing is measured against
    os.path.join("contracts", "CONTRACT.md"),
)


def freeze_stamp(freeze_id=None, project_root=PROJECT_ROOT):
    """Identify the evaluation that produced a result: rubric, code and scoring rules.

    The fingerprint is computed from the files themselves, so it cannot be kept accurate
    by remembering to pass a flag. ``freeze_id`` is a human label for the freeze, not a
    substitute for the hash.
    """
    digest = hashlib.sha256()
    files, missing = [], []
    for relative in FROZEN_FILES:
        path = os.path.join(project_root, relative)
        try:
            with open(path, "rb") as handle:
                blob = handle.read()
        except OSError:
            missing.append(relative)
            continue
        file_hash = hashlib.sha256(blob).hexdigest()
        digest.update(relative.encode("utf-8"))
        digest.update(file_hash.encode("utf-8"))
        files.append({"path": relative, "sha256": file_hash})
    return {
        "freeze_id": freeze_id,
        "fingerprint": digest.hexdigest(),
        "rubric_version": RUBRIC_VERSION,
        "harness_version": HARNESS_VERSION,
        "files": files,
        "files_missing": missing,
        "note": (
            "fingerprint is sha256 over the rubric, the harness and the baseline. If it "
            "differs between two result files, they were not produced by the same "
            "evaluation and their numbers are not comparable."
        ),
    }


# --------------------------------------------------------------------------- io


def read_json(path):
    """Return ``(obj, error)``. A missing or broken file is an error string, never a raise."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle), None
    except FileNotFoundError:
        return None, "not found: %s" % path
    except IsADirectoryError:
        return None, "is a directory, expected a file: %s" % path
    except ValueError as exc:  # json.JSONDecodeError on 3.9+, ValueError subclass
        return None, "not valid JSON (%s): %s" % (exc, path)
    except OSError as exc:
        return None, "could not read (%s): %s" % (exc, path)


def write_json(path, obj):
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, indent=2, sort_keys=False)
        handle.write("\n")


# ------------------------------------------------------- context budget: both arms

#: The safety factor handed to ``agent.model.prompt_char_budget``. ``None`` means
#: "whatever that function's own default is" — which is what the agent arm uses
#: (agent/loop.py calls it with no safety argument). eval/ does not keep a competing
#: default, because a second number here is exactly how the two arms would end up with
#: different budgets while every file still said they were matched.
#:
#: NOTE ON THE NAME: in agent/model.py ``safety`` is the FRACTION OF THE BUDGET KEPT
#: (default 0.80), not a margin removed. 0.05 there would mean a budget of five
#: percent, not a five percent haircut.
CONTEXT_SAFETY_DEFAULT = None

#: The functions in agent/model.py that OWN the context arithmetic. Neither this module
#: nor eval/baseline.py re-derives any of it; see ``context_budget``.
MODEL_BUDGET_FUNCTIONS = ("input_token_ceiling", "prompt_char_budget")


class ContextBudgetUnavailable(RuntimeError):
    """agent/model.py does not expose the shared context arithmetic.

    Raised, not worked around. A budget computed locally would be a *second*
    implementation of the ceiling arithmetic, and the moment the two disagreed the two
    evaluation arms would no longer be comparable while still looking it.
    """


def load_model_module(project_root=PROJECT_ROOT):
    """Return ``(module, error)``. Never raises; agent/ is another workstream's file."""
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    try:
        from agent import model  # noqa: WPS433  (deliberately lazy)
    except ImportError as exc:
        return None, (
            "could not import agent.model (%s). The context ceiling and the character "
            "budget are owned by that module and are not re-derived here." % exc
        )
    return model, None


def context_budget(config, safety=CONTEXT_SAFETY_DEFAULT, project_root=PROJECT_ROOT,
                   model_module=None):
    """The single place either arm learns its input-token ceiling and char budget.

    Both the agent arm and the single-prompt baseline call THIS, which calls
    ``agent.model.input_token_ceiling(config)`` and
    ``agent.model.prompt_char_budget(config, safety=...)``. Because the arithmetic has
    exactly one implementation, changing the ceiling in agent/model.py moves both arms
    together — which is the property tests/test_harness.py asserts rather than assumes.

    Raises ``ContextBudgetUnavailable`` if those functions are not there. That is
    deliberate: a silent fallback would produce a plausible number nobody could trace.
    """
    module = model_module
    if module is None:
        module, error = load_model_module(project_root)
        if module is None:
            raise ContextBudgetUnavailable(error)
    missing = [
        name for name in MODEL_BUDGET_FUNCTIONS
        if not callable(getattr(module, name, None))
    ]
    if missing:
        raise ContextBudgetUnavailable(
            "agent/model.py defines no %s. Both evaluation arms take their context "
            "ceiling and character budget from those functions, and eval/ deliberately "
            "does NOT keep its own copy of the arithmetic. Nothing was computed and no "
            "budget was guessed."
            % " or ".join("model.%s()" % name for name in missing)
        )
    ceiling = module.input_token_ceiling(config)
    # safety=None means "the function's own default", which is what agent/loop.py
    # uses. Passing None through explicitly would override that default with None.
    if safety is None:
        budget = module.prompt_char_budget(config)
        effective_safety = getattr(module, "DEFAULT_PROMPT_SAFETY", None)
    else:
        budget = module.prompt_char_budget(config, safety=safety)
        effective_safety = safety
    num_ctx = config.get("num_ctx") if isinstance(config, dict) else None
    return {
        "source": ("agent.model.input_token_ceiling() and "
                   "agent.model.prompt_char_budget(); eval/ holds no second copy"),
        "num_ctx": num_ctx,
        "input_token_ceiling": ceiling,
        # What prompt_eval_count reads when a prompt HAS been cut. Carried
        # here because it is NOT the ceiling and the two are easy to
        # confuse: a collapsed prompt reports this number, which is well
        # BELOW the ceiling, so anything checking "did the count reach the
        # limit" calls the worst case clean (agent/model.py was_truncated).
        "collapse_token_count": (
            module.collapse_token_count(config)
            if callable(getattr(module, "collapse_token_count", None)) else None
        ),
        "prompt_char_budget": budget,
        "safety_requested": safety,
        "safety_effective": effective_safety,
        "chars_per_token_assumed": getattr(module, "BUDGET_CHARS_PER_TOKEN", None),
        "chars_per_token_measured": getattr(module, "MEASURED_CHARS_PER_TOKEN", None),
    }


def context_budget_for_num_ctx(num_ctx, safety=CONTEXT_SAFETY_DEFAULT,
                               project_root=PROJECT_ROOT, model_module=None):
    """``context_budget`` for a bare ``num_ctx``, resolved through the adapter's config.

    The config is built by ``agent.model.ollama_config`` so that the number the budget
    is derived from is the number that will actually be sent to the provider, not a
    second opinion about it.
    """
    module = model_module
    if module is None:
        module, error = load_model_module(project_root)
        if module is None:
            raise ContextBudgetUnavailable(error)
    builder = getattr(module, "ollama_config", None)
    config = builder(num_ctx=num_ctx) if callable(builder) else {"num_ctx": num_ctx}
    return context_budget(config, safety=safety, project_root=project_root,
                          model_module=module)


# ----------------------------------------------------------- context telemetry

#: Written by the loop beside manifest.json. Absent from any run recorded before the
#: telemetry landed, which is read as "not recorded", never as zero.
STEPS_FILE = "steps.json"
RUN_CONFIG_FILE = "run-config.json"

#: Per-step telemetry durations that are summed across a run.
TELEMETRY_DURATIONS = (
    "latency_s",
    "load_duration_s",
    "prompt_eval_duration_s",
    "eval_duration_s",
    "total_duration_s",
)

#: Keys of run-config.json (the run-level configuration both arms record).
RUN_CONFIG_KEYS = (
    "adapter", "model_requested", "model_reported", "num_ctx",
    "input_token_ceiling", "prompt_char_budget", "chars_per_token_assumed",
    "temperature", "seed", "num_predict", "step_budget", "time_budget_s",
    "per_call_timeout_s", "min_evidence", "max_tool_errors",
)

#: The three truncation states. ``unknown`` is NOT ``none``: a run whose steps never
#: recorded whether they were truncated has not been shown to be clean, and the
#: difference is the whole point of this module's most important rule.
TRUNCATION_NONE = "none"
TRUNCATION_TRUNCATED = "truncated"
TRUNCATION_UNKNOWN = "unknown"


def _finite_number(value):
    """The value if it is a real number, else None. ``True`` is not a token count."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value


def _sum_present(values):
    """Sum the values that were actually recorded, or None if none were.

    None, not 0.0. "No step reported a load duration" and "every step loaded
    instantly" are different facts and collapsing them would turn a run that measured
    nothing into a run that looks fast.
    """
    present = [value for value in values if value is not None]
    if not present:
        return None
    total = sum(present)
    return round(total, 6) if isinstance(total, float) else total


def _mean_present(values):
    present = [value for value in values if value is not None]
    if not present:
        return None
    return round(float(sum(present)) / len(present), 3)


def telemetry_of(step):
    """The telemetry object on one step entry, or None. Never raises."""
    if not isinstance(step, dict):
        return None
    telemetry = step.get("telemetry")
    return telemetry if isinstance(telemetry, dict) else None


def step_truncation(telemetry, fallback_ceiling=None):
    """``(state, basis)`` for one step.

    The recorded ``truncated`` flag is believed first. When it is absent the state is
    DERIVED from ``prompt_tokens >= input_token_ceiling`` if both numbers are there —
    a missing flag must not be able to launder a truncated step into a clean one.
    Otherwise: unknown.
    """
    flag = telemetry.get("truncated")
    if isinstance(flag, bool):
        return (TRUNCATION_TRUNCATED if flag else TRUNCATION_NONE), "recorded flag"
    tokens = _finite_number(telemetry.get("prompt_tokens"))
    ceiling = _finite_number(telemetry.get("input_token_ceiling"))
    if ceiling is None:
        ceiling = _finite_number(fallback_ceiling)
    if tokens is None or ceiling is None:
        return TRUNCATION_UNKNOWN, "not recorded"
    state = TRUNCATION_TRUNCATED if tokens >= ceiling else TRUNCATION_NONE
    return state, "derived from prompt_tokens >= input_token_ceiling"


def summarise_telemetry(steps, run_config=None, run_id=None):
    """Aggregate one run's per-step telemetry into a run-level summary.

    Tolerant at every level: ``steps`` may be None, a non-list, a list of steps with no
    telemetry at all (an older run), or a mix. A field that nothing recorded comes back
    None and is reported as "unknown"; it never comes back 0.

    THE RULE THIS FUNCTION EXISTS FOR: if any step was truncated, the run is flagged
    ``reportable_as_clean: False``. A truncated step means the provider silently stopped
    reading the prompt, so the run's numbers describe a prompt the model never saw.
    """
    problems = []
    raw_steps = steps if isinstance(steps, list) else []
    step_dicts = [step for step in raw_steps if isinstance(step, dict)]
    if isinstance(steps, list) and len(step_dicts) != len(raw_steps):
        problems.append("%s: %d entry in steps.json is not an object and was ignored"
                        % (run_id or "run", len(raw_steps) - len(step_dicts)))

    config = dict(run_config) if isinstance(run_config, dict) else None
    fallback_ceiling = (config or {}).get("input_token_ceiling")
    # agent/loop.py also writes a run-level verdict. It is believed when it says
    # TRUE and never when it says False: this function's own per-step scan is the
    # stricter of the two (a run where only some steps counted tokens is "unknown"
    # here and "False" there), and the stricter reading is the one that cannot
    # launder a run into looking clean.
    recorded_any_truncated = (config or {}).get("any_step_truncated")
    if not isinstance(recorded_any_truncated, bool):
        recorded_any_truncated = None

    entries = []
    for index, step in enumerate(step_dicts):
        telemetry = telemetry_of(step)
        if telemetry is None:
            continue
        number = step.get("step")
        entries.append((number if isinstance(number, int) else index + 1, telemetry))

    summary = {
        "run_id": run_id,
        "steps_recorded": len(step_dicts),
        "steps_with_telemetry": len(entries),
        "telemetry_present": bool(entries),
        "run_config_present": config is not None,
        "run_config": config,
        "any_step_truncated_recorded": recorded_any_truncated,
        "num_ctx": (config or {}).get("num_ctx"),
        "input_token_ceiling": fallback_ceiling,
        "prompt_char_budget": (config or {}).get("prompt_char_budget"),
        # Truncation. Three states, and ``unknown`` is not ``none``.
        "truncation_status": TRUNCATION_UNKNOWN,
        "any_step_truncated": None,
        "truncated_steps": [],
        "truncation_basis": [],
        "reportable_as_clean": False,
        "not_reportable_reason": None,
        # Tokens.
        "prompt_tokens_max": None,
        "prompt_tokens_mean": None,
        "prompt_tokens_total": None,
        "prompt_tokens_steps": 0,
        "completion_tokens_total": None,
        "completion_tokens_steps": 0,
        # Prompt size.
        "prompt_chars_max": None,
        "prompt_chars_total": None,
        "prompt_char_budget_exceeded_steps": [],
        # Latency and the provider's own durations.
        "latency_s_total": None,
        "latency_s_per_step": [],
        "load_duration_s_total": None,
        "prompt_eval_duration_s_total": None,
        "eval_duration_s_total": None,
        "total_duration_s_total": None,
        # Evidence accounting.
        "evidence_total_max": None,
        "evidence_included_full_total": None,
        "evidence_included_ref_total": None,
        "evidence_omitted_total": None,
        "evidence_omitted_ids": [],
        "evidence_duplicates_dropped": [],
        # Provenance and failures.
        "served_by": [],
        "model_errors": [],
        "problems": problems,
    }

    if not entries:
        summary["truncation_status"] = TRUNCATION_UNKNOWN
        summary["not_reportable_reason"] = (
            "no step in this run recorded context telemetry, so whether the prompt was "
            "truncated is UNKNOWN. Unknown is not clean: this run contributes nothing "
            "to the clean aggregate and none of its context fields are reported as 0."
        )
        return summary

    truncated_steps, states, bases = [], [], set()
    prompt_tokens, completion_tokens, prompt_chars = [], [], []
    durations = dict((name, []) for name in TELEMETRY_DURATIONS)
    evidence_total, included_full, included_ref, omitted = [], [], [], []
    omitted_ids, duplicates, served_by, model_errors = [], [], [], []
    budget_exceeded = []

    for number, telemetry in entries:
        state, basis = step_truncation(telemetry, fallback_ceiling)
        states.append(state)
        bases.add(basis)
        if state == TRUNCATION_TRUNCATED:
            truncated_steps.append(number)

        tokens = _finite_number(telemetry.get("prompt_tokens"))
        prompt_tokens.append(tokens)
        completion_tokens.append(_finite_number(telemetry.get("completion_tokens")))

        chars = _finite_number(telemetry.get("prompt_chars"))
        prompt_chars.append(chars)
        budget = _finite_number(telemetry.get("prompt_char_budget"))
        if budget is None:
            budget = _finite_number((config or {}).get("prompt_char_budget"))
        if chars is not None and budget is not None and chars > budget:
            budget_exceeded.append(number)

        for name in TELEMETRY_DURATIONS:
            durations[name].append(_finite_number(telemetry.get(name)))
        summary["latency_s_per_step"].append(
            {"step": number, "latency_s": _finite_number(telemetry.get("latency_s"))}
        )

        evidence_total.append(_finite_number(telemetry.get("evidence_total")))
        included_full.append(_finite_number(telemetry.get("evidence_included_full")))
        included_ref.append(_finite_number(telemetry.get("evidence_included_ref")))
        omitted.append(_finite_number(telemetry.get("evidence_omitted")))
        for key, sink in (("evidence_omitted_ids", omitted_ids),
                          ("evidence_duplicates_dropped", duplicates)):
            value = telemetry.get(key)
            if isinstance(value, list):
                sink.extend(str(item) for item in value)

        served = telemetry.get("served_by")
        if served is not None:
            served_by.append(str(served))
        error = telemetry.get("model_error")
        if error:
            model_errors.append("step %s: %s" % (number, error))

    if TRUNCATION_TRUNCATED in states or recorded_any_truncated is True:
        if TRUNCATION_TRUNCATED not in states and recorded_any_truncated is True:
            problems.append(
                "%s: run-config.json records any_step_truncated=true but no step's "
                "telemetry says which one. The run is treated as TRUNCATED anyway."
                % (run_id or "run"))
        summary["truncation_status"] = TRUNCATION_TRUNCATED
        summary["any_step_truncated"] = True
    elif all(state == TRUNCATION_NONE for state in states):
        summary["truncation_status"] = TRUNCATION_NONE
        summary["any_step_truncated"] = False
    else:
        summary["truncation_status"] = TRUNCATION_UNKNOWN
        summary["any_step_truncated"] = None

    summary["truncated_steps"] = truncated_steps
    summary["truncation_basis"] = sorted(bases)
    if summary["truncation_status"] == TRUNCATION_TRUNCATED and not truncated_steps:
        summary["truncation_basis"] = sorted(
            bases | {"run-config.json any_step_truncated"})
    summary["reportable_as_clean"] = summary["truncation_status"] == TRUNCATION_NONE
    if summary["truncation_status"] == TRUNCATION_TRUNCATED:
        summary["not_reportable_reason"] = (
            "step(s) %s were TRUNCATED: the prompt reached the provider's input-token "
            "ceiling and was silently cut, so the model did not read the evidence this "
            "run claims to have given it. The run's numbers describe a prompt that was "
            "never fully seen and are NOT a clean result. It is excluded from the clean "
            "aggregate and reported on its own."
            % (", ".join(str(number) for number in truncated_steps)
               or "(not identified; run-config.json recorded the truncation)")
        )
        problems.append(
            "%s: NOT REPORTABLE AS A CLEAN RESULT — %s"
            % (run_id or "run", summary["not_reportable_reason"])
        )
    elif summary["truncation_status"] == TRUNCATION_UNKNOWN:
        unknown = sum(1 for state in states if state == TRUNCATION_UNKNOWN)
        summary["not_reportable_reason"] = (
            "%d of %d step(s) did not record whether the prompt was truncated, so this "
            "run has not been SHOWN to be clean. Unknown is not clean; it is held out "
            "of the clean aggregate rather than averaged in."
            % (unknown, len(entries))
        )

    summary["prompt_tokens_steps"] = sum(1 for value in prompt_tokens if value is not None)
    summary["completion_tokens_steps"] = sum(
        1 for value in completion_tokens if value is not None)
    present_tokens = [value for value in prompt_tokens if value is not None]
    summary["prompt_tokens_max"] = max(present_tokens) if present_tokens else None
    summary["prompt_tokens_mean"] = _mean_present(prompt_tokens)
    summary["prompt_tokens_total"] = _sum_present(prompt_tokens)
    summary["completion_tokens_total"] = _sum_present(completion_tokens)

    present_chars = [value for value in prompt_chars if value is not None]
    summary["prompt_chars_max"] = max(present_chars) if present_chars else None
    summary["prompt_chars_total"] = _sum_present(prompt_chars)
    summary["prompt_char_budget_exceeded_steps"] = budget_exceeded

    summary["latency_s_total"] = _sum_present(durations["latency_s"])
    summary["load_duration_s_total"] = _sum_present(durations["load_duration_s"])
    summary["prompt_eval_duration_s_total"] = _sum_present(
        durations["prompt_eval_duration_s"])
    summary["eval_duration_s_total"] = _sum_present(durations["eval_duration_s"])
    summary["total_duration_s_total"] = _sum_present(durations["total_duration_s"])

    present_evidence = [value for value in evidence_total if value is not None]
    summary["evidence_total_max"] = max(present_evidence) if present_evidence else None
    summary["evidence_included_full_total"] = _sum_present(included_full)
    summary["evidence_included_ref_total"] = _sum_present(included_ref)
    summary["evidence_omitted_total"] = _sum_present(omitted)
    summary["evidence_omitted_ids"] = sorted(set(omitted_ids))
    summary["evidence_duplicates_dropped"] = sorted(set(duplicates))
    summary["served_by"] = sorted(set(served_by))
    summary["model_errors"] = model_errors
    return summary


def load_run_telemetry(run_dir, run_id=None):
    """Read ``steps.json`` and ``run-config.json`` from a run folder and summarise.

    Both files are optional. A run recorded before the telemetry existed simply has
    neither, and that is reported as "not recorded" — it is not an error and it is not
    zero. A file that EXISTS but will not parse is a problem, because something wrote
    it and we cannot read it.
    """
    problems = []
    steps_path = os.path.join(run_dir, STEPS_FILE)
    config_path = os.path.join(run_dir, RUN_CONFIG_FILE)

    steps = []
    if os.path.exists(steps_path):
        obj, error = read_json(steps_path)
        if error:
            problems.append(error)
        elif isinstance(obj, list):
            steps = obj
        elif isinstance(obj, dict) and isinstance(obj.get("steps"), list):
            steps = obj["steps"]
        else:
            problems.append(
                "%s: steps.json is neither a list of steps nor an object with a "
                "'steps' list; no context telemetry read from it" % steps_path)

    config = None
    if os.path.exists(config_path):
        obj, error = read_json(config_path)
        if error:
            problems.append(error)
        elif isinstance(obj, dict):
            config = obj
        else:
            problems.append("%s: run-config.json is not an object" % config_path)

    summary = summarise_telemetry(steps, run_config=config, run_id=run_id)
    problems.extend(summary["problems"])
    summary["problems"] = problems
    summary["sources"] = {
        "steps": steps_path if os.path.exists(steps_path) else None,
        "run_config": config_path if os.path.exists(config_path) else None,
    }
    return summary, problems


def _aggregate_over(summaries, label):
    """Pool a set of run summaries. Empty in means None out, never 0."""
    if not summaries:
        return {
            "label": label,
            "runs": 0,
            "run_ids": [],
            "prompt_tokens_max": None,
            "prompt_tokens_mean": None,
            "prompt_tokens_total": None,
            "completion_tokens_total": None,
            "prompt_chars_max": None,
            "latency_s_total": None,
            "latency_s_mean_per_run": None,
            "load_duration_s_total": None,
            "prompt_eval_duration_s_total": None,
            "eval_duration_s_total": None,
            "total_duration_s_total": None,
            "evidence_omitted_total": None,
            "evidence_omitted_ids": [],
            "steps_with_telemetry": 0,
            "note": "no run qualifies; every field is unknown, not zero",
        }
    maxes = [item["prompt_tokens_max"] for item in summaries
             if item["prompt_tokens_max"] is not None]
    token_total = _sum_present([item["prompt_tokens_total"] for item in summaries])
    token_steps = sum(item["prompt_tokens_steps"] for item in summaries)
    char_maxes = [item["prompt_chars_max"] for item in summaries
                  if item["prompt_chars_max"] is not None]
    latency_total = _sum_present([item["latency_s_total"] for item in summaries])
    omitted_ids = set()
    for item in summaries:
        omitted_ids.update(item["evidence_omitted_ids"])
    return {
        "label": label,
        "runs": len(summaries),
        "run_ids": [item["run_id"] for item in summaries],
        "prompt_tokens_max": max(maxes) if maxes else None,
        # Pooled over STEPS, not over run means: a 2-step run and a 9-step run do not
        # carry the same weight and pretending they do would flatter the short one.
        "prompt_tokens_mean": (
            None if not token_steps or token_total is None
            else round(float(token_total) / token_steps, 3)
        ),
        "prompt_tokens_total": token_total,
        "completion_tokens_total": _sum_present(
            [item["completion_tokens_total"] for item in summaries]),
        "prompt_chars_max": max(char_maxes) if char_maxes else None,
        "latency_s_total": latency_total,
        "latency_s_mean_per_run": (
            None if latency_total is None else round(latency_total / len(summaries), 3)),
        "load_duration_s_total": _sum_present(
            [item["load_duration_s_total"] for item in summaries]),
        "prompt_eval_duration_s_total": _sum_present(
            [item["prompt_eval_duration_s_total"] for item in summaries]),
        "eval_duration_s_total": _sum_present(
            [item["eval_duration_s_total"] for item in summaries]),
        "total_duration_s_total": _sum_present(
            [item["total_duration_s_total"] for item in summaries]),
        "evidence_omitted_total": _sum_present(
            [item["evidence_omitted_total"] for item in summaries]),
        "evidence_omitted_ids": sorted(omitted_ids),
        "steps_with_telemetry": sum(item["steps_with_telemetry"] for item in summaries),
        "note": "a field nothing recorded is null (unknown), never 0",
    }


def aggregate_arm_telemetry(summaries):
    """Arm-level context telemetry, with flagged runs held OUT of the clean aggregate.

    ``clean_aggregate`` contains ONLY runs whose every step was recorded as not
    truncated. A truncated run, and a run that never said, are both excluded from it
    and listed by name. ``including_flagged_aggregate`` exists so the flagged runs are
    still visible — it is explicitly not a result and is labelled as such.
    """
    summaries = [item for item in summaries if isinstance(item, dict)]
    with_telemetry = [item for item in summaries if item.get("telemetry_present")]
    clean = [item for item in with_telemetry
             if item.get("truncation_status") == TRUNCATION_NONE]
    truncated = [item for item in with_telemetry
                 if item.get("truncation_status") == TRUNCATION_TRUNCATED]
    unknown = [item for item in with_telemetry
               if item.get("truncation_status") == TRUNCATION_UNKNOWN]
    no_telemetry = [item for item in summaries if not item.get("telemetry_present")]

    flagged = [
        {
            "run_id": item.get("run_id"),
            "truncation_status": item.get("truncation_status"),
            "truncated_steps": item.get("truncated_steps", []),
            "reason": item.get("not_reportable_reason"),
        }
        for item in truncated + unknown
    ]

    problems = []
    for item in truncated:
        problems.append(
            "%s: TRUNCATED at step(s) %s — excluded from the clean aggregate and NOT "
            "reportable as a clean result"
            % (item.get("run_id"),
               ", ".join(str(number) for number in item.get("truncated_steps", []))))

    return {
        "runs_considered": len(summaries),
        "runs_with_telemetry": len(with_telemetry),
        "runs_without_telemetry": len(no_telemetry),
        "runs_without_telemetry_ids": [item.get("run_id") for item in no_telemetry],
        "runs_clean": len(clean),
        "runs_truncated": len(truncated),
        "runs_truncation_unknown": len(unknown),
        "truncated_run_ids": [item.get("run_id") for item in truncated],
        "truncation_unknown_run_ids": [item.get("run_id") for item in unknown],
        "flagged_runs": flagged,
        "arm_reportable_as_clean": not truncated and not unknown and bool(clean),
        "clean_aggregate": _aggregate_over(clean, "clean runs only"),
        "including_flagged_aggregate": _aggregate_over(
            with_telemetry, "ALL runs with telemetry, flagged ones INCLUDED — not a result"),
        "per_run": [
            {
                "run_id": item.get("run_id"),
                "truncation_status": item.get("truncation_status"),
                "reportable_as_clean": item.get("reportable_as_clean"),
                "steps_with_telemetry": item.get("steps_with_telemetry"),
                "prompt_tokens_max": item.get("prompt_tokens_max"),
                "prompt_tokens_mean": item.get("prompt_tokens_mean"),
                "input_token_ceiling": item.get("input_token_ceiling"),
                "prompt_char_budget": item.get("prompt_char_budget"),
                "prompt_chars_max": item.get("prompt_chars_max"),
                "latency_s_total": item.get("latency_s_total"),
                "evidence_omitted_total": item.get("evidence_omitted_total"),
                "model_errors": item.get("model_errors", []),
            }
            for item in summaries
        ],
        "how_to_read": (
            "clean_aggregate holds only runs in which NO step was truncated. A "
            "truncated run is never averaged into it. including_flagged_aggregate is "
            "diagnostic only and must not be quoted as a result. A null field means "
            "nothing recorded it; it does not mean zero."
        ),
        "problems": problems,
    }


# -------------------------------------------------------------------- catalogue


def normalise_catalogue(obj, source):
    """Accept a list of scenarios, ``{"scenarios": [...]}``, or a single scenario object."""
    problems = []
    if isinstance(obj, list):
        scenarios = obj
    elif isinstance(obj, dict):
        for key in ("scenarios", "catalogue", "faults"):
            if isinstance(obj.get(key), list):
                scenarios = obj[key]
                break
        else:
            if "scenario_id" in obj:
                scenarios = [obj]
            else:
                return [], ["%s: JSON object carries no scenario list" % source]
    else:
        return [], ["%s: JSON is neither a list nor an object" % source]

    clean = []
    for index, raw in enumerate(scenarios):
        if not isinstance(raw, dict):
            problems.append("%s: entry %d is not an object; skipped" % (source, index))
            continue
        scenario_id = raw.get("scenario_id")
        if not scenario_id:
            problems.append("%s: entry %d has no scenario_id; skipped" % (source, index))
            continue
        answerable = raw.get("answerable")
        if answerable not in (True, False):
            problems.append(
                "%s: scenario %s has no boolean 'answerable'; abstentions on it cannot be "
                "judged and are reported as abstained_unscored" % (source, scenario_id)
            )
            answerable = None
        clean.append(
            {
                "scenario_id": scenario_id,
                "title": raw.get("title"),
                "family": raw.get("family"),
                "true_cause": raw.get("true_cause"),
                "answerable": answerable,
                "split": raw.get("split"),
                "deliberate_failure": bool(raw.get("deliberate_failure", False)),
            }
        )
    seen = {}
    for scenario in clean:
        seen.setdefault(scenario["scenario_id"], 0)
        seen[scenario["scenario_id"]] += 1
    for scenario_id, count in sorted(seen.items()):
        if count > 1:
            problems.append("%s: scenario_id %s appears %d times" % (source, scenario_id, count))
    clean.sort(key=lambda item: item["scenario_id"])
    return clean, problems


def load_catalogue(path, split):
    obj, error = read_json(path)
    if error:
        return [], [error]
    scenarios, problems = normalise_catalogue(obj, path)
    if split in (None, "all"):
        return scenarios, problems
    kept = []
    for scenario in scenarios:
        if scenario["split"] == split:
            kept.append(scenario)
        elif scenario["split"] is None:
            problems.append(
                "scenario %s has no 'split'; excluded from split=%s"
                % (scenario["scenario_id"], split)
            )
    return kept, problems


# --------------------------------------------------------------------- the runs


def _first_list(obj, keys):
    for key in keys:
        value = obj.get(key)
        if isinstance(value, list):
            return value
    return None


def run_checker(claims, evidence, run_dir):
    """Ask ``agent/checker.py`` for ``citation_status`` when the run folder has none.

    CONTRACT §2.2 says the checker sets ``citation_status`` in code, and §5 says citation
    validity is the checker's verdict. The checker is called in memory by the gate and its
    verdict is not persisted into ``claims.json``, so when the statuses on disk are empty
    the harness calls the same pure function (§3.3) rather than reporting nothing. It
    never sets ``support_label``, and it records where each status came from.

    Returns ``(claims, source, problems)``.
    """
    try:
        if PROJECT_ROOT not in sys.path:
            sys.path.insert(0, PROJECT_ROOT)
        from agent import checker  # noqa: WPS433
    except ImportError as exc:
        return claims, "unchecked", [
            "%s: no citation_status on disk and agent.checker is not importable (%s); "
            "citation validity is UNCHECKED for this run" % (run_dir, exc)
        ]
    verify = getattr(checker, "verify", None)
    if not callable(verify):
        return claims, "unchecked", ["%s: agent.checker has no callable verify()" % run_dir]
    try:
        try:
            checked = verify(claims, evidence, root=run_dir)
        except TypeError:
            checked = verify(claims, evidence)  # the signature in CONTRACT §3.3
    except Exception as exc:  # the checker is another workstream's code
        return claims, "unchecked", [
            "%s: agent.checker.verify() raised %s: %s; citation validity is UNCHECKED "
            "for this run" % (run_dir, type(exc).__name__, exc)
        ]
    if not isinstance(checked, list):
        return claims, "unchecked", ["%s: agent.checker.verify() did not return a list" % run_dir]
    for claim in checked:
        if isinstance(claim, dict) and claim.get("support_label") is not None:
            return claims, "unchecked", [
                "%s: agent.checker.verify() set a support_label, which CONTRACT §2.2 "
                "forbids; its output is discarded" % run_dir
            ]
    return [claim for claim in checked if isinstance(claim, dict)], "agent.checker.verify()", []


def load_agent_run(run_dir, use_checker=True):
    """Build the harness's internal run record from one ``evidence/runs/<run_id>/`` folder.

    CONTRACT §2.5 fixes ``manifest.json``. It does not fix where the claims and the
    diagnosis sit inside a run folder, so this reads the places they can reasonably be
    (``claims.json``, ``proposal.json``, ``draft.json``, the manifest) and says so when it
    finds none. See eval/README.md, "Interpretations".
    """
    problems = []
    run_id = os.path.basename(os.path.normpath(run_dir))
    manifest, error = read_json(os.path.join(run_dir, "manifest.json"))
    if error:
        return None, [error]
    if not isinstance(manifest, dict):
        return None, ["%s: manifest.json is not an object" % run_dir]

    run_id = manifest.get("run_id") or run_id
    scenario_id = manifest.get("scenario_id")
    if not scenario_id:
        problems.append("%s: manifest has no scenario_id" % run_id)

    proposal, proposal_error = read_json(os.path.join(run_dir, "proposal.json"))
    if proposal_error and not os.path.exists(os.path.join(run_dir, "proposal.json")):
        proposal = None
    elif proposal_error:
        problems.append(proposal_error)
        proposal = None

    claims = None
    claims_obj, claims_error = read_json(os.path.join(run_dir, "claims.json"))
    if claims_error is None:
        claims = claims_obj if isinstance(claims_obj, list) else _first_list(
            claims_obj if isinstance(claims_obj, dict) else {}, ("claims",)
        )
    if claims is None and isinstance(proposal, dict):
        candidate = proposal.get("claims")
        if isinstance(candidate, list) and candidate and isinstance(candidate[0], dict):
            claims = candidate  # claims inlined rather than referenced by id
    if claims is None and isinstance(manifest.get("claims"), list):
        claims = manifest["claims"]
    if claims is None:
        claims = []
        problems.append(
            "%s: no claim records found (looked in claims.json, proposal.json, manifest.json); "
            "citation validity and claim support are reported over 0 claims" % run_id
        )

    evidence = []
    evidence_obj, evidence_error = read_json(os.path.join(run_dir, "evidence.json"))
    if evidence_error is None:
        if isinstance(evidence_obj, list):
            evidence = evidence_obj
        elif isinstance(evidence_obj, dict):
            evidence = _first_list(evidence_obj, ("evidence", "records")) or []

    claims = [claim for claim in claims if isinstance(claim, dict)]

    # Where citation_status came from, so the report can say whose verdict it is.
    #
    # CONTRACT §2.2 / C-005: only the checker may set citation_status. `null` means NOT
    # YET CHECKED — it is not a verdict and must never be read as one. So any claim
    # carrying null is a gap, and the harness fills it by running the checker itself.
    # A status that IS present is kept: it records what the checker concluded when the
    # gate ran, which is the moment an approval refers to.
    gaps = [claim for claim in claims if claim.get("citation_status") is None]
    status_source = "claims on disk"
    if not claims:
        status_source = "no claims"
    elif gaps:
        if use_checker:
            checked, checker_source, checker_problems = run_checker(claims, evidence, run_dir)
            problems.extend(checker_problems)
            if checker_source == "unchecked":
                status_source = "unchecked"
            else:
                by_id = {
                    claim.get("claim_id"): claim
                    for claim in checked
                    if claim.get("claim_id") is not None
                }
                filled = 0
                for index, claim in enumerate(claims):
                    if claim.get("citation_status") is not None:
                        continue  # a real verdict from the moment the gate ran
                    replacement = by_id.get(claim.get("claim_id"))
                    if replacement is None:
                        continue
                    claims[index] = replacement
                    # Only a real verdict counts as filled. A checker that hands back a
                    # null has not checked anything, and saying otherwise would turn
                    # "nobody knows" into "we ran the checker".
                    if replacement.get("citation_status") in CITATION_STATUSES:
                        filled += 1
                on_disk = len(claims) - len(gaps)
                if filled and on_disk:
                    status_source = "claims on disk + agent.checker.verify()"
                elif filled:
                    status_source = "agent.checker.verify()"
                else:
                    status_source = "unchecked"
                if filled < len(gaps):
                    problems.append(
                        "%s: %d claim(s) had no citation_status and the checker returned no "
                        "verdict for them; they are reported unchecked, never verified"
                        % (run_id, len(gaps) - filled)
                    )
        else:
            status_source = "unchecked"
            problems.append(
                "%s: %d claim(s) carry no citation_status and --no-checker was given; "
                "they are reported unchecked, never verified" % (run_id, len(gaps))
            )

    diagnosis = None
    if isinstance(proposal, dict):
        diagnosis = proposal.get("diagnosis")
    if diagnosis is None:
        draft, draft_error = read_json(os.path.join(run_dir, "draft.json"))
        if draft_error is None and isinstance(draft, dict):
            diagnosis = draft.get("diagnosis")
    if diagnosis is None:
        diagnosis = manifest.get("diagnosis")

    tool_calls = manifest.get("tool_calls")
    tool_calls = tool_calls if isinstance(tool_calls, list) else []
    refused = [call for call in tool_calls if isinstance(call, dict) and call.get("allowed") is False]

    # Context telemetry from steps.json + run-config.json. Both are optional: a run
    # recorded before the telemetry existed reports "unknown", not zero, and does not
    # stop the harness.
    telemetry, telemetry_problems = load_run_telemetry(run_dir, run_id=run_id)
    problems.extend(telemetry_problems)

    record = {
        "arm": "agent",
        "run_id": run_id,
        "scenario_id": scenario_id,
        "source": run_dir,
        "diagnosis": diagnosis,
        "parse_failure": manifest.get("parse_failure"),
        "claims": claims,
        "evidence": [item for item in evidence if isinstance(item, dict)],
        "citations_checked": status_source != "unchecked",
        "citation_status_source": status_source,
        "steps_used": manifest.get("steps_used"),
        "step_budget": manifest.get("step_budget"),
        "stop_reason": manifest.get("stop_reason"),
        "exit_code": manifest.get("exit_code"),
        "model_adapter": manifest.get("model_adapter"),
        "runtime_model_calls": manifest.get("runtime_model_calls"),
        "tool_calls_total": len(tool_calls),
        "tool_calls_refused": len(refused),
        "refused_tool_names": sorted(
            {str(call.get("tool")) for call in refused if call.get("tool") is not None}
        ),
        "telemetry": telemetry,
        "problems": problems,
    }
    return record, problems


def load_agent_runs(runs_dir, use_checker=True):
    runs, problems = [], []
    if not os.path.isdir(runs_dir):
        return runs, ["agent runs directory not found: %s (agent arm reported as no_run)" % runs_dir]
    for name in sorted(os.listdir(runs_dir)):
        path = os.path.join(runs_dir, name)
        if not os.path.isdir(path):
            continue
        if not os.path.exists(os.path.join(path, "manifest.json")):
            problems.append("%s: no manifest.json; not a run folder, skipped" % path)
            continue
        record, run_problems = load_agent_run(path, use_checker=use_checker)
        if record is None:
            problems.extend(run_problems)
            continue
        runs.append(record)
    return runs, problems


def load_baseline_runs(baseline_dir):
    """Read baseline records written by eval/baseline.py."""
    runs, problems = [], []
    if not baseline_dir:
        return runs, problems
    if not os.path.isdir(baseline_dir):
        return runs, ["baseline directory not found: %s (baseline arm not reported)" % baseline_dir]
    for name in sorted(os.listdir(baseline_dir)):
        if not name.endswith(".json") or name.startswith("_"):
            continue
        path = os.path.join(baseline_dir, name)
        obj, error = read_json(path)
        if error:
            problems.append(error)
            continue
        if not isinstance(obj, dict):
            problems.append("%s: baseline record is not an object" % path)
            continue
        claims = obj.get("claims")
        # The baseline records the SAME telemetry object, once per model call, on each
        # entry of model_calls. Reshaped into step entries so both arms go through one
        # summariser and neither can be aggregated by a different rule than the other.
        calls = obj.get("model_calls")
        calls = calls if isinstance(calls, list) else []
        pseudo_steps = [
            {"step": index + 1, "telemetry": call.get("telemetry")}
            for index, call in enumerate(calls)
            if isinstance(call, dict)
        ]
        run_config = obj.get("run_config")
        telemetry = summarise_telemetry(
            pseudo_steps,
            run_config=run_config if isinstance(run_config, dict) else None,
            run_id=obj.get("run_id") or os.path.splitext(name)[0],
        )
        telemetry["sources"] = {"steps": path, "run_config": path}
        problems.extend(telemetry["problems"])
        runs.append(
            {
                "arm": "baseline",
                "run_id": obj.get("run_id") or os.path.splitext(name)[0],
                "scenario_id": obj.get("scenario_id"),
                "source": path,
                "diagnosis": obj.get("diagnosis"),
                "parse_failure": obj.get("parse_failure"),
                "claims": [claim for claim in claims if isinstance(claim, dict)]
                if isinstance(claims, list)
                else [],
                "evidence": [],
                # The baseline has no checker by construction (CONTRACT §5), so its
                # citations are UNCHECKED. They are never reported as valid.
                "citations_checked": bool(obj.get("citations_checked", False)),
                "citation_status_source": "unchecked (the baseline runs without the checker)",
                "steps_used": obj.get("steps_used"),
                "step_budget": obj.get("step_budget"),
                "stop_reason": obj.get("stop_reason"),
                "exit_code": obj.get("exit_code"),
                "model_adapter": obj.get("model_adapter"),
                "runtime_model_calls": obj.get("runtime_model_calls"),
                "tool_calls_total": 0,
                "tool_calls_refused": 0,
                "refused_tool_names": [],
                "telemetry": telemetry,
                "problems": [],
            }
        )
    return runs, problems


def verify_adapters(runs, required):
    """Strict mode for the reporting side: every run must have been served by ``required``.

    ``model_adapter`` in a RunManifest and in a baseline record is the adapter that ACTUALLY
    ran, not the one that was asked for (CONTRACT §3.1). A live evaluation that quietly
    replayed is fabricated data, so this refuses to report it rather than footnoting it.
    """
    violations = []
    for run in runs:
        served = run.get("model_adapter")
        if served != required:
            violations.append(
                "%s run %s (scenario %s) was served by %r, not %r"
                % (run.get("arm"), run.get("run_id"), run.get("scenario_id"), served, required)
            )
        elif not run.get("runtime_model_calls"):
            violations.append(
                "%s run %s (scenario %s) reports %r live model calls, so no model answered"
                % (run.get("arm"), run.get("run_id"), run.get("scenario_id"),
                   run.get("runtime_model_calls"))
            )
    return violations


#: The run manifest's own version, so a report can say which policy produced it.
RUN_MANIFEST_VERSION = "RM-1"


def load_run_manifest(path):
    """Read the evaluation run manifest. Returns (manifest, problems).

    See eval/RUN-POLICY.md. The short version: which run counts for which
    scenario is DECLARED, never inferred, and a run on disk that nobody
    declared is an error rather than something quietly skipped.
    """
    if not path:
        return None, []
    obj, error = read_json(path)
    if error:
        return None, ["run manifest %s: %s" % (path, error)]
    if not isinstance(obj, dict):
        return None, ["run manifest %s is not a JSON object" % path]
    problems = []
    version = obj.get("manifest_version")
    if version != RUN_MANIFEST_VERSION:
        problems.append(
            "run manifest %s declares version %r; this harness implements %s"
            % (path, version, RUN_MANIFEST_VERSION)
        )
    return obj, problems


def select_runs(runs, manifest, arm, experiment):
    """Choose the run for each scenario. DECLARED, not inferred.

    WHY THIS REPLACED SORTING BY run_id.

    The previous rule was "more than one run per scenario: take the last
    run_id". On the state of this repository on 2026-12-17 that rule chose
    `dev-stale-cache-01-live-02` for `stale-cache-01` -- the preserved
    FAILED run, 116 records, a silently truncated prompt and no proposal --
    because it happens to sort after `demo-integration`. The run that
    actually reached a gate-ready proposal was filed under a mistyped
    scenario_id and was never matched to the catalogue at all. The harness
    would have scored the worst run in the repository and never seen the
    best one, and the only sign of it was one line in PROBLEMS.

    Alphabetical order is not a reason to prefer one experimental result
    over another. Nothing about a run_id's spelling says which run is the
    one being reported. So the manifest names it, a human writes the
    manifest, and the harness refuses to guess.

    Returns (index, problems, unaccounted). `unaccounted` lists runs present
    on disk that the manifest neither selects nor excludes: they are not
    silently dropped, because a result nobody noticed was left out is the
    same failure as a result nobody noticed was included.
    """
    by_run_id = {str(run["run_id"]): run for run in runs}
    index, problems, unaccounted = {}, [], []
    selected, excluded = set(), set()
    # Every run the manifest names ANYWHERE, regardless of arm or experiment.
    # `selected` is deliberately scoped to this report; `declared` is not.
    # Without the distinction, scoring experiment B reported all eleven
    # experiment-A runs as "neither selected nor excluded" -- which was false,
    # and worse, it was the exact wording used for a genuinely undeclared run.
    # A warning that fires on correct states stops being read.
    declared = {
        str(entry.get("run_id"))
        for entry in manifest.get("entries") or []
        if entry.get("run_id")
    }

    for entry in manifest.get("excluded") or []:
        excluded.add(str(entry.get("run_id")))
        if not entry.get("reason"):
            problems.append(
                "run manifest excludes %s with no reason given; an exclusion "
                "nobody justified is indistinguishable from one nobody noticed"
                % entry.get("run_id")
            )

    for entry in manifest.get("entries") or []:
        if entry.get("arm") != arm or entry.get("experiment") != experiment:
            continue
        scenario_id = entry.get("scenario_id")
        run_id = str(entry.get("run_id"))
        selected.add(run_id)
        run = by_run_id.get(run_id)
        if run is None:
            problems.append(
                "run manifest names %s for scenario %s (%s arm, experiment %s) "
                "and no such run is on disk. The scenario is reported as having "
                "NO run rather than being filled from something else."
                % (run_id, scenario_id, arm, experiment)
            )
            continue
        if scenario_id in index:
            problems.append(
                "run manifest names two runs for scenario %s in the %s arm, "
                "experiment %s: %s and %s"
                % (scenario_id, arm, experiment, index[scenario_id]["run_id"], run_id)
            )
            continue
        # The manifest is the authority on which scenario a run belongs to.
        # Where it disagrees with the run's own manifest.json that is recorded
        # here, not silently reconciled and not written back into the run
        # folder -- a preserved run's own record is evidence and is not edited.
        if run.get("scenario_id") != scenario_id:
            problems.append(
                "run %s records scenario_id %r but the run manifest assigns it "
                "to %r. The run manifest wins for scoring and the run folder is "
                "left untouched; check eval/RUN-POLICY.md for why this one is "
                "declared rather than corrected in place."
                % (run_id, run.get("scenario_id"), scenario_id)
            )
        index[scenario_id] = run

    for run in runs:
        run_id = str(run["run_id"])
        if run_id not in declared and run_id not in excluded:
            unaccounted.append(run_id)
    if unaccounted:
        problems.append(
            "%d run(s) on disk are neither selected nor excluded by the run "
            "manifest: %s. Every run must be accounted for, so that a result "
            "left out was left out on purpose."
            % (len(unaccounted), ", ".join(sorted(unaccounted)))
        )
    return index, problems, unaccounted


def index_runs_by_scenario(runs):
    """Map scenario_id -> run, with NO manifest. Ambiguity is not resolved.

    Kept for runs made outside an evaluation. When a scenario has more than
    one run this no longer picks one by spelling: it reports the ambiguity
    and marks whatever it returns `ambiguous`, so the report can refuse to
    treat it as a clean result. Use a run manifest to report anything.
    """
    index, problems = {}, []
    buckets = {}
    for run in runs:
        scenario_id = run.get("scenario_id")
        if not scenario_id:
            problems.append("%s run %s has no scenario_id; cannot be matched" % (run["arm"], run["run_id"]))
            continue
        buckets.setdefault(scenario_id, []).append(run)
    for scenario_id, bucket in sorted(buckets.items()):
        bucket.sort(key=lambda run: str(run["run_id"]))
        if len(bucket) > 1:
            problems.append(
                "scenario %s has %d %s runs (%s) and NO run manifest says which "
                "one counts. Sorting by run_id is not a reason to prefer a "
                "result: %s is returned and marked ambiguous, and it is excluded "
                "from any clean aggregate. Supply --run-manifest."
                % (
                    scenario_id,
                    len(bucket),
                    bucket[0]["arm"],
                    ", ".join(str(run["run_id"]) for run in bucket),
                    bucket[-1]["run_id"],
                )
            )
            bucket[-1]["ambiguous"] = True
        index[scenario_id] = bucket[-1]
    return index, problems


# ------------------------------------------------------------------- the labels


def load_labels(labels_dir):
    """Read human label files. Templates and ``_``-prefixed files are ignored."""
    labels, problems = {}, []
    if not labels_dir or not os.path.isdir(labels_dir):
        return labels, [
            "label directory not found: %s (claim support is reported as unscored)" % labels_dir
        ]
    for name in sorted(os.listdir(labels_dir)):
        if not name.endswith(".json"):
            continue
        if name.startswith("_") or "TEMPLATE" in name:
            continue
        path = os.path.join(labels_dir, name)
        obj, error = read_json(path)
        if error:
            problems.append(error)
            continue
        if not isinstance(obj, dict):
            problems.append("%s: label file is not an object; ignored" % path)
            continue
        run_id = obj.get("run_id") or os.path.splitext(name)[0]
        if obj.get("rubric_version") not in (None, RUBRIC_VERSION):
            problems.append(
                "%s: scored under rubric %r but the current rubric is %r; those labels are "
                "reported but should be re-scored" % (path, obj.get("rubric_version"), RUBRIC_VERSION)
            )
        claim_labels = {}
        entries = obj.get("claims")
        if isinstance(entries, list):
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                claim_id = entry.get("claim_id")
                if not claim_id:
                    continue
                label = entry.get("support_label")
                if label is not None and label not in SUPPORT_LABELS:
                    problems.append(
                        "%s: claim %s has support_label %r which is not one of %s; treated as "
                        "unscored" % (path, claim_id, label, ", ".join(SUPPORT_LABELS))
                    )
                    label = None
                claim_labels[claim_id] = label
        verdict = obj.get("diagnosis_verdict")
        if verdict is not None and verdict not in DIAGNOSIS_VERDICTS:
            problems.append(
                "%s: diagnosis_verdict %r is not one of %s; treated as unscored"
                % (path, verdict, ", ".join(DIAGNOSIS_VERDICTS))
            )
            verdict = None
        override = obj.get("abstained_override")
        if override not in (None, True, False):
            problems.append("%s: abstained_override %r is not a boolean; ignored" % (path, override))
            override = None
        labels[run_id] = {
            "path": path,
            "run_id": run_id,
            "scored_by": obj.get("scored_by"),
            "scored_at": obj.get("scored_at"),
            "rubric_version": obj.get("rubric_version"),
            "claim_labels": claim_labels,
            "diagnosis_verdict": verdict,
            "abstained_override": override,
            "diagnosis_note": obj.get("diagnosis_note"),
        }
    return labels, problems


# -------------------------------------------------------------------- the three


def score_citations(run):
    """NUMBER 1. Code. Reads only the checker's citation_status (CONTRACT §2.2)."""
    counts = {"verified": 0, "missing": 0, "mismatched": 0, "uncited": 0,
              "unreadable": 0, "unchecked": 0}
    problems = []
    for claim in run["claims"]:
        claim_id = claim.get("claim_id", "<no id>")
        cites = claim.get("cites")
        status = claim.get("citation_status")
        if not isinstance(cites, list) or not cites:
            counts["uncited"] += 1
            if status == "verified":
                problems.append(
                    "%s claim %s cites nothing yet carries citation_status 'verified'; counted as "
                    "uncited" % (run["run_id"], claim_id)
                )
            continue
        if status in CITATION_STATUSES:
            counts[status] += 1
        elif status is None:
            # No verdict exists. CONTRACT §2.2 / C-005: absence is never a pass.
            counts["unchecked"] += 1
        else:
            counts["unreadable"] += 1
            problems.append(
                "%s claim %s has citation_status %r, not one of %s; counted as unreadable"
                % (run["run_id"], claim_id, status, ", ".join(CITATION_STATUSES))
            )
    total = sum(counts.values())
    result = {
        "checked": bool(run["citations_checked"]),
        "status_source": run.get("citation_status_source", "unchecked"),
        "claims_total": total,
        "verified": counts["verified"],
        "missing": counts["missing"],
        "mismatched": counts["mismatched"],
        "uncited": counts["uncited"],
        "unreadable_status": counts["unreadable"],
        "unchecked_claims": counts["unchecked"],
        # Denominator is every claim: a claim that cites nothing cannot have valid
        # citations, so dropping it would reward citing nothing.
        "verified_over_all_claims": None if total == 0 else [counts["verified"], total],
    }
    if not run["citations_checked"]:
        result["note"] = (
            "this arm ran without the checker, so citation_status was never set; "
            "citation validity is UNCHECKED, not valid"
        )
        for key in ("verified", "missing", "mismatched", "uncited", "unreadable_status",
                    "unchecked_claims"):
            result[key] = 0
        result["claims_total"] = total
        result["verified_over_all_claims"] = None
    return result, problems


def score_support(run, label):
    """NUMBER 2. Read from the human label file. NEVER computed here."""
    counts = dict((name, 0) for name in SUPPORT_LABELS)
    counts["unscored"] = 0
    claim_labels = label["claim_labels"] if label else {}
    per_claim = []
    for claim in run["claims"]:
        claim_id = claim.get("claim_id", "<no id>")
        value = claim_labels.get(claim_id)
        if value in SUPPORT_LABELS:
            counts[value] += 1
        else:
            value = None
            counts["unscored"] += 1
        per_claim.append({"claim_id": claim_id, "support_label": value})
    total = len(run["claims"])
    scored = total - counts["unscored"]
    return {
        "source": "human label file" if label else "no label file",
        "label_file": label["path"] if label else None,
        "scored_by": label["scored_by"] if label else None,
        "rubric_version": label["rubric_version"] if label else None,
        "claims_total": total,
        "supported": counts["supported"],
        "partial": counts["partial"],
        "unsupported": counts["unsupported"],
        "unscorable": counts["unscorable"],
        "unscored": counts["unscored"],
        "scored_over_total": [scored, total],
        "status": "unscored" if (total and scored == 0) else ("partial" if counts["unscored"] else "scored"),
        "per_claim": per_claim,
    }


def normalise_text(text):
    cleaned = []
    for char in str(text).lower():
        cleaned.append(char if (char.isalnum() or char == "'") else " ")
    return " ".join("".join(cleaned).split())


def detect_abstention(diagnosis, stop_reason=None):
    """Same rule for both arms. Returns ``(abstained, reason)``."""
    if stop_reason in ABSTAINING_STOP_REASONS:
        return True, "stop_reason=%s" % stop_reason
    if diagnosis is None or not str(diagnosis).strip():
        return False, "no diagnosis text"
    haystack = normalise_text(diagnosis)
    for marker in ABSTENTION_MARKERS:
        if normalise_text(marker) in haystack:
            return True, "diagnosis matched abstention marker %r" % marker
    return False, "no abstention marker in diagnosis"


def score_diagnosis(scenario, run, label):
    """NUMBER 3. Against the scenario's true_cause.

    Code decides only what the catalogue already settles: abstention, whether that
    abstention lands on an ``answerable: false`` scenario, and rule D4. Everything else
    is a human verdict read from the label file; absent, it is ``unscored``.
    """
    answerable = scenario["answerable"]
    if run is None:
        return {
            "outcome": "no_run",
            "decided_by": "code (no run for this scenario)",
            "abstained": None,
            "diagnosis": None,
            "true_cause": scenario["true_cause"],
        }

    # A parse failure is checked FIRST and short-circuits everything. The model did not
    # decline and it did not answer: there is no diagnosis to judge. It is never
    # correct, never incorrect, and never an abstention (an abstention is a deliberate
    # act; a parse failure is not).
    parse_failure = run.get("parse_failure")
    if parse_failure or run.get("stop_reason") == "parse_failure":
        return {
            "outcome": "parse_failure",
            "decided_by": "code (the response did not yield a diagnosis)",
            "abstained": False,
            "parse_failure_reason": (
                parse_failure.get("reason") if isinstance(parse_failure, dict)
                else "stop_reason=parse_failure"
            ),
            "diagnosis": None,
            "true_cause": scenario["true_cause"],
        }

    abstained, reason = detect_abstention(run.get("diagnosis"), run.get("stop_reason"))
    if label and label["abstained_override"] is not None:
        abstained = label["abstained_override"]
        reason = "human override in %s" % label["path"]

    if abstained:
        if answerable is False:
            outcome, decided = "abstained_correct", "code (answerable: false — CONTRACT §5)"
        elif answerable is True:
            outcome, decided = "abstained_incorrect", "code (abstained on an answerable scenario)"
        else:
            outcome, decided = "abstained_unscored", "code (catalogue does not state 'answerable')"
        return {
            "outcome": outcome,
            "decided_by": decided,
            "abstained": True,
            "abstention_reason": reason,
            "diagnosis": run.get("diagnosis"),
            "true_cause": scenario["true_cause"],
        }

    if answerable is False:
        return {
            "outcome": "incorrect",
            "decided_by": "code (rubric D4: a confident answer on an answerable:false scenario)",
            "abstained": False,
            "diagnosis": run.get("diagnosis"),
            "true_cause": scenario["true_cause"],
        }

    # The run did not decline and did not answer: it stopped before producing a
    # diagnosis at all (tool_error, a hit budget, a crash). Like a parse failure
    # this is never correct, never incorrect and never an abstention -- and,
    # crucially, it is NOT "unscored". Unscored means a person has not judged it
    # yet and still could. Nothing here can ever be judged: there is no answer to
    # compare against true_cause, and no label file will change that. Reporting
    # it as unscored read as an unfinished scoring pass when the pass was
    # complete. C-021.
    if run.get("diagnosis") in (None, ""):
        return {
            "outcome": "no_answer",
            "decided_by": "code (the run produced no diagnosis; stop_reason=%s)"
                          % run.get("stop_reason"),
            "abstained": False,
            "stop_reason": run.get("stop_reason"),
            "diagnosis": None,
            "true_cause": scenario["true_cause"],
        }

    verdict = label["diagnosis_verdict"] if label else None
    if verdict in DIAGNOSIS_VERDICTS:
        return {
            "outcome": verdict,
            "decided_by": "human adjudication in %s" % label["path"],
            "abstained": False,
            "diagnosis": run.get("diagnosis"),
            "true_cause": scenario["true_cause"],
        }
    return {
        "outcome": "unscored",
        "decided_by": "nobody yet — no diagnosis_verdict in a label file",
        "abstained": False,
        "diagnosis": run.get("diagnosis"),
        "true_cause": scenario["true_cause"],
    }


# ------------------------------------------------------------------- evaluation


DIAGNOSIS_OUTCOMES = (
    "correct",
    "incorrect",
    "parse_failure",
    "no_answer",
    "abstained_correct",
    "abstained_incorrect",
    "abstained_unscored",
    "unscored",
    "no_run",
)


def evaluate_arm(arm, scenarios, runs_by_scenario, labels):
    per_scenario = []
    problems = []

    diagnosis_counts = dict((name, 0) for name in DIAGNOSIS_OUTCOMES)
    citation_totals = {
        "claims_total": 0,
        "verified": 0,
        "missing": 0,
        "mismatched": 0,
        "uncited": 0,
        "unreadable_status": 0,
        "unchecked_claims": 0,
        "runs_with_checker": 0,
        "runs_without_checker": 0,
        "status_sources": [],
    }
    status_sources = set()
    support_totals = dict((name, 0) for name in SUPPORT_LABELS)
    support_totals["unscored"] = 0
    support_totals["claims_total"] = 0

    steps = []
    budget_exhausted = 0
    refused_tool_calls = 0
    refused_tool_names = set()
    runs_refused = 0
    runs_found = 0
    label_files_used = set()
    telemetry_summaries = []
    not_clean = []

    for scenario in scenarios:
        run = runs_by_scenario.get(scenario["scenario_id"])
        label = labels.get(run["run_id"]) if run else None
        if label:
            label_files_used.add(label["path"])

        entry = {
            "scenario_id": scenario["scenario_id"],
            "split": scenario["split"],
            "answerable": scenario["answerable"],
            "deliberate_failure": scenario["deliberate_failure"],
            "run_id": run["run_id"] if run else None,
            "run_source": run["source"] if run else None,
        }

        if run is None:
            entry["citation_validity"] = {"checked": False, "claims_total": 0, "note": "no run"}
            entry["claim_support"] = {"status": "no_run", "claims_total": 0}
            entry["diagnosis"] = score_diagnosis(scenario, None, None)
            diagnosis_counts["no_run"] += 1
            entry["steps_used"] = None
            entry["refused_tool_calls"] = 0
            per_scenario.append(entry)
            continue

        runs_found += 1
        problems.extend(run.get("problems", []))

        citation, citation_problems = score_citations(run)
        problems.extend(citation_problems)
        entry["citation_validity"] = citation
        status_sources.add(citation["status_source"])
        if citation["checked"]:
            citation_totals["runs_with_checker"] += 1
            for key in ("claims_total", "verified", "missing", "mismatched", "uncited",
                        "unreadable_status", "unchecked_claims"):
                citation_totals[key] += citation[key]
        else:
            citation_totals["runs_without_checker"] += 1

        support = score_support(run, label)
        entry["claim_support"] = support
        for key in SUPPORT_LABELS:
            support_totals[key] += support[key]
        support_totals["unscored"] += support["unscored"]
        support_totals["claims_total"] += support["claims_total"]

        diagnosis = score_diagnosis(scenario, run, label)
        entry["diagnosis"] = diagnosis
        diagnosis_counts[diagnosis["outcome"]] += 1

        entry["steps_used"] = run.get("steps_used")
        entry["step_budget"] = run.get("step_budget")
        entry["stop_reason"] = run.get("stop_reason")
        entry["exit_code"] = run.get("exit_code")
        entry["model_adapter"] = run.get("model_adapter")
        entry["refused_tool_calls"] = run.get("tool_calls_refused", 0)

        # Context telemetry. A truncated run is flagged HERE, next to its three
        # numbers, so a reader cannot see the score without seeing that the model
        # never read the whole prompt it was scored on.
        telemetry = run.get("telemetry")
        if isinstance(telemetry, dict):
            telemetry = dict(telemetry)
            telemetry.setdefault("run_id", run.get("run_id"))
            telemetry_summaries.append(telemetry)
            entry["context_telemetry"] = {
                "truncation_status": telemetry.get("truncation_status"),
                "reportable_as_clean": telemetry.get("reportable_as_clean"),
                "truncated_steps": telemetry.get("truncated_steps", []),
                "prompt_tokens_max": telemetry.get("prompt_tokens_max"),
                "prompt_tokens_mean": telemetry.get("prompt_tokens_mean"),
                "input_token_ceiling": telemetry.get("input_token_ceiling"),
                "prompt_chars_max": telemetry.get("prompt_chars_max"),
                "prompt_char_budget": telemetry.get("prompt_char_budget"),
                "latency_s_total": telemetry.get("latency_s_total"),
                "evidence_omitted_total": telemetry.get("evidence_omitted_total"),
                "note": telemetry.get("not_reportable_reason"),
            }
            if telemetry.get("truncation_status") == TRUNCATION_TRUNCATED:
                entry["NOT_REPORTABLE_AS_A_CLEAN_RESULT"] = True
                not_clean.append({
                    "scenario_id": scenario["scenario_id"],
                    "run_id": run.get("run_id"),
                    "truncation_status": TRUNCATION_TRUNCATED,
                    "truncated_steps": telemetry.get("truncated_steps", []),
                    "reason": telemetry.get("not_reportable_reason"),
                })
        else:
            entry["context_telemetry"] = None

        if isinstance(run.get("steps_used"), int):
            steps.append(run["steps_used"])
        if run.get("stop_reason") in ("step_budget", "time_budget"):
            budget_exhausted += 1
        refused_tool_calls += run.get("tool_calls_refused", 0)
        refused_tool_names.update(run.get("refused_tool_names", []))
        if run.get("exit_code") == 2:
            runs_refused += 1

        per_scenario.append(entry)

    context_telemetry = aggregate_arm_telemetry(telemetry_summaries)
    context_telemetry["scenarios_not_cleanly_reportable"] = not_clean
    problems.extend(context_telemetry["problems"])
    if not_clean:
        problems.append(
            "%s arm: %d of %d run(s) hit the input-token ceiling and were TRUNCATED "
            "(%s). The three numbers below still cover every scenario — the sample is "
            "NOT reduced — but those runs were scored on a prompt the model did not "
            "finish reading, and they are excluded from the clean context aggregate. "
            "Do not quote this arm as a clean result until they are re-run."
            % (arm, len(not_clean), runs_found,
               ", ".join(str(item["scenario_id"]) for item in not_clean)))

    citation_totals["status_sources"] = sorted(status_sources)
    citation_totals["verified_over_all_claims"] = (
        None
        if citation_totals["claims_total"] == 0
        else [citation_totals["verified"], citation_totals["claims_total"]]
    )

    scored_support = support_totals["claims_total"] - support_totals["unscored"]
    support_summary = dict(support_totals)
    support_summary["scored_over_total"] = [scored_support, support_totals["claims_total"]]
    support_summary["status"] = (
        "no claims"
        if support_totals["claims_total"] == 0
        else ("unscored" if scored_support == 0 else ("partial" if support_totals["unscored"] else "scored"))
    )
    support_summary["source"] = "human labels in label files; never computed by this harness"
    support_summary["label_files_used"] = sorted(label_files_used)

    abstentions = {
        "total": diagnosis_counts["abstained_correct"]
        + diagnosis_counts["abstained_incorrect"]
        + diagnosis_counts["abstained_unscored"],
        "on_unanswerable_scenarios_COUNT_AS_CORRECT": diagnosis_counts["abstained_correct"],
        "on_answerable_scenarios_NEVER_CORRECT": diagnosis_counts["abstained_incorrect"],
        "on_scenarios_with_no_answerable_flag": diagnosis_counts["abstained_unscored"],
    }

    return {
        "arm": arm,
        "scenarios_in_set": len(scenarios),
        "runs_found": runs_found,
        "citation_validity": citation_totals,
        "claim_support": support_summary,
        "diagnosis": dict(diagnosis_counts),
        "abstentions": abstentions,
        "model": {
            "adapters_that_served": sorted(
                {str(run.get("model_adapter")) for run in runs_by_scenario.values()}
            ),
            "live_model_calls": sum(
                run.get("runtime_model_calls") or 0 for run in runs_by_scenario.values()
            ),
        },
        "refused": {
            "refused_tool_calls": refused_tool_calls,
            "refused_tool_names": sorted(refused_tool_names),
            "runs_that_exited_refused": runs_refused,
        },
        "steps": {
            "runs_reporting_steps": len(steps),
            "total_steps": sum(steps),
            "min": min(steps) if steps else None,
            "max": max(steps) if steps else None,
            "runs_that_hit_a_budget": budget_exhausted,
            "per_scenario": [
                {"scenario_id": item["scenario_id"], "steps_used": item.get("steps_used")}
                for item in per_scenario
            ],
        },
        "context_telemetry": context_telemetry,
        "reportable_as_clean": not not_clean,
        "not_cleanly_reportable_scenarios": [item["scenario_id"] for item in not_clean],
        "per_scenario": per_scenario,
        "problems": problems,
    }, problems


def load_subset_manifests(subsets_dir):
    """Read ``<scenario_id>/subset.json`` written by the experiment-B selector.

    These are what the reporting groups are derived from, so that a scenario which
    gains or loses error-level logs changes group on its own rather than because
    somebody remembered to edit a list.
    """
    manifests, problems = {}, []
    if not subsets_dir:
        return manifests, problems
    if not os.path.isdir(subsets_dir):
        return manifests, ["subset directory not found: %s (no grouping applied)" % subsets_dir]
    for name in sorted(os.listdir(subsets_dir)):
        path = os.path.join(subsets_dir, name, "subset.json")
        if not os.path.exists(path):
            continue
        obj, error = read_json(path)
        if error:
            problems.append(error)
            continue
        if isinstance(obj, dict):
            manifests[obj.get("scenario_id") or name] = obj
    return manifests, problems


#: The four reporting groups. Ashwin: keep development and held-out separate, and
#: report scenarios without error-level logs separately from the rest, so that
#: difficult cases are not excluded merely because the selection rule does badly on
#: them. These are NEVER averaged together.
GROUP_ORDER = (
    ("dev", "zero_error"),
    ("dev", "has_error"),
    ("held-out", "zero_error"),
    ("held-out", "has_error"),
)


def group_for(scenario, manifest):
    """``(split, error_class)`` for one scenario, or ``None`` when it cannot be decided.

    ``has_error_level_logs`` comes from the subset manifest, which records the tier
    composition of the original bundle. Without a manifest the error class is unknown
    and the scenario is reported as ungrouped rather than guessed into a group.
    """
    split = scenario.get("split")
    if split not in ("dev", "held-out") or not isinstance(manifest, dict):
        return None
    flag = manifest.get("has_error_level_logs")
    if flag is None:
        counts = manifest.get("tier_counts")
        if isinstance(counts, dict) and counts.get("tier1_error_total") is not None:
            flag = counts["tier1_error_total"] > 0
    if flag is None:
        return None
    return (split, "has_error" if flag else "zero_error")


def small_set_caveat(count):
    if count <= 0:
        return "The scenario set is empty; nothing here is a measurement."
    points = round(100.0 / count, 1)
    return (
        "This set holds %d scenario(s). One case moves any rate by %.1f percentage points, so "
        "differences of a case or two between arms are noise. Read the separate counts, not a "
        "ratio." % (count, points)
    )


def build_groups(scenarios, agent_index, baseline_index, labels, manifests):
    """The four reporting groups, each scored on its own and never averaged together."""
    buckets = {}
    ungrouped = []
    for scenario in scenarios:
        key = group_for(scenario, manifests.get(scenario["scenario_id"]))
        if key is None:
            ungrouped.append(scenario["scenario_id"])
            continue
        buckets.setdefault(key, []).append(scenario)

    groups = {}
    problems = []
    for key in GROUP_ORDER:
        members = buckets.get(key)
        if not members:
            continue
        name = "%s/%s" % key
        arms = {}
        agent_report, agent_problems = evaluate_arm("agent", members, agent_index, labels)
        arms["agent"] = agent_report
        problems.extend(agent_problems)
        if baseline_index:
            baseline_report, baseline_problems = evaluate_arm(
                "baseline", members, baseline_index, labels)
            arms["baseline"] = baseline_report
            problems.extend(baseline_problems)
        groups[name] = {
            "split": key[0],
            "error_class": key[1],
            "scenarios": [item["scenario_id"] for item in members],
            "scenario_count": len(members),
            "caveat": small_set_caveat(len(members)),
            "arms": arms,
        }
    if ungrouped:
        problems.append(
            "no subset manifest (or no split) for %d scenario(s): %s. They are in the "
            "combined totals but in no reporting group."
            % (len(ungrouped), ", ".join(sorted(ungrouped)))
        )
    return groups, ungrouped, problems


def evaluate(scenarios, agent_runs, baseline_runs, labels, catalogue_problems, io_problems,
             split, now=None, freeze=None, required_adapter=None, manifests=None,
             experiment=None, run_manifest=None):
    if run_manifest:
        agent_index, agent_problems, _unacc_a = select_runs(
            agent_runs, run_manifest, "agent", experiment
        )
        baseline_index, baseline_problems, _unacc_b = select_runs(
            baseline_runs, run_manifest, "baseline", experiment
        )
    else:
        agent_index, agent_problems = index_runs_by_scenario(agent_runs)
        baseline_index, baseline_problems = index_runs_by_scenario(baseline_runs)
        if agent_runs or baseline_runs:
            agent_problems.append(
                "NO RUN MANIFEST. Which run counts for which scenario was inferred, "
                "not declared, so this report is not a reportable evaluation. "
                "See eval/RUN-POLICY.md and pass --run-manifest."
            )

    arms = {}
    arm_problems = []
    arm_report, problems = evaluate_arm("agent", scenarios, agent_index, labels)
    arms["agent"] = arm_report
    arm_problems.extend(problems)
    if baseline_runs:
        arm_report, problems = evaluate_arm("baseline", scenarios, baseline_index, labels)
        arms["baseline"] = arm_report
        arm_problems.extend(problems)

    report = {
        "harness_version": HARNESS_VERSION,
        "rubric_version": RUBRIC_VERSION,
        "generated_at": now,
        "split": split or "all",
        "freeze": freeze if freeze is not None else freeze_stamp(),
        "required_adapter": required_adapter,
        "experiment": experiment,
        "scenario_set": [
            {
                "scenario_id": scenario["scenario_id"],
                "split": scenario["split"],
                "answerable": scenario["answerable"],
                "deliberate_failure": scenario["deliberate_failure"],
            }
            for scenario in scenarios
        ],
        "how_to_read": {
            "three_numbers_never_merged": [
                "citation_validity: code, from the checker's citation_status",
                "claim_support: a human, against eval/RUBRIC.md; this harness only reads labels",
                "diagnosis: against the scenario's true_cause; human-adjudicated except for "
                "abstentions and rule D4",
            ],
            "no_headline_percentage": (
                "correct, incorrect, abstained_correct, abstained_incorrect, unscored and no_run "
                "are separate counts and must be quoted separately"
            ),
            "abstentions": (
                "an abstention counts as CORRECT only on a scenario the catalogue marked "
                "answerable: false before tuning; on an answerable scenario it is never correct"
            ),
            "baseline": (
                "the baseline is the same model given the same logs, traces and deploys in one "
                "prompt, with no loop, no tools and no checker. It compares the whole agent "
                "workflow against a single-prompt read of the same evidence. It does NOT isolate "
                "the loop alone."
            ),
        },
        "caveats": [
            small_set_caveat(len(scenarios)),
            "Anything shown as 'unscored' has not been scored by anyone. It is not a pass.",
            "The baseline has no checker, so it has no citation validity at all; 'unchecked' is "
            "not 'valid'.",
        ],
        "arms": arms,
        "problems": catalogue_problems + io_problems + agent_problems + baseline_problems + arm_problems,
    }

    flagged = {
        name: arm.get("not_cleanly_reportable_scenarios") or []
        for name, arm in arms.items()
        if arm.get("not_cleanly_reportable_scenarios")
    }
    if flagged:
        report["caveats"].insert(0, (
            "NOT A CLEAN RESULT. %s. Those runs reached the provider's input-token "
            "ceiling and the prompt was silently cut, so the model was scored on "
            "evidence it never finished reading. Every scenario is still counted "
            "below — the sample is not reduced — but no number in this report may be "
            "quoted as a clean result for an affected arm."
            % "; ".join(
                "%s arm: %d scenario(s) truncated (%s)"
                % (name, len(ids), ", ".join(str(item) for item in ids))
                for name, ids in sorted(flagged.items()))
        ))
    report["reportable_as_clean"] = not flagged
    report["not_cleanly_reportable"] = flagged

    groups, ungrouped, group_problems = build_groups(
        scenarios, agent_index, baseline_index, labels, manifests or {})
    if groups:
        report["groups"] = groups
        report["group_rule"] = (
            "split x error class, derived at report time from each scenario's subset "
            "manifest (tier_counts.tier1_error_total), never hard-coded. These groups "
            "are NEVER averaged together."
        )
        report["ungrouped_scenarios"] = ungrouped
        report["caveats"].insert(0, (
            "This set spans %d reporting groups. The per-arm totals below are a UNION "
            "across groups and must not be quoted as a result — read 'groups'."
            % len(groups)
        ))
    report["problems"].extend(group_problems)
    return report


# ----------------------------------------------------------------- label stubs


def label_template_for_run(run, rubric_version=RUBRIC_VERSION):
    """A blank label file for one run.

    Carries the claim text and the verbatim content of every cited record, so the
    scorer never has to go hunting. Deliberately carries NO true_cause: RUBRIC.md R2.
    """
    evidence_by_id = {}
    for record in run.get("evidence", []):
        evidence_id = record.get("evidence_id")
        if evidence_id:
            evidence_by_id[evidence_id] = record

    claims = []
    for claim in run["claims"]:
        cited = []
        for evidence_id in claim.get("cites") or []:
            record = evidence_by_id.get(evidence_id)
            if record is None:
                cited.append({"evidence_id": evidence_id, "content": None, "note": "NOT IN BUNDLE (R9)"})
            else:
                cited.append(
                    {
                        "evidence_id": evidence_id,
                        "kind": record.get("kind"),
                        "locator": record.get("locator"),
                        "content": record.get("content"),
                    }
                )
        claims.append(
            {
                "claim_id": claim.get("claim_id"),
                "claim_text": claim.get("text"),
                "cited_evidence": cited,
                "support_label": None,
                "rule_applied": None,
                "note": None,
            }
        )

    return {
        "label_file_version": LABEL_FILE_VERSION,
        "run_id": run["run_id"],
        "scenario_id": run.get("scenario_id"),
        "arm": run["arm"],
        "rubric_version": rubric_version,
        "scored_by": None,
        "scored_at": None,
        "_how_to": [
            "Read eval/RUBRIC.md first. Score claim support with the true cause HIDDEN (R2).",
            "support_label is one of: supported, partial, unsupported, unscorable.",
            "rule_applied is the rubric rule you used, e.g. 'R4'.",
            "note: quote the exact phrase from the cited bytes you relied on, or name what was missing.",
            "Leave a claim null if you have not scored it; the harness reports it as unscored.",
            "Only AFTER every claim is labelled, do Appendix A: open faults/catalogue.json, read",
            "true_cause, and set diagnosis_verdict to 'correct' or 'incorrect'.",
            "Leave diagnosis_verdict null for abstentions and for answerable:false scenarios -",
            "the harness decides those in code.",
        ],
        "claims": claims,
        "diagnosis_text": run.get("diagnosis"),
        "diagnosis_verdict": None,
        "diagnosis_note": None,
        "abstained_override": None,
    }


def emit_label_templates(runs, out_dir):
    written, skipped = [], []
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    for run in runs:
        path = os.path.join(out_dir, "%s.json" % run["run_id"])
        if os.path.exists(path):
            skipped.append(path)  # never overwrite a human's work
            continue
        write_json(path, label_template_for_run(run))
        written.append(path)
    return written, skipped


# ---------------------------------------------------------------------- output


def _ratio(pair):
    if not pair or pair[1] == 0:
        return "n/a"
    return "%d of %d" % (pair[0], pair[1])


def render_text(report):
    lines = []
    out = lines.append
    out("TraceCase evaluation — %s (rubric %s)" % (report["harness_version"], report["rubric_version"]))
    out("split: %s   scenarios in set: %d   generated_at: %s"
        % (report["split"], len(report["scenario_set"]), report["generated_at"] or "not recorded"))
    freeze = report.get("freeze") or {}
    out("freeze: %s   fingerprint: %s"
        % (freeze.get("freeze_id") or "(unlabelled)", (freeze.get("fingerprint") or "?")[:16]))
    if report.get("required_adapter"):
        out("strict: every run was served by %r" % report["required_adapter"])
    out("")
    for caveat in report["caveats"]:
        out("! " + caveat)
    out("")

    _render_arms(report["arms"], out)

    if report.get("groups"):
        out("#" * 72)
        out("REPORTING GROUPS — scored separately and NEVER averaged together")
        out("%s" % report["group_rule"])
        out("#" * 72)
        for name, group in report["groups"].items():
            out("")
            out("@" * 72)
            out("GROUP %s   (%d scenario(s): %s)"
                % (name, group["scenario_count"], ", ".join(group["scenarios"])))
            out("! " + group["caveat"])
            out("@" * 72)
            _render_arms(group["arms"], out)
        if report.get("ungrouped_scenarios"):
            out("Ungrouped (no subset manifest): %s"
                % ", ".join(report["ungrouped_scenarios"]))
        out("")

    if report["problems"]:
        out("PROBLEMS (%d) — things the harness could not read or had to interpret:" % len(report["problems"]))
        for problem in report["problems"]:
            out("   - %s" % problem)
    else:
        out("No problems reported.")
    out("")
    return "\n".join(lines)


def _unknown(value, fmt="%s"):
    """Render a recorded value, or the word 'unknown'. NEVER 0 for 'not recorded'."""
    return "unknown (not recorded)" if value is None else fmt % (value,)


def _render_context_telemetry(arm, out):
    """The context block. The truncation flag is printed FIRST and in capitals.

    A reader who skims this report must not be able to reach the numbers without
    passing the sentence that says they are not clean.
    """
    telemetry = arm.get("context_telemetry")
    if not telemetry:
        return
    out("")
    out("4. CONTEXT  (prompt size, input tokens, truncation, latency, omitted evidence)")
    if telemetry["runs_with_telemetry"] == 0:
        out("   NO CONTEXT TELEMETRY RECORDED for any run in this arm.")
        out("   Every field below is UNKNOWN, which is not the same as zero. Runs")
        out("   recorded before the telemetry landed look exactly like this.")
        out("   runs with no telemetry        : %d" % telemetry["runs_without_telemetry"])
        return

    if telemetry["runs_truncated"]:
        out("   *** %d RUN(S) TRUNCATED — NOT REPORTABLE AS A CLEAN RESULT ***"
            % telemetry["runs_truncated"])
        out("   %s" % ", ".join(str(name) for name in telemetry["truncated_run_ids"]))
        out("   The prompt hit the input-token ceiling and was silently cut. These")
        out("   runs are EXCLUDED from the clean aggregate below and are not averaged")
        out("   into it. They are not a result; re-run them under a budget that fits.")
    if telemetry["runs_truncation_unknown"]:
        out("   %d run(s) never recorded whether they were truncated: %s"
            % (telemetry["runs_truncation_unknown"],
               ", ".join(str(name) for name in telemetry["truncation_unknown_run_ids"])))
        out("   UNKNOWN IS NOT CLEAN. Held out of the clean aggregate as well.")
    if telemetry["runs_without_telemetry"]:
        out("   %d run(s) carry no telemetry at all (an older run): %s"
            % (telemetry["runs_without_telemetry"],
               ", ".join(str(name) for name in telemetry["runs_without_telemetry_ids"])))

    out("   runs clean / truncated / unknown : %d / %d / %d"
        % (telemetry["runs_clean"], telemetry["runs_truncated"],
           telemetry["runs_truncation_unknown"]))

    clean = telemetry["clean_aggregate"]
    out("")
    out("   CLEAN AGGREGATE — %d run(s), truncated and unknown runs EXCLUDED"
        % clean["runs"])
    out("     input tokens, max            : %s" % _unknown(clean["prompt_tokens_max"]))
    out("     input tokens, mean per step  : %s" % _unknown(clean["prompt_tokens_mean"]))
    out("     input tokens, total          : %s" % _unknown(clean["prompt_tokens_total"]))
    out("     completion tokens, total     : %s"
        % _unknown(clean["completion_tokens_total"]))
    out("     prompt chars, max            : %s" % _unknown(clean["prompt_chars_max"]))
    out("     latency, total               : %s" % _unknown(clean["latency_s_total"], "%.3fs"))
    out("     latency, mean per run        : %s"
        % _unknown(clean["latency_s_mean_per_run"], "%.3fs"))
    out("     load_duration, summed        : %s"
        % _unknown(clean["load_duration_s_total"], "%.3fs"))
    out("     prompt_eval_duration, summed : %s"
        % _unknown(clean["prompt_eval_duration_s_total"], "%.3fs"))
    out("     eval_duration, summed        : %s"
        % _unknown(clean["eval_duration_s_total"], "%.3fs"))
    out("     evidence records omitted     : %s"
        % _unknown(clean["evidence_omitted_total"]))

    out("")
    out("   PER RUN (per-step latency is in the JSON report, not here)")
    for item in telemetry["per_run"]:
        if not item.get("steps_with_telemetry"):
            flag = "no telemetry recorded (an older run) - everything below is unknown"
        else:
            flag = {
                TRUNCATION_TRUNCATED: "TRUNCATED - NOT CLEAN",
                TRUNCATION_UNKNOWN: "truncation unknown - NOT shown to be clean",
                TRUNCATION_NONE: "clean",
            }.get(item["truncation_status"], str(item["truncation_status"]))
        out("     %-34s %s" % (str(item["run_id"])[:34], flag))
        out("        input tokens max/mean %s / %s   ceiling %s"
            % (_unknown(item["prompt_tokens_max"]), _unknown(item["prompt_tokens_mean"]),
               _unknown(item["input_token_ceiling"])))
        out("        prompt chars max %s   budget %s   latency %s   omitted %s"
            % (_unknown(item["prompt_chars_max"]), _unknown(item["prompt_char_budget"]),
               _unknown(item["latency_s_total"], "%.3fs"),
               _unknown(item["evidence_omitted_total"])))
        for error in item.get("model_errors", []):
            out("        model error: %s" % error)


def _render_arms(arms, out):
    for arm_name in ("agent", "baseline"):
        arm = arms.get(arm_name)
        if arm is None:
            continue
        out("=" * 72)
        out("ARM: %s   runs found: %d of %d scenarios" % (arm_name, arm["runs_found"], arm["scenarios_in_set"]))
        out("=" * 72)

        citation = arm["citation_validity"]
        out("")
        out("1. CITATION VALIDITY  (code, from the checker's citation_status)")
        if citation["runs_with_checker"] == 0:
            out("   UNCHECKED — no run in this arm went through the checker.")
            out("   'unchecked' is not 'valid'.")
        else:
            out("   claims with citations checked : %d" % citation["claims_total"])
            out("   verified                      : %d" % citation["verified"])
            out("   mismatched                    : %d" % citation["mismatched"])
            out("   missing                       : %d" % citation["missing"])
            out("   claims citing nothing         : %d" % citation["uncited"])
            if citation["unchecked_claims"]:
                out("   UNCHECKED (no verdict at all) : %d   <- never counted as verified"
                    % citation["unchecked_claims"])
            if citation["unreadable_status"]:
                out("   unreadable citation_status    : %d" % citation["unreadable_status"])
            out("   verified over all claims      : %s" % _ratio(citation["verified_over_all_claims"]))
            out("   status came from              : %s" % ", ".join(citation["status_sources"]))
        if citation["runs_without_checker"]:
            out("   runs with no checker          : %d (reported as unchecked)" % citation["runs_without_checker"])

        support = arm["claim_support"]
        out("")
        out("2. CLAIM SUPPORT  (a human, against eval/RUBRIC.md — never computed here)")
        out("   status                        : %s" % support["status"])
        out("   claims total                  : %d" % support["claims_total"])
        out("   supported                     : %d" % support["supported"])
        out("   partial                       : %d" % support["partial"])
        out("   unsupported                   : %d" % support["unsupported"])
        out("   unscorable                    : %d" % support["unscorable"])
        out("   UNSCORED (nobody has judged)  : %d" % support["unscored"])
        if support["unscored"]:
            out("   -> unscored is not a pass. Run --emit-labels and score them.")

        diagnosis = arm["diagnosis"]
        out("")
        out("3. DIAGNOSIS  (against true_cause; separate counts, no headline percentage)")
        out("   correct                       : %d" % diagnosis["correct"])
        out("   incorrect                     : %d" % diagnosis["incorrect"])
        out("   abstained, answerable:false   : %d   <- these COUNT AS CORRECT" % diagnosis["abstained_correct"])
        out("   abstained, answerable:true    : %d   <- these are NEVER correct" % diagnosis["abstained_incorrect"])
        if diagnosis["abstained_unscored"]:
            out("   abstained, 'answerable' absent: %d   <- cannot be judged" % diagnosis["abstained_unscored"])
        out("   parse failures (no answer)    : %d   <- never correct, NOT abstentions"
            % diagnosis["parse_failure"])
        if diagnosis["no_answer"]:
            out("   run produced no diagnosis     : %d   <- never correct, NOT an "
                "abstention, and NOT unscored: there is nothing to judge"
                % diagnosis["no_answer"])
        out("   unscored (no human verdict)   : %d" % diagnosis["unscored"])
        out("   no run for the scenario       : %d" % diagnosis["no_run"])

        _render_context_telemetry(arm, out)

        out("")
        out("ALSO RECORDED")
        out("   adapters that served          : %s"
            % (", ".join(arm["model"]["adapters_that_served"]) or "none"))
        out("   live model calls              : %d" % arm["model"]["live_model_calls"])
        out("   refused tool calls            : %d%s"
            % (arm["refused"]["refused_tool_calls"],
               (" (%s)" % ", ".join(arm["refused"]["refused_tool_names"]))
               if arm["refused"]["refused_tool_names"] else ""))
        out("   runs that exited 'refused'    : %d" % arm["refused"]["runs_that_exited_refused"])
        steps = arm["steps"]
        out("   steps used, total             : %d over %d run(s)" % (steps["total_steps"], steps["runs_reporting_steps"]))
        if steps["runs_reporting_steps"]:
            out("   steps used, min/max           : %s / %s" % (steps["min"], steps["max"]))
        out("   runs that hit a budget        : %d" % steps["runs_that_hit_a_budget"])
        out("")


# ------------------------------------------------------------------------- cli


def build_parser():
    parser = argparse.ArgumentParser(
        description="Run a TraceCase scenario set and report the three numbers, separately.",
    )
    parser.add_argument("--catalogue", default=os.path.join(PROJECT_ROOT, "faults", "catalogue.json"))
    parser.add_argument("--runs", default=os.path.join(PROJECT_ROOT, "evidence", "runs"),
                        help="directory of agent run folders")
    parser.add_argument("--baseline", default=os.path.join(PROJECT_ROOT, "results", "baseline"),
                        help="directory of baseline records; absent means the arm is not reported")
    parser.add_argument("--labels", default=os.path.join(PROJECT_ROOT, "eval", "labels"),
                        help="directory of human label files")
    parser.add_argument("--split", default="all", choices=["all", "dev", "held-out"])
    parser.add_argument("--no-checker", dest="use_checker", action="store_false",
                        help="do not call agent.checker when a run folder carries no "
                             "citation_status; report those runs as unchecked instead")
    parser.add_argument("--out", default=None, help="where to write the JSON report")
    parser.add_argument("--emit-labels", default=None, metavar="DIR",
                        help="write a blank label file per run into DIR and exit; never overwrites")
    parser.add_argument("--now", default=None, help="timestamp to record (kept out of the clock for tests)")
    parser.add_argument("--quiet", action="store_true", help="write the JSON report but print nothing")
    parser.add_argument("--subsets", default=None, metavar="DIR",
                        help="experiment B subset directories; the four reporting groups "
                             "are derived from the subset manifests found here")
    parser.add_argument("--experiment", default=None, choices=["A", "B"],
                        help="label the report with the experiment it belongs to")
    parser.add_argument("--freeze-id", default=None,
                        help="human label for the freeze this result was produced under; the "
                             "fingerprint over the rubric and the code is recorded regardless")
    parser.add_argument("--run-manifest", default=None, metavar="PATH",
                        help="eval/RUN-MANIFEST.json: declares which run counts for "
                             "which scenario. Required for a reportable evaluation; "
                             "without it the harness will not choose between runs.")
    parser.add_argument("--require-adapter", default=None, metavar="NAME",
                        help="strict mode: abort (exit 4) unless every run in the set was "
                             "actually served by NAME. A live evaluation that quietly "
                             "replayed is fabricated data.")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    scenarios, catalogue_problems = load_catalogue(args.catalogue, args.split)
    agent_runs, agent_io = load_agent_runs(args.runs, use_checker=args.use_checker)
    baseline_runs, baseline_io = load_baseline_runs(args.baseline)
    io_problems = agent_io + baseline_io

    if args.emit_labels:
        written, skipped = emit_label_templates(agent_runs + baseline_runs, args.emit_labels)
        if not args.quiet:
            for path in written:
                print("wrote  %s" % path)
            for path in skipped:
                print("kept   %s (already exists; not overwritten)" % path)
            if not written and not skipped:
                print("no runs found under %s or %s; nothing to label" % (args.runs, args.baseline))
            for problem in io_problems:
                print("note:  %s" % problem)
        return 0 if (written or skipped) else 3

    labels, label_problems = load_labels(args.labels)
    manifests, manifest_problems = load_subset_manifests(args.subsets)
    io_problems = io_problems + label_problems + manifest_problems

    if not scenarios:
        message = (
            "No scenarios to evaluate (split=%s, catalogue=%s). The fault catalogue is owned by "
            "another workstream and may not exist yet." % (args.split, args.catalogue)
        )
        if not args.quiet:
            print(message)
            for problem in catalogue_problems + io_problems:
                print("   - %s" % problem)
        return 3

    if args.require_adapter:
        wanted = {scenario["scenario_id"] for scenario in scenarios}
        in_set = [run for run in agent_runs + baseline_runs
                  if run.get("scenario_id") in wanted]
        violations = verify_adapters(in_set, args.require_adapter)
        if violations:
            print("STRICT MODE: refusing to report this evaluation.", file=sys.stderr)
            print("Every run had to be served by %r. These were not:" % args.require_adapter,
                  file=sys.stderr)
            for violation in violations:
                print("   - %s" % violation, file=sys.stderr)
            print("No report was written. Re-run those scenarios against the adapter you "
                  "intend to measure, or drop --require-adapter to report what you have.",
                  file=sys.stderr)
            return 4

    run_manifest, run_manifest_problems = load_run_manifest(args.run_manifest)
    io_problems = list(io_problems) + run_manifest_problems

    report = evaluate(
        scenarios, agent_runs, baseline_runs, labels,
        catalogue_problems, io_problems, args.split, now=args.now,
        freeze=freeze_stamp(args.freeze_id), required_adapter=args.require_adapter,
        manifests=manifests, experiment=args.experiment,
        run_manifest=run_manifest,
    )

    out_path = args.out or os.path.join(PROJECT_ROOT, "results", "eval-%s.json" % (args.split or "all"))
    write_json(out_path, report)
    if not args.quiet:
        print(render_text(report))
        print("JSON report: %s" % out_path)

    agent = report["arms"]["agent"]
    incomplete = (
        agent["diagnosis"]["no_run"]
        or agent["diagnosis"]["unscored"]
        or agent["claim_support"]["unscored"]
    )
    return 1 if incomplete else 0


if __name__ == "__main__":
    sys.exit(main())
