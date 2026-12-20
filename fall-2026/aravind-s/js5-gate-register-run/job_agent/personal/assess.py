"""The author's real blockers and the soft catches (PERSONAL.md, Blockers and catches). Each verdict is a record:
anyone can recompute it from the saved answer and the profile.

Where a posting lands, decided in this order:
1. outside your lanes: the title names none of preferences.title_includes; or the role part of the title (before
   the first comma, "|", "(" or spaced dash, as in the course rule) names none of them and names another job
   (ROLE_NOUNS: "FinOps Specialist, Production Engineering", "Senior Consultant - Software"), while a role part that
   names a team or a program lets a later role word count ("New Grad - Software Engineer"); or the role part names
   a word in preferences.outside_lanes and no software word (SOFTWARE_WORDS). Counted on the counts line and
   listed in hidden.md, never in the ranked list.
2. blocked: one of the five blockers below, each shown with the posting's own words. Every one that applies is
   recorded; the digest lists blocked postings with their quotes, so none disappears.
3. a catch: something that makes the role a worse bet but not an impossible one (a senior title, an internship,
   a place outside the list, more years than the profile has, an off-target specialty, a hedged status sentence,
   or a title with no software word (CODE_TITLE_WORDS) whose text names none of the profile's skills).
   Ranked below the fits, with the reason; never dropped (the kit's soft-versus-hard idea).
4. fits: none of the above. The line says why it fits.

The five blockers, the only hard drops:
- start: an immediate start (START_PHRASES), a start "within N days" or weeks, or a sentence about starting whose
  latest future date is before availability.earliest_full_time_start. A sentence that also names a date on or
  after it ("January or June 2027") or leaves it open ("January 2027 and onward") is not a blocker, and past
  dates ("since our start in March 2024") are not read.
- sponsorship: a sentence that says sponsorship is not offered (NO_SPONSORSHIP): a negation up to six words
  before "sponsor..." ("not able to offer visa sponsorship", "no sponsorship"), "without ... sponsorship",
  "sponsorship is not available", "sponsorship: no", or "not eligible for sponsorship". "Whether or not",
  "no matter", "not only" and "if you do not" do not count, nor does a question ("Will you now or in the future
  require sponsorship?"). A refusal limited to other candidates or roles ("for candidates outside the US", "for
  every role") is a quoted catch. Silence about sponsorship is never a blocker.
- status: a sentence with a requirement word ("must", "required", "only", ...) and a status term: U.S. person,
  U.S. citizen or citizenship, U.S. national, green card, permanent resident, a clearance, ITAR or export control.
  An equal-opportunity sentence ("without regard to ... citizenship") does not count, and neither does a green
  card that the employer sponsors. A hedged sentence ("may need to be a U.S. person"), one that calls the status
  a plus ("is beneficial, but not necessary"), or a status term with no requirement word is a catch, quoted.
- cap: an experience ceiling ("no more than 18 months", "less than 2 years", "2 years or less") in a sentence
  about experience, below experience.full_time_months (the months that count for caps, which may be fewer than the
  full-time total). A band ("0-2 years") is not a ceiling.
- graduation: a sentence about candidates graduating whose latest date is before availability.graduation, or a
  title like "New Grad (2026)"; "within the next N months" counts from the run's date. "Graduated within the past
  year" is a note, not a blocker: such postings usually also take students finishing their degree.
"""

from __future__ import annotations

import re
from datetime import date

from .. import rule
from . import places
from .text import NUMBER, SEASON_GRADUATION, SEASON_START, dates, find_word, flat, has_word, number, quote, sentences

START_PHRASES = ("start immediately", "immediate start", "available immediately", "immediately available",
                 "start ASAP", "start as soon as possible", "available to start immediately",
                 "able to start immediately", "ability to start immediately", "can start immediately",
                 "immediate availability", "start date: immediate", "start date: ASAP")
_START_WITHIN = re.compile(rf"\bstart(?:ing)?\b(?:\W+\w+){{0,4}}?\W+within\s+(?P<n>{NUMBER})\s*(?P<unit>days?|weeks?)\b",
                           re.IGNORECASE)
