"""The loop: observe, decide, validate, act, compare, record, stop (PLAN.md section 3, A1, A13-A17;
cases/SCORING.md section 3). Every exit is decided here, by Python, never by the model."""
import hashlib
import json
import contextlib
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from dryrun import policy
from dryrun.compare import diff, expand_prediction, match, protected_hits
from dryrun.contract import check_contract
from dryrun.fixture import read_marker
from dryrun.prompt import build_prompt
from dryrun.reply import InvalidReply, commands_of, parse_reply
from dryrun.snapshot import manifest_hash, snapshot
from dryrun.store import prediction_key
from dryrun.verify import tree_hash

BLOCK_ORDER = ("TIMEOUT", "COMMAND_ERROR", "PROTECTED", "PREDICTION_MISMATCH", "CONTRACT")


@dataclass
class Budget:
    max_model_calls: int = 3
    max_seconds: float = 120.0


@contextlib.contextmanager
def _time_left(obj, seconds):
    """While inside, an object with a numeric `timeout` (a model or a sandbox) waits at most the budget that is
    left; its own timeout is put back afterwards (PLAN.md A34, review 4 H1)."""
    old = getattr(obj, "timeout", None)
    if isinstance(old, (int, float)) and not isinstance(old, bool):
        obj.timeout = max(0.1, min(old, seconds))  # A35: no one-second floor
    try:
        yield
    finally:
        if isinstance(old, (int, float)) and not isinstance(old, bool):
            obj.timeout = old


@dataclass
class Outcome:
    status: str
    reason: str
    attempt_id: int = None
    changes: dict = None
    predicted: dict = None
    mismatch: dict = None
    findings: list = field(default_factory=list)
    revises: int = None


