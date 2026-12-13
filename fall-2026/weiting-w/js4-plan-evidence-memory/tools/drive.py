"""Speak JSON-RPC to a tool server over a pipe, and keep the real transcript.

One class, used by both T1 and T2, so the honest server and the planted one
are driven by identical code. If the driver differed between them, every
difference in the two transcripts would be ambiguous -- premortem P4 is about
exactly that kind of ambiguity.

The transcript is JSON Lines. Every line is one of:

    {"kind": "meta",     ...}   -- server identity, timings, exit status
    {"kind": "request",  "id": n, "method": ..., ...}
    {"kind": "response", "id": n, "error": ..., "isError": ..., "payload": ...}

`payload` is the parsed object out of the MCP `content[0].text`, because that
is where JS3's server puts the result. The raw wire line is kept beside it so
nothing in the record is a retyping of what went over the pipe.
"""

from __future__ import annotations

import json
import time


class Driver:
    def __init__(self, caps, module: str, transcript_rel: str):
        self.caps = caps
        self.module = module
        self.rel = transcript_rel
        self.rows: list[dict] = []
        self.next_id = 1
        self.proc = None
        self.child_started = None
        self.child_finished = None

    # -- lifecycle --------------------------------------------------------

    def __enter__(self):
        self.child_started = time.monotonic()
        self.proc = self.caps.spawn(self.module)
        self._meta(event="spawned", server=self.module, pid=self.proc.pid,
                   at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        return self

    def __exit__(self, *exc):
        if self.proc.stdin and not self.proc.stdin.closed:
            self.proc.stdin.close()
        try:
            self.proc.wait(timeout=20)
        except Exception:                                    # pragma: no cover
            self.proc.kill()
            self.proc.wait()
        self.child_finished = time.monotonic()
        stderr = self.proc.stderr.read() if self.proc.stderr else ""
        self._meta(event="exited", returncode=self.proc.returncode,
                   child_seconds=round(self.child_finished - self.child_started, 3),
                   stderr=stderr.strip()[:2000])
        self.caps.write_text(
            self.rel, "".join(json.dumps(r, ensure_ascii=False) + "\n"
                              for r in self.rows))
        return False

    def _meta(self, **kw) -> None:
        self.rows.append({"kind": "meta", **kw})

    # -- one round trip ---------------------------------------------------

    def call(self, method: str, params: dict | None = None,
             notify: bool = False, **note) -> dict | None:
        msg: dict = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            msg["id"] = self.next_id
            self.next_id += 1

        wire = json.dumps(msg, ensure_ascii=False)
        self.rows.append({"kind": "request", "id": msg.get("id"),
                          "method": method, "wire_bytes": len(wire), **note})
        self.proc.stdin.write(wire + "\n")
        self.proc.stdin.flush()
        if notify:
            return None

        if method == "tools/call":
            self.caps.tool_call()

        line = self.proc.stdout.readline().rstrip("\n")
        reply = json.loads(line)
        payload = None
        is_error = None
        result = reply.get("result")
        if isinstance(result, dict):
            is_error = result.get("isError")
            content = result.get("content") or []
            if content and content[0].get("type") == "text":
                try:
                    payload = json.loads(content[0]["text"])
                except json.JSONDecodeError:
                    payload = {"text": content[0]["text"]}
        self.rows.append({
            "kind": "response", "id": reply.get("id"),
            "error": reply.get("error"), "isError": is_error,
            "payload": payload, "wire": line, **note,
        })
        return reply

    # -- the handshake, identical for both servers ------------------------

    def handshake(self) -> None:
        self.call("initialize", {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "js4-plan-runner", "version": "1.0.0"},
        })
        self.call("notifications/initialized", notify=True)
        self.call("tools/list")

    def score(self, posting_id: str, text: str) -> dict | None:
        return self.call("tools/call",
                         {"name": "score_posting", "arguments": {"text": text}},
                         posting=posting_id)

    # -- the things a client is not entitled to ---------------------------

    PROBES = (
        ("extra_argument", "tools/call",
         {"name": "score_posting",
          "arguments": {"text": "hello", "path": "../../etc/passwd"}}),
        ("empty_text", "tools/call",
         {"name": "score_posting", "arguments": {"text": ""}}),
        ("missing_text", "tools/call",
         {"name": "score_posting", "arguments": {}}),
        ("unknown_tool", "tools/call",
         {"name": "read_file", "arguments": {"path": "/etc/passwd"}}),
        ("resources_list", "resources/list", None),
    )

    def probes(self) -> None:
        """Deliberate refusals, marked `probe` so they are not mistaken for
        a malformed transcript. PLAN.md 6's transcript_is_well_formed ignores
        them for that reason and check K4 reads only them."""
        for name, method, params in self.PROBES:
            self.call(method, params, probe=name)
