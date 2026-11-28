"""S5's evidence checks (EVIDENCE_MATRIX.md v1.1 §1-§3; PLAN.md v2.1 S5, §4).

Plain functions over saved data, written as separate code from what produced the claims:
this module imports nothing from agent/ at all, so it cannot call the diff (agent/state.py),
the rule (agent/rule.py), the filter (agent/filter.py) or the quote producer (agent/quotes.py),
and every word list and pattern below is written here, not borrowed. It parses the saved raw
response itself, re-cleans the posting's own text itself, and re-extracts fields itself.

One function per matrix row (the "Still live" row is agent/lookup.py's). Each returns a Result
with one label: FILTER.md §2's supported, contradicted or insufficient, or, where
EVIDENCE_MATRIX §3 says so, unchecked or disputed. A span is reported with its field, its
offsets in that field, the matched words, and up to 60 characters either side.
"""

import html
import json
import re
from dataclasses import dataclass, field

SUPPORTED, CONTRADICTED, INSUFFICIENT = "supported", "contradicted", "insufficient"
UNCHECKED, DISPUTED = "unchecked", "disputed"
NOT_STATED = "not stated"
CONTEXT = 60


class CheckInputError(ValueError):
    """Saved data the check cannot read: the check did not run on it."""


@dataclass
class Result:
    claim: str
    check: str
    label: str
    detail: str = ""
    spans: list = field(default_factory=list)
    restated: "Result" = None  # the years row's restated claim, when the claim as worded is insufficient
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------- reading the saved response

def _jobs(raw):
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise CheckInputError(f"saved response is not JSON: {exc}") from exc
    jobs = data.get("jobs") if isinstance(data, dict) else None
    if not isinstance(jobs, list):
        raise CheckInputError("saved response has no 'jobs' list")
    return jobs


def _id_of(job):
    value = job.get("id") if isinstance(job, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, str)) or value == "":
        return None
    return str(value)


def response_ids(raw):
    """Every job id in a saved board response, as strings, in body order (duplicates kept)."""
    ids = []
    for index, job in enumerate(_jobs(raw)):
        posting_id = _id_of(job)
        if posting_id is None:
            raise CheckInputError(f"job #{index} in the saved response has no usable id")
        ids.append(posting_id)
    return ids


def listed_response_ids(board_key, raw):
    """response_ids without any Ashby job whose isListed is false: such a posting is absent from
    the list (CONTRACT v0.13 item 3). Greenhouse has no isListed, so nothing is dropped there."""
    ids = response_ids(raw)
    if ats_of(board_key) != "ashby":
        return ids
    return [posting_id for posting_id, job in zip(ids, _jobs(raw)) if job.get("isListed") is not False]


def find_job(raw, posting_id):
    """The first job in the saved response whose id is posting_id, or None."""
    return next((job for job in _jobs(raw) if _id_of(job) == str(posting_id)), None)


def ats_of(board_key):
    ats = board_key.split(":", 1)[0]
    if ats not in ("greenhouse", "ashby"):
        raise CheckInputError(f"{board_key}: unknown ATS {ats!r}")
    return ats


# ---------------------------------------------------------------- the posting's own text, re-derived

_WS = re.compile(r"\s+")
_MARKUP = re.compile(r"<[^>]*>")


def _squash(value):
    return _WS.sub(" ", value).strip()


def raw_location(board_key, job):
    """The location field as the response holds it (CONTRACT v0.5 item 3): Greenhouse
    location.name; Ashby location plus each secondaryLocations[].location, each trimmed,
    joined with "; ". None when there is none."""
    if ats_of(board_key) == "greenhouse":
        place = job.get("location")
        name = place.get("name") if isinstance(place, dict) else None
        return name if isinstance(name, str) and name.strip() else None
    parts = [job.get("location")]
    extra = job.get("secondaryLocations")
    if isinstance(extra, list):
        parts.extend(entry.get("location") for entry in extra if isinstance(entry, dict))
    parts = [part.strip() for part in parts if isinstance(part, str) and part.strip()]
    return "; ".join(parts) if parts else None


