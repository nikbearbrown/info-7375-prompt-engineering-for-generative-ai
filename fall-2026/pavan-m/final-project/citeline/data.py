"""Loading incidents from incidents/ through the read policy."""
import json
from pathlib import Path

from .policy import read_incident_file


def load_incidents(root, split=None, ids=None) -> list:
    """split: 'dev' or 'heldout' (held-out includes the ablated twins). ids: explicit list. Sorted by id."""
    root = Path(root)
    out = []
    for d in sorted(p for p in root.iterdir() if (p / "answer.json").exists()):
        key = json.loads(read_incident_file(d / "answer.json", root))
        if ids and d.name not in ids:
            continue
        if split and key["split"] != split:
            continue
        out.append({"id": d.name, "log_text": read_incident_file(d / "log.txt", root), "key": key})
    return out
