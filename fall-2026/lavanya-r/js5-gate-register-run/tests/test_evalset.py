"""agent/evalset.py on synthetic in-test postings only (none of the real
candidates): skip-rate arithmetic, the liveness record, raw vs seeded lookup,
false keep / false skip counting, a missing raw id, seeded marking."""

import gzip
import json
import pathlib
import tempfile
import unittest

from agent import evalset

TEXT = ("We are hiring a new grad engineer to build LLM evaluation and "
        "machine learning inference systems with Python and PyTorch. You "
        "will work on agents, RAG and fine-tuning, and ship MLOps tooling "
        "with the team. 0-1 years of experience is fine. ") * 2

GOOD = {"title": "Machine Learning Engineer, New Grad",
        "locations": ["Boston, MA"], "text": TEXT}
SENIOR = {"title": "Senior Machine Learning Engineer",
          "locations": ["Boston, MA"], "text": TEXT}


def raw_job(jid, p):
    return {"id": int(jid), "title": p["title"],
            "location": {"name": p["locations"][0]},
            "content": p["text"], "absolute_url": f"https://x/{jid}"}


class Fixture:
    """A temp folder shaped like the agent's root: runs/<stamp>/raw/."""

    def __init__(self, jobs):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        raw = self.root / "runs" / "2026-01-01T000000Z-live" / "raw"
        raw.mkdir(parents=True)
        body = {"jobs": [raw_job(j, p) for j, p in jobs.items()]}
        (raw / "greenhouse-acme-attempt1-http200.body.gz").write_bytes(
            gzip.compress(json.dumps(body).encode()))
        self.index = evalset.RawIndex(self.root)

    def close(self):
        self.tmp.cleanup()


def entry(i, label, source="raw", pid="1", posting=None, cat="test"):
    e = {"id": i, "source": source, "ats": "greenhouse", "board": "acme",
         "posting_id": pid, "label": label, "reason": "test", "category": cat}
    if posting is not None:
        e["posting"] = posting
    return e