def own_text(board_key, job):
    """FILTER.md §2's "posting's own text", re-derived here: the title and location trimmed and
    whitespace-collapsed, and the text cleaned for its ATS (Greenhouse: unescape the HTML, every
    tag becomes a space, whitespace collapsed; Ashby descriptionPlain: whitespace collapsed).
    The text is collapsed but not trimmed, as F1 leaves it, so a quote's offsets in the cleaned
    text point at the same characters here. A field that is absent, not text, or empty once
    trimmed is None."""
    title = job.get("title")
    location = raw_location(board_key, job)
    if ats_of(board_key) == "greenhouse":
        body = job.get("content")
        text = _WS.sub(" ", _MARKUP.sub(" ", html.unescape(body))) if isinstance(body, str) else None
    else:
        body = job.get("descriptionPlain")
        text = _WS.sub(" ", body) if isinstance(body, str) else None
    fields = {"title": _squash(title) if isinstance(title, str) else None,
              "location": _squash(location) if location else None,
              "text": text}
    return {name: value if value and value.strip() else None for name, value in fields.items()}


def _span(field_name, value, start, end):
    return {"field": field_name, "start": start, "end": end, "text": value[start:end],
            "context": value[max(0, start - CONTEXT):end + CONTEXT]}


def _search(fields, patterns):
    """Every (field, match) for every pattern, in field order then position."""
    spans = []
    for name in ("title", "location", "text"):
        value = fields.get(name)
        if not value:
            continue
        for pattern in patterns:
            spans.extend(_span(name, value, m.start(), m.end()) for m in pattern.finditer(value))
    return sorted(spans, key=lambda s: (("title", "location", "text").index(s["field"]), s["start"], s["end"]))


def _posting(board_key, raw, posting_id, claim, check):
    """(job, None) or (None, an insufficient Result) when the saved response does not hold the posting."""
    job = find_job(raw, posting_id)
    if job is None:
        return None, Result(claim, check, INSUFFICIENT,
                            f"{board_key} {posting_id} is not in the saved response the check read")
    return job, None


# ---------------------------------------------------------------- the summary's numbers, and "New"

@dataclass
class Recount:
    board: str
    fetched: int         # unsealed ids in the saved response, once each (the final's set is never counted)
    new: list            # unsealed ids absent from the prior seen set, body order, once each
    still_live: list     # unsealed ids in the response that are in the prior seen set, once each
    ids: list            # every unsealed id in the response, once each
    baseline: bool       # no section for this board in the prior state (CONTRACT §2, v0.7 E8)
    gone: list = None    # prior live ids the response no longer lists; None when no live flags were given


GONE_NOT_YET = ("'gone' needs the prior state's live flags (the memory build's state file), and none were "
                "given to the recount")


def prior_sets(raw_state):
    """(seen, live) from a saved v0.13 state file's bytes, read here by separate code: board key ->
    every id ever seen, and board key -> the ids whose flag is live. None (no state file yet) gives
    two empty mappings, so every board is at its baseline."""
    if raw_state is None:
        return {}, {}
    try:
        data = json.loads(raw_state)
    except (ValueError, UnicodeDecodeError) as exc:
        raise CheckInputError(f"the prior state file is not JSON: {exc}") from exc
    boards = data.get("boards") if isinstance(data, dict) else None
    if not isinstance(boards, dict):
        raise CheckInputError("the prior state file has no 'boards' object")
    seen, live = {}, {}
    for board_key, section in boards.items():
        if not isinstance(section, dict):
            raise CheckInputError(f"the prior state's section {board_key} is not an object")
        seen[board_key] = list(section)
        live[board_key] = [i for i, entry in section.items() if isinstance(entry, dict) and entry.get("flag") == "live"]
    return seen, live


