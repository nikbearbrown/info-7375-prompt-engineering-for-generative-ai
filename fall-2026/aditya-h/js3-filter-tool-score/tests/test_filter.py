"""Filter and evidence-rule tests from FILTER.md (filter-v1.0), written before filter.py / evidence.py.
Postings here are constructed; their wording imitates real postings collected 2026-11-30."""
import unittest

from filter import FILTER_VERSION, rank, run_filter, score
from evidence import claims


def post(pid, title, text, us=True, loc="New York, NY", published="2026-11-20T00:00:00Z"):
    return {"key": "greenhouse/stripe", "id": str(pid), "title": title, "text": text,
            "location_name": loc, "us_office": us, "published": published, "url": f"https://x/{pid}"}


PM_TEXT = "In this role you will own the payments roadmap. You will partner with engineering. 3+ years of experience."


class Scoring(unittest.TestCase):
    def test_version(self):
        self.assertEqual(FILTER_VERSION, "filter-v1.2")

    def test_role_plus_one_topic_is_kept(self):
        s = score(post(1, "Product Manager, Billing", PM_TEXT))
        self.assertEqual((s["role_points"], s["decision"]), (3, "keep"))
        self.assertIn("payments", s["groups"])
        self.assertGreaterEqual(s["score"], 4)

    def test_role_only_is_rejected_at_threshold(self):
        s = score(post(2, "Product Manager", "You will work closely with our teams."))
        self.assertEqual((s["score"], s["decision"]), (3, "reject"))

    def test_topics_without_role_rejected(self):
        s = score(post(3, "Software Engineer", "You will build AI payments APIs with SQL and healthcare data."))
        self.assertEqual(s["role_points"], 0)
        self.assertEqual(s["topic_points"], 4)  # cap 4 of 5 groups
        self.assertEqual(s["decision"], "reject")

    def test_non_us_rejected_with_reason(self):
        s = score(post(4, "Product Manager, AI", "You will own AI features.", us=False, loc="London"))
        self.assertEqual(s["decision"], "reject")
        self.assertIn("location not US / unknown", s["reason"])

    def test_us_marker_in_text_location(self):
        s = score(post(5, "Product Manager, AI", "You will own AI features.", us=False, loc="Remote-US"))
        self.assertEqual(s["decision"], "keep")

    def test_new_role_words(self):
        for t in ("Growth Manager, Self-Serve", "Business Analyst, Finance", "AI Product Builder"):
            with self.subTest(t=t):
                self.assertEqual(score(post(6, t, "You will drive funnel analytics."))["role_points"], 3)

    def test_role_points_counted_once(self):
        self.assertEqual(score(post(7, "AI Product Manager / Product Owner", "You will own AI."))["role_points"], 3)

    def test_synonyms_in_one_group_count_once(self):
        s = score(post(8, "Product Manager", "You will ship AI, LLM, machine learning and GenAI features."))
        self.assertEqual(s["topic_points"], 1)


class WrongVersion1_FalseFriends(unittest.TestCase):
    def test_substrings_do_not_match(self):
        s = score(post(10, "Product Manager", "You will maintain rapid NoSQL pipelines and email campaigns."))
        self.assertEqual(s["groups"], {})

    def test_body_mention_of_role_gives_no_role_points(self):
        s = score(post(11, "Android Engineer", "You will partner with product managers and a product analyst."))
        self.assertEqual(s["role_points"], 0)

    def test_matched_words_are_recorded(self):
        s = score(post(12, "Product Manager", "You will lead billing and SQL dashboards."))
        self.assertEqual(s["groups"], {"payments": ["billing"], "analytics": ["SQL"]})


class WrongVersion2_Ranking(unittest.TestCase):
    def test_exact_order_and_input_order_independent(self):
        ps = [post("b", "Product Manager", "You will own payments.", published="2026-11-25T00:00:00Z"),
              post("a", "Product Manager", "You will own payments.", published="2026-11-25T00:00:00Z"),
              post("c", "Product Manager", "You will own payments, AI, SQL.", published="2026-11-01T00:00:00Z"),
              post("d", "Product Manager", "You will own payments.", published="2026-11-28T00:00:00Z"),
              post("e", "Software Engineer", "You will build payments AI SQL APIs healthcare.")]
        expected = ["c", "d", "a", "b"]  # score desc, then newest first, then id ascending; e is rejected
        for order in (ps, list(reversed(ps))):
            kept = rank([s for s in map(score, order) if s["decision"] == "keep"])
            self.assertEqual([s["id"] for s in kept], expected)


class WrongVersion3_NoTextIsCannotTell(unittest.TestCase):
    def test_empty_text_pm_posting_is_cannot_tell(self):
        s = score(post(20, "Product Manager, Payments", "   "))
        self.assertEqual(s["decision"], "cannot-tell")
        self.assertIn("no posting text", s["reason"])
        out = run_filter([post(20, "Product Manager, Payments", ""), post(21, "Product Manager", PM_TEXT)])
        self.assertEqual([s["id"] for s in out["cannot_tell"]], ["20"])
        self.assertNotIn("20", [s["id"] for s in out["rejected"]])


