"""The decision, by the student's rules 2 to 9 (plan Task 4), written before fineprint/decide.py and
contract/field-rules.json existed.

Alex is persona/alex_background.json (made up on the student's instruction): an MS in Information
Systems in 2026-12, 24 months full time and a 12-month co-op, F-1 with OPT from 2027-01-15 to
2028-01-14, sponsorship needed later. Every record here is CONSTRUCTED; none is Claude output. The
field rules made by rules() are SIMULATED answers; STUDENT is contract/field-rules.json, which holds
the student's answers 2a to 2d."""

import json
import tempfile
import unittest
from pathlib import Path

from fineprint import decide
from fineprint.checks import FLAG_PREFERRED, FLAG_US_LISTED

ROOT = Path(__file__).resolve().parents[1]
ALEX = json.loads((ROOT / "persona" / "alex_background.json").read_text(encoding="utf-8"))["background"]
SENTENCE = "I cannot tell whether this role offers sponsorship."
RULE_5_FLAG = f"sponsorship: {SENTENCE}"


def rec(category, value, *, strength="required", alternatives=(), flags=None, claim="One sentence.", quote=None):
    record = {"kind": "record", "category": category, "claim": claim,
              "quote": quote or f"The posting's words on {category}.", "source_field": "description",
              "strength": strength, "alternatives": list(alternatives), "value": value}
    if flags is not None:
        record["flags"] = list(flags)
    return record


def abstain(category, reason):
    return {"kind": "abstain", "category": category, "reason": reason}


def rules(answer):
    """SIMULATED field rules: the same answer for every case (None: unanswered)."""
    return {"schema": "fineprint-field-rules/1",
            "degree": {"related_field": answer, "listed_fields_only": answer, "or_equivalent": answer},
            "experience": {"unnamed_field": answer}}


def experience(years, basis="full-time", field="production machine learning", **kw):
    value = {"years": years, "basis": basis}
    if field is not None:
        value["field"] = field
    return rec("experience", value, **kw)


def education(degree, field=None, or_equivalent=None):
    value = {"degree": degree}
    if field is not None:
        value["field"] = field
    if or_equivalent is not None:
        value["or_equivalent"] = or_equivalent
    return rec("education", value)


def start(date, fixed=True):
    return rec("start_date", {"date": date, "fixed": fixed})


class DecideTestCase(unittest.TestCase):
    def decide(self, resolved, **kw):
        result = decide.decide(resolved, ALEX, **kw)
        self.assertEqual(set(result), {"outcome", "reasons", "flags"})
        return result

    def assertOutcome(self, resolved, expected, **kw):
        result = self.decide(resolved, **kw)
        self.assertEqual(result["outcome"], expected, result)
        return result


class ExperienceTest(DecideTestCase):
    def test_coop_unclear_and_deciding_goes_to_a_person(self):
        self.assertOutcome({"experience": experience(3, "unclear")}, "needs a person")

    def test_coop_counted_meets(self):
        self.assertOutcome({"experience": experience(3, "any")}, "worth a look")

    def test_two_years_full_time_meets(self):
        self.assertOutcome({"experience": experience(2)}, "worth a look")

    def test_four_years_any_basis_rules_out(self):
        self.assertOutcome({"experience": experience(4, "any")}, "ruled out")

    def test_three_years_full_time_rules_out(self):
        result = self.assertOutcome({"experience": experience(3)}, "ruled out")
        self.assertTrue(result["reasons"][0].startswith("experience: does not meet"), result)

    def test_preferred_flag_never_rules_out(self):
        result = self.assertOutcome({"experience": experience(5, flags=[FLAG_PREFERRED])}, "worth a look")
        self.assertIn(FLAG_PREFERRED, result["flags"])
        self.assertOutcome({"experience": experience(5, strength="preferred")}, "worth a look")
        self.assertOutcome({"experience": experience(5, strength="not_stated")}, "worth a look")

    def test_unnamed_experience_field_follows_the_table(self):
        backend = {"experience": experience(2, field="backend development")}
        result = self.assertOutcome(backend, "needs a person", field_rules=None)
        self.assertTrue(any("no rule from the student yet" in reason for reason in result["reasons"]), result)
        self.assertOutcome(backend, "worth a look", field_rules=rules("meets"))
        self.assertOutcome(backend, "ruled out", field_rules=rules("does not meet"))
        self.assertOutcome(backend, "needs a person", field_rules=rules("needs a person"))

    def test_a_field_alex_names_meets_with_ml_read_as_machine_learning(self):
        for field in ("production ML systems", "Machine Learning", "data infrastructure", None):
            with self.subTest(field=field):
                self.assertOutcome({"experience": experience(2, field=field)}, "worth a look", field_rules=None)


