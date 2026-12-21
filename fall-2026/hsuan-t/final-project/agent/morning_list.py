"""The morning list (D6, GATE §5): one evidence card per posting Isaac should look at.

Why cards and not a plain list of links: Isaac decides from the card, not from the JD (D6), so each
card carries the label, the rule's reason and Claude's quotes. Only `apply` and `needs_isaac`
postings get a card; skips stay in the run's verdicts file with their reasons.

Why an attention budget: one honest review covers about 20 cards (GATE §5). More would turn the
gate into a rubber stamp, so the rest wait for the next list instead of being shown.
"""

import hashlib

from .extraction import problems, quotes

ATTENTION = 20


def card(board: str, posting, url: str, verdict, extraction: dict | None) -> dict:
    """The fields GATE §5 lists, nothing else: every field is part of the fingerprint, so a field
    that changes between runs for no reason (a timestamp) must not be on the card."""
    return {
        "board": board,
        "posting_id": str(posting.id),
        "title": posting.title,
        "location": posting.location,
        "url": url,
        "label": verdict.label,
        "reason": verdict.reason,
        # A malformed extraction has no trustworthy quotes; its card shows the error in the reason.
        "quotes": [q for _, q in quotes(extraction)] if extraction and not problems(extraction) else [],
        "text_sha256": hashlib.sha256(posting.content.encode("utf-8")).hexdigest(),
    }


def make_cards(items) -> list[dict]:
    """items: (board, posting, url, verdict, extraction). Only apply / needs_isaac get a card."""
    return [card(*i) for i in items if i[3].label in ("apply", "needs_isaac")]


def shown(cards: list[dict], limit: int = ATTENTION) -> tuple[list[dict], list[dict]]:
    """The first `limit` cards in the order given, and the rest, which wait. The loop passes the
    cards that already waited first (audit F6): sorting by (board, id) here, as before, let a
    busy board push another board's cards back every day, so they could wait forever. The
    fingerprint sorts on its own, so this order does not change it."""
    return list(cards[:limit]), list(cards[limit:])


def to_markdown(cards: list[dict], waiting: int, fp: str, header: str) -> str:
    """What Isaac reads. The fingerprint is printed so he can see it matches what the gate asks about."""
    out = [f"# Morning list — {header}", "",
           f"{len(cards)} cards shown (attention budget {ATTENTION}); {waiting} waiting for the next list.",
           f"Fingerprint of these cards: `{fp}`", "",
           "Approve, refuse or defer with: `python -m agent gate <this run folder>`", ""]
    for i, c in enumerate(cards, 1):
        out += [f"## {i}. {c['title']} ({c['board']}, {c['posting_id']})", "",
                f"- **label:** {c['label']}", f"- **location:** {c['location'] or '(none written)'}",
                f"- **link:** {c['url']}", f"- **reason:** {c['reason']}"]
        out += [f"- quote: \"{q}\"" for q in c["quotes"]]
        out += [""]
    return "\n".join(out)
