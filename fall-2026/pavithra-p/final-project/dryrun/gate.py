"""The human gate: render what the person sees, bind the decision to it, apply by replaying the
approved diff, and check the result independently (PLAN.md section 4, A1, A2, A3, A7, A18)."""
import hashlib
import json
import shlex
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from dryrun import policy
from dryrun.contract import Contract
from dryrun.loop import Budget, run_task
from dryrun.snapshot import manifest_hash, snapshot
from dryrun.verify import compare_trees, tree_hash

EXPIRY_SECONDS = 30 * 60
DECISIONS = ("approve", "refuse", "defer")
LISTS = ("delete", "create", "modify")


def esc(text):
    """Show text as written, except that every character Python does not count as printable (C0 and C1
    controls, DEL, format and bidirectional characters, separators other than a space, unassigned code
    points) becomes an escape, and a backslash is doubled, so a file name cannot rewrite or reorder the
    screen and cannot fake an escape. Quotes are shown as written (PLAN.md A32)."""
    out = []
    for ch in str(text):
        if ch == "\\":
            out.append("\\\\")
        elif ch.isprintable():
            out.append(ch)
        elif ord(ch) < 0x100:
            out.append(f"\\x{ord(ch):02x}")
        elif ord(ch) < 0x10000:
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(f"\\U{ord(ch):08x}")
    return "".join(out)


def _content_note(after_copy, rel):
    """Size and SHA-256 of a created or modified file in the sandbox copy, so the screen says what will be
    written, not only where (PLAN.md A33)."""
    if not after_copy:
        return ""
    p = Path(after_copy) / rel
    if p.is_symlink() or not p.is_file():
        return ""
    data = p.read_bytes()
    return f" ({len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()[:12]})"


def copy_changed(a):
    """True if the sandbox copy is not what the run left (PLAN.md A34, review 4 C1). An attempt recorded before
    A34 has no run-time hash; if it is READY it counts as changed, so it cannot be approved."""
    after = a.get("after_copy")
    if not after:
        return False
    stored = a.get("after_tree_hash")
    if stored is None:
        return a.get("status") == "READY"
    return not Path(after).exists() or tree_hash(after) != stored


