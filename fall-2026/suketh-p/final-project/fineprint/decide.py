"""The decision, by the student's rules 2 to 9 (INTERFACE.md, decide.decide; Phase 2 plan, Task 4).

Only this function sets a posting's outcome: "worth a look", "ruled out" or "needs a person"
(rule 12: "Only code can mark a requirement as met against Alex's documented facts"). It compares
each record that passed the record check (fineprint/checks.py) with Alex's documented background
(persona/alex_background.json). It reads a record's category, strength, value, alternatives, quote
and flags, never the claim Claude wrote, so no wording in a reply can decide anything.

Each category of a required record (or of an either_or record, rule 4) comes out as one of:

  meets          Alex's background meets it
  does not meet  a documented conflict (rule 2)
  unclear        this category alone would send the posting to a person (rules 2, 4, 6, 8 and 9)

The comparisons are the plan's table (Task 4), from rules 2 to 9 and the student's answers to
Claude Code's questions 2 and 8 (CONTRACT.md, last section). The answers on degree and experience
fields are data, contract/field-rules.json, read by load_field_rules(); with no rules loaded
(field_rules=None, as in the student's tests) every case they cover is unclear.

Then, in this order:
  1. a loop that did not end "resolved", or any unresolved category -> needs a person (INTERFACE.md);
  2. any "does not meet" -> ruled out: a clear failure outweighs an unclear category, which cannot
     change the decision (rule 9);
  3. any "unclear" -> needs a person;
  4. otherwise -> worth a look.

Preferences never rule Alex out (rule 3): preferred and not_stated records, and a required or
either_or record carrying FLAG_PREFERRED, are compared for the reasons only. One exception, since the
development run (2026-12-14, the student's "Yes, make both"): a preferred record carrying
FLAG_UNWORDED_PREFERENCE, with none of rule 3's words around it, is compared as if it were required,
and a result other than "meets" is unclear, so it can never clear Alex. A non-US location record carrying
FLAG_US_LISTED is unclear, not a failure. An abstention "not stated" adds nothing; for sponsorship,
silence is rule 5's sentence, flagged ("worth a look" can stand, and the gate asks the student to
acknowledge it); any other abstention reason is flagged and unclear (rule 9). A category in neither
`resolved` nor `unresolved` is not stated.

Claude Code's readings, where the table leaves a choice: only a required, fixed start date (without
the preferred flag) counts as the fixed start of rule 6; a start month that straddles an edge of
Alex's window is unclear. A degree field is read in this order (review fix 3, 2026-12-13):
  1. no field -> meets;
  2. the field names Alex's field -> meets;
  3. "equivalent" in the field -> the student's answer 2d (or_equivalent), whether or not the record
     sets or_equivalent;
  4. the field allows a related field -> answer 2a, within its scope: "related" anywhere, or
     "relevant" or "similar" just before field(s), discipline(s), area(s) or subject(s);
  5. every field it lists is one of NAMED_FIELDS, and none shares a word with Alex's field -> answer
     2b (listed_fields_only); the list is split at commas, semicolons, slashes, "or" and "and", with
     FIELD_FILLER and DEGREE_LEVEL_WORDS dropped;
  6. anything else ("a technical field", "STEM", "Computer Science or relevant experience",
     "Computer Science or Information Technology") -> unclear: the student's answers do not cover
     the wording, so a person reads it (rule 9).

Since fp-3 (2026-12-14, the student's "Build it"), an experience record may give a field and no
years: a kind of experience with no amount is compared on its field alone. A record carrying
FLAG_UNSTATED_AMOUNT ("deep experience", no number) is unclear whatever its field, since the amount
is the missing fact (rule 9). Claude Code's reading, from the same message: an experience field with
the word "or" in it offers alternatives, split there and at commas (field_alternatives), and any one
that Alex's background names is enough."""

import calendar
import json
import re
from pathlib import Path

from fineprint.checks import FLAG_PREFERRED, FLAG_UNSTATED_AMOUNT, FLAG_UNWORDED_PREFERENCE, FLAG_US_LISTED
from fineprint.tools import CATEGORIES, NOT_STATED
from jobwatch.evidence import CANNOT_TELL_SPONSORSHIP
from jobwatch.normalize import tokens