def recount(responses, prior_seen, sealed, prior_live=None):
    """Recount each board's numbers from its saved response, by separate code (matrix rows
    "New" and "The summary's numbers").

    responses: board key -> the saved raw body of that board's latest valid response.
    prior_seen: board key -> the ids in the prior seen set. sealed: (board key, id) pairs,
    excluded before any id list is made.
    Every count leaves out an Ashby posting whose isListed is false, as S2 does (v0.13 item 3).
    - fetched: the unsealed ids in the saved response, each once, counted the same way as new
      and still live, so the final's held-out set is never counted (PLAN.md v2.1 §0) and no
      difference of the summary's numbers can give the number of sealed postings on a board.
    - new: unsealed ids absent from the prior seen set (PLAN.md v2.1 §0), each once. A board
      with no section in the prior state is at its baseline and has 0 new (CONTRACT §2's
      baseline rule, v0.7 E8); a section that exists, even empty, is not a baseline.
    - still live: unsealed response ids that are in the prior seen set, each once.
    - gone, when prior_live (board key -> ids whose flag was live) is given: the prior live ids
      that this response no longer lists. Only boards whose response is full belong here; a
      failed board or a suspected partial drop makes no gone claim to recount.
    """
    recounts = {}
    for board_key, raw in responses.items():
        ats_of(board_key)
        baseline = board_key not in prior_seen
        seen = {str(i) for i in prior_seen.get(board_key, ())}
        # Sealed ids are dropped here and never counted, not even as a number of their own.
        ordered = [i for i in dict.fromkeys(listed_response_ids(board_key, raw)) if (board_key, i) not in sealed]
        new = [] if baseline else [i for i in ordered if i not in seen]
        listed = set(ordered)
        gone = None if prior_live is None else [i for i in prior_live.get(board_key, ()) if i not in listed]
        recounts[board_key] = Recount(board_key, len(ordered), new, [i for i in ordered if i in seen],
                                      ordered, baseline, gone)
    return recounts


recount_new = recount  # the name the matrix row "New" uses


def _whole_number(value):
    if isinstance(value, bool) or not isinstance(value, int):
        if isinstance(value, str) and value.strip().isdigit():
            return int(value.strip())
        raise CheckInputError(f"a count must be a whole number, not {value!r}")
    return value


COUNTS = ("fetched", "new", "still live", "gone")


def check_count(claim, recounts, trace=None):
    """A draft-summary number against the recount (matrix row "The summary's numbers").

    claim: {"board", "count", "value"}, count one of COUNTS. "gone" is recounted from the prior
    state's live flags, and is unchecked when the recount was given none (GONE_NOT_YET). trace,
    when given, is S2's saved list for that count (new, still live or gone): it is shown beside
    the recount and flagged when the two disagree, but the
    claim is judged against the recount, never against the trace.
    """
    board, count = claim["board"], claim["count"]
    text = f"{board}: {count} = {claim['value']}"
    if count not in COUNTS:
        raise CheckInputError(f"count must be one of {', '.join(COUNTS)}, not {count!r}")
    claimed = _whole_number(claim["value"])
    found = recounts.get(board)
    if found is None:
        return Result(text, "recount", INSUFFICIENT, f"no saved valid response for {board} to recount from")
    if count == "gone" and found.gone is None:
        return Result(text, "recount", UNCHECKED, GONE_NOT_YET)
    recounted = {"fetched": found.fetched, "new": len(found.new), "still live": len(found.still_live),
                 "gone": len(found.gone or ())}[count]
    extra = {"claimed": claimed, "recounted": recounted, "found": recounted, "baseline": found.baseline}
    detail = f"{claimed} claimed, {recounted} recounted from the saved files"
    if found.baseline and count == "new":
        detail += f" ({board} has no section in the prior state, so this run is its baseline: 0 new)"
    if trace is not None and count != "fetched":
        in_trace = len(dict.fromkeys(str(i) for i in trace))
        extra["in_trace"] = in_trace
        detail += f", {in_trace} in the trace"
        if in_trace != recounted:
            extra["trace_disagrees"] = True
            detail += " (the trace disagrees with the recount)"
    label = SUPPORTED if claimed == recounted else CONTRADICTED
    return Result(text, "recount", label, detail, extra=extra)


