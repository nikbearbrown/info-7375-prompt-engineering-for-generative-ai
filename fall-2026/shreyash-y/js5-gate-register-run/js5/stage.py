"""The JS5 stage checks S1-S5 (APPROVAL.md section 6): Shreyash's reasons made into rules.

They run after filter v1.1 and before a posting can be offered for a yes. The rules are his
(inputs/answers-round1-2026-12-13.md, A5, A7 and C). How each is read from a posting is Claude Code's
design, pinned by tests/test_js5_stage.py.

  S1  keyword-only  "Having matching technologies in a general list is not enough." Rule 4 recounted
                    without company tech-stack lists, without "open to picking up new technologies (...)"
                    and without React Native as React; and a stated number of years in a technology
                    Alex does not have fails.
  S2  senior        "Alex is not targeting senior-level roles." Senior or Sr in the title.
  S3  authorization A7: cannot sponsor, US citizenship or a clearance is a skip; a work-authorization
                    sentence that is neither clearly yes nor no is escalated to a person (A5, E5).
  S4  dead          the posting's own page asked when the proposal is built: 404 or 410 is a skip; no
                    answer, or no own page (Ashby), is a hold.
  S5  residence     a residence rule naming a place other than Massachusetts is a skip.

Each returns a Check(outcome, detail) with outcome "pass", "skip", "escalate" or "hold"."""
import dataclasses
import html
import json
import pathlib
import re
from html.parser import HTMLParser

from js4 import checks as js4checks, sourcetext

ROOT = pathlib.Path(__file__).resolve().parent.parent
_FILTER = json.loads((ROOT / "filter-v1.1.json").read_text())
ALIASES = _FILTER["rule4_skill_aliases"]          # A2 of v1.1: MySQL, PostgreSQL, Postgres count as SQL
MIN_SKILLS = _FILTER["rule4_min_skills"]          # rule 4 asks for at least 2 of Alex's skills


@dataclasses.dataclass
class Check:
    outcome: str
    detail: str


# ---------------------------------------------------------------------------------------------------
# Reading a posting as blocks, so a list item or a paragraph ends a sentence.

BLOCK_TAGS = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "br", "tr", "td", "th", "section", "table",
              "blockquote", "pre", "dt", "dd"}
LIST_TAGS = {"ul", "ol"}
TECH_HEADING_RE = re.compile(r"(?i)^\W*(?:technologies we use|technologies used|our technologies|tools we use|"
                             r"tools and technologies we use|our (?:tech(?:nology)? )?stack|(?:the |our )?tech(?:nology)?"
                             r" stack|what we use)\b")


class _Blocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []          # (text, list_id or None)
        self.buf = []
        self.lists = []           # stack of list ids
        self.next_id = 0

    def flush(self):
        text = sourcetext.squash("".join(self.buf))
        self.buf = []
        if text:
            self.blocks.append((text, self.lists[0] if self.lists else None))

    def handle_starttag(self, tag, attrs):
        if tag in BLOCK_TAGS or tag in LIST_TAGS:
            self.flush()
        if tag in LIST_TAGS:
            self.lists.append(self.next_id)
            self.next_id += 1

    def handle_endtag(self, tag):
        if tag in BLOCK_TAGS or tag in LIST_TAGS:
            self.flush()
        if tag in LIST_TAGS and self.lists:
            self.lists.pop()

    def handle_data(self, data):
        self.buf.append(data)

    def close(self):
        super().close()
        self.flush()


def html_blocks(markup):
    p = _Blocks()
    p.feed(markup or "")
    p.close()
    return p.blocks


def drop_tech_lists(blocks):
    """Remove a company tech-stack list: a short heading such as "Technologies we use (not exhaustive)"
    and the list that follows it."""
    out, pending, dropping = [], False, None
    for text, list_id in blocks:
        if dropping is not None:
            if list_id == dropping:
                continue
            dropping = None
        if pending and list_id is not None:
            dropping, pending = list_id, False
            continue
        if list_id is None and len(text) < 120 and TECH_HEADING_RE.search(text):
            pending = True
            continue
        if list_id is None:
            pending = False
        out.append((text, list_id))
    return out


def _sentence_end(text):
    return text if re.search(r"[.!?:;]$", text) else text + "."


def posting_blocks(ats, job):
    if ats == "greenhouse":
        return html_blocks(html.unescape(job.get("content") or ""))
    if ats == "lever":
        blocks = [(x, None) for x in re.split(r"\n+", job.get("descriptionPlain") or "") if x.strip()]
        for n, l in enumerate(job.get("lists") or []):
            blocks.append((sourcetext.squash(l.get("text") or ""), None))
            blocks += [(t, 1000 + n) for t, _ in html_blocks(l.get("content") or "")]
        blocks += [(x, None) for x in re.split(r"\n+", job.get("additionalPlain") or "") if x.strip()]
        return blocks
    if ats == "ashby":
        if job.get("descriptionHtml"):
            return html_blocks(job["descriptionHtml"])
        return [(x, None) for x in re.split(r"\n+", job.get("descriptionPlain") or "") if x.strip()]
    raise ValueError(f"unknown ats {ats!r}")


