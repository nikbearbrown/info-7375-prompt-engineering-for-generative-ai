"""The quote producer (agent/quotes.py) and its round trip through the separate checks.

Every posting here is constructed, built into a constructed board body and read through the
adapters, as S1's responses are. None comes from a saved board response.
"""

import json
import unittest

import support  # noqa: F401  (puts the project folder on sys.path)

from agent import checks as C
from agent.adapters import ashby, greenhouse
from agent.quotes import NOT_STATED, own_fields, produce, sentences


def escaped(html_text):
    return html_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def gh(content, title="Constructed Product Manager", location="New York, NY"):
    raw = json.dumps({"jobs": [{"id": 1, "title": title, "location": {"name": location},
                                "content": escaped(content)}]}).encode()
    return raw, greenhouse(raw)[0]


def ash(text, title="Constructed Product Manager", extra=None):
    job = {"id": "a1", "title": title, "location": "New York, New York", "descriptionPlain": text, **(extra or {})}
    raw = json.dumps({"jobs": [job]}).encode()
    return raw, ashby(raw)[0]


def split(text):
    return [text[a:b] for a, b in sentences(text)]


class SentenceRuleTests(unittest.TestCase):
    def test_full_stops_question_and_exclamation_marks(self):
        self.assertEqual(split("One here. Two there! Three? Four"), ["One here.", "Two there!", "Three?", "Four"])

    def test_a_lowercase_next_word_is_not_a_boundary(self):
        self.assertEqual(split("Pay is 5 p.m. daily. Next"), ["Pay is 5 p.m. daily.", "Next"])

    def test_abbreviations_never_end_a_sentence(self):
        text = "Must be authorized to work in the U.S. Without sponsorship (e.g. Visa) we hire. Next one."
        self.assertEqual(split(text), ["Must be authorized to work in the U.S. Without sponsorship (e.g. Visa) we hire.",
                                       "Next one."])
        self.assertEqual(split("Reports to the Sr. Director. Fine."), ["Reports to the Sr. Director.", "Fine."])

    def test_decimals_never_split(self):
        self.assertEqual(split("Base pay is $120.50 an hour. More."), ["Base pay is $120.50 an hour.", "More."])

    def test_closing_quotes_and_brackets_stay_with_their_sentence(self):
        self.assertEqual(split('He said "no sponsorship." Then (as noted.) Done'),
                         ['He said "no sponsorship."', "Then (as noted.)", "Done"])

    def test_no_boundary_is_invented_where_a_bullet_became_a_space(self):
        _, posting = gh("<ul><li>Salary range $150,000 - $190,000</li><li>Health benefits</li></ul><p>Apply now.</p>")
        text = own_fields(posting)["text"]
        self.assertEqual(split(text), ["Salary range $150,000 - $190,000 Health benefits Apply now."])