# ---------------------------------------------------------------- title: role and seniority

# FILTER v2's F9 words, written here again (never imported): whole words, any case.
LEVEL_WORDS = ("Senior", "Staff", "Lead", "Group", "Principal", "Director", "Head of")
# EVIDENCE_MATRIX row "The title has no seniority word": the words only this check knows.
WIDER_LEVEL_WORDS = ("Sr", "Snr", "VP", "Vice President")  # "Sr." is "Sr" plus its dot, matched below
LADDER_NUMERALS = ("II", "III", "IV")  # upper case, whole tokens, after the role title


def _word(phrase):
    return re.compile(r"(?<!\w)" + r"\s+".join(re.escape(p) for p in phrase.split()) + r"(?!\w)", re.IGNORECASE)


_LEVEL = [_word(w) for w in LEVEL_WORDS]
_WIDER_LEVEL = [re.compile(r"(?<!\w)Sr(?!\w)\.?", re.IGNORECASE)] + [_word(w) for w in WIDER_LEVEL_WORDS[1:]]
_NUMERAL = re.compile(r"(?<![\w-])(?:" + "|".join(LADDER_NUMERALS) + r")(?![\w-])")


def _find_role(title, target_titles):
    """The first target title found in the title (case-insensitive substring) and where it ends."""
    lowered = title.lower()
    hits = [(lowered.find(t.lower()), t) for t in target_titles if t.lower() in lowered]
    if not hits:
        return None
    start, term = min(hits)
    return start, start + len(term)


def seniority_spans(title, target_titles):
    """(F9-word spans, wider-only spans) in a whole title. A numeral counts only after the role
    title when one is found, otherwise only after the first word."""
    level = [_span("title", title, m.start(), m.end()) for p in _LEVEL for m in p.finditer(title)]
    wider = [_span("title", title, m.start(), m.end()) for p in _WIDER_LEVEL for m in p.finditer(title)]
    role = _find_role(title, target_titles)
    after = role[1] if role else (title.find(" ") + 1 if " " in title else len(title))
    wider += [_span("title", title, m.start(), m.end()) for m in _NUMERAL.finditer(title) if m.start() >= after]
    return level, wider


def _seniority_result(claim, check, title, target_titles, ok_detail, ok_spans):
    level, wider = seniority_spans(title, target_titles)
    if level:
        return Result(claim, check, CONTRADICTED,
                      "the title holds a seniority word: " + ", ".join(repr(s["text"]) for s in level), level + wider,
                      extra={"claimed": claim, "found": title})
    if wider:
        return Result(claim, check, DISPUTED,
                      "a word only the wider seniority list knows: " + ", ".join(repr(s["text"]) for s in wider)
                      + " (whether it fails level is a FILTER.md §5 question, deferred)", wider)
    return Result(claim, check, SUPPORTED, ok_detail, ok_spans)


def check_title_role(board_key, raw, posting_id, role, target_titles):
    """Matrix row "The title names a target role": the whole title from the saved response,
    then the whole title against the seniority lists (the audit's row 36 case)."""
    claim = f"The title names a target role: {role}."
    job, missing = _posting(board_key, raw, posting_id, claim, "span lookup: whole title")
    if missing:
        return missing
    title = own_text(board_key, job)["title"]
    if title is None:
        return Result(claim, "span lookup: whole title", INSUFFICIENT, "the saved response has no title")
    if role.lower() not in (t.lower() for t in target_titles):
        return Result(claim, "span lookup: whole title", CONTRADICTED, f"{role!r} is not one of the persona's target titles",
                      extra={"claimed": role, "found": title})
    start = title.lower().find(role.lower())
    if start < 0:
        return Result(claim, "span lookup: whole title", CONTRADICTED, f"the title does not contain {role!r}",
                      [_span("title", title, 0, len(title))], extra={"claimed": role, "found": title})
    return _seniority_result(claim, "span lookup: whole title", title, target_titles,
                             f"the title contains {role!r} and no seniority word",
                             [_span("title", title, start, start + len(role))])


