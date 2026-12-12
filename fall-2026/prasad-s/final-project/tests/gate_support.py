"""Shared fixtures for tests/test_gate_cases.py (tests/expected/gate_cases.md v1.1).

Every project folder is a temporary directory holding a constructed sealed list (support.SEALED_TSV),
constructed state files, constructed board bodies and constructed proposals. The approval command
runs in-process with its prompts' answers on a StringIO and its system clock patched in code;
nothing here reads the real sealed list, the real state, or this folder's own files, and nothing
opens a socket.
"""

import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from support import constructed_state, write_sealed

from agent import proposal as P
from tools import approve, gate, propose

T = datetime(2026, 12, 5, 10, 0, 0, tzinfo=timezone.utc)  # the proposal's observation time
T_TEXT = "2026-12-05T10:00:00Z"
HOUR = timedelta(hours=1)
APPROVER = "Prasad Shinde"
ACME, NOTION, STRIPE = "greenhouse:acme", "ashby:notion", "greenhouse:stripe"
SEALED_ID = "999000999"  # support.SEALED_TSV's one constructed id, on greenhouse:stripe
RESPONSES = {ACME: "evidence/greenhouse_acme_2026-12-05T100000Z_a1.json",
             NOTION: "evidence/ashby_notion_2026-12-05T100002Z_a1.json",
             STRIPE: "evidence/greenhouse_stripe_2026-12-05T100004Z_a1.json"}
LINES = ("The title names a target role: Product Manager.", "The title has no seniority word.",
         "The text states no number of years.", "The text mentions SQL.")


def posting(posting_id, board=ACME, liveness="supported", title="Product Manager", location="New York, NY",
            labels=None, pay=("not stated", P.NOT_STATED), work=("not stated", P.NOT_STATED), title_label="supported"):
    """One constructed block in APPROVAL.md §1's order, written with agent/proposal.py (the format's writer).
    labels: a label per shortlist line, LINES' order; every line supported by default."""
    labels = labels or ["supported"] * len(LINES)
    claim = "The posting is live: the lookup found it." if liveness != "list-only" else \
        "The posting is on the board's list (Ashby has no single-posting lookup)."
    return P.posting_block(board, str(posting_id), (liveness, claim), (title_label, title),
                           ("supported", f"https://example.invalid/{board.split(':')[1]}/{posting_id}"),
                           ("supported", location), list(zip(labels, LINES)), pay, work)


class GateCase(unittest.TestCase):
    """A temporary project folder: a constructed sealed list, state versions 1 and 2, constructed
    board bodies under evidence/, and the approval command with its clock patched."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        write_sealed(self.root)
        (self.root / "state").mkdir()
        for version in (1, 2):
            self.write_state(version)
        (self.root / "evidence").mkdir()
        for board, rel in RESPONSES.items():
            (self.root / rel).write_bytes(json.dumps({"jobs": [], "constructed": board}).encode())
        self.now = T + HOUR
        patcher = mock.patch.object(approve, "system_now", side_effect=lambda: self.now)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_state(self, version):
        (self.root / "state" / f"state_v{version}.json").write_text(
            json.dumps(constructed_state({ACME: []}, version)), encoding="utf-8")

    def sha(self, rel):
        return gate.fingerprint((self.root / rel).read_bytes())

    def scope(self, *boards, failed=()):
        lines = [P.scope_line(b, "ok", [("response", RESPONSES[b], self.sha(RESPONSES[b]))]) for b in boards]
        return lines + [P.scope_line(board, "failed", reason=reason) for board, reason in failed]

    def proposal(self, blocks=None, name="proposal-v2.md", observation=None, scope=None,
                 state="read version 1, written version 2", exit_line="finished (as of S7)"):
        """Write proposals/<name> with agent/proposal.py; the approved proposal's two postings by default."""
        blocks = [posting(101), posting(102)] if blocks is None else blocks
        boards = list(dict.fromkeys(block[0].split(" ")[1] for block in blocks)) or [ACME]
        text = P.render(name, "the run run_report_constructed (the agent's proposal step, S9)", state,
                        observation or P.observation_line(time=T_TEXT), scope or self.scope(*boards), exit_line, blocks)
        path = self.root / "proposals" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")
        return path

    def fp(self, path):
        return gate.fingerprint(Path(path).read_bytes())

    def command(self, action, path, *answers, against=None, extra=()):
        """tools/approve.py in-process: (exit code, everything it printed)."""
        argv = [action, str(path), "--root", str(self.root), *(["--against", against] if against else []), *extra]
        out = io.StringIO()
        code = approve.main(argv, stdin=io.StringIO("".join(a + "\n" for a in answers)), stdout=out)
        return code, out.getvalue()

    def approve(self, path, *answers):
        return self.command("approve", path, self.fp(path), APPROVER, *answers)

    def approved(self, blocks=None, **kwargs):
        """The approved proposal: approved at T + 1 h through the approval command."""
        path = self.proposal(blocks, **kwargs)
        self.now = T + HOUR
        code, out = self.approve(path)
        self.assertEqual(code, 0, out)
        return path, self.fp(path)

    def check(self, path, against=None):
        return self.command("check", path, against=against)

    def lines(self):
        return gate.read_approvals(self.root)

    def raw_lines(self):
        path = self.root / gate.APPROVALS_FILE
        return path.read_text(encoding="utf-8").split("\n")[:-1] if path.exists() else []

    def copies(self):
        folder = self.root / gate.APPROVED_DIR
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def hand_line(self, path, acknowledgements=()):
        """An approved line typed into approvals.tsv by hand, in the command's format (APPROVAL.md §5, attempt 7)."""
        cells = ["2026-12-05T11:00:00Z", "approved", Path(path).name, self.fp(path), "", APPROVER,
                 "; ".join(acknowledgements), "", ""]
        with open(self.root / gate.APPROVALS_FILE, "a", encoding="utf-8", newline="") as handle:
            handle.write("\t".join(cells) + "\n")

    def hand_copy(self, path):
        copy = self.root / gate.APPROVED_DIR / f"{self.fp(path)}.md"
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(Path(path).read_bytes())

    def propose(self, *argv):
        out = io.StringIO()
        code = propose.main([*argv, "--root", str(self.root)], stdout=out)
        return code, out.getvalue()
