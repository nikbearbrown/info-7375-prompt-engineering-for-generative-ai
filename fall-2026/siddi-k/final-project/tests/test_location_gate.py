"""Regression tests for the location gate (G4), asked for by Siddi in D12 after the development-set evaluation.
D07 (location "Boston, MA (hybrid, three days a week in the office)") was rejected for G4_location.
Siddi: "Please identify the root cause, add a regression test before fixing it, and ensure the solution works for
similar location formats without hardcoding this posting."

Root cause, found before this file was written: filter v1.2 reads a two-letter state code only when it is the last
thing in the location (TRAILING_CODE_RE, ",\\s*([a-z]{2})\\s*$"). "Boston, MA" passes. A note after the code, such as
"(hybrid, ...)", " - Hybrid" or a ZIP code, hides the code. Boston is not in us_place_names, and a place the gate
does not recognise is not_us, so G4 failed. Every location here is synthetic.
Run: python -m unittest discover -s tests -v"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from js4 import filter as flt  # noqa: E402


def config(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


AGENT = config(flt.CONFIG)                # the version the agent runs
V1_2 = config("config/filter.v1.2.json")  # the version that rejected D07


def g4(cfg: dict, name: str) -> dict:
    """G4 exactly as the filter runs it, on a synthetic posting with this location and no text."""
    posting = {"board": "SYNTHETIC", "id": "T1", "title": "Data Analyst", "text_format": "plain", "text": "",
               "location": {"name": name, "country": None, "remote": None, "other": []}}
    return flt.evaluate(cfg, posting)["gates"]["G4_location"]


class StateCodeFollowedByANote(unittest.TestCase):
    """A US city and state code, then a note about the work arrangement or a ZIP code. None of these cities is in
    us_place_names, so only the state code can make them pass."""
    CASES = (
        "Boston, MA (hybrid, three days a week in the office)",   # D07's location, as written
        "Boston, MA (hybrid)",
        "Austin, TX - Hybrid",
        "Denver, CO (on-site)",
        "Raleigh, NC [hybrid]",
        "Columbus, OH \u2013 hybrid",                                 # en dash
        "Pittsburgh, PA \u00b7 remote-friendly",                      # middle dot
        "Boston, MA 02115",
        "Boston, MA 02115 (hybrid)",
    )

    def test_each_passes_the_location_gate_in_the_agents_filter(self):
        for name in self.CASES:
            with self.subTest(location=name):
                self.assertIs(g4(AGENT, name)["passed"], True, g4(AGENT, name))

    def test_v1_2_rejected_all_of_them(self):
        """The blind spot itself, kept so v1.2 and the evaluation run before the fix stay reproducible."""
        for name in self.CASES:
            with self.subTest(location=name):
                self.assertIs(g4(V1_2, name)["passed"], False)


class NotesDoNotMakeAPlaceUS(unittest.TestCase):
    """What must not change: a note never turns a non-US place into a US one, and the old cases keep their result."""
    CASES = {
        "Toronto, ON (hybrid)": False,                       # ON is not a US state code
        "London (hybrid, in office twice a week)": False,    # ", in" inside the note is not Indiana
        "Bangalore, KA - Hybrid": False,
        "Remote - Canada": False,
        "Remote (US)": True,
        "Remote": None,                                      # cannot tell
        "Boston, MA": True,
        "Seattle": True,                                     # in us_place_names
    }

    def test_each_keeps_its_result(self):
        for name, want in self.CASES.items():
            with self.subTest(location=name):
                self.assertIs(g4(AGENT, name)["passed"], want)
                self.assertIs(g4(V1_2, name)["passed"], want)


class NoPlaceNamesAdded(unittest.TestCase):
    """Siddi: "without hardcoding this posting". The fix may not add Boston, or any place, to a list."""

    def test_the_agents_place_names_are_v1_2s(self):
        self.assertEqual(AGENT["us_place_names"], V1_2["us_place_names"])
        self.assertNotIn("boston", AGENT["us_place_names"])

    def test_nothing_else_in_the_config_changed(self):
        ignore = {"version", "_comment", "location_code_before_note"}
        self.assertEqual({k: v for k, v in AGENT.items() if k not in ignore},
                         {k: v for k, v in V1_2.items() if k not in ignore})


if __name__ == "__main__":
    unittest.main()
