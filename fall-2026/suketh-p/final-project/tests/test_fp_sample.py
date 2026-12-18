"""The seeded sample and the development / held-out split (DESIGN.md 5.2; plan Task 6), written
before fineprint/sample.py existed.

Every record, posting and capture here is CONSTRUCTED. A record carries only what the sample
reads: the filter's fate and reasons. The command-line tests make their capture with the capture
command and a fake transport (tests/fakes.py), so nothing is sent. Every expected pick is
recomputed here with hashlib, the way anyone could check it."""

import contextlib
import hashlib
import io
import json
import shutil
import unittest
from collections import Counter

from fineprint.__main__ import main
from fineprint.boards import Board
from fineprint.collect import collect
from fineprint.policy import NetworkApproval
from fineprint.sample import document, draw, summary_md
from tests.fakes import (ANTHROPIC_URL, LINEAR_URL, FakeClock, FakeTransport, Project, Reply, ashby, ashby_job,
                         gh_job, greenhouse)
from tests.helpers import ROOT

SEED = "fineprint-test-seed"
UUID = "6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def record(board, key, fate, *reasons):
    return {"board": board, "key": key, "fate": fate, "reasons": list(reasons)}


def records(*rows):
    return {(r["board"], r["key"]): r for r in rows}


def keeps(count, board="greenhouse/acme", start=1000):
    return [record(board, str(start + n), "kept") for n in range(count)]


def reviews(count, board="greenhouse/acme", start=3000):
    """Postings the filter sent to review: no reject reason, so they pass the role and level rules."""
    return [record(board, str(start + n), "review") for n in range(count)]


def rejects(count, reasons=("score",), board="greenhouse/acme", start=5000):
    return [record(board, str(start + n), "rejected", *reasons) for n in range(count)]


def pairs(rows):
    return [(r["board"], r["key"]) for r in rows]


def smallest(candidates, count, salt=""):
    """The `count` (board, key) pairs with the smallest SHA-256 of "<seed>:<salt><board>:<key>"."""
    return sorted(candidates, key=lambda p: sha(f"{SEED}:{salt}{p[0]}:{p[1]}"))[:count]


def drawn(result, stratum=None, split=None):
    return [(i["board"], i["key"]) for i in result["items"]
            if stratum in (None, i["stratum"]) and split in (None, i["split"])]