_START_WORD = re.compile(r"\b(?:start|starts|starting|begin|begins|beginning|commence|commences|commencing|"
                         r"onboard|onboarding)\b(?!-up)", re.IGNORECASE)
# A dated sentence about pay, benefits or the hiring process is not about when the job starts
# ("Starting January 2027, Verkada will match a portion of an employee's 401(k) contributions", seen 2026-11-08).
_NOT_A_START = re.compile(r"\$|401\(?k\)?|\b(?:salary|salaries|compensation|pay\s+range|base\s+pay|equity|bonus|"
                          r"benefits?|match|matching|contributions?|insurance|leave|PTO|vacation|holidays?|stipends?|"
                          r"perks?|effective|review\w*|applications?|apply|interview\w*|accepting)\b", re.IGNORECASE)

_SPONSOR = r"sponsor(?:ship|ships|ing|s|ed)?"
_GAP = r"[\s/]+"  # between two words of a window: spaces or a slash, never a comma or a semicolon
_NEG = (r"(?:not|no|unable\s+to|cannot|can\s?not|can['’]t|won['’]t|will\s+not|do\s+not|does\s+not|don['’]t|"
        r"doesn['’]t|never)")
NO_SPONSORSHIP = (
    re.compile(rf"\b{_NEG}\b(?:{_GAP}[\w'’.-]+){{0,5}}?{_GAP}{_SPONSOR}\b", re.IGNORECASE),
    re.compile(rf"\bwithout\b(?:{_GAP}[\w'’.-]+){{0,6}}?{_GAP}{_SPONSOR}\b", re.IGNORECASE),
    re.compile(rf"\b{_SPONSOR}\b(?:{_GAP}[\w'’.-]+){{0,4}}?{_GAP}(?:is\s+|are\s+)?(?:not\s+(?:available|offered|"
               rf"provided|possible|supported|an\s+option)|unavailable)\b", re.IGNORECASE),
    re.compile(rf"\b{_SPONSOR}\b\s*[:–-]\s*(?:no|none|not\s+available|unavailable)\b", re.IGNORECASE),
    re.compile(rf"\b(?:not\s+eligible|ineligible)\s+for\s+(?:[\w-]+\s+){{0,3}}?{_SPONSOR}\b", re.IGNORECASE),
)
NOT_A_REFUSAL = ("whether or not", "no matter", "not only", "if you do not", "if you don't", "regardless of whether")
# A refusal limited to some candidates or some roles does not say it applies to this one (both seen 2026-11-21:
# "We're not able to sponsor new H-1B visas for candidates outside the US."; "we cannot successfully sponsor a
# visa for every role and every candidate."). It is a quoted catch, not a blocker.
_LIMITED_REFUSAL = re.compile(r"\b(?:outside\s+(?:of\s+)?the\s+U\.?\s?S\.?A?|outside\s+(?:of\s+)?the\s+United\s+States|"
                              r"from\s+abroad|overseas|every\s+(?:role|position|candidate)|all\s+(?:roles|positions|"
                              r"candidates)|not\s+always|some\s+(?:roles|positions|cases))(?![A-Za-z])", re.IGNORECASE)
_POSITIVE_SPONSOR = re.compile(r"\bsponsor\w*\b", re.IGNORECASE)
_VISA_WORDS = ("visa", "visas", "H-1B", "H1B", "H-1B1", "immigration", "green card", "green cards", "OPT",
               "work authorization")