class TestEvalSet(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture({"1": GOOD, "2": SENIOR, "3": GOOD})

    def tearDown(self):
        self.fx.close()

    def test_good_posting_is_kept_and_senior_skipped(self):
        res = evalset.run([entry("a", "fit", pid="1"),
                           entry("b", "skip", pid="2")], self.fx.index, {})
        a, b = res["rows"]
        self.assertEqual(a["agent_decision"], "kept")
        self.assertEqual(b["agent_decision"], "skipped")
        self.assertIn("R1", b["rule"])
        self.assertTrue(a["match"] and b["match"])

    def test_skip_rate_arithmetic(self):
        entries = [entry("a", "fit", pid="1"), entry("b", "skip", pid="2"),
                   entry("c", "skip", pid="2"), entry("d", "fit", pid="3")]
        t = evalset.run(entries, self.fx.index, {})["totals"]
        self.assertEqual((t["evaluated"], t["skipped"]), (4, 2))
        self.assertEqual(t["skip_rate"], 0.5)

    def test_dead_via_liveness_record_beats_a_keep(self):
        live = {"greenhouse/acme/1": {"direct": "gone", "detail": "404"}}
        row = evalset.run([entry("a", "skip", pid="1")], self.fx.index,
                          live)["rows"][0]
        self.assertEqual((row["agent_decision"], row["rule"]),
                         ("skipped", "dead"))
        live_ok = {"greenhouse/acme/1": {"direct": "live"}}
        row = evalset.run([entry("a", "fit", pid="1")], self.fx.index,
                          live_ok)["rows"][0]
        self.assertEqual(row["agent_decision"], "kept")

    def test_seeded_uses_its_own_posting_not_the_raw_file(self):
        # id 1 in the raw file is GOOD; the seeded copy under the same id is
        # SENIOR, so a seeded lookup must not read the raw file.
        rows = evalset.run([entry("s", "skip", source="seeded", pid="1",
                                  posting=SENIOR),
                            entry("r", "fit", pid="1")],
                           self.fx.index, {})["rows"]
        self.assertEqual(rows[0]["from"], "seeded")
        self.assertEqual(rows[0]["agent_decision"], "skipped")
        self.assertEqual(rows[1]["from"], "2026-01-01T000000Z-live")
        self.assertEqual(rows[1]["agent_decision"], "kept")

    def test_false_keeps_and_false_skips_are_counted(self):
        entries = [entry("fk", "skip", pid="1"),   # labelled skip, kept
                   entry("fs", "fit", pid="2"),    # labelled fit, skipped
                   entry("ok", "skip", pid="2")]
        res = evalset.run(entries, self.fx.index, {})
        self.assertEqual(res["totals"]["false_keeps"], ["fk"])
        self.assertEqual(res["totals"]["false_skips"], ["fs"])
        self.assertEqual([r["match"] for r in res["rows"]],
                         [False, False, True])

    def test_missing_raw_id_is_a_clear_error(self):
        with self.assertRaises(evalset.EvalSetError) as cm:
            evalset.run([entry("x", "skip", pid="999")], self.fx.index, {})
        self.assertIn("greenhouse/acme/999", str(cm.exception))
        self.assertIn("not found", str(cm.exception))

    def test_bad_label_is_refused(self):
        with self.assertRaises(evalset.EvalSetError):
            evalset.run([entry("x", "maybe", pid="1")], self.fx.index, {})

    def test_markdown_marks_every_seeded_row(self):
        res = evalset.run([entry("s", "skip", source="seeded", pid="7",
                                 posting=SENIOR),
                           entry("r", "fit", pid="1")], self.fx.index, {})
        md = evalset.to_md(res)
        seeded_line = [l for l in md.splitlines() if l.startswith("| s |")][0]
        raw_line = [l for l in md.splitlines() if l.startswith("| r |")][0]
        self.assertIn("**seeded**", seeded_line)
        self.assertNotIn("seeded", raw_line)
        self.assertIn("(1 seeded)", md)
        self.assertIn(evalset.DUPLICATE_NOTE, md)

    def test_empty_set_has_no_skip_rate(self):
        t = evalset.run([], self.fx.index, {})["totals"]
        self.assertIsNone(t["skip_rate"])


if __name__ == "__main__":
    unittest.main()


GATE_CFG = {"refuse_phrases": ["U.S. citizens only"], "yes_phrases": ["will sponsor"],
            "escalate_phrases": ["visa sponsorship may be available"],
            "defer_phrases": ["U.S. work authorization required"]}


class TestGateLayer(unittest.TestCase):
    def _one(self, extra, label):
        p = dict(GOOD, text=GOOD["text"] + extra)
        res = evalset.run([entry("g", label, source="seeded", pid="9", posting=p)],
                          None, {}, gate_config=GATE_CFG)
        return res["rows"][0], res["totals"]["with_gate"]

    def test_gate_refuse_phrase_turns_a_filter_keep_into_a_skip(self):
        row, t = self._one("U.S. citizens only.", "skip")
        self.assertEqual((row["agent_decision"], row["gate"], row["final"]),
                         ("kept", "refuse", "skipped"))
        self.assertEqual((t["skipped"], t["false_keeps"]), (1, []))

    def test_yes_phrase_passes_and_no_mention_is_held_not_skipped(self):
        row, _ = self._one("We will sponsor.", "fit")
        self.assertEqual((row["gate"], row["final"]), ("pass", "kept"))
        row, t = self._one("", "fit")
        self.assertEqual((row["gate"], row["final"]), ("escalate", "held"))
        self.assertEqual((t["held"], t["false_skips"]), (1, []))

    def test_filter_reject_never_reaches_the_gate(self):
        res = evalset.run([entry("s", "skip", source="seeded", pid="8", posting=SENIOR)],
                          None, {}, gate_config=GATE_CFG)
        self.assertEqual(res["rows"][0]["gate"], "not reached")
