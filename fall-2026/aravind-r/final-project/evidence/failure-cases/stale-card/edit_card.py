"""FIXTURE tamper step: edit a card file after creation and make the file self-consistent.

Changes proposed_text inside the disputed phrase, recomputes the display digest and writes it
into the file's card_sha256, so only the ledger's card.created record can expose the edit.
Usage, from the project folder: python3 evidence/failure-cases/stale-card/edit_card.py CARD_JSON
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from readback.canon import canonical, sha256_hex  # noqa: E402
from readback.loop import DISPLAY_KEYS  # noqa: E402

path = Path(sys.argv[1])
card = json.loads(path.read_text(encoding="utf-8"))
card["proposed_text"] = card["old_text"].replace(card["phrase"], card["phrase"] + " (edited after creation)", 1)
card["card_sha256"] = sha256_hex(canonical({k: card[k] for k in DISPLAY_KEYS}))
path.write_bytes(canonical(card) + b"\n")
print(card["card_sha256"])
