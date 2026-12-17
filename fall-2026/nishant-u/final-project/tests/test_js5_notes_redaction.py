"""Email addresses never reach notes.jsonl (Nishant U's verdict on audit finding A4, 2026-12-12).

REGISTER.md says another person's address is "never extracted, indexed, copied into memory or notes".
Until now that held by luck: the one Faire posting with a contact address was rejected by the filter, and
notes store the text of accepted postings. The control: agent4.notes.record_posting stores the posting
text with every email address replaced by "[email removed]". Nothing else in the text changes. Notes
written before the control are not rewritten (none holds an address; checked 2026-12-12).

The real-data test reads the committed r0 replay body. Since 2026-12-17 that body has the Faire contact
address replaced by "[email removed]" (REDACTION.md), so the test checks the address is absent and uses a
constructed copy with a made-up address to check the replacement.
"""
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tests.js4_helpers import mod

ROOT = Path(__file__).resolve().parents[1]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
REMOVED = "[email removed]"
RUN = "2099-01-01-r9"


def notes():
    return mod("notes")


class Redaction(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="js5-notes-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = self.dir / "notes.jsonl"

    def record(self, system, job):
        board = "faire" if system == "greenhouse" else "poshmark"
        notes().record_posting(self.path, system, board, job, RUN, expected_version=0, constructed=True)
        return notes().read(self.path)[-1]

    def gh(self, content):
        return {"id": 1, "title": "CONSTRUCTED", "content": content}

    def test_an_address_in_greenhouse_text_is_replaced(self):
        e = self.record("greenhouse", self.gh("Questions? Write to jane.doe@example.com for help."))
        self.assertNotIn("jane.doe@example.com", e["text"])
        self.assertIn(REMOVED, e["text"])
        self.assertIn("Questions? Write to", e["text"])
        self.assertIn("for help.", e["text"])

    def test_an_address_in_ashby_text_is_replaced(self):
        e = self.record("ashby", {"id": "x", "title": "CONSTRUCTED",
                                  "descriptionPlain": "Contact recruiting+ml@sub.example.co.uk today"})
        self.assertIsNone(EMAIL.search(e["text"]))
        self.assertIn(REMOVED, e["text"])

    def test_an_address_inside_an_escaped_mailto_link_is_replaced(self):
        html = ("&lt;p&gt;Email &lt;a href=&quot;mailto:a.b@example.com&quot;&gt;a.b@example.com&lt;/a&gt;"
                " with questions.&lt;/p&gt;")
        e = self.record("greenhouse", self.gh(html))
        self.assertIsNone(EMAIL.search(e["text"]))
        self.assertNotIn("a.b@example", e["text"])

    def test_every_address_is_replaced(self):
        e = self.record("greenhouse", self.gh("one@example.com, two@example.org and three@example.net"))
        self.assertIsNone(EMAIL.search(e["text"]))
        self.assertEqual(e["text"].count(REMOVED), 3)

    def test_text_without_an_address_is_unchanged(self):
        job = self.gh("We use Python &amp; SQL. Follow @Faire on social media; 50% @ 2x scale.")
        e = self.record("greenhouse", job)
        self.assertEqual(e["text"], notes().posting_text("greenhouse", job))
        self.assertNotIn(REMOVED, e["text"])

    def test_the_real_faire_posting_is_redacted_and_notes_still_replace_addresses(self):
        # Changed 2026-12-17 (REDACTION.md): the Faire employee's address was removed from the saved
        # bodies by TA ruling, so this test no longer finds a real address. It checks that the address
        # is absent, then puts a made-up address back into a copy to test the notes control.
        body = ROOT / "runs" / "2026-11-29-r0-replay" / "W-GH" / "raw" / "01-greenhouse-faire.body"
        jobs = json.loads(body.read_bytes())["jobs"]
        texts = [notes().posting_text("greenhouse", j) for j in jobs]
        self.assertFalse(any(EMAIL.search(t) for t in texts), "the redacted r0 body still holds an address")
        redacted = [j for j, t in zip(jobs, texts) if REMOVED in t]
        self.assertEqual(len(redacted), 1, "expected exactly one redacted Faire posting in the r0 body")

        fake = "fictional.contact@example.com"
        constructed = dict(redacted[0], content=redacted[0]["content"].replace(REMOVED, fake))
        self.assertIn(fake, notes().posting_text("greenhouse", constructed))
        e = self.record("greenhouse", constructed)
        self.assertNotIn(fake, e["text"])
        self.assertIsNone(EMAIL.search(e["text"]))
        self.assertIn(REMOVED, e["text"])
        self.assertIn("Please contact us directly at", e["text"])
        self.assertTrue(e["quoted"])

    def test_the_committed_notes_hold_no_address(self):
        for n, line in enumerate((ROOT / "notes" / "notes.jsonl").read_text(encoding="utf-8").splitlines(), 1):
            with self.subTest(line=n):
                self.assertIsNone(EMAIL.search(line))
