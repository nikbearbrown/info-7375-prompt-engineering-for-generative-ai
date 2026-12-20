"""Print the raw evidence behind five JS4 results so I can check them by eye.

Why this exists: the sign-off's "How" asks which checks were done by hand. The scripts and tests
recount everything, but a person should still look at the raw bytes behind the results the
documents lean on most. This prints each one next to what the check concluded, so the hand
check is reading the source, not the agent's summary of it.
Usage: python reports/js4_hand_check.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from job_agent.judges.words import strip_html  # noqa: E402

LIVE = ROOT / "runs" / "js4-2026-12-06T183700Z"


def said(claim_id: str) -> str:
    """What the check really concluded, read from the run's checks.json (not typed by hand), so
    the comparison is raw bytes vs the check's own output."""
    data = json.loads((LIVE / "checks.json").read_text())
    rows = data if isinstance(data, list) else data["checks"]
    row = next(r for r in rows if r["claim_id"] == claim_id)
    return f"{row['status']} ({row.get('reason')})"


def job(board: str, posting_id: str) -> dict:
    return next(j for j in json.loads((LIVE / "raw" / f"{board}.json").read_text())["jobs"]
                if str(j["id"]) == posting_id)


def snippet(text: str, needle: str, width: int = 90) -> str:
    flat = " ".join(strip_html(text).split())
    i = flat.lower().find(needle.lower())
    return flat[max(0, i - width): i + len(needle) + width] if i >= 0 else "(not found)"


def main() -> None:
    gone = json.loads((LIVE / "detail" / "stripe-5601879.json").read_text())
    print("1. Fresh is not true: memory said Stripe 5601879 (Data Scientist) was listed on 11-08.")
    print("   Check said:", said("greenhouse:stripe:5601879/still_live"))
    print("   Raw detail response today:", gone["status"], gone["body"])
    in_list = any(j["id"] == 5601879 for j in json.loads((LIVE / "raw" / "stripe.json").read_text())["jobs"])
    print("   Is 5601879 in today's Stripe list?", in_list)

    control = json.loads((LIVE / "detail" / "stripe-5416444.json").read_text())
    print("\n2. Control: Stripe 5416444. Check said:", said("greenhouse:stripe:5416444/still_live"))
    print("   Raw detail response:", control["status"], "id in body:", json.loads(control["body"]).get("id"))

    pay = job("stripe", "8421452")
    print("\n3. Pay, Stripe 8421452. Check said:", said("greenhouse:stripe:8421452/pay"), "Raw text:")
    print("  ", snippet(pay["content"], "Salary"))

    remote = job("openai", "26cfb873-f30a-4a13-b7b6-52833ea48ec9")
    print("\n4. Remote, OpenAI 26cfb873. Check said:", said("ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9/remote"), "Raw fields:")
    print("   workplaceType =", repr(remote.get("workplaceType")), " isRemote =", repr(remote.get("isRemote")))

    citizen = next(j for j in json.loads((LIVE / "raw" / "openai.json").read_text())["jobs"]
                   if "U.S. citizens" in strip_html(j.get("descriptionHtml") or ""))
    print(f"\n5. Work authorization: JS4 phrase list hit in '{citizen['title']}'. Raw text:")
    print("  ", snippet(citizen["descriptionHtml"], "U.S. citizens"))


if __name__ == "__main__":
    main()
