"""The record check (INTERFACE.md, checks.check_record; Phase 2 plan, Task 2).

A record Claude proposes counts only when it passes all of these, checked by code:

- Its shape is the menu's (fineprint/tools.py). A malformed record is refused with its problems.
- Its quote is in the named field of the posting, character for character after the HTML is
  turned into text and runs of whitespace are made one space: JS3's quote check,
  jobwatch.evidence.plain and quote_found, carried unchanged. Otherwise "quote not found".
- Every number of years it gives (value["years"], or the years of any either_or path) appears in
  its quote, as digits or as a word from one to twenty. Otherwise "number not in quote".

A record that passes may still carry flags, for decide (fineprint/decide.py) to read:

- Rule 3, the student's: "A preference can never rule Alex out. That applies when the word
  "preferred" or the words "nice to have" (also written "nice-to-have", "nice to haves" or
  "nice-to-haves") appear in the sentence or in the heading above it." A required or either_or
  record gets FLAG_PREFERRED when a word or phrase of RULE3_WORDS (whole words, case ignored) is in
  its quote's sentence or in the nearest heading above its quote (fineprint/text.py, is_heading);
  rule 3 names the wording, not the strength Claude chose, so an either_or record there is a
  preference too (review fix 4, 2026-12-13). The flag's words stay as INTERFACE.md gives them. The
  sentence is read within the quote's block, so a "preferred" in one bullet never reaches the next.
  Until Task 14's recovery (2026-12-14), RULE3_WORDS was "preferred" alone, so a "Nice to have"
  heading slipped past it, as the student's premortem predicted (runs/2026-12-14-cf-1). The other
  words are the student's, added after that failure was recorded (CONTRACT.md, "Rule 3's words").
- The other direction of rule 3: a preferred record gets FLAG_UNWORDED_PREFERENCE when none of
  RULE3_WORDS is in its quote's sentence or in the nearest heading above it. The development run
  (runs/2026-12-14-dev-2, eval/DEV-1.md) showed why: Claude recorded experience lines as preferred
  under "You might thrive in this role if you:", and decide let those preferences clear Alex. The
  student chose this check on 2026-12-14 ("Yes, make both"). A quote whose block cannot be found
  counts as unworded, so a false alarm only sends the posting to a person.
- A non-US location record gets FLAG_US_LISTED when the posting's location field names a US place
  (the main session's review of the plan, focus 6): INTERFACE.md's country is one value, so a
  reply could quote the London half of "San Francisco, CA; London, UK". A false alarm only sends
  the posting to a person.
- An experience record compared on a field with no number of years (its value has no years, or an
  either_or path has neither years nor a degree) gets FLAG_UNSTATED_AMOUNT when its quote has a word
  of AMOUNT_WORDS (whole words, case ignored; "deep" before "learning", "neural" or
  "reinforcement" names a technique, not an amount). D2 (runs/2026-12-14-dev-3, eval/DEV-2.md)
  showed why such records exist: fp-2 let an experience record stand only with years, so a line
  asking for a kind of experience with no number went to a person. The student chose fp-3 on
  2026-12-14 ("Build it"): a kind of experience with no amount is compared on its field, and an
  amount without a number ("deep experience") is the missing fact of rule 9, so decide sends it to
  a person whatever Claude records. A false alarm only sends the posting to a person.

The check never decides anything about Alex: that is decide's work, by the student's rules."""

import re

from fineprint.text import blocks, find_block, heading_above, sentence_of, spanned_text
from fineprint.tools import quoted, shape_problems
from jobwatch.evidence import plain, quote_found
from jobwatch.location import US_STATES

FLAG_PREFERRED = "preferred wording recorded as a requirement"
FLAG_US_LISTED = "location: recorded non-US, but the location field names a US place"
FLAG_UNWORDED_PREFERENCE = "recorded as preferred without rule 3's wording"      # since 2026-12-14
RULE3_WORDS = ("preferred", "nice to have", "nice-to-have", "nice to haves", "nice-to-haves")   # since 2026-12-14
FLAG_UNSTATED_AMOUNT = "asks for an amount of experience without a number"       # since 2026-12-14, fp-3
AMOUNT_WORDS = ("deep", "significant", "strong", "extensive", "proven")          # since 2026-12-14, fp-3
DEEP_TECHNIQUES = ("learning", "neural", "reinforcement")       # "deep learning" is a technique, not an amount

NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
                "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
                "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20}
