"""TC-36 .. TC-44: G0 and G1."""
import json
import subprocess
import sys
import unittest
from unittest import mock

from sponsorscout import gates, util
from sponsorscout.budget import StopRun
from tests.helpers import (EXPIRED, JACK, Env, FakeIO, company, gh_routes, known_gh, lca_row, lever_jobs)

ALDER = "ALDER ANALYTICS INC"
FILED = [lca_row("ALDER ANALYTICS, INC.")]


def env_with_board(test, jobs=({"title": "Data Analyst"},)):
    env = Env()
    test.addCleanup(env.__exit__)
    env.g0()
    env.fetch([company(ALDER)], FILED, known_gh(ALDER, "alder"), gh_routes("alder", "Alder Analytics", list(jobs)))
    return env


class G0(unittest.TestCase):
    def test_TC36_expired_opt_stops_before_any_call(self):
        env = Env(persona=EXPIRED)
        self.addCleanup(env.__exit__)
        with self.assertRaises(StopRun) as cm:
            env.g0()
        self.assertEqual(cm.exception.reason, "g0-stopped")
        self.assertEqual(env.fetch([company(ALDER)], FILED, known_gh(ALDER, "alder")), "g0-stopped")
        self.assertEqual(env.transport.calls, [])
        self.assertEqual(env.llm.calls, [])

    def test_TC37_bad_persona_files(self):
        base = json.loads(JACK.read_text(encoding="utf-8"))
        variants = {"needs_sponsorship missing": {k: v for k, v in base.items() if k != "needs_sponsorship"},
                    'needs_sponsorship "yes"': {**base, "needs_sponsorship": "yes"},
                    "excluded list missing": {k: v for k, v in base.items() if k != "exclude_posting_location_patterns"}}
        for label, p in variants.items():
            with self.subTest(label):
                env = Env()
                self.addCleanup(env.__exit__)
                env.persona.write_text(json.dumps(p), encoding="utf-8")
                with self.assertRaises(StopRun) as cm:
                    env.g0()
                self.assertEqual(cm.exception.reason, "g0-stopped")
                self.assertFalse(env.run.exists("persona.json"))

    def test_g0_refused_without_a_tty(self):
        env = Env()
        self.addCleanup(env.__exit__)
        with self.assertRaises(StopRun):
            env.g0(tty=False)
        self.assertFalse(env.run.exists("g0.json"))


