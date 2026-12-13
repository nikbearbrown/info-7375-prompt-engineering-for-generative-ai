"""The audit review: a fresh Claude session reads the packet and looks for what is wrong.

    python -B scripts/run_review.py
The reviewer sees only the files listed in FILES (the packet and the documents it cites), never this session.
It gets no tools, so it cannot open a link: it judges what the documents say. Its prompt and the exact input are
saved before it runs; its reply is saved unchanged as review/claude_review_<stamp>.md.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent5.claude import ask_claude  # noqa: E402

FILES = ["README.md", "APPROVAL.md", "REGISTER.md", "CONTROLLED_FAILURE.md", "claims/GRAPH.md",
         *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "packet").glob("[0-9][0-9]-*.md")), "packet/LINKS.md"]

SYSTEM = """You audit a student's packet for a small job-search agent before it is submitted. Your job is to find what is wrong, missing, or claimed without support, not to approve it.

For each finding, give:
## Finding N: <one-line title>
- Where: <file and section>
- What is wrong: <one or two sentences, specific>
- Evidence: <quote the exact words from the documents that show it>
- Severity: high / medium / low

Look especially for: claims the records do not support; a gate rule that the evidence shows was not exercised on real data; places where two documents disagree; decisions presented as the student's that read as someone else's; anything a reader would need that is missing. Give at most 10 findings, most serious first. You cannot open links or run code; judge only what the documents below say, and say so where that limits you."""


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    stamp = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    msg = "THE PACKET AND THE DOCUMENTS IT CITES:\n\n" + "\n\n".join(
        f"===== FILE: {f} =====\n{(ROOT / f).read_text(encoding='utf-8')}" for f in FILES)
    out = ROOT / "review"
    out.mkdir(exist_ok=True)
    (out / "reviewer_system_prompt.md").write_text(SYSTEM + "\n", encoding="utf-8")
    (out / f"reviewer_input_{stamp}.md").write_text(msg, encoding="utf-8")
    r = ask_claude(SYSTEM, msg)
    (out / f"claude_review_{stamp}.json").write_text(json.dumps({**r, "files_given": FILES}, indent=1, ensure_ascii=False) + "\n",
                                                    encoding="utf-8")
    (out / f"claude_review_{stamp}.md").write_text((r.get("raw_text") or f"CALL FAILED: {r.get('call_error')}") + "\n",
                                                  encoding="utf-8")
    print(f"review/claude_review_{stamp}.md  (session {r.get('session_id')}, error {r.get('call_error')})")
    print(r.get("raw_text") or "")
    return 0 if r.get("raw_text") else 1


if __name__ == "__main__":
    sys.exit(main())
