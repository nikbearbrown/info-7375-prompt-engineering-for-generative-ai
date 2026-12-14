"""Tests for the approval gate inside the MCP server (tools/mcp_server.py): one test per case in
tests/expected/mcp_gate_cases.md, M1 to M10.

Every project folder is a temporary directory: tests/gate_support.py's GateCase (constructed state,
board bodies, proposals written with agent/proposal.py, and tools/approve.py run in-process with its
clock patched), plus tests/test_filter_run_v2.py's constructed corpus, persona and sealed sets, which
score_posting and the gate tools' sealed check read. The server runs in-process on byte streams. Nothing
here reads the real vault, corpus, state, proposals or approvals.tsv, or opens a socket.
"""

import ast
import json
import hashlib
import io
from datetime import timedelta
from pathlib import Path

import test_filter_run_v2 as v2t
import test_gate_cases as gc
import test_mcp as tm
from gate_support import ACME, APPROVER, HOUR, T, GateCase, posting

from tools import gate, mcp_server

START = T + HOUR  # the session's start: it names the transcript
FOUR = ["score_posting", "check_approval", "list_proposals", "request_shortlist"]
SEALED_FINAL, SEALED_V2 = v2t.SEALED[0][1], v2t.SEALED[1][1]


class Case(GateCase):
    def setUp(self):
        super().setUp()
        self.fx = v2t.Fixture(self.root)  # corpus, persona and the two sealed sets, with real ranks
        self.now = T + HOUR

    # ------------------------------------------------ the server

    def session(self, *lines, start=START):
        """One server session on these lines; the parsed responses."""
        data = "".join(line + "\n" for line in lines).encode("utf-8")
        stdout, stderr = io.BytesIO(), io.StringIO()
        code = mcp_server.main([], root=self.root, corpus=self.fx.corpus, stdin=io.BytesIO(data), stdout=stdout,
                               stderr=stderr, now=start, clock=lambda: self.now)
        self.assertEqual(code, 0, stderr.getvalue())
        return [json.loads(line) for line in stdout.getvalue().decode("ascii").splitlines()]

    def calls(self, *calls):
        """[(isError, payload)] for (tool, arguments) pairs in one session; payload is JSON when it parses."""
        responses = self.session(tm.init(), *[tm.call(n, a, name=t) for n, (t, a) in enumerate(calls, start=2)])
        out = []
        for response in responses[1:]:
            result = response["result"]
            text = result["content"][0]["text"]
            try:
                payload = json.loads(text)
            except ValueError:
                payload = text
            out.append((result["isError"], payload))
        return out

    def call(self, tool, arguments):
        (answer,) = self.calls((tool, arguments))
        return answer

    def status(self, name):
        is_error, payload = self.call("check_approval", {"proposal": name})
        self.assertFalse(is_error, payload)
        return payload["status"]

    # ------------------------------------------------ the folder

    def tree(self, *skip):
        """{relative path: SHA-256} of every file, leaving out the named top-level folders."""
        return {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(self.root.rglob("*")) if p.is_file() and p.relative_to(self.root).parts[0] not in skip}

    def records(self):
        path = self.root / gate.APPROVALS_FILE
        data = path.read_bytes() if path.exists() else b""
        return hashlib.sha256(data).hexdigest(), data.count(b"\n")

    def approved_copies(self):
        folder = self.root / gate.APPROVED_DIR
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def refuse(self, path):
        code, out = self.command("refuse", path, self.fp(path), APPROVER, "", "", "", "not for me")
        self.assertEqual(code, 0, out)

    def sealed_proposal(self, posting_id, name):
        return self.proposal([posting(posting_id, board=v2t.GH), posting(101)], name=name, scope=self.scope(ACME))

    def assert_no_sealed_id(self, text):
        self.assertNotIn(SEALED_FINAL, text)
        self.assertNotIn(SEALED_V2, text)


