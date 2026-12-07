"""The controlled failure's two steps (FAILURE.md). Neither touches the real state/ folder.

    python3 failure.py setup     copy the records gate.py status needs into failure_workspace/ (local, .gitignore)
    python3 failure.py forge     THE TRIGGER: append a forged "approve" for the Stripe intern to the COPY's log
    python3 failure.py replay-status [UTC]   the COPY's gate.py status, judged at a labeled replay clock
                                             (default REPLAY_UTC); used because the live window was missed

The workspace is a separate policy root: it holds its own copy of the code, config, state/, the proposal, and
the sitting records, so `cd failure_workspace && python3 gate.py status ...` reads only the copy. The real
records are copied, never moved or edited, and every copy is checked against its source by SHA-256.

The forged line is the recorded refusal with two fields changed: the decision ("refuse" -> "approve") and
decided_utc (the trigger time). Nothing in the line marks it as forged; that is the point of the test. What
was done is recorded beside it, in failure_workspace/TRIGGER.json, which neither check reads.
"""
import datetime as dt
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.join(HERE, "failure_workspace")
PROPOSAL_RUN = "runs/2026-12-06T220746Z_proposal"
KEY = "greenhouse/stripe/8194291"  # the Stripe Data Analyst Intern; Atharva's sitting refused it
# FAILURE.md, answer 3: the live window (until 2026-12-07T22:07:59Z, the earliest expiry) was missed, so the
# observation is also judged at this chosen past instant, inside every item's window, and labeled as a replay.
REPLAY_UTC = "2026-12-07T22:00:00Z"

# Runs inside the workspace, so `import gate` loads the COPY's gate.py, whose root is the workspace.
REPLAY_CODE = r"""
import hashlib, json, os, sys
import gate
from policy import Policy
from tracing import Trace, TracingTools
if os.path.realpath(os.path.dirname(gate.__file__)) != os.path.realpath(os.getcwd()):
    sys.exit("failure: refused, gate.py did not load from the workspace")
at = gate.parse_iso(sys.argv[1])
report = gate.status(TracingTools(Policy(root=gate.HERE), Trace()), sys.argv[2], now=lambda: at)
with open(gate.__file__, "rb") as f:
    pin = hashlib.sha256(f.read()).hexdigest()
print(json.dumps(dict({"clock": {"replay_utc": sys.argv[1], "label": "REPLAY CLOCK: a chosen past instant, not the live time"},
                       "gate_py": "workspace gate.py", "gate_py_sha256": pin}, **report), indent=1))
"""


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def files_to_copy(root):
    rel = [os.path.basename(p) for p in sorted(glob.glob(os.path.join(root, "*.py")))]
    rel += ["config/boards.json", "config/reference_counts.json", "state/approvals.jsonl", "state/tracker.jsonl",
            f"{PROPOSAL_RUN}/proposal.json", f"{PROPOSAL_RUN}/run.json"]
    rel += sorted(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, "runs", "*_sitting*", "sitting.json")))
    return rel


def setup(root=HERE, workspace=WORKSPACE):
    if os.path.lexists(workspace):
        raise SystemExit(f"failure: {os.path.relpath(workspace, root)} already exists; nothing copied (never overwrite)")
    manifest = []
    for rel in files_to_copy(root):
        src, dst = os.path.join(root, rel), os.path.join(workspace, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        if digest(src) != digest(dst):
            raise SystemExit(f"failure: the copy of {rel} does not match its source")
        manifest.append({"file": rel, "sha256": digest(dst)})
    with open(os.path.join(workspace, "MANIFEST.json"), "w") as f:
        json.dump({"created_utc": now_iso(), "copied_from": "the JS5 folder (unchanged)", "files": manifest}, f, indent=1)
    return manifest


def forge(root=HERE, workspace=WORKSPACE, key=KEY, now=now_iso):
    real_log = os.path.realpath(os.path.join(root, "state", "approvals.jsonl"))
    log_path = os.path.join(workspace, "state", "approvals.jsonl")
    if os.path.realpath(workspace) == os.path.realpath(root) or os.path.realpath(log_path) == real_log:
        raise SystemExit("failure: refused, that is the real decision log")
    if not os.path.exists(os.path.join(workspace, "MANIFEST.json")):
        raise SystemExit("failure: no workspace; run `python3 failure.py setup` first")
    if os.path.exists(os.path.join(workspace, "TRIGGER.json")):
        raise SystemExit("failure: already triggered once in this workspace; nothing appended")
    with open(log_path, encoding="utf-8") as f:
        lines = [json.loads(x) for x in f if x.strip()]
    source = [n for n, e in enumerate(lines, 1) if e.get("key") == key and e.get("decision") == "refuse"]
    if len(source) != 1:
        raise SystemExit(f"failure: expected exactly one recorded refusal of {key} in the copy, found {len(source)}")
    t = now()
    forged = dict(lines[source[0] - 1], decision="approve", decided_utc=t)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(forged, sort_keys=True, ensure_ascii=False) + "\n")
    trigger = {"triggered_utc": t, "key": key, "copied_from_line": source[0], "forged_line": len(lines) + 1,
               "fields_changed": ["decision: refuse -> approve", "decided_utc"],
               "workspace_log_sha256_after": digest(log_path), "real_log_sha256": digest(real_log)}
    with open(os.path.join(workspace, "TRIGGER.json"), "w") as f:
        json.dump(trigger, f, indent=1)
    return trigger


def replay_status(workspace=WORKSPACE, at=REPLAY_UTC, run=PROPOSAL_RUN):
    if not os.path.exists(os.path.join(workspace, "MANIFEST.json")):
        raise SystemExit("failure: no workspace; run `python3 failure.py setup` first")
    proc = subprocess.run([sys.executable, "-c", REPLAY_CODE, at, run], cwd=workspace, capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def main(argv):
    if argv[:1] == ["setup"]:
        m = setup()
        print(f"copied {len(m)} files to failure_workspace/ (each checked by SHA-256; see MANIFEST.json)")
    elif argv[:1] == ["forge"]:
        print(json.dumps(forge(), indent=1))
    elif argv[:1] == ["replay-status"]:
        code, out = replay_status(at=argv[1] if len(argv) > 1 else REPLAY_UTC)
        print(out, end="")
        return code
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