class DrawTest(unittest.TestCase):
    def test_seeded_pick_is_smallest_sha256(self):
        keep_pool = keeps(45) + keeps(15, board="ashby/acme")
        reject_pool = rejects(40) + rejects(10, reasons=("experience",), start=7000)
        result = draw(records(*keep_pool, *reject_pool), set(), SEED)
        self.assertEqual(sorted(drawn(result, "keep")), sorted(smallest(pairs(keep_pool), 30)))
        self.assertEqual(sorted(drawn(result, "reject")), sorted(smallest(pairs(reject_pool), 30)))
        self.assertEqual(drawn(result, "fill"), [])
        self.assertEqual(result["counts"]["pools"], {"keep": 60, "fill": 50, "reject": 50})

        other = draw(records(*keep_pool, *reject_pool), set(), "another seed")
        self.assertNotEqual(sorted(drawn(other, "keep")), sorted(drawn(result, "keep")))

    def test_seen_postings_never_drawn(self):
        keep_pool, reject_pool = keeps(40), rejects(40)
        seen = set(smallest(pairs(keep_pool), 5)) | set(smallest(pairs(reject_pool), 5)) | {("greenhouse/other", "1")}
        result = draw(records(*keep_pool, *reject_pool), seen, SEED)
        self.assertEqual(set(drawn(result)) & seen, set())
        unseen = [p for p in pairs(keep_pool) if p not in seen]
        self.assertEqual(sorted(drawn(result, "keep")), sorted(smallest(unseen, 30)))
        self.assertEqual(result["counts"]["seen"], 10)
        self.assertEqual(result["counts"]["pools"], {"keep": 35, "fill": 35, "reject": 35})

    def test_reject_pool_excludes_role_and_level_rejects(self):
        drawable = (rejects(20) + rejects(10, reasons=("experience",), start=6000)
                    + rejects(10, reasons=("score", "location"), start=6500))
        not_drawable = (rejects(20, reasons=("role",), start=8000) + rejects(20, reasons=("level",), start=8500)
                        + rejects(10, reasons=("role", "score"), start=9000)
                        + rejects(10, reasons=("experience", "level"), start=9500))
        result = draw(records(*keeps(20), *drawable, *not_drawable), set(), SEED)
        self.assertEqual(set(drawn(result)) & set(pairs(not_drawable)), set())
        self.assertEqual(result["counts"]["pools"], {"keep": 20, "fill": 40, "reject": 40})
        self.assertEqual(sorted(drawn(result, "fill") + drawn(result, "reject")), sorted(pairs(drawable)))

    def test_shortfall_filled_by_role_level(self):
        reject_pool = rejects(70)
        result = draw(records(*keeps(8), *reject_pool), set(), SEED, fallback="role-level")
        ordered = smallest(pairs(reject_pool), 52)
        self.assertEqual(len(drawn(result, "keep")), 8)
        self.assertEqual(sorted(drawn(result, "fill")), sorted(ordered[:22]))     # filled first ...
        self.assertEqual(sorted(drawn(result, "reject")), sorted(ordered[22:]))   # ... then the 30 rejects
        self.assertEqual(result["counts"]["drawn"], {"keep": 8, "fill": 22, "reject": 30})
        self.assertEqual(result["counts"]["shortfall"], {"keep": 22, "filled": 22, "unfilled": 0, "reject": 0})

        short = draw(records(*keeps(8), *rejects(40)), set(), SEED, fallback="role-level")
        self.assertEqual(short["counts"]["drawn"], {"keep": 8, "fill": 22, "reject": 18})
        self.assertEqual(short["counts"]["shortfall"], {"keep": 22, "filled": 22, "unfilled": 0, "reject": 12})

    def test_shortfall_reported_with_fallback_none(self):
        reject_pool = rejects(70)
        result = draw(records(*keeps(8), *reject_pool), set(), SEED, fallback="none")
        self.assertEqual(result["counts"]["drawn"], {"keep": 8, "fill": 0, "reject": 30})
        self.assertEqual(result["counts"]["shortfall"], {"keep": 22, "filled": 0, "unfilled": 22, "reject": 0})
        self.assertEqual(sorted(drawn(result, "reject")), sorted(smallest(pairs(reject_pool), 30)))
        self.assertEqual(len(result["items"]), 38)
        with self.assertRaises(ValueError):
            draw(records(*keeps(8)), set(), SEED, fallback="anything else")

    def test_split_is_half_and_half_per_stratum(self):
        result = draw(records(*keeps(40), *rejects(40)), set(), SEED)
        for stratum in ("keep", "reject"):
            with self.subTest(stratum=stratum):
                self.assertEqual(sorted(drawn(result, stratum, "held-out")),
                                 sorted(smallest(drawn(result, stratum), 15, salt="split:")))
                self.assertEqual(len(drawn(result, stratum, "development")), 15)

        # Odd strata: the first gives its extra posting to held-out, the next to development.
        odd = draw(records(*keeps(7), *rejects(60)), set(), SEED)
        self.assertEqual({s: Counter(i["split"] for i in odd["items"] if i["stratum"] == s)
                          for s in ("keep", "fill", "reject")},
                         {"keep": {"held-out": 4, "development": 3}, "fill": {"held-out": 11, "development": 12},
                          "reject": {"held-out": 15, "development": 15}})
        self.assertEqual(odd["counts"]["split"]["keep"], {"held-out": 4, "development": 3})
        self.assertEqual(sorted(drawn(odd, "keep", "held-out")), sorted(smallest(drawn(odd, "keep"), 4, salt="split:")))
        self.assertEqual(Counter(i["split"] for i in odd["items"]), {"held-out": 30, "development": 30})

    def test_label_ids_hide_stratum_and_split(self):
        result = draw(records(*keeps(40), *rejects(40)), set(), SEED)
        items = result["items"]
        self.assertEqual([i["label_id"] for i in items], [f"L{n:02d}" for n in range(1, 61)])
        in_id_order = drawn(result)
        self.assertEqual(in_id_order, smallest(in_id_order, 60, salt="label:"))
        for field in ("stratum", "split"):
            with self.subTest(field=field):
                values = [i[field] for i in items]
                self.assertNotEqual(values, sorted(values))
                self.assertNotEqual(values, sorted(values, reverse=True))

    def test_review_postings_are_fallback_not_keeps(self):
        # The student's approval of C1 (2026-12-13): fill the gap only when fewer than 30 unseen postings
        # pass the full filter, from postings that pass the title and level rules. A posting the filter
        # sent to review did not pass the full filter, so it can be a fallback posting but never a keep.
        kept, review, reject_pool = keeps(25), reviews(3), rejects(40)
        result = draw(records(*kept, *review, *reject_pool), set(), SEED)
        self.assertEqual(sorted(drawn(result, "keep")), sorted(pairs(kept)))
        fallback = smallest(pairs(review) + pairs(reject_pool), 5)
        self.assertEqual(sorted(drawn(result, "fill")), sorted(fallback))
        left = [pair for pair in pairs(reject_pool) if pair not in fallback]
        self.assertEqual(sorted(drawn(result, "reject")), sorted(smallest(left, 30)))
        self.assertEqual(result["counts"]["pools"], {"keep": 25, "fill": 43, "reject": 40})
        self.assertEqual(result["counts"]["fill_from_review"], len(set(fallback) & set(pairs(review))))

    def test_twins_give_at_most_one_posting(self):
        # Added after the review of 293bfeaa (Important 2): postings with the same text on one board are
        # one group, so twins can never be split between development and held-out.
        twins, others = keeps(3, start=4000), keeps(10)
        groups = {pair: "greenhouse/acme:same-text" for pair in pairs(twins)}
        result = draw(records(*twins, *others, *rejects(60)), set(), SEED, groups=groups)
        self.assertEqual(set(drawn(result)) & set(pairs(twins)), set(smallest(pairs(twins), 1)))
        self.assertEqual(result["counts"]["pools"]["keep"], 11)
        self.assertEqual(result["counts"]["twins"], {"groups": 1, "postings": 3})

    def test_twin_of_a_seen_posting_is_left_out(self):
        twins = keeps(2, start=4000)
        groups = {pair: "greenhouse/acme:same-text" for pair in pairs(twins)}
        result = draw(records(*twins, *keeps(10), *rejects(40)), {pairs(twins)[0]}, SEED, groups=groups)
        self.assertEqual(set(drawn(result)) & set(pairs(twins)), set())
        self.assertEqual(result["counts"]["seen"], 2)
        self.assertEqual(result["counts"]["seen_by_twin"], 1)

    def test_twins_across_fates_drawn_once(self):
        both = [record("greenhouse/acme", "4100", "review"), record("greenhouse/acme", "4101", "rejected", "score")]
        groups = {pair: "g" for pair in pairs(both)}
        result = draw(records(*both, *rejects(20)), set(), SEED, groups=groups)   # every fallback group is drawn
        self.assertEqual(len(set(drawn(result)) & set(pairs(both))), 1)

    def test_draw_ignores_input_order(self):
        # Added after the review of 293bfeaa (test gaps).
        rows = keeps(20) + reviews(4) + rejects(50) + rejects(5, reasons=("level",), start=9000)
        seen = set(smallest(pairs(rows), 7))
        groups = {pair: "g" for pair in pairs(rows)[30:33]}
        first = draw(records(*rows), seen, SEED, groups=groups)
        second = draw(records(*reversed(rows)), set(reversed(sorted(seen))), SEED, groups=dict(reversed(groups.items())))
        self.assertEqual(first, second)

    def test_summary_reports_full_filter_and_fallback(self):
        # The student's approval of C1: "Report how many passed the full filter and how many came through
        # the fallback."
        result = draw(records(*keeps(25), *reviews(3), *rejects(40)), set(), SEED)
        inputs = {"capture": {"folder": "runs/R1"}, "variant": {"path": "variants/v.json"}, "seen": {"path": "eval/s.json"}}
        doc = document(inputs=inputs, seed=SEED, fallback="role-level", keeps=30, rejects=30, drawn=result,
                       seen_folders=[{"label": "js5", "commit": "41098bdf", "documents": 3}])
        text = summary_md(doc, "0" * 64)
        self.assertIn("- Passed the full filter (kept), unseen: 25; drawn as keeps: 25.", text)
        review_fills = result["counts"]["fill_from_review"]
        self.assertIn(f"- Came through the fallback: 5, of which {review_fills} the filter had sent to review.", text)
        self.assertIn("- Seen list made from: js5 41098bdf.", text)

    def test_same_key_on_two_boards_is_two_postings(self):
        twins = [record("greenhouse/acme", "777", "kept"), record("greenhouse/globex", "777", "kept")]
        result = draw(records(*twins), set(), SEED, keeps=2, rejects=0)
        self.assertEqual(sorted(drawn(result)), [("greenhouse/acme", "777"), ("greenhouse/globex", "777")])
        self.assertEqual(len({i["label_id"] for i in result["items"]}), 2)

        result = draw(records(*twins), {("greenhouse/acme", "777")}, SEED, keeps=2, rejects=0)
        self.assertEqual(drawn(result), [("greenhouse/globex", "777")])


