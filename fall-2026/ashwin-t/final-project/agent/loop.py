"""The investigation loop: observe -> decide -> act -> record -> stop.

Three rules shape everything in this file.

1. THE MODEL DOES NOT GET TO SAY THE RUN IS OVER.
   A conclusion from the model is a *proposal to stop*, not a stop. It is
   accepted only if `supported()` -- plain code, no model -- agrees that the
   claims cite evidence this loop actually collected. If it does not agree,
   the conclusion is rejected, the rejection is recorded, and the loop keeps
   going. tests/test_loop.py::test_model_saying_done_does_not_stop_the_loop
   is the proof.

2. TWO BUDGETS, BOTH CHECKED BEFORE WORK, NOT AFTER.
   A step budget and a time budget, each checked at the top of an iteration so
   that the loop cannot overrun by one step while discovering it is over.

3. STOP REASONS ARE A CLOSED SET.
   Exactly the five in CONTRACT.md 2.5. `STOP_REASONS` below is that set and
   the manifest is asserted against it before it is written.

Determinism: `clock` and `now` are injected. Nothing here reads the wall clock
unless the caller lets it, which is how the tests stay free of wall-clock
dependence (non-negotiable 5).
"""

from __future__ import annotations

import json
import os
import shutil
import time

from . import canon
from . import context as context_module
from . import gate as gate_module
from . import model as model_module
from . import policy
from . import tools as tools_pkg

#: CONTRACT.md 2.5, verbatim and complete.
STOP_REASONS = (
    "supported",
    "insufficient_evidence",
    "step_budget",
    "time_budget",
    "tool_error",
)

#: CONTRACT.md 2.5 fixes the manifest keys and their order.
MANIFEST_KEYS = (
    "run_id",
    "scenario_id",
    "started_at",
    "ended_at",
    "model_adapter",
    "runtime_model_calls",
    "steps_used",
    "step_budget",
    "stop_reason",
    "tool_calls",
    "evidence_count",
    "proposal_id",
    "exit_code",
)

#: Run-folder file names the loop owns (docs/CONTRACT-CHANGES.md C-002).
#: proposal.json and release.json are deliberately absent: the gate writes
#: those, and the loop must never create them.
DRAFT_FILE = "draft.json"
CLAIMS_FILE = "claims.json"
EVIDENCE_FILE = "evidence.json"
STEPS_FILE = "steps.json"
MANIFEST_FILE = "manifest.json"
#: The configuration a run actually ran under (docs/CONTRACT-CHANGES.md
#: C-010). Separate from the manifest because CONTRACT.md 2.5 fixes the
#: manifest's keys and their order, and a number nobody recorded is a number
#: nobody can reproduce.
RUN_CONFIG_FILE = "run-config.json"

#: The proposal id the loop mints for a supported run.
#:
#: A run produces at most one draft, and evidence/runs/<run_id>/ namespaces it,
#: so a fixed id is unambiguous *within* a run -- and gate.show falls back to
#: this same literal when a draft omits the field, so the two modules agree.
#: Across runs the id is not unique; `run_id` is the real namespace, and
#: gate._latest_approval filters on run_id for exactly that reason.
DRAFT_PROPOSAL_ID = "pr-0001"

#: Eight, down from twelve, and the reduction is a finding rather than a
#: preference. The preserved run at evidence/runs/dev-stale-cache-01-live-02/
#: spent twelve steps and 68 minutes to produce nothing: seven useful steps,
#: four of them repeats of the same read_deploys call, then five dead ones.
#: With duplicate calls suppressed and the prompt budgeted, the useful work in
#: that run fits inside eight steps with room over, and eighteen scenarios
#: across two arms have to finish on a laptop before a deadline.
DEFAULT_STEP_BUDGET = 8
DEFAULT_TIME_BUDGET_S = 900.0

#: And a SECOND, independent bound on any one blocking model call.
#:
#: The overall budget above is checked between steps. That is necessary and it
#: is not sufficient, which the preserved run proves: one step ran 2904
#: seconds -- longer than this whole budget -- while the check that would have
#: stopped it sat at the top of an iteration that had not begun. A loop budget
#: cannot interrupt a call that is already blocking. So every call is given a
#: deadline of its own, and the deadline handed to the model is the SMALLER of
#: this cap and the time actually left in the run, which is what makes the
#: overall budget true rather than aspirational.
DEFAULT_PER_CALL_TIMEOUT_S = 240.0

#: Journal entries shown. The journal is what stops the agent repeating
#: itself, so it is never the thing that gets dropped to make room.
JOURNAL_ENTRIES = 6

#: Floor on the evidence section, so a misconfigured budget degrades into a
#: short prompt rather than a prompt with no evidence and no explanation.
MIN_EVIDENCE_CHARS = 400
#: A conclusion backed by fewer records than this is not a conclusion, it is a
#: guess. Two is the floor because a single record can only ever restate
#: itself; a cause needs at least a symptom and a change.
DEFAULT_MIN_EVIDENCE = 2
#: How many tool errors a run tolerates before it gives up. One bad argument
#: should cost a step and be recoverable; a tool that keeps failing means the
#: run is not going to produce anything trustworthy.
DEFAULT_MAX_TOOL_ERRORS = 2


# ---------------------------------------------------------------------------
# the honesty check: code decides whether a conclusion is supported
# ---------------------------------------------------------------------------

def supported(claims, evidence, min_evidence=DEFAULT_MIN_EVIDENCE):
    """Is this conclusion backed by evidence THIS RUN actually read?

    Returns (ok, reason). Pure, no model, no I/O.

    Note what this does NOT do: it never judges whether the evidence means
    what the claim says it means. That is `support_label`, and CONTRACT.md 2.2
    says code must never set it. This function only answers the mechanical
    question -- do the cited ids exist in what we collected -- which is the
    one a program can answer honestly.
    """
    if not isinstance(claims, list) or not claims:
        return False, "no claims"
    known = {record["evidence_id"] for record in evidence}
    if len(known) < min_evidence:
        return False, "only %d evidence records; need %d" % (len(known), min_evidence)
    for claim in claims:
        if not isinstance(claim, dict) or not str(claim.get("text", "")).strip():
            return False, "a claim has no text"
        cites = claim.get("cites") or []
        if not cites:
            return False, "claim %s cites nothing" % claim.get("claim_id")
        missing = [c for c in cites if c not in known]
        if missing:
            return False, "claim %s cites unknown evidence %s" % (
                claim.get("claim_id"),
                missing,
            )
    return True, None


