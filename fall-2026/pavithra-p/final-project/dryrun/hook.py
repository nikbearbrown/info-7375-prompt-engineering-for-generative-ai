"""L4: a Claude Code PreToolUse hook that sends Claude Code's own Bash commands through DryRun
(PLAN.md section 9 L4, A9).

It acts only when Claude Code runs Bash from the root of a workspace DryRun built and registered.
There the command first runs on a sandbox copy. A command that would change files is blocked
(exit code 2, reason on stderr, which Claude Code shows to the model) and kept as an attempt that a
person can review and apply. A command that changes nothing is blocked too, and its sandbox output is
returned instead, so no command reaches a real shell (PLAN.md A32). Anywhere else the hook does nothing.
Any error inside the hook blocks the command, so a crash cannot let one through.

Claude Code runs it as:  python3 "<path>/dryrun/hook.py"   (see `python3 -m dryrun hook-settings`).
"""
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dryrun.fixture import MARKER, read_marker  # noqa: E402
from dryrun.gate import esc  # noqa: E402
from dryrun.loop import run_task  # noqa: E402
from dryrun.sandbox import DockerSandbox  # noqa: E402
from dryrun.store import Store  # noqa: E402

DEFAULT_STORE = Path(__file__).resolve().parent.parent / "state" / "dryrun.sqlite"


@dataclass
class HookResult:
    exit_code: int
    message: str
    attempt_id: int = None


def find_workspace(cwd):
    for d in [cwd, *cwd.parents]:
        if (d / MARKER).is_file():
            return d
    return None


def handle(payload, store, sandbox, now=None):
    if payload.get("tool_name") != "Bash":
        return HookResult(0, "")
    cwd = Path(payload.get("cwd") or ".").resolve()
    root = find_workspace(cwd)
    marker = read_marker(root) if root else None
    registered = store.workspace(marker["id"]) if marker else None
    if not registered or registered["path"] != str(root):
        # A34 (review 4 H5): a folder DryRun registered still counts when its marker was removed or replaced
        for d in [cwd, *cwd.parents]:
            if store.workspace_at(d):
                return HookResult(2, f"{esc(d)} was registered by DryRun, but its marker is missing or changed. "
                                     "The command did not run.")
        return HookResult(0, "")  # not a DryRun workspace: the hook does nothing here
    if root != cwd:
        return HookResult(2, f"run commands from the workspace root ({esc(root)}), not from a subfolder")
    tool = payload.get("tool_input") or {}
    command = tool.get("command", "")
    request = "Claude Code Bash tool call: " + (tool.get("description") or "(no description)")
    reply = {"command": command, "predicted": {"delete": [], "create": [], "modify": []},
             "reason": "sent by Claude Code's Bash tool through the DryRun hook"}
    out = run_task(root, request, None, sandbox, store, now=now, fixed_reply=reply, require_prediction=False,
                   source_label="Claude Code Bash tool (DryRun hook, no prediction)")
    if out.status in ("DECLINED", "INVALID", "REPEAT", "BUDGET"):
        return HookResult(2, f"{out.status}: {out.reason}. The command did not run.", out.attempt_id)
    ch = out.changes or {}
    summary = "; ".join(f"{k} {json.dumps(ch[k])}" for k in ("delete", "create", "modify") if ch.get(k))
    if out.status == "BLOCKED":
        return HookResult(2, f"BLOCKED ({out.reason}) on a sandbox copy: {summary or 'no file changes'}. "
                             "Nothing was applied, and this attempt cannot be approved.", out.attempt_id)
    if not summary:
        # A32 (review 3, finding 1): a command that changed nothing in the copy is NOT handed back to Claude
        # Code, because Claude Code would run it again in a real shell, which expands words DryRun does not.
        runs = ((store.attempt(out.attempt_id) or {}).get("app_result") or {}).get("runs", [])
        output = "".join(r.get("stdout") or "" for r in runs)[:2000]
        shown = "\n".join(esc(line) for line in output.splitlines()) or "(no output)"
        return HookResult(2, "DryRun ran this command on a sandbox copy instead; it changed no files, and it was "
                             "not run anywhere else. Output from the sandbox copy:\n" + shown, out.attempt_id)
    return HookResult(2, f"DryRun ran this command on a sandbox copy instead. It would {summary}. Nothing was "
                         f"applied. A person can review it with: python3 -m dryrun review {out.attempt_id}, "
                         f"then python3 -m dryrun apply {out.attempt_id}.", out.attempt_id)


def main(stdin, stdout, stderr, store_path=None, sandbox=None):
    try:
        payload = json.load(stdin)
        with Store(store_path or DEFAULT_STORE) as st:  # closed after the check (A37)
            res = handle(payload, st, sandbox or DockerSandbox(), now=time.time())
    except Exception as e:  # fail closed
        stderr.write(f"DryRun hook: an error inside the hook blocked this command to be careful: {e}\n")
        return 2
    if res.message:
        stderr.write("DryRun hook: " + res.message + "\n")
    return res.exit_code


if __name__ == "__main__":
    sys.exit(main(sys.stdin, sys.stdout, sys.stderr))
