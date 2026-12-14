"""The record check: quote, numbers, and rule 3 (plan Tasks 2 and 3), written before fineprint/text.py
and fineprint/checks.py existed.

Every posting here is SIMULATED, written for the test, and every record is CONSTRUCTED; none is
Claude output. Greenhouse escapes its HTML, so some descriptions are escaped the way it does."""

import json
import unittest
from pathlib import Path

from fineprint import checks, decide, text
from fineprint.checks import FLAG_PREFERRED, FLAG_US_LISTED, check_record, numbers_in, us_place_in
from jobwatch.evidence import plain
from tests.helpers import esc

PASSED = {"ok": True, "reasons": [], "flags": []}

# Rule 3's words since Task 14's recovery (2026-12-14): the student's "nice to have" and its three
# spellings ("Yes, cover them"), beside "preferred".
RULE3_WORDS_NOW = ("preferred", "nice to have", "nice-to-have", "nice to haves", "nice-to-haves")


def posting(description, *, title="Machine Learning Engineer", location="Remote"):
    return {"board": "greenhouse/simulated", "key": "101", "title": title, "location": location,
            "description": description, "captured_at": "2026-12-13T18:00:00Z"}


def record(quote, *, category="experience", strength="required", value=None, source_field="description",
           alternatives=()):
    return {"kind": "record", "category": category, "claim": "One sentence.", "quote": quote,
            "source_field": source_field, "strength": strength, "alternatives": list(alternatives),
            "value": {"years": 3} if value is None else value}


class QuoteTest(unittest.TestCase):
    def test_exact_quote_passes(self):
        sentence = "3+ years of experience in machine learning."
        self.assertEqual(check_record(record(sentence), posting(f"<p>{sentence}</p>")), PASSED)

    def test_one_word_changed_is_refused(self):
        # Deliberate failure case 1: a quote with one word changed.
        result = check_record(record("5+ years of experience in machine learning.", value={"years": 5}),
                              posting("<p>3+ years of experience in machine learning.</p>"))
        self.assertFalse(result["ok"])
        self.assertTrue(result["reasons"][0].startswith("quote not found"), result)
        self.assertEqual(result["flags"], [])

    def test_quote_across_markup_and_entities(self):
        description = "&lt;p&gt;&lt;strong&gt;3+ years&lt;/strong&gt; of experience&amp;nbsp;required&lt;/p&gt;"
        self.assertTrue(check_record(record("3+ years of experience required"), posting(description))["ok"])

    def test_quote_must_be_in_the_named_field(self):
        job = posting("<p>Build models.</p>", title="Machine Learning Engineer, New Grad")
        title = record("Machine Learning Engineer, New Grad", category="education", value={})
        self.assertFalse(check_record(title, job)["ok"])
        self.assertTrue(check_record({**title, "source_field": "title"}, job)["ok"])

    def test_years_must_appear_in_the_quote(self):
        three = posting("<p>3+ years of experience.</p><p>Five years of experience with Go.</p>")
        result = check_record(record("3+ years of experience", value={"years": 5}), three)
        self.assertFalse(result["ok"])
        self.assertTrue(any(reason.startswith("number not in quote") for reason in result["reasons"]), result)
        self.assertTrue(check_record(record("Five years of experience with Go.", value={"years": 5}), three)["ok"])

        path = record("An MS with relevant experience, or a PhD.", category="education", strength="either_or",
                      value={}, alternatives=[{"degree": "MS", "years": 2}, {"degree": "PhD"}])
        result = check_record(path, posting("<p>An MS with relevant experience, or a PhD.</p>"))
        self.assertFalse(result["ok"])
        self.assertTrue(any(reason.startswith("number not in quote") for reason in result["reasons"]), result)

    def test_malformed_record_is_refused_not_raised(self):
        broken = {k: v for k, v in record("3+ years of experience.").items() if k != "quote"}
        result = check_record(broken, posting("<p>3+ years of experience.</p>"))
        self.assertFalse(result["ok"])
        self.assertTrue(any(reason.startswith("malformed:") for reason in result["reasons"]), result)
        abstention = {"kind": "abstain", "category": "experience", "reason": "not stated"}
        self.assertFalse(check_record(abstention, posting("<p>Build models.</p>"))["ok"])