# ---------------------------------------------------------------------------
# decide: parse one model reply
# ---------------------------------------------------------------------------

def parse_decision(text):
    """Pull a decision object out of a model reply. Never raises.

    Returns a dict; `{}` means "nothing usable in this reply", which the loop
    treats as a wasted step rather than an error. Models wrap JSON in prose and
    in ``` fences, so we scan for the first balanced top-level object instead of
    demanding that the whole reply parse.
    """
    if not isinstance(text, str) or not text.strip():
        return {}
    try:
        whole = json.loads(text)
        if isinstance(whole, dict):
            return whole
    except ValueError:
        pass
    blob = _first_json_object(text)
    if blob is None:
        return {}
    try:
        parsed = json.loads(blob)
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _first_json_object(text):
    """Return the first balanced {...} substring, ignoring braces in strings."""
    start = None
    depth = 0
    in_string = False
    escaped = False
    for i, ch in enumerate(text):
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
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            if depth:
                depth -= 1
                if depth == 0 and start is not None:
                    return text[start : i + 1]
    return None


# ---------------------------------------------------------------------------
# observe: build the prompt
# ---------------------------------------------------------------------------

def scrub(text, run_dir=None):
    """Remove filesystem paths from a string before the model can read it.

    The second leakage channel after the prompt header. Scenario folders are
    named after the scenario -- faults/scenarios/stale-cache-01/ -- so an
    error message that echoes a path tells the model the answer family just as
    plainly as a label would, and it does it through the ERROR path, which is
    exactly where nobody looks. `read_logs` failing on a missing service used
    to raise "log file not found: /.../stale-cache-01/logs/billing.log", and
    the loop fed that straight into the journal and then into the next prompt.

    Two passes, because one is not enough:

      1. Replace the run folder itself, in every spelling the caller might
         have used (as given, absolute, and its basename -- the basename is
         usually the scenario id on its own).
      2. Replace any REMAINING token that still looks like a path. This is the
         backstop for paths the loop never knew about: a transcript filename,
         a traceback, an OS error naming some other file.

    Operators lose nothing: the unredacted message is kept in steps.json and
    in model.LAST_ERROR, neither of which the model ever sees.
    """
    out = str(text)
    if run_dir:
        variants = []
        given = str(run_dir)
        absolute = os.path.abspath(os.path.expanduser(given))
        for variant in (absolute, given, os.path.basename(absolute.rstrip(os.sep))):
            # Longest first, so replacing the basename cannot chop a longer
            # match into pieces that then slip through.
            if variant and variant not in variants:
                variants.append(variant)
        for variant in sorted(variants, key=len, reverse=True):
            out = out.replace(variant, "<run_dir>")
    tokens = []
    for token in out.split():
        # A path is anything still carrying a separator. "logs/api.log" is
        # caught too, and that is fine: the model does not need a filename to
        # understand "that service has no log", and the tools below now say
        # so in words instead.
        if "/" in token or "\\" in token or os.sep in token:
            tokens.append("<path>")
        else:
            tokens.append(token)
    return " ".join(tokens)

#: Which prompt a run was built with.  Versioned because the worked example
#: below was changed for a measured reason, and the two versions have to stay
#: comparable: a prompt edited in place makes every earlier run
#: unreproducible and every comparison between them meaningless.
#:
#: P-1  the original.  Its conclude example carried a thought -- "the cache
#:      TTL change in the last deploy fits the symptom and the timing" --
#:      which is a plausible diagnosis for the cache family of scenarios and
#:      names "the last deploy".  Its single action was revert_deploy.
#: P-2  the example teaches SHAPE and nothing else.  Both thoughts are
#:      content-free, and one conclude example is shown per declared action
#:      so that no single action is the one the prompt demonstrates.
#:
#: See docs/PROMPT-VERSIONS.md.  The default stays P-1 until the comparison
#: has been run: moving the default first would mean every arm already
#: measured was measured against a prompt no longer in the file.
PROMPT_VERSIONS = ("P-1", "P-2")
DEFAULT_PROMPT_VERSION = "P-1"
PROMPT_VERSION_ENV = "TRACECASE_PROMPT_VERSION"

#: What a target looks like, per action kind.  The ACTION NAMES are read from
#: the gate's own declaration (as the action vocabulary already is), so the
#: example cannot come to show something the gate would refuse.
TARGET_PHRASE = {
    "deploy_id": "a deploy id from the evidence above",
    "service": "a service name from the listing above",
}


def resolve_prompt_version(requested=None):
    """Which worked example to build.  Explicit beats environment beats default."""
    value = requested or os.environ.get(PROMPT_VERSION_ENV) or DEFAULT_PROMPT_VERSION
    value = str(value).strip().upper()
    if value not in PROMPT_VERSIONS:
        raise ValueError(
            "unknown prompt version %r; expected one of %s"
            % (value, ", ".join(PROMPT_VERSIONS))
        )
    return value


def _worked_example(cite, prompt_version):
    """The conclude and abstain examples, for one prompt version.

    P-1 is reproduced here character for character.  It is not kept out of
    sentiment: nine of the eleven selected development runs were produced
    under it, and a prompt version you cannot rebuild is a baseline you
    cannot compare against.
    """
    if prompt_version == "P-1":
        return [
            '  {"thought": "the cache TTL change in the last deploy fits the',
            '      symptom and the timing", "conclude": {',
            '     "diagnosis": "one sentence naming the cause",',
            '     "claims": [{"text": "one assertion", "cites": ["%s"]}],' % cite,
            '     "action": {"name": "revert_deploy", "target": "a real id from',
            '                the evidence above", "params": {}}}}',
            '  {"thought": "nothing here links any deploy to the symptom",',
            '      "abstain": {"reason": "what is missing"}}',
        ]

    # P-2.  Every slot in the example is a placeholder, the thought included.
    # The thought is the slot that mattered: under P-1 it was the only field
    # in the conclude example carrying content, and the content it carried
    # was a diagnosis.
    #
    # One example per declared action, in the gate's own order, so the prompt
    # demonstrates the vocabulary rather than a preferred member of it.  A
    # placeholder in the `name` position was considered and rejected: the
    # gate refuses an undeclared action name (C-008), so a model that copied
    # the placeholder would end its run with nothing.  Showing both real
    # names removes the anchor without inventing a new way to fail.
    #
    # The target phrases are per-kind, which the P-1 example could not be:
    # with one action shown there was only one kind to describe.
    out = []
    for name in sorted(gate_module.ACTION_TARGET_KIND):
        kind = gate_module.ACTION_TARGET_KIND[name]
        phrase = TARGET_PHRASE.get(kind, "a real id from the evidence above")
        out += [
            '  {"thought": "why this cause and not the others I considered",',
            '      "conclude": {',
            '     "diagnosis": "one sentence naming the cause",',
            '     "claims": [{"text": "one assertion", "cites": ["%s"]}],' % cite,
            '     "action": {"name": "%s",' % name,
            '                "target": "%s", "params": {}}}}' % phrase,
        ]
    out += [
        '  {"thought": "what I would need to see, and have not",',
        '      "abstain": {"reason": "what is missing"}}',
    ]
    return out