OUTCOMES = ("worth a look", "ruled out", "needs a person")
WORTH_A_LOOK, RULED_OUT, NEEDS_A_PERSON = OUTCOMES
ENDINGS = ("resolved", "escalated", "budget-exhausted", "model-error", "refused", "call-failed")
MEETS, FAILS, UNCLEAR = "meets", "does not meet", "unclear"

FLAG_SPONSORSHIP_LATER = "sponsorship: no sponsorship at hire; sponsorship for later employment is unknown"
RULE_5_FLAG = f"sponsorship: {CANNOT_TELL_SPONSORSHIP}"
NO_RULE = "no rule from the student yet"
SCOPE_REASON = "the student's answer 2a covers ML and data roles"

FIELD_RULES_SCHEMA = "fineprint-field-rules/1"
ANSWERS = ("meets", "does not meet", "needs a person")
SCOPES = ("ml-and-data-roles",)
DEGREE_RANK = {"BS": 1, "MS": 2, "PhD": 3}
RELATED_ANYWHERE = ("related",)
RELATED_BEFORE = ("relevant", "similar")           # count only just before one of FIELD_NOUNS
FIELD_NOUNS = ("field", "fields", "discipline", "disciplines", "area", "areas", "subject", "subjects")
EQUIVALENT = "equivalent"
NAMED_FIELDS = frozenset({
    "computer science", "cs", "statistics", "applied statistics", "mathematics", "applied mathematics", "math",
    "applied math", "physics", "electrical engineering", "computer engineering", "software engineering",
    "engineering", "operations research", "economics", "data science", "machine learning",
    "artificial intelligence", "ai"})
FIELD_FILLER = frozenset({"a", "an", "the", "degree", "degrees", "in", "field", "fields", "of", "study"})
DEGREE_LEVEL_WORDS = frozenset({
    "b", "m", "d", "s", "ph", "ba", "bs", "bsc", "ma", "ms", "msc", "phd", "bachelor", "bachelors", "master",
    "masters", "doctorate", "doctoral", "undergraduate", "graduate", "postgraduate", "advanced"})
_ANSWER_NAMES = {("degree", "related_field"): "2a", ("degree", "listed_fields_only"): "2b",
                 ("experience", "unnamed_field"): "2c", ("degree", "or_equivalent"): "2d"}


def flag_start(background):
    return f"start date to confirm: Alex can start from {background['earliest_start']}"


def load_field_rules(path):
    """The student's answers on degree and experience fields, checked; raises ValueError."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{path}: the field rules could not be read ({error})") from None
    if not isinstance(document, dict) or document.get("schema") != FIELD_RULES_SCHEMA:
        raise ValueError(f"{path}: not a field-rules file (schema {FIELD_RULES_SCHEMA})")
    for section, keys in (("degree", ("related_field", "listed_fields_only", "or_equivalent")),
                          ("experience", ("unnamed_field",))):
        answers = document.get(section, {})
        if not isinstance(answers, dict):
            raise ValueError(f"{path}: {section} must be an object")
        for key in keys:
            if answers.get(key) is not None and answers[key] not in ANSWERS:
                raise ValueError(f"{path}: {section}.{key} must be one of {', '.join(ANSWERS)} or null, "
                                 f"not {answers[key]!r}")
    scope = document.get("degree", {}).get("related_field_scope")
    if scope is not None and scope not in SCOPES:
        raise ValueError(f"{path}: degree.related_field_scope must be one of {', '.join(SCOPES)} or null")
    return document


# Helpers --------------------------------------------------------------------------------------

def _worst(parts):
    """(status, words) of several parts that must all meet."""
    if not parts:
        return MEETS, "nothing to compare"
    for status in (FAILS, UNCLEAR):
        if any(part[0] == status for part in parts):
            return status, "; ".join(words for s, words in parts if s == status)
    return MEETS, "; ".join(words for _, words in parts)


def _rule(field_rules, section, key):
    """(status, words) for one of the student's field answers."""
    name = _ANSWER_NAMES[(section, key)]
    answer = ((field_rules or {}).get(section) or {}).get(key)
    if answer is None:
        return UNCLEAR, f"{NO_RULE} (question {name})"
    return {"meets": MEETS, "does not meet": FAILS}.get(answer, UNCLEAR), f"the student's answer {name}: {answer}"