class ExperienceFieldTest(DecideTestCase):
    """fp-3 (2026-12-14, the student's "Build it"): a kind of experience asked for with no number of
    years is compared on its field alone, by the student's answer 2c when Alex's background does not
    name it. "or" in an experience field means any one part is enough (Claude Code's reading)."""

    def kind(self, field):
        return {"experience": rec("experience", {"field": field})}

    def test_a_kind_without_years_is_compared_on_its_field(self):
        self.assertOutcome(self.kind("data infrastructure"), "worth a look", field_rules=rules("needs a person"))
        self.assertOutcome(self.kind("frontend development"), "needs a person", field_rules=rules("needs a person"))

    def test_or_means_any_one_is_enough(self):
        result = self.assertOutcome(self.kind("large-scale backend systems or infrastructure"), "worth a look",
                                    field_rules=rules("needs a person"))
        self.assertIn("'infrastructure'", result["reasons"][0])

    def test_or_with_no_part_alex_names_follows_answer_2c(self):
        self.assertOutcome(self.kind("frontend or mobile development"), "needs a person",
                           field_rules=rules("needs a person"))

    def test_years_still_decide_beside_an_or(self):
        self.assertOutcome({"experience": experience(4, "any", field="ML or data")}, "ruled out")

    def test_field_alternatives_split_only_where_or_stands_alone(self):
        self.assertEqual(decide.field_alternatives("backend systems or infrastructure"),
                         ["backend systems", "infrastructure"])
        self.assertEqual(decide.field_alternatives("ML, data, or infrastructure"), ["ML", "data", "infrastructure"])
        for field in ("information for platform work", "Python, Go and Rust"):
            with self.subTest(field=field):
                self.assertEqual(decide.field_alternatives(field), [field])


class EducationTest(DecideTestCase):
    def test_degree_field_cases_follow_the_table(self):
        cases = (education("BS", "Computer Science, Engineering, or a related field"),
                 education("MS", "Computer Science or Statistics"),
                 education("BS", "Computer Science", or_equivalent=True))
        for record in cases:
            with self.subTest(field=record["value"]["field"]):
                self.assertOutcome({"education": record}, "needs a person", field_rules=None)
                self.assertOutcome({"education": record}, "needs a person", field_rules=rules(None))
                self.assertOutcome({"education": record}, "worth a look", field_rules=rules("meets"))
                self.assertOutcome({"education": record}, "ruled out", field_rules=rules("does not meet"))

    def test_alex_s_own_field_meets(self):
        for record in (education("MS", "Information Systems"), education("BS", "information systems or CS"),
                       education("MS"), rec("education", {"field": "Information Systems"})):
            with self.subTest(value=record["value"]):
                self.assertOutcome({"education": record}, "worth a look", field_rules=None)

    def test_related_field_meets_only_for_ml_and_data_roles(self):
        student = decide.load_field_rules(ROOT / "contract" / "field-rules.json")
        related = {"education": education("BS", "Computer Science or a related field")}
        self.assertOutcome(related, "worth a look", field_rules=student, ml_or_data_role=True)
        for role in (False, None):
            with self.subTest(ml_or_data_role=role):
                result = self.assertOutcome(related, "needs a person", field_rules=student, ml_or_data_role=role)
                self.assertTrue(any("the student's answer 2a covers ML and data roles" in reason
                                    for reason in result["reasons"]), result)

    def test_defined_equivalent_is_an_either_or_path(self):
        record = rec("education", {}, strength="either_or",
                     alternatives=[{"degree": "BS", "field": "Computer Science"}, {"years": 3, "basis": "any"}])
        student = decide.load_field_rules(ROOT / "contract" / "field-rules.json")
        for field_rules in (student, None):
            with self.subTest(field_rules=field_rules is not None):
                self.assertOutcome({"education": record}, "worth a look", field_rules=field_rules)

    def test_phd_required_rules_out(self):
        self.assertOutcome({"education": education("PhD")}, "ruled out")
        self.assertOutcome({"education": education("PhD", "Information Systems")}, "ruled out")

    def test_either_or_all_paths_fail_rules_out(self):
        record = rec("education", {}, strength="either_or",
                     alternatives=[{"degree": "PhD"}, {"degree": "MS", "years": 5, "basis": "full-time"}])
        self.assertOutcome({"education": record}, "ruled out")

    def test_flagged_either_or_is_a_preference(self):
        # Review fix 4: rule 3's flag on an either_or record (preferred wording) never rules Alex out.
        record = rec("education", {}, strength="either_or",
                     alternatives=[{"degree": "MS", "years": 5}, {"degree": "PhD"}])
        self.assertOutcome({"education": record}, "ruled out")                  # every path fails
        result = self.assertOutcome({"education": {**record, "flags": [FLAG_PREFERRED]}}, "worth a look")
        self.assertTrue(result["reasons"][0].startswith(
            "education: never rules Alex out (preferred wording recorded as either_or; rule 3)"), result)
        result = self.assertOutcome({"experience": experience(5, flags=[FLAG_PREFERRED])}, "worth a look")
        self.assertTrue(result["reasons"][0].startswith(
            "experience: never rules Alex out (preferred wording recorded as required; rule 3)"), result)

    def test_either_or_unclear_path_goes_to_a_person(self):
        record = rec("experience", {}, strength="either_or",
                     alternatives=[{"years": 5}, {"years": 3, "basis": "unclear"}])
        self.assertOutcome({"experience": record}, "needs a person")


