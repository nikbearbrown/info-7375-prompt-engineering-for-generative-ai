"""heldout.kit: the seeded draw and the blind labeling kit (heldout/RULES.md "The draw", "The kit", and the
2026-12-17 amendment: 20 postings, 10/6/4, no top-ups, a three-column answer sheet, heldout/kit-20/).
Written before the code. Uses constructed captures in a temp root; no network.
"""
import csv
import hashlib
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261217
SIZES = {"A": 10, "B": 6, "C": 4}
KIT = "heldout/kit-20"
SEALED = "heldout/sealed/mapping-20.json"


def kit_mod():
    import importlib
    return importlib.import_module("heldout.kit")


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Base(unittest.TestCase):
    """A temp root with: baseline memory, pool_c.json, rules.json pointing at them, and two captures."""

    C1_RUN, C2_RUN = "2099-01-01-c1", "2099-01-01-c2"

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="final-kit-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.k = kit_mod()
        # memory: instacart 100..129 known (100..111 data-titled); faire 500..504 known
        self.memory = {"version": 8, "postings": {}}
        for i in range(100, 130):
            self.memory["postings"][f"greenhouse:instacart:{i}"] = {"title": "Data Analyst" if i < 112 else "Engineer"}
        for i in range(500, 505):
            self.memory["postings"][f"greenhouse:faire:{i}"] = {"title": "Ops"}
        self.pool_c = [f"greenhouse:instacart:{i}" for i in range(100, 112)]   # 12 in the pool
        # C1 lists: faire 500..504 (known) + 900..913 (new: 14); instacart 100..109 (pool, 10 listed) + 120 (known);
        # poshmark: two new
        self.c1 = {
            ("greenhouse", "faire"): [self.gh(i, f"Faire role {i}") for i in list(range(500, 505)) + list(range(900, 914))],
            ("greenhouse", "instacart"): [self.gh(i, f"Instacart role {i}") for i in list(range(100, 110)) + [120]],
            ("ashby", "poshmark"): [self.ashby("aaaaaaaa-0000-0000-0000-00000000000%d" % n, f"Posh role {n}") for n in (1, 2)],
        }
        self.c2 = {
            ("greenhouse", "stitchfix"): [self.gh(i, f"SF role {i}") for i in range(7000, 7012)],
            ("greenhouse", "renttherunway"): [self.gh(i, f"RTR role {i}") for i in range(8000, 8015)],
        }
        self.write_all()

    @staticmethod
    def gh(i, title, content=None):
        content = content or f"&lt;p&gt;About role {title}.&lt;/p&gt;&lt;ul&gt;&lt;li&gt;Python&lt;/li&gt;&lt;/ul&gt;"
        return {"id": i, "title": title, "content": content, "location": {"name": "Boston, MA"},
                "absolute_url": f"https://boards.greenhouse.io/x/jobs/{i}", "updated_at": "2026-12-01"}

    @staticmethod
    def ashby(i, title):
        return {"id": i, "title": title, "descriptionPlain": f"About {title}. SQL.", "location": "San Francisco",
                "secondaryLocations": [{"location": "Remote - US"}], "isRemote": True}

    def write_capture(self, name, run_id, boards, statuses=None):
        run = self.root / "runs" / run_id / "raw"
        run.mkdir(parents=True, exist_ok=True)
        entries = []
        for n, ((system, board), jobs) in enumerate(boards.items(), 1):
            status = (statuses or {}).get(board, 200)
            body = json.dumps({"jobs": jobs}).encode("utf-8")
            stem = f"raw/{n:02d}-{system}-{board}"
            (self.root / "runs" / run_id / f"{stem}.body").write_bytes(body)
            meta = {"status": status, "sha256": sha(body), "parsed": status == 200}
            (self.root / "runs" / run_id / f"{stem}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
            entries.append({"system": system, "board": board, "status": status, "parsed": status == 200,
                            "body": f"{stem}.body", "sha256": sha(body)})
        (self.root / "runs" / run_id / "capture.json").write_text(
            json.dumps({"capture": name, "run_id": run_id, "boards": entries}), encoding="utf-8")

    def write_all(self, statuses=None):
        (self.root / "memory").mkdir(exist_ok=True)
        (self.root / "heldout").mkdir(exist_ok=True)
        mem = (json.dumps(self.memory) + "\n").encode("utf-8")
        (self.root / "memory/memory.json").write_bytes(mem)
        pool = (json.dumps(self.pool_c, indent=1) + "\n").encode("utf-8")
        (self.root / "heldout/pool_c.json").write_bytes(pool)
        rules = json.loads((ROOT / "heldout/rules.json").read_text(encoding="utf-8"))
        rules["memory_baseline"]["sha256"] = sha(mem)
        rules["groups"]["C"]["pool"]["sha256"] = sha(pool)
        rules["groups"]["C"]["pool"]["count"] = len(self.pool_c)
        (self.root / "heldout/rules.json").write_text(json.dumps(rules), encoding="utf-8")
        self.write_capture("C1", self.C1_RUN, self.c1, statuses)
        self.write_capture("C2", self.C2_RUN, self.c2, statuses)

    def build(self):
        return self.k.build(self.root, self.C1_RUN, self.C2_RUN)

    def sealed(self):
        return json.loads((self.root / SEALED).read_text(encoding="utf-8"))

    def kit_text(self):
        return (self.root / KIT / "KIT.md").read_text(encoding="utf-8")


class Draw(Base):
    def expected(self):
        pool_a = sorted(f"greenhouse:{b}:{j['id']}" for (s, b), jobs in self.c2.items() for j in jobs)
        listed = {f"{s}:{b}:{j['id']}" for (s, b), jobs in self.c1.items() for j in jobs}
        pool_b = sorted(k for k in listed if k not in self.memory["postings"])
        pool_c = sorted(k for k in self.pool_c if k in listed)
        rng = random.Random(SEED)
        a = rng.sample(pool_a, min(SIZES["A"], len(pool_a)))
        b = pool_b if len(pool_b) <= SIZES["B"] else rng.sample(pool_b, SIZES["B"])
        c = rng.sample(pool_c, min(SIZES["C"], len(pool_c)))
        kit = a + b + c
        rng.shuffle(kit)
        return kit, set(a), set(b), set(c)

    def test_the_draw_follows_rules_md_exactly(self):
        self.build()
        kit, a, b, c = self.expected()
        mapping = self.sealed()["kit"]
        self.assertEqual([mapping[f"K{n:02d}"]["key"] for n in range(1, len(kit) + 1)], kit)
        for entry in mapping.values():
            group = {"A": a, "B": b, "C": c}[entry["group"]]
            self.assertIn(entry["key"], group)

    def test_group_sizes(self):
        self.build()
        groups = [e["group"] for e in self.sealed()["kit"].values()]
        self.assertEqual((groups.count("A"), groups.count("B"), groups.count("C")), (10, 6, 4))
        self.assertEqual(self.sealed()["shortfall"], {})

    def test_known_postings_never_enter_b_and_unlisted_pool_keys_never_enter_c(self):
        self.build()
        for e in self.sealed()["kit"].values():
            if e["group"] == "B":
                self.assertNotIn(e["key"], self.memory["postings"])
            if e["group"] == "C":
                self.assertIn(int(e["key"].rsplit(":", 1)[1]), range(100, 110))

    def test_b_takes_all_when_six_or_fewer(self):
        self.c1[("greenhouse", "faire")] = [self.gh(i, "x") for i in range(900, 903)]
        self.c1[("ashby", "poshmark")] = []
        self.write_all()
        self.build()
        b = sorted(e["key"] for e in self.sealed()["kit"].values() if e["group"] == "B")
        self.assertEqual(b, [f"greenhouse:faire:{i}" for i in range(900, 903)])

    def test_a_failed_board_contributes_nothing(self):
        self.write_all(statuses={"stitchfix": 503})
        self.build()
        a = [e["key"] for e in self.sealed()["kit"].values() if e["group"] == "A"]
        self.assertEqual(len(a), 10)
        self.assertTrue(all(":renttherunway:" in k for k in a))

    def test_a_short_group_is_recorded_and_never_topped_up(self):
        self.c1[("greenhouse", "instacart")] = [self.gh(i, "x") for i in (100, 101, 120)]   # 2 pool keys listed
        self.write_all()
        self.build()
        groups = [e["group"] for e in self.sealed()["kit"].values()]
        self.assertEqual((groups.count("A"), groups.count("B"), groups.count("C")), (10, 6, 2))
        self.assertEqual(self.sealed()["shortfall"], {"C": 2})
        seal = json.loads((self.root / KIT / "SEAL.json").read_text(encoding="utf-8"))
        self.assertEqual((seal["postings"], seal["shortfall_total"]), (18, 2))

    def test_the_build_is_deterministic(self):
        self.build()
        first = (self.kit_text(), (self.root / SEALED).read_bytes())
        shutil.rmtree(self.root / KIT)
        (self.root / SEALED).unlink()
        self.build()
        self.assertEqual(first, (self.kit_text(), (self.root / SEALED).read_bytes()))


class Blindness(Base):
    def test_the_kit_shows_title_company_location_and_text(self):
        self.build()
        text = self.kit_text()
        for word in ("K01", "**Title:**", "**Company:**", "**Location:**", "Python", "Rent the Runway"):
            self.assertIn(word, text)

    def test_the_kit_hides_ids_boards_groups_urls_and_agent_output(self):
        self.build()
        text = self.kit_text().lower()
        for e in self.sealed()["kit"].values():
            self.assertNotIn(e["key"].rsplit(":", 1)[1].lower(), text)
            self.assertNotIn(e["key"].lower(), text)
        for word in ("greenhouse", "ashby", "http", "group", "verdict", "filter", "keep", "skip", "defer",
                     "status", "updated_at", "pool", "memory"):
            with self.subTest(word=word):
                self.assertNotIn(word, text)

    def test_addresses_and_job_ids_inside_the_text_are_removed(self):
        self.c2[("greenhouse", "stitchfix")] = [self.gh(7000, "Analyst",
                                                         "Email jo.smith@example.com; see /jobs/7000 or gh_jid=7000")]
        self.c2[("greenhouse", "renttherunway")] = []
        self.write_all()
        self.build()
        text = self.kit_text()
        self.assertNotIn("jo.smith@example.com", text)
        self.assertIn("[email removed]", text)
        self.assertNotIn("7000", text)

    def test_the_mapping_is_sealed_outside_git_and_only_its_hash_is_in_the_kit_folder(self):
        self.build()
        seal = json.loads((self.root / KIT / "SEAL.json").read_text(encoding="utf-8"))
        mapping_bytes = (self.root / SEALED).read_bytes()
        self.assertEqual(seal["sealed_mapping_sha256"], sha(mapping_bytes))
        self.assertEqual(seal["sealed_mapping_path"], SEALED)
        for f in (self.root / KIT).iterdir():
            content = f.read_text(encoding="utf-8")
            for e in self.sealed()["kit"].values():
                self.assertNotIn(e["key"], content)
        if (ROOT / "heldout" / "evaluation-final.json").exists():
            # Changed 2026-12-18 (final audit D6, Nishant U's decision): after the one evaluation the sealed
            # mappings are committed, so instead of "git-ignored" each must still equal its SEAL.json sha256.
            for kit_dir, mapping in (("heldout/kit-20", "heldout/sealed/mapping-20.json"),
                                     ("heldout/kit", "heldout/sealed/mapping.json")):
                real = json.loads((ROOT / kit_dir / "SEAL.json").read_text(encoding="utf-8"))
                self.assertEqual(real["sealed_mapping_sha256"], sha((ROOT / mapping).read_bytes()), mapping)
        else:
            ignored = subprocess.run(["git", "check-ignore", "-q", str(ROOT / SEALED)],
                                     cwd=ROOT, capture_output=True)
            self.assertEqual(ignored.returncode, 0, "heldout/sealed/ must be git-ignored before the evaluation")

    def test_the_seal_does_not_reveal_group_sizes(self):
        self.build()
        seal = (self.root / KIT / "SEAL.json").read_text(encoding="utf-8").lower()
        for word in ("group", "pool", '"a"', '"b"', '"c"'):
            self.assertNotIn(word, seal)


class Refusals(Base):
    def test_a_second_build_is_refused(self):
        self.build()
        with self.assertRaises(self.k.KitRefused):
            self.build()

    def test_the_superseded_35_posting_kit_does_not_block_the_new_one(self):
        (self.root / "heldout/kit").mkdir(parents=True)
        (self.root / "heldout/sealed").mkdir(parents=True)
        (self.root / "heldout/sealed/mapping.json").write_text("{}", encoding="utf-8")
        self.build()
        self.assertEqual((self.root / "heldout/sealed/mapping.json").read_text(encoding="utf-8"), "{}")

    def test_memory_other_than_the_baseline_is_refused(self):
        self.memory["postings"]["greenhouse:faire:900"] = {"title": "Ops"}
        (self.root / "memory/memory.json").write_text(json.dumps(self.memory), encoding="utf-8")
        with self.assertRaises(self.k.KitRefused):
            self.build()

    def test_a_pool_file_other_than_the_frozen_one_is_refused(self):
        (self.root / "heldout/pool_c.json").write_text("[]\n", encoding="utf-8")
        with self.assertRaises(self.k.KitRefused):
            self.build()

    def test_a_body_that_does_not_match_its_recorded_hash_is_refused(self):
        body = next((self.root / "runs" / self.C2_RUN / "raw").glob("*.body"))
        body.write_bytes(body.read_bytes().replace(b"SF role", b"XX role"))
        with self.assertRaises(self.k.KitRefused):
            self.build()

    def test_captures_must_be_c1_then_c2(self):
        with self.assertRaises(self.k.KitRefused):
            self.k.build(self.root, self.C2_RUN, self.C1_RUN)


class AnswerSheet(Base):
    def sheet(self):
        return self.root / KIT / "answers.csv"

    def fill(self, rows):
        with self.sheet().open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["kit_id", "label", "note"])
            w.writerows(rows)

    def test_the_blank_sheet_has_three_columns_and_every_kit_id_once(self):
        self.build()
        with self.sheet().open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ["kit_id", "label", "note"])
        self.assertEqual([r[0] for r in rows[1:]], [f"K{n:02d}" for n in range(1, 21)])
        self.assertTrue(all(r[1:] == ["", ""] for r in rows[1:]))

    def test_check_accepts_a_complete_sheet_and_counts_labels_only(self):
        self.build()
        labels = ["fit", "fit-sponsorship-not-stated", "not-fit", "unknown"]
        self.fill([[f"K{n:02d}", labels[n % 4], "short note, with a comma"] for n in range(1, 21)])
        report = self.k.check(self.root)
        self.assertTrue(report["complete"])
        self.assertEqual(sum(report["counts"].values()), 20)

    def test_check_reports_blanks_and_refuses_bad_labels_or_ids(self):
        self.build()
        self.assertEqual(self.k.check(self.root)["blank"], 20)
        for bad in ([["K01", "maybe", ""]], [["K01", "fit", ""], ["K01", "fit", ""]], [["K99", "fit", ""]]):
            with self.subTest(bad=bad):
                self.fill(bad)
                with self.assertRaises(self.k.KitRefused):
                    self.k.check(self.root)

    def test_check_never_opens_the_sealed_mapping(self):
        self.build()
        shutil.rmtree(self.root / "heldout/sealed")
        self.assertEqual(self.k.check(self.root)["blank"], 20)

    def test_the_kit_code_imports_no_filter_or_evaluation(self):
        source = (ROOT / "heldout" / "kit.py").read_text(encoding="utf-8")
        for name in ("agent3", "agent5", "filter", "evaluate", "claude"):
            with self.subTest(name=name):
                self.assertNotIn(f"import {name}", source)
                self.assertNotIn(f"from {name}", source)


if __name__ == "__main__":
    unittest.main()
