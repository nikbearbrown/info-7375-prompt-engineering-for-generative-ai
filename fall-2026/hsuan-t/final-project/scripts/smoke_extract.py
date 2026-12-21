"""One real `claude -p` call on one SEEDED posting, to show the F4 line works end to end before any
real posting is sent (R29: no Claude run on the labeled postings before the held-out split).

Why a script: the evidence must say exactly what was sent and what came back, with the date
(honesty rule: any Claude response shown is one we actually got). Writes
evidence/f4-smoke-<stamp>.json with the posting, the raw reply, the parsed extraction, the
quote-check result and the decide verdict.

Run (needs Claude Code installed and logged in):  python3 scripts/smoke_extract.py
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.claude import cli                          # noqa: E402
from agent.common.posting import Posting              # noqa: E402
from agent.decide import decide                       # noqa: E402
from agent.extract import parse_reply, system_prompt, user_message   # noqa: E402
from agent.extraction import ExtractionError          # noqa: E402
from agent.quote_check import bad_quotes              # noqa: E402

# SEEDED: hand-written for this test. Built to be tricky: a Preferred list that looks required,
# "one of" languages, and sponsorship refused without the word "sponsor".
SEEDED = Posting(id="seeded-smoke-1", title="Software Engineer, Payments Platform",
                 location="Seattle, WA",
                 content=("<p>About the role</p><p>You will build and run the services that move money "
                          "for our merchants.</p><h3>What you'll need</h3><ul>"
                          "<li>3+ years of experience building backend services</li>"
                          "<li>Proficiency in one of Java, Go or Kotlin</li>"
                          "<li>Experience with PostgreSQL and Kafka</li></ul>"
                          "<h3>Nice to have</h3><ul><li>Experience with Scala, Haskell and Elixir</li></ul>"
                          "<p>Candidates must be able to work in the US without employer support now "
                          "or in the future.</p>"
                          "<p>The base pay range for this role is $140,000 - $180,000 per year.</p>"))


def main() -> None:
    profile = json.loads((ROOT / "personas" / "aarav-patel.profile.json").read_text())
    resume = json.loads((ROOT / "personas" / "aarav-patel.resume.json").read_text())
    skills = [k for s in resume["skills"] for k in s["keywords"]]
    aliases = json.loads((ROOT / "data" / "skill_aliases.json").read_text())

    ask = cli.make_ask()
    when = datetime.now(timezone.utc)
    reply = ask(system_prompt(), user_message(SEEDED))
    record = {"label": "SEEDED", "when_utc": when.isoformat(timespec="seconds"),
              "command": cli.command("claude", "<prompts/extract_system.md>"),
              "posting": {"id": SEEDED.id, "title": SEEDED.title, "location": SEEDED.location, "content": SEEDED.content},
              "reply_text": reply.text, "stop_reason": reply.stop_reason, "meta": reply.meta}
    try:
        e = parse_reply(reply.text)
        record["extraction"] = e
        record["bad_quotes"] = bad_quotes(e, SEEDED.content)
        v = decide(SEEDED, e, profile, skills, aliases)
        record["verdict"] = {"label": v.label, "step": v.step, "missing": list(v.missing), "reason": v.reason}
    except ExtractionError as err:
        record["extraction_error"] = str(err)
    out = ROOT / "evidence" / f"f4-smoke-{when.strftime('%Y-%m-%dT%H%M%SZ')}.json"
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    print(out.relative_to(ROOT))
    print(json.dumps(record.get("verdict") or record.get("extraction_error"), ensure_ascii=False))


if __name__ == "__main__":
    main()