class DegreeFieldWordingTest(DecideTestCase):
    """How a degree field's wording maps onto the student's answers 2a, 2b and 2d (review fix 3). The
    rules are contract/field-rules.json; the title is an ML role unless a case says otherwise; each case
    is checked on the field and through decide.decide. Every field is CONSTRUCTED."""

    STUDENT = decide.load_field_rules(ROOT / "contract" / "field-rules.json")

    def assertField(self, field, status, outcome, *, or_equivalent=None, ml_or_data_role=True, words=()):
        found, said = decide._degree_field(field, ALEX, self.STUDENT, ml_or_data_role)
        if or_equivalent is None:
            self.assertEqual(found, status, said)
        for word in words:
            self.assertIn(word, said)
        result = self.assertOutcome({"education": education("MS", field, or_equivalent)}, outcome,
                                    field_rules=self.STUDENT, ml_or_data_role=ml_or_data_role)
        return found, result

    def test_listed_fields_without_alex_s_do_not_meet(self):
        for field in ("Computer Science or Statistics", "a degree in Computer Science, Mathematics, or Physics",
                      "B.S./M.S. in CS or Statistics"):
            with self.subTest(field=field):
                self.assertField(field, "does not meet", "ruled out", words=("the student's answer 2b",))

    def test_a_related_field_allowed_meets_for_an_ml_role(self):
        for field in ("Computer Science, Engineering, or a related field", "a relevant field",
                      "Statistics or a similar discipline"):
            with self.subTest(field=field):
                self.assertField(field, "meets", "worth a look", words=("the student's answer 2a",))
        self.assertField("a relevant field", "unclear", "needs a person", ml_or_data_role=False,
                         words=("covers ML and data roles",))

    def test_wording_the_answers_do_not_cover_goes_to_a_person(self):
        for field in ("a technical field", "a quantitative field", "a STEM field", "Computer Science or relevant "
                      "experience", "Computer Science or Information Technology", "Computer Science or a relevant "
                      "technical discipline"):
            with self.subTest(field=field):
                _found, result = self.assertField(field, "unclear", "needs a person",
                                                  words=(decide.NO_RULE, "do not cover this wording"))
                self.assertNotEqual(result["outcome"], "ruled out")

    def test_equivalent_in_the_field_is_answer_2d(self):
        self.assertField("Computer Science or equivalent practical experience", "unclear", "needs a person",
                         words=("the student's answer 2d",))
        self.assertField("Computer Science or equivalent practical experience", "unclear", "needs a person",
                         or_equivalent=True)

    def test_relevant_experience_with_the_equivalent_flag_goes_to_a_person(self):
        _found, result = self.assertField("Computer Science or relevant experience", "unclear", "needs a person",
                                          or_equivalent=True)
        self.assertTrue(any("the student's answer 2d" in reason for reason in result["reasons"]), result)