STATUS_TERMS = (
    ("U.S. person", r"\bU\.?\s?S\.?\s+persons?\b"),
    ("U.S. citizen", r"\bU\.?\s?S\.?\s+citizens?(?:hip)?\b"),
    ("U.S. citizen", r"\bUnited\s+States\s+citizens?(?:hip)?\b"),
    ("U.S. citizen", r"\bcitizens?\s+of\s+the\s+United\s+States\b"),
    ("citizenship", r"(?<!corporate )(?<!digital )(?<!global )\bcitizenship\b"),
    ("U.S. national", r"\bU\.?\s?S\.?\s+nationals?\b"),
    ("green card", r"\bgreen\s+cards?\b"),
    ("permanent resident", r"\b(?:lawful\s+)?permanent\s+residen(?:t|ts|cy|ce)\b"),
    ("permanent work authorization", r"\bpermanent(?:ly)?\s+(?:work\s+)?authori[sz](?:ation|ed)\b"),
    ("clearance", r"\b(?:security|secret|top\s+secret|ts/sci|ts|dod|doe|government|federal|active|interim|"
                  r"public\s+trust)\s+clearances?\b"),
    ("clearance", r"\bclearances?\s+(?:is\s+|are\s+)?required\b"),
    ("clearance", r"\b(?:obtain|maintain|hold|possess|eligible\s+for|eligibility\s+for)\s+(?:an?\s+|the\s+)?"
                  r"(?:[\w-]+\s+){0,2}clearances?\b"),
    ("TS/SCI", r"\bTS/SCI\b"),
    ("Top Secret", r"\bTop\s+Secret\b"),
    ("ITAR", r"\bITAR\b"),
    ("export control", r"(?<!import/)(?<!import / )\bexport[-\s]controll?(?:ed|s)?\b"),
)
_STATUS = [(name, re.compile(pattern, re.IGNORECASE)) for name, pattern in STATUS_TERMS]
# In a sentence with a status term, "active" or "current" names a status the candidate must already hold
# ("Active US Security Clearance at or above the Secret level", a qualifications bullet seen on 2026-11-08).
_REQUIREMENT = re.compile(r"\b(?:must|required|requires|require|requirement|requirements|only|eligible|eligibility|"
                          r"active|current|hold|holds|possess|possesses|"
                          r"need\s+to\s+be|needs\s+to\s+be|have\s+to\s+be|has\s+to\s+be|limited\s+to|"
                          r"restricted\s+to|ability\s+to\s+obtain|able\s+to\s+obtain|necessary|mandatory|"
                          r"condition\s+of)\b", re.IGNORECASE)
_HEDGE = re.compile(r"\b(?:may|might|could|possibly|some\s+positions|certain\s+positions|where\s+applicable|"
                    r"if\s+applicable)\b", re.IGNORECASE)
# "... clearance is beneficial, but not necessary", "... is a plus" (seen on 2026-11-08): wanted, not required.
_SOFT = re.compile(r"\b(?:a\s+plus|beneficial|preferred|desirable|desired|nice\s+to\s+have|bonus|helpful|"
                   r"advantage|advantageous|ideally|not\s+(?:required|necessary|mandatory|needed))\b", re.IGNORECASE)
_EEO = re.compile(r"(?:discriminat|equal\s+(?:employment\s+)?opportunit|without\s+regard|regardless\s+of|protected|"
                  r"national\s+origin|e-?verify|affirmative\s+action|qualified\s+applicants|all\s+applicants)",
                  re.IGNORECASE)

_UNIT = r"(?P<unit>years?|yrs?|months?)"
CAPS = tuple(re.compile(pattern, re.IGNORECASE) for pattern in (
    rf"\b(?:no|not)\s+more\s+than\s+(?P<n>{NUMBER})\s*\+?\s*{_UNIT}",
    rf"\b(?:less|fewer)\s+than\s+(?P<n>{NUMBER})\s*{_UNIT}",
    rf"\bat\s+most\s+(?P<n>{NUMBER})\s*{_UNIT}",
    rf"\bmaximum\s+(?:of\s+)?(?P<n>{NUMBER})\s*{_UNIT}",
    rf"\b(?P<n>{NUMBER})\s*{_UNIT}\s+(?:of\s+(?:[\w-]+\s+){{0,3}}?experience\s+)?or\s+(?:less|fewer)\b",
    rf"\bunder\s+(?P<n>{NUMBER})\s*{_UNIT}\s+of\s+(?:[\w-]+\s+){{0,2}}?experience\b",
    rf"\b(?:not|cannot|must\s+not)\s+exceed(?:ing)?\s+(?P<n>{NUMBER})\s*{_UNIT}",
))
_EXPERIENCE = re.compile(r"\b(?:experience|industry|professional|full[-\s]time|work\s+history)\b", re.IGNORECASE)

