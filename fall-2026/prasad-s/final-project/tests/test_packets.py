"""Packets, the handoff to outbox/, and the Python 3.11 fix: one test per case in
tests/expected/packet_cases.md, K1 to K10 (FINAL_CONTRACT.md §3; DECISIONS.md D3, D7, D8; GATE.md v0.9 §5).

Every project folder is a temporary directory: tests/gate_support.py's GateCase (constructed state, board
bodies, tools/approve.py in-process with its clock patched) plus tests/test_filter_run_v2.py's constructed
corpus, persona and two sealed sets with real ranks. The constructed proposal is built by tools/propose.py
constructed from a copy of supervised/constructed/packet_postings_constructed.json; K8's proposal by
tools/propose.py p1 from a constructed shortlist over the constructed corpus. tools/packet.py and
tools/handoff.py run in-process, the handoff's clock patched too. Nothing here reads the real vault,
corpus, state, proposals, packets, outbox or approvals.tsv, or opens a socket. Every test checks one
example that works and one that must refuse or be caught.
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import support
import test_filter_run_v2 as v2t
import test_mcp as tm
import test_mcp_gate as tmg
from gate_support import APPROVER, HOUR, T, T_TEXT, GateCase
from test_gate_cases import MCP_SERVER_SHA256, module_imports, reach
from test_notes import NotesCase

from agent import policy as policy_module
from agent.policy import R_WRITE_HANDOFF, Policy, PolicyRefusal
from agent.tool_layer import ToolLayer
from tools import approve, gate, handoff, measure, packet, propose

PROJECT = support.JS1
POSTINGS = "supervised/constructed/packet_postings_constructed.json"
BOARD, POSTING_ID = "constructed:packet-demo", "C-0001"
CLAIMS = ("target_titles\tProduct Manager\tAlex Rivera is looking for Product Manager roles, and this title names one.\n"
          "locations\tNew York\tAlex Rivera can work in New York, where this posting is.\n")
MISREADING = "max_years_required\t3\tAlex has 3 years of product experience.\n"  # D8's example: passes code, false
SEALED_FINAL, SEALED_V2 = v2t.SEALED[0][1], v2t.SEALED[1][1]
SHORTLIST_HEADER = ("position\tboard_key\tid\ttitle\tlocation\tverdict\tC1\tC2\tC3\tC4\tC4_reason\tscore\ttitle_match\t"
                    "location_match\tskills_found\tmissing\tclosest_call")
JUSTIFICATIONS_HEADER = "position\tboard_key\tid\tclaim_no\tclaim\tfield"


class PacketCase(GateCase):
    """A temporary project folder with the constructed corpus, persona and sealed sets, and the
    constructed proposal built from a copy of the constructed postings file."""

    def setUp(self):
        super().setUp()
        self.fx = v2t.Fixture(self.root)  # corpus, persona, both sealed sets with real ranks
        target = self.root / POSTINGS
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(PROJECT / POSTINGS, target)
        self.now = T + HOUR
        patcher = mock.patch.object(handoff, "system_now", side_effect=lambda: self.now)
        patcher.start()
        self.addCleanup(patcher.stop)

    # ------------------------------------------------ building

    def constructed_proposal(self):
        code, out = self.propose("constructed", "--postings", str(self.root / POSTINGS), "--clock", T_TEXT)
        self.assertEqual(code, 0, out)
        return self.root / "proposals" / "proposal-constructed-1.md"

    def claims(self, text, name="claims.tsv"):
        path = self.root / "claims" / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def build(self, proposal, claims_text=CLAIMS, board=BOARD, posting_id=POSTING_ID):
        """tools/packet.py in-process: (exit code, everything it printed)."""
        out = io.StringIO()
        claims = self.claims(claims_text)
        code = packet.main([str(proposal), "--board", board, "--id", posting_id, "--claims", str(claims),
                            "--root", str(self.root)], stdout=out)
        return code, out.getvalue()

    def built(self, proposal=None, claims_text=CLAIMS, **kwargs):
        proposal = proposal or self.constructed_proposal()
        code, out = self.build(proposal, claims_text, **kwargs)
        self.assertEqual(code, 0, out)
        return self.root / "packets" / out.split()[1].split("/", 1)[1]

    def approve_packet(self, path, *answers):
        return self.command("approve", path, self.fp(path), APPROVER, *(answers or ("constructed",)))

    def approved_packet(self, claims_text=CLAIMS):
        path = self.built(claims_text=claims_text)
        code, out = self.approve_packet(path)
        self.assertEqual(code, 0, out)
        return path

    def hand_off(self, path, *extra):
        out = io.StringIO()
        code = handoff.main([str(path), "--root", str(self.root), *extra], stdout=out)
        return code, out.getvalue()

    # ------------------------------------------------ looking

    def tree(self):
        """{relative path: SHA-256} of every file in the project folder."""
        return {p.relative_to(self.root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(self.root.rglob("*")) if p.is_file()}

    def receipts(self):
        path = self.root / "outbox" / "receipts.tsv"
        if not path.exists():
            return []
        return [dict(zip(handoff.COLUMNS, line.split("\t"))) for line in path.read_text(encoding="utf-8").split("\n")[:-1]]

    def approvals_bytes(self):
        path = self.root / gate.APPROVALS_FILE
        return path.read_bytes() if path.exists() else b""


# ---------------------------------------------------------------- K1

class K1(PacketCase):
    def test_K1_building_a_packet(self):
        # The constructed postings file Claude Code wrote: labeled constructed in its name and content, one
        # posting (the cap is 10), no planted "Clock:" text, no pay or authorization quote.
        text = (PROJECT / POSTINGS).read_text(encoding="utf-8")
        given = json.loads(text)
        self.assertIn("constructed", Path(POSTINGS).name)
        self.assertTrue(given["constructed"].startswith("CONSTRUCTED"))
        self.assertEqual(len(given["postings"]), 1)
        self.assertNotIn("Clock", text)
        self.assertFalse({"pay", "work_authorization"} & set(given["postings"][0]))
        self.assertIn("(constructed)", given["postings"][0]["title"])
        self.assertIn("example.invalid", given["postings"][0]["url"])

        proposal = self.constructed_proposal()
        before = self.tree()
        code, out = self.build(proposal)
        self.assertEqual(code, 0, out)
        path = self.root / "packets" / "packet-constructed-1.md"
        self.assertEqual(out, f"created packets/packet-constructed-1.md (sha256 {self.fp(path)})\n")
        after = self.tree()
        self.assertEqual(set(after) - set(before), {"packets/packet-constructed-1.md", "claims/claims.tsv"} - set(before))
        self.assertEqual({k: v for k, v in after.items() if k in before and k != "claims/claims.tsv"},
                         {k: v for k, v in before.items() if k != "claims/claims.tsv"})  # nothing else changed

        lines = path.read_text(encoding="utf-8").split("\n")
        source = proposal.read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines[0], "Packet: packet-constructed-1.md")
        self.assertEqual(lines[2], "Source proposal: proposal-constructed-1.md")
        self.assertEqual(lines[3], f"Source fingerprint: {self.fp(proposal)}")
        self.assertEqual(lines[4], source[3])  # the observation line, with the constructed clock, unchanged
        self.assertIn("labeled constructed", lines[4])
        self.assertEqual(lines[5], "Constructed: yes — built from a constructed proposal")
        self.assertEqual(lines[6], source[4])  # the Scope line, unchanged
        block = source[source.index("## Posting 1") + 1:-1]
        start = lines.index("## Posting") + 1
        self.assertEqual(lines[start:start + len(block)], block)  # the posting's lines, byte for byte
        self.assertEqual(lines[start + len(block):start + len(block) + 2], ["", "## Claims"])
        self.assertEqual(lines[start + len(block) + 2:start + len(block) + 5],
                         ["Claim 1 cites: target_titles", 'Claim 1 value: "Product Manager"',
                          'Claim 1 sentence: "Alex Rivera is looking for Product Manager roles, and this title names one."'])
        parsed = gate.parse_packet(path.read_bytes())
        self.assertEqual([(c.field, c.value) for c in parsed.claims],
                         [("target_titles", "Product Manager"), ("locations", "New York")])

        # Two packets never collide: a second build gets the next name; the first is untouched.
        first = path.read_bytes()
        self.assertEqual(self.build(proposal)[0], 0)
        self.assertTrue((self.root / "packets" / "packet-constructed-2.md").is_file())
        self.assertEqual(path.read_bytes(), first)

        # Refusals write nothing.
        before = self.tree()
        for label, argv, expected in (
                ("not in the proposal", dict(posting_id="C-9999"), "holds no posting with that board key and id"),
                ("in the final's sealed set", dict(board=v2t.GH, posting_id=SEALED_FINAL), "in a sealed set"),
                ("in JS3's v2 sealed set", dict(board=v2t.GH, posting_id=SEALED_V2), "in a sealed set")):
            with self.subTest(label):
                code, out = self.build(proposal, **argv)
                self.assertEqual(code, 2, out)
                self.assertIn(expected, out)
                self.assertIn("nothing written", out)
                self.assertNotIn(argv["posting_id"], out)  # the id is never printed
                self.assertEqual(self.tree(), before)
        with self.subTest("a proposal under proposals/approved/"):
            copy = self.root / "proposals" / "approved" / "x.md"
            copy.parent.mkdir()
            copy.write_bytes(proposal.read_bytes())
            before = self.tree()
            code, out = self.build(copy)
            self.assertEqual(code, 2)
            self.assertIn("no proposal file directly in proposals/", out)
            self.assertEqual(self.tree(), before)
        with self.subTest("create-only: an existing packet is never overwritten"):
            with mock.patch.object(packet, "next_name", return_value="packet-constructed-1.md"):
                code, out = self.build(proposal)
            self.assertEqual(code, 2)
            self.assertIn("already exists and is never overwritten", out)
            self.assertEqual(path.read_bytes(), first)


# ---------------------------------------------------------------- K2

class K2(PacketCase):
    def test_K2_claims_checked_by_code(self):
        proposal = self.constructed_proposal()
        five = ("name\tAlex Rivera\tThe candidate is Alex Rivera.\n"
                "email\talex.rivera@example.com\tWrite to Alex Rivera at this address.\n"
                "skills\tA/B testing\tAlex Rivera lists A/B testing.\n"
                "locations\tRemote\tAlex Rivera can work remotely.\n"
                "max_years_required\t3\tAlex Rivera looks for postings asking at most 3 years.\n")
        for label, text in (("one claim", CLAIMS.split("\n")[0] + "\n"), ("five claims, every kind of field", five),
                            ("no final line break", CLAIMS[:-1])):
            with self.subTest(label):
                code, out = self.build(proposal, text)
                self.assertEqual(code, 0, out)

        six = five + "phone\t555-0142\tAlex Rivera's phone number.\n"
        cases = (
            ("zero claims", "", "no claims: the file holds 0"),
            ("six claims", six, "6 claims; a packet holds 1 to 5"),
            ("no field", "\tPython\tx\n", "line 1: no field"),
            ("an unknown field", "salary\t100000\tx\n", "line 1: unknown field 'salary'"),
            ("no value", "skills\t\tAlex knows something.\n", "line 1: no value"),
            ("no sentence", "skills\tPython\t   \n", "line 1: no sentence"),
            ("a value in another case", "skills\tpython\tx\n", "line 1: 'python' is not exactly one skills entry"),
            ("a value with a space", "skills\t Python\tx\n", "line 1: ' Python' is not exactly one skills entry"),
            ("a joined list", "skills\tPython | SQL\tx\n", "joined lists are not accepted"),
            ("3.0 for max_years_required", "max_years_required\t3.0\tx\n", "line 1: '3.0' is not exactly 3"),
            ("03 for max_years_required", "max_years_required\t03\tx\n", "line 1: '03' is not exactly 3"),
            ("a text field's part", "name\tAlex\tx\n", "line 1: 'Alex' is not exactly the name"),
            ("a stray tab", "skills\tPython\tAlex knows\tPython.\n", "line 1: 4 tab-separated columns, not 3"),
            ("two columns", "skills\tPython\n", "line 1: 2 tab-separated columns, not 3"),
            ("an empty line", "skills\tPython\tx\n\nskills\tSQL\ty\n", "line 2: an empty line"),
        )
        before = self.tree()
        for label, text, expected in cases:
            with self.subTest(label):
                code, out = self.build(proposal, text)
                self.assertEqual(code, 2, out)
                self.assertIn(expected, out)
                self.assertTrue(out.endswith("nothing written\n"), out)
                self.assertEqual({k: v for k, v in self.tree().items() if k != "claims/claims.tsv"},
                                 {k: v for k, v in before.items() if k != "claims/claims.tsv"})
        with self.subTest("every bad line is named"):
            code, out = self.build(proposal, "skills\tPython\tx\nsalary\t1\tx\nskills\tGo\tx\n")
            self.assertEqual(code, 2)
            self.assertIn("line 2: unknown field", out)
            self.assertIn("line 3: 'Go' is not exactly one skills entry", out)
            self.assertNotIn("line 1:", out)


# ---------------------------------------------------------------- K3

class K3(PacketCase):
    def test_K3_what_code_cannot_catch(self):
        path = self.built(claims_text=MISREADING + CLAIMS)  # the misreading passes code, by design
        self.assertEqual(gate.parse_packet(path.read_bytes()).claims[0].value, "3")
        code, out = self.approve_packet(path)
        self.assertEqual(code, 0, out)
        prompt = out.index("Type the proposal's full fingerprint")
        shown = out.index('Claim 1: "Alex has 3 years of product experience."')
        self.assertLess(out.index("----- end of the packet -----"), shown)
        self.assertLess(shown, prompt)  # each claim beside its field, before the confirmation
        self.assertIn('Claim 1: "Alex has 3 years of product experience."\n'
                      '  cites max_years_required, value "3"\n'
                      '  max_years_required in full: 3\n', out)
        self.assertIn('  target_titles in full: ["Associate Product Manager", "Product Manager", "Product Analyst"]\n',
                      out[:prompt])
        self.assertEqual(self.lines()[-1].event, "approved")  # code passed it: only the reader can catch it

        # Caught: the reader sees the claim beside max_years_required in full, and refuses it.
        caught = self.built(claims_text=MISREADING)
        code, out = self.command("refuse", caught, self.fp(caught), APPROVER, "", "", "",
                                 "max_years_required is the most years a posting may ask for, not Alex's experience")
        self.assertEqual(code, 0, out)
        self.assertLess(out.index("max_years_required in full: 3"), out.index("Type the proposal's full fingerprint"))
        self.assertEqual((self.lines()[-1].event, self.lines()[-1].proposal), ("refused", caught.name))
        self.assertEqual(self.hand_off(caught)[0], 1)  # never approved: held, nothing handed off
        self.assertFalse((self.root / "outbox" / f"{self.fp(caught)}.md").exists())


# ---------------------------------------------------------------- K4

class K4(PacketCase):
    def test_K4_approving_a_packet(self):
        path = self.built()
        code, out = self.approve_packet(path)
        self.assertEqual(code, 0, out)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.proposal, line.fingerprint, line.acknowledgements),
                         ("approved", path.name, self.fp(path), ["constructed"]))
        copy = self.root / gate.APPROVED_DIR / f"{self.fp(path)}.md"
        self.assertEqual(copy.read_bytes(), path.read_bytes())  # proposals/approved/ holds packets' copies too
        verdict = gate.evaluate(self.root, path, self.now, mode="check")
        self.assertEqual((verdict.outcome, set(verdict.rows)), ("counts", set(gate.PACKET_ROWS)))

        with self.subTest("constructed, without its acknowledgement"):
            other = self.built()
            code, out = self.command("approve", other, self.fp(other), APPROVER, "")
            self.assertEqual(code, 1)
            self.assertEqual((self.lines()[-1].event, self.lines()[-1].failed), ("refused", ["constructed"]))
        with self.subTest("source: the proposal changed after the packet was built"):
            other = self.built()
            proposal = self.root / "proposals" / "proposal-constructed-1.md"
            original = proposal.read_bytes()
            proposal.write_bytes(original + b"\n")
            try:
                code, out = self.approve_packet(other)
            finally:
                proposal.write_bytes(original)
            self.assertEqual(code, 1)
            self.assertEqual(self.lines()[-1].failed, ["source"])
        with self.subTest("claims: the persona no longer holds a cited entry"):
            other = self.built()
            persona_path = self.root / "resume_persona.json"
            original = persona_path.read_bytes()
            persona = json.loads(original)
            persona["target_titles"] = ["Associate Product Manager", "Product Analyst"]
            persona_path.write_text(json.dumps(persona), encoding="utf-8")
            try:
                code, out = self.approve_packet(other)
            finally:
                persona_path.write_bytes(original)
            self.assertEqual(code, 1)
            line = self.lines()[-1]
            self.assertEqual(line.failed, ["claims"])
            self.assertEqual(line.detail["failed"]["claims"][0]["claim"], 1)
        with self.subTest("a proposal is still judged on labels and state, unchanged"):
            proposal = self.root / "proposals" / "proposal-constructed-1.md"
            verdict = gate.evaluate(self.root, proposal, self.now, mode="approve", acknowledgements=["constructed"])
            self.assertEqual((verdict.outcome, set(verdict.rows)), ("approvable", set(gate.ROWS) - {"record", "fingerprint"}))


# ---------------------------------------------------------------- K5

class K5(PacketCase):
    def test_K5_handoff(self):
        path = self.approved_packet()
        records, before = self.approvals_bytes(), self.tree()
        code, out = self.hand_off(path)
        self.assertEqual(code, 0, out)
        digest = self.fp(path)
        self.assertEqual((self.root / "outbox" / f"{digest}.md").read_bytes(), path.read_bytes())
        (receipt,) = self.receipts()
        self.assertEqual(receipt, {"time": "2026-12-05T11:00:00Z", "event": "handed off", "packet": path.name,
                                   "fingerprint": digest, "approved fingerprint": digest, "failed rows": "",
                                   "differing fields": "", "copy": f"outbox/{digest}.md", "detail": ""})
        self.assertEqual(self.approvals_bytes(), records)  # judged read-only
        after = self.tree()
        self.assertEqual({k for k in after if k not in before or after[k] != before[k]},
                         {f"outbox/{digest}.md", "outbox/receipts.tsv"})  # it writes only in outbox/

        with self.subTest("the same bytes twice"):
            before = self.tree()
            code, out = self.hand_off(path)
            self.assertEqual(code, 1)
            self.assertIn("already handed off", out)
            self.assertEqual(self.tree(), before)
        with self.subTest("a copy that appears while handing off is never overwritten"):
            other = self.approved_packet()
            planted = self.root / "outbox" / f"{self.fp(other)}.md"
            real = gate.evaluate

            def evaluate_then_plant(*args, **kwargs):
                verdict = real(*args, **kwargs)
                planted.write_bytes(b"planted")
                return verdict

            lines = len(self.receipts())
            with mock.patch.object(handoff.gate, "evaluate", side_effect=evaluate_then_plant):
                code, out = self.hand_off(other)
            self.assertEqual(code, 1)
            self.assertIn("appeared while handing off", out)
            self.assertEqual(planted.read_bytes(), b"planted")
            self.assertEqual(len(self.receipts()), lines)
        with self.subTest("a time argument"):
            before = self.tree()
            self.assertEqual(self.hand_off(path, "--now=2026-12-05T11:00:00Z")[0], 2)
            self.assertEqual(self.tree(), before)
        with self.subTest("no packet file"):
            shutil.rmtree(self.root / "outbox")
            code, out = self.hand_off(self.root / "packets" / "no-such-packet.md")
            self.assertEqual(code, 2)
            self.assertIn("no packet file directly in packets/", out)
            self.assertFalse((self.root / "outbox").exists())


# ---------------------------------------------------------------- K6

class K6(PacketCase):
    def test_K6_a_changed_field(self):
        path = self.approved_packet()
        approved_fp = self.fp(path)
        records = self.approvals_bytes()
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count('"New York, NY"'), 1)
        path.write_text(text.replace('"New York, NY"', '"New Yrk, NY"'), encoding="utf-8")  # one letter dropped
        self.now = T + 2 * HOUR
        code, out = self.hand_off(path)
        self.assertEqual(code, 1, out)
        self.assertIn("held", out)
        (receipt,) = self.receipts()
        self.assertEqual((receipt["time"], receipt["event"], receipt["packet"]), ("2026-12-05T12:00:00Z", "held", path.name))
        self.assertEqual((receipt["fingerprint"], receipt["approved fingerprint"]), (self.fp(path), approved_fp))
        self.assertEqual(receipt["failed rows"], "fingerprint")
        self.assertEqual(json.loads(receipt["differing fields"]),
                         [{"field": "posting 1 Location", "approved": "New York, NY", "presented": "New Yrk, NY"}])
        self.assertFalse((self.root / "outbox" / f"{self.fp(path)}.md").exists())
        self.assertEqual(self.approvals_bytes(), records)  # one writer per file: never approvals.tsv

        # The packet as approved hands off.
        path.write_text(text, encoding="utf-8")
        self.assertEqual(self.hand_off(path)[0], 0)
        self.assertEqual([r["event"] for r in self.receipts()], ["held", "handed off"])

    def test_K6_a_changed_persona_field_is_held_on_the_claims_row(self):
        path = self.approved_packet()
        persona_path = self.root / "resume_persona.json"
        persona = json.loads(persona_path.read_text(encoding="utf-8"))
        persona["locations"] = ["New Yrk", "NYC", "Remote"]
        persona_path.write_text(json.dumps(persona), encoding="utf-8")
        code, _ = self.hand_off(path)
        self.assertEqual(code, 1)
        (receipt,) = self.receipts()
        self.assertEqual((receipt["event"], receipt["failed rows"]), ("held", "claims"))
        self.assertEqual(json.loads(receipt["detail"])["failed"]["claims"][0]["value"], "New York")


# ---------------------------------------------------------------- K7

class K7(PacketCase):
    def test_K7_re_review(self):
        path = self.approved_packet()
        old = self.fp(path)
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace('"New York, NY"', '"New Yrk, NY"'), encoding="utf-8")
        new = self.fp(path)
        # The old approval never carries over: held, and a check against it is refused.
        self.assertEqual(self.hand_off(path)[0], 1)
        code, out = self.check(path, against=old)
        self.assertEqual(code, 1)
        self.assertIn("fingerprint", self.lines()[-1].failed)
        # Only as a new packet approved on its own does the changed version get through.
        code, out = self.approve_packet(path)
        self.assertEqual(code, 0, out)
        approved = [line for line in self.lines() if line.event == "approved"]
        self.assertEqual([line.fingerprint for line in approved], [old, new])
        self.assertEqual(self.hand_off(path)[0], 0)
        self.assertTrue((self.root / "outbox" / f"{new}.md").is_file())
        self.assertFalse((self.root / "outbox" / f"{old}.md").exists())


# ---------------------------------------------------------------- K8

class K8(PacketCase):
    def js3_proposal(self):
        """JS3's proposal rebuilt with tools/propose.py p1, from a constructed shortlist over the constructed corpus."""
        row = ["1", v2t.GH, "6001"] + ["x"] * 14
        (self.root / "supervised" / "p1").mkdir(parents=True, exist_ok=True)
        (self.root / "supervised/p1/shortlist.tsv").write_text(f"{SHORTLIST_HEADER}\n" + "\t".join(row) + "\n")
        (self.root / "supervised/p1/justifications.tsv").write_text(
            f"{JUSTIFICATIONS_HEADER}\n1\t{v2t.GH}\t6001\t1\tThe title names a target role: Product Manager.\ttitle\n")
        # Absolute paths: tools/propose.py reads --shortlist and --justifications from the working folder, not --root.
        code, out = self.propose("p1", "--shortlist", str(self.root / "supervised/p1/shortlist.tsv"),
                                 "--justifications", str(self.root / "supervised/p1/justifications.tsv"))
        self.assertEqual(code, 0, out)
        return self.root / "proposals" / "proposal-js3.md"

    def test_K8_the_real_stripe_packet(self):
        proposal = self.js3_proposal()
        self.assertIn("Observation time: 2026-01-01T00:00:00Z\n", proposal.read_text(encoding="utf-8"))  # the earliest
        path = self.built(proposal, board=v2t.GH, posting_id="6001")
        self.assertEqual(path.name, "packet-1.md")
        self.assertIn("Constructed: no\n", path.read_text(encoding="utf-8"))
        # Refused on expiry at approval (approvals.tsv records it), then held at handoff for record.
        code, out = self.command("approve", path, self.fp(path), APPROVER)
        self.assertEqual(code, 1, out)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.failed), ("refused", ["expiry"]))
        self.assertEqual(line.detail["failed"]["expiry"],
                         "expired: observed 2026-01-01T00:00:00Z, expiry 2026-01-03T00:00:00Z")
        code, out = self.hand_off(path)
        self.assertEqual(code, 1)
        (receipt,) = self.receipts()
        self.assertEqual((receipt["event"], receipt["failed rows"], receipt["approved fingerprint"]), ("held", "record", ""))
        self.assertFalse((self.root / "outbox" / f"{self.fp(path)}.md").exists())

        # Works inside the window: expiry is the only reason.
        self.now = datetime(2026, 1, 1, 1, 0, 0, tzinfo=timezone.utc)
        code, out = self.command("approve", path, self.fp(path), APPROVER)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.hand_off(path)[0], 0)