def build_prompt_planned(evidence, journal, step, step_budget, inventory=None,
                         char_budget=None, prompt_version=None):
    """Render the state of the investigation as a prompt.

    The replay adapter ignores this entirely -- that is what makes replay
    deterministic -- but it has to be real, because the live adapters read it
    and because a prompt nobody can inspect is not reviewable.

    NO SCENARIO IDENTITY MAY ENTER THIS FUNCTION. It takes no scenario_id, on
    purpose, so that the identity of the failure cannot be rendered here even
    by accident. Telling the model it is working on "stale-cache-01" hands it
    the answer family before it reads a single log line, and on a trap
    scenario -- where the alert deliberately names the wrong subsystem -- it
    destroys the trap outright. The run still records scenario_id in the
    manifest for scoring (CONTRACT.md 2.5); it simply never reaches a prompt.
    A "sanitised" family label is no better: it leaks exactly as much.

    `inventory` is agent.tools.run_inventory output: which services have
    logs, which traces exist, how many deploys there are. A directory
    listing, not an answer. Withholding it is what broke the first live run
    -- the model could not know what existed, invented "service_name" and
    "tp-0001", and died on a tool error. Showing what is there is not the
    same as showing what is wrong.

    EVERY EXAMPLE BELOW USES A REAL VALUE OR NO VALUE AT ALL. No angle
    brackets, no "service_name", nothing shaped like a slot to fill. That is
    the specific defect this prompt is written against.
    """
    prompt_version = resolve_prompt_version(prompt_version)
    inventory = inventory or {"services": [], "trace_ids": [], "deploy_count": 0}
    services = list(inventory.get("services") or [])
    trace_ids = list(inventory.get("trace_ids") or [])
    deploy_count = int(inventory.get("deploy_count") or 0)

    lines = [
        "You are TraceCase. You are investigating a failure in a service.",
        "You do not know what the failure is or which part of the system is",
        "at fault. Work it out from the evidence, and cite what you rely on.",
        "Step %d of %d." % (step, step_budget),
        "",
        "WHAT THIS RUN CONTAINS (a directory listing, not an answer):",
        "  services with logs: %s" % (", ".join(services) if services else "(none)"),
        "  traces captured:    %s" % (", ".join(trace_ids) if trace_ids else "(none)"),
        "  deploy events:      %d" % deploy_count,
        "",
        "TOOLS. All are read-only. EVERY ONE WORKS WITH NO ARGUMENTS:",
    ]
    for name in policy.ALLOWED_TOOL_NAMES:
        entry = policy.ALLOW_LIST[name]
        lines.append("  - %s: %s" % (name, entry["summary"]))
        lines.append('      with {} it %s.' % entry["no_args"])
        lines.append("      optional: %s" % ", ".join(entry["optional_args"]))
    lines += [
        "  Anything not named here is refused.",
        "",
        "Use only values that appear in the listing above. Do not invent a",
        "service name or a trace id. If you are unsure what to ask for, call",
        "the tool with no arguments and look at what comes back.",
        "",
        "Reply with ONE JSON object, in one of these forms:",
    ]

    # Concrete, runnable examples built from this run's own inventory. If the
    # run turns out to be empty, fall back to the zero-argument call, which is
    # valid for every tool and cannot be mis-copied.
    lines.append(
        '  {"thought": "why I am doing this",'
        ' "action": {"tool": "read_deploys", "args": {}}}'
    )
    if services:
        lines.append(
            '  {"thought": "why I am doing this",'
            ' "action": {"tool": "read_logs", "args": {"service": "%s"}}}' % services[0]
        )
    if trace_ids:
        lines.append(
            '  {"thought": "why I am doing this",'
            ' "action": {"tool": "query_traces", "args": {"trace_id": "%s"}}}'
            % trace_ids[0]
        )
    cite = evidence[0]["evidence_id"] if evidence else "ev-0001"
    # The action vocabulary, read from the gate's OWN declaration rather than
    # restated here, so the two cannot drift. An action outside this list is
    # refused by gate.show as unclassifiable (C-008), and an agent that is
    # never told the list can only discover it by being refused.
    action_names = ", ".join(sorted(gate_module.ACTION_TARGET_KIND))
    lines += _worked_example(cite, prompt_version)
    lines += [
        "",
        "A conclusion MUST carry an action. `action` may not be empty, and",
        "its `name` must be one of: %s." % action_names,
        "Its `target` must be an id or service name that appears in the",
        "evidence you have read. A conclusion with no action, or with an",
        "action nobody has declared a rule for, is refused at the gate and",
        "the run ends with nothing.",
        "",
        "Every claim must cite evidence_ids you have actually been shown, from",
        "the list below. A conclusion whose citations do not check out is",
        "rejected and you keep investigating. Abstain if the evidence does not",
        "identify a cause.",
        "",
        "",
        "Evidence collected so far (%d records):" % len(evidence),
    ]


    # The journal is laid out FIRST, before any evidence is chosen, because it
    # is not negotiable: an agent that has forgotten what it already did will
    # do it again, which is exactly what the preserved run shows it doing.
    tail = ["", "Journal:"]
    for entry in journal[-JOURNAL_ENTRIES:]:
        tail.append("  - " + entry)
    if not journal:
        tail.append("  (nothing yet)")

    # STEP PRESSURE, AND IT GOES LAST. MEASURED, not a style preference.
    #
    # The first clean live run (dev-stale-cache-01-live-03) spent all eight
    # steps gathering and never concluded: no truncation, no repeats left
    # unsuppressed, 107 records, no proposal. Adding this block in the
    # MIDDLE of the prompt (dev-stale-cache-01-live-04) changed nothing --
    # the model read it and called another tool anyway.
    #
    # The same state, same model, temperature 0, differing only in where
    # this block sits:
    #     pressure mid-prompt  -> {"action": {"tool": "query_traces"}}
    #     pressure at the end  -> {"abstain": {...}}
    # Position, not content. Which fits what else we know about this
    # model's attention to its prompt: when a prompt overruns num_ctx it is
    # the HEAD that is discarded and the tail that survives. The end of the
    # prompt is where this model is looking.
    #
    # It says nothing about the scenario, the fault, or the answer. It
    # states the budget the run is already under. A deadline the agent
    # cannot act on is not a deadline.
    remaining = max(step_budget - step, 0)
    if remaining <= 2:
        tail += [
            "",
            "YOU HAVE %d STEP%s LEFT."
            % (remaining, "" if remaining == 1 else "S"),
            "Collecting more evidence now is wasted: there will be no turn in",
            "which to use it, and this run would end with no proposal at all,",
            "which is worse than an honest abstention.",
            "Reply with EITHER a conclude object naming a cause and citing",
            "evidence ids you have actually read, OR an abstain object saying",
            "what is missing. Do not reply with an action.",
        ]

    if char_budget is None:
        # LEGACY RENDERING, kept deliberately and only for two purposes:
        # reconstructing the prompts of runs made before the budget existed,
        # and letting a test demonstrate the overflow on real preserved
        # evidence. Nothing in a live run reaches this branch -- `run` below
        # always passes a budget.
        body = []
        if not evidence:
            body.append("  (none yet)")
        for record in evidence:
            body.append(context_module.render_full(record))
        text = "\n".join(lines + body + tail)
        return text, {
            "lines": body, "chars": sum(len(b) + 1 for b in body),
            "total": len(evidence), "unique": len(evidence),
            "included_full": [r["evidence_id"] for r in evidence],
            "included_ref": [], "omitted": [], "duplicates_dropped": [],
            "budgeted": False, "fixed_chars": None, "char_budget": None,
            "over_budget": None,
        }

    fixed_chars = sum(len(line) + 1 for line in lines + tail)
    # A floor, so that a budget set absurdly low still produces a prompt a
    # human can read rather than an empty evidence section with no
    # explanation. If the fixed part alone busts the budget, that is a fact
    # worth seeing in the telemetry, not one to paper over.
    remaining = max(char_budget - fixed_chars, MIN_EVIDENCE_CHARS)
    plan = context_module.plan(evidence, remaining)
    plan["budgeted"] = True
    text = "\n".join(lines + plan["lines"] + tail)

    # The instructions, the tool list and the journal are not droppable, so at
    # a small enough num_ctx the prompt can exceed its own budget before a
    # single evidence record is quoted. That is a real condition -- it means
    # this configuration cannot run the agent honestly -- and it is reported
    # rather than hidden by clamping something that must not be clamped.
    # At num_ctx 4096 the fixed sections alone overrun; 8192 is the smallest
    # window this agent fits in, and tests/test_context.py pins both facts.
    plan["fixed_chars"] = fixed_chars
    plan["char_budget"] = char_budget
    plan["over_budget"] = len(text) > char_budget
    return text, plan