_GRADUATION = re.compile(r"\b(?:graduat\w*|grads?|class\s+of)\b", re.IGNORECASE)
_OPEN_ENDED = re.compile(r"\b(?:or\s+later|or\s+after|and\s+later|and\s+beyond|onwards?|or\s+more\s+recently)\b",
                         re.IGNORECASE)
_CANDIDATE = re.compile(r"\b(?:you|your|candidates?|applicants?|students?|graduating|graduates|grads?|class\s+of|"
                        r"expected|recent|new\s+grad|seniors|completing|complete|completion|conferred|earned?)\b",
                        re.IGNORECASE)
_NEXT = re.compile(rf"\bwithin\s+the\s+(?:next|coming)\s+(?P<n>{NUMBER})\s*(?P<unit>months?|years?)\b", re.IGNORECASE)
_PAST = re.compile(rf"\b(?:within\s+the\s+(?:past|last|previous)\s+(?:{NUMBER}\s*)?(?:months?|years?)|"
                   rf"graduated\s+within|in\s+the\s+(?:past|last)\s+(?:{NUMBER}\s*)?(?:months?|years?))\b",
                   re.IGNORECASE)
_TITLE_GRAD = re.compile(r"\b(?:new\s+grad\w*|graduate|university|campus|early\s+career|class\s+of|grad)\b",
                         re.IGNORECASE)

INTERN_WORDS = ("Intern", "Internship", "Co-op", "Coop")
# Jobs other than engineering. When the role part of a title names one of them, a role word later in the title is
# a team name, not the job ("FinOps Specialist, Production Engineering", "Technical Sourcer, Engineering",
# "Senior Consultant - Software", all seen 2026-11-21).
ROLE_NOUNS = ("Specialist", "Sourcer", "Recruiter", "Manager", "Director", "Analyst", "Consultant", "Coordinator",
              "Designer", "Scientist", "Architect", "Lead", "Executive", "Representative", "Advocate", "Strategist",
              "Partner", "Writer", "Counsel", "Officer", "Administrator", "Technologist", "Producer", "Editor",
              "Generalist", "Planner", "Buyer", "Accountant", "Controller", "Attorney", "Paralegal", "VP", "RVP")
# A role part with one of these is a software role, whatever else it says ("Privacy and Civil Liberties Software
# Engineer" is not a civil-engineering role, seen 2026-11-08), so preferences.outside_lanes does not apply to it.
# "Developer" is not one of them: "Developer Relations" and "Developer Growth" are not software roles (seen 2026-11-21).
SOFTWARE_WORDS = ("Software", "Backend", "Back-end", "Back End", "Full Stack", "Full-Stack", "Fullstack", "SWE", "SDE",
                  "Member of Technical Staff")
# A title with one of these names a software job even when the text names none of the profile's skills (some large
# employers' software postings name no language at all, seen 2026-12-03). A title with none of them whose text also
# names none of the skills is a catch to check, not a fit: "Controls Engineer", "PCB Layout Engineer" and
# "Environmental Health & Safety Engineer" (all seen 2026-12-03) are engineering, but not software.
CODE_TITLE_WORDS = SOFTWARE_WORDS + ("Developer", "Programmer", "Forward Deployed", "Platform", "Infrastructure",
                                     "Infra", "DevOps", "Site Reliability", "SRE", "Cloud", "AI", "LLM", "Agent",
                                     "Agents", "Agentic")
EARLY_TITLE =("New Grad", "New Graduate", "Early Career", "Entry Level", "Entry-Level", "Junior", "University Grad",
               "University Graduate", "Recent Graduate", "Recent Grad", "Campus", "Graduate", "Associate")
EARLY_TEXT = ("new grad", "new graduate", "recent graduate", "early career", "early-career", "entry-level",
              "entry level", "university graduate")