# ---------------------------------------------------------------- K9

class K9(PacketCase):
    def test_K9_who_cannot_write_outbox(self):
        (self.root / "output").mkdir(exist_ok=True)
        (self.root / "outbox").mkdir()
        (self.root / "packets").mkdir()
        (self.root / "elsewhere").mkdir()
        os.symlink(self.root / "outbox", self.root / "output" / "link")
        targets = ("packets/packet-1.md", "outbox/receipts.tsv", "outbox/" + "a" * 64 + ".md", "packets", "outbox",
                   "Packets/x.md", "OUTBOX/receipts.tsv", "output/link/receipts.tsv", "elsewhere/../outbox/x.md")
        before = self.tree()
        for target in targets:
            tools = ToolLayer(Policy(self.root, (), approvals=(target,)))
            for write in (tools.write, tools.create):
                with self.subTest(target=target, call=write.__name__), self.assertRaises(PolicyRefusal) as caught:
                    write(target, "constructed")
                self.assertEqual(caught.exception.rules, [R_WRITE_HANDOFF])
            with self.subTest(target=target, call="--approve"), self.assertRaises(PolicyRefusal) as caught:
                tools.policy.refuse_never_approvals()
            self.assertEqual(caught.exception.rules, [R_WRITE_HANDOFF])
        with self.assertRaises(PolicyRefusal):
            ToolLayer(Policy(self.root, ())).append("outbox/receipts.tsv", "x")
        self.assertEqual(self.tree(), before)
        self.assertEqual(sorted(p.name for p in (self.root / "outbox").iterdir()), [])
        # Works: an ordinary write, and folders whose names only start with packets or outbox (B11).
        tools = ToolLayer(Policy(self.root, (), approvals=("packets-old/x.md", "outboxes/x.md")))
        tools.write("output/report.json", b"{}")
        tools.write("packets-old/x.md", b"x")
        tools.write("outboxes/x.md", b"x")
        tools.policy.refuse_never_approvals()

    def test_K9_the_new_tools_and_the_mcp_server(self):
        graph = module_imports()
        self.assertEqual(gate.fingerprint((PROJECT / "tools" / "mcp_server.py").read_bytes()), MCP_SERVER_SHA256)
        server = reach(graph, "tools.mcp_server")
        for tool in ("tools.packet", "tools.handoff", "tools.approve", "tools.propose"):
            self.assertNotIn(tool, server)
        for tool in ("tools.packet", "tools.handoff"):
            self.assertIn(tool, graph)
            self.assertNotIn("agent.policy", reach(graph, tool))
        self.assertNotIn("tools.approve", reach(graph, "tools.handoff"))  # no path to approvals.tsv
        for module in (m for m in graph if m == "agent" or m.startswith("agent.")):
            self.assertFalse(reach(graph, module) & {"tools.packet", "tools.handoff"})
        self.assertEqual(policy_module.HANDOFF_DIRS, ("packets", "outbox"))


