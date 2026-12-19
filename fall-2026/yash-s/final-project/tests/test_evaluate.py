"""Tests of evaluation/evaluate.py (EVALUATION-DESIGN.md sections 1, 3.3, 3.5 and 6).

WRITTEN BY CLAUDE CODE on 2026-12-18, at Yash's request ("Implement evaluate.py according to EVALUATION-DESIGN.md").
Not Yash's tests. Every key map, label and seal here is SYNTHETIC, built in a temporary folder. The postings come from
fixtures/listings/ (saved public postings, none of them in the held-out pool). These tests never read the sealed
folder and never draw the real sample. Most use a recording stand-in for the agent's classify(), so they can show
that nothing is computed when a check fails. The expected counts follow from the definitions in sections 1 and 3.5.
One test runs the JS5 set on JS5's real, committed files (development cases, never held-out) and checks only its
shape and my label counts, not the agreement: the agreement is the evaluation's result, not a property of the code.
"""
import contextlib
import csv
import hashlib
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

import gate_harness  # noqa: F401  (loads the network guard for this process)

PROJECT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "evaluation"))
import evaluate as EV     # noqa: E402
import seal as SEAL       # noqa: E402

REASON = "SYNTHETIC label reason, in my own words."
# case -> (stratum, my label, the stand-in agent's outcome). Section 1: a miss is keep -> skip; a wrong keep is
# propose -> drop. B-05 and B-06 disagree but are neither.
PLAN = {"B-01": ("S1", "keep", "propose"), "B-02": ("S1", "drop", "propose"), "B-03": ("S2", "keep", "skip"),
        "B-04": ("S2", "drop", "skip"), "B-05": ("S3", "needs_advice", "propose"), "B-06": ("S3", "keep", "escalate")}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Fixture:
    """A SYNTHETIC final-project folder (rules and persona copied) with an unsealed held-out or dev set."""

    def __init__(self, test, which="heldout", plan=PLAN):
        d = tempfile.TemporaryDirectory()
        test.addCleanup(d.cleanup)
        self.siblings = pathlib.Path(d.name)
        self.root = self.siblings / "final-project"
        for sub in ("rules", "persona"):
            shutil.copytree(PROJECT / sub, self.root / sub)
        self.which, self.plan = which, plan
        listing = json.loads((PROJECT / "fixtures" / "listings" / "ashby-openai.json").read_text(encoding="utf-8"))
        self.jobs = listing["jobs"][:len(plan)]
        self.raw_rel = "runs/synthetic/raw-ashby-openai.json"
        raw = json.dumps({"jobs": self.jobs}).encode("utf-8")
        (self.siblings / self.raw_rel).parent.mkdir(parents=True)
        (self.siblings / self.raw_rel).write_bytes(raw)
        self.raw_sha = sha(raw)
        self.ids = {cid: str(self.jobs[i]["id"]) for i, cid in enumerate(sorted(plan))}
        self.cases = [{"case_id": cid, "key": f"openai:{self.ids[cid]}", "stratum": plan[cid][0],
                       "raw_file": self.raw_rel, "raw_sha256": self.raw_sha, "json_path": f"jobs[{i}]"}
                      for i, cid in enumerate(sorted(plan))]
        self.ev = self.root / "evaluation" / which
        self.ev.mkdir(parents=True)
        self.write("blind_cases.json", json.dumps({"cases": [{"case_id": c} for c in sorted(plan)]}).encode("utf-8"))
        self.key_map = json.dumps({"record": "key_map", "set": which, "cases": self.cases}).encode("utf-8")
        self.write("key_map.json", self.key_map)
        self.write("key_map.sha256", f"{sha(self.key_map)}  {which}-key_map.json\n".encode("utf-8"))
        self.labels = self.labels_csv({cid: v[1] for cid, v in plan.items()})
        self.write("labels.csv", self.labels)
        if which == "heldout":
            self.write("labels.sha256", f"{sha(self.labels)}  heldout-labels.csv\n".encode("utf-8"))
        self.calls = []

    def write(self, name, data):
        (self.ev / name).write_bytes(data)

    @staticmethod
    def labels_csv(labels):
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(SEAL.COLUMNS)
        w.writerows([cid, lab, REASON, "", "2026-12-18"] for cid, lab in sorted(labels.items()))
        return out.getvalue().encode("utf-8")

    def classify(self, job, board, i, doc, raw_file, raw_sha, run_id, rules, resolutions):
        """The stand-in agent: the outcome PLAN gives this posting, with a reason and its evidence."""
        cid = next(c for c, pid in self.ids.items() if pid == str(job["id"]))
        self.calls.append(cid)
        outcome = self.plan[cid][2]
        out = {"key": f"{board}:{job['id']}", "outcome": outcome,
               "evidence": {"raw_file": raw_file, "raw_sha256": raw_sha, "json_path": f"jobs[{i}]"}}
        if outcome == "propose":
            out.update(category="confirmed", reasons=[f"SYNTHETIC reason for {cid}"])
        else:
            out["reason"] = f"SYNTHETIC reason for {cid}"
        return out

    def run(self, committed=lambda path: (True, ""), classify=None):
        return EV.evaluate(self.which, root=self.root, committed=committed, siblings=self.siblings,
                           classify=classify or self.classify)