def assess(posting: dict, profile: dict, today: date) -> dict:
    """Where the posting lands (outside, blocked, catch or fits), with the reasons and quotes for it."""
    prefs = profile["preferences"]
    if posting.get("_cannot_tell"):  # FILTER.md v1.0, Section 3: kept with the reason, judged by nobody
        return {"place": "outside", "why": f"cannot tell: {posting['_cannot_tell']}", "blockers": [], "catches": [],
                "fits": [], "notes": []}
    title = posting.get("title") or ""
    part = rule.role_part(title)
    included = next((p for p in prefs["title_includes"] if has_word(part, p)), None)
    if included is None and not any(has_word(part, noun) for noun in ROLE_NOUNS):
        # The role part names a team or a program, not another job ("New Grad - Software Engineer",
        # "High Performance Compute (HPC) Storage Engineer"), so a role word later in the title counts.
        included = next((p for p in prefs["title_includes"] if has_word(title, p)), None)
    software = any(has_word(part, w) for w in SOFTWARE_WORDS)
    outside = None if software else next((w for w in prefs["outside_lanes"] if has_word(part, w)), None)
    if included is None or outside is not None:
        why = (f'the role part of the title says "{outside}"' if outside is not None
               else "the title names none of your roles (preferences.title_includes)")
        return {"place": "outside", "why": why, "blockers": [], "catches": [], "fits": [], "notes": []}
    text = posting.get("descriptionPlain") or ""
    said = sentences(text)
    status = sponsorship_findings(said) + status_findings(said)
    blockers = (start_blockers(title, said, profile, today) + [b for b in status if b["kind"] == "blocker"]
                + cap_blockers(said, profile) + graduation_blockers(title, said, profile, today))
    catches = [c for c in status if c["kind"] == "catch"]
    catches += title_catches(title, prefs)
    kind = posting.get("employmentType")
    wanted = {w.lower() for w in prefs["employment_types"]}
    if isinstance(kind, str) and kind.lower() not in wanted and not any(c["catch"] == "internship" for c in catches):
        catches.append({"catch": "employment type", "why": f'employment type is "{kind}", not full-time'})
    fits_place, where = places.fit(posting, profile)
    if fits_place is not True:
        catches.append({"catch": "location", "why": ("location not stated" if fits_place is None
                                                     else f"outside your locations: {where}")})
    asked = years_asked(said)
    have = profile["experience"]["full_time_years"]
    if asked and asked[0] > have:
        catches.append({"catch": "years", "why": f"asks for {asked[0]}+ years; you have about {_years(have)}",
                        "quote": asked[1]})
    notes = graduation_notes(said)
    if fits_place is True and "not stated" in where:
        notes.append(where)
    if not any(has_word(title, w) for w in CODE_TITLE_WORDS) and not skills_named(title, text, profile):
        catches.append({"catch": "not clearly software",
                        "why": "the title has no software word and the text names none of your skills: check that "
                               "it is a software role"})
    fits = fit_reasons(title, text, said, profile, asked)
    place ="blocked" if blockers else "catch" if catches else "fits"
    return {"place": place, "why": "", "blockers": blockers, "catches": catches, "fits": fits, "notes": notes,
            "where": where}


# The five blockers.

def start_blockers(title: str, said: list, profile: dict, today: date) -> list:
    earliest = profile["availability"]["earliest_full_time_start"]
    limit = (int(earliest[:4]), int(earliest[5:7]))
    found = []
    for sentence in said:
        lowered = sentence.lower()
        phrase = next((p for p in START_PHRASES if p.lower() in lowered), None)
        if phrase is not None:
            found.append(_blocker("start", "descriptionPlain", sentence, find_word(sentence, phrase),
                                  f'an immediate start ("{phrase}"); your earliest start is {earliest}'))
            continue
        within = _START_WITHIN.search(sentence)
        if within:
            found.append(_blocker("start", "descriptionPlain", sentence, within,
                                  f"a start within {within.group('n')} {within.group('unit')}; your earliest start "
                                  f"is {earliest}"))
            continue
        late = _latest_future_start(sentence, today)
        if late is not None and late[:2] < limit:
            found.append(_blocker("start", "descriptionPlain", sentence, None,
                                  f"a start by {late[2]}, before your earliest start {earliest}"))
    late = _latest_future_start(title, today)
    if late is not None and late[:2] < limit:
        found.append(_blocker("start", "title", title, None, f"the title asks for a start by {late[2]}, before "
                                                             f"your earliest start {earliest}"))
    return found


