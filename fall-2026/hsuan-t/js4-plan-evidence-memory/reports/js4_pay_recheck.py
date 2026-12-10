"""Re-run only the pay check on one saved posting, with the pattern from before and after the fix.

Why this exists: the live run of 2026-12-06 reported Stripe 8421452's pay claim as
"insufficient" because the check's pattern missed "$193,149.00". The run's own files are kept
as they were; this script shows, from the same raw file, what the old and the fixed pattern find.
Usage: python reports/js4_pay_recheck.py runs/js4-2026-12-06T183700Z/raw/stripe.json 8421452
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from job_agent.js4.checks import PAY_RANGE as FIXED  # noqa: E402
from job_agent.judges.words import strip_html  # noqa: E402

OLD_DOLLARS = r"([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)"
OLD = re.compile(rf"\$\s*{OLD_DOLLARS}\s*(?:[-–—]|\bto\b)\s*\$?\s*{OLD_DOLLARS}(?![0-9,])", re.IGNORECASE)


def main(raw_path: str, posting_id: str) -> None:
    jobs = json.load(open(raw_path))["jobs"]
    job = next(j for j in jobs if str(j["id"]) == posting_id)
    text = " ".join(strip_html(job["content"]).split())
    for name, pattern in (("old pattern", OLD), ("fixed pattern", FIXED)):
        found = [m.group() for m in pattern.finditer(text)]
        print(f"{name}: {found if found else 'no range found -> insufficient'}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
