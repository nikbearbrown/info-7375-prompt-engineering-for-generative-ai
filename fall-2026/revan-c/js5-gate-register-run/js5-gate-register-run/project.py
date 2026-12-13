"""Recreate the privacy-minimized replay input from the adjacent JS4 project."""
import hashlib
import html
import json
from pathlib import Path
import re
import sys

MEMORY = "8e3c9bb82f54f9caaee49c66fc546c8c775f7619c54cb37f11f6e0c785eb8ffe"
BOARD = "66e6f898ef7f80b3865b1b97f6cf5f96a8540fcb26c973c6a0a53b353174e6e2"


def read(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Changed input {path.name}")
    return json.loads(raw)


def project(root):
    memory = read(root / "state/js4/postings.json", MEMORY)["records"]
    board = read(root / "evidence/js4/2026-11-29T04-07-22Z_day2-live_klaviyo.body", BOARD)
    text = {str(j["id"]): " ".join(re.sub("<[^>]+>", " ", html.unescape(
        j["content"])).split()) for j in board["jobs"]}
    for key, row in sorted(memory.items()):
        facts = {f["claim"]: f["value"] for f in row["facts"] if f["verdict"] == "supported"}
        location = facts["location"]
        if row["filter"]["version"] != "v1" or row["title"] != facts["title"]:
            raise ValueError(key)
        phrase = None
        if key == "klaviyo:8041054003":
            phrase = "3+ years of professional software engineering experience"
            if phrase not in text["8041054003"]:
                raise ValueError("Missing A07 evidence")
        yield dict(id=key, title=row["title"], status=row["status"],
                   fate=row["filter"]["fate"], place=location["location"],
                   mode=location["workplace_type"], auth=facts.get("authorization", "unknown"),
                   reviewed_phrase=phrase)


if __name__ == "__main__":
    for record in project(Path(sys.argv[1])):
        print(json.dumps(record, ensure_ascii=False, sort_keys=True))
