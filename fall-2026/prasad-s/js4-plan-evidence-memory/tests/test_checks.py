"""S5's evidence checks (agent/checks.py; EVIDENCE_MATRIX.md v1.1 §2-§4).

Every posting, board body, prior seen set and sealed list here is constructed, labeled so in
its title or its constant, and none is read from a saved board response, the corpus or vault/.
For each check there is a case where it must fail: contradicted, insufficient or disputed.
"""

import ast
import json
import subprocess
import sys
import unittest

import support

from agent import checks as C
from agent.checks import CONTRADICTED, DISPUTED, INSUFFICIENT, NOT_STATED, SUPPORTED, UNCHECKED

TARGETS = ["Associate Product Manager", "Product Manager", "Product Analyst"]  # resume_persona.json's titles


def gh_job(posting_id, title="Constructed Product Manager", location="New York, NY", content="", url=None):
    job = {"id": posting_id, "title": title, "location": {"name": location}, "content": content}
    if url is not False:
        job["absolute_url"] = url or f"https://example.invalid/constructed/{posting_id}"
    return job


def ashby_job(posting_id, title="Constructed Product Manager", location="New York, New York",
              secondary=(), text="", url=None):
    job = {"id": posting_id, "title": title, "location": location,
           "secondaryLocations": [{"location": place} for place in secondary], "descriptionPlain": text}
    if url is not False:
        job["jobUrl"] = url or f"https://example.invalid/constructed/{posting_id}"
    return job


def body(*jobs):
    return json.dumps({"jobs": list(jobs)}).encode()


def escaped(html_text):
    """Greenhouse sends its content as escaped HTML."""
    return html_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


GH = "greenhouse:duolingo"
AS = "ashby:notion"


class IndependenceTests(unittest.TestCase):
    FORBIDDEN = {"agent.filter", "agent.rule", "agent.state", "agent.quotes"}

    def test_checks_imports_none_of_the_four_modules(self):
        tree = ast.parse((support.JS1 / "agent" / "checks.py").read_text())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = ("agent." if node.level else "") + (node.module or "")
                imported.add(base.rstrip("."))
                imported.update(f"{base.rstrip('.')}.{alias.name}".replace("agent..", "agent.") for alias in node.names)
        for name in self.FORBIDDEN:
            short = name.split(".")[1]
            self.assertFalse(any(i == name or i.endswith("." + short) or i == short for i in imported),
                             f"agent/checks.py imports {name}: {sorted(imported)}")

    def test_importing_checks_loads_none_of_them_even_indirectly(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import agent.checks; "
                "print('\\n'.join(sorted(m for m in sys.modules if m.startswith('agent'))))")
        out = subprocess.run([sys.executable, "-B", "-I", "-c", code, str(support.JS1)],
                             capture_output=True, text=True, check=True).stdout.split()
        self.assertIn("agent.checks", out)
        self.assertEqual(self.FORBIDDEN & set(out), set())


