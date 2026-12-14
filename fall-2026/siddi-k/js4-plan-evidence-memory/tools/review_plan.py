"""PLAN.md review by a fresh Claude session (Siddi's choice of reviewer, 2026-12-06).

One `claude -p` call, in a new empty temp directory, built-in tools off, no session persistence: it sees only
prompts/review_plan_v1.md filled with the committed PLAN.md, never this conversation. Saves the prompt, argv and
the raw stdout unmodified under evidence/review/<stamp>/. Usage: CLAUDE_BIN=... python tools/review_plan.py"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import claude_cli, policy  # noqa: E402


def main() -> int:
    plan = policy.check_read("PLAN.md").read_text(encoding="utf-8")
    commit = subprocess.run(["git", "log", "-1", "--format=%H", "--", "PLAN.md"], capture_output=True, text=True,
                            cwd=policy.ROOT).stdout.strip()
    template = policy.check_read("prompts/review_plan_v1.md").read_text(encoding="utf-8")
    prompt = template.split("---", 2)[2].lstrip("\n").replace("{{plan}}", plan)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = f"evidence/review/{stamp}"
    argv, stdout, stderr, code = claude_cli.run(prompt, [], output_format="json")
    policy.write_bytes(f"{out}/prompt.txt", prompt.encode("utf-8"))
    policy.write_bytes(f"{out}/claude-stdout.json", stdout)
    policy.write_bytes(f"{out}/meta.json", (json.dumps({
        "argv": ["claude", *argv[1:]], "model": claude_cli.MODEL, "plan_commit": commit, "exit_code": code,
        "stderr": stderr[:500], "started_utc": stamp}, indent=2) + "\n").encode("utf-8"))
    result, why = claude_cli.envelope_result(stdout)
    if result is None:
        print(f"review failed: {why}\n{stdout[:400]!r}")
        return 1
    policy.write_bytes(f"{out}/review.md", (result + "\n").encode("utf-8"))
    sys.stdout.buffer.write((result + "\n").encode("utf-8"))
    sys.stdout.flush()
    print(f"\nwrote {out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
