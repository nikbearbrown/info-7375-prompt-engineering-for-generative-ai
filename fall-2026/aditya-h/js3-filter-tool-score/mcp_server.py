"""jobscore: a Model Context Protocol tool server written from scratch (stdlib only).

Transport: JSON-RPC 2.0, one message per line on stdin/stdout (MCP stdio transport).
Methods: initialize, notifications/initialized, ping, tools/list, tools/call. One tool: score_posting.
Read-only by construction: it loads ONE saved collection run at start-up, never opens a socket, never
writes anywhere except the transcript file it was given; both paths must be inside this assignment folder
(refused at start-up otherwise). Every message in both directions is appended
to that transcript as {"t", "dir", "msg"}.

Usage: python3 mcp_server.py --run runs/<run-id> --transcript runs/mcp/transcript-<name>.jsonl
"""
import argparse
import json
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from evidence import claims  # noqa: E402
from filter import FILTER_VERSION, load_collection, score  # noqa: E402

PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
ID_RE = re.compile(r"^(greenhouse|ashby|lever)/[a-z0-9-]+:[A-Za-z0-9-]+$")
TOOL = {
    "name": "score_posting",
    "title": "Score one saved job posting",
    "description": ("Score ONE posting from a saved 2026-11-30 collection with " + FILTER_VERSION + " and label "
                    "each claim supported/contradicted/insufficient against the posting's own text. The score and "
                    "claim C4 are judged for a built-in fictional persona (Maya Sehgal: AI/payments PM, ~2-3 years, "
                    "US). No network. The only write is the server's own local transcript of this session. "
                    "posting_id looks like 'greenhouse/stripe:8315943'."),
    "inputSchema": {"type": "object", "properties": {"posting_id": {"type": "string",
                    "description": "<ats>/<slug>:<id> from the saved collection"}},
                    "required": ["posting_id"], "additionalProperties": False},
    "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True,
                    "openWorldHint": False},
}


class Server:
    def __init__(self, run, transcript):
        posts, self.missing = load_collection(run)
        self.posts = {p["id"]: p for p in posts}
        self.transcript = pathlib.Path(transcript)
        self.transcript.parent.mkdir(parents=True, exist_ok=True)
        self.initialized = False
        self.run = str(run)

    def log(self, direction, msg):
        with self.transcript.open("a") as f:
            f.write(json.dumps({"t": round(time.time(), 3), "dir": direction, "msg": msg}, ensure_ascii=False) + "\n")

    @staticmethod
    def error(mid, code, message):
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}

    def tool_result(self, text, is_error):
        return {"content": [{"type": "text", "text": text}], "isError": is_error}

    def handle(self, msg):
        mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
        if method is None:
            return None  # a response from the client; this server sends no requests
        if method == "notifications/initialized":
            return None
        if method == "initialize":
            self.initialized = True
            asked = params.get("protocolVersion")
            ver = asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "jobscore", "version": "1.0.1"},
                "instructions": f"Read-only scorer over saved collection {pathlib.Path(self.run).name} "
                                f"({len(self.posts)} postings), {FILTER_VERSION}."}}
        if method == "ping":
            return {"jsonrpc": "2.0", "id": mid, "result": {}}
        if not self.initialized:
            return self.error(mid, -32002, "server not initialized: send initialize first")
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": mid, "result": {"tools": [TOOL]}}
        if method == "tools/call":
            if params.get("name") != TOOL["name"]:
                return self.error(mid, -32602, f"unknown tool {params.get('name')!r}")
            args = params.get("arguments") or {}
            pid = args.get("posting_id")
            if set(args) - {"posting_id"} or not isinstance(pid, str) or not ID_RE.match(pid):
                return {"jsonrpc": "2.0", "id": mid, "result": self.tool_result(
                    "invalid posting_id: expected '<ats>/<slug>:<id>' and no other arguments", True)}
            p = self.posts.get(pid)
            if p is None:
                return {"jsonrpc": "2.0", "id": mid, "result": self.tool_result(
                    f"{pid} is not in the collection {pathlib.Path(self.run).name}; nothing is invented", True)}
            s = score(p)
            body = {**s, "claims": claims(p, s) if s["decision"] == "keep" else [],
                    "collection": pathlib.Path(self.run).name}
            return {"jsonrpc": "2.0", "id": mid, "result": self.tool_result(json.dumps(body, ensure_ascii=False), False)}
        if mid is None:
            return None  # unknown notification: ignore
        return self.error(mid, -32601, f"method not found: {method}")

    def serve(self, inp=sys.stdin, out=sys.stdout):
        for line in inp:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                resp = self.error(None, -32700, "parse error")
                self.log("client->server", {"unparsed": line[:500]})
            else:
                self.log("client->server", msg)
                resp = self.handle(msg)
            if resp is not None:
                self.log("server->client", resp)
                out.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out.flush()


def inside_folder(path):
    """The server may only read its collection from, and write its transcript into, this assignment folder."""
    import os
    real, root = os.path.realpath(path), os.path.realpath(HERE)
    return os.path.commonpath([real, root]) == root


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--transcript", required=True)
    a = ap.parse_args()
    for flag, path in (("--run", a.run), ("--transcript", a.transcript)):
        if not inside_folder(path):
            sys.exit(f"refused: {flag} {path} is outside the assignment folder")
    Server(a.run, a.transcript).serve()
