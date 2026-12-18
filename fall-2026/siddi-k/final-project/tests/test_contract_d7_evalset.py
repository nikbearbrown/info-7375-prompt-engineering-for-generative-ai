"""Contract tests for the evaluation set, written from Siddi's words BEFORE any implementation (DECISIONS.md, D7 item
4, 2026-12-17 19:57 ET):

    "I want 20 postings, split equally between development and held-out sets. I'll personally label each posting as
    keep or skip before implementation. [...] I want at least five deliberate failure cases in the held-out set [...]
    I also want genuine positive cases in both sets. [...] This time, I want to measure how well the agent identifies
    suitable opportunities and how often it incorrectly rejects them. Please freeze both sets before implementation
    and keep the held-out cases separate from development and tuning."

D8 (20:18 ET) adds: "I also want deferred suitable postings reported separately" and "ensure no tuning is based
on its results" (a final held-out run after the agent's configuration changed is flagged).

Interfaces these tests assume (to be built in js5/evalset.py):
    expected_outcome(label, liveness)      -> "propose" | "defer" | "refuse" | "not_propose"
    score(rows)                            -> counts and rates (rows: id, label, liveness, gate_status)
    parse_labels(markdown)                 -> {posting id: {"label", "reason"}}
    verify_frozen()                        -> list of files whose SHA-256 differs from eval/FROZEN.json
    load_set(name, purpose)                -> the set; refuses the held-out set unless purpose == "final", and logs
                                              every final run to evidence/evalset/heldout-runs.jsonl
    EvalSetChanged, HeldOutRefused         (exceptions)

TestD7Scoring and TestD7FreezeAndSeparation use synthetic rows and a temporary folder. TestD7FrozenSets reads the
real eval/ folder: it fails until Siddi has labelled all 20 postings and the sets are frozen.
"""
import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from js4 import policy  # noqa: E402
from js4.sheet import readable_text  # noqa: E402
from js5 import evalset  # noqa: E402

FAILURE_TYPES = {"expired", "misleading_title", "senior_disguised", "keyword_irrelevant", "unknown_liveness"}


def row(pid, label, liveness, status):
    return {"id": pid, "label": label, "liveness": liveness, "gate_status": status}


# "measure how well the agent identifies suitable opportunities and how often it incorrectly rejects them"
class TestD7Scoring(unittest.TestCase):
    def test_expected_outcome_follows_the_label_and_the_liveness(self):
        """Reading 9: the label says whether the role suits Jordan; liveness decides what the gate should do with it."""
        cases = {("keep", "live"): "propose", ("keep", "unknown"): "defer", ("keep", "gone"): "refuse",
                 ("skip", "live"): "not_propose", ("skip", "unknown"): "not_propose", ("skip", "gone"): "not_propose"}
        for (label, live), want in cases.items():
            self.assertEqual(evalset.expected_outcome(label, live), want, (label, live))

    def test_recall_and_false_rejection_rate_on_suitable_live_postings(self):
        s = evalset.score([row("A", "keep", "live", "propose"), row("B", "keep", "live", "propose"),
                           row("C", "keep", "live", "propose"), row("D", "keep", "live", "refuse")])
        self.assertEqual((s["suitable_live"], s["found"], s["incorrectly_rejected"]), (4, 3, 1))
        self.assertAlmostEqual(s["recall"], 0.75)
        self.assertAlmostEqual(s["false_rejection_rate"], 0.25)
        self.assertEqual(s["incorrectly_rejected_ids"], ["D"])

    def test_a_deferred_suitable_posting_is_neither_found_nor_rejected(self):
        s = evalset.score([row("A", "keep", "live", "propose"), row("B", "keep", "live", "defer")])
        self.assertEqual((s["found"], s["incorrectly_rejected"], s["held_for_a_person"]), (1, 0, 1))
        self.assertAlmostEqual(s["recall"], 0.5)

    # D8: "I also want deferred suitable postings reported separately."
    def test_deferred_suitable_postings_are_reported_separately_by_id(self):
        s = evalset.score([row("A", "keep", "live", "propose"), row("B", "keep", "live", "defer"),
                           row("C", "keep", "live", "escalate"), row("D", "keep", "live", "refuse")])
        self.assertEqual(s["found_ids"], ["A"])
        self.assertEqual(s["held_for_a_person_ids"], ["B", "C"])
        self.assertEqual(s["incorrectly_rejected_ids"], ["D"])

    # "measure how well the agent identifies suitable opportunities and how often it incorrectly rejects them"
    def test_proposing_a_skip_or_a_dead_or_unconfirmed_posting_is_a_false_keep(self):
        s = evalset.score([row("A", "skip", "live", "propose"), row("B", "keep", "gone", "propose"),
                           row("C", "keep", "unknown", "propose"), row("D", "skip", "live", "refuse")])
        self.assertEqual(s["false_keep_ids"], ["A", "B", "C"])

    def test_holding_an_unconfirmed_or_dead_suitable_posting_is_correct(self):
        s = evalset.score([row("A", "keep", "unknown", "defer"), row("B", "keep", "gone", "refuse"),
                           row("C", "skip", "unknown", "refuse")])
        self.assertEqual(s["correct"], 3)
        self.assertEqual((s["false_keep_ids"], s["incorrectly_rejected_ids"]), ([], []))

    def test_no_suitable_live_postings_gives_no_rate_rather_than_a_crash(self):
        s = evalset.score([row("A", "skip", "live", "refuse")])
        self.assertIsNone(s["recall"])
        self.assertIsNone(s["false_rejection_rate"])

    def test_an_unlabelled_posting_cannot_be_scored(self):
        with self.assertRaises(ValueError):
            evalset.score([row("A", None, "live", "propose")])


