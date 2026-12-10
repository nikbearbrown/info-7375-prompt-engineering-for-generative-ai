"""JS5: FILTER.md v1.4, the three JS4 findings fixed (written before the fix).
1. "Tel Aviv, IL" passed F3 as Illinois: for Lever, the structured country field decides.
2. Lever's workplaceType "remote" was ignored: remote + country US earns the remote-US bonus.
3. Lever postings with an empty descriptionPlain were filtered without their description: fall back to `description`."""
import json
import unittest

from jsagent import filter as flt, providers

U = "11111111-1111-4111-8111-111111111111"
TEXT = "You will build data pipelines in Python and SQL with Airflow. Requires 3+ years of experience."


def lever(loc, country="US", workplace="onsite", plain=TEXT, html=""):
    raw = {"id": U, "text": "Data Engineer", "categories": {"location": loc, "team": "Data"}, "descriptionPlain": plain,
           "description": html, "lists": [], "additionalPlain": "", "hostedUrl": "u", "createdAt": 1,
           "country": country, "workplaceType": workplace}
    return providers.parse_list("lever", json.dumps([raw]).encode(), "lv1")[0]


class TestV14(unittest.TestCase):
    def test_version(self):
        self.assertEqual(flt.FILTER_VERSION, "FILTER.md v1.4")

    def test_fix1_structured_country_decides_for_lever(self):
        r = flt.evaluate(lever("Tel Aviv, IL", country="IL"))
        self.assertEqual(r["rules"]["F3"]["result"], "fail")
        self.assertIn("country", r["rules"]["F3"]["why"])
        self.assertEqual(r["bucket"], "rejected")

    def test_fix1_us_country_still_passes(self):
        self.assertEqual(flt.evaluate(lever("Boston, MA"))["rules"]["F3"]["result"], "pass")

    def test_fix2_remote_field_earns_remote_bonus(self):
        onsite = flt.evaluate(lever("New York, NY", workplace="onsite"))
        remote = flt.evaluate(lever("New York, NY", workplace="remote"))
        self.assertEqual(onsite["location_kind"], "us")
        self.assertEqual(remote["location_kind"], "remote_us")
        self.assertEqual(remote["score"] - onsite["score"], flt.POINTS["remote_us"])

    def test_fix2_remote_abroad_is_not_remote_us(self):
        r = flt.evaluate(lever("London", country="GB", workplace="remote"))
        self.assertNotEqual(r["location_kind"], "remote_us")
        self.assertEqual(r["rules"]["F3"]["result"], "fail")

    def test_fix2_boston_keeps_the_bigger_bonus(self):
        self.assertEqual(flt.evaluate(lever("Boston, MA", workplace="remote"))["location_kind"], "boston")

    def test_fix3_empty_plain_description_falls_back_to_html(self):
        p = lever("Boston, MA", plain="", html="<div><p>You will build data pipelines in Python and SQL with Airflow.</p></div>")
        self.assertIn("Airflow", p["content"])
        self.assertGreaterEqual(len(flt.evaluate(p)["topic_words"]), 2)

    def test_greenhouse_unchanged(self):
        gh = {"id": 1, "title": "Data Engineer", "location": {"name": "Remote - Canada"}, "content": TEXT, "absolute_url": "u",
              "updated_at": "t"}
        p = providers.parse_list("greenhouse", json.dumps({"jobs": [gh]}).encode(), "gh1")[0]
        self.assertNotIn("country", p)
        self.assertNotEqual(flt.evaluate(p)["rules"]["F3"]["result"], "pass")


if __name__ == "__main__":
    unittest.main()