class Refusals(unittest.TestCase):
    def assertRefusedWithNothingComputed(self, f, words, **kw):
        with self.assertRaises(EV.Refused) as ctx:
            f.run(**kw)
        self.assertIn(words, str(ctx.exception))
        self.assertEqual(f.calls, [])                              # no agent outcome was computed

    def test_before_unsealing_nothing_is_computed(self):
        f = Fixture(self)
        (f.ev / "key_map.json").unlink()
        (f.ev / "labels.csv").unlink()
        self.assertRefusedWithNothingComputed(f, "not unsealed yet")

    def test_labels_that_do_not_match_their_seal_are_refused(self):
        f = Fixture(self)
        f.write("labels.csv", f.labels.replace(b"B-01,keep", b"B-01,drop"))
        self.assertRefusedWithNothingComputed(f, "MISMATCH")

    def test_a_key_map_that_does_not_match_its_seal_is_refused(self):
        f = Fixture(self)
        f.write("key_map.json", f.key_map.replace(b'"S1"', b'"S2"', 1))
        self.assertRefusedWithNothingComputed(f, "MISMATCH")

    def test_a_missing_label_is_refused_even_when_the_seal_matches(self):
        f = Fixture(self)
        short = f.labels_csv({cid: v[1] for cid, v in PLAN.items() if cid != "B-06"})
        f.write("labels.csv", short)
        f.write("labels.sha256", f"{sha(short)}  heldout-labels.csv\n".encode("utf-8"))
        self.assertRefusedWithNothingComputed(f, "have no label")

    def test_files_that_are_not_committed_are_refused(self):
        f = Fixture(self)
        self.assertRefusedWithNothingComputed(f, "not committed", committed=lambda path: (False, "not committed in git"))

    def test_the_held_out_results_are_reported_once(self):
        f = Fixture(self)
        rel, _ = EV.write_results(f.run(), root=f.root)
        self.assertEqual(rel, "evaluation/results/heldout.json")
        f.calls.clear()
        self.assertRefusedWithNothingComputed(f, "reported once")

    def test_a_raw_file_that_does_not_match_its_recorded_hash_is_refused(self):
        f = Fixture(self)
        (f.siblings / f.raw_rel).write_bytes((f.siblings / f.raw_rel).read_bytes() + b" ")
        with self.assertRaises(EV.Refused) as ctx:
            f.run()
        self.assertIn("does not match the SHA-256", str(ctx.exception))

    def test_dev_needs_its_key_map_unsealed_and_matching(self):
        f = Fixture(self, which="dev")
        f.write("key_map.sha256", f"{'0' * 64}  dev-key_map.json\n".encode("utf-8"))
        self.assertRefusedWithNothingComputed(f, "does not match")
        (f.ev / "key_map.json").unlink()
        self.assertRefusedWithNothingComputed(f, "not committed yet")

    def test_held_out_results_cannot_be_printed_only(self):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(EV.main(["--set", "heldout", "--print-only"]), 2)
        self.assertIn("written once", err.getvalue())