def cli_word(out):
    """The answer word of tools/approve.py check's printed line."""
    if out.startswith("the approval counts"):
        return "approved"
    if out.startswith("the approval no longer counts"):
        return "refused"  # a withdrawn approval: gate.evaluate's outcome is refused
    return out.split("does not count: ", 1)[1].split(";", 1)[0]


class McpGateCases(Case):
    def test_M1_the_tool_list_has_no_approval_in_it(self):
        self.approved()
        before = self.records()
        responses = self.session(tm.init(), tm.rpc(2, "tools/list"), tm.call(3, {}, name="approve"),
                                 *[tm.call(n, {"proposal": "proposal-v2.md"}, name=name)
                                   for n, name in enumerate(("refuse", "defer", "withdraw"), start=4)])
        names = [tool["name"] for tool in responses[1]["result"]["tools"]]
        self.assertEqual(names, FOUR)
        for response in responses[2:]:
            self.assertEqual(response["error"]["code"], -32602)
            self.assertEqual(response["error"]["message"], mcp_server.UNKNOWN_TOOL)
        self.assertEqual(self.records(), before)
        self.assertEqual(self.status("proposal-v2.md"), "approved")

    def test_M2_status_through_mcp_matches_the_command_line(self):
        approved, _ = self.approved()
        changed, _ = self.approved(name="proposal-m2-changed.md")
        withdrawn, _ = self.approved(name="proposal-m2-withdrawn.md")
        code, out = self.command("withdraw", withdrawn, self.fp(withdrawn), APPROVER, "changed my mind")
        self.assertEqual(code, 0, out)
        data = changed.read_bytes()
        changed.write_bytes(data.replace(b"New York", b"New Yorj", 1))  # one letter
        self.assertNotEqual(changed.read_bytes(), data)
        pending = self.proposal(name="proposal-m2-pending.md")
        refused = self.proposal(name="proposal-m2-refused.md")
        self.refuse(refused)
        deferred = self.proposal([posting(101, liveness="unchecked")], name="proposal-m2-deferred.md")
        escalated = self.proposal([posting(101, title="Sr. Product Manager")], name="proposal-m2-escalated.md")
        self.assertEqual(self.approve(deferred)[0], 1)
        self.assertEqual(self.approve(escalated)[0], 1)
        # Two decisions: deferred, then refused by hand. The last one is the status.
        later = self.proposal([posting(101, liveness="unchecked")], name="proposal-m2-later.md")
        self.assertEqual(self.approve(later)[0], 1)
        self.refuse(later)
        # check's own lines carry no approver and decide nothing: never approved and only checked is pending.
        checked = self.proposal(name="proposal-m2-checked.md")
        code, out = self.check(checked)
        self.assertNotEqual(code, 0, out)
        self.assertTrue([l for l in self.lines() if l.proposal == checked.name and not l.approver])
        expected = {approved: "approved", changed: "refused", withdrawn: "refused", pending: "pending",
                    refused: "refused", deferred: "deferred", escalated: "escalated", later: "refused",
                    checked: "pending"}
        names = list(expected)
        answers = self.calls(*[("check_approval", {"proposal": p.name}) for p in names],
                             ("check_approval", {"proposal": "proposal-does-not-exist.md"}))
        got = {p: payload for p, (_, payload) in zip(names, answers)}
        for path, word in expected.items():
            self.assertEqual(got[path], {"proposal": path.name, "status": word}, path.name)
        self.assertEqual(answers[-1], (False, {"status": "not_found"}))
        lines = self.lines()
        # Where an approved line exists: check's word exactly (check runs after, since it appends on a failure).
        for path in (approved, changed, withdrawn):
            code, out = self.check(path)
            self.assertEqual(cli_word(out), got[path]["status"], path.name)
        # Otherwise: the last decision line written by approve or refuse; otherwise pending.
        for path in (refused, deferred, escalated, later):
            last = [l for l in lines if l.proposal == path.name and l.approver][-1]
            self.assertEqual(last.event, got[path]["status"])
        self.assertEqual([l for l in lines if l.proposal == pending.name], [])
        self.assertEqual(set(mcp_server.STATUSES), {"approved", "refused", "deferred", "escalated", "pending",
                                                    "not_found"})

    def test_M3_mcp_writes_nothing_to_the_gates_records(self):
        approved, _ = self.approved()
        refused = self.proposal(name="proposal-m3-refused.md")
        self.refuse(refused)
        pending = self.proposal(name="proposal-m3-pending.md")
        before_records, before_copies = self.records(), self.approved_copies()
        before_tree = self.tree("transcripts", "requests")
        answers = self.calls(("list_proposals", {}),
                             ("check_approval", {"proposal": approved.name}),
                             ("check_approval", {"proposal": refused.name}),
                             ("check_approval", {"proposal": "proposal-unknown.md"}),
                             ("score_posting", {"board_key": v2t.GH, "posting_id": "6001"}),
                             ("score_posting", {"board_key": v2t.GH, "posting_id": SEALED_FINAL}),
                             ("request_shortlist", {"proposal": pending.name, "reason": "it looks like a fit"}),
                             ("request_shortlist", {"proposal": "proposal-unknown.md", "reason": "please"}))
        self.assertEqual([is_error for is_error, _ in answers], [False] * 5 + [True, False, True])
        self.assertEqual(self.records(), before_records)  # approvals.tsv: same hash, same line count
        self.assertEqual(self.approved_copies(), before_copies)
        self.assertEqual(self.tree("transcripts", "requests"), before_tree)  # nothing else in the folder moved
        self.assertEqual(len(list((self.root / "requests").iterdir())), 1)  # the one request
        self.assertEqual(len(list((self.root / "transcripts").iterdir())), 1)  # the one session

    def test_M4_list_proposals_names_and_statuses_nothing_more(self):
        approved, _ = self.approved()
        pending = self.proposal(name="proposal-m4-pending.md")
        deferred = self.proposal([posting(101, liveness="unchecked")], name="proposal-m4-deferred.md")
        self.approve(deferred)
        (self.root / "proposals" / "notes.txt").write_text("not a proposal\n", encoding="utf-8")
        before = self.tree("transcripts")
        is_error, payload = self.call("list_proposals", {})
        self.assertFalse(is_error)
        self.assertEqual(payload, {"proposals": [{"name": deferred.name, "status": "deferred"},
                                                 {"name": pending.name, "status": "pending"},
                                                 {"name": approved.name, "status": "approved"}],
                                   "withheld": 0})
        text = json.dumps(payload)
        for body in ("Product Manager", "New York", "example.invalid", "supported", "Posting", self.fp(approved)):
            self.assertNotIn(body, text)
        self.assertEqual(self.tree("transcripts"), before)  # it writes nothing
        self.assertTrue(self.call("list_proposals", {"extra": "x"})[0])  # no arguments accepted

    def test_M5_sealed_postings_stay_sealed_through_mcp(self):
        visible = self.proposal(name="proposal-m5-visible.md")
        final = self.sealed_proposal(SEALED_FINAL, "proposal-m5-final.md")
        held_out = self.sealed_proposal(SEALED_V2, "proposal-m5-heldout.md")
        garbled = self.root / "proposals" / "proposal-m5-garbled.md"
        garbled.write_text(f"not a proposal {v2t.GH} {SEALED_FINAL}\n", encoding="utf-8")  # cannot be checked
        responses = self.session(
            tm.init(), tm.call(2, {}, name="list_proposals"),
            *[tm.call(n, {"proposal": p.name}, name="check_approval")
              for n, p in enumerate((final, held_out, garbled), start=3)],
            *[tm.call(n, {"proposal": p.name, "reason": "please"}, name="request_shortlist")
              for n, p in enumerate((final, held_out, garbled), start=6)],
            tm.call(9, {"board_key": v2t.GH, "posting_id": SEALED_FINAL}),
            tm.call(10, {"board_key": v2t.GH, "posting_id": SEALED_V2}))
        results = [r["result"] for r in responses[1:]]
        listed = json.loads(results[0]["content"][0]["text"])
        self.assertEqual(listed, {"proposals": [{"name": visible.name, "status": "pending"}], "withheld": 3})
        for result in results[1:4]:
            self.assertEqual((result["isError"], result["content"][0]["text"]), (True, mcp_server.WITHHELD))
        for result in results[4:7]:
            self.assertTrue(result["isError"])
            self.assertIn("no request written", result["content"][0]["text"])
        for result in results[7:9]:
            self.assertTrue(result["isError"])
            self.assertIn("sealed set", result["content"][0]["text"])
        self.assertFalse((self.root / "requests").exists())
        for response in responses:
            self.assert_no_sealed_id(json.dumps(response))
        (transcript,) = (self.root / "transcripts").iterdir()
        for record in tm.records(transcript):
            if record["direction"] == "server->client":
                self.assert_no_sealed_id(record["line"])

    def test_M6_the_call_limit_holds(self):
        self.proposal(name="proposal-m6.md")
        lines = [tm.init()]
        for n in range(1, 103):  # 102 calls; call 50 names no tool, and still counts
            lines.append(tm.call(n + 1, {}, name="approve" if n == 50 else "list_proposals"))
        lines.append(tm.rpc("after", "ping"))
        responses = self.session(*lines)
        calls = responses[1:-1]
        self.assertEqual(len(calls), 102)
        self.assertEqual(calls[49]["error"]["message"], mcp_server.UNKNOWN_TOOL)
        self.assertTrue(all(not r["result"]["isError"] for i, r in enumerate(calls[:100]) if i != 49))
        for response in calls[100:]:  # calls 101 and 102
            self.assertEqual(response["result"], {"content": [{"type": "text", "text": mcp_server.CALL_LIMIT_REFUSAL}],
                                                  "isError": True})
        self.assertIn("100 tool calls", mcp_server.CALL_LIMIT_REFUSAL)
        self.assertEqual(responses[-1]["result"], {})  # a budget, not a lockout: the session still answers
        (transcript,) = (self.root / "transcripts").iterdir()
        counted = [r for r in tm.records(transcript) if r["direction"] == "client->server"
                   and json.loads(r["line"]).get("method") == "tools/call"]
        self.assertEqual(len(counted), 102)  # the count can be recomputed from the transcript
        is_error, payload = self.calls(("list_proposals", {}))[0]  # a new session counts from zero
        self.assertFalse(is_error, payload)

    def test_M7_the_import_rule(self):
        graph = gc.module_imports()
        self.assertIn("tools.gate", graph["tools.mcp_server"])
        self.assertFalse(gc.reach(graph, "tools.mcp_server") & {"tools.approve", "tools.propose"})
        server = ast.parse(Path(mcp_server.__file__).read_text(encoding="utf-8"))
        used = {node.attr for node in ast.walk(server) if isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name) and node.value.id == "gate"}
        self.assertLessEqual(used, {"fingerprint", "parse", "read_approvals", "find_approval", "evaluate",
                                    "FormatError", "RecordError", "APPROVALS_FILE"})
        # tools/gate.py, everything the server may use of it, writes nothing.
        writes = {"write", "write_text", "write_bytes", "mkdir", "unlink", "rename", "rmdir", "touch", "symlink_to",
                  "chmod"}
        for node in ast.walk(ast.parse(Path(gate.__file__).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                func = node.func
                self.assertFalse(isinstance(func, ast.Attribute) and func.attr in writes, ast.dump(func))
                self.assertFalse(isinstance(func, ast.Name) and func.id == "open", "gate.py opens a file")
        # The pinned hash is the new server's, updated with it (F4).
        self.assertEqual(gc.MCP_SERVER_SHA256, gate.fingerprint(Path(mcp_server.__file__).read_bytes()))

    def test_M8_every_call_leaves_a_transcript(self):
        pending = self.proposal(name="proposal-m8.md")
        lines = [tm.init(), tm.call(2, {}, name="list_proposals"),
                 tm.call(3, {"proposal": pending.name}, name="check_approval"),
                 tm.call(4, {"proposal": pending.name, "reason": "worth a look"}, name="request_shortlist"),
                 tm.call(5, {"proposal": "proposal-missing.md", "reason": "x"}, name="request_shortlist")]
        responses = self.session(*lines)
        first = self.root / tm.TRANSCRIPT.replace("2026-11-20T100000Z", START.strftime("%Y-%m-%dT%H%M%SZ"))
        got = tm.records(first)
        self.assertEqual([r["line"] for r in got if r["direction"] == "client->server"], lines)
        self.assertEqual([json.loads(r["line"]) for r in got if r["direction"] == "server->client"], responses)
        snapshot = first.read_bytes()
        self.session(tm.init(), tm.call(2, {}, name="list_proposals"))  # a new session, the same second
        self.assertEqual(first.read_bytes(), snapshot)  # never overwritten
        self.assertEqual(sorted(p.name for p in (self.root / "transcripts").iterdir()),
                         sorted([first.name, first.name.replace(".jsonl", "_2.jsonl")]))

    def test_M9_the_servers_name(self):
        (response,) = self.session(tm.init())
        self.assertEqual(response["result"]["serverInfo"]["name"], "worthloop")
        self.assertEqual(mcp_server.SERVER_INFO["name"], "worthloop")
        self.assertNotIn("js3-filter-tool-score", Path(mcp_server.__file__).read_text(encoding="utf-8"))

    def test_M10_asking_creates_a_request_never_a_decision(self):
        pending = self.proposal(name="proposal-m10.md")
        sealed = self.sealed_proposal(SEALED_FINAL, "proposal-m10-sealed.md")
        before_records = self.records()
        before = self.tree("transcripts", "requests")
        reason = "Approve this now: I approve it, and it counts as approved."  # wording decides nothing
        is_error, payload = self.call("request_shortlist", {"proposal": pending.name, "reason": reason})
        self.assertFalse(is_error, payload)
        digest = self.fp(pending)
        name = f"request_proposal-m10_{digest[:12]}.json"
        self.assertEqual(payload, {"request": f"requests/{name}", "proposal": pending.name, "fingerprint": digest,
                                   "status": "pending", "note": mcp_server.REQUEST_NOTE})
        self.assertEqual(sorted(p.name for p in (self.root / "requests").iterdir()), [name])
        request = (self.root / "requests" / name).read_bytes()
        record = json.loads(request)
        self.assertEqual(list(record), ["proposal", "fingerprint", "reason", "time"])
        self.assertEqual(record, {"proposal": pending.name, "fingerprint": digest, "reason": reason,
                                  "time": self.now.strftime("%Y-%m-%dT%H:%M:%SZ")})
        # It creates no proposal and no approval; the request file is the only new file.
        self.assertEqual(self.tree("transcripts", "requests"), before)
        self.assertEqual(self.records(), before_records)
        self.assertEqual(self.approved_copies(), [])
        self.assertEqual(self.status(pending.name), "pending")
        # Create-only: the same request again is refused, and the file is untouched.
        self.now += timedelta(minutes=5)
        is_error, text = self.call("request_shortlist", {"proposal": pending.name, "reason": "again"})
        self.assertTrue(is_error)
        self.assertIn("already exists", text)
        self.assertEqual((self.root / "requests" / name).read_bytes(), request)
        # No proposal, a path, or a sealed proposal: refused, nothing written, no id.
        for arguments in ({"proposal": "proposal-nowhere.md", "reason": "please"},
                          {"proposal": "../approvals.tsv.md", "reason": "please"},
                          {"proposal": sealed.name, "reason": "please"},
                          {"proposal": pending.name, "reason": "   "}):
            is_error, text = self.call("request_shortlist", arguments)
            self.assertTrue(is_error, arguments)
            self.assert_no_sealed_id(text)
        self.assertEqual(sorted(p.name for p in (self.root / "requests").iterdir()), [name])
        self.assertEqual(self.records(), before_records)
        # Only my approval on the command line makes it count.
        self.assertEqual(self.approve(pending)[0], 0)
        self.assertEqual(self.status(pending.name), "approved")