def _latest_future_start(sentence: str, today: date):
    if not _START_WORD.search(sentence) or _NOT_A_START.search(sentence) or _OPEN_ENDED.search(sentence):
        return None  # "Target start dates: January 2027 and onward" (seen 2026-11-21) leaves a later start open
    future = [(y, m, w) for y, m, w in dates(sentence, SEASON_START) if (y, m) >= (today.year, today.month)]
    return max(future, key=lambda d: d[:2]) if future else None


def sponsorship_findings(said: list) -> list:
    """Blockers (a sentence that refuses sponsorship) and catches (a refusal limited to other candidates or roles)."""
    found = []
    for sentence in said:
        lowered = sentence.lower()
        if sentence.rstrip().endswith("?") or any(phrase in lowered for phrase in NOT_A_REFUSAL):
            continue
        match = next((m for m in (p.search(sentence) for p in NO_SPONSORSHIP) if m), None)
        if match and _LIMITED_REFUSAL.search(sentence):
            found.append({"kind": "catch", "catch": "sponsorship", "quote": quote(sentence, match),
                          "why": "limits sponsorship to some candidates or roles: read it"})
        elif match:
            found.append(dict(_blocker("sponsorship", "descriptionPlain", sentence, match,
                                       "says sponsorship is not offered"), kind="blocker"))
    return found


def status_findings(said: list) -> list:
    """Blockers (a status term with a requirement word) and catches (hedged, or no requirement word)."""
    found = []
    for sentence in said:
        terms = [(name, m) for name, pattern in _STATUS for m in [pattern.search(sentence)] if m]
        if not terms or _EEO.search(sentence):
            continue
        sponsored = _POSITIVE_SPONSOR.search(sentence) and not any(p.search(sentence) for p in NO_SPONSORSHIP)
        if sponsored:  # "we sponsor green cards" is good news, not a requirement
            terms = [(n, m) for n, m in terms if n not in ("green card", "permanent resident")]
            if not terms:
                continue
        name, match = terms[0]
        if _REQUIREMENT.search(sentence) and not _HEDGE.search(sentence) and not _SOFT.search(sentence):
            found.append(dict(_blocker("status", "descriptionPlain", sentence, match, f"requires {name}"),
                              kind="blocker"))
        else:
            hedge = ("wanted, not required" if _SOFT.search(sentence) else "hedged" if _HEDGE.search(sentence)
                     else "no requirement word")
            found.append({"kind": "catch", "catch": "status", "why": f"mentions {name} ({hedge}): read it",
                          "quote": quote(sentence, match)})
    return found


def cap_blockers(said: list, profile: dict) -> list:
    have = profile["experience"]["full_time_months"]
    found = []
    for sentence in said:
        if not _EXPERIENCE.search(sentence):
            continue
        for pattern in CAPS:
            match = pattern.search(sentence)
            if not match:
                continue
            months = number(match.group("n")) * (1 if match.group("unit").lower().startswith("month") else 12)
            if months < have:
                found.append(_blocker("cap", "descriptionPlain", sentence, match,
                                      f"caps experience at {months} months; you have about {have}"))
            break
    return found