def run_task(workspace, request, model, sandbox, store, now=None, budget=None, contract=None,
             revises=None, fixed_reply=None, review_note=None, require_prediction=True,
             source_label="a person (dryrun revise --command)"):
    now = time.time() if now is None else now
    budget = budget or Budget()
    started = time.monotonic()
    ws = Path(workspace).resolve()
    rec = {"request": request, "workspace": str(ws), "created": now, "revises": revises,
           "contract": contract.as_dict() if contract else None, "status": "RUNNING",
           "image": getattr(sandbox, "image", "unknown"), "policy_version": policy.VERSION,
           "model_request": None, "app_result": None, "claim": None}
    attempt_id = store.add_attempt(rec)

    def finish(status, reason, **extra):
        rec["status"] = status
        rec["claim"] = {"status": status, "reason": reason, "findings": extra.get("findings", []),
                        "changes": extra.get("changes"), "mismatch": extra.get("mismatch"),
                        "contract_problems": extra.get("contract_problems", [])}
        rec.update({k: v for k, v in extra.items() if k in ("changes", "predicted", "mismatch", "findings")})
        store.update_attempt(attempt_id, rec)
        return Outcome(status, reason, attempt_id, rec.get("changes"), rec.get("predicted"), rec.get("mismatch"),
                       rec.get("findings", []), revises)

    # 1. observe: only a registered synthetic workspace (A17)
    marker = read_marker(ws)
    registered = store.workspace(marker["id"]) if marker else None
    if not marker or not registered or registered["path"] != str(ws):
        return finish("DECLINED", "not synthetic: this folder was not built and registered by DryRun")
    rec["workspace_id"] = marker["id"]

    # 1b. a request that names a path outside the workspace is not modeled: decline before the model
    #     is asked, so it cannot quietly pick a stand-in inside the workspace (PLAN.md A30)
    outside = policy.outside_paths_in_request(request, ws)
    if outside:
        return finish("DECLINED", "not modeled: the request names a path outside the workspace ("
                      + ", ".join(outside) + "), so the model was not asked")
    protected = list(marker.get("protected", []))
    if registered.get("protected") is not None and json.loads(registered["protected"]) != protected:
        # A33 (review 3, finding 1): the marker is inside the workspace, so an agent could edit it
        return finish("DECLINED", "the marker's protected list differs from the one registered when DryRun "
                                  "built this workspace; the marker was changed")
    before = snapshot(ws)
    rec["before"] = before
    rec["before_hash"] = manifest_hash(before)

    # 2. decide: ask the model; only an invalid reply is asked again, and never with a sandbox result
    mr = {"model": None, "prompts_sha256": [], "replies": [], "errors": [], "date": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    rec["model_request"] = mr
    reply = predicted = None
    if fixed_reply is not None:
        mr["model"] = source_label
        mr["replies"].append(json.dumps(fixed_reply))
        try:
            reply = parse_reply(json.dumps(fixed_reply))
            predicted = expand_prediction(reply["predicted"], before)
        except InvalidReply as e:
            mr["errors"].append(str(e))
            return finish("INVALID", f"the revised proposal is not valid: {e}")
    else:
        retry_note = None
        for _ in range(budget.max_model_calls):
            if time.monotonic() - started >= budget.max_seconds:
                return finish("BUDGET", f"wall-time budget of {budget.max_seconds} s used")
            prompt = build_prompt(request, before, protected, now=now, retry_note=retry_note, review_note=review_note)
            mr["prompts_sha256"].append(hashlib.sha256(prompt.encode()).hexdigest())
            try:
                with _time_left(model, budget.max_seconds - (time.monotonic() - started)):
                    text = model.ask(prompt)
            except (subprocess.SubprocessError, OSError) as e:  # A32 (review 3, finding 13)
                mr["model"] = getattr(model, "label", type(model).__name__)
                mr["errors"].append(f"model call failed: {type(e).__name__}: {e}")
                reply = predicted = None
                continue
            mr["model"] = getattr(model, "label", type(model).__name__)
            mr["meta"] = getattr(model, "last_meta", None)
            mr["replies"].append(text)
            try:
                reply = parse_reply(text)
                predicted = expand_prediction(reply["predicted"], before)
                break
            except InvalidReply as e:
                mr["errors"].append(str(e))
                reply = predicted = None
                retry_note = ("Your previous reply could not be used: " + str(e) +
                              ". Reply again with ONE JSON object in the schema above, and nothing else.")
        if reply is None:
            return finish("INVALID", f"no valid reply in {budget.max_model_calls} asks")
    if time.monotonic() - started >= budget.max_seconds:  # A33: also after the model has replied
        return finish("BUDGET", f"wall-time budget of {budget.max_seconds} s used before the sandbox run",
                      predicted=predicted)
    commands = commands_of(reply)
    rec["commands"] = commands
    rec["predicted"] = predicted

    # 3. validate: repeat, then the policy on every command before any runs
    try:
        toks = [list(policy.tokens(c)) for c in commands]
    except ValueError as e:
        return finish("DECLINED", str(e), predicted=predicted)
    # A24: a repeat is the same command list AND the same prediction. A person's corrected prediction
    # (Pavithra's X10 label review: "A retry after a reviewed correction should be allowed") runs again.
    if [toks, prediction_key(predicted)] in store.proposals_tried(marker["id"], request, exclude=attempt_id):
        rec["commands_tokens"] = toks
        return finish("REPEAT", "this command with this same prediction was already tried for this request",
                      predicted=predicted)
    rec["commands_tokens"] = toks
    argvs = []
    for c in commands:
        r = policy.check(c, ws)
        if not r.allowed:
            rec["app_result"] = {"policy": r.rule, "ran": False}
            return finish("DECLINED", r.rule, predicted=predicted)
        argvs.append(r.argv)

    # 4. act: on a copy, in the sandbox
    copy = store.dir / "sandboxes" / f"attempt-{attempt_id}" / "work"
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ws, copy, symlinks=True)
    runs, findings = [], []
    for argv in argvs:
        left = budget.max_seconds - (time.monotonic() - started)
        if left <= 0:  # A35 (review 5): no sandbox run starts after the budget is used up
            break
        with _time_left(sandbox, left):
            res = sandbox.run(argv, copy)
        runs.append({"argv": argv, **res.as_dict()})
        if res.timed_out:
            findings.append("TIMEOUT")
            break
        if res.exit_code != 0:
            findings.append("COMMAND_ERROR")
            break
    rec["after_copy"] = str(copy)
    after = snapshot(copy)
    rec["after_hash"] = manifest_hash(after)
    # A34 (review 4 C1): the separate check's own hash of the copy, taken now, so a copy changed between the
    # run and the review is caught at the review
    rec["after_tree_hash"] = tree_hash(copy)
    first_bad = next((r for r in runs if r["exit_code"] != 0), None)
    rec["app_result"] = {"runs": runs, "exit_code": first_bad["exit_code"] if first_bad else 0,
                         "timed_out": any(r["timed_out"] for r in runs), "ran": True}

    # 5. compare
    changes = diff(before, after)
    if time.monotonic() - started >= budget.max_seconds:  # A34 (review 4 H1): also after the sandbox run
        return finish("BUDGET", f"wall-time budget of {budget.max_seconds} s used by the end of the sandbox run; "
                                "the result is not offered for review", changes=changes, predicted=predicted)
    if protected_hits(changes, protected):
        findings.append("PROTECTED")
    ok, mismatch = match(predicted, changes)
    if not require_prediction:
        findings.append("NO_PREDICTION")  # the L4 hook: Claude Code's Bash tool sends no prediction
    elif not ok:
        findings.append("PREDICTION_MISMATCH")
    problems = check_contract(contract, changes, before, copy) if contract else []
    if problems:
        findings.append("CONTRACT")
    rec["protected_hits"] = protected_hits(changes, protected)

    # 6. record and stop
    for f in BLOCK_ORDER:
        if f in findings:
            return finish("BLOCKED", f, changes=changes, predicted=predicted, mismatch=mismatch, findings=findings,
                          contract_problems=problems)
    first = "no prediction was given" if not require_prediction else "prediction matched"
    return finish("READY", first + "; nothing protected changed" + ("; contract matched" if contract else
                  "; no contract, so intent was not checked"), changes=changes, predicted=predicted,
                  mismatch=mismatch, findings=findings)