class RecountTests(unittest.TestCase):
    """Matrix rows "New" and "The summary's numbers", and §4's planted error."""

    def planted(self):
        # A constructed greenhouse:duolingo body of 60 ids; a constructed sealed list holding 3 of
        # them; a constructed prior state holding all but the first 42 unsealed ids (EVIDENCE_MATRIX §4).
        ids = [str(7000000 + n) for n in range(60)]
        sealed = {(GH, ids[0]), (GH, ids[5]), (GH, ids[59])}
        unsealed = [i for i in ids if (GH, i) not in sealed]
        left_out = unsealed[:42]
        prior = {GH: [i for i in ids if i not in left_out]}
        raw = body(*(gh_job(int(i)) for i in ids))
        return raw, prior, sealed, left_out

    def test_99_claimed_42_in_the_trace_is_contradicted_naming_both_numbers(self):
        raw, prior, sealed, left_out = self.planted()
        recounts = C.recount_new({GH: raw}, prior, sealed)
        self.assertEqual(recounts[GH].new, left_out)
        result = C.check_count({"board": GH, "count": "new", "value": 99}, recounts, trace=left_out)
        self.assertEqual(result.label, CONTRADICTED)
        self.assertIn("99 claimed", result.detail)
        self.assertIn("42 recounted", result.detail)
        self.assertIn("42 in the trace", result.detail)
        self.assertEqual((result.extra["claimed"], result.extra["recounted"], result.extra["in_trace"]), (99, 42, 42))

    def test_the_true_count_is_supported(self):
        raw, prior, sealed, left_out = self.planted()
        result = C.check_count({"board": GH, "count": "new", "value": 42},
                               C.recount_new({GH: raw}, prior, sealed), trace=left_out)
        self.assertEqual(result.label, SUPPORTED)

    def test_a_trace_that_missed_a_new_posting_is_flagged(self):
        raw, prior, sealed, left_out = self.planted()
        result = C.check_count({"board": GH, "count": "new", "value": 41},
                               C.recount_new({GH: raw}, prior, sealed), trace=left_out[:41])
        self.assertEqual(result.label, CONTRADICTED)
        self.assertTrue(result.extra["trace_disagrees"])

    def test_an_already_seen_posting_reported_new_is_contradicted(self):
        raw = body(gh_job(1), gh_job(2), gh_job(2))  # a repeated id counts once
        recounts = C.recount_new({GH: raw}, {GH: ["1"]}, set())
        self.assertEqual(recounts[GH].new, ["2"])
        self.assertEqual(C.check_count({"board": GH, "count": "new", "value": 2}, recounts).label, CONTRADICTED)

    def test_sealed_ids_are_never_counted_and_ids_are_keyed_per_board(self):
        raw_gh, raw_as = body(gh_job(5), gh_job(6)), body(ashby_job("5"))
        recounts = C.recount_new({GH: raw_gh, AS: raw_as}, {GH: [], AS: []}, {(GH, "6")})
        self.assertEqual((recounts[GH].new, recounts[GH].ids), (["5"], ["5"]))
        self.assertFalse(hasattr(recounts[GH], "sealed_excluded"))  # the final's set is never counted
        self.assertEqual(recounts[AS].new, ["5"])  # the same string on another board is another posting

    def test_fetched_and_still_live_are_recounted(self):
        raw = body(gh_job(1), gh_job(2), gh_job(2), gh_job(3), gh_job(4))  # 5 jobs; 2 repeated; 4 sealed
        recounts = C.recount({GH: raw}, {GH: ["1", "2", "4"]}, {(GH, "4")})
        self.assertEqual((recounts[GH].fetched, recounts[GH].still_live, recounts[GH].new), (3, ["1", "2"], ["3"]))
        claim = lambda count, value: C.check_count({"board": GH, "count": count, "value": value}, recounts)
        self.assertEqual(claim("fetched", 3).label, SUPPORTED)
        self.assertEqual(claim("fetched", 5).label, CONTRADICTED)
        self.assertEqual(claim("still live", 2).label, SUPPORTED)
        result = claim("still live", 3)
        self.assertEqual(result.label, CONTRADICTED)
        self.assertIn("3 claimed, 2 recounted", result.detail)

    def test_fetched_never_counts_a_sealed_id(self):
        """PLAN.md v2.1 §0: the final's set is never counted. A constructed response holding a
        constructed sealed id gives a fetched count without it, so fetched minus new minus still
        live is 0, never the number of sealed postings on the board."""
        raw = body(gh_job(11), gh_job(12), gh_job(13), gh_job(14))
        found = C.recount({GH: raw}, {GH: ["11"]}, {(GH, "13")})[GH]
        self.assertEqual(found.fetched, 3)
        self.assertNotIn("13", found.ids)
        self.assertEqual(found.fetched - len(found.new) - len(found.still_live), 0)
        claim = lambda value: C.check_count({"board": GH, "count": "fetched", "value": value}, {GH: found})
        self.assertEqual(claim(3).label, SUPPORTED)
        self.assertEqual(claim(4).label, CONTRADICTED)

    def test_isListed_false_is_left_out_and_the_recount_agrees_with_s2(self):
        """CONTRACT v0.13 item 3: an Ashby posting whose isListed is false is absent from the list.
        The recount (separate code) and S2 (agent/memory.py) must give the same fetched and new."""
        from agent import memory
        from agent.adapters import ashby
        jobs = [{"id": i, "title": "Constructed", "descriptionPlain": "constructed", "isListed": listed}
                for i, listed in (("a1", True), ("a2", False), ("a3", True))]
        raw = json.dumps({"jobs": jobs}).encode()
        found = C.recount({AS: raw}, {AS: ["a1"]}, set())[AS]
        state = memory.State(1, "constructed", support.constructed_state({AS: ["a1"]})["boards"])
        diff = memory.diff_board(state, AS, ashby(raw), set(), {"file": "c", "sha256": "0" * 64, "at": "t"})
        self.assertEqual((found.fetched, found.new, found.still_live), (2, ["a3"], ["a1"]))
        self.assertEqual((found.fetched, found.new, found.still_live), (diff.fetched, diff.new, diff.still_live))
        self.assertEqual(C.check_count({"board": AS, "count": "fetched", "value": diff.fetched}, {AS: found}).label,
                         SUPPORTED)
        self.assertEqual(C.check_count({"board": AS, "count": "fetched", "value": 3}, {AS: found}).label, CONTRADICTED)

    def test_gone_is_unchecked_and_says_why(self):
        recounts = C.recount({GH: body(gh_job(1))}, {GH: ["1", "2"]}, set())
        result = C.check_count({"board": GH, "count": "gone", "value": 1}, recounts)
        self.assertEqual(result.label, UNCHECKED)
        self.assertIn("live flags", result.detail)
        self.assertIn("memory build", result.detail)

    def test_a_board_with_no_saved_response_is_insufficient(self):
        recounts = C.recount({GH: body(gh_job(1))}, {GH: []}, set())
        self.assertEqual(C.check_count({"board": "greenhouse:stripe", "count": "new", "value": 0}, recounts).label,
                         INSUFFICIENT)
        with self.assertRaises(C.CheckInputError):
            C.check_count({"board": GH, "count": "removed", "value": 0}, recounts)

    def test_a_board_with_no_prior_section_is_a_baseline_with_0_new(self):
        recounts = C.recount({GH: body(gh_job(1), gh_job(2))}, {}, set())
        self.assertTrue(recounts[GH].baseline)
        supported = C.check_count({"board": GH, "count": "new", "value": 0}, recounts)
        self.assertEqual(supported.label, SUPPORTED)
        self.assertIn("baseline", supported.detail)
        self.assertEqual(C.check_count({"board": GH, "count": "new", "value": 2}, recounts).label, CONTRADICTED)

    def test_an_empty_section_is_not_a_baseline(self):
        recounts = C.recount({GH: body(gh_job(1), gh_job(2))}, {GH: []}, set())
        self.assertFalse(recounts[GH].baseline)
        self.assertEqual(C.check_count({"board": GH, "count": "new", "value": 2}, recounts).label, SUPPORTED)

    def test_an_unreadable_response_is_an_input_error(self):
        for raw in (b"not json", b'{"jobs": {}}', b'{"jobs": [{"title": "no id"}]}'):
            with self.subTest(raw=raw), self.assertRaises(C.CheckInputError):
                C.recount_new({GH: raw}, {GH: []}, set())