class SentenceTest(unittest.TestCase):
    def test_preferred_in_the_sentence_flags_required(self):
        # Deliberate failure case 2: "5+ years preferred" recorded as required.
        job = posting("<p>5+ years of experience preferred.</p>")
        quote = "5+ years of experience preferred."
        required = check_record(record(quote, value={"years": 5}), job)
        self.assertEqual(required, {"ok": True, "reasons": [], "flags": [FLAG_PREFERRED]})
        preferred = check_record(record(quote, value={"years": 5}, strength="preferred"), job)
        self.assertEqual(preferred["flags"], [])

        # the quote need not hold the word itself: it is enough that its sentence does
        job = posting("<p>Requirements: Bachelor's degree. 5+ years of experience in Python is preferred.</p>")
        self.assertEqual(check_record(record("5+ years of experience in Python", value={"years": 5}), job)["flags"],
                         [FLAG_PREFERRED])

    def test_preferred_in_another_bullet_does_not_flag(self):
        job = posting("<ul><li>3 years of Python experience</li><li>Kubernetes preferred</li></ul>")
        self.assertEqual(check_record(record("3 years of Python experience"), job)["flags"], [])

    def test_preferred_in_another_sentence_does_not_flag(self):
        job = posting(esc("<p>3+ years of Python experience required. Go is preferred.</p>"))
        self.assertEqual(check_record(record("3+ years of Python experience required."), job)["flags"], [])

    def test_a_decimal_point_does_not_end_a_sentence(self):
        job = posting("<p>3 years of experience with Python 3.10 preferred.</p>")
        self.assertEqual(check_record(record("3 years of experience with Python"), job)["flags"], [FLAG_PREFERRED])