def _words(text):
    """The text's tokens, with "ML" read as "machine learning"."""
    words = []
    for token in tokens(str(text or "")):
        words += ["machine", "learning"] if token == "ml" else [token]
    return words


def _contains(longer, shorter):
    width = len(shorter)
    return width > 0 and any(longer[i:i + width] == shorter for i in range(len(longer) - width + 1))


def _article(level):
    return f"an {level}" if level == "MS" else f"a {level}"


def _span(when, earliest, latest):
    """Where a date (YYYY-MM-DD) or month (YYYY-MM) falls against [earliest, latest]."""
    if len(when) == 7:
        year, month = int(when[:4]), int(when[5:7])
        first, last = f"{when}-01", f"{when}-{calendar.monthrange(year, month)[1]:02d}"
    else:
        first = last = when
    if last < earliest:
        return "before"
    if first > latest:
        return "after"
    return "within" if earliest <= first and last <= latest else "across an edge of"


def _is_preference(record):
    return record.get("strength") in ("preferred", "not_stated") or FLAG_PREFERRED in (record.get("flags") or ())


def _fixed_start(resolved):
    record = resolved.get("start_date")
    if (isinstance(record, dict) and record.get("kind") == "record" and record.get("strength") == "required"
            and not _is_preference(record) and (record.get("value") or {}).get("fixed") is True):
        return record["value"].get("date")
    return None


# One category of a required record -----------------------------------------------------------

def _experience(value, background, field_rules):
    mine = background["experience"]
    full_time, coop = mine["full_time_months"], mine["coop_months"]
    parts = []
    years = value.get("years")
    if years is not None:
        months, basis = years * 12, value.get("basis")
        asked = f"asks for {years:g} years ({months:g} months)"
        if months <= full_time:
            parts.append((MEETS, f"{asked}; Alex has {full_time} months full time"))
        elif months > full_time + coop:
            parts.append((FAILS, f"{asked}; Alex has {full_time + coop} months even with the {coop}-month co-op"))
        elif basis == "full-time":
            parts.append((FAILS, f"{asked} of full-time work, where co-ops do not count; Alex has {full_time} "
                                 f"months full time"))
        elif basis == "any":
            parts.append((MEETS, f"{asked} and counts co-ops; Alex has {full_time} months full time and a {coop}-month "
                                 f"co-op, {full_time + coop} in all"))
        else:
            parts.append((UNCLEAR, f"{asked}; the wording leaves co-op eligibility unclear, and Alex's {coop}-month "
                                   f"co-op decides it (rule 2)"))
    field = value.get("field")
    if field:
        def alex_s(text):
            wanted = _words(text)
            return any(_contains(wanted, _words(own)) or _contains(_words(own), wanted) for own in mine["fields"])
        offered = next((part for part in field_alternatives(field) if alex_s(part)), None)
        if alex_s(field):
            parts.append((MEETS, f"the field {field!r} is Alex's ({', '.join(mine['fields'])})"))
        elif offered is not None:
            parts.append((MEETS, f"the field {field!r} offers {offered!r}, which is Alex's "
                                 f"({', '.join(mine['fields'])}); \"or\" means any one is enough"))
        else:
            status, words = _rule(field_rules, "experience", "unnamed_field")
            parts.append((status, f"the field {field!r} is not one Alex's background names: {words}"))
    return _worst(parts)


_OR = re.compile(r"(?<![A-Za-z])or(?![A-Za-z])", re.I)


def field_alternatives(field):
    """The fields an experience field offers: with a standalone "or" in it, the parts between "or",
    commas and semicolons; otherwise the field itself (Claude Code's reading, 2026-12-14, fp-3)."""
    field = str(field or "")
    if not _OR.search(field):
        return [field]
    parts = [part.strip(" ,;/") for part in re.split(r"(?<![A-Za-z])or(?![A-Za-z])|[,;]", field, flags=re.I)]
    return [part for part in parts if _words(part)] or [field]


def _allows_related(words):
    return any(word in RELATED_ANYWHERE or (word in RELATED_BEFORE and following in FIELD_NOUNS)
               for word, following in zip(words, words[1:] + [None]))