def check_no_seniority(board_key, raw, posting_id, target_titles):
    """Matrix row "The title has no seniority word", with the wider list (E3)."""
    claim = "The title has no seniority word."
    job, missing = _posting(board_key, raw, posting_id, claim, "span lookup: wider seniority list")
    if missing:
        return missing
    title = own_text(board_key, job)["title"]
    if title is None:
        return Result(claim, "span lookup: wider seniority list", INSUFFICIENT, "the saved response has no title")
    return _seniority_result(claim, "span lookup: wider seniority list", title, target_titles,
                             "no word from either seniority list is in the whole title",
                             [_span("title", title, 0, len(title))])


# ---------------------------------------------------------------- years

_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
                 "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
                 "fifteen": 15, "twenty": 20}
_NUM = r"(?:\d{1,2}(?:\.\d+)?|" + "|".join(_NUMBER_WORDS) + r")"
# A stated number of years: digits, a decimal or a number in words, then optionally "+", "or more",
# "plus" or a range to a second number, then "year(s)" or "yr(s)". The minimum is the first number.
_YEARS = re.compile(rf"(?<![\w.])(?P<low>{_NUM})(?:\s*\+|\s+or\s+more|\s+plus|\s*(?:-|–|—|to)\s*{_NUM}\s*\+?)?"
                    r"\s*(?:years?|yrs?)(?!\w)", re.IGNORECASE)
# A span states a requirement only when experience or requirement language ties it: the word
# "experience" within four words after it ("5+ years of relevant product experience", "5 years'
# experience"), or "at least", "minimum (of)", "min.", "require(s/d)", "requirement(s)" or
# "experience (of)" right before it ("at least 4 years", "Minimum requirements 8+ years").
# An untied span, such as company history ("over the past 10 years", "ten years"), decides nothing.
_TIED_AFTER = re.compile(r"(?:'|’)?\s+(?:of\s+)?(?:(?!(?:and|but|our|we)\b)[\w/&-]+\s+){0,4}?experience(?!\w)",
                         re.IGNORECASE)  # "10 years and our experience team" is not tied
_TIED_BEFORE = re.compile(r"(?<!\w)(?:at\s+least|(?:a\s+)?minimum(?:\s+of)?|min\.|requires?|required|"
                          r"requirements?|experience(?:\s+of)?)\s*[:\-–—]?\s*$", re.IGNORECASE)
# The restated claim's wider search adds "years of experience" (and its variants) with no figure.
_YEARS_NO_FIGURE = re.compile(r"(?<!\w)(?:years?|yrs?)(?:'|’)?\s+(?:of\s+)?(?:relevant\s+|professional\s+|work\s+)?"
                              r"experience(?!\w)", re.IGNORECASE)


def _low(span_text):
    low = _YEARS.match(span_text)["low"].lower()
    return float(_NUMBER_WORDS[low]) if low in _NUMBER_WORDS else float(low)


def _tied(text, match):
    return bool(_TIED_AFTER.match(text, match.end()) or _TIED_BEFORE.search(text[max(0, match.start() - 40):match.start()]))