class CommandLineTest(unittest.TestCase):
    """python3 -B -m fineprint sample, on a capture made with a fake transport and a seen list made by
    python3 -B -m fineprint exposure."""

    def setUp(self):
        self.project = Project()
        self.addCleanup(self.project.cleanup)
        self.root = self.project.root
        (self.root / "variants").mkdir()
        shutil.copy(ROOT / "variants" / "v0.2-experience-minimum.json", self.root / "variants")
        # Each posting's text is its own, so none of them are twins (the review of 293bfeaa, Important 2).
        jobs = ([gh_job(100 + n, "Machine Learning Engineer", "San Francisco, CA", f"<p>Python. Posting {100 + n}.</p>")
                 for n in range(6)]
                + [gh_job(200 + n, "Software Engineer", "New York, NY", f"<p>Python. Posting {200 + n}.</p>")
                   for n in range(8)]
                + [gh_job(300 + n, "Senior Machine Learning Engineer", "Boston, MA", f"<p>Python. Posting {300 + n}.</p>")
                   for n in range(3)])
        script = {ANTHROPIC_URL: Reply(body=greenhouse(*jobs)),
                  LINEAR_URL: Reply(body=ashby(ashby_job(UUID, "Data Engineer", "Remote, US")))}
        clock = FakeClock()
        result = collect("R1", [Board("greenhouse", "anthropic"), Board("ashby", "linear")], self.root,
                         NetworkApproval.parse("R1:2"), get=FakeTransport(clock, script), clock=clock,
                         sleep=clock.advance, wall=lambda: "2026-12-13T15:00:00Z")
        self.assertEqual(result["exit"], "finished")
        earlier = self.project.base / "extracted-js5"
        earlier.mkdir()
        (earlier / "notes.md").write_text("Posting 101 was on the shortlist.\n", encoding="utf-8")
        code, printed = self.run_main("exposure", "--capture", "runs/R1", "--folder", f"js5={earlier}",
                                      "--commit", "js5=41098bdf")
        self.assertEqual(code, 0, printed)

    def run_main(self, *argv):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = main(list(argv), root=self.root)
        return code, printed.getvalue()

    def file_sha(self, rel):
        return hashlib.sha256((self.root / rel).read_bytes()).hexdigest()

    def test_same_inputs_same_bytes(self):
        argv = ("sample", "--capture", "runs/R1", "--seen", "eval/seen-keys.json", "--seed", SEED,
                "--fallback", "role-level")
        for out in ("eval/first", "eval/second"):
            code, printed = self.run_main(*argv, "--out-dir", out)
            self.assertEqual(code, 0, printed)
            self.assertIn(f"{out}/sample.json", printed)
        first = (self.root / "eval/first/sample.json").read_bytes()
        self.assertEqual(first, (self.root / "eval/second/sample.json").read_bytes())
        self.assertEqual((self.root / "eval/first/SAMPLE.md").read_bytes(),
                         (self.root / "eval/second/SAMPLE.md").read_bytes())

        data = json.loads(first)
        self.assertEqual((data["seed"], data["fallback"]), (SEED, "role-level"))
        inputs = data["inputs"]
        raw = ["runs/R1/raw/greenhouse-anthropic.body.gz", "runs/R1/raw/ashby-linear.body.gz"]
        self.assertEqual(inputs["capture"]["raw"], [{"path": p, "sha256": self.file_sha(p)} for p in raw])
        self.assertEqual(inputs["capture"]["trace"], {"path": "runs/R1/trace.json",
                                                      "sha256": self.file_sha("runs/R1/trace.json")})
        for name, rel in (("variant", "variants/v0.2-experience-minimum.json"), ("seen", "eval/seen-keys.json")):
            self.assertEqual(inputs[name], {"path": rel, "sha256": self.file_sha(rel)})
        self.assertNotIn(("greenhouse/anthropic", "101"), drawn(data))         # named in an earlier document
        self.assertEqual(data["counts"]["pools"], {"keep": 6, "fill": 8, "reject": 8})   # the Senior titles are left out
        self.assertNotIn(str(self.project.base), first.decode("utf-8"))

        summary = (self.root / "eval/first/SAMPLE.md").read_text(encoding="utf-8")
        self.assertIn(hashlib.sha256(first).hexdigest(), summary)
        for hidden in ("L01", "jobs.ashbyhq.com", "greenhouse/anthropic"):    # counts only, no postings
            self.assertNotIn(hidden, summary)

        code, printed = self.run_main(*argv, "--out-dir", "eval/first")      # a sample is never replaced
        self.assertEqual(code, 1)
        self.assertIn("eval/first/sample.json already exists", printed)

    def test_twins_in_the_capture_give_one_posting(self):
        # Added after the review of 293bfeaa (Important 2): the same text twice on one board.
        jobs = [gh_job(500, "Machine Learning Engineer", "San Francisco, CA", "<p>Same words, same job.</p>"),
                gh_job(501, "Machine Learning Engineer", "Seattle, WA", "<p>Same  words,\nsame job.</p>"),
                gh_job(502, "Machine Learning Engineer", "Austin, TX", "<p>Other words.</p>")]
        clock = FakeClock()
        result = collect("R2", [Board("greenhouse", "anthropic")], self.root, NetworkApproval.parse("R2:1"),
                         get=FakeTransport(clock, {ANTHROPIC_URL: Reply(body=greenhouse(*jobs))}), clock=clock,
                         sleep=clock.advance, wall=lambda: "2026-12-13T15:00:00Z")
        self.assertEqual(result["exit"], "finished")
        earlier = self.project.base / "extracted-js4"
        earlier.mkdir()
        (earlier / "notes.md").write_text("Nothing named here.\n", encoding="utf-8")
        code, printed = self.run_main("exposure", "--capture", "runs/R2", "--folder", f"js4={earlier}",
                                      "--commit", "js4=75a49e4a", "--out", "eval/seen-R2.json")
        self.assertEqual(code, 0, printed)
        code, printed = self.run_main("sample", "--capture", "runs/R2", "--seen", "eval/seen-R2.json", "--seed", SEED,
                                      "--fallback", "role-level", "--out-dir", "eval/R2")
        self.assertEqual(code, 0, printed)
        data = json.loads((self.root / "eval/R2/sample.json").read_text(encoding="utf-8"))
        keys = {key for board, key in drawn(data)}
        self.assertEqual(len(keys & {"500", "501"}), 1)
        self.assertIn("502", keys)
        self.assertEqual(data["counts"]["twins"], {"groups": 1, "postings": 2})

    def test_seen_list_from_another_trace_is_refused(self):
        # Added after the review of 293bfeaa (Minor 5): the same path is not enough.
        other = json.loads((self.root / "eval/seen-keys.json").read_text(encoding="utf-8"))
        other["capture_trace_sha256"] = "0" * 64
        (self.root / "eval/other-seen.json").write_text(json.dumps(other), encoding="utf-8")
        code, printed = self.run_main("sample", "--capture", "runs/R1", "--seen", "eval/other-seen.json",
                                      "--seed", SEED, "--fallback", "role-level")
        self.assertEqual(code, 1)
        self.assertIn("trace.json", printed)
        self.assertFalse((self.root / "eval" / "sample.json").exists())

    def test_seen_list_must_come_from_the_same_capture(self):
        other = json.loads((self.root / "eval/seen-keys.json").read_text(encoding="utf-8"))
        other["capture"] = "runs/OTHER"
        (self.root / "eval/other-seen.json").write_text(json.dumps(other), encoding="utf-8")
        code, printed = self.run_main("sample", "--capture", "runs/R1", "--seen", "eval/other-seen.json",
                                      "--seed", SEED, "--fallback", "none")
        self.assertEqual(code, 1)
        self.assertIn("runs/OTHER", printed)
        self.assertFalse((self.root / "eval" / "sample.json").exists())


if __name__ == "__main__":
    unittest.main()
