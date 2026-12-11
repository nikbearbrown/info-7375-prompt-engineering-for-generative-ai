"""checks/select_eval_candidates.py picks real eval candidates by the student's criteria in
APPROVAL.md: 3 confirmed unavailable, 3 location mismatches, 2 explicit authorization mismatches,
2 keyword-only matches and 2 keep controls, before any filter verdict on them exists.

It shares no code with the filter: it imports only the standard library and reads the raw files
itself. These tests, written before its code, run it the way a TA would (python3 -I, a separate
process) over a small synthetic project folder. Every posting here is made up."""

import ast
import gzip
import hashlib
import html
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SELECTOR = Path(__file__).resolve().parent.parent / "checks" / "select_eval_candidates.py"
US = "San Francisco, CA"
GROUPS = ("unavailable", "location", "authorization", "keyword-only", "keep")


def greenhouse(key, title, location=US, text="Build reliable systems. We sponsor visas."):
    return {"id": key, "title": title, "location": {"name": location},
            "absolute_url": f"https://job-boards.greenhouse.io/alpha/jobs/{key}",
            "content": html.escape(f"<p>{text}</p>")}


TODAY = [
    greenhouse(1, "Machine Learning Engineer", "London, UK"),
    greenhouse(2, "ML Engineer", "Zürich, CH"),
    greenhouse(3, "Data Platform Engineer", "Paris, France"),
    greenhouse(4, "Inference Engineer", "Berlin, Germany"),
    greenhouse(5, "ML Engineer", text="We are not currently able to sponsor visas for this role."),
    greenhouse(6, "AI Engineer, Public Sector", "Washington, D.C.", text="U.S. citizenship is required for this role."),
    greenhouse(7, "Applied AI Engineer"),
    greenhouse(8, "Software Engineer", text="You will touch machine learning once. We sponsor visas."),
    greenhouse(9, "Software Engineer", text="Machine learning and model serving, daily."),
    greenhouse(10, "ML Engineer"),
    greenhouse(11, "Inference Engineer", text="You have 5+ years of experience. Salary: $150,000 — $200,000 USD."),
    greenhouse(12, "Data Engineer", "New York City, NY"),
    greenhouse(13, "Senior ML Engineer"),
    greenhouse(14, "ML Engineer", "Remote-Friendly (Travel-Required)"),
]
LINEAR = {"id": "u-1", "title": "Machine Learning Engineer", "location": "New York", "secondaryLocations": [],
          "jobUrl": "https://jobs.ashbyhq.com/beta/u-1", "descriptionHtml": "<p>Ship models. Pay: $120,000 – $150,000</p>",
          "isListed": True}
EARLIER = [greenhouse(101, "Software Engineer", "Austin, TX"), greenhouse(102, "Product Manager"),
           greenhouse(103, "Account Executive"), greenhouse(104, "Developer Advocate")]
CLOSED = (101, 102, 103, 104)


def write_body(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(data).encode("utf-8")))


