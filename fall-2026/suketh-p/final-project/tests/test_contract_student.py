import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


def requirement(category, quote, *, strength="required", value=None, alternatives=()):
    return {
        "kind": "record",
        "category": category,
        "claim": quote,
        "quote": quote,
        "source_field": "description",
        "strength": strength,
        "alternatives": list(alternatives),
        "value": {} if value is None else value,
    }


class ContractStudentTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "persona" / "alex_background.json"
        self.alex = json.loads(path.read_text(encoding="utf-8"))["background"]

    def test_three_years_preferred_or_required(self):
        from fineprint import decide

        for strength, expected in (
            ("preferred", "worth a look"),
            ("required", "ruled out"),
        ):
            with self.subTest(strength=strength):
                record = requirement(
                    "experience",
                    f"3 years of full-time production machine learning experience is {strength}.",
                    strength=strength,
                    value={
                        "years": 3,
                        "basis": "full-time",
                        "field": "production machine learning",
                    },
                )
                result = decide.decide({"experience": record}, self.alex)
                self.assertEqual(result["outcome"], expected, result)

    def test_one_complete_degree_path_is_enough(self):
        from fineprint import decide

        resolved = {
            "education": requirement(
                "education",
                "An MS in Information Systems plus 2 years of relevant experience, or a PhD, is required.",
                strength="either_or",
                alternatives=(
                    {"degree": "MS", "field": "Information Systems", "years": 2},
                    {"degree": "PhD"},
                ),
            ),
            "graduation_window": requirement(
                "graduation_window",
                "December 2026 graduates are eligible.",
                value={"earliest": "2026-12", "latest": "2026-12"},
            ),
        }
        result = decide.decide(resolved, self.alex)
        self.assertEqual(result["outcome"], "worth a look", result)

    def test_silent_sponsorship_stays_unknown(self):
        from fineprint import decide

        reason = "I cannot tell whether this role offers sponsorship."
        resolved = {
            "sponsorship": {
                "kind": "abstain",
                "category": "sponsorship",
                "reason": reason,
            },
        }
        result = decide.decide(resolved, self.alex)
        self.assertEqual(result["outcome"], "worth a look", result)
        self.assertIn(f"sponsorship: {reason}", result["flags"])

    def test_no_future_sponsorship_rules_alex_out(self):
        from fineprint import decide

        resolved = {
            "work_authorization": requirement(
                "work_authorization",
                "Applicants must be authorised to work in the US.",
                value={"requires": "us_work_authorization"},
            ),
            "start_date": requirement(
                "start_date",
                "The role starts on 1 February 2027.",
                value={"date": "2027-02-01", "fixed": True},
            ),
        }
        self.assertEqual(decide.decide(resolved, self.alex)["outcome"], "worth a look")
        resolved["sponsorship"] = requirement(
            "sponsorship",
            "We will not sponsor now or in the future.",
            value={"policy": "none_now_or_future"},
        )
        result = decide.decide(resolved, self.alex)
        self.assertEqual(result["outcome"], "ruled out", result)

    def test_location_change_invalidates_approval(self):
        from fineprint import gate

        issued_at = "2026-12-13T18:00:00Z"
        posting = {
            "board": "greenhouse/anthropic",
            "key": "101",
            "title": "Machine Learning Engineer",
            "location": "Boston, MA",
            "description": "This role offers visa sponsorship.",
            "captured_at": issued_at,
        }
        read_result = {
            "posting": posting,
            "exit": "resolved",
            "decision": {"outcome": "worth a look", "reasons": [], "flags": []},
            "resolved": {},
            "unresolved": [],
            "refusals": [],
            "turns": 1,
        }
        proposal_id = "synthetic-location-change"
        original = gate.new_proposal(proposal_id, [read_result], issued_at=issued_at)
        _, fingerprint = gate.review_page(original)

        changed = {**read_result, "posting": {**posting, "location": "London, UK"}}
        revised = gate.new_proposal(proposal_id, [changed], issued_at=issued_at)

        with TemporaryDirectory() as root:
            verdict = gate.decide(
                revised,
                fingerprint=fingerprint,
                verdicts={"greenhouse/anthropic 101": "approve"},
                approver="Suketh Reddy Produtoor",
                now="2026-12-13T18:05:00Z",
                root=root,
            )
            self.assertFalse(verdict["accepted"], verdict)
            self.assertEqual(verdict["shortlisted"], [], verdict)
            self.assertTrue(
                any(reason.startswith("fingerprint differs") for reason in verdict["reasons"]),
                verdict["reasons"],
            )
            self.assertFalse((Path(root) / "shortlist" / "shortlist.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
