"""D4 (audit, 2026-12-12): the one-posting fingerprint demonstration APPROVAL.md promised
("I will show this with one posting changed"), run in a SANDBOX copy. Nothing in the real folder changes.

What it does, offline:
  1. Builds a temporary SANDBOX root with copies of memory/memory.json (v8), the r7 run's raw meta files,
     decision d-2026-12-12-02 (approved by Nishant U) and approved/outcomes.jsonl (so the refusal of
     faire:8623235002 applies, as it does in the real folder). No approved/*.md is copied, so the
     decision is unused there.
  2. Control: rebuilds the batch exactly as `apply` does and shows its fingerprint equals the recorded one.
     It does NOT run apply on the unchanged copy (that would write an approved file).
  3. SANDBOX EDIT: changes ONE field of ONE posting in the sandbox memory: the title of
     greenhouse:faire:8396231002 gets " [SANDBOX EDIT]" appended. Nothing else changes.
  4. Rebuilds: the same 8 keys, a different fingerprint; shows which field differs.
  5. Runs `python -m agent5 apply --decision d-2026-12-12-02 --root <sandbox>` and shows the gate's refusal.
  6. Deletes the sandbox.

    python runs/2026-12-12-d4-sandbox/demo.py > runs/2026-12-12-d4-sandbox/output.json
"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent5 import attention, cli, gate, proposal as proposal_mod  # noqa: E402

DECISION = "d-2026-12-12-02"
KEY = "greenhouse:faire:8396231002"
NOW = "2026-12-13T12:00:00+00:00"        # fixed, before the decision's expiry (2026-12-14T15:34:29Z)


def rebuild(sandbox, decision):
    run = proposal_mod.run_info(sandbox / "runs" / decision["run_id"])
    memory = json.loads((sandbox / "memory" / "memory.json").read_text(encoding="utf-8"))
    return attention.batch(proposal_mod.build(memory, run, datetime.fromisoformat(decision["created_at"]),
                                              refusals=gate.read_outcomes(sandbox)), decision["budget"])


def main():
    out = {"label": "SANDBOX demonstration (CONSTRUCTED edit of one field in a copy of memory v8)",
           "decision": DECISION, "edited_key": KEY, "edited_field": "title", "now": NOW}
    sandbox = Path(tempfile.mkdtemp(prefix="js5-d4-sandbox-"))
    try:
        decision_path = ROOT / "approved" / "decisions" / f"{DECISION}.json"
        decision = json.loads(decision_path.read_text(encoding="utf-8"))
        (sandbox / "memory").mkdir()
        shutil.copy2(ROOT / "memory" / "memory.json", sandbox / "memory" / "memory.json")
        for meta in (ROOT / "runs" / decision["run_id"]).glob("W-*/raw/*.meta.json"):
            dest = sandbox / meta.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(meta, dest)
        (sandbox / "approved" / "decisions").mkdir(parents=True)
        shutil.copy2(decision_path, sandbox / "approved" / "decisions" / decision_path.name)
        shutil.copy2(ROOT / "approved" / "outcomes.jsonl", sandbox / "approved" / "outcomes.jsonl")
        out["sandbox_contents"] = sorted(p.relative_to(sandbox).as_posix() for p in sandbox.rglob("*") if p.is_file())

        before = rebuild(sandbox, decision)
        out["recorded_fingerprint"] = decision["fingerprint"]
        out["control_fresh_fingerprint"] = gate.fingerprint(before)
        out["control_matches"] = out["control_fresh_fingerprint"] == decision["fingerprint"]

        mem_path = sandbox / "memory" / "memory.json"
        mem = json.loads(mem_path.read_text(encoding="utf-8"))
        old_title = mem["postings"][KEY]["title"]
        mem["postings"][KEY]["title"] = old_title + " [SANDBOX EDIT]"
        mem_path.write_text(json.dumps(mem, ensure_ascii=False), encoding="utf-8")
        out["edit"] = {"before": old_title, "after": mem["postings"][KEY]["title"]}

        after = rebuild(sandbox, decision)
        out["edited_fresh_fingerprint"] = gate.fingerprint(after)
        out["same_keys"] = [e["key"] for e in before["entries"]] == [e["key"] for e in after["entries"]]
        out["fields_that_differ"] = sorted(
            f"{a['key']}.{f}" for a, b in zip(before["entries"], after["entries"])
            for f in set(a) | set(b) if a.get(f) != b.get(f))

        buf = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(buf):
            try:
                cli.main(["--root", str(sandbox), "apply", "--decision", DECISION, "--now", NOW])
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
        out["apply_command"] = f"python -m agent5 --root <sandbox> apply --decision {DECISION} --now {NOW}"
        out["apply_exit_code"] = code
        out["apply_output"] = json.loads(buf.getvalue())
        out["approved_file_written_in_sandbox"] = (sandbox / "approved" / f"{DECISION}.md").exists()
        out["sandbox_outcomes_log"] = gate.read_outcomes(sandbox)
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)
    out["sandbox_deleted"] = not sandbox.exists()
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