class HeadingTest(unittest.TestCase):
    """Rule 3's heading half (plan Task 3), the "Nice to have" version the student chose for Q2. Since
    Task 14's recovery (2026-12-14), rule 3 names "nice to have" and its three spellings as well."""

    BULLET = "<ul><li>5 years of production ML experience</li></ul>"
    QUOTE = "5 years of production ML experience"

    def flags(self, description, strength="required"):
        result = check_record(record(self.QUOTE, value={"years": 5}, strength=strength), posting(description))
        self.assertTrue(result["ok"], result)
        return result["flags"]

    def test_preferred_heading_flags_required(self):
        self.assertEqual(self.flags("<h3>Preferred qualifications</h3>" + self.BULLET), [FLAG_PREFERRED])
        self.assertEqual(self.flags(esc("<h3>Preferred qualifications</h3>" + self.BULLET)), [FLAG_PREFERRED])
        self.assertEqual(self.flags("<h3>Preferred qualifications</h3>" + self.BULLET, "preferred"), [])

    def test_heading_forms(self):
        for heading in ("<p><strong>Preferred qualifications</strong></p>", "<p>Preferred:</p>",
                        "<h2>PREFERRED</h2>", "<p><b>What we'd like to see (preferred):</b></p>"):
            with self.subTest(heading=heading):
                self.assertEqual(self.flags(heading + self.BULLET), [FLAG_PREFERRED])

    def test_nearest_heading_wins(self):
        description = "<h3>Preferred qualifications</h3><ul><li>Kubernetes.</li></ul><h3>Requirements</h3>" + self.BULLET
        self.assertEqual(self.flags(description), [])
        self.assertEqual(self.flags("<h3>Requirements</h3><p>Preferred:</p>" + self.BULLET), [FLAG_PREFERRED])

    EITHER_OR = "<ul><li>An MS with 5 years of experience, or a PhD</li></ul>"

    def either_or(self, description):
        """The record check's result on a CONSTRUCTED either_or education record: [MS + 5 years | PhD]."""
        path = record("An MS with 5 years of experience, or a PhD", category="education", strength="either_or",
                      value={}, alternatives=[{"degree": "MS", "years": 5}, {"degree": "PhD"}])
        result = check_record(path, posting(description))
        self.assertTrue(result["ok"], result)
        return {**path, "flags": result["flags"]}               # stored with its flags, as the loop stores it

    def test_preferred_heading_flags_either_or_too(self):
        # Review fix 4: rule 3 names the wording, not the strength Claude chose, so an either_or record
        # under a preferred heading is a preference too, and never rules Alex out.
        alex = json.loads((Path(__file__).resolve().parents[1] / "persona" / "alex_background.json")
                          .read_text(encoding="utf-8"))["background"]
        flagged = self.either_or("<h3>Preferred qualifications</h3>" + self.EITHER_OR)
        self.assertEqual(flagged["flags"], [FLAG_PREFERRED])
        result = decide.decide({"education": flagged}, alex)
        self.assertEqual(result["outcome"], "worth a look", result)
        self.assertTrue(result["reasons"][0].startswith(
            "education: never rules Alex out (preferred wording recorded as either_or; rule 3)"), result)
        # The same record under a requirements heading has no flag, and every path fails: Alex is ruled out.
        required = self.either_or("<h3>Requirements</h3>" + self.EITHER_OR)
        self.assertEqual(required["flags"], [])
        self.assertEqual(decide.decide({"education": required}, alex)["outcome"], "ruled out")
        # A required record under the preferred heading is flagged as before.
        self.assertEqual(self.flags("<h3>Preferred qualifications</h3>" + self.BULLET), [FLAG_PREFERRED])

    def test_flag_words_fit_either_kind(self):
        # The flag goes on a required or an either_or record (review fix 4) and shows on the gate's page,
        # so its words claim neither strength; the reason line names the record's own.
        self.assertEqual(FLAG_PREFERRED, "preferred wording recorded as a requirement")
        flagged = self.either_or("<h3>Preferred qualifications</h3>" + self.EITHER_OR)
        self.assertEqual(flagged["flags"], ["preferred wording recorded as a requirement"])
        self.assertEqual(self.flags("<h3>Preferred qualifications</h3>" + self.BULLET),
                         ["preferred wording recorded as a requirement"])

    def test_nice_to_have_flags_either_kind(self):
        # Task 14's recovery (2026-12-14) reverses the "Nice to have" version's test: "nice to have" is one of
        # rule 3's words now, so a required or an either_or record under that heading is flagged.
        self.assertEqual(checks.RULE3_WORDS, RULE3_WORDS_NOW)
        self.assertEqual(self.flags("<h3>Nice to have</h3>" + self.BULLET), [FLAG_PREFERRED])
        self.assertEqual(self.either_or("<h3>Nice to have</h3>" + self.EITHER_OR)["flags"], [FLAG_PREFERRED])

    def test_nice_to_have_heading_is_named_by_rule_3(self):
        # Task 14's recovery reverses this test too: the heading the student's premortem expected to slip
        # through (packet/pre-mortem.md) now flags the required record, so it can never rule Alex out.
        description = ("<h3>Minimum qualifications</h3><ul><li>Strong Python and SQL.</li></ul>"
                       "<h3>Nice to have</h3>" + self.BULLET)
        self.assertEqual(self.flags(description), [FLAG_PREFERRED])
        self.assertEqual(self.flags(description, "preferred"), [])

    def test_nice_to_have_spellings(self):
        # The student's answer (2026-12-14, "Yes, cover them"): "nice to have", also written "nice-to-have",
        # "nice to haves" or "nice-to-haves", in the heading above or in the quote's own sentence.
        for heading in ("<h3>Nice-to-have</h3>", "<h3>Nice to haves</h3>", "<h2>NICE-TO-HAVES</h2>",
                        "<p><strong>Nice to have</strong></p>", "<p>Nice-to-have:</p>"):
            with self.subTest(heading=heading):
                self.assertEqual(self.flags(heading + self.BULLET), [FLAG_PREFERRED])
        self.assertEqual(self.flags("<p>It would be nice to have 5 years of production ML experience.</p>"),
                         [FLAG_PREFERRED])
        # Whole words only: other headings, and "nice" alone, add nothing.
        for heading in ("<h3>Must have</h3>", "<h3>Nice extras</h3>", "<h3>Requirements</h3>"):
            with self.subTest(heading=heading):
                self.assertEqual(self.flags(heading + self.BULLET), [])

    def test_what_counts_as_a_heading(self):
        blocks = text.blocks("<h4>About</h4><p>We build things.</p><p><strong>Benefits</strong></p>"
                             "<p>Requirements:</p><p>Here are the nine things that we look for in you:</p>"
                             "<ul><li>Python.</li></ul>")
        self.assertEqual([text.is_heading(block) for block in blocks], [True, False, True, True, False, False])
        self.assertEqual(text.heading_above(blocks, 5), "Requirements:")
        self.assertEqual(text.heading_above(blocks, 1), "About")
        self.assertIsNone(text.heading_above(blocks, 0))


