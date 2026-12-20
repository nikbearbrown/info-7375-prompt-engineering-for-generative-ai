"""Write evidence/manifest.json: one entry per committed ledger and per committed evidence folder.

Usage, from the project folder:  python3 scripts/build_manifest.py [--out PATH]
Read-only except for the output file. Everything is taken from git and the files themselves:

- runs: every git-tracked ledger under out/ and evidence/ (path, labels, stop reason, calls,
  sha256, whether the hash chain verifies, the commit that added it).
- evidence_folders: every committed evidence folder (path, labels, each recorded step's command
  and exit code from command.txt / exit-code.txt, the ledgers inside it, the commit that added it).

Commands and exit codes exist only where a command.txt / exit-code.txt was saved next to the
run. The runs under out/ were not captured that way, so their command and exit code are null
with command_source "not recorded" and are not reconstructed here.
"""
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from readback.ledger import Ledger  # noqa: E402
from readback.report import labels as run_labels  # noqa: E402


def git(*args):
    return subprocess.run(["git"] + list(args), cwd=str(ROOT), capture_output=True, check=True).stdout.decode("utf-8")


def tracked():
    return sorted(p for p in git("ls-files", "-z").split("\0") if p)


def added_in(path):
    out = git("log", "--diff-filter=A", "--format=%h", "--", path).split()
    return out[-1] if out else None


def ledger_entry(rel):
    p = ROOT / rel
    entries = Ledger.read(p)
    types = [e["type"] for e in entries]
    stops = [e["payload"] for e in entries if e["type"] == "stop"]
    has_start = "run.start" in types
    label = run_labels(entries) if has_start else ["FIXTURE"]
    start = next((e["payload"] for e in entries if e["type"] == "run.start"), {})
    return {
        "path": rel,
        "run_id": entries[0]["run_id"] if entries else None,
        "labels": label,
        "label_source": "run.start" if has_start else "no run.start (guard probe ledger, fixture data only)",
        "provider": start.get("provider"),
        "stop_reason": stops[-1]["reason"] if stops else None,
        "calls": {"judge.call": types.count("judge.call"), "analyst.call": types.count("analyst.call"),
                  "calls_used_at_stop": stops[-1].get("calls_used") if stops else None},
        "events": len(entries),
        "ledger_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        "verifies": Ledger.verify(p),
        "added_in_commit": added_in(rel),
    }


def steps(folder, files):
    out = []
    for cmd in sorted(f for f in files if f.startswith(folder + "/") and f.endswith("/command.txt") or f == folder + "/command.txt"):
        d = cmd[: -len("/command.txt")]
        code = ROOT / d / "exit-code.txt"
        out.append({"step": d[len(folder):].lstrip("/") or ".",
                    "command": (ROOT / cmd).read_text(encoding="utf-8").strip(),
                    "exit_code": int(code.read_text().strip()) if code.exists() else None,
                    "stdout": d + "/stdout.txt" if (ROOT / d / "stdout.txt").exists() else None,
                    "stderr": d + "/stderr.txt" if (ROOT / d / "stderr.txt").exists() else None})
    return out


def main(argv):
    out_path = ROOT / "evidence" / "manifest.json"
    if "--out" in argv:
        out_path = Path(argv[argv.index("--out") + 1]).resolve()
    files = tracked()
    ledgers = [f for f in files if f.endswith("ledger.jsonl") and f.split("/")[0] in ("out", "evidence")]
    runs = []
    for rel in ledgers:
        e = ledger_entry(rel)
        if rel.startswith("out/"):
            e.update(command=None, exit_code=None, command_source="not recorded")
        runs.append(e)

    folders = ["evidence/controlled-failure", "evidence/fixture-check"]
    folders += sorted({"/".join(f.split("/")[:3]) for f in files if f.startswith("evidence/failure-cases/")})
    folders = [f for f in folders if any(x.startswith(f + "/") for x in files)]
    evidence = []
    for f in folders:
        inside = [r for r in runs if r["path"].startswith(f + "/")]
        labs = sorted({l for r in inside for l in r["labels"]}) or ["FIXTURE"]
        case = ROOT / f / "case.json"
        evidence.append({
            "path": f,
            "labels": labs,
            "steps": steps(f, files),
            "ledgers": [r["path"] for r in inside],
            "stop_reasons": {r["path"]: r["stop_reason"] for r in inside},
            "all_ledgers_verify": all(r["verifies"] for r in inside),
            "case_json": (f + "/case.json") if case.exists() else None,
            "added_in_commit": added_in(f),
        })
    for r in runs:
        if r["path"].startswith("evidence/"):
            folder = next((f["path"] for f in evidence if r["path"].startswith(f["path"] + "/")), None)
            r["evidence_folder"] = folder

    manifest = {
        "generated_by": "Claude Code",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generated_at_commit": git("rev-parse", "--short", "HEAD").strip(),
        "generator": "scripts/build_manifest.py",
        "scope": "git-tracked ledgers under out/ and evidence/, and committed evidence folders; untracked files are not listed",
        "runs": runs,
        "evidence_folders": evidence,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    bad = [r["path"] for r in runs if not r["verifies"]]
    print("wrote %s: %d ledgers (%d fail verification), %d evidence folders" % (
        out_path.relative_to(ROOT).as_posix() if ROOT in out_path.parents else out_path, len(runs), len(bad), len(evidence)))
    for b in bad:
        print("FAILS VERIFICATION: %s" % b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
