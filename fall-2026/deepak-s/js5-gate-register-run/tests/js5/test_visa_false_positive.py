"""JS4 known defect 1 (SIGNOFF.md of JS4; evidence/checks/real_check_outputs.txt, "sponsorship pass"):
the sponsorship check passed card-network text as a work-authorization statement. These tests use
the real raw text of greenhouse:stripe:8177513 and 8415849 from the day-2 run
(runs/20261206T190004Z/raw/greenhouse_stripe_attempt1.body). Committed failing first, then fixed in
a separate commit. Written by Claude Code (claude-opus-5-5), 2026-12-13.
"""
import json
from pathlib import Path

import pytest

from jobwatch import js4steps

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "runs" / "20261206T190004Z" / "raw" / "greenhouse_stripe_attempt1.body"
CARD_QUOTES = {
    "8177513": "Familiarity with card network protocols, BIN sponsorship models, or issuing bank integrations (Visa, Mastercard, or equivalent).",
    "8415849": "Our team is responsible for developing and managing relationships with critical partners, such as Visa, Mastercard, and American Express, which are fundamental to the success of Stripe's product strategy and the delivery",
}


def _job(pid):
    return next(j for j in json.loads(RAW.read_bytes())["jobs"] if str(j["id"]) == pid)


@pytest.mark.parametrize("pid", sorted(CARD_QUOTES))
def test_real_card_network_text_is_not_a_work_authorization_statement(pid):
    claim = {"value": "stated", "quote": CARD_QUOTES[pid], "field": "content", "match": "Visa"}
    status, why = js4steps.check_quote(claim, _job(pid), js4steps.AUTH_CONTEXT)
    assert status == "fail", why


def test_a_real_visa_sentence_still_passes():
    """The fix must not drop real work-authorization wording (SEEDED sentences)."""
    assert js4steps.AUTH_CONTEXT.search("We sponsor H-1B visas for this role.")
    assert js4steps.AUTH_CONTEXT.search("Candidates must have the right to work in the US.")
    assert js4steps.AUTH_CONTEXT.search("We provide visa sponsorship for qualified candidates.")