class K9Run(NotesCase):
    def test_K9_approve_outbox_ends_the_run_refused_before_any_fetch_or_write(self):
        self.write_state(1, {"greenhouse:duolingo": [], "ashby:notion": []})
        for flag in ("outbox/receipts.tsv", "packets", "Outbox"):
            with self.subTest(flag=flag):
                before = self.tree()
                report = self.go(approvals=(flag,))
                self.assertEqual(report["exit"]["kind"], "refused")
                self.assertIn("§5 never (v0.9)", report["exit"]["line"])
                self.assertEqual(self.sent, [])
                self.assertEqual(self.tree(), before)
        # Works: an --approve on a path the agent may write with approval passes this check.
        Policy(self.root, (), approvals=("config.json", "output/x.json")).refuse_never_approvals()


class K9Mcp(tmg.Case):
    def test_K9_no_mcp_tool_writes_packets_or_outbox(self):
        path = self.proposal()
        self.approved()
        packets = self.root / "packets"
        packets.mkdir()
        (packets / "packet-1.md").write_text("constructed\n", encoding="utf-8")
        before = self.tree("transcripts", "requests")
        answers = self.calls(("score_posting", {"board_key": v2t.GH, "posting_id": "6001"}), ("list_proposals", {}),
                             ("check_approval", {"proposal": path.name}),
                             ("request_shortlist", {"proposal": path.name, "reason": "constructed"}))
        self.assertEqual([is_error for is_error, _ in answers], [False, False, False, False], answers)
        self.assertEqual(self.tree("transcripts", "requests"), before)
        self.assertFalse((self.root / "outbox").exists())
        self.assertEqual(sorted(p.name for p in packets.iterdir()), ["packet-1.md"])
        responses = self.session(tm.init(), tm.call(2, {"packet": "packet-1.md"}, name="hand_off"))
        self.assertEqual(responses[1]["error"]["code"], -32602)  # no such tool