def build_prompt(evidence, journal, step, step_budget, inventory=None,
                 char_budget=None, prompt_version=None):
    """The prompt text alone.

    `build_prompt_planned` returns the same text plus the record of what was
    quoted, referenced and omitted to produce it. This wrapper exists because
    the text is what most callers want and because the signature predates the
    budget; with `char_budget` left at None it renders exactly as it did
    before C-009, overflow included.
    """
    return build_prompt_planned(evidence, journal, step, step_budget,
                                inventory=inventory,
                                char_budget=char_budget,
                                prompt_version=prompt_version)[0]


# ---------------------------------------------------------------------------
# the loop
# ---------------------------------------------------------------------------

def run(
    run_dir,
    scenario_id="unknown",
    run_id=None,
    adapter="replay",
    transcript=None,
    transcript_dir=None,
    step_budget=DEFAULT_STEP_BUDGET,
    time_budget_s=DEFAULT_TIME_BUDGET_S,
    per_call_timeout_s=DEFAULT_PER_CALL_TIMEOUT_S,
    prompt_char_budget=None,
    strict=None,
    evidence_root="evidence",
    min_evidence=DEFAULT_MIN_EVIDENCE,
    max_tool_errors=DEFAULT_MAX_TOOL_ERRORS,
    clock=None,
    now=None,
    write=True,
    snapshot_sources=True,
    prompt_version=None,
):
    """Investigate one run folder and return its RunManifest dict.

    run_dir       the service run folder described in CONTRACT.md 2.6
    prompt_version  which worked example the prompt carries ("P-1" or "P-2",
                  see docs/PROMPT-VERSIONS.md); None takes TRACECASE_PROMPT_VERSION
                  and then the default
    adapter       requested model adapter; model.resolve_adapter decides what
                  actually runs, and the manifest records that, not this
    clock         () -> float monotonic seconds, for the time budget
    now           () -> "2026-12-14T18:30:00Z", for timestamps
    write         False keeps the run entirely in memory (used by tests that
                  are not exercising the manifest file)

    The manifest is also written to
    evidence/runs/<run_id>/manifest.json (CONTRACT.md 2.5), alongside
    draft.json, claims.json, evidence.json and steps.json. The first three are
    the hand-off to the gate and the checker, pinned by name in
    docs/CONTRACT-CHANGES.md C-002; steps.json is this module's own audit
    trail, because a run nobody can replay by eye is not auditable. draft.json
    appears only when the run reached a supported conclusion. All of them live
    under evidence/, as section 7 requires.
    """
    clock = clock or make_clock()
    now = now or tools_pkg.utc_now_iso

    # The manifest must say which adapter RAN. Resolve once, up front, so that
    # a missing key is visible in the manifest even if no call is ever made.
    resolved_adapter, degrade_reason = model_module.resolve_adapter(adapter)
    # Resolved up front and recorded, for the same reason the adapter is: a
    # run that does not say which prompt built it cannot be compared with
    # one that does.
    prompt_version = resolve_prompt_version(prompt_version)
    # Rewind replay so two runs in one process never share a cursor.
    model_module.reset_replay()

    started_at = now()
    if not run_id:
        run_id = "%s-%s" % (started_at.replace(":", "-"), resolved_adapter)

    evidence = []
    claims = []
    tool_calls = []   # exactly CONTRACT.md 2.5 shape: tool, args, allowed, at
    steps = []        # richer per-step journal, written beside the manifest
    journal = []      # short strings fed back into the next prompt
    diagnosis = None
    proposed_action = None

    runtime_model_calls = 0
    steps_used = 0
    refusals = 0
    tool_errors = 0
    stop_reason = None

    if degrade_reason:
        journal.append(scrub("model adapter degraded to replay: %s" % degrade_reason, run_dir))

    # The run inventory is read once: it is a directory listing and cannot
    # change under us mid-run (the tools are read-only). Scrubbed as a
    # backstop -- run_inventory only reads names from INSIDE the run folder,
    # so it structurally cannot pick up the scenario id, but a value that
    # somehow carried a path or the folder name must not reach a prompt.
    inventory = tools_pkg.run_inventory(run_dir)
    inventory = {
        "services": [scrub(name, run_dir) for name in inventory["services"]],
        "trace_ids": [scrub(tid, run_dir) for tid in inventory["trace_ids"]],
        "deploy_count": inventory["deploy_count"],
    }

    # --- the context budget, resolved once and recorded -------------------
    #
    # Derived from the model configuration even when the adapter is replay,
    # and applied to every adapter. A replayed run that built a different
    # prompt from a live one would not be a rehearsal of anything, and the two
    # evaluation arms have to be under the same ceiling or the comparison
    # between them is meaningless (eval/ARM-PARITY.md).
    model_config = model_module.ollama_config()
    input_ceiling = model_module.input_token_ceiling(model_config)
    if prompt_char_budget is None:
        prompt_char_budget = model_module.prompt_char_budget(model_config)
    if strict is None:
        # False, deliberately. A live adapter that cannot reach its model
        # degrades to replay and the run completes, which is what makes this
        # project runnable offline with no API key -- a non-negotiable, and
        # tests/test_loop.py::test_a_run_with_no_key_still_completes pins it.
        #
        # The danger that creates is the one this project exists to catch: a
        # run that degraded to replay and is then read as a live result. The
        # answer is NOT to crash by default; it is to make the degradation
        # impossible to miss. Every step records `served_by` -- the adapter
        # that ACTUALLY produced its text, not the one that was asked for --
        # and run-config.json totals them up. An evaluation passes
        # strict=True and gets the loud behaviour.
        strict = False

    #: (tool, canonical args) -> what that call returned last time.
    #: The basis of repeat suppression; see the tool branch below.
    prior_calls = {}
    model_errors = 0

    started_clock = clock()
    while True:
        # --- stop checks happen BEFORE the step is spent -------------------
        # ONE reading, reused for the budget check and for the deadline handed
        # to the model below. Two readings here would let the budget pass and
        # the deadline be computed from a later, different "now".
        tick = clock()
        if tick - started_clock >= time_budget_s:
            stop_reason = "time_budget"
            break
        if steps_used >= step_budget:
            stop_reason = "step_budget"
            break

        steps_used += 1
        step_record = {"step": steps_used, "at": now()}

        # --- observe -------------------------------------------------------
        prompt, plan = build_prompt_planned(
            evidence,
            journal,
            steps_used,
            step_budget,
            inventory=inventory,
            char_budget=prompt_char_budget,
            prompt_version=prompt_version,
        )

        # --- decide --------------------------------------------------------
        #
        # The deadline for THIS call is the smaller of the per-call cap and
        # whatever is left of the run's budget. That second term is what makes
        # the overall time budget enforceable: without it a call started with
        # ten seconds left can run for an hour, which is what happened.
        time_left = time_budget_s - (tick - started_clock)
        call_deadline = max(1.0, min(float(per_call_timeout_s), time_left))

        call_started = tick
        reply = None
        model_error = None
        try:
            reply = model_module.complete(
                prompt,
                adapter=adapter,
                transcript=transcript,
                transcript_dir=transcript_dir,
                timeout=call_deadline,
                strict=strict,
            )
        except model_module.ModelUnavailable as exc:
            # Strict mode: the live model failed and we will NOT silently
            # serve a replayed answer in its place and call the run live.
            model_errors += 1
            model_error = "%s: %s" % (exc.kind, exc.reason)
        latency_s = round(clock() - call_started, 3)

        usage = (reply or {}).get("usage") or {}
        timings = (reply or {}).get("timings_s") or {}
        prompt_tokens = usage.get("prompt_tokens")
        step_record["telemetry"] = {
            "prompt_chars": len(prompt),
            "prompt_char_budget": prompt_char_budget,
            "prompt_tokens": prompt_tokens,
            "input_token_ceiling": input_ceiling,
            # prompt_chars is NOT optional here: a collapsed prompt reports a
            # LOW token count, so the length of what we sent is half the
            # signature. Without it the check cannot tell a collapse from a
            # genuinely short prompt.
            "truncated": model_module.was_truncated(
                prompt_tokens, model_config, len(prompt)
            ),
            "completion_tokens": usage.get("completion_tokens"),
            "latency_s": latency_s,
            "load_duration_s": timings.get("load_duration"),
            "prompt_eval_duration_s": timings.get("prompt_eval_duration"),
            "eval_duration_s": timings.get("eval_duration"),
            "total_duration_s": timings.get("total_duration"),
            "served_by": (reply or {}).get("adapter"),
            "call_deadline_s": round(call_deadline, 3),
            "evidence_total": plan["total"],
            "evidence_included_full": len(plan["included_full"]),
            "evidence_included_ref": len(plan["included_ref"]),
            "evidence_omitted": len(plan["omitted"]),
            "evidence_omitted_ids": list(plan["omitted"]),
            "evidence_duplicates_dropped": list(plan["duplicates_dropped"]),
            "prompt_over_budget": plan.get("over_budget"),
            "model_error": model_error,
        }

        if reply is None:
            # No reply at all. Costs a step, is recorded loudly, and the
            # budget checks at the top of the next iteration decide whether
            # the run continues -- which, after a deadline overrun, they
            # usually will not.
            step_record["kind"] = "model_error"
            step_record["error"] = model_error
            journal.append(
                scrub("step %d model call failed: %s" % (steps_used, model_error),
                      run_dir)
            )
            steps.append(step_record)
            continue

        runtime_model_calls += reply.get("calls", 0)
        decision = parse_decision(reply.get("text", ""))
        step_record["thought"] = str(decision.get("thought", ""))[:500]

        # --- act -----------------------------------------------------------
        if isinstance(decision.get("action"), dict) and decision["action"].get("tool"):
            name = decision["action"].get("tool")
            args = decision["action"].get("args") or {}
            if not isinstance(args, dict):
                args = {}
            allowed = policy.is_allowed(name)
            tool_calls.append(
                {"tool": name, "args": args, "allowed": allowed, "at": now()}
            )
            step_record["kind"] = "tool_call"
            step_record["tool"] = name
            step_record["allowed"] = allowed
            if not allowed:
                # REFUSED. Recorded, fed back, and the run's exit code becomes
                # 2. The run is not aborted: an agent that reaches for a denied
                # tool and is told no should carry on with the tools it has,
                # and the refusal still shows up in the manifest and the exit
                # code (CONTRACT.md 3.5: refused == 2).
                refusals += 1
                reason = "refused: %r is not in the allow-list %s" % (
                    name,
                    policy.ALLOWED_TOOL_NAMES,
                )
                step_record["error"] = reason
                journal.append(scrub("step %d %s" % (steps_used, reason), run_dir))
                steps.append(step_record)
                continue
            try:
                # start_index keeps evidence ids unique across the whole run:
                # each tool numbers from where the last one stopped.
                records = tools_pkg.dispatch(
                    name,
                    run_dir=run_dir,
                    start_index=len(evidence) + 1,
                    observed_at=step_record["at"],
                    **args
                )
            except policy.ToolRefused as exc:
                # Belt and braces: dispatch refuses again even though
                # is_allowed() said yes (e.g. a tool that is not READ_ONLY).
                refusals += 1
                tool_calls[-1]["allowed"] = False
                step_record["allowed"] = False
                step_record["error"] = str(exc)
                journal.append(scrub("step %d refused: %s" % (steps_used, exc), run_dir))
                steps.append(step_record)
                continue
            except Exception as exc:  # noqa: BLE001 -- bad args, missing file
                tool_errors += 1
                step_record["error"] = "%s: %s" % (type(exc).__name__, exc)
                journal.append(
                    scrub(
                        "step %d tool %s failed: %s"
                        % (steps_used, name, step_record["error"]),
                        run_dir,
                    )
                )
                steps.append(step_record)
                if tool_errors >= max_tool_errors:
                    stop_reason = "tool_error"
                    break
                continue
            # --- repeat suppression -------------------------------------
            #
            # In the preserved run the agent called read_deploys four times
            # in its first four steps, each time thinking "To start the
            # investigation...", and collected the same three deploy events
            # four times over. Fifty-nine of that run's 116 records were
            # byte-identical duplicates of earlier ones.
            #
            # The test is not "have you asked this before" but "would the
            # answer be any different", which is the honest form of the
            # question and the one the user asked for. The tools are
            # read-only and local, so asking again costs a few file reads;
            # we ask, compare digests, and only suppress when the answer is
            # genuinely unchanged. If it HAS changed, the new records are
            # kept -- a run folder that changed under us is a fact, not a
            # repeat.
            key = (name, canon.canonical_json(args))
            digest = _records_digest(records)
            previous = prior_calls.get(key)
            if previous is not None and previous["digest"] == digest:
                step_record["kind"] = "repeat_suppressed"
                step_record["repeat_of_step"] = previous["step"]
                step_record["evidence_added"] = []
                note = (
                    "step %d: you already ran %s with exactly these arguments "
                    "at step %d and the evidence has not changed (%d identical "
                    "records, %s). Running it again tells you nothing new. Do "
                    "something different: call another tool, call this one "
                    "with different arguments, conclude and cite what you have, "
                    "or abstain."
                    % (
                        steps_used,
                        name,
                        previous["step"],
                        len(previous["evidence_ids"]),
                        ", ".join(previous["evidence_ids"][:6])
                        + ("..." if len(previous["evidence_ids"]) > 6 else ""),
                    )
                )
                step_record["error"] = note
                journal.append(scrub(note, run_dir))
                steps.append(step_record)
                continue

            evidence.extend(records)
            prior_calls[key] = {
                "digest": digest,
                "step": steps_used,
                "evidence_ids": [r["evidence_id"] for r in records],
            }
            step_record["evidence_added"] = [r["evidence_id"] for r in records]
            journal.append(
                scrub(
                    "step %d %s returned %d records" % (steps_used, name, len(records)),
                    run_dir,
                )
            )
            steps.append(step_record)
            continue

        # --- the model proposes to stop -------------------------------------
        if isinstance(decision.get("conclude"), dict):
            conclusion = decision["conclude"]
            candidate_claims = _number_claims(conclusion.get("claims"))
            ok, why = supported(candidate_claims, evidence, min_evidence=min_evidence)
            step_record["kind"] = "conclude"
            step_record["accepted"] = ok
            if ok:
                claims = candidate_claims
                diagnosis = str(conclusion.get("diagnosis", "")).strip()
                proposed_action = conclusion.get("action")
                stop_reason = "supported"
                steps.append(step_record)
                break
            # Rejected. The model said it was done; the code says otherwise, so
            # the loop continues. This branch is rule 1 at the top of the file.
            step_record["error"] = "conclusion rejected: %s" % why
            journal.append(
                scrub(
                    "step %d conclusion REJECTED (%s); keep investigating"
                    % (steps_used, why),
                    run_dir,
                )
            )
            steps.append(step_record)
            continue

        if isinstance(decision.get("abstain"), dict):
            # Abstention is a legitimate answer (CONTRACT.md 5: "I don't know"
            # is correct on scenarios labelled answerable: false). It is the
            # agent declining, not the agent failing, so it is recorded as
            # insufficient_evidence and exits 1 (partial) rather than 0.
            step_record["kind"] = "abstain"
            step_record["reason"] = str(decision["abstain"].get("reason", ""))[:500]
            steps.append(step_record)
            stop_reason = "insufficient_evidence"
            break

        # Nothing usable this step: a note, a parse failure, an exhausted
        # transcript. Costs a step, keeps the run alive, lets a budget end it.
        step_record["kind"] = "noop"
        note = decision.get("note") or "no action in model reply"
        step_record["error"] = str(note)[:500]
        journal.append(scrub("step %d produced no action (%s)" % (steps_used, note), run_dir))
        steps.append(step_record)

    ended_at = now()
    exit_code = _exit_code(stop_reason, refusals)

    manifest = {
        "run_id": run_id,
        "scenario_id": scenario_id,
        "started_at": started_at,
        "ended_at": ended_at,
        "model_adapter": resolved_adapter,
        "runtime_model_calls": runtime_model_calls,
        "steps_used": steps_used,
        "step_budget": step_budget,
        "stop_reason": stop_reason,
        "tool_calls": tool_calls,
        "evidence_count": len(evidence),
        # The loop mints the proposal id and writes it into draft.json; the
        # GATE still builds and fingerprints the Proposal itself (CONTRACT.md
        # 3.4, C-002). A run that reached no supported conclusion has no draft
        # and therefore no proposal: null, never a made-up id.
        "proposal_id": DRAFT_PROPOSAL_ID if stop_reason == "supported" else None,
        "exit_code": exit_code,
    }
    assert tuple(manifest) == MANIFEST_KEYS, "RunManifest key order drifted"
    assert manifest["stop_reason"] in STOP_REASONS, "stop_reason outside CONTRACT 2.5"

    run_config = {
        "adapter_requested": adapter,
        "adapter_resolved": resolved_adapter,
        "strict": bool(strict),
        "prompt_version": prompt_version,
        "model_requested": model_config.get("model"),
        "num_ctx": model_config.get("num_ctx"),
        "num_predict": model_config.get("num_predict"),
        "temperature": model_config.get("temperature"),
        "seed": model_config.get("seed"),
        "input_token_ceiling": input_ceiling,
        "prompt_char_budget": prompt_char_budget,
        "chars_per_token_assumed": model_module.BUDGET_CHARS_PER_TOKEN,
        "chars_per_token_measured": model_module.MEASURED_CHARS_PER_TOKEN,
        "step_budget": step_budget,
        "time_budget_s": time_budget_s,
        "per_call_timeout_s": per_call_timeout_s,
        "min_evidence": min_evidence,
        "max_tool_errors": max_tool_errors,
        "model_errors": model_errors,
        # Which adapters actually SERVED text, counted. A run asked for
        # ollama that shows {"replay": 8} here is a replayed run wearing a
        # live label, and no reader should have to infer that.
        "served_by": _served_by_counts(steps),
        "degraded_steps": sum(
            1
            for s in steps
            if (s.get("telemetry") or {}).get("served_by") not in (None, resolved_adapter)
        ),
        "repeats_suppressed": sum(
            1 for s in steps if s.get("kind") == "repeat_suppressed"
        ),
        # The single question a reader of this run must be able to answer
        # without reading anything else: was any prompt in it silently cut?
        # True, False, or None for "nothing counted the tokens, so nobody
        # knows" -- which is NOT the same as False and must never be read
        # as it.
        "any_step_truncated": _any_truncated(steps),
        "any_step_over_budget": any(
            (s.get("telemetry") or {}).get("prompt_over_budget") for s in steps
        ),
    }

    if write:
        _write_run(
            evidence_root,
            run_id,
            manifest,
            evidence,
            claims,
            steps,
            diagnosis,
            proposed_action,
            run_dir=run_dir,
            snapshot_sources=snapshot_sources,
            run_config=run_config,
        )
    return manifest


