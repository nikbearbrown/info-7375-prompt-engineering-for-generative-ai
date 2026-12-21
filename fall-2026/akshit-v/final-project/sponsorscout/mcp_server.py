"""CONTRACT §6, the MCP server (my D5): read-only access to finished runs, over stdio.

    python -m sponsorscout.mcp_server            (serves out/runs/)
    claude mcp add sponsorscout -- python -m sponsorscout.mcp_server

Exactly four tools: list_runs, list_verdicts, get_evidence_card, get_run_log. It never decides or records a gate,
starts a run or replay, fetches from the network, calls the LLM, writes/changes/deletes a file, reads outside
out/runs/, or returns raw board responses. Each file-backed answer is the saved file's text, unchanged (TC-59).
JSON-RPC 2.0, one message per line (the MCP stdio transport); standard library only.
"""
import json
import re
import sys
from pathlib import Path

from sponsorscout import VERSION, util

PROTOCOL = "2025-06-18"
RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")

TOOLS = [
    {"name": "list_runs", "description": "Run IDs, dates and stop reasons from out/runs/.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "list_verdicts", "description": "Each company's verdict for one run (the saved verdicts.json).",
     "inputSchema": {"type": "object", "properties": {"run_id": {"type": "string"}}, "required": ["run_id"],
                     "additionalProperties": False}},
    {"name": "get_evidence_card", "description": "The saved evidence card for one company in one run.",
     "inputSchema": {"type": "object", "properties": {"run_id": {"type": "string"}, "company": {"type": "string"}},
                     "required": ["run_id", "company"], "additionalProperties": False}},
    {"name": "get_run_log", "description": "The saved run log of one run.",
     "inputSchema": {"type": "object", "properties": {"run_id": {"type": "string"}}, "required": ["run_id"],
                     "additionalProperties": False}},
]


class Refused(Exception):
    pass


class Server:
    def __init__(self, runs_root):
        self.root = Path(runs_root).resolve()

    # ── reading, only inside out/runs/ ──────────────────────────────────────
    def _run_dir(self, run_id) -> Path:
        if not isinstance(run_id, str) or not RUN_ID.match(run_id):
            raise Refused(f"not a run id: {run_id!r}")
        d = (self.root / run_id).resolve()
        if d.parent != self.root or not d.is_dir():
            raise Refused(f"no such run: {run_id!r}")
        return d

    def _read(self, path: Path) -> str:
        p = path.resolve()
        if self.root not in p.parents or "raw" in p.relative_to(self.root).parts:
            raise Refused("outside out/runs/, or a raw response")
        if not p.is_file():
            raise Refused(f"not found: {p.relative_to(self.root).as_posix()}")
        return p.read_bytes().decode("utf-8")

    # ── the four tools ──────────────────────────────────────────────────────
    def list_runs(self):
        runs = []
        for d in sorted(p for p in self.root.iterdir() if p.is_dir() and RUN_ID.match(p.name)):
            log = d / "run_log.jsonl"
            stops = [e for e in util.read_jsonl(log) if e.get("kind") == "stop"] if log.exists() else []
            runs.append({"run_id": d.name, "started": stops[0]["t"] if stops else None,
                         "stops": [{"stage": e["stage"], "reason": e["reason"], "at": e["t"]} for e in stops]})
        return json.dumps({"runs": runs}, indent=1, ensure_ascii=False)

    def list_verdicts(self, run_id):
        return self._read(self._run_dir(run_id) / "verdicts.json")

    def get_evidence_card(self, run_id, company):
        if not isinstance(company, str) or not company.strip():
            raise Refused("company is required")
        return self._read(self._run_dir(run_id) / "cards" / f"{util.company_key(company)}.json")

    def get_run_log(self, run_id):
        return self._read(self._run_dir(run_id) / "run_log.jsonl")

    # ── JSON-RPC ────────────────────────────────────────────────────────────
    def call(self, name, args):
        if name not in {t["name"] for t in TOOLS}:
            raise KeyError(name)
        return getattr(self, name)(**(args or {}))

    def handle(self, msg):
        mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
        if mid is None:                                   # a notification (e.g. notifications/initialized)
            return None
        try:
            if method == "initialize":
                result = {"protocolVersion": params.get("protocolVersion") or PROTOCOL,
                          "capabilities": {"tools": {"listChanged": False}},
                          "serverInfo": {"name": "sponsorscout", "version": VERSION},
                          "instructions": "Read-only access to SponsorScout runs. It cannot decide gates or start runs."}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                try:
                    text = self.call(params.get("name"), params.get("arguments"))
                    result = {"content": [{"type": "text", "text": text}], "isError": False}
                except KeyError:
                    return {"jsonrpc": "2.0", "id": mid,
                            "error": {"code": -32602, "message": f"unknown tool: {params.get('name')!r}"}}
                except (Refused, TypeError) as e:
                    result = {"content": [{"type": "text", "text": f"refused: {e}"}], "isError": True}
            else:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
        except Exception as e:                            # never crash the client's session
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": type(e).__name__}}
        return {"jsonrpc": "2.0", "id": mid, "result": result}

    def serve(self, inp=sys.stdin, out=sys.stdout):
        for line in inp:
            if not line.strip():
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
            else:
                resp = self.handle(msg)
            if resp is not None:
                out.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out.flush()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdin.reconfigure(encoding="utf-8")
    runs = Path(sys.argv[1]) if len(sys.argv) > 1 else util.ROOT / "out" / "runs"
    Server(runs).serve()


if __name__ == "__main__":
    main()
