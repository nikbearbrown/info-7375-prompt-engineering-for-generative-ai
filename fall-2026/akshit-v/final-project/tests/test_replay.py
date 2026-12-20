"""TC-57, TC-58: replay rebuilds every verdict from saved evidence with no network, no LLM and no gate."""
import json
import unittest
from unittest import mock

from sponsorscout import stages, util
from tests.helpers import Env, company, gh_routes, known_gh, lca_row


def fixture_run(test):
    """A small run covering APPLY-TAILOR, NETWORK and MANUAL-CHECK, built offline."""
    env = Env()
    test.addCleanup(env.__exit__)
    companies = [company("Alder Analytics"), company("Birch Works"), company("Cedar Labs", "Data Analyst")]
    known, routes = {}, {}
    for n, slug, jobs in [("Alder Analytics", "alder", [{"title": "Data Analyst"}]),
                          ("Birch Works", "birch", [{"title": "Senior Data Engineer"}]),
                          ("Cedar Labs", "cedar", [{"title": "Data Engineer", "text": "3+ years of experience"}])]:
        known.update(known_gh(n, slug))
        routes.update(gh_routes(slug, n, jobs))
    env.full(companies, [lca_row("Alder Analytics, Inc."), lca_row("Birch Works LLC")], known, routes)
    return env


def no_side_effects():
    return [mock.patch("urllib.request.urlopen", side_effect=AssertionError("network call in replay")),
            mock.patch("subprocess.run", side_effect=AssertionError("LLM call in replay")),
            mock.patch("builtins.input", side_effect=AssertionError("gate prompt in replay"))]


class Replay(unittest.TestCase):
    def replay(self, env):
        env.transport.raise_on_call = True
        env.llm.raise_on_call = True
        patches = no_side_effects()
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        return stages.replay(env.run, env.out / "replays")

    def test_TC57_replay_matches(self):
        env = fixture_run(self)
        v = env.verdicts()
        self.assertEqual({n: r["verdict"] for n, r in v.items()},
                         {"Alder Analytics": "APPLY-TAILOR", "Birch Works": "NETWORK", "Cedar Labs": "MANUAL-CHECK"})
        rep = self.replay(env)
        self.assertEqual((rep["reason"], rep["problems"], rep["recomputed"]), ("done", [], 3))
        self.assertTrue((env.out / "replays" / "t1.json").exists())

    def _tamper(self, env, rel, change, update_manifest=False):
        p = env.run.path(rel)
        p.write_bytes(change(p.read_bytes()))
        if update_manifest:                      # a careful forger also fixes the manifest
            m = env.run.manifest()
            m[rel] = util.sha256_file(p)
            util.write_json(env.run.path("manifest.json"), m, env.out)

    def test_TC58_one_byte_of_a_saved_response(self):
        env = fixture_run(self)
        self._tamper(env, "raw/greenhouse/alder/jobs.body", lambda b: b.replace(b"Data Analyst", b"Data Analyzt", 1))
        self.assertEqual(self.replay(env)["reason"], "replay-mismatch")

    def test_TC58_one_committed_verdict(self):
        for fix_manifest in (False, True):
            with self.subTest(manifest_updated=fix_manifest):
                env = fixture_run(self)
                self._tamper(env, "verdicts.json", lambda b: b.replace(b'"NETWORK"', b'"APPLY-TAILOR"', 1), fix_manifest)
                rep = self.replay(env)
                self.assertEqual(rep["reason"], "replay-mismatch")

    def test_TC58_one_saved_llm_output(self):
        for fix_manifest in (False, True):
            with self.subTest(manifest_updated=fix_manifest):
                env = fixture_run(self)
                rel = "llm/second_opinion/alder-analytics.json"

                def flip(b):
                    rec = json.loads(b)
                    out = json.loads(rec["raw_text"])
                    for a in out["postings"]:
                        a["qualifies"] = not a["qualifies"]
                    rec["raw_text"] = json.dumps(out)
                    return (json.dumps(rec, indent=1) + "\n").encode()
                self._tamper(env, rel, flip, fix_manifest)
                self.assertEqual(self.replay(env)["reason"], "replay-mismatch")

    def test_TC58_an_edit_that_changes_no_verdict_is_still_caught(self):
        """Only the manifest of SHA-256s can catch this one: the verdicts recompute the same."""
        env = fixture_run(self)
        self._tamper(env, "llm/second_opinion/alder-analytics.json", lambda b: b.replace(b'stub', b'stuB', 1))
        rep = self.replay(env)
        self.assertEqual(rep["reason"], "replay-mismatch")
        self.assertTrue(any("SHA-256 changed" in p for p in rep["problems"]))


if __name__ == "__main__":
    unittest.main()