def _served_by_counts(steps):
    """adapter -> how many steps it actually served."""
    counts = {}
    for step in steps:
        served = (step.get("telemetry") or {}).get("served_by")
        if served is None:
            continue
        counts[served] = counts.get(served, 0) + 1
    return counts


def _any_truncated(steps):
    """True / False / None over a run's steps.

    None is returned when NO step recorded a token count, because "we did not
    measure" and "we measured and it was fine" are different facts and the
    second one is the only one that licenses reporting the run as a result.
    A single truncated step makes the whole run True.
    """
    seen = False
    for step in steps:
        value = (step.get("telemetry") or {}).get("truncated")
        if value is None:
            continue
        seen = True
        if value:
            return True
    return False if seen else None


def make_clock():
    """An elapsed-seconds clock that does not stop when the machine sleeps.

    The loop's time budget used `time.monotonic` directly, which on this
    machine is 821 hours behind the wall clock because it does not advance
    across system sleep. A budget measured against a stopped clock is not a
    budget -- see agent/model.py's `elapsed_seconds` for the measurement and
    for the sleep log that explains the 2904-second step.

    Returns seconds since the moment it was created, so the loop's
    `clock() - started_clock` arithmetic is unchanged and an injected
    FakeClock still works exactly as before.
    """
    mono0, wall0 = time.monotonic(), time.time()

    def clock():
        return model_module.elapsed_seconds(mono0, wall0)

    return clock