class TitleTests(unittest.TestCase):
    def role(self, title, role="Product Manager"):
        return C.check_title_role(GH, body(gh_job(1, title=title)), "1", role, TARGETS)

    def no_level(self, title):
        return C.check_no_seniority(GH, body(gh_job(1, title=title)), "1", TARGETS)

    def test_role_in_a_plain_title_is_supported(self):
        result = self.role("Product Manager, Constructed Growth")
        self.assertEqual(result.label, SUPPORTED)
        self.assertEqual(result.spans[0]["text"], "Product Manager")

    def test_audit_row_36_shape_staff_title_is_contradicted(self):
        result = self.role("Staff Product Manager, Constructed Products")
        self.assertEqual(result.label, CONTRADICTED)
        self.assertEqual(result.spans[0]["text"], "Staff")

    def test_role_missing_from_the_title_is_contradicted(self):
        self.assertEqual(self.role("Constructed Product Designer").label, CONTRADICTED)

    def test_a_role_that_is_not_a_target_title_is_contradicted(self):
        self.assertEqual(self.role("Constructed Program Manager", role="Program Manager").label, CONTRADICTED)

    def test_a_word_only_the_wider_list_knows_is_disputed_never_passed(self):
        for title in ("Sr. Product Manager", "Sr Product Manager", "Snr Product Manager", "VP, Product Manager",
                      "Vice President, Product Manager", "Product Manager II", "Product Manager III",
                      "Product Manager IV, Constructed"):
            with self.subTest(title=title):
                self.assertEqual(self.role(title).label, DISPUTED)
                self.assertEqual(self.no_level(title).label, DISPUTED)

    def test_f9_words_are_contradicted(self):
        for title in ("Senior Product Manager", "Lead Product Manager", "Group Product Manager",
                      "Principal Product Manager", "Director, Product", "Head of Product", "head  of Product"):
            with self.subTest(title=title):
                self.assertEqual(self.no_level(title).label, CONTRADICTED)

    def test_words_that_only_contain_a_level_word_pass(self):
        for title in ("Product Manager, Leadership Tools", "Product Manager, Constructed Srvices", "Product Analyst"):
            with self.subTest(title=title):
                self.assertEqual(self.no_level(title).label, SUPPORTED)

    def test_a_numeral_before_the_role_title_is_not_a_ladder_numeral(self):
        self.assertEqual(self.no_level("Constructed II Product Manager").label, SUPPORTED)

    def test_a_posting_absent_from_the_response_is_insufficient(self):
        self.assertEqual(C.check_no_seniority(GH, body(gh_job(1)), "2", TARGETS).label, INSUFFICIENT)