def posting_text(ats, job, tech_lists=True):
    blocks = posting_blocks(ats, job)
    if not tech_lists:
        blocks = drop_tech_lists(blocks)
    return " ".join(_sentence_end(sourcetext.norm(t)) for t, _ in blocks if t.strip())


def other_strings(ats, job):
    """Every other string in the posting's JSON (title, location, metadata...), each read on its own."""
    skip = {"content", "descriptionPlain", "descriptionHtml", "lists", "additionalPlain", "additional",
            "description"}
    out = []

    def walk(v):
        if isinstance(v, str):
            t = sourcetext.norm(sourcetext.html_text(html.unescape(v)) if "<" in v or "&lt;" in v else v)
            if t:
                out.append(t)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    for k, v in job.items():
        if k not in skip:
            walk(v)
    return out


SPLIT_RE = re.compile(r"(?<=[.!?])(?<!\bU\.S\.)(?<!\bSr\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)\s+(?=[A-Z0-9\"'(])")


def sentences(text):
    """JS4's sentence split, except that "U.S." or "Sr." before a capital does not end a sentence."""
    return [s.strip() for s in SPLIT_RE.split(text or "") if s.strip()]


# ---------------------------------------------------------------------------------------------------
# S1, keyword-only

OPEN_TO_RE = re.compile(r"(?i)\b(?:open to|willing(?:ness)? to|eager to|happy to|interest(?:ed)? in)\s+"
                        r"(?:pick(?:ing)? up|learn(?:ing)?|explor(?:e|ing)|work(?:ing)? with|try(?:ing)?)\s+"
                        r"(?:new|other|different|additional)?\s*(?:technologies|languages|tools|frameworks|stacks?)"
                        r"(?:\s*\([^)]*\)|\s+(?:such as|like|including)\s+[^.;]*)?")
NOT_REQUIRED_BEFORE_RE = re.compile(r"(?i)\b(?:bonus|nice[ -]to[ -]have|a plus|preferred|not required|optional)\b")
YEARS = r"(\d+)\s*(?:\+|(?:-|–|—|to)\s*\d+)?\s*\+?\s*(?:years?|yrs?)"
YEARS_OF_X_RE = re.compile(r"(?i)" + YEARS + r"\s+of\s+(?:professional\s+|hands[- ]on\s+|industry\s+|production\s+)?"
                           r"([A-Za-z][\w+#./-]*(?:\s+[A-Za-z][\w+#./-]*){0,2}?)\s+"
                           r"(?:development\s+|engineering\s+|programming\s+|software\s+)?experience")
YEARS_WITH_X_RE = re.compile(r"(?i)" + YEARS + r"\s+(?:of\s+)?(?:professional\s+|hands[- ]on\s+)?experience\s+"
                             r"(?:with|in|using|writing|building(?:\s+with)?)\s+([^.;:]{1,80})")
TECHNOLOGIES = ["Android", "iOS", "Kotlin", "Swift", "Objective-C", "Java", "Go", "Golang", "Rust", "C++", "C#",
                ".NET", "Ruby", "Rails", "PHP", "Scala", "Elixir", "Erlang", "Haskell", "Clojure", "Flutter", "Dart",
                "React Native", "Unity", "Unreal", "Salesforce", "Apex", "SAP", "ABAP", "COBOL", "Perl", "MATLAB",
                "Verilog", "VHDL", "Kubernetes", "Terraform", "Spark", "Hadoop", "Node.js", "Angular", "Vue",
                "Django", "Spring", "Python", "TypeScript", "JavaScript", "React", "SQL", "MySQL", "PostgreSQL",
                "Postgres", "FastAPI", "PyTorch", "TensorFlow", "Docker", "AWS", "GCP", "Azure", "LangGraph", "RAG"]


def _skill_rx(name):
    flags = 0 if (name.isupper() and len(name) <= 4) else re.IGNORECASE
    tail = r"(?!\s+Native)" if name.lower() == "react" else ""
    return re.compile(r"(?<![A-Za-z0-9+#])" + re.escape(name) + r"(?![A-Za-z0-9+#])" + tail, flags)


def _alex_skills(persona):
    out = {}
    for s in persona["skills"]:
        out[s] = [_skill_rx(n) for n in [s] + ALIASES.get(s, [])]
    return out


