"""Shared fixtures for the gate and loop tests. All data is synthetic (fictional airline, fictional people).
Every approval in these tests is made by a fixture reviewer id, not a person."""
from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

NOW = datetime(2026, 12, 20, 15, 0, tzinfo=timezone.utc)
REVIEWER = "sup-ana"          # synthetic supervisor id on the allowlist

POLICIES = [
    {"topic": "refund request", "version": "RFD-2026-01", "effective": "2026-01-15",
     "relation": "within", "amount": 90, "unit": "days", "anchor": "purchase",
     "line": "Refunds can be requested within 90 days of purchase."},
    {"topic": "bereavement fare", "version": "BRV-2026-03", "effective": "2026-03-01",
     "relation": "before", "amount": 0, "unit": "days", "anchor": "travel",
     "line": "Bereavement fares must be requested before travel. They cannot be claimed after the trip."},
]

TICKETS = {
    "T1": {"booking_date": "2026-11-02", "travel_date": "2027-01-08", "fare_type": "Economy Flex",
           "booking_changed": False, "customer_name": "Rhea Castellan", "customer_email": "rhea.c@example.test",
           "payment_card_last4": "4417"},
    "T2": {"booking_date": "2026-10-20", "travel_date": "2026-12-28", "fare_type": "Economy Basic",
           "booking_changed": False, "customer_name": "Omar Lindqvist", "customer_email": "omar.l@example.test",
           "payment_card_last4": "9021"},
}

RIGHT = "You can request a refund within 90 days of buying your ticket."
WRONG = "You can claim the bereavement fare after your trip."


def claim(topic, relation, amount, unit, anchor, quote, negated=False):
    """Extraction contract since D8.5 step 3 ('Negation in the quote means the claim must be marked negated')."""
    return {"topic": topic, "relation": relation, "amount": amount, "unit": unit, "anchor": anchor,
            "source_quote": quote, "negated": negated}


RIGHT_CLAIMS = [claim("refund request", "within", 90, "days", "purchase",
                      "You can request a refund within 90 days of buying your ticket")]   # whole promise (D8.5 step 2)
WRONG_CLAIMS = [claim("bereavement fare", "after", 0, "days", "travel", "You can claim the bereavement fare after your trip")]


class FakeExtract:
    """Stands in for Claude in offline tests. Returns canned JSON text per draft; records every call.
    `script` maps a draft to a list of outputs used in order (str = model text, Exception = raised)."""
    def __init__(self, script):
        self.script = {k: list(v) for k, v in script.items()}
        self.calls = []

    def __call__(self, draft):
        self.calls.append(draft)
        out = self.script[draft].pop(0) if len(self.script[draft]) > 1 else self.script[draft][0]
        if isinstance(out, Exception):
            raise out
        return out


def as_text(claims):
    return json.dumps({"claims": claims})


def make_root(reviewers=(REVIEWER,), policies=POLICIES, tickets=TICKETS, operators=(REVIEWER,), run_config=None):
    root = Path(tempfile.mkdtemp(prefix="srcchk-"))
    (root / "config").mkdir()
    (root / "config/reviewers.json").write_text(json.dumps({"reviewers": list(reviewers)}))
    (root / "config/operators.json").write_text(json.dumps({"operators": list(operators)}))
    if run_config is not None:
        (root / "config/run.json").write_text(json.dumps(run_config))
    (root / "data").mkdir()
    (root / "data/policies.json").write_text(json.dumps(policies))
    (root / "data/tickets.json").write_text(json.dumps(tickets))
    return root


def restart_note(rule, cause="extraction API key had expired", **over):
    """The five things D8.4 says a person must write before a restart."""
    n = {"rule_fired": rule, "looked_at": "state/log.jsonl stop event and the last 3 check records",
         "cause": cause, "changed": "nothing", "why_safe": "the cause is fixed and the next run is watched"}
    n.update(over)
    return n


def tag(i):
    """A draft suffix with no digits and no English words, so D8.5's coverage scan flags nothing in it."""
    return "Ref " + "".join("qwrtzpsdgh"[int(d)] for d in str(i)) + "."