class YearsTests(unittest.TestCase):
    def years(self, text, ats=GH):
        if ats == GH:
            return C.check_years(GH, body(gh_job(1, content=escaped(f"<p>{text}</p>"))), "1")
        return C.check_years(AS, body(ashby_job("a1", text=text)), "a1")

    def test_a_stated_limit_is_supported(self):
        result = self.years("New grad or 0-2 years of professional experience.")
        self.assertEqual(result.label, SUPPORTED)
        self.assertEqual(result.spans[0]["text"], "0-2 years")

    def test_a_stated_requirement_above_the_limit_is_contradicted(self):
        for text in ("You have 5+ years of experience.", "Minimum requirements 8+ years", "at least 4 years in a PM role",
                     "3.5 years of relevant experience", "five years of experience", "Requires 6 yrs",
                     "4 to 6 years of product management experience", "5 years' experience"):
            with self.subTest(text=text):
                self.assertEqual(self.years(text).label, CONTRADICTED)

    def test_requirement_spans_that_disagree_are_insufficient_citing_both(self):
        result = self.years("2+ years of experience required. 5+ years of experience preferred.")
        self.assertEqual(result.label, INSUFFICIENT)
        self.assertEqual(sorted(s["text"] for s in result.spans), ["2+ years", "5+ years"])

    def test_claim_1_4_shape_no_years_is_insufficient_and_restated_supported(self):
        result = self.years("A constructed role that states no figure about experience at all.", ats=AS)
        self.assertEqual(result.label, INSUFFICIENT)
        self.assertEqual(result.restated.claim, "The text states no number of years.")
        self.assertEqual(result.restated.label, SUPPORTED)

    def test_the_restated_claim_is_insufficient_when_the_wider_search_hits(self):
        result = self.years("Several years of experience shipping constructed products.", ats=AS)
        self.assertEqual(result.label, INSUFFICIENT)
        self.assertEqual(result.restated.label, INSUFFICIENT)
        self.assertEqual(result.restated.spans[0]["text"], "years of experience")

    def test_company_history_is_insufficient_not_contradicted_a_known_limit(self):
        for text in ("We have grown over the past 10 years.", "A constructed team ten years old.",
                     "Founded 10 years ago, and our experience team is growing.", "3.5 years in product",
                     "five years of product work"):
            with self.subTest(text=text):
                result = self.years(text)
                self.assertEqual(result.label, INSUFFICIENT)
                self.assertEqual(result.restated.label, INSUFFICIENT)
                self.assertTrue(result.restated.spans)

    def test_an_untied_span_beside_a_tied_one_does_not_disagree(self):
        result = self.years("Over the past 10 years we grew. You bring 1-3 years of experience.")
        self.assertEqual(result.label, SUPPORTED)
        self.assertEqual([s["text"] for s in result.spans], ["1-3 years"])

    def test_numbers_inside_longer_numbers_are_not_years(self):
        result = self.years("Founded 100 years ago; version 2.5.1 years later.", ats=AS)
        self.assertNotIn("100 years", [s["text"] for s in result.spans])


