"""The independent review for packet/09-audit-note.md §4: a fresh Claude session reads the packet and looks for what
is wrong. Brought over from JS5's scripts/run_review.py.

    python -B scripts/run_review.py

The reviewer sees only the files in FILES, never the session that built SponsorScout. Packet 09 and 10 are left
out, so Akshit's prediction and reflection can't steer it. It runs through the same tool-less `claude -p` as
SponsorScout (no tools, no session persistence, customizations off), so it cannot open a link or run code: it judges
what the documents say. Its prompt and exact input are written before it runs; its reply is saved unchanged.
Everything goes under out/review/ (CONTRACT §6: scripts write only under out/).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sponsorscout import llm, util  # noqa: E402

FILES = ["README.md", "SOURCES.md", "CONTRACT.md", "DECISIONS.md", "tests/CASES.md",
         "experiments/CONTROLLED_FAILURE.md",
         *[f"packet/{n}" for n in ("01-brief.md", "02-data-boundary.md", "03-action-surface-map.md", "04-plan.md",
                                   "05-gates.md", "06-premortem.md", "07-evidence.md", "08-artifact.md")],
         "out/eval/live-3/report.md"]
TIMEOUT = 900

SYSTEM = """You audit a student's final-project packet for a job-search agent, SponsorScout, before it is submitted. Your job is to find what is wrong, missing, or claimed without support, not to approve it.

For each finding, give:
## Finding N: <one-line title>
- Where: <file and section>
- What is wrong: <one or two sentences, specific>
- Evidence: <quote the exact words from the documents that show it>
- Severity: high / medium / low

Look especially for: claims the records do not support; numbers that disagree between documents; an evaluation that could not have said no, or a conclusion stronger than its sample; a gate or check that the evidence shows was not exercised on real data; decisions presented as the student's that read as someone else's; privacy or terms-of-use problems; anything a reader would need that is missing. Give at most 10 findings, most serious first. You cannot open links, read code or run anything; judge only what the documents below say, and say so where that limits you."""


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    out_root = ROOT / "out"
    stamp = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    msg = "THE PACKET AND THE DOCUMENTS IT CITES:\n\n" + "\n\n".join(
        f"===== FILE: {f} =====\n{(ROOT / f).read_text(encoding='utf-8')}" for f in FILES)
    d = out_root / "review"
    util.write_bytes(d / "reviewer_system_prompt.md", (SYSTEM + "\n").encode("utf-8"), out_root)
    util.write_bytes(d / f"reviewer_input_{stamp}.md", msg.encode("utf-8"), out_root)
    asked_at = f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}"
    r = llm.live_runner(SYSTEM, msg, TIMEOUT)
    rec = {**r, "asked_at": asked_at, "model": llm.MODEL, "files_given": FILES,
           "system_sha256": util.sha256_text(SYSTEM), "input_sha256": util.sha256_text(msg)}
    util.write_bytes(d / f"claude_review_{stamp}.json",
                     (json.dumps(rec, indent=1, ensure_ascii=False) + "\n").encode("utf-8"), out_root)
    util.write_bytes(d / f"claude_review_{stamp}.md",
                     ((r.get("raw_text") or f"CALL FAILED: {r.get('call_error')}") + "\n").encode("utf-8"), out_root)
    print(f"out/review/claude_review_{stamp}.md  (error {r.get('call_error')})")
    print(r.get("raw_text") or "")
    return 0 if r.get("raw_text") else 1


if __name__ == "__main__":
    sys.exit(main())