def _records_digest(records):
    """A digest of WHAT a tool call returned, independent of the ids minted.

    Evidence ids are assigned from a running counter, so two identical calls
    produce records that differ in id and in nothing else. Hashing kind and
    content, and not the id, is what lets the loop tell "the same answer
    again" from "a different answer".
    """
    import hashlib

    payload = canon.canonical_json(
        [[r.get("kind"), r.get("content")] for r in records]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


#: The three verdicts CONTRACT.md 2.2 defines. The loop may write NONE of
#: them -- it exists here so the loop can assert it never does.
CITATION_VERDICTS = ("verified", "missing", "mismatched")


def _number_claims(raw):
    """Give every claim a contract-shaped id and the five keys of CONTRACT 2.2.

    BOTH VERDICT FIELDS ARE null, AND THE LOOP NEVER FILLS EITHER IN
    (docs/CONTRACT-CHANGES.md C-005).

      citation_status  set by the checker, in code (CONTRACT.md 2.2, 3.3)
      support_label    set by a human against a fixed rubric (2.2)

    This used to initialise citation_status to "missing", which was wrong in a
    way worth spelling out, because it is the exact failure this project
    exists to catch. "missing" is not a neutral placeholder -- it is one of
    the three verdicts in CITATION_VERDICTS. The loop was publishing a
    conclusion about evidence it had never checked, and it was WRONG: on
    evidence/runs/demo-integration every claim said "missing" while the
    checker, run on the same folder, returned "verified" for all four. The
    harness read the on-disk value and reported 0 of 4 citations valid for a
    run whose citations all resolve. A false number, produced by a
    placeholder, on its way into a graded evaluation.

    null is the honest value: it is distinguishable from all three verdicts
    and it means "nobody has checked this yet". Writing the keys with null --
    rather than omitting them -- still lets a reader tell "not checked" from
    "this producer does not know about the field".
    """
    out = []
    if not isinstance(raw, list):
        return out
    for i, claim in enumerate(raw, start=1):
        if not isinstance(claim, dict):
            continue
        cites = claim.get("cites") or []
        out.append(
            {
                "claim_id": claim.get("claim_id") or ("cl-%03d" % i),
                "text": str(claim.get("text", "")),
                "cites": [str(c) for c in cites] if isinstance(cites, list) else [],
                # Never a verdict. Not even one that looks defensible.
                "citation_status": None,
                "support_label": None,
            }
        )
    # Belt and braces: a future edit that reintroduces a verdict here fails
    # loudly at the point of the mistake rather than quietly on disk.
    for claim in out:
        assert claim["citation_status"] is None, "the loop must not set a verdict"
        assert claim["support_label"] is None, "the loop must not set support_label"
    return out


def _exit_code(stop_reason, refusals):
    """CONTRACT.md 3.5.

    A refusal dominates: if the agent reached for a denied tool at any point,
    the run exits 2 even if it went on to conclude. The refusal is the thing an
    operator most needs to notice, and burying it under a 0 would hide it.
    """
    if refusals:
        return policy.EXIT_REFUSED
    if stop_reason == "supported":
        return policy.EXIT_OK
    return policy.EXIT_PARTIAL


def _write_run(
    evidence_root,
    run_id,
    manifest,
    evidence,
    claims,
    steps,
    diagnosis,
    action,
    run_dir=None,
    snapshot_sources=True,
    run_config=None,
):
    """Write the run folder (docs/CONTRACT-CHANGES.md C-002).

    The loop owns exactly these files here:

        draft.json     what the gate turns into a Proposal
        claims.json    the Claim records (CONTRACT.md 2.2)
        evidence.json  the EvidenceRecord list (CONTRACT.md 2.1)
        steps.json     the per-step journal (this module's own audit trail)
        manifest.json  the RunManifest (CONTRACT.md 2.5)

    It must NOT write proposal.json or release.json: those belong to
    `gate show` and `gate release` (C-002). Everything lands under evidence/,
    as CONTRACT.md 7 requires.

    It also SNAPSHOTS the evidence sources it read -- logs/, traces/ and
    deploys/ -- into the same folder. See `_snapshot_sources` for why that is
    not optional.
    """
    folder = os.path.join(evidence_root, "runs", run_id)
    os.makedirs(folder, exist_ok=True)
    if snapshot_sources and run_dir:
        _snapshot_sources(run_dir, folder)
    _write_json(os.path.join(folder, MANIFEST_FILE), manifest)
    _write_json(os.path.join(folder, EVIDENCE_FILE), evidence)
    _write_json(os.path.join(folder, CLAIMS_FILE), claims)
    _write_json(os.path.join(folder, STEPS_FILE), steps)
    if run_config is not None:
        _write_json(os.path.join(folder, RUN_CONFIG_FILE), run_config)
    if manifest["proposal_id"] is not None:
        # C-002 fixes the contents and the reader. `claims` is a list of claim
        # IDS, not Claim records: the gate cross-references them against
        # claims.json (gate._cited_ids), so duplicating the records here would
        # create a second copy that could disagree with the first.
        _write_json(
            os.path.join(folder, DRAFT_FILE),
            {
                "proposal_id": manifest["proposal_id"],
                "diagnosis": diagnosis,
                "action": action,
                "claims": [c["claim_id"] for c in claims],
            },
        )
    return folder


#: The three source trees a run folder holds (CONTRACT.md 2.6).
SOURCE_DIRS = ("logs", "traces", "deploys")


def _snapshot_sources(run_dir, folder):
    """Copy logs/, traces/ and deploys/ into the run folder.

    WHY THIS IS NOT OPTIONAL. The checker and the gate re-resolve every
    locator relative to evidence/runs/<run_id>/ -- `checker.verify(claims,
    evidence, root=folder)`. A locator of {"file": "logs/api.log", "line": 7}
    therefore means "line 7 of logs/api.log *inside the run folder*". If the
    loop left the sources where the service wrote them, every citation in
    every run would resolve to nothing and the gate would refuse every
    proposal. CONTRACT.md 2.6 and 2.5 both describe this one folder, and
    CONTRACT.md 6 confirms it: change-demo "plants a change in a cited log
    line inside a copy of the run".

    So the run folder is the snapshot, and it is what every later claim is
    checked against. Note what this does and does not promise: C-003.2 says
    `evidence_version` hashes LIVE bytes rather than the frozen values in
    evidence.json, and that stays true -- "live" means the bytes in this
    folder now, which is exactly what change-demo edits. It does not mean the
    production service, which v1 never reads again after the run.

    Copies whole directories, not only the files that were cited: C-001's
    `world_version` hashes every deploy_id in deploys.json, so a partial copy
    would silently change it.
    """
    source = os.path.abspath(run_dir)
    target = os.path.abspath(folder)
    if source == target:
        # The run folder already IS the source. Copying it onto itself would
        # be a no-op at best and data loss at worst.
        return
    for name in SOURCE_DIRS:
        src = os.path.join(source, name)
        if not os.path.isdir(src):
            continue  # a scenario need not emit all three
        dst = os.path.join(target, name)
        os.makedirs(dst, exist_ok=True)
        for entry in sorted(os.listdir(src)):
            src_file = os.path.join(src, entry)
            if os.path.isfile(src_file):
                # copy2 preserves mtime, so a snapshot is comparable with the
                # original when somebody is working out what changed.
                shutil.copy2(src_file, os.path.join(dst, entry))


def _write_json(path, payload):
    # indent=2 + a trailing newline so these files diff cleanly in review;
    # no sort_keys, because CONTRACT.md 2 fixes key ORDER and sorting would
    # destroy it.
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