class UnwordedPreferenceTest(unittest.TestCase):
    """The development run's lesson (runs/2026-12-14-dev-2, eval/DEV-1.md): Claude recorded experience
    lines as preferred under headings with none of rule 3's words ("You might thrive in this role if
    you:", "Your background might look something like:"), and decide let those preferences clear Alex
    for L29, L36 and L42. The student's answer (2026-12-14, "Yes, make both"): such a record carries
    FLAG_UNWORDED_PREFERENCE and can never clear Alex. decide compares it as if it were required, and a
    result other than "meets" sends the posting to a person. The headings are SIMULATED, written like
    the development postings' ones; every record is CONSTRUCTED."""

    THRIVE = "<h3>You might thrive in this role if you:</h3>"

    @staticmethod
    def alex():
        return json.loads((Path(__file__).resolve().parents[1] / "persona" / "alex_background.json")
                          .read_text(encoding="utf-8"))["background"]

    def checked(self, heading, *, strength="preferred", years=5):
        """A CONSTRUCTED experience record under the heading, stored with its flags as the loop stores it."""
        quote = f"{years} years of production ML experience"
        made = record(quote, value={"years": years}, strength=strength)
        result = check_record(made, posting(f"{heading}<ul><li>{quote}</li></ul>"))
        self.assertTrue(result["ok"], result)
        return {**made, "flags": result["flags"]}

    def test_flag_words(self):
        self.assertEqual(checks.FLAG_UNWORDED_PREFERENCE, "recorded as preferred without rule 3's wording")

    def test_preferred_without_rule_3_words_is_flagged(self):
        for heading in (self.THRIVE, "<p>Your background might look something like:</p>", "<h3>Requirements</h3>",
                        "<h3>Bonus points</h3>", ""):
            with self.subTest(heading=heading):
                self.assertEqual(self.checked(heading)["flags"], [checks.FLAG_UNWORDED_PREFERENCE])

    def test_rule_3_words_mean_no_flag(self):
        for heading in ("<h3>Preferred qualifications</h3>", "<h3>Nice-to-haves</h3>", "<p>Nice to have:</p>"):
            with self.subTest(heading=heading):
                self.assertEqual(self.checked(heading)["flags"], [])
        made = record("5 years of production ML experience", value={"years": 5}, strength="preferred")
        self.assertEqual(check_record(made, posting("<p>5 years of production ML experience is preferred.</p>")),
                         PASSED)

    def test_only_a_preferred_record_gets_it(self):
        self.assertEqual(self.checked(self.THRIVE, strength="required")["flags"], [])

    def test_a_failed_unworded_preference_sends_the_posting_to_a_person(self):
        # L36's shape: more years than Alex has, even with the co-op. Before this check, decide said worth a look.
        result = decide.decide({"experience": self.checked(self.THRIVE)}, self.alex())
        self.assertEqual(result["outcome"], "needs a person", result)
        self.assertIn(checks.FLAG_UNWORDED_PREFERENCE, result["flags"])
        self.assertTrue(result["reasons"][0].startswith(
            "experience: unclear: recorded as preferred without rule 3's wording, and code's comparison says "
            "does not meet: asks for 5 years"), result)

    def test_a_met_unworded_preference_does_not_need_a_person(self):
        # 2 years is within Alex's 24 months full time: met however it is marked. The flag still shows.
        result = decide.decide({"experience": self.checked(self.THRIVE, years=2)}, self.alex())
        self.assertEqual(result["outcome"], "worth a look", result)
        self.assertIn(checks.FLAG_UNWORDED_PREFERENCE, result["flags"])

    def test_another_category_still_rules_alex_out(self):
        location = {"kind": "record", "category": "location", "claim": "One sentence.", "quote": "Dublin, Ireland",
                    "source_field": "location", "strength": "required", "alternatives": [],
                    "value": {"country": "non-US", "setting": "onsite"}, "flags": []}
        result = decide.decide({"experience": self.checked(self.THRIVE), "location": location}, self.alex())
        self.assertEqual(result["outcome"], "ruled out", result)

    def test_with_rule_3_words_a_preference_still_never_rules_alex_out(self):
        result = decide.decide({"experience": self.checked("<h3>Preferred qualifications</h3>")}, self.alex())
        self.assertEqual(result["outcome"], "worth a look", result)


