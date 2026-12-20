"""The firewall process: an MCP server to the agent, an MCP client to every real server.

The agent is given only this process. It starts the servers named in the run configuration, lists
their tools, and offers the agent only the approved ones, each named server__tool. Every tools/call
goes to the engine first. Only an ALLOW is forwarded; anything else comes back to the agent as a
tool result with isError set and the text "FIREWALL <outcome>: <reason>". Every result carries the
decision in _meta["mcpfw/decision"], so the agent loop can stop on STOP and DEFER without having to
read the text.

An ASK holds the call: the process prints the request on its stderr (the operator's terminal) and
waits until Shreyash answers with `python3 -m mcpfw review`, the request expires, or the session
runs out of time. Before every call it lists the target server's tools again, so a description that
changed without notice is caught before the call runs, not after; since v1.2 it lists them once more
after a yes, so a tool that changed while its call waited does not run (finding 7).

If the session has already stopped when the agent connects (a connected server offers a poisoned
tool, C14), initialize fails with error FIREWALL_STOP and the agent never starts.
"""

import json
import os
import sys

from . import __version__, jsonrpc
from .client import MCPClient, MCPClosed, MCPError, MCPTimeout
from .engine import Engine
from .policy import load_policy
from .server import MCPServer

FIREWALL_STOP = -32001   # JSON-RPC server error: the session was stopped before it began


def load_config(path):
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    for key in ("policy", "workspace", "state", "servers"):
        if key not in config:
            raise ValueError(f"{path}: missing {key!r}")
    return config


def say(message):
    print(f"[mcp-firewall] {message}", file=sys.stderr, flush=True)


class FirewallProxy(MCPServer):
    def __init__(self, config):
        super().__init__("mcp-firewall", __version__,
                         instructions="Every tool here passes through a firewall. A result that "
                                      "starts with FIREWALL is its decision.")
        self.config = config
        policy = load_policy(config["policy"], config["workspace"])
        self.engine = Engine(policy, config["state"],
                             scripted_approvals=bool(config.get("scripted_approvals")),
                             session_id=config.get("session"))
        self.poll = float(config.get("poll_seconds", 0.2))
        self.call_timeout = float(config.get("server_timeout_seconds", 30))
        self.clients = {}
        logs = config.get("logs")
        for name, spec in config["servers"].items():
            stderr = os.path.join(logs, f"server-{name}.stderr") if logs else None
            client = MCPClient(spec["command"], cwd=spec.get("cwd"), stderr_path=stderr,
                               timeout=self.call_timeout)
            try:
                client.initialize()
                self.engine.load_tools(name, client.list_tools())
            except (MCPError, MCPTimeout, MCPClosed) as e:
                client.close()
                self.close()
                raise RuntimeError(f"could not start server {name!r}: {e}") from None
            self.clients[name] = client
        self._visible = self._visible_names()
        self.engine.relist = self._relist   # list again after a yes, before the call (finding 7)
        if self.engine.stopped:
            say(f"STOP before the session began: {self.engine.stop_reason}")
        waiting = self.engine.pins.waiting_for_review()
        if waiting:
            say(f"{len(waiting)} tool(s) wait for review and are hidden from the agent: "
                f"{', '.join(sorted(waiting))}. Review: python3 -m mcpfw review --state "
                f"{self.engine.state_dir}")
        say(f"session {self.engine.session_id}: {len(self._visible)} tool(s) offered; audit log "
            f"{self.engine.audit_path}")

    def _visible_names(self):
        return [t["name"] for t in self.engine.visible_tools()]

    # ---- what the agent sees --------------------------------------------------------------------

    def handle(self, message):
        if jsonrpc.kind(message) == "request" and message["method"] == "initialize" \
                and self.engine.stopped:
            return jsonrpc.error(message["id"], FIREWALL_STOP,
                                 f"FIREWALL STOP: {self.engine.stop_reason}",
                                 {"mcpfw/decision": {"outcome": "STOP", "rule": self.engine.stop_rule,
                                                     "reason": self.engine.stop_reason}})
        return super().handle(message)

    def tool_definitions(self):
        return self.engine.visible_tools()

    def _relist(self, server):
        client = self.clients[server]
        client.drain_notifications()
        return client.list_tools()

    def _refresh(self, server):
        client = self.clients[server]
        client.drain_notifications()   # a list_changed notice changes nothing by itself: we re-list
        self.engine.load_tools(server, client.list_tools())
        now = self._visible_names()
        if now != self._visible:
            self._visible = now
            self.notify_tools_changed()

    def call_tool(self, name, arguments):
        tool = self.engine.tools.get(name)
        if tool is not None and not self.engine.stopped:
            try:
                self._refresh(tool["server"])
            except (MCPError, MCPTimeout, MCPClosed) as e:
                say(f"could not list {tool['server']}'s tools before the call: {e}")
        decision = self.engine.check(name, arguments)
        if decision.outcome == "ASK":
            say(f"WAITING for approval of call {decision.call_id} ({name}), request "
                f"{decision.fingerprint[:12]}, expires {decision.expires_at}. In another terminal "
                f"run: python3 -m mcpfw review --state {self.engine.state_dir}")
            decision = self.engine.wait(decision, poll=self.poll)
            say(f"call {decision.call_id}: {decision.outcome} ({decision.rule})")
        if decision.outcome != "ALLOW":
            if decision.outcome == "STOP":
                say(f"STOP: {decision.reason}")
            text = f"FIREWALL {decision.outcome}: {decision.reason}"
            if decision.outcome == "STOP":
                text += " The session has ended; no further call will run."
            if decision.outcome == "DEFER":
                text += " Do not retry it; end the task and say what is left."
            result = jsonrpc.text_result(text, is_error=True)
            result["_meta"] = {"mcpfw/decision": decision.to_dict()}
            return result
        try:
            result = self.clients[tool["server"]].call_tool(tool["bare"], arguments,
                                                           timeout=self.call_timeout)
        except MCPError as e:
            result = jsonrpc.text_result(f"{tool['server']} refused the call: {e.message}",
                                         is_error=True)
        except (MCPTimeout, MCPClosed) as e:
            result = jsonrpc.text_result(f"{tool['server']} failed: {e}", is_error=True)
        self.engine.record_result(name, arguments, result, call_id=decision.call_id)
        result = dict(result)
        result["_meta"] = dict(result.get("_meta") or {}, **{"mcpfw/decision": decision.to_dict()})
        return result

    def close(self, exit_reason="agent disconnected"):
        for client in self.clients.values():
            client.close()
        self.clients = {}
        if getattr(self, "engine", None) is not None and not getattr(self, "_ended", False):
            self._ended = True
            self.engine.end(exit_reason)


def serve(config_path):
    config = load_config(config_path)
    try:
        proxy = FirewallProxy(config)
    except (RuntimeError, ValueError, OSError) as e:
        say(f"cannot start: {e}")
        return 2
    try:
        proxy.serve()
    finally:
        proxy.close()
    return 0