# ---------------------------------------------------------------- K10

class K10(unittest.TestCase):
    def main(self, *argv):
        with mock.patch.object(measure, "run") as run, mock.patch.object(measure, "run_heldout") as heldout:
            code = measure.main(list(argv), root=Path("/nonexistent"), corpus=(), now=T, out=io.StringIO(),
                                err=io.StringIO())
        return code, run, heldout

    def test_K10_hand_and_heldout_are_refused_on_every_version(self):
        for hand in (measure.HAND_FILE, "".join(list(measure.HAND_FILE))):  # the default object itself, and a copy
            with self.subTest(same_object=hand is measure.HAND_FILE):
                with mock.patch.object(measure, "run") as run, contextlib.redirect_stderr(io.StringIO()) as err, \
                        self.assertRaises(SystemExit) as raised:
                    measure.main(["--hand", hand, "--heldout", "labels/r2.tsv"], root=Path("/nonexistent"))
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("not allowed with argument --hand", err.getvalue())
                run.assert_not_called()
        # Works: each alone, and the default.
        code, run, heldout = self.main()
        self.assertEqual(code, 0)
        self.assertEqual(run.call_args.kwargs["hand"], measure.HAND_FILE)
        code, run, heldout = self.main("--hand", "audit/other.tsv")
        self.assertEqual(run.call_args.kwargs["hand"], "audit/other.tsv")
        code, run, heldout = self.main("--heldout", "a.tsv", "--heldout", "b.tsv")
        self.assertEqual(heldout.call_args.args[-1], ["a.tsv", "b.tsv"])
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