class UnstatedAmountTest(unittest.TestCase):
    """D2's lesson (runs/2026-12-14-dev-3, eval/DEV-2.md): fp-2 let an experience record stand only with
    a number of years, so Claude abstained on every line asking for experience without one, L06's
    included, and each went to a person. The student's answer (2026-12-14, "Build it"): a kind of
    experience with no amount is recorded without years and compared on its field; an amount without a
    number ("deep", "significant", "strong", "extensive", "proven") is the missing fact, so code flags it
    and the posting goes to a person whatever Claude records. Every posting line here is SIMULATED and
    every record CONSTRUCTED."""

    @staticmethod
    def alex():
        return json.loads((Path(__file__).resolve().parents[1] / "persona" / "alex_background.json")
                          .read_text(encoding="utf-8"))["background"]

    def checked(self, quote, value=None, *, strength="required", category="experience", alternatives=()):
        """A CONSTRUCTED record of the quote, checked against a posting that holds it, stored with its flags."""
        if value is None:
            value = {} if strength == "either_or" else {"field": "machine learning"}
        made = record(quote, category=category, strength=strength, value=value, alternatives=alternatives)
        result = check_record(made, posting(f"<ul><li>{quote}</li></ul>"))
        self.assertTrue(result["ok"], result)
        return {**made, "flags": result["flags"]}

    def test_flag_and_words(self):
        self.assertEqual(checks.FLAG_UNSTATED_AMOUNT, "asks for an amount of experience without a number")
        self.assertEqual(checks.AMOUNT_WORDS, ("deep", "significant", "strong", "extensive", "proven"))

    def test_an_amount_without_a_number_is_flagged(self):
        for quote in ("Deep experience with machine learning systems.", "Significant experience in machine learning.",
                      "Strong machine learning experience.", "Extensive experience in machine learning.",
                      "Proven experience shipping machine learning products."):
            with self.subTest(quote=quote):
                self.assertEqual(self.checked(quote)["flags"], [checks.FLAG_UNSTATED_AMOUNT])

    def test_a_kind_without_an_amount_is_not_flagged(self):
        quote = "Experience building large-scale backend systems or infrastructure."       # L06's kind of line
        self.assertEqual(self.checked(quote, {"field": "large-scale backend systems or infrastructure"})["flags"], [])

    def test_a_number_settles_the_amount(self):
        quote = "5+ years of deep experience in machine learning."
        self.assertEqual(self.checked(quote, {"years": 5, "field": "machine learning"})["flags"], [])

    def test_deep_learning_names_a_technique_not_an_amount(self):
        for quote in ("Experience with deep learning frameworks.", "Experience training deep neural networks.",
                      "Experience with deep reinforcement learning."):
            with self.subTest(quote=quote):
                self.assertEqual(self.checked(quote)["flags"], [])

    def test_either_or_with_a_field_only_path_is_flagged(self):
        quote = "Deep expertise in machine learning, or 5+ years of software engineering experience."
        paths = [{"field": "machine learning"}, {"years": 5, "field": "software engineering"}]
        self.assertEqual(self.checked(quote, strength="either_or", alternatives=paths)["flags"],
                         [checks.FLAG_UNSTATED_AMOUNT])
        quote = "5+ years of deep experience, or a PhD in a strong quantitative field."
        paths = [{"years": 5}, {"degree": "PhD"}]
        self.assertEqual(self.checked(quote, strength="either_or", alternatives=paths)["flags"], [])

    def test_only_experience_records_get_it(self):
        quote = "A strong background in Computer Science, with a BS degree."
        self.assertEqual(self.checked(quote, {"degree": "BS", "field": "Computer Science"}, category="education")
                         ["flags"], [])

    def test_an_unstated_amount_sends_the_posting_to_a_person(self):
        # The field is Alex's, so without the flag code would say meets: the amount is the missing fact.
        result = decide.decide({"experience": self.checked("Deep experience with machine learning systems.")},
                               self.alex())
        self.assertEqual(result["outcome"], "needs a person", result)
        self.assertIn(checks.FLAG_UNSTATED_AMOUNT, result["flags"])
        self.assertTrue(result["reasons"][0].startswith(
            "experience: unclear: asks for an amount of experience without a number"), result)
        self.assertIn("(rule 9)", result["reasons"][0])

    def test_a_worded_preference_with_an_amount_still_never_rules_alex_out(self):
        quote = "Preferred: deep experience with machine learning systems."
        result = decide.decide({"experience": self.checked(quote, strength="preferred")}, self.alex())
        self.assertEqual(result["outcome"], "worth a look", result)

    def test_another_category_still_rules_alex_out(self):
        location = {"kind": "record", "category": "location", "claim": "One sentence.", "quote": "Dublin, Ireland",
                    "source_field": "location", "strength": "required", "alternatives": [],
                    "value": {"country": "non-US", "setting": "onsite"}, "flags": []}
        flagged = self.checked("Deep experience with machine learning systems.")
        result = decide.decide({"experience": flagged, "location": location}, self.alex())
        self.assertEqual(result["outcome"], "ruled out", result)


