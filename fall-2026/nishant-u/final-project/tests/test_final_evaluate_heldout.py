"""heldout.evaluate_final: unseal the held-out mapping and run the final agent ONCE on the committed labels.

Refuses: a sealed mapping whose sha256 is not the one in SEAL.json, an incomplete answer sheet, and any
second run (its outputs already exist). Reports confusion counts (agent keep/skip/defer x label), every
disagreement with an excerpt, the guess vs the actual, and says plainly what the labels can and cannot
measure. Written before the code; a CONSTRUCTED kit, captures and labels in a temp root.
"""
import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LONG = " We build dashboards and models with the analytics team every day." * 6


def ev():
    import importlib
    return importlib.import_module("heldout.evaluate_final")


def gh(i, title, location="Boston, MA", extra=""):
    return {"id": i, "title": title, "location": {"name": location},
            "content": f"&lt;p&gt;You know Python and SQL.{extra}{LONG}&lt;/p&gt;"}


class Base(unittest.TestCase):
    # kit id -> (board, job, group, label code)
    KIT = {
        "K01": ("stitchfix", gh(1, "Data Scientist"), "A", "not-fit"),                    # kept -> disagreement
        "K02": ("stitchfix", gh(2, "Stylist"), "A", "not-fit"),                           # skipped -> agrees
        "K03": ("faire", gh(3, "Data Analyst", extra=" You have 3–5 years of experience."), "B", "fit"),  # kept -> agrees
        "K04": ("faire", gh(4, "Data Analyst", "Toronto, ON"), "B", "fit-sponsorship-not-stated"),  # skipped -> disagrees
    }

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="final-eval-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.e = ev()
        self.write()

    def write(self, labels=None, tamper=False):
        root = self.root
        rules = json.loads((ROOT / "heldout/rules.json").read_text(encoding="utf-8"))
        (root / "heldout/kit-20").mkdir(parents=True, exist_ok=True)
        (root / "heldout/sealed").mkdir(parents=True, exist_ok=True)
        (root / "heldout/rules.json").write_text(json.dumps(rules), encoding="utf-8")
        boards = {}
        for kid, (board, job, group, _) in self.KIT.items():
            boards.setdefault(board, []).append(job)
        for run, names in (("2099-c1", ["faire"]), ("2099-c2", ["stitchfix"])):
            raw = root / "runs" / run / "raw"
            raw.mkdir(parents=True, exist_ok=True)
            for n, b in enumerate(names, 1):
                (raw / f"{n:02d}-greenhouse-{b}.body").write_text(json.dumps({"jobs": boards.get(b, [])}), encoding="utf-8")
        mapping = {"seed": 1, "pools": {}, "shortfall": {}, "c1_run": "2099-c1", "c2_run": "2099-c2",
                   "kit": {kid: {"key": f"greenhouse:{b}:{j['id']}", "group": g} for kid, (b, j, g, _) in self.KIT.items()}}
        mb = (json.dumps(mapping, indent=1, sort_keys=True) + "\n").encode("utf-8")
        (root / "heldout/sealed/mapping-20.json").write_bytes(mb)
        seal = {"sealed_mapping_path": "heldout/sealed/mapping-20.json",
                "sealed_mapping_sha256": hashlib.sha256(mb + (b"x" if tamper else b"")).hexdigest(),
                "postings": len(self.KIT)}
        (root / "heldout/kit-20/SEAL.json").write_text(json.dumps(seal), encoding="utf-8")
        (root / "heldout/kit-20/KIT.md").write_text("\n".join(f"## {k}" for k in self.KIT) + "\n", encoding="utf-8")
        with (root / "heldout/kit-20/answers.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["kit_id", "label", "note"])
            for kid, (_, _, _, code) in self.KIT.items():
                w.writerow([kid, (labels or {}).get(kid, code), f"note {kid}"])

    def run_eval(self, guess=2):
        return self.e.run(self.root, guess=guess, include_known=False)


class Counts(Base):
    def test_confusion_counts_and_agreement(self):
        r = self.run_eval()
        c = r["confusion"]
        self.assertEqual(c["keep"]["not fit"], 1)                       # K01
        self.assertEqual(c["skip"]["not fit"], 1)                       # K02
        self.assertEqual(c["keep"]["fit"], 1)                           # K03
        self.assertEqual(c["skip"]["fit, sponsorship not stated"], 1)   # K04
        self.assertEqual((r["agree"], r["disagree"], r["total"]), (2, 2, 4))

    def test_every_disagreement_is_listed_with_an_excerpt(self):
        r = self.run_eval()
        d = {x["kit_id"]: x for x in r["disagreements"]}
        self.assertEqual(set(d), {"K01", "K04"})
        self.assertEqual((d["K01"]["label"], d["K01"]["outcome"], d["K01"]["expected"]), ("not fit", "keep", "skip"))
        self.assertIn("Python and SQL", d["K01"]["excerpt"])
        self.assertEqual(d["K04"]["key"], "greenhouse:faire:4")
        self.assertEqual(d["K04"]["note"], "note K04")

    def test_the_guess_is_compared_with_the_actual(self):
        r = self.run_eval(guess=2)
        self.assertEqual(r["guess"], {"disagreements": 2, "of": 4, "actual": 2})
        md = (self.root / "EVALUATION-FINAL.md").read_text(encoding="utf-8")
        self.assertIn("guessed 2 of 4", md)


class OnlyNotFit(Base):
    KIT = {k: (b, j, g, "not-fit") for k, (b, j, g, _) in Base.KIT.items()}

    def test_all_not_fit_labels_are_stated_as_measuring_only_wrong_keeps(self):
        self.run_eval()
        md = (self.root / "EVALUATION-FINAL.md").read_text(encoding="utf-8")
        self.assertIn("can only measure wrong keeps", md)
        self.assertIn("not missed fits", md)


class Refusals(Base):
    def test_a_seal_mismatch_is_refused_and_nothing_is_written(self):
        self.write(tamper=True)
        with self.assertRaises(self.e.EvaluationRefused):
            self.run_eval()
        self.assertFalse((self.root / "EVALUATION-FINAL.md").exists())

    def test_an_incomplete_sheet_is_refused(self):
        self.write(labels={"K02": ""})
        with self.assertRaises(self.e.EvaluationRefused):
            self.run_eval()

    def test_it_runs_once(self):
        self.run_eval()
        with self.assertRaises(self.e.EvaluationRefused):
            self.run_eval()

    def test_labels_and_kit_are_not_modified(self):
        before = {p: p.read_bytes() for p in (self.root / "heldout/kit-20").iterdir()}
        self.run_eval()
        self.assertEqual(before, {p: p.read_bytes() for p in (self.root / "heldout/kit-20").iterdir()})


class Report(Base):
    def test_the_report_has_the_required_sections(self):
        self.run_eval()
        md = (self.root / "EVALUATION-FINAL.md").read_text(encoding="utf-8")
        for heading in ("## Confusion counts", "## Every disagreement", "## My guess vs the actual",
                        "## Limits", "No tuning after this"):
            self.assertIn(heading, md)


if __name__ == "__main__":
    unittest.main()
