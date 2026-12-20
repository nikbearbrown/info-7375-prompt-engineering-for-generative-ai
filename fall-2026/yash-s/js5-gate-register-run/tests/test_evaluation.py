"""The evaluation set's rules (APPROVAL.md section 6): my labels first, the skip rate as measured,
escalations and deferrals never counted as skips. SYNTHETIC cases in a temporary folder; no request."""
import contextlib
import csv
import json
import unittest

import helpers as H
import evaluation_set as E
import reuse

MODS = reuse.js4()


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, _ = H.make_root()
        (self.root / "evaluation").mkdir()
        cases = [{"case_id": f"S{n:02d}", "label": "SYNTHETIC", "kind": k, "key": f"anthropic:{j['id']}", "job": j,
                  "liveness": {"listed": True}, "title_untrusted": j["title"]} for n, (k, j) in enumerate(E.SYNTHETIC, 1)]
        cases.append({"case_id": "D01", "label": "SYNTHETIC", "kind": "dead", "key": "anthropic:1", "liveness": {"listed": False, "lookup_status": 404},
                      "title_untrusted": "gone"})
        (self.root / "evaluation" / "cases.json").write_text(json.dumps({"cases": cases}))
        self.cases = cases

    def tearDown(self):
        self.tmp.cleanup()

    def write_labels(self, labels):
        with open(self.root / "evaluation" / "expected.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["case_id", "expected"])
            for c in self.cases:
                w.writerow([c["case_id"], labels.get(c["case_id"], "")])

    def test_refuses_until_every_case_has_my_label(self):
        self.write_labels({"S01": "skip"})
        with self.assertRaises(ValueError):
            E.run(self.root, MODS)

    def test_skip_rate_counts_only_skips_and_lists_disagreements(self):
        self.write_labels({"S01": "skip", "S02": "skip", "S03": "skip", "S04": "propose", "S05": "propose", "S06": "escalate", "D01": "skip"})
        r = E.run(self.root, MODS)
        self.assertEqual(r["evaluated"], 7)
        self.assertEqual(r["skipped"] + r["escalated"] + r["proposed"], 7)
        self.assertEqual(r["skip_rate"], round(r["skipped"] / 7, 4))
        self.assertGreaterEqual(r["escalated"], 1)                     # S03 "unable to sponsor" is escalated, not skipped
        self.assertIn("S03", [d["case_id"] for d in r["disagreements"]])  # this test's label says skip: the disagreement is reported

    def test_a_dead_case_is_skipped_as_confirmed_gone(self):
        got, why = E.outcome(self.cases[-1], MODS, None, self.root)
        self.assertEqual((got, why), ("skip", "confirmed gone (404 lookup)"))

    def test_show_prints_the_whole_text_so_late_eligibility_wording_is_visible(self):
        job = E.gh(9900000399, "Machine Learning Engineer", "x " * 5000 + "Candidates may need to meet certain legal status requirements.")
        case = {"case_id": "X01", "label": "SYNTHETIC", "kind": "long", "key": "anthropic:9900000399", "job": job,
                "liveness": {"listed": True}, "title_untrusted": job["title"]}
        (self.root / "evaluation" / "cases.json").write_text(json.dumps({"cases": [case]}))
        out = E.io.StringIO()
        with contextlib.redirect_stdout(out):
            E.show("X01", self.root)
        self.assertIn("legal status requirements", out.getvalue())


# Two real LIVE 404s from js5-live-2026-12-12: their text must resolve in JS4 Day 2's saved listing (read-only).
DEAD = ["5413374008", "5421566008"]


def my_labeled_rows():
    """The header and my 34 labeled rows (H01-S06), byte for byte: the first 35 lines of evaluation/expected.csv."""
    lines = (H.ROOT / "evaluation" / "expected.csv").read_bytes().split(b"\n")
    assert lines[0].startswith(b"case_id,") and lines[34].startswith(b"S06,"), "expected.csv no longer starts with my 34 rows"
    return b"\n".join(lines[:35]) + b"\n"


class LiveCases(unittest.TestCase):
    """The LIVE rule (IMPLEMENTATION-NOTES note 2, decided 2026-12-13) on a SYNTHETIC proposal in a temporary
    folder. My 34 labeled rows are copied in, read-only, as the rows I have already written."""

    def setUp(self):
        extra = [H.outcome(f"anthropic:{300 + i}", outcome="skip") for i in range(12)] + [H.outcome("openai:esc1", outcome="escalate")]
        self.tmp, self.root, prop = H.make_root(n_anthropic=8, n_openai=4, extra=extra)
        runs = self.root / "runs" / "r"
        jobs = {"anthropic": [100 + i for i in range(8)] + [300 + i for i in range(12)],
                "openai": [f"o{i}" for i in range(4)] + ["esc1"]}
        for board, ids in jobs.items():
            (runs / board).mkdir(parents=True)
            raw = json.dumps({"jobs": [{"id": i, "title": f"Engineer {i}"} for i in ids]}).encode()
            (runs / board / "raw.json").write_bytes(raw)
            prop["sources"][board]["raw_sha256"] = E.hashlib.sha256(raw).hexdigest()
        (self.root / "proposals" / "prop-r.json").write_text(json.dumps(prop), encoding="utf-8")
        self.prop = prop
        body = b'{"status":404,"error":"Job not found"}'
        lookups = []
        for pid, role, status in [(DEAD[0], "not_listed", 404), ("101", "control", 200), (DEAD[1], "not_listed", 404),
                                  ("999", "not_listed", None)]:
            f = f"lookup-{pid}-http{status}.json"
            (runs / "anthropic" / f).write_bytes(body)
            lookups.append({"key": f"anthropic:{pid}", "role": role, "url": E.LOOKUP_URL.format(id=pid), "status": status,
                            "raw_file": f, "raw_sha256": E.hashlib.sha256(body).hexdigest()})
        (runs / "anthropic" / "lookups.json").write_text(json.dumps({"lookups": lookups}), encoding="utf-8")
        self.lookups = lookups
        (self.root / "evaluation").mkdir()
        self.old = my_labeled_rows()
        (self.root / "evaluation" / "expected.csv").write_bytes(self.old)

    def tearDown(self):
        self.tmp.cleanup()

    def rows(self):
        with open(self.root / "evaluation" / "expected.csv", newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def test_my_labeled_rows_stay_byte_identical_and_the_file_stays_lf(self):
        E.build("r", self.root)
        now = (self.root / "evaluation" / "expected.csv").read_bytes()
        self.assertTrue(now.startswith(self.old))                       # every byte I wrote is kept; rows are only appended
        self.assertNotIn(b"\r", now)
        n_old = len(list(csv.DictReader(E.io.StringIO(self.old.decode(), newline=""))))
        new = self.rows()[n_old:]
        self.assertEqual([r["case_id"] for r in new], [f"L{i:02d}" for i in range(1, len(new) + 1)])
        self.assertTrue(all(r["expected"] == "" and r["my_reason"] == "" for r in new))   # left for me to label

    def test_proposed_cases_skip_postings_already_in_the_set(self):
        got = E.live_selection(self.prop, self.lookups, existing_ids={"100", "101"})
        self.assertEqual([k for kind, k in got if kind == "live-proposed"], [f"anthropic:{i}" for i in range(102, 107)])

    def test_the_skip_draw_is_the_documented_one_over_the_whole_pool(self):
        got = E.live_selection(self.prop, self.lookups, existing_ids=set())
        pool = sorted(f"anthropic:{300 + i}" for i in range(12))
        self.assertEqual([k for kind, k in got if kind == "live-skipped"], E.random.Random(20261213).sample(pool, 5))

    def test_dead_cases_are_only_unlisted_postings_whose_lookup_answered_404(self):
        cases = E.build("r", self.root)
        dead = [c for c in cases if c["kind"] == "live-dead"]
        self.assertEqual([c["key"] for c in dead], [f"anthropic:{p}" for p in DEAD])   # not the control, not the inconclusive one
        for c in dead:
            self.assertEqual(c["label"], "LIVE")
            self.assertEqual(c["liveness"]["lookup_status"], 404)
            self.assertTrue((self.root.parent / c["liveness"]["evidence"]).is_file())
            self.assertTrue(c["source"]["file"].startswith("js4-plan-evidence-memory/runs/day2-2026-12-06/"))
            self.assertEqual(E.outcome(c, MODS, None, self.root), ("skip", "confirmed gone (404 lookup)"))

    def test_no_posting_appears_twice(self):
        cases = E.build("r", self.root)
        ids = [c["key"].split(":", 1)[1] for c in cases]
        self.assertEqual(len(ids), len(set(ids)))

    def test_a_duplicate_is_refused_never_replaced(self):
        with self.assertRaises(ValueError):
            E.live_selection(self.prop, self.lookups, existing_ids={DEAD[0]})

    def test_a_404_file_that_does_not_match_its_record_is_refused_and_nothing_is_written(self):
        (self.root / "runs" / "r" / "anthropic" / f"lookup-{DEAD[0]}-http404.json").write_bytes(b'{"status":200}')
        with self.assertRaises(ValueError):
            E.build("r", self.root)
        self.assertEqual((self.root / "evaluation" / "expected.csv").read_bytes(), self.old)
        self.assertFalse((self.root / "evaluation" / "cases.json").exists())


if __name__ == "__main__":
    unittest.main()