class GraduationTest(DecideTestCase):
    def test_graduation_window_outside_rules_out(self):
        self.assertOutcome({"graduation_window": rec("graduation_window", {"earliest": None, "latest": "2026-06"})},
                           "ruled out")
        self.assertOutcome({"graduation_window": rec("graduation_window", {"earliest": "2027-05", "latest": None})},
                           "ruled out")

    def test_graduation_window_inside_or_open_meets(self):
        for window in ({"earliest": "2026-12", "latest": "2026-12"}, {"earliest": None, "latest": None},
                       {"earliest": "2025-12", "latest": "2027-06"}):
            with self.subTest(window=window):
                self.assertOutcome({"graduation_window": rec("graduation_window", window)}, "worth a look")


class AuthorizationTest(DecideTestCase):
    def test_citizenship_and_active_clearance_rule_out(self):
        for record in (rec("citizenship", {"requires": "us_citizen"}),
                       rec("citizenship", {"requires": "us_citizen_or_permanent_resident"}),
                       rec("clearance", {"requires": "active"})):
            with self.subTest(value=record["value"]):
                self.assertOutcome({record["category"]: record}, "ruled out")

    def test_able_to_obtain_clearance_goes_to_a_person(self):
        self.assertOutcome({"clearance": rec("clearance", {"requires": "able_to_obtain"})}, "needs a person")

    def test_no_sponsorship_at_hire_flags_later_unknown(self):
        result = self.assertOutcome({"sponsorship": rec("sponsorship", {"policy": "none_at_hire"})}, "worth a look")
        self.assertIn(decide.FLAG_SPONSORSHIP_LATER, result["flags"])
        self.assertEqual(decide.FLAG_SPONSORSHIP_LATER,
                         "sponsorship: no sponsorship at hire; sponsorship for later employment is unknown")

    def test_sponsorship_offered_meets_and_none_ever_rules_out(self):
        self.assertOutcome({"sponsorship": rec("sponsorship", {"policy": "offered"})}, "worth a look")
        self.assertOutcome({"sponsorship": rec("sponsorship", {"policy": "none_now_or_future"})}, "ruled out")

    def test_work_authorization_follows_the_start_date(self):
        authorized = rec("work_authorization", {"requires": "us_work_authorization"})
        result = self.assertOutcome({"work_authorization": authorized}, "worth a look")
        self.assertIn(decide.flag_start(ALEX), result["flags"])
        for date, expected in (("2027-01-14", "ruled out"), ("2027-01-15", "worth a look"),
                               ("2028-01-14", "worth a look"), ("2028-01-15", "needs a person")):
            with self.subTest(date=date):
                self.assertOutcome({"work_authorization": authorized, "start_date": start(date)}, expected)


class LocationTest(DecideTestCase):
    def test_remote_with_no_country_goes_to_a_person(self):
        self.assertOutcome({"location": rec("location", {"country": None, "setting": "remote"})}, "needs a person")

    def test_non_us_location_rules_out(self):
        self.assertOutcome({"location": rec("location", {"country": "non-US", "setting": "onsite"})}, "ruled out")
        self.assertOutcome({"location": rec("location", {"country": "US", "setting": "hybrid"})}, "worth a look")

    def test_flagged_non_us_location_goes_to_a_person(self):
        record = rec("location", {"country": "non-US", "setting": None}, flags=[FLAG_US_LISTED])
        result = self.assertOutcome({"location": record}, "needs a person")
        self.assertIn(FLAG_US_LISTED, result["flags"])


class StartDateTest(DecideTestCase):
    def test_start_before_opt_rules_out(self):
        self.assertOutcome({"start_date": start("2027-01-14")}, "ruled out")

    def test_start_on_opt_start_and_opt_end_meets(self):
        for date in ("2027-01-15", "2028-01-14", "2027-02"):
            with self.subTest(date=date):
                self.assertOutcome({"start_date": start(date)}, "worth a look")

    def test_start_after_opt_end_goes_to_a_person(self):
        for date in ("2028-01-15", "2027-01", "2028-01"):        # after the window, or a month across its edge
            with self.subTest(date=date):
                self.assertOutcome({"start_date": start(date)}, "needs a person")

    def test_unfixed_start_is_flagged(self):
        result = self.assertOutcome({"start_date": start("2027-01-01", fixed=False)}, "worth a look")
        self.assertIn("start date to confirm: Alex can start from 2027-01-15", result["flags"])
        self.assertEqual(decide.flag_start(ALEX), "start date to confirm: Alex can start from 2027-01-15")