def _listed_fields(field):
    """The fields a degree field lists, split at commas, semicolons, slashes, "or" and "and", with
    filler words and degree levels dropped: "a degree in CS or Statistics" lists cs and statistics."""
    items = []
    for piece in re.split(r"[,;/]", str(field)):
        item = []
        for word in _words(piece) + ["or"]:
            if word in ("or", "and"):
                if item:
                    items.append(" ".join(item))
                item = []
            elif word not in FIELD_FILLER and word not in DEGREE_LEVEL_WORDS:
                item.append(word)
    return items


def _degree_field(field, background, field_rules, ml_or_data_role):
    """(status, words) of a degree field, read in the order the module's docstring gives."""
    own = background["degree"]["field"]
    if not field:
        return MEETS, "names no field of study"
    words = _words(field)
    if _contains(words, _words(own)):
        return MEETS, f"the field {field!r} names Alex's, {own}"
    if EQUIVALENT in words:
        status, said = _rule(field_rules, "degree", "or_equivalent")
        return status, f"the field {field!r} accepts an equivalent: {said} (rule 9)"
    if _allows_related(words):
        scope = ((field_rules or {}).get("degree") or {}).get("related_field_scope")
        if field_rules is not None and scope == "ml-and-data-roles" and ml_or_data_role is not True:
            return UNCLEAR, (f"the field {field!r} allows a related field, but {SCOPE_REASON}, and this posting's "
                             f"title is not shown to be one")
        status, said = _rule(field_rules, "degree", "related_field")
        return status, f"the field {field!r} allows a related field: {said}"
    listed, own_words = _listed_fields(field), set(_words(own))
    if listed and all(item in NAMED_FIELDS and not own_words & set(item.split()) for item in listed):
        status, said = _rule(field_rules, "degree", "listed_fields_only")
        return status, f"the field {field!r} lists fields without Alex's {own}: {said}"
    return UNCLEAR, (f"the field {field!r}: {NO_RULE}: the student's answers 2a, 2b and 2d do not cover this wording, "
                     f"so a person reads it (rule 9)")


def _education(value, background, field_rules, ml_or_data_role):
    own = background["degree"]["level"]
    level = value.get("degree")
    level_ok = level not in DEGREE_RANK or DEGREE_RANK[level] <= DEGREE_RANK[own]
    field_status, field_words = _degree_field(value.get("field"), background, field_rules, ml_or_data_role)
    if value.get("or_equivalent") is True and (not level_ok or field_status != MEETS):
        status, words = _rule(field_rules, "degree", "or_equivalent")
        return status, f"accepts equivalent experience without defining it: {words} (rule 9)"
    if not level_ok:
        return FAILS, f"asks for {_article(level)}; Alex has {_article(own)}"
    asked = f"asks for {_article(level)}" if level else "asks for no degree level"
    return _worst([(MEETS, f"{asked}; Alex has {_article(own)}"), (field_status, field_words)])


def _graduation_window(value, background):
    graduation = background["degree"]["graduation"][:7]
    earliest, latest = value.get("earliest"), value.get("latest")
    window = f"graduates from {earliest or 'any time'} to {latest or 'any time'}"
    if (earliest and graduation < earliest[:7]) or (latest and graduation > latest[:7]):
        return FAILS, f"welcomes {window}; Alex graduates in {graduation}"
    return MEETS, f"welcomes {window}; Alex graduates in {graduation}"


def _work_authorization(value, background, resolved):
    window = background["work_authorization"]
    opt_start, opt_end = window["opt_start"], window["opt_end"]
    start = _fixed_start(resolved)
    if not start:
        return MEETS, (f"no fixed start date: Alex is authorized on OPT from {opt_start} to {opt_end}, and the date is "
                       f"flagged to confirm (rule 6)"), [flag_start(background)]
    where = _span(start, opt_start, opt_end)
    said = f"the fixed start {start} is {where} Alex's OPT window, {opt_start} to {opt_end} (rule 6)"
    return {"within": MEETS, "before": FAILS}.get(where, UNCLEAR), said, []


def _citizenship(value, background):
    mine = background["citizenship"]
    asked = ("US citizenship or permanent residency" if value.get("requires") == "us_citizen_or_permanent_resident"
             else "US citizenship")
    if mine.get("us_citizen"):
        return MEETS, f"requires {asked}; Alex is a US citizen"
    if value.get("requires") == "us_citizen_or_permanent_resident" and mine.get("permanent_resident"):
        return MEETS, f"requires {asked}; Alex is a permanent resident"
    return FAILS, f"requires {asked}; Alex holds neither (rule 8)"