class WrongVersion4_EntailmentNotRelevance(unittest.TestCase):
    BOILER = ("Stripe is a financial infrastructure platform for businesses; millions of companies use Stripe "
              "to accept payments. You will own the onboarding roadmap for new users. 3+ years of experience.")

    def label(self, cs, cid, topic=None):
        return next(c["label"] for c in cs if c["id"] == cid and (topic is None or c.get("topic") == topic))

    def test_boilerplate_only_topic_is_insufficient(self):
        p = post(30, "Product Manager, Onboarding", self.BOILER)
        s = score(p)
        self.assertIn("payments", s["groups"])          # relevant: it scored a point...
        cs = claims(p, s)
        self.assertEqual(self.label(cs, "C3", "payments"), "insufficient")  # ...but not entailed

    def test_role_sentence_topic_is_supported_with_quote(self):
        p = post(31, "Product Manager, Billing", PM_TEXT)
        cs = claims(p, score(p))
        c3 = next(c for c in cs if c["id"] == "C3" and c["topic"] == "payments")
        self.assertEqual(c3["label"], "supported")
        self.assertIn("payments roadmap", c3["evidence"])


class EvidenceRules(unittest.TestCase):
    def labels(self, text, title="Product Manager, Billing", **kw):
        p = post(40, title, text, **kw)
        return {(c["id"], c.get("topic")): c for c in claims(p, score(p))}

    def test_c1_c2_supported(self):
        c = self.labels(PM_TEXT)
        self.assertEqual(c[("C1", None)]["label"], "supported")
        self.assertEqual(c[("C2", None)]["label"], "supported")

    def test_c4_years(self):
        cases = {"3+ years of product management experience": "supported",
                 "2-4 years of experience": "supported",
                 "5+ years of product management experience": "contradicted",
                 "8+ years of experience in product": "contradicted",
                 "Experience with payments is a plus": "insufficient"}
        for txt, want in cases.items():
            with self.subTest(txt=txt):
                c = self.labels("You will own billing. " + txt)
                self.assertEqual(c[("C4", None)]["label"], want)

    def test_c4_insufficient_says_cannot_tell(self):
        c = self.labels("You will own billing.")
        self.assertIn("I cannot tell", c[("C4", None)]["statement"])

    def test_every_claim_has_label_and_evidence_field(self):
        for c in self.labels(PM_TEXT).values():
            self.assertIn(c["label"], ("supported", "contradicted", "insufficient"))
            self.assertIn("evidence", c)


if __name__ == "__main__":
    unittest.main()


class V12_RulesFromTheAudit(unittest.TestCase):
    """filter-v1.2 (Aditya's decisions after the audit, 2026-11-30). Written before the v1.2 code."""

    def test_added_role_words(self):
        for t in ("Product Management, Research", "Manager, Product Program Management", "Product Engineer, Cyber"):
            with self.subTest(t=t):
                self.assertEqual(score(post(50, t, "You will own AI features."))["role_points"], 3)

    def test_measured_and_rejected_words_stay_out(self):
        for t in ("Talent Program Manager", "GTM Strategy & Operations, Frontier", "Product Designer, Payments"):
            with self.subTest(t=t):
                self.assertEqual(score(post(51, t, "You will own AI features."))["role_points"], 0)


class SecondTestPerWrongVersion(unittest.TestCase):
    """A second, independent test for each FILTER.md wrong version (added after the harness showed 1 each)."""

    def test_wv1_ai_inside_words_and_nosql(self):
        for txt in ("You will maintain our email tooling.", "You will design NoSQL stores.", "You will move at a rapid pace."):
            with self.subTest(txt=txt):
                self.assertEqual(score(post(60, "Product Manager", txt))["topic_points"], 0)

    def test_wv2_higher_score_beats_newer_date(self):
        older_high = post("x", "Product Manager", "You will own payments and AI.", published="2026-01-01T00:00:00Z")
        newer_low = post("y", "Product Manager", "You will own payments.", published="2026-11-29T00:00:00Z")
        self.assertEqual([s["id"] for s in rank([score(newer_low), score(older_high)])], ["x", "y"])

    def test_wv3_no_text_never_counted_as_reject_in_run_filter(self):
        out = run_filter([post(61, "Product Manager", "", us=False, loc="London")])
        self.assertEqual((len(out["cannot_tell"]), len(out["rejected"])), (1, 0))

    def test_wv4_topic_in_benefits_sentence_is_insufficient(self):
        p = post(62, "Product Manager", "You will own onboarding. We offer an AI-powered wellness app as a benefit.")
        c3 = [c for c in claims(p, score(p)) if c["id"] == "C3" and c["topic"] == "ai"]
        self.assertEqual(c3[0]["label"], "insufficient")