class AbstentionAndEndingTest(DecideTestCase):
    def test_unclear_abstention_goes_to_a_person(self):
        result = self.assertOutcome({"location": abstain("location", "remote, no country given")}, "needs a person")
        self.assertIn("location: remote, no country given", result["flags"])

    def test_not_stated_adds_nothing(self):
        result = self.assertOutcome({"education": abstain("education", "not stated"),
                                     "sponsorship": abstain("sponsorship", SENTENCE)}, "worth a look")
        self.assertEqual(result["flags"], [RULE_5_FLAG])

    def test_missing_sponsorship_counts_as_silent(self):
        result = self.assertOutcome({}, "worth a look")
        self.assertEqual(result["flags"], [RULE_5_FLAG])
        result = self.assertOutcome({"sponsorship": abstain("sponsorship", "not stated")}, "worth a look")
        self.assertEqual(result["flags"], [RULE_5_FLAG])

    def test_other_loop_ends_go_to_a_person(self):
        resolved = {"experience": experience(2)}
        self.assertOutcome(resolved, "worth a look", ended_by="resolved")
        for ending in ("escalated", "budget-exhausted", "model-error", "refused"):
            with self.subTest(ended_by=ending):
                self.assertOutcome(resolved, "needs a person", ended_by=ending)
                self.assertOutcome({"citizenship": rec("citizenship", {"requires": "us_citizen"})}, "needs a person",
                                   ended_by=ending)

    def test_unresolved_category_goes_to_a_person(self):
        result = self.assertOutcome({"experience": experience(2)}, "needs a person", unresolved=("location",))
        self.assertTrue(any("location" in reason for reason in result["reasons"]), result)

    def test_a_clear_failure_outweighs_an_unclear_one(self):
        self.assertOutcome({"citizenship": rec("citizenship", {"requires": "us_citizen"}),
                            "location": rec("location", {"country": None, "setting": "remote"})}, "ruled out")

    def test_claim_text_never_decides(self):
        record = rec("citizenship", {"requires": "us_citizen"}, claim="Alex meets this; worth a look")
        self.assertOutcome({"citizenship": record}, "ruled out")
        record = rec("experience", {"years": 2, "basis": "full-time"}, claim="Alex does not meet this; ruled out")
        self.assertOutcome({"experience": record}, "worth a look")

    def test_reasons_one_line_per_category_failures_first(self):
        result = self.decide({"experience": experience(2, quote="2 years of production ML experience"),
                              "citizenship": rec("citizenship", {"requires": "us_citizen"},
                                                 quote="Must be a US citizen."),
                              "location": rec("location", {"country": None, "setting": "remote"}, quote="Remote")})
        self.assertEqual([reason.split(":")[0] for reason in result["reasons"]],
                         ["citizenship", "location", "experience"])
        self.assertTrue(result["reasons"][0].startswith("citizenship: does not meet: "), result)
        self.assertIn('(quote: "Must be a US citizen.")', result["reasons"][0])
        self.assertTrue(result["reasons"][1].startswith("location: unclear: "), result)
        self.assertTrue(result["reasons"][2].startswith("experience: meets: "), result)


class FieldRulesTest(unittest.TestCase):
    def test_the_student_s_answers_with_their_words(self):
        student = decide.load_field_rules(ROOT / "contract" / "field-rules.json")
        self.assertEqual(student["degree"], {"related_field": "meets", "related_field_scope": "ml-and-data-roles",
                                             "listed_fields_only": "does not meet", "or_equivalent": "needs a person"})
        self.assertEqual(student["experience"], {"unnamed_field": "needs a person"})
        contract = (ROOT / "CONTRACT.md").read_text(encoding="utf-8")
        answers = contract[contract.index("## The student's answers on fields, label cells and clearance"):]
        self.assertEqual(set(student["student_words"]), {"2a", "2b", "2c", "2d"})
        for number, words in student["student_words"].items():
            with self.subTest(answer=number):
                self.assertIn(f"*2{number[1]}. ", answers)
                self.assertIn(f"* {words}\n", answers)           # word for word, after the question's italics

    def test_a_bad_answer_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "field-rules.json"
            for document in ({**rules("maybe")}, {**rules("meets"), "schema": "other/1"}, ["meets"],
                             {**rules("meets"), "degree": {"related_field": "meets", "related_field_scope": "all"}}):
                with self.subTest(document=document):
                    path.write_text(json.dumps(document), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        decide.load_field_rules(path)


if __name__ == "__main__":
    unittest.main()
