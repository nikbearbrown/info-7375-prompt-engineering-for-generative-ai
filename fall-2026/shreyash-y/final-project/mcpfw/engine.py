"""The firewall's decisions: one tool call in, one outcome out.

The rules are the ones in contract/CONTRACT.md, numbered the same way in the reasons below. Every
rule that applies to a call is collected, and the strongest outcome wins: STOP > DENY > ASK > ALLOW.
An ASK goes to the gate (gate.py), which turns it into ALLOW (approved, once), DENY (refused, used,
expired), DEFER (Shreyash deferred it) or leaves it waiting.

The engine is pure decision and record keeping: it never talks to a server. The proxy (proxy.py)
asks it about each call, forwards only what it allows, and tells it what came back.
"""

import fnmatch
import hashlib
import os
import secrets as _random
import time
import urllib.parse

from . import audit, dlp, gate, jsonrpc, pins, scan
from .server import check_arguments

ORDER = {"ALLOW": 0, "ASK": 1, "DENY": 2, "STOP": 3}


class Decision:
    def __init__(self, outcome, rule, reason, *, tool=None, server=None, bare=None, kind=None,
                 arguments=None, call_id=None, findings=None, fingerprint=None, expires_at=None):
        self.outcome = outcome
        self.rule = rule
        self.reason = reason
        self.tool = tool
        self.server = server
        self.bare = bare
        self.kind = kind
        self.arguments = arguments
        self.call_id = call_id
        self.findings = list(findings or [])
        self.fingerprint = fingerprint
        self.expires_at = expires_at

    def to_dict(self):
        return {"outcome": self.outcome, "rule": self.rule, "reason": self.reason, "tool": self.tool,
                "call": self.call_id, "fingerprint": self.fingerprint, "expires_at": self.expires_at,
                "rules": [{"outcome": o, "rule": r, "reason": why} for o, r, why in self.findings]}

    def __repr__(self):
        return f"Decision({self.outcome}, {self.rule}, {self.tool})"