def render_screen(store, attempt_id):
    a = store.attempt(attempt_id)
    pred = a.get("predicted") or {k: [] for k in LISTS}
    act = a.get("changes") or {k: [] for k in LISTS}
    contract = a.get("contract")
    lines = [
        f"DryRun review, attempt {attempt_id}" + (f" (revises attempt {a['revises']})" if a.get("revises") else ""),
        f"Workspace: {esc(a['workspace'])}",
        "Scope: tracked = files and folders in this synthetic workspace only. Anything else (network, other",
        "folders, processes, the host) is not modeled. Results come from a BusyBox sandbox copy, not this Mac.",
        f"Request: {esc(a['request'])}",
        "Command(s): " + " ; then ".join(esc(c) for c in a.get("commands", [])),
        f"Model: {esc((a.get('model_request') or {}).get('model'))}",
        f"Status: {a['status']} ({esc((a.get('claim') or {}).get('reason', ''))})",
    ]
    if contract:
        problems = (a.get("claim") or {}).get("contract_problems") or []
        lines.append(f"Contract (case {contract.get('case_id')}, op {contract['op']}): " +
                     ("matched" if not problems else "NOT matched: " + "; ".join(esc(p) for p in problems)))
    elif "NO_PREDICTION" in (a.get("findings") or []):
        lines.append("Contract: none, and no prediction either, so nothing was compared and intent was not checked.")
    else:
        lines.append("Contract: none. DryRun compared the command with its own prediction only; intent was not checked.")
    if "NO_PREDICTION" in (a.get("findings") or []):
        lines.append("Prediction: none. This came from Claude Code's Bash tool through the DryRun hook, which sends "
                     "no prediction; only the sandbox result below was observed.")
    if copy_changed(a):
        lines.append("WARNING: the sandbox copy changed after the run, so the checks above no longer describe it. "
                     "It cannot be approved; run the request again.")
    after = a.get("after_copy")
    for k in LISTS:
        paths = sorted(set(pred[k]) | set(act[k]))
        lines.append(f"{k}: predicted {len(pred[k])}, actual {len(act[k])}")
        for p in paths:
            mark = "both" if p in pred[k] and p in act[k] else ("predicted only" if p in pred[k] else "actual only")
            lines.append(f"  [{mark:>14}] {esc(p)}" + (_content_note(after, p) if k != "delete" and p in act[k] else ""))
    for r in (a.get("app_result") or {}).get("runs", []):
        lines.append(f"exit {r['exit_code']}: {esc(shlex.join(r['argv']))}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def bound_values(store, attempt_id):
    a = store.attempt(attempt_id)
    after = a.get("after_copy")
    return {
        "attempt_id": attempt_id,
        "workspace_id": a.get("workspace_id"),
        "before_hash": a.get("before_hash"),
        "contract": a.get("contract") or "none",
        "diff": a.get("changes"),
        "after_hash": tree_hash(after) if after and Path(after).exists() else None,  # verify's own hash (A33)
        "image": a.get("image"),
        "policy_version": a.get("policy_version"),
    }


def fingerprint(screen, bound):
    return hashlib.sha256(screen + json.dumps(bound, sort_keys=True).encode("utf-8")).hexdigest()


@dataclass
class DecisionRecord:
    decision_id: int
    decision: str
    fingerprint: str


@dataclass
class ApplyResult:
    status: str
    verify_differences: list = field(default_factory=list)
    detail: str = ""


def decide(store, attempt_id, decision, now=None, shown=None):
    now = time.time() if now is None else now
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}, not {decision!r}")
    a = store.attempt(attempt_id)
    if decision == "approve" and a["status"] != "READY":
        raise PermissionError(f"attempt {attempt_id} is {a['status']}; only a READY attempt can be approved")
    if decision == "approve" and copy_changed(a):  # A34 (review 4 C1)
        raise PermissionError("the sandbox copy changed after the run; it cannot be approved")
    screen = render_screen(store, attempt_id)
    if shown is not None and bytes(shown) != screen:
        # A32 (review 3, finding 18): the decision is bound to the bytes the person was shown.
        raise PermissionError("the screen changed after it was shown; run review again")
    bound = bound_values(store, attempt_id)
    fp = fingerprint(screen, bound)
    did = store.add_decision(attempt_id, decision, fp, screen, bound, a.get("image"), a.get("policy_version"), now)
    return DecisionRecord(did, decision, fp)


def _remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def _replay(ws, changes, after_copy):
    """Make the real workspace change exactly as the sandbox copy did. The command is never run."""
    ws, after_copy = Path(ws), Path(after_copy)
    for p in sorted(changes["delete"], key=lambda s: s.count("/"), reverse=True):
        target = ws / p
        if target.is_symlink() or target.exists():
            _remove(target)
    for p in sorted(changes["create"] + changes["modify"], key=lambda s: s.count("/")):
        src, dst = after_copy / p, ws / p
        if dst.is_symlink() or (dst.exists() and not dst.is_dir()):
            dst.unlink()
        if src.is_symlink():
            dst.symlink_to(src.readlink())
        elif src.is_dir():
            dst.mkdir(exist_ok=True)
            shutil.copystat(src, dst)
        else:
            shutil.copy2(src, dst)


def _restore(ws, backup):
    ws, backup = Path(ws), Path(backup)
    for child in list(ws.iterdir()):
        _remove(child)
    for child in backup.iterdir():
        if child.is_symlink():
            (ws / child.name).symlink_to(child.readlink())
        elif child.is_dir():
            shutil.copytree(child, ws / child.name, symlinks=True)
        else:
            shutil.copy2(child, ws / child.name)


def _roll_back(store, attempt_id, d, ws, backup, now, detail, why, differences=None):
    """Put the backup back and record what happened. If the restore or its check fails, say so."""
    try:
        _restore(ws, backup)
        left = compare_trees(ws, backup)
    except Exception as e:  # A34: never report a rollback that did not happen
        left = [f"the restore or its check failed: {type(e).__name__}: {e}"]
    status = "ROLLED_BACK" if not left else "ROLLBACK_INCOMPLETE"
    store.add_apply(attempt_id, d["id"], status, {**detail, "after_restore": left}, now)
    return ApplyResult(status, differences if differences else left,
                       why + ("; backup restored" if not left else "; the backup could not be fully restored"))