class ProducerTests(unittest.TestCase):
    def test_whole_sentences_with_offsets_into_the_cleaned_field(self):
        _, posting = gh("<p>We build things. The base pay range is $150,000 - $190,000 per year. "
                        "Applicants must be authorized to work in the US without sponsorship.</p>")
        made = produce(posting)
        text = own_fields(posting)["text"]
        [pay] = made["pay"]
        [auth] = made["work_authorization"]
        self.assertEqual(pay["sentence"], "The base pay range is $150,000 - $190,000 per year.")
        self.assertEqual(auth["sentence"], "Applicants must be authorized to work in the US without sponsorship.")
        for quote in (pay, auth):
            self.assertEqual(text[quote["start"]:quote["end"]], quote["sentence"])
            self.assertEqual(quote["field"], "text")
        self.assertEqual(auth["phrases"], ["sponsor", "authorized to work"])

    def test_not_stated_when_no_phrase_appears(self):
        _, posting = ash("A constructed role. We value curiosity.")
        self.assertEqual(produce(posting), {"pay": NOT_STATED, "work_authorization": NOT_STATED})

    def test_phrases_are_case_insensitive_and_sponsor_in_any_form(self):
        _, posting = ash("SALARY: competitive. We are unable to offer visa Sponsoring at this time.")
        made = produce(posting)
        self.assertEqual([q["sentence"] for q in made["pay"]], ["SALARY: competitive."])
        self.assertEqual(made["work_authorization"][0]["phrases"], ["sponsor", "visa"])

    def test_the_title_and_location_are_whole_field_quotes(self):
        _, posting = ash("No pay here.", title="Product Manager, Visa Partnerships")
        [quote] = produce(posting)["work_authorization"]
        self.assertEqual((quote["field"], quote["start"], quote["sentence"]), ("title", 0, "Product Manager, Visa Partnerships"))

    def test_a_long_quote_is_never_truncated(self):
        bullets = "".join(f"<li>Benefit number {n}</li>" for n in range(60))
        _, posting = gh(f"<ul><li>Compensation range $100,000 to $120,000</li>{bullets}<li>without sponsorship</li></ul>")
        made = produce(posting)
        [pay] = made["pay"]
        self.assertTrue(pay["sentence"].endswith("without sponsorship"))
        self.assertEqual(made["work_authorization"][0]["sentence"], pay["sentence"])

    def test_ashby_compensation_field_is_never_quoted(self):
        _, posting = ash("A constructed role.", extra={"compensation": {"summary": "Salary $150K"}})
        self.assertEqual(produce(posting)["pay"], NOT_STATED)


class RoundTripTests(unittest.TestCase):
    """The producer's quotes, checked by the separate code in agent/checks.py."""

    TEXT = ("<p>Constructed role.</p><p>The base pay range is $150,000 - $190,000 per year.</p>"
            "<p>We do not offer visa sponsorship.</p>")

    def test_greenhouse_quotes_are_found_at_their_offsets(self):
        raw, posting = gh(self.TEXT)
        made = produce(posting)
        pay = C.check_quotes("greenhouse:stripe", raw, "1", "pay", made["pay"], printed="$150,000 - $190,000")
        self.assertEqual(pay.label, C.SUPPORTED)
        auth = C.check_quotes("greenhouse:stripe", raw, "1", "work_authorization", made["work_authorization"])
        self.assertEqual(auth.label, C.SUPPORTED)

    def test_ashby_quotes_are_found_at_their_offsets(self):
        raw, posting = ash("Constructed role.\n\nSalary range: $120,000 - $140,000.  Visa sponsorship is available.")
        made = produce(posting)
        self.assertEqual(C.check_quotes("ashby:notion", raw, "a1", "pay", made["pay"]).label, C.SUPPORTED)

    def test_a_shifted_offset_is_contradicted(self):
        raw, posting = gh(self.TEXT)
        [quote] = produce(posting)["pay"]
        shifted = {**quote, "start": quote["start"] + 1, "end": quote["end"] + 1}
        result = C.check_quotes("greenhouse:stripe", raw, "1", "pay", [shifted])
        self.assertEqual(result.label, C.CONTRADICTED)
        self.assertIn("recorded offsets", result.detail)

    def test_a_quote_carried_from_another_posting_is_contradicted(self):
        raw_other, other = gh("<p>The base pay range is $90,000 - $99,000 per year.</p>")
        raw, _ = gh(self.TEXT)
        result = C.check_quotes("greenhouse:stripe", raw, "1", "pay", produce(other)["pay"])
        self.assertEqual(result.label, C.CONTRADICTED)

    def test_the_producers_not_stated_is_overturned_by_the_wider_search(self):
        raw, posting = gh("<p>Constructed role paying $95 per hour. US citizens only.</p>")
        made = produce(posting)
        self.assertEqual(made, {"pay": NOT_STATED, "work_authorization": NOT_STATED})
        self.assertEqual(C.check_quotes("greenhouse:stripe", raw, "1", "pay", NOT_STATED).label, C.INSUFFICIENT)
        self.assertEqual(C.check_quotes("greenhouse:stripe", raw, "1", "work_authorization", NOT_STATED).label,
                         C.INSUFFICIENT)


if __name__ == "__main__":
    unittest.main()