def _clearance(value, background):
    requires = value.get("requires")
    if requires == "able_to_obtain":
        return UNCLEAR, "asks that Alex be able to obtain a clearance: the student's answer to question 8 sends it to a person"
    if requires == "active":
        if background["clearance"].get("active"):
            return MEETS, "requires an active clearance; Alex holds one"
        return FAILS, "requires an active clearance; Alex holds none (rule 8)"
    return UNCLEAR, "names no kind of clearance"


def _sponsorship(value, background):
    needs = background["sponsorship"]
    policy = value.get("policy")
    if policy == "offered":
        return MEETS, "offers sponsorship", []
    if policy == "none_at_hire":
        if needs.get("needed_at_start"):
            return FAILS, "no sponsorship at hire, and Alex needs it at the start (rule 8)", []
        return (MEETS, "no sponsorship at hire fits Alex's start on OPT; later sponsorship is unknown (rule 8)",
                [FLAG_SPONSORSHIP_LATER] if needs.get("needed_later") else [])
    if policy == "none_now_or_future":
        if needs.get("needed_at_start") or needs.get("needed_later"):
            return FAILS, "no sponsorship now or in the future, and Alex will need it later (rule 7)", []
        return MEETS, "no sponsorship now or in the future; Alex needs none", []
    return UNCLEAR, "names no sponsorship policy", []


def _location(value, background, record_flags):
    country = value.get("country")
    if country is not None and country == background["location"]["country"]:
        return MEETS, f"in the US; Alex relocates {background['location'].get('relocate', 'within the US')}"
    if country == "non-US":
        if FLAG_US_LISTED in record_flags:
            return UNCLEAR, "recorded outside the US, but the location field names a US place (rule 9)"
        return FAILS, "outside the US; Alex's documented background covers work in the US only"
    return UNCLEAR, "gives no country, as with \"remote\" alone (rule 9)"


def _start_date(value, background):
    if value.get("fixed") is not True:
        return MEETS, "no fixed start date: flagged to confirm (rule 6)", [flag_start(background)]
    date = value.get("date") or ""
    earliest, opt_end = background["earliest_start"], background["work_authorization"]["opt_end"]
    where = _span(date, earliest, opt_end) if date else "unknown to"
    said = f"the fixed start {date} is {where} the time Alex can start, {earliest} to {opt_end} (rule 6)"
    return {"within": MEETS, "before": FAILS}.get(where, UNCLEAR), said, []


def _path(path, category, background, field_rules, ml_or_data_role):
    """(status, words) of one either_or path: every key of the path must meet."""
    parts = []
    if "degree" in path or ("years" not in path and category != "experience" and "field" in path):
        parts.append(_education({"degree": path.get("degree"), "field": path.get("field")}, background,
                                field_rules, ml_or_data_role))
        if "years" in path:
            parts.append(_experience({"years": path["years"], "basis": path.get("basis")}, background, field_rules))
    elif "years" in path or "field" in path:
        parts.append(_experience({"years": path.get("years"), "basis": path.get("basis"), "field": path.get("field")},
                                 background, field_rules))
    if not parts:
        return UNCLEAR, "an empty path"
    return _worst(parts)


def _either_or(record, background, field_rules, ml_or_data_role):
    paths = [p for p in record.get("alternatives") or () if isinstance(p, dict)]
    results = [_path(p, record.get("category"), background, field_rules, ml_or_data_role) for p in paths]
    for n, (status, words) in enumerate(results, start=1):
        if status == MEETS:
            return MEETS, f"path {n} of {len(results)} meets: {words} (rule 4)"
    if results and all(status == FAILS for status, _ in results):
        return FAILS, "every path fails: " + " | ".join(words for _, words in results) + " (rule 4)"
    unclear = [str(n) for n, (status, _) in enumerate(results, start=1) if status == UNCLEAR]
    return UNCLEAR, f"no path clearly meets, and path {', '.join(unclear) or '(none)'} is unclear (rule 4)"


