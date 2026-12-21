"""The read-only log tools behind the v2 MCP server (CONTRACT_V2 sections 2-3).

Pure Python, no MCP: one LogTools object serves one incident for one diagnosis."""
import json
import re
from pathlib import Path

MAX_READ = 40
MAX_MATCHES = 20
MAX_CALLS = 10
MAX_PATTERN = 200
ID_RE = re.compile(r"^[a-z]+-[0-9]{2}$")
SERVICE_RE = re.compile(r"^\S+\s+([A-Za-z_][\w-]*):")


class ToolError(ValueError):
    """A tool call the policy refuses."""


class LogTools:
    def __init__(self, incidents_dir, incident_id: str, max_calls: int = MAX_CALLS):
        if not isinstance(incident_id, str) or not ID_RE.match(incident_id):
            raise ToolError(f"invalid incident id {incident_id!r}")
        log = Path(incidents_dir) / incident_id / "log.txt"
        if not log.is_file():
            raise ToolError(f"no such incident {incident_id!r}")
        self.incident = incident_id
        self.lines = log.read_text().splitlines()
        self.max_calls = max_calls
        self.calls = 0
        self.refused = 0
        self.seen = set()

    def _start(self):
        self.calls += 1
        if self.calls > self.max_calls:
            self.refused += 1
            raise ToolError(f"tool-call limit reached ({self.max_calls} per diagnosis); answer with what you have")

    def _refuse(self, msg):
        self.refused += 1
        raise ToolError(msg)

    def _rows(self, numbers):
        self.seen.update(numbers)
        return [{"line": n, "text": self.lines[n - 1]} for n in numbers]

    def incident_info(self) -> dict:
        self._start()
        services = sorted({m.group(1) for l in self.lines if (m := SERVICE_RE.match(l))})
        return {"incident": self.incident, "lines": len(self.lines), "services": services}

    def read_lines(self, start: int, end: int) -> list:
        self._start()
        if type(start) is not int or type(end) is not int or start < 1 or start > end:
            self._refuse("start and end must be whole numbers with 1 <= start <= end")
        if end - start + 1 > MAX_READ:
            self._refuse(f"at most {MAX_READ} lines per call")
        return self._rows(range(start, min(end, len(self.lines)) + 1))

    def grep_log(self, pattern: str) -> dict:
        self._start()
        if not isinstance(pattern, str) or not pattern or len(pattern) > MAX_PATTERN:
            self._refuse(f"pattern must be 1 to {MAX_PATTERN} characters")
        try:
            rx = re.compile(pattern)
        except re.error as e:
            self._refuse(f"invalid regular expression: {e}")
        hits = [n for n, l in enumerate(self.lines, 1) if rx.search(l)]
        return {"matches": self._rows(hits[:MAX_MATCHES]), "truncated": len(hits) > MAX_MATCHES}

    def seen_record(self) -> str:
        return json.dumps({"incident": self.incident, "calls": self.calls, "refused": self.refused,
                           "seen": sorted(self.seen)})