_DIGITS = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_WORDS = re.compile(r"(?<![A-Za-z])(" + "|".join(NUMBER_WORDS) + r")(?![A-Za-z])", re.I)
# "United States", "USA", "U.S." or "US" as a whole word, case kept; or a US state's two-letter
# code (the carried jobwatch/location.py list, which adds DC) after a comma.
_US_WORDS = re.compile(r"(?<![A-Za-z0-9])(?:United States|USA|U\.S\.?|US)(?![A-Za-z0-9])")
_US_STATE_CODE = re.compile(r",\s*(?:" + "|".join(sorted(code.upper() for code in US_STATES.values()))
                            + r")(?![A-Za-z0-9])")


def numbers_in(text):
    """{float}: the numbers written in the text, as digits (with an optional decimal part) or as
    the whole words one to twenty."""
    text = str(text or "")
    found = {float(match) for match in _DIGITS.findall(text)}
    found |= {float(NUMBER_WORDS[word.lower()]) for word in _WORDS.findall(text)}
    return found


def us_place_in(location):
    """True when a location field names a US place."""
    location = location if isinstance(location, str) else ""
    return bool(_US_WORDS.search(location) or _US_STATE_CODE.search(location))


def has_rule3_word(text):
    """True when a word (or phrase) of RULE3_WORDS is in the text, as whole words, case ignored."""
    return any(re.search(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", text, re.I) for word in RULE3_WORDS)


def rule3_wording(markup, quote):
    """True when rule 3 applies to the quote: a word of RULE3_WORDS is in its sentence or in the
    nearest heading above it."""
    posting_blocks = blocks(markup)
    index = find_block(posting_blocks, quote)
    if index is None:
        return False
    if has_rule3_word(sentence_of(spanned_text(posting_blocks, index, quote), quote)):
        return True
    heading = heading_above(posting_blocks, index)
    return heading is not None and has_rule3_word(heading)


def has_amount_word(text):
    """True when a word of AMOUNT_WORDS is in the text as a whole word, case ignored; "deep" does not
    count before a word of DEEP_TECHNIQUES."""
    words = re.findall(r"[a-z]+", str(text or "").lower())
    for i, word in enumerate(words):
        if word in AMOUNT_WORDS and not (word == "deep" and words[i + 1:i + 2] and words[i + 1] in DEEP_TECHNIQUES):
            return True
    return False


def _field_only_experience(record):
    """True when decide would compare an experience record, or one of its either_or paths, on a field
    with no number of years."""
    if record["category"] != "experience":
        return False
    if record["strength"] == "either_or":
        return any("years" not in path and "degree" not in path for path in record["alternatives"])
    return "years" not in record["value"]


def _years(record):
    if record["strength"] == "either_or":
        return [path["years"] for path in record["alternatives"] if "years" in path]
    return [record["value"]["years"]] if "years" in record["value"] else []


def check_record(record, posting):
    """{"ok": bool, "reasons": [...], "flags": [...]} for one proposed record."""
    problems = shape_problems(record)
    if not problems and record.get("kind") != "record":
        problems = [f"malformed: check_record checks records, not a {quoted(record.get('kind'))} action"]
    if problems:
        return {"ok": False, "reasons": problems, "flags": []}
    field = record["source_field"]
    markup = posting.get(field) if isinstance(posting, dict) else None
    markup = markup if isinstance(markup, str) else ""
    reasons = []
    if not quote_found(plain(markup), record["quote"]):
        reasons.append(f"quote not found in the posting's {field}: copy the words exactly as the {field} has them")
    in_quote = numbers_in(record["quote"])
    for years in _years(record):
        if float(years) not in in_quote:
            reasons.append(f"number not in quote: {years:g} years is not written in the quote")
    if reasons:
        return {"ok": False, "reasons": reasons, "flags": []}
    flags = []
    if record["strength"] in ("required", "either_or") and rule3_wording(markup, record["quote"]):
        flags.append(FLAG_PREFERRED)
    if record["strength"] == "preferred" and not rule3_wording(markup, record["quote"]):
        flags.append(FLAG_UNWORDED_PREFERENCE)
    if (record["strength"] in ("required", "either_or", "preferred") and _field_only_experience(record)
            and has_amount_word(record["quote"])):
        flags.append(FLAG_UNSTATED_AMOUNT)
    if (record["category"] == "location" and record["value"].get("country") == "non-US"
            and us_place_in(posting.get("location"))):
        flags.append(FLAG_US_LISTED)
    return {"ok": True, "reasons": [], "flags": flags}
