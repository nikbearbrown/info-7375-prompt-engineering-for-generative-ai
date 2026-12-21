"""Final-audit finding A6 (Nishant U's verdict, 2026-12-18: genuine, revise): "the live text matched" was
inferred from the absence of a `note`. These tests pin the rule the inference relies on: when a saved body
exists, `same` requires the live text to equal the saved text; an empty or missing live `content` is a
change, never a skip; only a posting with no saved body gets `note` ("text not compared"). Written
2026-12-18, after the code they describe (agent5/recheck.py `_compare`), to characterise it.
"""
import unittest

from agent5 import recheck
from tests.test_final_apply_recheck import Base, GH_JOB, gh_job


class TextIsCompared(Base):
    def entry(self, key):
        return next(e for e in self.log()[-1]["recheck"]["entries"] if e["key"] == key)

    def test_unchanged_text_is_same_with_no_note(self):
        code, out, msg = self.apply()
        self.assertEqual(code, 0, (out, msg))
        e = self.entry("greenhouse:faire:101")
        self.assertEqual(e["result"], "same")
        self.assertNotIn("note", e)

    def test_different_live_text_is_changed(self):
        self.live[GH_JOB.format("faire", 101)] = (200, gh_job(101, "Data Analyst", content="<p>Different words.</p>"))
        code, out, msg = self.apply()
        self.assertEqual(code, 1, (out, msg))
        self.assertEqual(self.entry("greenhouse:faire:101")["changed"], ["text"])

    def test_empty_live_content_is_changed_not_skipped(self):
        self.live[GH_JOB.format("faire", 101)] = (200, gh_job(101, "Data Analyst", content=""))
        code, out, msg = self.apply()
        self.assertEqual(code, 1, (out, msg))
        e = self.entry("greenhouse:faire:101")
        self.assertEqual((e["result"], e["changed"]), ("changed", ["text"]))

    def test_missing_live_content_is_changed_not_skipped(self):
        job = gh_job(101, "Data Analyst")
        del job["content"]
        self.live[GH_JOB.format("faire", 101)] = (200, job)
        code, out, msg = self.apply()
        self.assertEqual(code, 1, (out, msg))
        self.assertEqual(self.entry("greenhouse:faire:101")["result"], "changed")


class NoSavedBody(unittest.TestCase):
    def test_only_a_posting_without_a_saved_body_gets_the_note(self):
        entry = {"title": "Data Analyst", "location": "Boston, MA"}
        live = {"title": "Data Analyst", "location": "Boston, MA", "text": "anything"}
        changed, note = recheck._compare(entry, live, None)
        self.assertEqual(changed, [])
        self.assertIn("text not compared", note)
        changed, note = recheck._compare(entry, live, {"text": "anything"})
        self.assertEqual((changed, note), ([], None))


if __name__ == "__main__":
    unittest.main()