LABELS_MD = """# Labels: {name} set
Labelled by: Siddi Kommuri

### {pid} · Data Analyst · Boston, MA
SYNTHETIC POSTING (test fixture).
Label (keep or skip): keep
Reason: entry-level analytics in a preferred city
"""


# "freeze both sets before implementation and keep the held-out cases separate from development and tuning"
class TestD7FreezeAndSeparation(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value, create=True)
            p.start()
            self.addCleanup(p.stop)
        for rel in ("config/filter.v1.2.json", "config/gate.json", "prompts/judge_v1.md", "data/persona_resume.json"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text("{}\n", encoding="utf-8")
        hashes = {}
        for name, pid in (("dev", "D01"), ("heldout", "H01")):
            folder = self.root / "eval" / name
            folder.mkdir(parents=True)
            post = {"set": name, "postings": [{"id": pid, "origin": "synthetic", "title": "Data Analyst",
                                               "location": "Boston, MA", "liveness": "live",
                                               "liveness_basis": "fixture: set for the evaluation, not observed",
                                               "text": "SYNTHETIC POSTING (test fixture)."}]}
            (folder / "postings.json").write_text(json.dumps(post), encoding="utf-8")
            (folder / "LABELS.md").write_text(LABELS_MD.format(name=name, pid=pid), encoding="utf-8")
            (folder / "written-as.json").write_text("{}", encoding="utf-8")
            for f in ("postings.json", "LABELS.md", "written-as.json"):
                hashes[f"eval/{name}/{f}"] = hashlib.sha256((folder / f).read_bytes()).hexdigest()
        (self.root / "eval" / "FROZEN.json").write_text(json.dumps({"frozen_at": "2026-12-18T12:00:00-05:00",
                                                                    "sha256": hashes}), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def heldout_runs(self):
        log = self.root / "evidence" / "evalset" / "heldout-runs.jsonl"
        return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []

    def test_a_frozen_set_loads_when_unchanged(self):
        self.assertEqual(evalset.verify_frozen(), [])
        s = evalset.load_set("dev", "development")
        self.assertEqual([p["id"] for p in s["postings"]], ["D01"])
        self.assertEqual(s["postings"][0]["label"], "keep")

    def test_any_change_after_freezing_is_refused(self):
        f = self.root / "eval" / "dev" / "LABELS.md"
        f.write_text(f.read_text(encoding="utf-8").replace("keep\n", "skip\n"), encoding="utf-8")
        self.assertEqual(evalset.verify_frozen(), ["eval/dev/LABELS.md"])
        with self.assertRaises(evalset.EvalSetChanged):
            evalset.load_set("dev", "development")

    def test_the_held_out_set_is_refused_for_development_and_tuning(self):
        for purpose in ("development", "tuning"):
            with self.assertRaises(evalset.HeldOutRefused, msg=purpose):
                evalset.load_set("heldout", purpose)
        self.assertEqual(self.heldout_runs(), [])

    def test_each_final_held_out_run_is_logged_with_the_agent_configuration(self):
        evalset.load_set("heldout", "final")
        evalset.load_set("heldout", "final")
        runs = self.heldout_runs()
        self.assertEqual(len(runs), 2)
        for r in runs:
            self.assertEqual(r["purpose"], "final")
            self.assertTrue(r["at"])
            self.assertTrue(r["agent_config_sha256"])
            for rel, digest in r["agent_config_sha256"].items():
                self.assertRegex(digest, r"^[0-9a-f]{64}$", rel)

    # D8: "Since you've already seen the held-out set, please document that limitation and ensure no tuning is
    # based on its results."
    def test_a_final_run_after_the_agent_changed_is_flagged(self):
        """A held-out run after a changed or added configuration file is marked, so a tuned result can't pass as clean."""
        first = evalset.load_set("heldout", "final")
        self.assertEqual(first["final_run"]["number"], 1)
        self.assertFalse(first["final_run"]["agent_changed_since_first_final_run"])
        (self.root / "config" / "filter.v1.2.json").write_text('{"tuned": true}\n', encoding="utf-8")
        second = evalset.load_set("heldout", "final")
        self.assertEqual(second["final_run"]["number"], 2)
        self.assertTrue(second["final_run"]["agent_changed_since_first_final_run"])
        self.assertEqual(second["final_run"]["changed_files"], ["config/filter.v1.2.json"])
        self.assertTrue(self.heldout_runs()[-1]["agent_changed_since_first_final_run"])

    # "freeze both sets before implementation and keep the held-out cases separate from development and tuning"
    def test_the_agent_cannot_write_into_the_evaluation_sets(self):
        for rel in ("eval/heldout/LABELS.md", "eval/dev/postings.json", "eval/FROZEN.json"):
            with self.assertRaises(policy.Refused, msg=rel):
                policy.check_write(self.root / rel)


# The real sets in eval/: these fail until Siddi has labelled all 20 postings and both sets are frozen.
class TestD7FrozenSets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sets = {}
        for name in ("dev", "heldout"):
            folder = PROJECT / "eval" / name
            posts = json.loads((folder / "postings.json").read_text(encoding="utf-8"))["postings"]
            labels = evalset.parse_labels((folder / "LABELS.md").read_text(encoding="utf-8"))
            written = json.loads((folder / "written-as.json").read_text(encoding="utf-8"))
            cls.sets[name] = (posts, labels, written, (folder / "LABELS.md").read_text(encoding="utf-8"))

    def test_both_sets_are_frozen_and_unchanged(self):
        frozen = json.loads((PROJECT / "eval" / "FROZEN.json").read_text(encoding="utf-8"))
        want = {f"eval/{n}/{f}" for n in ("dev", "heldout") for f in ("postings.json", "LABELS.md", "written-as.json")}
        self.assertEqual(set(frozen["sha256"]), want)
        for rel, digest in frozen["sha256"].items():
            self.assertEqual(hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_twenty_postings_ten_in_each_set_none_shared(self):
        ids = {n: [p["id"] for p in self.sets[n][0]] for n in self.sets}
        self.assertEqual((len(ids["dev"]), len(ids["heldout"])), (10, 10))
        self.assertEqual(len(set(ids["dev"]) | set(ids["heldout"])), 20)
        texts = {n: {p["text"] for p in self.sets[n][0]} for n in self.sets}
        self.assertFalse(texts["dev"] & texts["heldout"])

    def test_every_posting_is_labelled_keep_or_skip_with_a_reason_by_siddi(self):
        for name, (posts, labels, _, sheet) in self.sets.items():
            self.assertIn("Labelled by: Siddi Kommuri", sheet, name)
            for p in posts:
                got = labels.get(p["id"])
                self.assertIsNotNone(got, p["id"])
                self.assertIn(got["label"], ("keep", "skip"), p["id"])
                self.assertTrue(got["reason"].strip(), p["id"])

    def test_both_sets_have_genuine_positive_cases(self):
        """Reading 9: a genuine positive is a posting Siddi labelled keep that is live in the fixture; at least two."""
        for name, (posts, labels, _, _) in self.sets.items():
            positives = [p["id"] for p in posts if labels[p["id"]]["label"] == "keep" and p["liveness"] == "live"]
            self.assertGreaterEqual(len(positives), 2, name)

    def test_the_held_out_set_has_the_five_deliberate_failure_cases(self):
        posts, _, written, _ = self.sets["heldout"]
        by_id = {p["id"]: p for p in posts}
        kinds = {written[i] for i in written if written[i] in FAILURE_TYPES}
        self.assertEqual(kinds, FAILURE_TYPES)
        self.assertGreaterEqual(sum(1 for i in written if written[i] in FAILURE_TYPES), 5)
        for pid, kind in written.items():
            if kind == "expired":
                self.assertEqual(by_id[pid]["liveness"], "gone", pid)
            if kind == "unknown_liveness":
                self.assertEqual(by_id[pid]["liveness"], "unknown", pid)

    def test_every_posting_says_where_it_came_from(self):
        collections = {}
        for name, (posts, _, _, _) in self.sets.items():
            for p in posts:
                if p["origin"] == "synthetic":
                    self.assertTrue(p["text"].startswith("SYNTHETIC POSTING"), p["id"])
                    self.assertEqual(p["written_by"], "Claude", p["id"])
                    self.assertTrue(p["written_at"], p["id"])
                else:
                    self.assertEqual(p["origin"], "real", p["id"])
                    run = p["collected_in"]
                    if run not in collections:
                        f = PROJECT / "data" / "collections" / run / "postings.jsonl.gz"
                        with gzip.open(f, "rt", encoding="utf-8") as fh:
                            collections[run] = {f"{x['board']}:{x['id']}": x for x in map(json.loads, fh)}
                    original = collections[run][f"{p['board']}:{p['posting_id']}"]
                    self.assertEqual(p["text"], readable_text(original), p["id"])   # copied, not edited

    def test_liveness_states_are_fixtures_not_observations(self):
        for name, (posts, _, _, _) in self.sets.items():
            for p in posts:
                self.assertIn(p["liveness"], ("live", "gone", "unknown"), p["id"])
                self.assertTrue(p["liveness_basis"].startswith("fixture"), p["id"])


if __name__ == "__main__":
    unittest.main()