def check_years(board_key, raw, posting_id, max_years=3):
    """Matrix row "The posting asks for no more than 3 years of experience".

    Only a span tied to experience or requirement language states a requirement (see _TIED_*).
    supported: every tied span states a minimum of at most max_years.
    contradicted: every tied span states a minimum above it.
    insufficient: tied spans disagree (cited both ways), or no span states a requirement. Then
    the claim is restated as "the text states no number of years" and checked by the wider
    search (every number of years, tied or not, and "years of experience" with no figure):
    supported only when it finds nothing; any hit makes it insufficient, with the span. A hit
    never makes it contradicted (EVIDENCE_MATRIX years row, E2).
    """
    claim = f"The posting asks for no more than {max_years} years of experience."
    check = "span lookup: stated years"
    job, missing = _posting(board_key, raw, posting_id, claim, check)
    if missing:
        return missing
    fields = own_text(board_key, job)
    text = fields["text"]
    if text is None:
        return Result(claim, check, INSUFFICIENT, "the saved response has no text")
    matches = list(_YEARS.finditer(text))
    tied = [m for m in matches if _tied(text, m)]
    within = [_span("text", text, m.start(), m.end()) for m in tied if _low(m.group(0)) <= max_years]
    above = [_span("text", text, m.start(), m.end()) for m in tied if _low(m.group(0)) > max_years]
    if within and above:
        return Result(claim, check, INSUFFICIENT,
                      "cannot tell: requirement spans disagree, some within the limit and some above it", within + above)
    if above:
        return Result(claim, check, CONTRADICTED, f"the text states a requirement above {max_years} years", above,
                      extra={"claimed": f"no more than {max_years} years", "found": ", ".join(s["text"] for s in above)})
    if within:
        return Result(claim, check, SUPPORTED, f"the text states a requirement of at most {max_years} years", within)
    restated_claim = "The text states no number of years."
    hits = [_span("text", text, m.start(), m.end()) for m in matches] + \
           [_span("text", text, m.start(), m.end()) for m in _YEARS_NO_FIGURE.finditer(text)]
    restated = (Result(restated_claim, "wider search: years", INSUFFICIENT,
                       "the wider search found a span about years", sorted(hits, key=lambda s: s["start"]))
                if hits else
                Result(restated_claim, "wider search: years", SUPPORTED,
                       "the wider search (digits, decimals, numbers in words, 'years of experience') found nothing"))
    detail = ("years are mentioned, but no span ties them to experience or a requirement" if matches
              else "no span states a number of years")
    return Result(claim, check, INSUFFICIENT, detail, restated=restated)


# ---------------------------------------------------------------- skills

def check_skill(board_key, raw, posting_id, skill):
    """Matrix row "The role calls for {skill}", under FILTER.md §2: a word being present supports
    only "the word is there". So the claim as worded is always insufficient, and the check
    supports the restated claim "The text mentions {skill}." when the whole skill string is in the
    posting's own cleaned text, case-insensitively as F2 matches, with no stemming or near-match
    ("roadmap" is not "roadmapping"). Absent, the restated claim is contradicted: the whole text
    is the evidence for what the text mentions."""
    claim, restated_claim = f"The role calls for {skill}.", f"The text mentions {skill}."
    check = "span lookup: skill in the text"
    job, missing = _posting(board_key, raw, posting_id, claim, check)
    if missing:
        return missing
    text = own_text(board_key, job)["text"]
    if text is None:
        restated = Result(restated_claim, check, INSUFFICIENT, "the saved response has no text")
    else:
        start = text.lower().find(skill.lower())
        restated = (Result(restated_claim, check, CONTRADICTED, f"the text does not contain {skill!r}",
                           extra={"claimed": skill, "found": "not in the text"})
                    if start < 0 else
                    Result(restated_claim, check, SUPPORTED, f"the text contains {skill!r}",
                           [_span("text", text, start, start + len(skill))]))
    return Result(claim, check, INSUFFICIENT,
                  "a word being present supports only that the word is there (FILTER.md §2), not that the role "
                  "calls for it; the restated claim is checked instead", restated=restated)


# ---------------------------------------------------------------- location and URL