class Counts(unittest.TestCase):
    def test_confusion_misses_wrong_keeps_and_groups(self):
        f = Fixture(self)
        doc = f.run()
        s = doc["summary"]
        self.assertEqual(sorted(f.calls), sorted(PLAN))
        self.assertEqual(s["confusion"], {"keep": {"propose": 1, "skip": 1, "escalate": 1},
                                          "drop": {"propose": 1, "skip": 1, "escalate": 0},
                                          "needs_advice": {"propose": 1, "skip": 0, "escalate": 0}})
        self.assertEqual((s["misses"]["case_ids"], s["misses"]["labeled_keep"]), (["B-03"], 3))
        self.assertEqual((s["wrong_keeps"]["case_ids"], s["wrong_keeps"]["proposed"]), (["B-02"], 3))
        self.assertEqual(s["agreements"], "2 of 6")
        self.assertEqual([r["case_id"] for r in doc["disagreements"]], ["B-02", "B-03", "B-05", "B-06"])
        self.assertEqual({g: v["cases"] for g, v in doc["by_group"].items()}, {"S1": 2, "S2": 2, "S3": 2})
        self.assertEqual(doc["by_group"]["S1"]["wrong_keeps"]["case_ids"], ["B-02"])
        self.assertEqual(doc["by_group"]["S2"]["misses"]["case_ids"], ["B-03"])
        self.assertEqual(doc["disclosure"], EV.ENRICHED)
        self.assertEqual(s["reasons"], {"with_reason_and_evidence": "6 of 6", "missing": []})
        self.assertEqual(doc["inputs"]["labels"]["sha256"], sha(f.labels))

    def test_an_outcome_without_a_reason_or_evidence_is_counted(self):
        f = Fixture(self)

        def no_reason(*args):
            out = f.classify(*args)
            if out["key"].endswith(f.ids["B-04"]):
                out["reason"] = ""
            if out["key"].endswith(f.ids["B-01"]):
                out["evidence"] = {}
            return out
        self.assertEqual(f.run(classify=no_reason)["summary"]["reasons"],
                         {"with_reason_and_evidence": "4 of 6", "missing": ["B-01", "B-04"]})

    def test_a_zero_count_shows_the_rule_of_three_only_when_it_says_something(self):
        self.assertEqual(EV.count_text(0, 16), "0 of 16 (rule of three: consistent with a rate up to about 19%)")
        self.assertEqual((EV.count_text(0, 3), EV.count_text(2, 16)), ("0 of 3", "2 of 16"))

    # Audit finding F9 (2026-12-19, added by Claude Code): misses are counted against the cases labeled keep and
    # wrong keeps against the proposed cases; the pooled summary carries no rule-of-three bound.
    @staticmethod
    def _row(case_id, group, label, outcome):
        return {"case_id": case_id, "group": group, "label": label, "outcome": outcome,
                "agree": EV.LABEL_TO_OUTCOME[label] == outcome, "reason_and_evidence": True}

    def test_f9_misses_are_not_measurable_without_keep_labels(self):
        rows = ([self._row(f"P{i}", "S1", "drop" if i < 2 else "needs_advice", "propose") for i in range(8)]
                + [self._row(f"K{i}", "S2", "drop", "skip") for i in range(16)])
        pooled = EV.summarize(rows, pooled=True)
        self.assertEqual(pooled["misses"]["of_labeled_keep"], EV.NOT_MEASURABLE)
        self.assertEqual((pooled["misses"]["skipped"], pooled["wrong_keeps"]["of_proposed"]), (16, "2 of 8"))
        self.assertNotIn("rule of three", json.dumps(pooled))
        s1, s2 = EV.summarize(rows[:8]), EV.summarize(rows[8:])
        self.assertEqual((s1["misses"]["of_labeled_keep"], s1["misses"]["skipped"]), (EV.NOT_MEASURABLE, 0))
        self.assertEqual(s2["wrong_keeps"]["of_proposed"], "none proposed")

    def test_f9_denominators_are_keep_labels_and_proposals(self):
        doc = Fixture(self).run()
        s = doc["summary"]
        self.assertEqual((s["misses"]["of_labeled_keep"], s["wrong_keeps"]["of_proposed"]), ("1 of 3", "1 of 3"))
        self.assertEqual(doc["by_group"]["S1"]["wrong_keeps"]["of_proposed"], "1 of 2")
        self.assertEqual(doc["by_group"]["S2"]["misses"]["of_labeled_keep"], "1 of 1")
        keep = [self._row(f"K{i}", "S2", "keep", "propose") for i in range(4)]
        self.assertEqual(EV.summarize(keep)["misses"]["of_labeled_keep"],
                         "0 of 4 (rule of three: consistent with a rate up to about 75%)")
        self.assertEqual(EV.summarize(keep, pooled=True)["misses"]["of_labeled_keep"], "0 of 4")

    def test_f9_reread_recomputes_a_saved_result_and_leaves_it_unchanged(self):
        doc = Fixture(self).run()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        src = pathlib.Path(folder.name) / "heldout.json"
        old = json.loads(json.dumps(doc))
        for s in [old["summary"]] + list(old["by_group"].values()):       # the format saved before 2026-12-19
            s["misses"] = {k: s["misses"][k] for k in ("count", "labeled_keep", "case_ids")}
            s["wrong_keeps"] = {k: s["wrong_keeps"][k] for k in ("count", "proposed", "case_ids")}
        data = json.dumps(old, indent=1).encode("utf-8")
        src.write_bytes(data)
        again = EV.reread(src, root=pathlib.Path(folder.name))
        self.assertEqual(src.read_bytes(), data)
        self.assertEqual((again["record"], again["source"], again["source_sha256"]),
                         ("evaluation_reread", "heldout.json", sha(data)))
        self.assertEqual(again["summary"]["misses"]["of_labeled_keep"], "1 of 3")
        self.assertEqual(again["by_group"]["S1"]["wrong_keeps"]["of_proposed"], "1 of 2")
        self.assertEqual([r["case_id"] for r in again["disagreements"]], ["B-02", "B-03", "B-05", "B-06"])
        other = pathlib.Path(folder.name) / "other.json"
        other.write_text(json.dumps({"record": "failure_cases"}), encoding="utf-8")
        with self.assertRaises(ValueError):
            EV.reread(other)

    def test_the_agents_own_classify_runs_on_the_postings(self):
        f = Fixture(self, plan={"B-01": ("S1", "drop", None), "B-02": ("S2", "keep", None)})
        listing = json.loads((PROJECT / "fixtures" / "listings" / "ashby-openai.json").read_text(encoding="utf-8"))
        rules = EV.PROP.load_rules(PROJECT)
        proposed = next(j for i, j in enumerate(listing["jobs"]) if EV.PROP.classify(
            j, "openai", i, listing, "f.json", "0" * 64, "t", rules)["outcome"] == "propose")
        excluded = dict(proposed, id=f"{proposed['id']}-x",
                        descriptionHtml=proposed["descriptionHtml"] + "<p>U.S. citizenship is required for this role.</p>")
        raw = json.dumps({"jobs": [excluded, proposed]}).encode("utf-8")
        (f.siblings / f.raw_rel).write_bytes(raw)
        cases = [{"case_id": cid, "key": f"openai:{job['id']}", "stratum": stratum, "raw_file": f.raw_rel,
                  "raw_sha256": sha(raw), "json_path": f"jobs[{i}]"}
                 for i, (cid, stratum, job) in enumerate((("B-01", "S1", excluded), ("B-02", "S2", proposed)))]
        key_map = json.dumps({"record": "key_map", "set": "heldout", "cases": cases}).encode("utf-8")
        f.write("key_map.json", key_map)
        f.write("key_map.sha256", f"{sha(key_map)}  heldout-key_map.json\n".encode("utf-8"))
        doc = EV.evaluate("heldout", root=f.root, committed=lambda path: (True, ""), siblings=f.siblings)
        self.assertEqual([(r["case_id"], r["outcome"], r["agree"]) for r in doc["cases"]],
                         [("B-01", "skip", True), ("B-02", "propose", True)])
        self.assertIn("citizenship", doc["cases"][0]["agent_reason"])


class JS5Set(unittest.TestCase):
    def test_the_js5_set_reads_my_53_labels_and_reports_every_case(self):
        if not (EV.SIBLINGS / EV.JS5_CASES[0]).exists():
            self.skipTest("the JS5 folder is not next to this one (a sparse clone)")
        doc = EV.evaluate("js5")
        s = doc["summary"]
        self.assertEqual(s["cases"], 53)
        self.assertEqual({lab: sum(row.values()) for lab, row in s["confusion"].items()},
                         {"keep": 17, "drop": 33, "needs_advice": 3})       # my JS5 labels: 17 propose, 33 skip, 3 escalate
        self.assertEqual(len(doc["cases"]), 53)
        self.assertTrue(all(r["group"] and r["agent_reason"] for r in doc["cases"]))

    def test_js5_files_that_do_not_match_their_pins_are_refused(self):
        folder = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        (folder / EV.JS5_CASES[0]).parent.mkdir(parents=True)
        (folder / EV.JS5_CASES[0]).write_text('{"cases": []}', encoding="utf-8")
        with self.assertRaises(EV.Refused) as ctx:
            EV.evaluate("js5", siblings=folder)
        self.assertIn("pinned SHA-256", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
