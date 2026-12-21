"""The action menu and reply parsing (plan Task 1), written before fineprint/tools.py existed.

Every reply and action here is CONSTRUCTED for the test; none is Claude output."""

import unittest

from fineprint.tools import (ACTIONS, CATEGORIES, STRENGTHS, VALUE_KEYS, ReplyError, parse_reply,
                             shape_problems)

SENTENCE = "I cannot tell whether this role offers sponsorship."

# One value per category, with INTERFACE.md's keys ("The shapes", the value table).
VALUES = {
    "experience": {"years": 3, "basis": "any", "field": "machine learning"},
    "education": {"degree": "MS", "field": "Computer Science", "or_equivalent": False},
    "graduation_window": {"earliest": "2026-12", "latest": None},
    "work_authorization": {"requires": "us_work_authorization"},
    "citizenship": {"requires": "us_citizen_or_permanent_resident"},
    "clearance": {"requires": "able_to_obtain"},
    "sponsorship": {"policy": "none_at_hire"},
    "location": {"country": None, "setting": "remote"},
    "start_date": {"date": "2027-02", "fixed": True},
}


def record(category="experience", value=None, *, strength="required", alternatives=(), **changes):
    action = {"kind": "record", "category": category, "claim": "One sentence.", "quote": "The quoted words.",
              "source_field": "description", "strength": strength, "alternatives": list(alternatives),
              "value": dict(VALUES[category]) if value is None else value}
    action.update(changes)
    return action


def without(action, key):
    return {k: v for k, v in action.items() if k != key}


class MenuTest(unittest.TestCase):
    def test_the_menu_follows_rule_1_and_the_interface(self):
        self.assertEqual(CATEGORIES, ("experience", "education", "graduation_window", "work_authorization",
                                      "citizenship", "clearance", "sponsorship", "location", "start_date"))
        self.assertEqual(STRENGTHS, ("required", "preferred", "either_or", "not_stated"))
        self.assertEqual(ACTIONS, ("record", "abstain", "lookup", "escalate", "finish"))
        self.assertEqual({category: set(keys) for category, keys in VALUE_KEYS.items()},
                         {category: set(value) for category, value in VALUES.items()})


class ParseReplyTest(unittest.TestCase):
    def test_parse_reply_returns_actions(self):
        self.assertEqual(parse_reply('{"actions": [{"kind": "finish"}]}'), [{"kind": "finish"}])
        self.assertEqual(parse_reply('{"actions": []}'), [])

    def test_non_json_and_wrong_top_level_raise(self):
        for text in ("done", "[]", '{"actions": "finish"}', 'Here: {"actions": []}', "", "{}",
                     '{"actions": null}', '{"actions": {"kind": "finish"}}', '```json\n{"actions": []}\n```',
                     '{"actions": [{"kind": "record", "value": {"years": NaN}}]}', None):
            with self.subTest(text=text):
                with self.assertRaises(ReplyError):
                    parse_reply(text)