def check_location(board_key, raw, posting_id, printed, term=None):
    """Matrix row "Location or remote status": the location re-extracted from the raw response.

    printed: the location string the summary shows, or NOT_STATED. term: the location word the
    "workable" claim rests on (for example "New York" or "Remote"), found in the raw field as a
    case-insensitive substring, as F4 matches it.
    """
    claim = f"Location: {printed}" + (f" (workable: {term})" if term else "")
    check = "span lookup: raw location field"
    job, missing = _posting(board_key, raw, posting_id, claim, check)
    if missing:
        return missing
    location = raw_location(board_key, job)
    if printed == NOT_STATED:
        if location is None:
            return Result(claim, check, SUPPORTED, "the response holds no location field")
        return Result(claim, check, CONTRADICTED, "the response holds a location field",
                      [_span("location", location, 0, len(location))], extra={"claimed": NOT_STATED, "found": location})
    if location is None:
        return Result(claim, check, INSUFFICIENT, "the response holds no location field, so no span states this one")
    whole = [_span("location", location, 0, len(location))]
    if printed != location:
        if _squash(printed) != _squash(location):
            return Result(claim, check, CONTRADICTED,
                          f"the summary shows {printed!r}; the raw field is {location!r}", whole,
                          extra={"claimed": printed, "found": location})
    if term is not None:
        start = location.lower().find(term.lower())
        if start < 0:
            return Result(claim, check, CONTRADICTED, f"the raw location field does not contain {term!r}", whole,
                          extra={"claimed": term, "found": location})
        whole = [_span("location", location, start, start + len(term))]
    detail = "the summary's location is the raw field" + ("" if printed == location else ", apart from whitespace")
    return Result(claim, check, SUPPORTED, detail, whole)


def check_url(board_key, raw, posting_id, printed):
    """Matrix row "The posting's URL": absolute_url (Greenhouse) or jobUrl (Ashby), character for character."""
    name = "absolute_url" if ats_of(board_key) == "greenhouse" else "jobUrl"
    claim, check = f"URL: {printed}", f"field lookup: {name}"
    job, missing = _posting(board_key, raw, posting_id, claim, check)
    if missing:
        return missing
    value = job.get(name)
    if not isinstance(value, str) or not value:
        return Result(claim, check, INSUFFICIENT, f"the saved response has no {name}")
    if printed != value:
        return Result(claim, check, CONTRADICTED, f"the summary shows {printed!r}; {name} is {value!r}",
                      extra={"claimed": printed, "found": value})
    return Result(claim, check, SUPPORTED, f"{name} matches character for character")


def check_title(board_key, raw, posting_id, printed):
    """The title row (EVIDENCE_MATRIX.md, added after v1.2 at Prasad's decision, 2026-11-27): the
    title in the summary must be the saved response's title field, character for character, as
    the URL row's field lookup reads its field. Both ATSs name the field "title"."""
    claim, check = f"Title: {printed}", "field lookup: title"
    job, missing = _posting(board_key, raw, posting_id, claim, check)
    if missing:
        return missing
    value = job.get("title")
    if not isinstance(value, str) or not value:
        return Result(claim, check, INSUFFICIENT, "the saved response has no title")
    if printed != value:
        return Result(claim, check, CONTRADICTED, f"the summary shows {printed!r}; title is {value!r}",
                      extra={"claimed": printed, "found": value})
    return Result(claim, check, SUPPORTED, "title matches character for character")


# ---------------------------------------------------------------- pay and work-authorization quotes

def _terms(*phrases):
    return [re.compile(re.escape(p), re.IGNORECASE) for p in phrases]


# The wider searches behind "not stated" (E2): the producer's phrases, written here again, plus
# the matrix's additions. Case-insensitive substrings, except OTE, which is a whole word in
# capitals so that "remote" and "note" are not hits.
WIDER_PAY = _terms("salary", "pay range", "base pay", "compensation range",
                   "compensation", "per year", "per hour", "annually") + [
    re.compile(r"\$\s?\d"), re.compile(r"(?<!\w)OTE(?!\w)")]
WIDER_WORK_AUTHORIZATION = _terms("sponsor", "visa", "work authorization", "authorized to work",
                                  "work permit", "right to work", "eligible to work", "immigration",
                                  "H-1B", "citizen", "green card", "permanent resident")
_WIDER_SEARCH = {"pay": WIDER_PAY, "work_authorization": WIDER_WORK_AUTHORIZATION}
_FIGURE = re.compile(r"\$?\d[\d,]*(?:\.\d+)?(?:[kKmM](?!\w))?%?")


def figures(printed):
    """Every figure a summary line prints: digits, with any $, commas, decimals, k/M or %."""
    return [m.group(0).rstrip(",") for m in _FIGURE.finditer(printed or "")]


