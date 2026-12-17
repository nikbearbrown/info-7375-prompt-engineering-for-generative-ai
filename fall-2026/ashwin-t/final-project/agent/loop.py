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

#: The proposal id the loop mints for a supported run.
#:
#: A run produces at most one draft, and evidence/runs/<run_id>/ namespaces it,
#: so a fixed id is unambiguous *within* a run -- and gate.show falls back to
#: this same literal when a draft omits the field, so the two modules agree.
#: Across runs the id is not unique; `run_id` is the real namespace, and
#: gate._latest_approval filters on run_id for exactly that reason.
DRAFT_PROPOSAL_ID = "pr-0001"

DEFAULT_STEP_BUDGET = 12
DEFAULT_TIME_BUDGET_S = 60.0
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

def build_prompt(evidence, journal, step, step_budget, inventory=None):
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
    lines += [
        '  {"thought": "why I am concluding", "conclude": {',
        '     "diagnosis": "one sentence naming the cause",',
        '     "claims": [{"text": "one assertion", "cites": ["%s"]}],' % cite,
        '     "action": {"name": "revert_deploy", "target": "an id you have seen",',
        '                "params": {}}}}',
        '  {"thought": "why I cannot tell", "abstain": {"reason": "what is missing"}}',
        "",
        "Every claim must cite evidence_ids you have actually been shown, from",
        "the list below. A conclusion whose citations do not check out is",
        "rejected and you keep investigating. Abstain if the evidence does not",
        "identify a cause.",
        "",
        "Evidence collected so far (%d records):" % len(evidence),
    ]
    if not evidence:
        lines.append("  (none yet)")
    for record in evidence:
        content = record["content"]
        if len(content) > 400:
            content = content[:400] + "...[truncated for the prompt]"
        lines.append(
            "  %s %s %s %s"
            % (
                record["evidence_id"],
                record["kind"],
                json.dumps(record["locator"], sort_keys=True),
                content,
            )
        )
    lines += ["", "Journal:"]
    for entry in journal[-6:]:
        lines.append("  - " + entry)
    return "\n".join(lines)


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
    evidence_root="evidence",
    min_evidence=DEFAULT_MIN_EVIDENCE,
    max_tool_errors=DEFAULT_MAX_TOOL_ERRORS,
    clock=None,
    now=None,
    write=True,
    snapshot_sources=True,
):
    """Investigate one run folder and return its RunManifest dict.

    run_dir       the service run folder described in CONTRACT.md 2.6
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
    clock = clock or time.monotonic
    now = now or tools_pkg.utc_now_iso

    # The manifest must say which adapter RAN. Resolve once, up front, so that
    # a missing key is visible in the manifest even if no call is ever made.
    resolved_adapter, degrade_reason = model_module.resolve_adapter(adapter)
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

    started_clock = clock()
    while True:
        # --- stop checks happen BEFORE the step is spent -------------------
        if clock() - started_clock >= time_budget_s:
            stop_reason = "time_budget"
            break
        if steps_used >= step_budget:
            stop_reason = "step_budget"
            break

        steps_used += 1
        step_record = {"step": steps_used, "at": now()}

        # --- observe -------------------------------------------------------
        prompt = build_prompt(
            evidence, journal, steps_used, step_budget, inventory=inventory
        )

        # --- decide --------------------------------------------------------
        reply = model_module.complete(
            prompt,
            adapter=adapter,
            transcript=transcript,
            transcript_dir=transcript_dir,
        )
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
            evidence.extend(records)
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
        )
    return manifest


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