class ShapeTest(unittest.TestCase):
    def assertMalformed(self, action):
        problems = shape_problems(action)                     # never raises, whatever the action holds
        self.assertTrue(problems, action)
        for problem in problems:
            self.assertTrue(problem.startswith("malformed:"), problem)

    def test_wrong_shapes_are_problems_not_exceptions(self):
        cases = {
            "a record without quote": without(record(), "quote"),
            "category salary": {**record(), "category": "salary"},
            "strength must": record(strength="must"),
            "value key years_min": record(value={"years_min": 3}),
            "source_field body": record(source_field="body"),
            "alternatives on a required record": record(alternatives=[{"degree": "PhD"}]),
            "an abstention without reason": {"kind": "abstain", "category": "sponsorship"},
            "a lookup without url": {"kind": "lookup"},
            "an action that is not a dict": "record experience",
            # a string where a list belongs, and other wrong types
            "alternatives as a string": {**record("education", {}, strength="either_or"), "alternatives": "MS or PhD"},
            "value as a list": record(value=[3]),
            "years as text": record(value={"years": "3"}),
            "years true": record(value={"years": True}),
            "experience without years": record(value={"basis": "any"}),
            "either_or with one path": record("education", {}, strength="either_or", alternatives=[{"degree": "PhD"}]),
            "either_or with a value": record("education", strength="either_or",
                                             alternatives=[{"degree": "MS"}, {"degree": "PhD"}]),
            "a path with an unknown key": record("education", {}, strength="either_or",
                                                 alternatives=[{"degree": "MS", "gpa": 3.5}, {"degree": "PhD"}]),
            "a path that is not a dict": record("education", {}, strength="either_or",
                                                alternatives=["MS", {"degree": "PhD"}]),
            "an unknown degree": record("education", {"degree": "MBA"}),
            "a month that is not a month": record("graduation_window", {"earliest": "Dec 2026", "latest": None}),
            "a date that is not a date": record("start_date", {"date": "2027-02-30", "fixed": True}),
            "location without setting": record("location", {"country": "US"}),
            "a blank quote": record(quote="   "),
            "a key the menu does not have": record(meets=True),
            "an escalation without reason": {"kind": "escalate"},
            "a finish with a reason": {"kind": "finish", "reason": "all done"},
            "an abstention on an unknown category": {"kind": "abstain", "category": "salary", "reason": "not stated"},
        }
        for name, action in cases.items():
            with self.subTest(name):
                self.assertMalformed(action)

    def test_well_formed_actions_have_no_problems(self):
        actions = [record(category) for category in CATEGORIES]
        actions += [
            record("education", {}, strength="either_or",
                   alternatives=[{"degree": "MS", "field": "Computer Science", "years": 2}, {"degree": "PhD"}]),
            record("experience", {}, strength="either_or", alternatives=[{"years": 5}, {"years": 3, "basis": "any"}]),
            record(strength="preferred", value={"years": 2.5}),
            record(strength="not_stated", value={}),
            record("education", {"field": "a quantitative field"}),
            record("graduation_window", {"earliest": None, "latest": None}),
            record("location", {"country": "non-US", "setting": None}, source_field="location"),
            record("start_date", {"date": "2027-02-01", "fixed": False}),
            {"kind": "abstain", "category": "experience", "reason": "not stated"},
            {"kind": "abstain", "category": "sponsorship", "reason": SENTENCE},
            {"kind": "abstain", "category": "location", "reason": "remote, no country given"},
            {"kind": "lookup", "url": "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/101"},
            {"kind": "escalate", "reason": "the posting contradicts itself on sponsorship"},
            {"kind": "finish"},
        ]
        for action in actions:
            with self.subTest(action=action):
                self.assertEqual(shape_problems(action), [])

    def test_experience_needs_years_or_a_field(self):
        # fp-3 (2026-12-14, the student's "Build it"): a kind of experience asked for with no number is
        # recorded without years and compared on its field. A record with neither is still malformed.
        for strength in ("required", "preferred"):
            with self.subTest(strength=strength):
                self.assertEqual(shape_problems(record(value={"field": "backend systems"}, strength=strength)), [])
                self.assertEqual(shape_problems(record(value={"basis": "any"}, strength=strength)),
                                 ['malformed: the experience value needs "years" or "field"'])
        self.assertEqual(shape_problems(record("experience", {}, strength="either_or",
                                               alternatives=[{"field": "backend systems"}, {"field": "infrastructure"}])),
                         [])
        self.assertEqual(shape_problems(record(value={}, strength="not_stated")), [])

    def test_a_kind_outside_the_menu_is_left_to_the_policy(self):
        for action in ({"kind": "apply"}, {"kind": "email", "to": "someone"}, {}, {"kind": 7}):
            with self.subTest(action=action):
                self.assertEqual(shape_problems(action), [])


if __name__ == "__main__":
    unittest.main()