class LocationTest(unittest.TestCase):
    def test_non_us_record_with_a_us_place_in_the_location_field_flags(self):
        london = record("London, UK", category="location", value={"country": "non-US", "setting": None},
                        source_field="location")
        both = posting("<p>Build models.</p>", location="San Francisco, CA; London, UK")
        self.assertEqual(check_record(london, both), {"ok": True, "reasons": [], "flags": [FLAG_US_LISTED]})
        only_london = posting("<p>Build models.</p>", location="London, UK")
        self.assertEqual(check_record(london, only_london), PASSED)

    def test_us_place_in(self):
        for place in ("San Francisco, CA; London, UK", "Remote - US", "Remote (USA)", "U.S. remote",
                      "United States", "Austin, TX", "New York,NY", "Washington, DC"):
            with self.subTest(place=place):
                self.assertTrue(us_place_in(place))
        for place in ("London, UK", "Toronto, ON", "Remote", "Paris, France", "remote, us", "Campus", "", None):
            with self.subTest(place=place):
                self.assertFalse(us_place_in(place))


class NumbersTest(unittest.TestCase):
    def test_numbers_in(self):
        self.assertEqual(numbers_in("3+ years, or 2.5 with a PhD"), {3.0, 2.5})
        self.assertEqual(numbers_in("Five to seven years; twenty people"), {5.0, 7.0, 20.0})
        self.assertEqual(numbers_in("no numbers at all, someone"), set())
        self.assertEqual(checks.RULE3_WORDS, RULE3_WORDS_NOW)


class TextTest(unittest.TestCase):
    def test_blocks_one_per_element_and_line(self):
        markup = esc("<h3>Requirements</h3><ul><li>Python</li><li><strong>Go</strong></li></ul><p>one<br>two</p>"
                     "<div>Intro <p>inner</p> tail</div><p><b>All</b> <strong>bold</strong></p>")
        self.assertEqual(text.blocks(markup), [
            text.Block("Requirements", "h3", False), text.Block("Python", "li", False),
            text.Block("Go", "li", True), text.Block("one", "p", False), text.Block("two", "p", False),
            text.Block("Intro", "div", False), text.Block("inner", "p", False), text.Block("tail", "div", False),
            text.Block("All bold", "p", True)])

    def test_blocks_join_to_the_text_the_quote_check_reads(self):
        for markup in ("&lt;p&gt;&lt;strong&gt;3+&lt;/strong&gt;years&amp;nbsp;of work&lt;/p&gt;",
                       "<ul><li>A &amp;amp; B</li><li>C<br/>D</li></ul>plain tail",
                       "No markup at all.", ""):
            with self.subTest(markup=markup):
                self.assertEqual(" ".join(block.text for block in text.blocks(markup)), plain(markup))

    def test_find_block_and_sentence_of(self):
        blocks = text.blocks("<p>About us.</p><ul><li>We value care. 3+ years required. Go preferred.</li></ul>")
        self.assertEqual(text.find_block(blocks, "3+ years   required"), 1)
        self.assertIsNone(text.find_block(blocks, "5+ years required"))
        self.assertEqual(text.sentence_of(blocks[1].text, "3+ years required"), "3+ years required.")
        self.assertEqual(text.sentence_of(blocks[1].text, "Go preferred."), "Go preferred.")
        self.assertEqual(text.sentence_of("No full stop here", "full stop"), "No full stop here")


if __name__ == "__main__":
    unittest.main()