def _compare(category, record, background, resolved, field_rules, ml_or_data_role):
    """(status, words, flags) of one record, as if it were required."""
    value = record.get("value") if isinstance(record.get("value"), dict) else {}
    if record.get("strength") == "either_or":
        return (*_either_or(record, background, field_rules, ml_or_data_role), [])
    if category == "experience":
        return (*_experience(value, background, field_rules), [])
    if category == "education":
        return (*_education(value, background, field_rules, ml_or_data_role), [])
    if category == "graduation_window":
        return (*_graduation_window(value, background), [])
    if category == "work_authorization":
        return _work_authorization(value, background, resolved)
    if category == "citizenship":
        return (*_citizenship(value, background), [])
    if category == "clearance":
        return (*_clearance(value, background), [])
    if category == "sponsorship":
        return _sponsorship(value, background)
    if category == "location":
        return (*_location(value, background, record.get("flags") or ()), [])
    if category == "start_date":
        return _start_date(value, background)
    return UNCLEAR, "not one of the nine categories", []


def _quoted(record):
    return f" (quote: \"{' '.join(str(record.get('quote') or '').split())}\")"


# The decision --------------------------------------------------------------------------------

def decide(resolved, background, *, unresolved=(), ended_by="resolved", field_rules=None, ml_or_data_role=None):
    """{"outcome", "reasons", "flags"} for one posting, by the student's rules 2 to 9."""
    resolved = resolved if isinstance(resolved, dict) else {}
    unresolved = [c for c in unresolved]
    lines = {FAILS: [], UNCLEAR: [], MEETS: [], "preference": []}
    flags = []
    categories = list(CATEGORIES) + sorted(c for c in resolved if c not in CATEGORIES)
    for category in categories:
        item = resolved.get(category)
        if item is None:
            if category == "sponsorship" and category not in unresolved:
                flags.append(RULE_5_FLAG)                       # silence on sponsorship is rule 5's case
            continue
        kind = item.get("kind") if isinstance(item, dict) else None
        if kind == "abstain":
            reason = item.get("reason")
            if category == "sponsorship" and reason in (NOT_STATED, CANNOT_TELL_SPONSORSHIP):
                flags.append(RULE_5_FLAG)
            elif reason != NOT_STATED:
                flags.append(f"{category}: {reason}")
                lines[UNCLEAR].append(f"{category}: unclear: the reader abstained: {reason} (rule 9)")
            continue
        if kind != "record":
            lines[UNCLEAR].append(f"{category}: unclear: neither a record nor an abstention")
            continue
        flags += [flag for flag in item.get("flags") or () if isinstance(flag, str)]
        status, words, extra = _compare(category, item, background, resolved, field_rules, ml_or_data_role)
        if FLAG_UNSTATED_AMOUNT in (item.get("flags") or ()):
            status, words = UNCLEAR, (f"{FLAG_UNSTATED_AMOUNT}, so the amount is the missing fact (rule 9); code's "
                                      f"comparison alone says {status}: {words}")
        if _is_preference(item):
            if FLAG_UNWORDED_PREFERENCE in (item.get("flags") or ()) and status != MEETS:
                flags += extra
                lines[UNCLEAR].append(f"{category}: unclear: recorded as preferred without rule 3's wording, and "
                                      f"code's comparison says {status}: {words}{_quoted(item)} (rule 3)")
                continue
            strength = item.get("strength")
            why = (f"preferred wording recorded as {strength}" if strength in ("required", "either_or")
                   else f"recorded as {strength}")
            lines["preference"].append(f"{category}: never rules Alex out ({why}; rule 3): code's comparison: "
                                       f"{status}: {words}{_quoted(item)}")
            continue
        flags += extra
        lines[status].append(f"{category}: {status}: {words}{_quoted(item)}")

    reasons = []
    if ended_by != "resolved":
        reasons.append(f"the posting's loop ended with {ended_by}, so a person decides")
    if unresolved:
        reasons.append(f"unresolved: {', '.join(unresolved)}: a person decides")
    reasons += lines[FAILS] + lines[UNCLEAR] + lines[MEETS] + lines["preference"]
    if ended_by != "resolved" or unresolved:
        outcome = NEEDS_A_PERSON
    elif lines[FAILS]:
        outcome = RULED_OUT
    elif lines[UNCLEAR]:
        outcome = NEEDS_A_PERSON
    else:
        outcome = WORTH_A_LOOK
    return {"outcome": outcome, "reasons": reasons, "flags": list(dict.fromkeys(flags))}