def apply_attempt(store, attempt_id, workspace, now=None):
    now = time.time() if now is None else now
    d = store.latest_decision(attempt_id)
    if not d or d["decision"] != "approve":
        return ApplyResult("NOT_APPROVED", detail="no approve decision for this attempt")
    if d["used"] is not None:
        return ApplyResult("USED", detail="this approval was already used")
    if now - d["created"] > EXPIRY_SECONDS:
        return ApplyResult("EXPIRED", detail=f"approved more than {EXPIRY_SECONDS // 60} minutes ago")
    a = store.attempt(attempt_id)
    ws = Path(workspace).resolve()
    if str(ws) != a["workspace"]:
        return ApplyResult("NOT_APPROVED", detail="this approval was for a different workspace")
    if a.get("policy_version") != policy.VERSION:  # A32 (review 3, finding 18)
        store.add_apply(attempt_id, d["id"], "POLICY_CHANGED", {}, now)
        return ApplyResult("POLICY_CHANGED", detail=f"the attempt ran under policy {a.get('policy_version')}; "
                                                    f"the policy is now {policy.VERSION}")
    if fingerprint(render_screen(store, attempt_id), bound_values(store, attempt_id)) != d["fingerprint"]:
        store.add_apply(attempt_id, d["id"], "FINGERPRINT_CHANGED", {}, now)
        return ApplyResult("FINGERPRINT_CHANGED", detail="what would be applied is not what was approved")
    if manifest_hash(snapshot(ws)) != a["before_hash"]:
        store.add_apply(attempt_id, d["id"], "STALE", {}, now)
        return ApplyResult("STALE", detail="the workspace changed after the review")
    backup = store.dir / "backups" / f"attempt-{attempt_id}"
    if backup.exists():
        shutil.rmtree(backup)
    shutil.copytree(ws, backup, symlinks=True)
    store.mark_used(d["id"], now)
    try:
        _replay(ws, a["changes"], a["after_copy"])
    except Exception as e:  # A33 (review 3, finding 13): an error part-way through is rolled back too
        return _roll_back(store, attempt_id, d, ws, backup, now, {"error": f"{type(e).__name__}: {e}"},
                          f"the replay failed ({type(e).__name__}: {e})")
    try:
        differences = compare_trees(ws, a["after_copy"])
    except Exception as e:  # A34 (review 4 C2): an error in the check itself is rolled back too
        return _roll_back(store, attempt_id, d, ws, backup, now, {"error": f"check: {type(e).__name__}: {e}"},
                          f"the separate check failed ({type(e).__name__}: {e})")
    if differences:
        return _roll_back(store, attempt_id, d, ws, backup, now, {"differences": differences},
                          "the result differed from the approved change", differences)
    store.add_apply(attempt_id, d["id"], "APPLIED_VERIFIED", {"differences": []}, now)
    return ApplyResult("APPLIED_VERIFIED", [], "applied; the independent check found the workspace equal to the approved copy")


def revise(store, attempt_id, workspace, command=None, predicted=None, note=None, model=None, sandbox=None,
           now=None, budget=None):
    """A person's recovery step for a blocked attempt (GATE.md section 4, PLAN.md A1)."""
    a = store.attempt(attempt_id)
    if a["status"] == "READY":
        raise ValueError("a READY attempt goes to review, not to revise")
    contract = Contract.from_dict(a.get("contract"))
    fixed = None
    if command is not None:
        cmd = command if isinstance(command, (str, list)) else str(command)
        fixed = {"command": cmd, "predicted": predicted or {k: [] for k in LISTS},
                 "reason": "written by a person: " + (note or "")}
    elif model is None:
        raise ValueError("revise needs a command written by a person, or a model and a note")
    return run_task(workspace, a["request"], model, sandbox, store, now=now, budget=budget or Budget(),
                    contract=contract, revises=attempt_id, fixed_reply=fixed, review_note=note)