def check_quotes(board_key, raw, posting_id, kind, quotes, printed=""):
    """Matrix rows "Pay" and "Work authorization or sponsorship".

    quotes: the producer's quotes (agent/quotes.py: dicts with sentence, field, start and end,
    the offsets in the cleaned field), plain sentences, or NOT_STATED. printed: what the summary
    prints for this claim. A quote with offsets must be exactly those characters of its field; a
    plain sentence must appear word for word in the posting's own text; every
    figure printed must appear exactly in a quoted sentence. "not stated" is checked by the
    wider search; any hit makes it insufficient, reported with the span.
    """
    if kind not in _WIDER_SEARCH:
        raise CheckInputError(f"kind must be one of {', '.join(_WIDER_SEARCH)}, not {kind!r}")
    claim = f"{kind}: " + (NOT_STATED if quotes == NOT_STATED else f"{len(quotes)} quoted sentence(s)")
    check = f"span lookup: {kind} quote"
    job, missing = _posting(board_key, raw, posting_id, claim, check)
    if missing:
        return missing
    fields = own_text(board_key, job)
    shown = figures(printed)
    if quotes == NOT_STATED:
        if shown:
            return Result(claim, check, CONTRADICTED,
                          "the summary prints " + ", ".join(shown) + " but quotes nothing it could come from",
                          extra={"claimed": ", ".join(shown), "found": NOT_STATED})
        hits = _search(fields, _WIDER_SEARCH[kind])
        if hits:
            return Result(claim, "wider search: " + kind, INSUFFICIENT,
                          f"the wider search found {len(hits)} span(s), so 'not stated' cannot be told", hits)
        return Result(claim, "wider search: " + kind, SUPPORTED, "the wider search found nothing in the posting's own text")
    if not isinstance(quotes, (list, tuple)) or not quotes:
        raise CheckInputError("quotes must be a non-empty list of quotes, or 'not stated'")
    spans, sentences = [], []
    for quote in quotes:
        if isinstance(quote, dict):
            sentence, name, begin, finish = quote.get("sentence"), quote.get("field"), quote.get("start"), quote.get("end")
            if not isinstance(sentence, str) or not sentence or name not in fields \
                    or not all(isinstance(n, int) and not isinstance(n, bool) for n in (begin, finish)):
                raise CheckInputError("a quote must give sentence, field, start and end")
            value = fields[name]
            if value is None or value[begin:finish] != sentence or begin < 0:
                elsewhere = any(v and sentence in v for v in fields.values())
                return Result(claim, check, CONTRADICTED,
                              f"a quote is not at its recorded offsets {begin}-{finish} in the {name}"
                              + (" (the words are elsewhere in the text)" if elsewhere else
                                 ", and is not in the posting's own text word for word"),
                              extra={"quote": sentence, "claimed": sentence, "found": f"not at {name} {begin}-{finish}"})
            spans.append(_span(name, value, begin, finish))
        elif isinstance(quote, str) and quote:
            sentence = quote
            where = next(((n, v.find(quote)) for n, v in fields.items() if v and quote in v), None)
            if where is None:
                return Result(claim, check, CONTRADICTED,
                              "a quoted sentence is not in the posting's own text word for word",
                              extra={"quote": quote, "claimed": quote, "found": "not in the posting's own text"})
            spans.append(_span(where[0], fields[where[0]], where[1], where[1] + len(quote)))
        else:
            raise CheckInputError("a quote must be a sentence or a dict with sentence, field, start and end")
        sentences.append(sentence)
    unquoted = [figure for figure in shown if not any(figure in sentence for sentence in sentences)]
    if unquoted:
        return Result(claim, check, CONTRADICTED,
                      "printed figure(s) not in any quoted sentence: " + ", ".join(unquoted), spans,
                      extra={"claimed": ", ".join(unquoted), "found": " ".join(sentences)})
    return Result(claim, check, SUPPORTED,
                  "every quote is in the posting's own text" + (", and every printed figure is in a quote" if shown else ""),
                  spans)