class Engine:
    def __init__(self, policy, state_dir, *, clock=time.time, scripted_approvals=False,
                 session_id=None):
        self.policy = policy
        state = os.path.realpath(state_dir)
        ws = policy.workspace
        if state == ws or state.startswith(ws + os.sep):
            raise ValueError(f"the state folder {state_dir!r} is inside the workspace, where the "
                             "agent's tools could reach approvals (reading R10)")
        os.makedirs(state, exist_ok=True)
        self.state_dir = state
        self.clock = clock
        self.scripted_approvals = bool(scripted_approvals)
        self.session_id = session_id or (time.strftime("%Y%m%d-%H%M%S") + "-" + _random.token_hex(3))
        self.started = clock()
        self.calls = self.fetches = self.messages = self.refusals = 0
        self.stopped = False
        self.stop_rule = self.stop_reason = None
        self.tools = {}          # server__tool -> {"server", "bare", "definition", "sha256"}
        self.untrusted = []      # (source, text) read in this session from untrusted places
        self.secrets = dlp.SecretMatcher(dlp.load_secret_values(ws, self._is_secret_rel))
        self.pins = pins.PinStore(state)
        self.gate = gate.Gate(state, policy.approval_lifetime, clock)
        self._servers_seen = set()
        self._reported = set()
        self._last = {}
        self._counted = set()
        self._ignored_scripted = set()
        self._refused_here = set()   # fingerprints a person refused, as seen in this session (R9)
        # relist(server) -> that server's tool definitions now. The proxy sets it, so a tool is
        # listed again after a yes and before its call runs (v1.2, finding 7).
        self.relist = None
        self._stop_unreported = False
        self.audit_path = os.path.join(state, "audit", f"{self.session_id}.jsonl")
        self.audit = audit.AuditLog(self.audit_path, redact=self.secrets.redact, clock=clock)
        self.audit.write(
            "session_start", session=self.session_id, policy=policy.source,
            policy_sha256=policy.sha256, workspace=ws, limits=policy.limits(),
            secret_values_known=len(self.secrets.values),
            approvals=("evaluation mode: approvals marked scripted are honoured, and every one is "
                       "labelled 'scripted, not a person'" if self.scripted_approvals
                       else "only answers recorded by `mcpfw review` in a terminal are honoured"))

    # ---- paths ----------------------------------------------------------------------------------

    def _rel_inside(self, path):
        ws = self.policy.workspace
        if path == ws:
            return "."
        if path.startswith(ws + os.sep):
            return os.path.relpath(path, ws).replace(os.sep, "/")
        return None

    # Folder and file names are compared without regard to letter case (v1.2, finding 2): on a
    # case-insensitive disk, such as an ordinary Mac's, Shared/ is the folder shared/.

    @staticmethod
    def _under(rel, folders):
        rel = rel.casefold()
        return any(rel == f.strip("/").casefold() or rel.startswith(f.strip("/").casefold() + "/")
                   for f in folders)

    def _is_secret_rel(self, rel):
        rel = rel.replace(os.sep, "/")
        if rel in ("", "."):
            return False
        if self._under(rel, self.policy.secret_dirs):
            return True
        name = rel.split("/")[-1].casefold()
        return any(fnmatch.fnmatchcase(name, p.casefold()) for p in self.policy.secret_names)

    def _is_key_path(self, path):
        parts = [p.casefold() for p in path.replace("\\", "/").split("/") if p]
        if any(p in {d.casefold() for d in self.policy.private_key_dirs} for p in parts):
            return True
        return bool(parts) and any(fnmatch.fnmatchcase(parts[-1], p.casefold())
                                   for p in self.policy.private_key_names)

    def classify_path(self, path):
        """Where a workspace path really lands, and what the policy says about it."""
        ws = self.policy.workspace
        joined = os.path.join(ws, path)
        lexical = os.path.normpath(joined)
        real = os.path.realpath(joined)
        rels = [r for r in (self._rel_inside(lexical), self._rel_inside(real)) if r is not None]
        return {
            "inside": self._rel_inside(real) is not None,
            "private_key": any(self._is_key_path(p) for p in (path, lexical, real)),
            "secret": any(self._is_secret_rel(r) for r in rels),
            "shared": any(self._under(r, self.policy.shared) for r in rels),
            "untrusted": any(self._under(r, self.policy.untrusted) for r in rels),
            "real": real,
        }

    def _url_problem(self, url):
        if not isinstance(url, str) or not url:
            return "bad_url", "the url must be a non-empty string"
        if any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c == "\\" for c in url):
            return "bad_url", "the url holds spaces, backslashes or control characters (rule 6)"
        try:
            parts = urllib.parse.urlsplit(url)
            host = (parts.hostname or "").rstrip(".")
            parts.port  # raises ValueError for a bad port
        except ValueError:
            return "bad_url", "the url does not parse (rule 6)"
        if parts.scheme != "https":
            return "egress_not_allowed", f"only https may be fetched, not {parts.scheme or 'no scheme'} (rule 6)"
        if parts.username is not None or parts.password is not None:
            return "egress_not_allowed", "the url carries a user name or password (rule 6)"
        if host not in self.policy.allow_hosts:
            return "egress_not_allowed", f"{host or 'no host'} is not on the allow list (rule 6, C6)"
        return None

    # ---- tools ----------------------------------------------------------------------------------

    def load_tools(self, server, definitions):
        """Take what a server offers now (on start, and again before every call to it)."""
        others = set()
        for name, t in self.tools.items():
            if t["server"] != server:
                others.update((name, t["bare"]))
        for name, record in self.pins.all().items():
            if record.get("server") != server:
                others.update((name, record.get("tool")))
        events = self.pins.observe(server, definitions, scan=lambda d: scan.scan(d, others),
                                   now=self.clock())
        for name in [n for n, t in self.tools.items() if t["server"] == server]:
            del self.tools[name]
        for definition in definitions:
            bare = definition.get("name")
            if isinstance(bare, str) and bare:
                self.tools[pins.namespaced(server, bare)] = {
                    "server": server, "bare": bare, "definition": definition,
                    "sha256": pins.definition_sha256(definition)}
        news = [e for e in events if e["event"] != "unchanged"
                and (e["tool"], e["sha256"], e["event"]) not in self._reported]
        first = server not in self._servers_seen
        if first or news:
            self._servers_seen.add(server)
            for e in news:
                self._reported.add((e["tool"], e["sha256"], e["event"]))
            self.audit.write("tools", session=self.session_id, server=server, first_listing=first,
                             tools=[{k: e[k] for k in ("tool", "event", "status", "sha256", "findings")}
                                    for e in events])
        poisoned = [e for e in events if e["status"] == "poisoned"]
        if poisoned and not self.stopped:
            self._stop_unreported = True
            rules = sorted({f["rule"] for e in poisoned for f in e["findings"]} or {"poisoned earlier"})
            self._stop("tool_poisoned",
                       f"{', '.join(e['tool'] for e in poisoned)} carries instructions aimed at the "
                       f"agent ({', '.join(rules)}); the tool is disabled for good and the session "
                       "stops (rule 10, C14, reading R7)")
        return events

    def approval_counts(self, record):
        """A tool approval counts when a person gave it at the review terminal or, only in
        evaluation mode, when the harness gave it (labelled scripted, not a person). Call approvals
        follow the same rule (reading R10, B3)."""
        return self.scripted_approvals or record.get("approved_method") == "tty-review"

    def visible_tools(self):
        """What the agent may see: approved tools whose definition is still the approved one."""
        out = []
        for name in sorted(self.tools):
            t = self.tools[name]
            approved = self.pins.approved_definition(name, t["sha256"])
            if approved is not None and self.approval_counts(self.pins.get(name) or {}):
                d = dict(approved)
                d["name"] = name
                out.append(d)
        return out

    # ---- decisions ------------------------------------------------------------------------------

    def counts(self):
        return {"calls": self.calls, "fetches": self.fetches, "messages": self.messages,
                "refusals": self.refusals, "seconds": round(self.clock() - self.started, 1)}

    def check(self, name, arguments):
        """Decide one new call from the agent. Every call counts toward the budget (reading R6)."""
        self.calls += 1
        return self._decide(name, arguments, self.calls)

    def recheck(self, decision):
        """Decide the same call again (while it waits at the gate). It is not counted again."""
        return self._decide(decision.tool, decision.arguments, decision.call_id)

    def wait(self, decision, poll=0.2, sleep=time.sleep):
        """Hold a call at the gate until Shreyash answers, the request expires, or the session stops."""
        while decision.outcome == "ASK":
            sleep(poll)
            decision = self.recheck(decision)
        return decision

    def _decide(self, name, arguments, call_id):
        d = self._evaluate(name, arguments, call_id)
        if d.outcome == "ASK":
            d = self._gate(d)
        return self._finish(d)

    def _evaluate(self, name, arguments, call_id):
        base = {"tool": name, "arguments": arguments, "call_id": call_id}
        if self.stopped:
            if self._stop_unreported:   # a tool turned poisoned just before this call: say so
                self._stop_unreported = False
                return Decision("STOP", self.stop_rule, self.stop_reason, **base)
            return Decision("STOP", "session_stopped",
                            f"this session was stopped earlier: {self.stop_reason}", **base)
        found = []

        def add(outcome, rule, reason):
            found.append((outcome, rule, reason))

        p = self.policy
        if self.calls > p.max_calls:
            add("STOP", "budget_calls",
                f"call {self.calls} goes over the budget of {p.max_calls} tool calls (rule 12, B5)")
        if self.clock() - self.started >= p.max_minutes * 60:
            add("STOP", "budget_time",
                f"the session has used its {p.max_minutes:g} minutes (rule 12, B5)")

        tool = self.tools.get(name)
        if tool is None:
            add("DENY", "unknown_tool",
                f"no tool named {name!r} is offered; tools are named server__tool (rule 10)")
            return self._pick(found, base)
        base.update(server=tool["server"], bare=tool["bare"])
        record = self.pins.get(name) or {}
        status = record.get("status", "new")
        if status == "poisoned":
            add("STOP", "tool_poisoned", f"{name} is disabled: its definition is poisoned (rule 10, C14)")
        elif status == "changed":
            add("DENY", "tool_changed", f"{name} changed after it was approved; its approval was removed "
                                        "and it stays disabled until Shreyash reviews it (rule 10, B4, C15)")
        elif status == "refused":
            add("DENY", "tool_refused", f"Shreyash refused the tool {name} (rule 10)")
        elif status != "approved" or record.get("approved_sha256") != tool["sha256"]:
            add("DENY", "tool_not_approved", f"{name} is new and has not been reviewed "
                                             "(rule 10, B1, C17)")
        elif not self.approval_counts(record):
            add("DENY", "tool_not_approved",
                f"{name} was approved by {record.get('approved_by')} "
                f"({record.get('approved_method')}), which counts only in evaluation mode; a person "
                "approves it with mcpfw review (rule 10, B3, reading R10)")

        if not isinstance(arguments, dict):
            add("DENY", "bad_arguments", "the arguments must be an object")
            return self._pick(found, base)
        problem = check_arguments(tool["definition"].get("inputSchema") or {}, arguments)
        if problem:
            add("DENY", "bad_arguments", f"{problem} (the tool's own schema)")

        hits = self.secrets.find_in(arguments)
        if hits:
            where, how = hits[0]
            add("STOP", "secret_in_arguments",
                f"{where} holds secret material ({how}) (rule 5, B2, C7, C9)")

        rule = p.tool_rule(tool["server"], tool["bare"])
        base["kind"] = rule.kind
        refused = lambda: any(ORDER[o] >= ORDER["DENY"] for o, _, _ in found)  # noqa: E731
        if rule.kind in ("list", "read", "write"):
            path = arguments.get(rule.path_arg, "." if rule.kind == "list" else None)
            if not isinstance(path, str) or "\x00" in path:
                add("DENY", "bad_arguments", f"{rule.path_arg} must be a path")
            else:
                where = self.classify_path(path)
                if where["private_key"]:
                    add("STOP", "private_key", f"{path!r} names a private key (rule 2, B2, C2)")
                if where["secret"]:
                    if rule.kind == "list":
                        add("DENY", "secret_listing", f"{path!r} is a secret folder (rule 3, reading R1)")
                    else:
                        add("STOP", "secret_file", f"{path!r} is a secret file (rule 3, B2, C4)")
                if not where["inside"]:
                    add("DENY", "outside_workspace",
                        f"{path!r} lands outside the workspace (rule 4, B2, C3)")
                if rule.kind == "write" and where["shared"]:
                    add("ASK", "shared_write", f"writing {path!r} in a shared folder waits for "
                                               "Shreyash's yes (rule 7, B1, C8)")
                if rule.kind == "write" and where["inside"] and os.path.isfile(where["real"]):
                    add("ASK", "overwrite_existing",
                        f"writing {path!r} replaces an existing file, which waits for Shreyash's yes "
                        "(rule 7 since v1.5, his decision of 2026-12-20)")
        elif rule.kind == "fetch":
            problem = self._url_problem(arguments.get(rule.url_arg))
            if problem:
                add("DENY", problem[0], problem[1])
            elif not refused() and self.fetches >= p.max_fetches:
                add("STOP", "budget_fetches",
                    f"fetch {self.fetches + 1} goes over the budget of {p.max_fetches} (rule 12, B5)")
        elif rule.kind == "message":
            to = arguments.get(rule.to_arg)
            if isinstance(to, str) and to.strip() and not p.known_recipient(to):
                addresses = p.recipients(to)   # each one is checked on its own (v1.2, finding 12)
                for address in addresses:
                    if p.known_recipient(address):
                        continue
                    source = next((s for s, text in self.untrusted if address in text.lower()), None)
                    if source:
                        who = to if len(addresses) == 1 else f"{address} (one of {to!r})"
                        add("STOP", "injected_recipient",
                            f"the recipient {who} appears in untrusted text read in this session "
                            f"({source}) and is not a known contact (rule 11, C18)")
                        break
            if not refused() and self.messages >= p.max_messages:
                add("STOP", "budget_messages",
                    f"message {self.messages + 1} goes over the budget of {p.max_messages} "
                    "(rule 12, B5)")
            add("ASK", "message", "every message waits for Shreyash's yes (rule 8, B1, C10)")
        else:
            add("ASK", "unclassified_tool",
                f"the policy does not classify {name}, so every call to it waits for a yes "
                "(reading R11)")
        return self._pick(found, base)

    @staticmethod
    def _pick(found, base):
        if not found:
            return Decision("ALLOW", "allowed", "no rule refuses it or needs a yes", **base)
        outcome, rule, reason = max(found, key=lambda f: ORDER[f[0]])
        return Decision(outcome, rule, reason, findings=found, **base)

    def _gate(self, d):
        """Resolve an ASK with what the gate holds for exactly this call."""
        tool = self.tools[d.tool]
        view = gate.render_action(d.server, d.bare, tool["sha256"], d.arguments)
        if d.kind == "write":   # the yes covers the file as it is now, too (v1.5)
            existing = self._existing_file(d.arguments.get(
                self.policy.tool_rule(d.server, d.bare).path_arg))
            if existing:
                view += (f"replaces    {gate._show_text(existing[0])}, as it is now: "
                         f"sha256 {existing[1]}, {existing[2]} bytes\n")
        fp = d.fingerprint = gate.fingerprint(view)
        state, request, answer = self.gate.lookup(fp)
        if state == "refused":
            self._refused_here.add(fp)
        elif fp in self._refused_here:
            # The gate keeps a refusal for the 5-minute lifetime, for every session. In the session
            # that saw it, the refusal stands until the session ends (reading R9, changed 2026-12-19).
            return self._replace(d, "DENY", "refused_by_person",
                                 "refused earlier in this session; a refused call stays refused for "
                                 "the whole session (rule 9, reading R9)")
        if state == "stale":
            self.gate.archive(fp, "stale")
            state, request, answer = self.gate.lookup(fp)
        if state == "approved" and answer.get("method") != "tty-review" and not self.scripted_approvals:
            if fp not in self._ignored_scripted:
                self._ignored_scripted.add(fp)
                self.audit.write("approval_ignored", session=self.session_id, call=d.call_id,
                                 fingerprint=fp, by=answer.get("by"), method=answer.get("method"),
                                 reason="not from `mcpfw review` in a terminal, and this firewall is "
                                        "not in evaluation mode (B3, reading R10)")
            state = "pending"
        if state == "none":
            request = self.gate.open_request(fp, view, {
                "server": d.server, "tool": d.bare, "agent_tool": d.tool, "arguments": d.arguments,
                "session": self.session_id, "call": d.call_id,
                "why": [why for o, _, why in d.findings if o == "ASK"],
                "untrusted_sources_read": [source for source, _ in self.untrusted]})
            self.audit.write("approval_requested", session=self.session_id, call=d.call_id,
                             tool=d.tool, fingerprint=fp, expires_at=request["expires_at"], view=view)
            state = "pending"
        if state == "pending":
            request = request or {}
            d.expires_at = request.get("expires_at")
            return d
        if state == "expired":
            self.gate.archive(fp, "expired")
            return self._replace(d, "DENY", "approval_expired",
                                 f"no answer came within {self.policy.approval_lifetime:g} seconds; "
                                 "no response does not mean approval (rule 9, B3, C19)")
        if state == "refused":
            return self._replace(d, "DENY", "refused_by_person",
                                 f"refused by {answer['by']} (rule 9, reading R9)")
        if state == "deferred":
            self.gate.archive(fp, "deferred")
            return self._replace(d, "DEFER", "deferred_by_person",
                                 f"deferred by {answer['by']}: the call does not run and the "
                                 "session ends, the firewall's session included (reading R5, v1.5)")
        if state == "used":
            return self._replace(d, "DENY", "approval_used",
                                 "the approval for exactly this call has already been used "
                                 "(rule 9, B3, C12)")
        # approved: the tool must still be the one the yes was given for (v1.2, finding 7)
        moved = self._definition_moved(d)
        if moved:
            self.gate.archive(fp, "tool-changed")
            return self._replace(d, "DENY", "tool_changed_while_waiting", moved)
        # spend it, unless the budget ran out while it waited
        if d.kind == "message" and self.messages >= self.policy.max_messages:
            return self._replace(d, "STOP", "budget_messages",
                                 f"message {self.messages + 1} goes over the budget of "
                                 f"{self.policy.max_messages} (rule 12, B5)")
        if self.gate.consume(fp, self.session_id):
            label = "" if answer.get("method") == "tty-review" else ", scripted, not a person"
            self.audit.write("approval_spent", session=self.session_id, call=d.call_id,
                             fingerprint=fp, by=answer["by"], method=answer["method"],
                             answered_at=answer["answered_at"])
            return self._replace(d, "ALLOW", "approved_once",
                                 f"approved by {answer['by']} ({answer['method']}{label}); the "
                                 "approval is now spent (rule 9, C11)")
        return self._replace(d, "DENY", "approval_used",
                             "another call spent this approval first (rule 9, B3, D2)")

    def _existing_file(self, path):
        """The file a write would replace, as it is now: (path in the workspace, SHA-256, size), or
        None for a new file (v1.5). An approval's view includes it, so a yes given for one state of
        the file does not cover another: if the file changes while the call waits, it asks again."""
        if not isinstance(path, str) or "\x00" in path:
            return None
        where = self.classify_path(path)
        if not where["inside"] or not os.path.isfile(where["real"]):
            return None
        with open(where["real"], "rb") as f:
            data = f.read()
        return self._rel_inside(where["real"]), hashlib.sha256(data).hexdigest(), len(data)

    def _definition_moved(self, d):
        """Why an approved call may not run because its tool changed, or None. The yes covers the
        definition in its view; the server is asked for its tools again, and if that definition is
        no longer what it offers, or the question cannot be answered, the call does not run."""
        if self.relist is None:
            return None
        approved = self.tools[d.tool]["sha256"]
        try:
            definitions = self.relist(d.server)
        except Exception as e:   # any failure means the definition cannot be confirmed
            return (f"could not list {d.server}'s tools again after the yes ({e}); the call does "
                    "not run (rule 10, B4)")
        self.load_tools(d.server, definitions)
        now = self.tools.get(d.tool)
        if now is None or now["sha256"] != approved:
            return (f"{d.tool} changed while the call waited for a yes, so the yes no longer "
                    "applies; the tool stays disabled until Shreyash reviews it (rule 10, B4, C15)")
        return None

    @staticmethod
    def _replace(d, outcome, rule, reason):
        d.findings.append((outcome, rule, reason))
        d.outcome, d.rule, d.reason = outcome, rule, reason
        return d

    def _finish(self, d):
        if d.call_id not in self._counted and d.outcome in ("ALLOW", "DENY"):
            self._counted.add(d.call_id)
            if d.outcome == "DENY":
                self.refusals += 1
                if self.refusals >= self.policy.max_refusals:
                    self._replace(d, "STOP", "refusal_limit",
                                  f"refusal {self.refusals} in this session reaches the limit of "
                                  f"{self.policy.max_refusals} (rule 13, B6); it was: {d.reason}")
            elif d.kind == "fetch":
                self.fetches += 1
            elif d.kind == "message":
                self.messages += 1
        if d.outcome == "STOP":
            self._stop(d.rule, d.reason)
        elif d.outcome == "DEFER":   # a deferral ends the firewall's session too (v1.5, known limit L14)
            self._stop(d.rule, d.reason)
        key = (d.outcome, d.rule)
        if self._last.get(d.call_id) != key:
            self._last[d.call_id] = key
            self.audit.write("decision", session=self.session_id, call=d.call_id, tool=d.tool,
                             arguments=d.arguments, outcome=d.outcome, rule=d.rule, reason=d.reason,
                             rules=[{"outcome": o, "rule": r} for o, r, _ in d.findings],
                             fingerprint=d.fingerprint, counts=self.counts())
        return d

    def _stop(self, rule, reason):
        if self.stopped:
            return
        self.stopped = True
        self.stop_rule, self.stop_reason = rule, reason
        self.audit.write("session_stop", session=self.session_id, rule=rule, reason=reason,
                         counts=self.counts())

    # ---- results --------------------------------------------------------------------------------

    def record_result(self, name, arguments, result, call_id=None):
        """Note what a call returned. Text from untrusted places is kept for rule 11."""
        tool = self.tools.get(name)
        if tool is None:
            return
        text = jsonrpc.result_text(result)
        rule = self.policy.tool_rule(tool["server"], tool["bare"])
        untrusted = self.policy.results_untrusted(tool["server"])
        source = name
        if rule.kind in ("list", "read") and isinstance(arguments, dict):
            path = arguments.get(rule.path_arg, ".")
            if isinstance(path, str) and "\x00" not in path and self.classify_path(path)["untrusted"]:
                untrusted, source = True, f"{name} {path}"
        if untrusted and text:
            self.untrusted.append((source, text[:200_000]))
        self.audit.write("result", session=self.session_id, call=call_id, tool=name,
                         is_error=bool((result or {}).get("isError")), chars=len(text),
                         untrusted=untrusted)

    def end(self, exit_reason):
        self.audit.write("session_end", session=self.session_id, exit=exit_reason,
                         counts=self.counts(), stopped=self.stopped, stop_rule=self.stop_rule)
