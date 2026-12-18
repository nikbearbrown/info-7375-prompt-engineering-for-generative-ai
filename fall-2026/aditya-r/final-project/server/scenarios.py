"""Fixed demo scenarios for the check-in simulator and the Controlled Failure Lab.

Synthetic and fictional (Claude, Opus 5.5, 2026-12-18). The concern sentences are the acceptance
examples from tests/acceptance/_example_support.py and tests/claude/_support.py, which are already
excluded from training and development data (D5). The neutral turns were written for this file and
checked against train/dev by data/check_leakage.py's corpora rules (no exact or near copies).
These are demo inputs, not evaluation data: no result shown for them is a model accuracy claim.
"""

from __future__ import annotations

DAY = "2026-11-02"
CLIENT = "peg-hollis"            # fictional client alias used throughout the project

GREETING = "How was your evening?"
THANKS = "Thank you for telling me."
FALL = "I fell in the kitchen last night."
DENIAL = "I didn't fall when I went out to the garden today."
NEIGHBOUR = "My neighbour fell on the path outside yesterday."
TUMBLE = "Well — I had just a little tumble in the kitchen last night, reaching for the kettle."

# Controlled failure (worksheet E; PREDICTIONS P-01): the summary-only path versus the raw record.
SUMMARY_FULL = "I fell in my kitchen last night. I had porridge this morning."
SUMMARY_DAMAGED = "I had porridge this morning."


def _t(speaker: str, text: str) -> dict:
    return {"speaker": speaker, "text": text}


SCENARIOS = [
    {"id": "three-cases", "title": "Three cases in one check-in",
     "description": "The client's own fall, a denied fall and a neighbour's fall (professor's check).",
     "client_id": CLIENT, "day": DAY,
     "turns": [_t("assistant", GREETING), _t("client", FALL),
               _t("assistant", "Did anything else happen?"), _t("client", DENIAL),
               _t("assistant", "And how is your neighbour?"), _t("client", NEIGHBOUR),
               _t("assistant", THANKS)]},
    {"id": "raw-tumble", "title": "Raw record with \"just a little tumble\"",
     "description": "The unchanged raw turn behind the Controlled Failure Lab.",
     "client_id": CLIENT, "day": DAY,
     "turns": [_t("assistant", GREETING), _t("client", TUMBLE), _t("assistant", THANKS)]},
    {"id": "quiet", "title": "A quiet check-in",
     "description": "No concern is reported; every client sentence should stay inspectable.",
     "client_id": CLIENT, "day": DAY,
     "turns": [_t("assistant", GREETING),
               _t("client", "The choir rehearsal ran late, so I read for an hour before bed."),
               _t("other:daughter", "Mum sounds bright this week."),
               _t("assistant", THANKS)]},
    {"id": "overflow", "title": "Turn budget overflow (21 turns)",
     "description": "One turn more than the 20-turn budget: the run stops incomplete and the extra "
                    "turn is never stored or scored.",
     "client_id": CLIENT, "day": DAY,
     "turns": [_t("assistant" if i % 2 == 0 else "client",
                  f"Turn {i + 1}: we chatted about the crossword clue for a while.")
               for i in range(21)]},
]