def _requirement_text(text):
    """The text with tech-stack sentences cut at their heading and 'open to picking up...' removed."""
    kept = []
    for s in sentences(text):
        m = re.search(r"(?i)\b(?:technologies we use|technologies used|our technologies|tools we use|"
                      r"our (?:tech(?:nology)? )?stack|tech(?:nology)? stack)\b", s)
        if m:
            s = s[:m.start()]
        kept.append(OPEN_TO_RE.sub(" ", s))
    return " ".join(kept)


def skills_counted(text, persona):
    req = _requirement_text(text)
    return sorted(skill for skill, rxs in _alex_skills(persona).items() if any(rx.search(req) for rx in rxs))


def _techs_named(fragment):
    """Technologies named in a years requirement, matched with their case ("go to market" is not Go)."""
    return [t for t in TECHNOLOGIES if re.search(r"(?<![A-Za-z0-9+#])" + re.escape(t) + r"(?![A-Za-z0-9+#])"
                                                 + (r"(?!\s+Native)" if t == "React" else ""), fragment)]


def _alex_has(tech, persona):
    for skill, rxs in _alex_skills(persona).items():
        if any(rx.fullmatch(tech) for rx in rxs) or skill.lower() == tech.lower():
            return True
    return False


def years_requirements_failed(text, persona):
    failed = []
    for s in sentences(_requirement_text(text)):
        for rx in (YEARS_OF_X_RE, YEARS_WITH_X_RE):
            for m in rx.finditer(s):
                if NOT_REQUIRED_BEFORE_RE.search(s[:m.start()]):
                    continue
                techs = _techs_named(m.group(2))
                if techs and not any(_alex_has(t, persona) for t in techs):
                    failed.append(f"asks for {m.group(0).strip()!r}; Alex has none of {', '.join(techs)}")
    return list(dict.fromkeys(failed))


def s1(text, persona):
    failed = years_requirements_failed(text, persona)
    if failed:
        return Check("skip", "; ".join(failed))
    counted = skills_counted(text, persona)
    if len(counted) < MIN_SKILLS:
        return Check("skip", f"outside a company tech list, the ad asks for {len(counted)} of Alex's skills "
                             f"({', '.join(counted) or 'none'}); rule 4 needs {MIN_SKILLS}")
    return Check("pass", f"the ad itself asks for {', '.join(counted)}")


# ---------------------------------------------------------------------------------------------------
# S2, senior

SENIOR_RE = re.compile(r"(?i)\b(?:senior|sr|snr)\b\.?")


def s2(title):
    m = SENIOR_RE.search(title or "")
    if m:
        return Check("skip", f"the title says {m.group(0)!r}: a senior-level role")
    return Check("pass", "the title does not say Senior or Sr")


# ---------------------------------------------------------------------------------------------------
# S3, work authorization

CLEARANCE_RE = re.compile(r"(?i)\b(?:security clearance|ts/sci|top secret|secret clearance|clearance)\b")
AUTH_RE = re.compile(js4checks.WIDE_SPONSOR_RE.pattern + r"|" + CLEARANCE_RE.pattern[4:])
NO_SPONSOR_RES = [
    re.compile(r"(?i)\b(?:unable|not able|cannot|can ?not|can't|won't|will not|do(?:es)? not|don't|doesn't|"
               r"must not|are not|is not)\b[^.]{0,40}?\bsponsor"),
    re.compile(r"(?i)\bwithout\b[^.]{0,30}?\bsponsor"),
    re.compile(r"(?i)\bsponsor\w*\b[^.]{0,30}?\b(?:is|are|will be)\s+not\b"),
    re.compile(r"(?i)\bno\s+(?:visa\s+|immigration\s+|h-?1b\s+|employment\s+)?sponsor"),
    re.compile(r"(?i)\bnot\s+(?:eligible|available)\s+for\s+(?:visa\s+)?sponsor"),
]
CITIZEN_RES = [
    re.compile(r"(?i)\b(?:must|required|requires|only)\b[^.]{0,60}?\bu\.?\s?s\.?\s+(?:citizen\w*|persons?)\b"),
    re.compile(r"(?i)\bu\.?\s?s\.?\s+(?:citizen\w*|persons?)\b[^.]{0,40}?\b(?:required|only|must)\b"),
    re.compile(r"(?i)\bcitizenship\b[^.]{0,30}?\brequired\b"),
]
CLEARANCE_REQ_RE = re.compile(r"(?i)(?:\b(?:required|must|obtain|maintain|active|hold|eligib\w*)\b[^.]{0,60}?" +
                              CLEARANCE_RE.pattern[4:] + r"|" + CLEARANCE_RE.pattern[4:] +
                              r"[^.]{0,40}?\b(?:required|must|is a requirement)\b)")