class ProjectFolder:
    """A synthetic project folder in a temporary directory, and the selector run on it as a TA
    would run it. SelectorTest and AfterTheCodeTest share it."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def make_project(self, today=TODAY):
        write_body(self.root / "runs/today/raw/greenhouse-alpha.body.gz", {"jobs": today})
        write_body(self.root / "runs/today/raw/ashby-beta.body.gz", {"jobs": [LINEAR]})
        write_body(self.root / "runs/earlier/raw/greenhouse-alpha.body.gz", {"jobs": EARLIER})
        items = [{"board": "greenhouse/alpha", "key": str(key), "role": "remembered-missing", "status": 404,
                  "url": f"https://boards-api.greenhouse.io/v1/boards/alpha/jobs/{key}",
                  "requested_at": "2026-12-11T14:43:15Z", "raw": f"raw/greenhouse-alpha-{key}.body.gz",
                  "sha256": "0" * 64, "outcome": "not found"} for key in CLOSED]
        items.append({"board": "greenhouse/alpha", "key": "10", "role": "control", "status": 200,
                      "url": "https://boards-api.greenhouse.io/v1/boards/alpha/jobs/10",
                      "requested_at": "2026-12-11T14:43:16Z", "raw": "raw/greenhouse-alpha-10.body.gz",
                      "sha256": "1" * 64, "outcome": "open"})
        (self.root / "runs/lookups").mkdir(parents=True)
        (self.root / "runs/lookups/trace.json").write_text(json.dumps({"items": items}), encoding="utf-8")

    def select(self):
        done = subprocess.run([sys.executable, "-I", str(SELECTOR), "--capture", "runs/today",
                               "--lookups", "runs/lookups", "--earlier", "runs/earlier", "--seed", "20261210",
                               "--out", "eval"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        candidates = json.loads((self.root / "eval/candidates.json").read_text(encoding="utf-8"))
        return done.stdout, candidates

    def picked(self, candidates):
        groups = {group: set() for group in GROUPS}
        for candidate in candidates["candidates"]:
            groups[candidate["picked_for"]].add(candidate["key"])
        return groups


class SelectorTest(ProjectFolder, unittest.TestCase):
    def test_the_selector_imports_only_the_standard_library_and_never_jobwatch(self):
        modules = set()
        for node in ast.walk(ast.parse(SELECTOR.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(node.level, 0, "a relative import")
                modules.add(node.module.split(".")[0])
        self.assertNotIn("jobwatch", modules)
        self.assertEqual(modules - set(sys.stdlib_module_names), set())
        text = SELECTOR.read_text(encoding="utf-8")
        for needle in ("__import__", "importlib", "exec(", "eval(", "sys.path"):
            self.assertNotIn(needle, text)

    def test_each_group_gets_its_own_cases_up_to_the_student_s_count(self):
        self.make_project()
        _, candidates = self.select()
        groups = self.picked(candidates)
        self.assertEqual(len(groups["unavailable"]), 3)
        self.assertLessEqual({"101", "104"}, groups["unavailable"])          # engineer or developer titles first
        self.assertEqual(len(groups["location"]), 3)
        self.assertLessEqual(groups["location"], {"1", "2", "3", "4"})
        self.assertEqual(groups["authorization"], {"5", "6"})
        self.assertEqual(groups["keyword-only"], {"7", "8"})
        self.assertEqual(len(groups["keep"]), 2)
        self.assertIn(LINEAR["jobUrl"], groups["keep"])                       # one per board before a second
        self.assertEqual(len(groups["keep"] & {"10", "12"}), 1)
        everything = set().union(*groups.values())
        self.assertEqual(everything & {"9", "11", "13", "14"}, set())

    def test_a_group_with_fewer_cases_records_its_actual_count(self):
        self.make_project(today=[job for job in TODAY if job["id"] != 6])
        stdout, candidates = self.select()
        self.assertEqual(self.picked(candidates)["authorization"], {"5"})
        self.assertEqual(candidates["counts"]["authorization"], {"wanted": 2, "found": 1, "pool": 1})
        self.assertIn("authorization: 1 of 2", stdout)

    def test_the_same_inputs_give_the_same_candidates_and_ids(self):
        self.make_project()
        self.select()
        first = (self.root / "eval/candidates.json").read_bytes()
        self.select()
        self.assertEqual((self.root / "eval/candidates.json").read_bytes(), first)
        ids = [c["eval_id"] for c in json.loads(first)["candidates"]]
        self.assertEqual(ids, [f"E{n:02d}" for n in range(1, 13)])

    def test_each_candidate_carries_its_source_and_the_passages_to_read(self):
        self.make_project()
        _, candidates = self.select()
        by_key = {c["key"]: c for c in candidates["candidates"]}
        refusal = by_key["5"]
        raw = self.root / "runs/today/raw/greenhouse-alpha.body.gz"
        self.assertEqual(refusal["source"], {"path": "runs/today/raw/greenhouse-alpha.body.gz",
                                             "sha256": hashlib.sha256(gzip.decompress(raw.read_bytes())).hexdigest(),
                                             "index": 4})
        self.assertEqual(refusal["passages"]["authorization"],
                         ["We are not currently able to sponsor visas for this role."])
        self.assertTrue(refusal["listed_on_capture"])
        closed = by_key["101"]
        self.assertFalse(closed["listed_on_capture"])
        self.assertEqual((closed["lookup"]["status"], closed["lookup"]["requested_at"]), (404, "2026-12-11T14:43:15Z"))
        self.assertEqual((closed["title"], closed["source"]["path"]),
                         ("Software Engineer", "runs/earlier/raw/greenhouse-alpha.body.gz"))
        self.assertEqual(by_key[LINEAR["jobUrl"]]["passages"]["pay"], ["$120,000 – $150,000"])
        self.assertEqual(by_key["8"]["passages"]["topic"], ["You will touch machine learning once."])
        sheet = (self.root / "eval/CANDIDATES.md").read_text(encoding="utf-8")
        self.assertIn("- **Topic wording:** “You will touch machine learning once.”", sheet)

    def test_the_label_sheet_shows_the_groups_only_in_its_appendix(self):
        self.make_project()
        _, candidates = self.select()
        sheet = (self.root / "eval/CANDIDATES.md").read_text(encoding="utf-8")
        body, appendix = sheet.split("\n## Appendix", 1)
        for candidate in candidates["candidates"]:
            self.assertIn(f"## {candidate['eval_id']} · {candidate['title']}", body)
            self.assertIn(f"| {candidate['eval_id']} | {candidate['picked_for']} |", appendix)
        for group in ("keyword-only", "keep control", "location mismatch", "authorization mismatch"):
            self.assertNotIn(group, body)


class AfterTheCodeTest(ProjectFolder, unittest.TestCase):
    """Written after checks/select_eval_candidates.py was committed (94bc615a and 0d2c9e45), so
    these tests pass on it.

    Statement sweep 3 (evidence/test-runs/2026-12-11-statement-sweep-3.txt) found eleven statements
    that no test needed. Ten get a test here: the two lines that cut a sentence over 300 characters
    down to a window, the two early returns in group_of(), the sort that orders the eval IDs, the
    status line for a posting that has closed, the two lines of the counts table, and the first and
    last lines printed. Without the early returns, posting 13 (it has a level word) and posting 14
    (it names no place) join the keep group's pool; neither is picked, so only the pool count shows
    it. The eleventh, main's `return 0`, changes nothing a caller sees and is removed separately."""

    def test_the_run_reports_each_group_s_count_and_pool_and_where_it_wrote(self):
        self.make_project()
        stdout, candidates = self.select()
        self.assertEqual(stdout.splitlines(), [
            "eval candidates: 12 picked (seed 20261210)",
            "  unavailable: 3 of 3 (postings that fit the rule: 4)",
            "  location: 3 of 3 (postings that fit the rule: 4)",
            "  authorization: 2 of 2 (postings that fit the rule: 2)",
            "  keyword-only: 2 of 2 (postings that fit the rule: 2)",
            "  keep: 2 of 2 (postings that fit the rule: 3)",
            "  written: eval/candidates.json, eval/CANDIDATES.md",
        ])
        self.assertEqual(candidates["counts"]["keep"], {"wanted": 2, "found": 2, "pool": 3})

    def test_the_sheet_says_whether_each_candidate_is_listed_and_counts_each_group(self):
        self.make_project()
        _, candidates = self.select()
        sheet = (self.root / "eval/CANDIDATES.md").read_text(encoding="utf-8")
        eval_id = {c["key"]: c["eval_id"] for c in candidates["candidates"]}

        def section(key):
            start = sheet.index(f"## {eval_id[key]} · ")
            return sheet[start:sheet.index("\n## ", start)]

        self.assertIn("- **Status:** listed in `runs/today`\n", section("5"))
        self.assertIn("- **Status:** not listed in `runs/today`. Its own address returned HTTP 404 at "
                      "2026-12-11T14:43:15Z (`runs/lookups/raw/greenhouse-alpha-101.body.gz`). The fields below "
                      "are from `runs/earlier`\n", section("101"))
        appendix = sheet.split("\n## Appendix", 1)[1]
        self.assertIn("| Group | Wanted | Found | Postings that fit the rule |\n|---|---:|---:|---:|\n"
                      "| unavailable | 3 | 3 | 4 |\n| location | 3 | 3 | 4 |\n| authorization | 2 | 2 | 2 |\n"
                      "| keyword-only | 2 | 2 | 2 |\n| keep | 2 | 2 | 3 |\n", appendix)

    def test_eval_ids_follow_the_seeded_hash_so_the_groups_are_mixed(self):
        self.make_project()
        _, candidates = self.select()
        listed = [(c["board"], c["key"]) for c in candidates["candidates"]]

        def rank(where):
            return hashlib.sha256(f"20261210:eval:{where[0]}:{where[1]}".encode("utf-8")).hexdigest()

        self.assertEqual(listed, sorted(listed, key=rank))
        groups = [c["picked_for"] for c in candidates["candidates"]]
        self.assertNotEqual(groups, sorted(groups, key=GROUPS.index))

    def test_a_sentence_over_300_characters_is_cut_to_a_window_around_its_match(self):
        filler = " ".join(["word"] * 50)                     # 249 characters with no full stop
        sentence = f"{filler} and we are not currently able to sponsor visas for this role, {filler}."
        today = [dict(job, content=html.escape(f"<p>{sentence}</p>")) if job["id"] == 5 else job for job in TODAY]
        self.make_project(today=today)
        _, candidates = self.select()
        [passage] = {c["key"]: c for c in candidates["candidates"]}["5"]["passages"]["authorization"]
        self.assertTrue(passage.startswith("…") and passage.endswith("…"), passage)
        self.assertLessEqual(len(passage), 302)
        self.assertIn("not currently able to sponsor visas", passage)
        self.assertIn(passage.strip("…"), sentence)


if __name__ == "__main__":
    unittest.main()