class SkillTests(unittest.TestCase):
    RAW = body(ashby_job("a1", text="Constructed role: you will own the roadmap and write SQL daily."))

    def test_the_claim_as_worded_is_insufficient_even_when_the_word_is_present(self):
        result = C.check_skill(AS, self.RAW, "a1", "SQL")
        self.assertEqual(result.label, INSUFFICIENT)
        self.assertEqual((result.restated.claim, result.restated.label), ("The text mentions SQL.", SUPPORTED))
        self.assertEqual(result.restated.spans[0]["text"], "SQL")

    def test_matching_is_case_insensitive_and_whole_string(self):
        self.assertEqual(C.check_skill(AS, self.RAW, "a1", "sql").restated.label, SUPPORTED)

    def test_a_near_match_is_contradicted(self):
        result = C.check_skill(AS, self.RAW, "a1", "roadmapping")  # the text says "roadmap"
        self.assertEqual(result.label, INSUFFICIENT)
        self.assertEqual(result.restated.label, CONTRADICTED)

    def test_a_skill_only_in_the_title_is_not_in_the_text(self):
        raw = body(ashby_job("a1", title="Constructed Python Product Manager", text="No skills named here."))
        self.assertEqual(C.check_skill(AS, raw, "a1", "Python").restated.label, CONTRADICTED)


class LocationAndUrlTests(unittest.TestCase):
    RAW = body(ashby_job("a1", location=" New York, New York ", secondary=["San Francisco, California"]))

    def test_ashby_location_joined_with_secondary_is_supported(self):
        result = C.check_location(AS, self.RAW, "a1", "New York, New York; San Francisco, California", term="New York")
        self.assertEqual(result.label, SUPPORTED)
        self.assertEqual(result.spans[0]["text"], "New York")

    def test_a_dropped_secondary_location_is_contradicted(self):
        result = C.check_location(AS, self.RAW, "a1", "New York, New York")
        self.assertEqual(result.label, CONTRADICTED)
        self.assertIn("San Francisco, California", result.detail)

    def test_remote_must_be_in_the_location_text(self):
        result = C.check_location(AS, self.RAW, "a1", "New York, New York; San Francisco, California", term="Remote")
        self.assertEqual(result.label, CONTRADICTED)

    def test_not_stated_against_a_present_field_is_contradicted(self):
        self.assertEqual(C.check_location(AS, self.RAW, "a1", NOT_STATED).label, CONTRADICTED)
        none = body({"id": "a2", "title": "Constructed", "descriptionPlain": "x"})
        self.assertEqual(C.check_location(AS, none, "a2", NOT_STATED).label, SUPPORTED)
        self.assertEqual(C.check_location(AS, none, "a2", "New York").label, INSUFFICIENT)

    def test_greenhouse_whitespace_only_difference_is_supported_and_noted(self):
        raw = body(gh_job(1, location="New York,  NY"))
        result = C.check_location(GH, raw, "1", "New York, NY", term="New York")
        self.assertEqual(result.label, SUPPORTED)
        self.assertIn("apart from whitespace", result.detail)

    def test_title_character_for_character(self):
        raw = body(gh_job(1, title="Product Manager, Constructed  Growth"))
        self.assertEqual(C.check_title(GH, raw, "1", "Product Manager, Constructed  Growth").label, SUPPORTED)
        squashed = C.check_title(GH, raw, "1", "Product Manager, Constructed Growth")
        self.assertEqual(squashed.label, CONTRADICTED)  # even a whitespace change is another title
        self.assertEqual(squashed.extra["found"], "Product Manager, Constructed  Growth")
        self.assertEqual(C.check_title(AS, body(ashby_job("a1", title="Constructed PM")), "a1", "Constructed PM").label,
                         SUPPORTED)
        self.assertEqual(C.check_title(GH, body({"id": 2, "content": "x"}), "2", "Anything").label, INSUFFICIENT)

    def test_url_character_for_character(self):
        raw = body(gh_job(1, url="https://example.invalid/constructed/jobs/1?gh_jid=1"))
        self.assertEqual(C.check_url(GH, raw, "1", "https://example.invalid/constructed/jobs/1?gh_jid=1").label, SUPPORTED)
        assembled = C.check_url(GH, raw, "1", "https://boards.greenhouse.io/duolingo/jobs/1")
        self.assertEqual(assembled.label, CONTRADICTED)
        self.assertEqual(C.check_url(GH, body(gh_job(2, url=False)), "2", "https://example.invalid/x").label, INSUFFICIENT)

    def test_ashby_url_is_job_url(self):
        raw = body(ashby_job("a1", url="https://example.invalid/constructed/a1"))
        self.assertEqual(C.check_url(AS, raw, "a1", "https://example.invalid/constructed/a1").label, SUPPORTED)
        self.assertEqual(C.check_url(AS, raw, "a1", "https://example.invalid/constructed/a1/").label, CONTRADICTED)


