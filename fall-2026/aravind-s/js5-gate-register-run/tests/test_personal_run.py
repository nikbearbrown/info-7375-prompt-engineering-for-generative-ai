"""PERSONAL.md, A private run and The digest, end to end with a stand-in network. Everything here is CONSTRUCTED."""

import json
import unittest

from job_agent import gate
from job_agent.errors import Refused
from job_agent.personal import limits, privacy

from .loop_helpers import FakeNet, url
from .personal_helpers import PrivateWorkspace, answer, application, ashby, greenhouse, lever

BOARDS = (("ashby", "example", "Example Co"), ("greenhouse", "examplegh", "Example GH"),
          ("lever", "examplelever", "Example Lever"))
A = "https://api.ashbyhq.com/posting-api/job-board/example"
G = url("greenhouse", "examplegh")
L = url("lever", "examplelever")


def uid(n):
    return f"00000000-0000-4000-8000-{n:012d}"


class PrivateRunTest(unittest.TestCase):
    def setUp(self):
        self.space = PrivateWorkspace(BOARDS)
        self.addCleanup(self.space.cleanup)

    def net(self, ashby_jobs, gh_jobs=None, lever_jobs=None):
        return FakeNet({A: [answer("ashby", "example", ashby_jobs)],
                        G: [answer("greenhouse", "examplegh", gh_jobs or [greenhouse("1")])],
                        L: [answer("lever", "examplelever", lever_jobs or [lever(uid(1))])]})

    def digest(self, run_dir):
        return (run_dir / "digest.md").read_text(encoding="utf-8")

    def test_the_first_run_is_a_silent_baseline_and_lists_what_fits_in_baseline_md(self):
        data = self.space.run(self.net([ashby(uid(1)), ashby(uid(2), title="Account Executive")]))
        self.assertEqual(data["counts"]["new"], 0)
        self.assertEqual(data["counts"]["boards_first_read"], 3)
        self.assertEqual(data["exit"], "finished")
        run_dir = self.space.run_dirs()[0]
        self.assertTrue(data["counts_line"].startswith("Private run "))
        self.assertIn("none counts as new", data["counts_line"])
        self.assertEqual(self.digest(run_dir).splitlines()[0], data["counts_line"])
        baseline = (run_dir / "baseline.md").read_text(encoding="utf-8")
        self.assertIn("Example Co: Software Engineer, New Grad", baseline)
        self.assertNotIn("Account Executive", baseline)
        self.assertEqual(self.space.state("ashby", "example")["seen_ids"], sorted([uid(1), uid(2)]))

    def test_new_postings_freshest_first_with_why_they_fit_or_the_catch_and_blocked_ones_quoted(self):
        self.space.run(self.net([ashby(uid(1))]))
        jobs = [ashby(uid(1)),
                ashby(uid(2), title="Software Engineer, Payments", published="2026-11-20T08:00:00.000+00:00"),
                ashby(uid(3), title="Backend Engineer", published="2026-11-20T12:30:00.000+00:00"),
                ashby(uid(4), title="Platform Engineer", text="We are not able to offer visa sponsorship."),
                ashby(uid(5), title="Senior Software Engineer"),
                ashby(uid(6), title="Account Executive")]
        data = self.space.run(self.net(jobs))
        c = data["counts"]
        self.assertEqual((c["new"], c["fits"], c["catches"], c["blocked"], c["outside"]), (5, 2, 1, 1, 1))
        fits = [i["title"] for i in data["new"]["fits"]]
        self.assertEqual(fits, ["Backend Engineer", "Software Engineer, Payments"])  # the run starts at 15:00 UTC
        self.assertEqual([i["hours"] for i in data["new"]["fits"]], [2.5, 7.0])
        text = self.digest(self.space.run_dirs()[1])
        self.assertEqual(text.splitlines()[0], data["counts_line"])
        self.assertIn('blocked, sponsorship: says sponsorship is not offered: "We are not able to offer visa '
                      'sponsorship."', text)
        self.assertIn("catch: the title says \"Senior\"", text)
        self.assertNotIn("Account Executive", text)
        hidden = (self.space.run_dirs()[1] / "hidden.md").read_text(encoding="utf-8")
        self.assertIn("Example Co: Account Executive", hidden)

    def test_a_quiet_day_still_prints_the_counts_line_first(self):
        self.space.run(self.net([ashby(uid(1))]))
        data = self.space.run(self.net([ashby(uid(1))]))
        self.assertEqual(data["counts"]["new"], 0)
        first = self.space.screen.index(data["counts_line"])  # the screen, too, starts with the counts line
        self.assertTrue(self.space.screen[first + 1].startswith("Exit: finished"))
        self.assertIn("0 new since the last private run", data["counts_line"])
        self.assertIn("3 read", data["counts_line"])
        self.assertIn("None today.", self.digest(self.space.run_dirs()[1]))

    def test_an_application_is_never_new_and_a_repost_says_when_you_applied(self):
        self.space.import_applications([
            application("Example Co", "Backend Engineer", link=f"https://jobs.ashbyhq.com/example/{uid(7)}"),
            application("Example Co", "Software Engineer, Payments", link="https://jobs.ashbyhq.com/example/old",
                        applied_on="2026-11-15"),
            application("Example GH", "Data Platform Engineer", link="https://example.com/x?gh_jid=55",
                        status="Applied?", applied_on=None),
        ])
        self.space.run(self.net([ashby(uid(1))]))
        jobs = [ashby(uid(1)), ashby(uid(7), title="Backend Engineer"),
                ashby(uid(8), title="Software Engineer - Payments")]
        data = self.space.run(self.net(jobs, gh_jobs=[greenhouse("1"), greenhouse("55", title="Data Platform Engineer")]))
        self.assertEqual(data["counts"]["applied"], 2)  # the ashby id and the greenhouse gh_jid
        self.assertEqual(data["counts"]["reposts"], 1)
        self.assertEqual(data["counts"]["new"], 1)
        text = self.digest(self.space.run_dirs()[1])
        self.assertIn("repost: you applied on 2026-11-15, at https://jobs.ashbyhq.com/example/old", text)
        self.assertIn('your tracker says "Applied?" (no date recorded); not shown as new', text)

    def test_an_unverified_board_keeps_its_state_and_is_escalated(self):
        self.space.run(self.net([ashby(uid(1))]))
        before = self.space.state("greenhouse", "examplegh")
        net = FakeNet({A: [answer("ashby", "example", [ashby(uid(1))])],
                       G: [answer("greenhouse", "examplegh", [], status=404)],
                       L: [answer("lever", "examplelever", [lever(uid(1))])]})
        data = self.space.run(net)
        self.assertEqual(data["exit"], "incomplete")
        self.assertEqual(data["exit_code"], 1)
        self.assertEqual(self.space.state("greenhouse", "examplegh"), before)
        self.assertIn("greenhouse-examplegh (Example GH): the board answered HTTP 404", self.digest(self.space.run_dirs()[1]))
        self.assertEqual(net.count(G), 1)  # a 404 is not retried (GATE.md, Error policy)

    def test_a_list_that_is_not_approved_stops_before_any_request(self):
        self.space.set_boards(BOARDS, approve=False)
        net = self.net([ashby(uid(1))])
        with self.assertRaises(Refused):
            self.space.run(net)
        self.assertEqual(net.calls, [])
        self.assertEqual(self.space.run_dirs(), [])

    def test_a_lowered_board_budget_leaves_boards_not_visited(self):
        budgets = limits.budgets().lowered(boards=2)
        data = self.space.run(self.net([ashby(uid(1))]), budgets=budgets)
        self.assertEqual(data["exit"], gate.BUDGET_EXHAUSTED)
        self.assertEqual(data["counts"]["boards_not_visited"], 1)
        self.assertIsNone(self.space.state("lever", "examplelever"))

    def test_raising_a_private_budget_is_refused(self):
        with self.assertRaises(Refused):
            limits.budgets().lowered(boards=limits.MAX_BOARDS + 1)

    def test_one_pause_between_boards_and_no_claude_call(self):
        self.space.run(self.net([ashby(uid(1))]))
        self.assertEqual(self.space.sleeps, [0.5, 0.5])
        trace = [json.loads(line) for line in
                 (self.space.run_dirs()[0] / "trace.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertNotIn("claude_call", {entry["kind"] for entry in trace})
        self.assertEqual(trace[0]["budgets"]["claude_calls"], 0)
        self.assertEqual(trace[0]["marker"], privacy.MARKER)

    def test_every_file_is_written_in_the_private_folder_and_carries_the_marker(self):
        self.space.run(self.net([ashby(uid(1))]))
        self.space.run(self.net([ashby(uid(1)), ashby(uid(2))]))
        for path in self.space.files():  # profile.json is the author's own file, not something a run writes
            self.assertTrue(str(path).startswith(str(self.space.root)))
            if path.suffix in (".md", ".json", ".jsonl") and not path.name.startswith(("attempt-", "profile")):
                with self.subTest(file=path.name):
                    self.assertIn(privacy.MARKER, path.read_text(encoding="utf-8"))

    def test_publication_times_on_each_system(self):
        self.space.run(self.net([ashby(uid(1))]))
        data = self.space.run(self.net(
            [ashby(uid(1))], gh_jobs=[greenhouse("1"), greenhouse("2", title="Software Engineer",
                                                                  published="2026-11-20T07:00:00-05:00")],
            lever_jobs=[lever(uid(1)), lever(uid(2), created=1795694400000)]))
        found = {i["board"]: i for i in data["new"]["fits"]}
        self.assertEqual(found["greenhouse-examplegh"]["hours"], 3.0)  # 12:00 UTC to the run's 15:00 UTC
        self.assertEqual(found["greenhouse-examplegh"]["published_field"], "first_published")
        self.assertEqual(found["lever-examplelever"]["published_field"], "createdAt")
        self.assertEqual(found["lever-examplelever"]["hours"], 0.0)  # a time after the run's start counts as 0


if __name__ == "__main__":
    unittest.main()
