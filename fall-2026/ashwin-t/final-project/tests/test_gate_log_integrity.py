"""The gate log is append-only, and nothing automated may append to it again.

Background: C-025.  Verifying the README's gate walkthrough on 2026-12-19 put
seven entries into the committed ``evidence/approvals/gate-log.jsonl`` -- three
``show``, four ``refused`` -- written by a tool, in real time, through the same
binary a person uses.  C-012's annotator could not catch them: it flags entries
whose timestamps run backwards, which is what a fixed-clock test leaves behind,
and these were in order.  Nothing in the bytes distinguishes a tool from a
reviewer.

Ashwin's ruling, 2026-12-19:

    "Preserve them with their provenance annotations. All future automated
    walkthroughs must operate on isolated temporary copies of the evidence
    tree. Do not allow automated verification to modify the submission's
    original audit history again."

``agent/gate.py`` cannot enforce that.  Its public functions take ``root=`` but
``main()`` does not thread one through, and the module is inside
``freeze-1-2026-12-18``, so it cannot be changed without moving the fingerprint
that every report in the packet shares.  The enforcement is therefore two
things that are not frozen: ``scripts/gate_sandbox.py``, which is how automated
verification runs the gate, and this file, which fails the suite the moment
anything appends to the real log.

A tripwire that can be silenced by editing a constant is still worth having.
What it buys is that the silencing is a deliberate, reviewable act in a diff,
rather than seven lines nobody noticed for a day.
"""

import hashlib
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "evidence", "approvals", "gate-log.jsonl")
PROVENANCE = os.path.join(ROOT, "evidence", "approvals", "gate-log-provenance.json")

#: What the committed log held when C-025 was written.  See the class docstring
#: on TheCommittedLogIsUnchanged before touching either number.
EXPECTED_ENTRIES = 30
EXPECTED_SHA256 = "418af61901de9c55ff9cf39f2761b1140b07e6fb9a9bab9e1e23b9864a48e236"

#: Entries 1-23 predate C-025.  Append-only means a prefix is immutable, so
#: this hash may never change for any reason -- not even a genuine approval,
#: which would land at index 30 and leave the prefix alone.
PREFIX_LENGTH = 23
PREFIX_SHA256 = "af4a1dbe529f8eab0e39db6d8cead2e732c16ad31592111ec4e7fbf07d47edd8"


def _lines():
    with open(LOG) as handle:
        return [line for line in handle.read().splitlines() if line.strip()]


def _sha(lines):
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


class TheCommittedLogIsUnchanged(unittest.TestCase):
    """Fails if anything appended to, or edited, the real gate log.

    If this fails because *a person* granted or was refused an approval at a
    real terminal, that is the system working.  Update EXPECTED_ENTRIES and
    EXPECTED_SHA256, and say in the packet who did it and when.

    If it fails because a script ran the gate, do NOT delete the entries.  The
    log is append-only and C-012 settled that.  Add them to
    gate-log-provenance.json with a plain-words reason, update the constants,
    and change the script to use scripts/gate_sandbox.py.
    """

    def test_the_entry_count_is_what_the_packet_says(self):
        self.assertEqual(
            EXPECTED_ENTRIES,
            len(_lines()),
            "The gate log grew or shrank. Read this class's docstring before "
            "changing the constant -- and never by deleting entries.",
        )

    def test_the_whole_log_hashes_to_what_it_did(self):
        self.assertEqual(EXPECTED_SHA256, _sha(_lines()))

    def test_the_prefix_before_c_025_can_never_change(self):
        lines = _lines()
        self.assertGreaterEqual(len(lines), PREFIX_LENGTH)
        self.assertEqual(
            PREFIX_SHA256,
            _sha(lines[:PREFIX_LENGTH]),
            "Entries 1-%d were rewritten. Append-only means a prefix is "
            "immutable; a genuine new entry lands at the end and leaves this "
            "hash alone. This is not a constant to update." % PREFIX_LENGTH,
        )


class TheProvenanceFileIsHonest(unittest.TestCase):
    """The hand-written annotation must describe entries that actually exist.

    A file that excuses entries the log does not contain is worse than no file:
    it would let a future contaminating entry be waved through by a stale line
    somebody wrote for a different one.
    """

    def setUp(self):
        with open(PROVENANCE) as handle:
            self.provenance = json.load(handle)
        self.entries = [json.loads(line) for line in _lines()]

    def test_every_listed_entry_is_really_in_the_log(self):
        keys = {(e.get("at"), e.get("run_id"), e.get("event")) for e in self.entries}
        for listed in self.provenance["not_person_driven"]:
            key = (listed["at"], listed["run_id"], listed["event"])
            self.assertIn(
                key,
                keys,
                "gate-log-provenance.json excuses an entry that is not in the "
                "log: %r" % (key,),
            )

    def test_every_listed_entry_says_why(self):
        for listed in self.provenance["not_person_driven"]:
            self.assertTrue(
                listed.get("why_listed", "").strip(),
                "An entry is flagged as not person-driven with no reason given: "
                "%r. 'Not a person' without 'because' is an assertion, not "
                "evidence." % (listed,),
            )

    def test_no_approval_is_excused(self):
        # The one thing the annotation must never be used for. An approve can
        # only come from a tty, so a tool-written one would mean the gate's
        # central guarantee had failed -- and that is not a thing to annotate
        # away in a data file.
        for listed in self.provenance["not_person_driven"]:
            self.assertNotEqual("approve", listed["event"])

    def test_the_log_holds_exactly_one_approval(self):
        approvals = [e for e in self.entries if e.get("event") == "approve"]
        self.assertEqual(
            1,
            len(approvals),
            "The packet says one approval has ever been granted, by Ashwin at a "
            "terminal on 2026-12-17.",
        )


class TheSandboxWritesNowhereReal(unittest.TestCase):
    """scripts/gate_sandbox.py is the enforcement, so it is tested, not trusted.

    This runs the real script, which runs the real gate, and asserts the real
    log is byte-identical afterwards. If the sandbox ever leaks, the suite says
    so here rather than a reviewer finding it in the log later.
    """

    def test_a_sandboxed_show_leaves_the_real_log_alone(self):
        before = _sha(_lines())
        completed = subprocess.run(
            [
                sys.executable,
                os.path.join(ROOT, "scripts", "gate_sandbox.py"),
                "--quiet",
                "show",
                "dev-stale-cache-01-live-06",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            0,
            completed.returncode,
            "sandboxed gate show failed: %s" % completed.stderr,
        )
        self.assertIn("fingerprint", completed.stdout)
        self.assertEqual(
            before,
            _sha(_lines()),
            "The sandbox leaked: a sandboxed run changed the real gate log.",
        )

    def test_the_sandbox_does_not_hide_a_refusal(self):
        # A sandbox that swallowed exit codes would be useless for verifying
        # the README's table. demo-integration refuses: action_not_grounded.
        before = _sha(_lines())
        completed = subprocess.run(
            [
                sys.executable,
                os.path.join(ROOT, "scripts", "gate_sandbox.py"),
                "--quiet",
                "show",
                "demo-integration",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(0, completed.returncode)
        self.assertIn("refused", completed.stderr)
        self.assertEqual(before, _sha(_lines()))


if __name__ == "__main__":
    unittest.main()