class QuoteTests(unittest.TestCase):
    PAY = "The base pay range for this constructed role is $150,000 - $190,000 per year."
    AUTH = "Applicants must be authorized to work in the US without sponsorship."

    def gh(self, text):
        return body(gh_job(1, content=escaped(f"<ul><li>{text}</li></ul>")))

    def test_a_quote_word_for_word_with_its_figures_is_supported(self):
        result = C.check_quotes(GH, self.gh(self.PAY), "1", "pay", [self.PAY], printed="$150,000 - $190,000")
        self.assertEqual(result.label, SUPPORTED)
        self.assertEqual(result.spans[0]["text"], self.PAY)

    def test_a_printed_figure_not_in_the_quote_is_contradicted(self):
        result = C.check_quotes(GH, self.gh(self.PAY), "1", "pay", [self.PAY], printed="$160,000 - $190,000")
        self.assertEqual(result.label, CONTRADICTED)
        self.assertIn("$160,000", result.detail)

    def test_a_quote_from_another_posting_is_contradicted(self):
        other = "The base pay range for this constructed role is $120,000 - $140,000 per year."
        self.assertEqual(C.check_quotes(GH, self.gh(self.PAY), "1", "pay", [other]).label, CONTRADICTED)

    def test_a_paraphrase_is_contradicted(self):
        paraphrase = "Applicants must be authorised to work in the US without sponsorship."
        self.assertEqual(C.check_quotes(GH, self.gh(self.AUTH), "1", "work_authorization", [paraphrase]).label,
                         CONTRADICTED)

    def test_not_stated_with_a_dollar_figure_in_the_text_is_insufficient_with_the_span(self):
        result = C.check_quotes(GH, self.gh("Constructed role. We offer $95 an hour."), "1", "pay", NOT_STATED)
        self.assertEqual(result.label, INSUFFICIENT)
        self.assertEqual(result.spans[0]["text"], "$9")

    def test_not_stated_with_a_wider_authorization_phrase_is_insufficient(self):
        for text in ("You must be eligible to work in the US.", "Constructed: US citizenship required.",
                     "We cannot support H-1B transfers.", "Green card holders welcome."):
            with self.subTest(text=text):
                self.assertEqual(C.check_quotes(AS, body(ashby_job("a1", text=text)), "a1",
                                                "work_authorization", NOT_STATED).label, INSUFFICIENT)

    def test_not_stated_holds_when_the_wider_search_finds_nothing(self):
        raw = body(ashby_job("a1", text="This constructed role is remote. Note the promotion path."))
        self.assertEqual(C.check_quotes(AS, raw, "a1", "pay", NOT_STATED).label, SUPPORTED)  # no OTE inside "remote"
        self.assertEqual(C.check_quotes(AS, raw, "a1", "work_authorization", NOT_STATED).label, SUPPORTED)

    def test_ote_in_capitals_is_a_hit(self):
        raw = body(ashby_job("a1", text="Constructed role with a competitive OTE."))
        self.assertEqual(C.check_quotes(AS, raw, "a1", "pay", NOT_STATED).label, INSUFFICIENT)

    def test_a_figure_printed_beside_not_stated_is_contradicted(self):
        raw = body(ashby_job("a1", text="Constructed role."))
        self.assertEqual(C.check_quotes(AS, raw, "a1", "pay", NOT_STATED, printed="$180,000").label, CONTRADICTED)

    def test_ashby_compensation_field_is_not_the_posting_text(self):
        job = ashby_job("a1", text="Constructed role with no pay sentence.")
        job["compensation"] = {"compensationTierSummary": "$150K – $190K"}  # outside the posting's own text
        self.assertEqual(C.check_quotes(AS, body(job), "a1", "pay", NOT_STATED).label, SUPPORTED)
        self.assertEqual(C.check_quotes(AS, body(job), "a1", "pay", NOT_STATED, printed="$150K").label, CONTRADICTED)


if __name__ == "__main__":
    unittest.main()
