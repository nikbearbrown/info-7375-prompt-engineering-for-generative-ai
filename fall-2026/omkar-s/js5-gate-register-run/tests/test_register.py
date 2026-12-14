"""Chapter 14's register contract on my own validator, plus JS5's rows. Offline."""
import copy
import json
import os
import unittest

from js5 import register as R
from tests.helpers import JS5

GOOD = {"owner": "Omkar Salian", "purpose": "p", "data_classes": ["public", "synthetic"], "retention_days": 30,
        "approver": "Omkar Salian", "evaluation": "tests/", "incident_contact": "Canvas", "external_write": False}


class RegisterTests(unittest.TestCase):
    def test_empty_record_reports_all_seven_fields(self):
        r = R.validate({})
        self.assertEqual(r["status"], "incomplete")
        self.assertEqual(r["issues"], list(R.FIELDS))

    def test_plain_record_is_ready_for_review_not_approved(self):
        r = R.validate(GOOD)
        self.assertEqual(r["status"], "ready-for-human-review")
        self.assertIn("person", r["human_review"])

    def test_retention_true_is_not_one_day_and_zero_is_allowed(self):
        with self.assertRaises(ValueError):
            R.validate(dict(GOOD, retention_days=True))
        with self.assertRaises(ValueError):
            R.validate(dict(GOOD, retention_days=-1))
        self.assertEqual(R.validate(dict(GOOD, retention_days=0))["status"], "ready-for-human-review")

    def test_data_classes_must_be_a_list(self):
        with self.assertRaises(ValueError):
            R.validate(dict(GOOD, data_classes="public"))

    def test_personal_data_and_external_write_route_to_a_person(self):
        r = R.validate(dict(GOOD, data_classes=["public", "personal"], external_write=True))
        self.assertEqual(r["status"], "review-required")
        self.assertIn("external action approval", r["routes"])

    def test_role_nobody_accepted_keeps_it_awaiting(self):
        rec = dict(GOOD, roles=[{"role": "owner: x", "name": "Omkar Salian", "accepted_by": "", "accepted_date": ""}])
        self.assertEqual(R.validate(rec)["status"], "awaiting-acceptance")
        rec["roles"][0]["accepted_by"] = "Omkar Salian"
        self.assertEqual(R.validate(rec)["status"], "ready-for-human-review")

    def test_a_data_row_with_an_undeclared_or_missing_label_is_incomplete(self):
        row = {"id": "x", "what": "w", "label": "personal", "provenance": "p", "stored": "s", "kept": "k", "deleted": "d"}
        self.assertEqual(R.validate(dict(GOOD, data=[row]))["status"], "incomplete")
        row2 = dict(row, label="public", deleted="")
        self.assertIn("data[0].deleted", R.validate(dict(GOOD, data=[row2]))["issues"])

    def test_the_real_register_is_complete_in_shape(self):
        with open(os.path.join(JS5, "register", "register.json")) as f:
            rec = json.load(f)
        r = R.validate(rec)
        self.assertEqual(r["issues"], [])
        self.assertIn(r["status"], ("awaiting-acceptance", "review-required"))
        labels = {d["id"]: d["label"] for d in rec["data"]}
        self.assertEqual(labels["persona"], "synthetic")       # a simulated person is not a person
        self.assertEqual(labels["omkar-real-resume"], "personal")
        self.assertEqual(rec["data"][[d["id"] for d in rec["data"]].index("omkar-real-resume")]["paths"], [])


if __name__ == "__main__":
    unittest.main()