class G1(unittest.TestCase):
    def test_TC38_wrong_sha_typed_is_invalid(self):
        env = env_with_board(self)
        env.decide(wrong_sha=True)
        props = env.run.read_json("proposals.json")["proposals"]
        d = gates.valid_decisions(env.run, props)[gates.board_key(props[0])]
        self.assertFalse(d["valid"])
        self.assertIn("typed", d["why"])
        env.verdict()
        self.assertEqual(env.card(ALDER)["board_status"], "board pending")
        self.assertEqual((env.verdicts()[ALDER]["verdict"], env.verdicts()[ALDER]["rule"]), ("NETWORK", 7))

    def test_TC39_piped_stdin_is_refused_and_nothing_recorded(self):
        env = env_with_board(self)
        self.assertEqual(env.decide(tty=False), "permission-denied")
        self.assertFalse(gates.decisions_path(env.out).exists())
        self.assertEqual(env.last_io.prompts, [])

    def test_TC39_the_real_terminal_check_sees_a_pipe(self):
        code = "from sponsorscout.gates import TerminalIO as T; t=T(); print(t.stdin_tty(), t.stdout_tty())"
        r = subprocess.run([sys.executable, "-c", code], input="a\n", capture_output=True, text=True,
                           cwd=util.ROOT, timeout=60)
        self.assertEqual(r.stdout.split(), ["False", "False"])

    def test_TC40_edited_evidence_voids_the_approval(self):
        env = env_with_board(self)
        env.decide()
        props = env.run.read_json("proposals.json")["proposals"]
        k = gates.board_key(props[0])
        self.assertTrue(gates.valid_decisions(env.run, props)[k]["valid"])
        p = env.run.path("raw/greenhouse/alder/jobs.body")
        p.write_bytes(p.read_bytes().replace(b"Data Analyst", b"Data Analyzt"))
        d = gates.valid_decisions(env.run, props)[k]
        self.assertFalse(d["valid"])
        self.assertIn("evidence changed", d["why"])
        self.assertEqual(env.verdict(), "evidence-mismatch")
        env.decide(default="q")                                # the board is back at G1
        self.assertTrue(any(l.startswith("Proposed board:") for l in env.last_io.printed))

    def test_approvals_command_shows_the_voided_approval(self):
        """Premortem, controlled failure: `approvals --run` names the board whose evidence changed, read-only."""
        import io
        from contextlib import redirect_stdout
        from sponsorscout import __main__ as cli
        env = env_with_board(self)
        env.decide()
        with mock.patch.object(cli, "OUT", env.out), redirect_stdout(io.StringIO()) as s:
            self.assertEqual(cli.main(["approvals", "--run", "t1"]), 0)
        self.assertIn("1 valid, 0 invalid, 0 pending", s.getvalue())
        p = env.run.path("raw/greenhouse/alder/jobs.body")
        p.write_bytes(p.read_bytes().replace(b"Data Analyst", b"Data Analyzt"))
        before = sorted(f for f in env.out.rglob("*") if f.is_file())
        with mock.patch.object(cli, "OUT", env.out), redirect_stdout(io.StringIO()) as s:
            cli.main(["approvals", "--run", "t1"])
        out = s.getvalue()
        self.assertIn("INVALID approve", out)
        self.assertIn("the evidence changed after the decision: SHA-256 now", out)
        self.assertIn("0 valid, 1 invalid, 0 pending", out)
        self.assertEqual(sorted(f for f in env.out.rglob("*") if f.is_file()), before)   # wrote nothing

    def test_missing_evidence_file_voids_the_approval(self):
        env = env_with_board(self)
        env.decide()
        env.run.path("raw/greenhouse/alder/jobs.body").unlink()
        props = env.run.read_json("proposals.json")["proposals"]
        d = gates.valid_decisions(env.run, props)[gates.board_key(props[0])]
        self.assertFalse(d["valid"])
        self.assertIn("missing", d["why"])

    def test_TC40_edited_persona_stops_stage_3(self):
        env = env_with_board(self)
        env.decide()
        env.persona.write_text(env.persona.read_text(encoding="utf-8").replace("Jack", "Jock"), encoding="utf-8")
        self.assertEqual(env.verdict(), "evidence-mismatch")

    def test_TC41_two_empty_boards_have_different_evidence(self):
        env = Env()
        self.addCleanup(env.__exit__)
        env.g0()
        known = {"Elm One": [{"ats": "lever", "slug": "elm-one"}], "Elm Two": [{"ats": "lever", "slug": "elm-two"}]}
        routes = {f"https://api.lever.co/v0/postings/{s}?mode=json": (200, lever_jobs([])) for s in ("elm-one", "elm-two")}
        env.fetch([company("Elm One"), company("Elm Two")], known=known, routes=routes)
        props = [p for p in env.run.read_json("proposals.json")["proposals"] if p["slug"] in ("elm-one", "elm-two")]
        self.assertEqual(len(props), 2)
        bodies = {util.sha256_file(env.run.path(p["postings_file"])) for p in props}
        self.assertEqual(len(bodies), 1)                       # same bytes
        self.assertNotEqual(props[0]["evidence_sha256"], props[1]["evidence_sha256"])

    def test_TC42_film_decisions_are_never_loaded(self):
        env = Env()
        self.addCleanup(env.__exit__)
        env.g0()
        companies, known, routes = [], {}, {}
        for i in range(44):
            name, slug = f"Film Board {i:02d}", f"filmboard{i:02d}"
            companies.append(company(name))
            known.update(known_gh(name, slug))
            routes.update(gh_routes(slug, name, [{"title": "Data Analyst"}]))
        env.fetch(companies, known=known, routes=routes)
        film = {"decisions": [{"company": c["company_name"], "slug": f"filmboard{i:02d}", "decision": "approve",
                               "by": "Akshit Verma"} for i, c in enumerate(companies)]}
        util.write_json(env.out / "inputs" / "decisions.json", film, env.out)
        util.write_json(env.run.path("decisions.json"), film, env.out)
        calls_before, llm_before = len(env.transport.calls), len(env.llm.calls)
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network in stage 2")), \
                mock.patch("subprocess.run", side_effect=AssertionError("LLM in stage 2")):
            env.decide(default="q")
            shown_first = [l for l in env.last_io.printed if l.startswith("Proposed board:")]
            self.assertIn("G1: 44 board(s) to decide", env.last_io.printed[0])
            self.assertEqual(len(shown_first), 1)               # q on the first: every board is still undecided
            env.decide(default="d")
        shown = [l for l in env.last_io.printed if l.startswith("Proposed board:")]
        self.assertEqual(len(shown), 44)
        self.assertEqual((len(env.transport.calls), len(env.llm.calls)), (calls_before, llm_before))

    def test_TC43_mismatched_api_name_is_shown_and_never_auto_approved(self):
        env = Env()
        self.addCleanup(env.__exit__)
        env.g0()
        env.fetch([company("Sunrise Data")], known=known_gh("Sunrise Data", "sunrise"),
                  routes=gh_routes("sunrise", "Sunrise Kids Childcare", [{"title": "Data Analyst"}]))
        props = env.run.read_json("proposals.json")["proposals"]
        p = [x for x in props if x["slug"] == "sunrise"][0]
        self.assertEqual(gates.valid_decisions(env.run, props)[gates.board_key(p)]["decision"], "pending")
        env.decide({"sunrise": "r"}, default="r")
        printed = "\n".join(env.last_io.printed)
        self.assertIn("Sunrise Data", printed)
        self.assertIn("Company name in API response: Sunrise Kids Childcare", printed)
        self.assertEqual(gates.valid_decisions(env.run, props)[gates.board_key(p)]["decision"], "refuse")

    def test_TC44_lever_board_has_no_api_name(self):
        env = Env()
        self.addCleanup(env.__exit__)
        env.g0()
        env.fetch([company("Oak Data")], known={"Oak Data": [{"ats": "lever", "slug": "oakdata"}]},
                  routes={"https://api.lever.co/v0/postings/oakdata?mode=json": (200, lever_jobs([{"title": "Data Analyst"}]))})
        env.decide(default="q")
        self.assertIn("company name: not given by API", env.last_io.printed)


if __name__ == "__main__":
    unittest.main()
