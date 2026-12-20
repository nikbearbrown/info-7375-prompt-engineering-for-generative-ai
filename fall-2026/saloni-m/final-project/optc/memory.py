"""Memory (CONTRACT.md C5): dated evidence per posting, reused only while fresh."""
from __future__ import annotations

import json
from pathlib import Path

from . import common, tools


class EvidenceStore:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.data: dict = json.loads(self.path.read_text()) if self.path.exists() else {}

    def get(self, uid: str, as_of: str, freshness_days: int) -> dict | None:
        e = self.data.get(uid)
        if not e:
            return None
        age = common.days_between(e["checked_at"], as_of)
        return e if 0 <= age <= freshness_days else None

    def put(self, e: dict) -> None:
        self.data[e["uid"]] = e
        tools.write_text(self.path, common.dumps(self.data))