def graduation_blockers(title: str, said: list, profile: dict, today: date) -> list:
    grad = profile["availability"]["graduation"]
    limit = (int(grad[:4]), int(grad[5:7]))
    found = []
    for sentence in said:
        if not (_GRADUATION.search(sentence) and _CANDIDATE.search(sentence)):
            continue
        ahead = _NEXT.search(sentence)
        if ahead:
            months = number(ahead.group("n")) * (12 if ahead.group("unit").lower().startswith("year") else 1)
            end = today.year * 12 + today.month - 1 + months
            if (end // 12, end % 12 + 1) < limit:
                found.append(_blocker("graduation", "descriptionPlain", sentence, ahead,
                                      f"a graduation window that ends about {end // 12}-{end % 12 + 1:02d}, before "
                                      f"you graduate ({grad})"))
            continue
        named = dates(sentence, SEASON_GRADUATION)
        if named and not _OPEN_ENDED.search(sentence):
            latest = max(named, key=lambda d: d[:2])
            if latest[:2] < limit:
                found.append(_blocker("graduation", "descriptionPlain", sentence, None,
                                      f"a graduation window that ends by {latest[2]}, before you graduate ({grad})"))
    if _TITLE_GRAD.search(title):
        named = dates(title, SEASON_GRADUATION)
        if named and max(named, key=lambda d: d[:2])[:2] < limit:
            found.append(_blocker("graduation", "title", title, None,
                                  f"a new-grad title for an earlier class ({max(named, key=lambda d: d[:2])[2]}); "
                                  f"you graduate {grad}"))
    return found


def graduation_notes(said: list) -> list:
    return [f'says "{quote(s, m)}"' for s in said for m in [_PAST.search(s)]
            if m and _GRADUATION.search(s)][:1]


def _blocker(kind: str, field: str, sentence: str, match, why: str) -> dict:
    return {"blocker": kind, "field": field, "quote": quote(sentence, match), "why": why}


# Catches and reasons.

def title_catches(title: str, prefs: dict) -> list:
    catches = []
    intern = next((w for w in INTERN_WORDS if has_word(title, w)), None)
    if intern:
        catches.append({"catch": "internship", "why": f'the title says "{intern}": not a full-time role'})
    level = next((w for w in prefs["level_words"] if has_word(title, w)), None)
    if level:
        catches.append({"catch": "level", "why": f'the title says "{level}": above new grad or mid level'})
    off = next((w for w in prefs["off_target"] if has_word(title, w)), None)
    if off:
        catches.append({"catch": "off-target", "why": f'the title says "{off}": outside your framing'})
    return catches


def years_asked(said: list):
    """(smallest N, sentence, the words that say it) by the course rule's v0.2 reading of years, skipping
    sentences with a ceiling (a ceiling is a cap, not years asked); or None."""
    found = []
    for sentence in said:
        if any(p.search(sentence) for p in CAPS):
            continue
        found += rule.years_asked(sentence)
    if not found:
        return None
    n, sentence = min(found, key=lambda pair: pair[0])
    words = next((m.group(0) for m in rule.YEARS.finditer(sentence)
                  if number(m.group("n")) == n), f"{n} years")
    return n, sentence, flat(words)


def fit_reasons(title: str, text: str, said: list, profile: dict, asked) -> list:
    """Why the posting fits, as short phrases (the place is shown on its own in the digest line)."""
    reasons = []
    early = next((w for w in EARLY_TITLE if has_word(title, w)), None)
    if early:
        reasons.append(f'title says "{early}"')
    elif re.search(r"\b(?:Engineer|Developer)\s+I\b", title):
        reasons.append("level I title")
    elif any(w in text.lower() for w in EARLY_TEXT):
        reasons.append("text asks for new or recent grads")
    if asked:
        reasons.append(f'asks "{asked[2]}"')
    skills = skills_named(title, text, profile)[:5]
    if skills:
        reasons.append(", ".join(skills))
    if any(_POSITIVE_SPONSOR.search(s) and any(has_word(s, v) for v in _VISA_WORDS)
           and not any(p.search(s) for p in NO_SPONSORSHIP) and not s.rstrip().endswith("?") for s in said):
        reasons.append("mentions visa sponsorship")
    return reasons


def skills_named(title: str, text: str, profile: dict) -> list:
    """The profile's skills (preferences.skills) that the title or the text names, in the profile's order."""
    return [s for s in profile["preferences"]["skills"] if _skill_in(text + " " + title, s)]


def _skill_in(text: str, skill: str) -> bool:
    if len(skill) <= 3:  # "Go", "SQL", "AWS": case matters, or "go" and "aws" would match ordinary words
        return re.search(rf"(?<![A-Za-z0-9]){re.escape(skill)}(?![A-Za-z0-9])", text) is not None
    return has_word(text, skill)


def _years(value) -> str:
    return str(int(value)) if float(value).is_integer() else str(value)


def short(verdict: dict) -> str:
    """The one reason the digest line gives: the first blocker, else the catches, else why it fits."""
    if verdict["place"] == "blocked":
        first = verdict["blockers"][0]
        return f'{first["blocker"]}: "{first["quote"]}"'
    if verdict["place"] == "catch":
        return "; ".join(c["why"] for c in verdict["catches"])
    if verdict["place"] == "outside":
        return verdict["why"]
    return "; ".join(verdict["fits"]) or "passes every check"


__all__ = ["assess", "short", "flat"]
