"""Triggers the controlled failure in failure/PREMORTEM.md on purpose, and records the recovery.

Why it exists: the brief gives nothing for a failure that is only described (R33). This script
makes the predicted failure happen for real: a real `claude -p` reply on a SEEDED posting, with
one PLANTED corruption (a bent years quote), then shows the independent quote check catching it,
a counterfactual with the check switched off (what would happen without it), and a clean rerun.

Run (from the final-project folder):
  python3 failure/trigger.py planted     -> failure/evidence/01-planted.json + .txt
  python3 failure/trigger.py recovery    -> failure/evidence/02-recovery.json + .txt
Each mode makes one real `claude -p` call (D20).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import agent.decide as decide_module                     # noqa: E402
from agent.boards import greenhouse                      # noqa: E402
from agent.claude.cli import make_ask                    # noqa: E402
from agent.claude.reply import Reply                     # noqa: E402
from agent.extract import extract                        # noqa: E402

OUT = ROOT / "failure" / "evidence"
POSTING_ID = 9001
# The planted corruption: the JD says "2+ years ...", this says 6+. Chosen because it flips the
# verdict (6 > 2 + 2) while the reply stays valid JSON in the right shape: a silent failure.
PLANTED_YEARS = {"years": 6, "quote": "6+ years of experience building backend services in Python"}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_inputs():
    posting = next(p for p in greenhouse.parse((ROOT / "data/seeded/stripe.json").read_bytes()) if p.id == POSTING_ID)
    profile = json.loads((ROOT / "personas/aarav-patel.profile.json").read_text())
    resume = json.loads((ROOT / "personas/aarav-patel.resume.json").read_text())
    aliases = json.loads((ROOT / "data/skill_aliases.json").read_text())
    return posting, profile, [k for s in resume["skills"] for k in s["keywords"]], aliases


def recording_ask(real_ask, log: dict, plant: bool):
    """Wraps the real Claude line: keeps Claude's raw reply, and in planted mode rewrites one field
    of it before the rules see it. The raw reply is saved unchanged, so the corruption is visible."""
    def ask(system: str, user: str) -> Reply:
        log["claude_called_at"] = now()
        reply = real_ask(system, user)
        log["claude_raw_reply"] = reply.text
        log["claude_meta"] = reply.meta
        if not plant:
            return reply
        e = json.loads(reply.text.strip().removeprefix("```json").removesuffix("```"))
        e["years_required"] = PLANTED_YEARS
        log["planted_change"] = {"field": "years_required", "new_value": PLANTED_YEARS}
        return Reply(json.dumps(e), reply.stop_reason, reply.meta)
    return ask


def verdict_dict(v) -> dict:
    return {"label": v.label, "step": v.step, "missing": list(v.missing), "reason": v.reason}


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("planted", "recovery"):
        raise SystemExit("usage: python3 failure/trigger.py planted|recovery")
    posting, profile, skills, aliases = load_inputs()
    log = {"label": "PLANTED" if mode == "planted" else "SEEDED (recovery rerun)",
           "mode": mode, "started_at": now(), "posting": f"data/seeded/stripe.json id {POSTING_ID}",
           "posting_title": posting.title}
    extraction = extract(posting, recording_ask(make_ask(), log, plant=(mode == "planted")))
    log["extraction_seen_by_rules"] = extraction

    # With the check on: the real decide(), which runs the quote check before any rule.
    log["bad_quotes"] = decide_module.bad_quotes(extraction, posting.content)
    log["verdict_with_check"] = verdict_dict(decide_module.decide(posting, extraction, profile, skills, aliases))

    if mode == "planted":
        # Counterfactual, clearly labeled: the same input with the check switched off, to show
        # what the failure would do if nothing caught it. The module is restored right after.
        original = decide_module.bad_quotes
        decide_module.bad_quotes = lambda e, c: []
        try:
            v = decide_module.decide(posting, extraction, profile, skills, aliases)
        finally:
            decide_module.bad_quotes = original
        log["COUNTERFACTUAL_verdict_with_check_switched_off"] = verdict_dict(v)
    log["finished_at"] = now()

    name = "01-planted" if mode == "planted" else "02-recovery"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n")
    lines = [f"{log['label']}  {log['started_at']}  {log['posting']} ({posting.title})",
             f"bad quotes found by the check: {log['bad_quotes'] or 'none'}",
             f"verdict with the quote check ON: {log['verdict_with_check']['label']}"
             f" (step {log['verdict_with_check']['step']}) - {log['verdict_with_check']['reason']}"]
    if mode == "planted":
        c = log["COUNTERFACTUAL_verdict_with_check_switched_off"]
        lines.append(f"COUNTERFACTUAL, check switched OFF: {c['label']} (step {c['step']}) - {c['reason']}")
    (OUT / f"{name}.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
