"""Final-audit finding A5 (Nishant U's verdict, 2026-12-18: genuine, revise): an apply whose re-check is served
from a replay manifest (--recheck-replay) must be labelled SIMULATED in the outcome record, the printed result
and the shortlist it writes. A live re-check is not labelled. Written before the code.

Reuses the CONSTRUCTED temp-root fixture of tests/test_final_apply_recheck.py; nothing touches the network
(the "live" case patches agent4.http.live_get with a stand-in that serves the same saved bodies).
"""
import json
import unittest
from unittest import mock

from tests.test_final_apply_recheck import Base, GH_JOB


class ReplayIsLabelled(Base):
    def test_replay_approval_is_simulated_everywhere(self):
        code, out, msg = self.apply()
        self.assertEqual(code, 0, (out, msg))
        self.assertIs(out.get("simulated"), True)
        self.assertEqual(out.get("recheck_mode"), "replay")
        md = self.approved_md().read_text(encoding="utf-8")
        self.assertIn("SIMULATED", md.splitlines()[0] + md.splitlines()[2])
        self.assertIn("not a live re-check", md)
        rec = self.log()[-1]
        self.assertIs(rec.get("simulated"), True)
        self.assertEqual(rec.get("recheck_mode"), "replay")
        approve = [json.loads(x) for x in (self.root / "approved" / "outcomes.jsonl").read_text(encoding="utf-8").splitlines()
                   if json.loads(x).get("outcome") == "approve"][-1]
        self.assertIs(approve.get("simulated"), True)

    def test_replay_refusal_is_simulated(self):
        self.live[GH_JOB.format("faire", 101)] = (404, b"{}")
        code, out, msg = self.apply()
        self.assertEqual(code, 1, (out, msg))
        self.assertIs(out.get("simulated"), True)
        rec = self.log()[-1]
        self.assertEqual(rec["result"], "refused")
        self.assertIs(rec.get("simulated"), True)
        self.assertEqual(rec.get("recheck_mode"), "replay")

    def test_live_recheck_is_not_labelled(self):
        manifest = json.loads(self.manifest().read_text(encoding="utf-8"))
        folder = self.calls_file.parent

        def fake_live_get(url, timeout):
            e = manifest[url]
            return e["status"], (folder / e["body"]).read_bytes()

        with mock.patch("agent4.http.live_get", fake_live_get):
            code, out, msg = self.apply("--live")
        self.assertEqual(code, 0, (out, msg))
        self.assertIs(out.get("simulated"), False)
        self.assertEqual(out.get("recheck_mode"), "live")
        self.assertNotIn("SIMULATED", self.approved_md().read_text(encoding="utf-8"))
        rec = self.log()[-1]
        self.assertIs(rec.get("simulated"), False)
        self.assertEqual(rec.get("recheck_mode"), "live")


if __name__ == "__main__":
    unittest.main()