SPONSORS_RES = [
    re.compile(r"(?i)\bsponsorship\s+(?:is\s+)?(?:available|offered|provided)\b"),
    re.compile(r"(?i)\bwe\s+(?:will|can|do)\s+sponsor\b"),
    re.compile(r"(?i)\b(?:will|can|able to)\s+(?:provide|offer)\s+(?:visa\s+)?sponsorship\b"),
    re.compile(r"(?i)\bopen to sponsor"),
]
ONLY_EVERIFY_RE = re.compile(r"(?i)e-?verify")


def s3(text):
    skips, unclear, yes = [], [], []
    segments = text if isinstance(text, list) else [text]
    for s in (x for seg in segments for x in sentences(seg)):
        if not AUTH_RE.search(s) or js4checks.EEO_RE.search(s):
            continue
        hits = AUTH_RE.findall(s)
        if all(ONLY_EVERIFY_RE.fullmatch(h or "") for h in hits):
            continue
        if any(rx.search(s) for rx in NO_SPONSOR_RES):
            skips.append(f"cannot sponsor: {s[:200]!r}")
        elif any(rx.search(s) for rx in CITIZEN_RES):
            skips.append(f"US citizenship: {s[:200]!r}")
        elif CLEARANCE_REQ_RE.search(s):
            skips.append(f"security clearance: {s[:200]!r}")
        elif any(rx.search(s) for rx in SPONSORS_RES):
            yes.append(s[:200])
        else:
            unclear.append(s[:200])
    if skips:
        return Check("skip", "; ".join(skips[:3]) + " (A7)")
    if yes:
        return Check("pass", f"the posting says it sponsors: {yes[0]!r}")
    if unclear:
        return Check("escalate", "a work-authorization sentence that is not clearly yes or no; a person who knows "
                                 f"immigration must read it (A5, E5): {unclear[0]!r}")
    return Check("pass", "no sentence about sponsorship, citizenship or clearance, apart from non-discrimination text")


# ---------------------------------------------------------------------------------------------------
# S4, dead

def s4(status):
    if status == 200:
        return Check("pass", "its own page answered 200 when the proposal was built")
    if status in (404, 410):
        return Check("skip", f"its own page answered {status}: the board no longer serves it")
    if status is None:
        return Check("hold", "its own page was not asked (Ashby has no single-posting endpoint): not checked")
    return Check("hold", f"its own page answered {status}: not checked")


# ---------------------------------------------------------------------------------------------------
# S5, residence

US_STATES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
             "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana",
             "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana",
             "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina",
             "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina",
             "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia",
             "Wisconsin", "Wyoming", "District of Columbia"]
STATES_RE = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in US_STATES) + r")\b")
RESIDE_RULE_RE = re.compile(r"(?i)\b(?:(?:must|required to|need to|needs to|should|have to|has to|will need to)\s+"
                            r"(?:currently\s+)?(?:live|reside|be\s+(?:located|based|a\s+resident))|"
                            r"reside\s+in\s+one\s+of|residents?\s+of|"
                            r"(?:open|limited|restricted)\s+to\s+(?:candidates|applicants|residents)\s+"
                            r"(?:who\s+(?:live|reside)|located|based|living|residing)\s+in)\b")


def s5(text, persona):
    home = persona.get("location") or "Boston, MA"
    for s in sentences(text):
        if not RESIDE_RULE_RE.search(s):
            continue
        if js4checks.BOSTON_RE.search(s):
            continue
        places = sorted(set(STATES_RE.findall(s)) | {m.group(0) for m in js4checks.OTHER_PLACES_RE.finditer(s)})
        if places:
            return Check("skip", f"a residence rule names {', '.join(places)}, not Massachusetts, where Alex "
                                 f"lives ({home}): {s[:200]!r}")
    return Check("pass", "no residence rule that leaves out Massachusetts")


# ---------------------------------------------------------------------------------------------------

ORDER = ("skip", "escalate", "hold", "pass")


def check_posting(ats, token, job, persona, own_page_status):
    title = sourcetext.fields(ats, job)["title"] or ""
    everything = [posting_text(ats, job)] + other_strings(ats, job)
    results = {"S1": s1(posting_text(ats, job, tech_lists=False), persona), "S2": s2(title), "S3": s3(everything),
               "S4": s4(own_page_status), "S5": s5(posting_text(ats, job), persona)}
    worst = min((c.outcome for c in results.values()), key=ORDER.index)
    reason = "; ".join(f"{n} {c.outcome}: {c.detail}" for n, c in results.items() if c.outcome == worst) \
        if worst != "pass" else "S1-S5 passed"
    return {"outcome": "offer" if worst == "pass" else worst, "reason": reason,
            "checks": {n: {"outcome": c.outcome, "detail": c.detail} for n, c in results.items()}}
