"""Human gate (CONTRACT.md section 6). STUB."""
DECISIONS = ("approve", "refuse", "defer")


class GateError(RuntimeError):
    """A decision the gate refuses to record."""


def review_reasons(runs: list) -> list:
    """Why an incident needs a person; [] means it does not.
    Each run: {"answer": dict or None, "contract_broken": bool, "check": dict or None}."""
    raise NotImplementedError


def render_card(incident_id: str, runs: list, log_lines: list) -> str:
    """The exact text the reviewer sees."""
    raise NotImplementedError


def card_hash(card: str) -> str:
    raise NotImplementedError


def decide(incident_id: str, decision: str, reviewer: str, shown_hash: str, current_card: str) -> dict:
    """Record a decision bound to the card the reviewer saw; raise GateError if it no longer matches."""
    raise NotImplementedError
