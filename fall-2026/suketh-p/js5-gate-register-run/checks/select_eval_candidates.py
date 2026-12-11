"""Pick real eval candidates by the student's criteria in APPROVAL.md, before any filter verdict.

APPROVAL.md ("Evaluation and change test") asks for up to 12 live candidates: 3 confirmed
unavailable postings, 3 location mismatches, 2 explicit authorization mismatches, 2 keyword-only
matches and 2 genuine keep controls. When the live data has fewer cases in a group, the actual
count is recorded.

This script shares no code with the filter or the posting readers. It imports only the standard
library, reads the raw files itself and runs in isolated mode (python3 -I). Its word lists come
from documents, not from code: the level words of persona/alex_morgan.json and FILTER.md, and
FILTER.md's two topic lists.

Each group in one rule (Claude Code's reading of the student's criteria):
- unavailable: listed in the earlier capture, missing from this one, and HTTP 404 at its own
  address in the lookup run. Engineer or developer titles come first.
- location: an engineer or developer title with no level word and a topic in the title. The
  location names no U.S. place, and it names somewhere else.
- authorization: an engineer or developer title, or a topic in the title, with no level word. The
  location names a U.S. place. The text refuses sponsorship or requires citizenship or a
  clearance.
- keyword-only: an engineer or developer title with no level word, a U.S. place and no refusal or
  requirement. The title's only topic is "ai", or the title has no topic and the text has exactly
  one topic phrase. One of each kind comes before a second of either.
- keep: an engineer or developer title with no level word and a topic other than "ai" in the
  title, a U.S. place, no refusal or requirement, and no "N years" with N of 3 or more.

Within a group, postings are ordered by the SHA-256 of "<seed>:<board>:<key>" and taken one board
at a time: each board's first before any board's second. Eval IDs E01, E02, ... follow the
SHA-256 of "<seed>:eval:<board>:<key>", so the groups are mixed in the label sheet.

Usage, from the JS5 folder:
    python3 -I checks/select_eval_candidates.py --capture runs/2026-12-11-live-1 \\
        --lookups runs/2026-12-11-lookups-1 --earlier runs/2026-11-24-js3-corpus \\
        --seed 20261210 --out eval
"""

import argparse
import gzip
import hashlib
import html
import json
import re
from pathlib import Path

WANTED = {"unavailable": 3, "location": 3, "authorization": 2, "keyword-only": 2, "keep": 2}
RULES = {
    "unavailable": "listed in the earlier capture, missing from this one, and HTTP 404 at its own address; "
                   "engineer or developer titles first",
    "location": "engineer or developer title, no level word, a topic in the title; the location names no U.S. "
                "place and names somewhere else",
    "authorization": "engineer or developer title or a topic in the title, no level word, a U.S. place; the text "
                     "refuses sponsorship or requires citizenship or a clearance",
    "keyword-only": "engineer or developer title, no level word, a U.S. place, no refusal or requirement; the "
                    "title's only topic is \"ai\", or the text has exactly one topic phrase and the title none",
    "keep": "engineer or developer title, no level word, a topic other than \"ai\" in the title, a U.S. place, "
            "no refusal or requirement, no \"N years\" with N of 3 or more",
}
LEVEL = r"senior|sr|staff|principal|lead|manager|director|head|intern|internship"
ROLE = r"engineer|developer"
TITLE_TOPICS = ("machine learning", "ml", "ai", "inference", "model serving", "data engineer", "data platform",
                "data infrastructure")
TEXT_TOPICS = ("machine learning", "model inference", "model serving", "ml infrastructure", "data pipelines",
               "data pipeline", "data platform")
STATES = ("Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
          "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
          "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri",
          "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York",
          "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
          "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
          "West Virginia", "Wisconsin", "Wyoming", "District of Columbia")
CODES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC "
         "ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split()

US_PLACE = re.compile(r"United States|\bUSA\b|\bU\.S\.|\bUS\b|\b(?:%s)\b|,\s*(?:%s)\b"
                      % ("|".join(STATES), "|".join(CODES)))
UNRESOLVED = re.compile(r"\b(?:remote|friendly|travel|required|hybrid|anywhere|flexible|in-office|office|or|and)\b",
                        re.I)
REFUSAL = re.compile(r"\b(?:not|unable to|cannot|can't|can’t|won't|won’t|will not)\b[^.]{0,40}?\bsponsor", re.I)
REQUIREMENT = re.compile(r"citizenship[^.]{0,60}\brequired\b|\brequire[sd]?\b[^.]{0,60}\bcitizenship"
                         r"|\bTS/SCI\b|clearances?\b[^.]{0,40}\brequired\b|\brequire[sd]?\b[^.]{0,60}\bclearance"
                         r"|\bmust (?:be|hold)\b[^.]{0,40}\b(?:citizens?|clearance)", re.I)
YEARS = re.compile(r"\b(\d{1,2})\s*\+?\s*(?:or more\s+|plus\s+)?years?\b", re.I)
PAY = re.compile(r"[$£€]\s?\d[\d,]*(?:\.\d+)?[kK]?\s*(?:[-–—]|to)\s*[$£€]?\s?\d[\d,]*(?:\.\d+)?[kK]?"
                 r"(?:\s+(?:USD|GBP|EUR|CAD))?")
def words(terms, flags=0):
    """A pattern for whole words or word sequences, longest first (on lowercased text unless flags say)."""
    alternatives = "|".join(re.escape(term) for term in sorted(terms, key=len, reverse=True))
    return re.compile(r"(?<![a-z0-9])(?:%s)(?![a-z0-9])" % alternatives, flags)


LEVEL_WORDS, ROLE_WORDS = words(LEVEL.split("|")), words(ROLE.split("|"))
TEXT_TOPIC_WORDS = words(TEXT_TOPICS)
PASSAGES = {
    "topic": (words(TEXT_TOPICS, re.I), 2),
    "location": (re.compile(r"\bremote\b|\bhybrid\b|in[- ]office|relocat|\btravel", re.I), 2),
    "authorization": (re.compile(r"sponsor|visa|citizen|clearance|work authori[sz]ation|authorized to work"
                                 r"|right to work|immigration", re.I), 4),
    "experience": (YEARS, 3),
}


def plain(markup):
    text = re.sub(r"<[^>]+>", " ", markup)
    return " ".join(html.unescape(text).split())


def title_topics(title):
    lowered = title.lower()
    return {topic for topic in TITLE_TOPICS if words([topic]).search(lowered)}


def engineer_title(title):
    lowered = title.lower()
    return bool(ROLE_WORDS.search(lowered)) and not LEVEL_WORDS.search(lowered)


def names_us_place(location):
    return bool(US_PLACE.search(location))


def names_elsewhere(location):
    return not names_us_place(location) and bool(re.search(r"[^\W\d_]", UNRESOLVED.sub(" ", location)))


def refuses_or_requires(text):
    return bool(REFUSAL.search(text) or REQUIREMENT.search(text))


def passages(text, pattern, limit):
    found = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        match = pattern.search(sentence)
        if match and len(found) < limit:
            if len(sentence) > 300:
                start = max(0, match.start() - 140)
                sentence = ("…" if start else "") + sentence[start:start + 300].strip() + "…"
            found.append(sentence)
    return found


def reading(text):
    shown = {name: passages(text, pattern, limit) for name, (pattern, limit) in PASSAGES.items()}
    shown["pay"] = list(dict.fromkeys(PAY.findall(text)))[:3]
    return shown


def postings(folder):
    """Every posting in a capture's raw bodies, with the body's SHA-256 and the posting's index."""
    found = []
    for path in sorted((folder / "raw").glob("*.body.gz")):
        ats, _, slug = path.name[:-len(".body.gz")].partition("-")
        body = gzip.decompress(path.read_bytes())
        source = {"path": path.as_posix(), "sha256": hashlib.sha256(body).hexdigest()}
        for index, job in enumerate(json.loads(body)["jobs"]):
            if ats == "ashby":
                places = [job.get("location") or ""] + [place.get("location") or "" if isinstance(place, dict)
                                                        else str(place) for place in job.get("secondaryLocations") or []]
                key, url, location = job["jobUrl"], job["jobUrl"], " | ".join(p for p in places if p)
                text = plain(job.get("descriptionHtml") or "")
            else:
                key, url = str(job["id"]), job.get("absolute_url") or ""
                location = (job.get("location") or {}).get("name") or ""
                text = plain(html.unescape(job.get("content") or ""))
            found.append({"board": f"{ats}/{slug}", "key": key, "title": " ".join(job["title"].split()),
                          "location": " ".join(location.split()), "url": url, "text": text,
                          "source": dict(source, index=index)})
    return found


def order(seed, posting, salt=""):
    return hashlib.sha256(f"{seed}:{salt}{posting['board']}:{posting['key']}".encode("utf-8")).hexdigest()


def take(pool, wanted, bucket):
    """Up to `wanted` postings from an ordered pool, one bucket at a time."""
    queues = {}
    for posting in pool:
        queues.setdefault(bucket(posting), []).append(posting)
    picked = []
    while len(picked) < wanted and any(queues.values()):
        for name in sorted(queues):
            if queues[name] and len(picked) < wanted:
                picked.append(queues[name].pop(0))
    return picked


def group_of(posting):
    title, location, text = posting["title"], posting["location"], posting["text"]
    topics, engineer = title_topics(title), engineer_title(title)
    if not LEVEL_WORDS.search(title.lower()) and (engineer or topics) and names_us_place(location) \
            and refuses_or_requires(text):
        return "authorization"
    if not engineer:
        return None
    if topics and names_elsewhere(location):
        return "location"
    if not names_us_place(location) or refuses_or_requires(text):
        return None
    if topics == {"ai"} or (not topics and len(TEXT_TOPIC_WORDS.findall(text.lower())) == 1):
        return "keyword-only"
    years = [int(found) for found in YEARS.findall(text)]
    if topics - {"ai"} and not any(number >= 3 for number in years):
        return "keep"
    return None


def select(capture, lookups, earlier, seed):
    today = postings(capture)
    before = {(p["board"], p["key"]): p for p in postings(earlier)}
    listed = {(p["board"], p["key"]) for p in today}
    trace = json.loads((lookups / "trace.json").read_text(encoding="utf-8"))
    closed = []
    for item in trace["items"]:
        where = (item["board"], item["key"])
        if item["status"] == 404 and where not in listed and where in before:
            lookup = {"status": 404, "requested_at": item["requested_at"], "url": item["url"],
                      "raw": f"{lookups.as_posix()}/{item['raw']}", "sha256": item["sha256"]}
            closed.append(dict(before[where], lookup=lookup, listed_on_capture=False))
    pools = {group: [] for group in WANTED}
    pools["unavailable"] = sorted(closed, key=lambda p: (not engineer_title(p["title"]), order(seed, p)))
    for posting in sorted(today, key=lambda p: order(seed, p)):
        group = group_of(posting)
        if group:
            pools[group].append(dict(posting, lookup=None, listed_on_capture=True))
    kinds = {"unavailable": lambda p: "", "keyword-only": lambda p: "ai title" if title_topics(p["title"]) else "text"}
    picked, counts = [], {}
    for group, wanted in WANTED.items():
        chosen = take(pools[group], wanted, kinds.get(group, lambda p: p["board"]))
        counts[group] = {"wanted": wanted, "found": len(chosen), "pool": len(pools[group])}
        picked += [dict(p, picked_for=group) for p in chosen]
    picked.sort(key=lambda p: order(seed, p, "eval:"))
    candidates = []
    for number, posting in enumerate(picked, 1):
        text = posting.pop("text")
        candidates.append(dict(posting, eval_id=f"E{number:02d}", passages=reading(text)))
    return candidates, counts


def quoted(lines):
    return "; ".join(f"“{line}”" for line in lines) if lines else "none found"


def sheet(candidates, counts, inputs, seed):
    lines = [
        "# Eval candidates · Job-Search Agent 5",
        "",
        f"{len(candidates)} postings for your labels, picked by `checks/select_eval_candidates.py` (seed {seed}) from "
        f"the download in `{inputs['capture']}`, the lookups in `{inputs['lookups']}` and the earlier capture in "
        f"`{inputs['earlier']}`. The selector imports no `jobwatch` code, and the filter has not run on these postings.",
        "",
        "**Your part.** Label each one keep or skip, with your reason, before any agent verdict on them is shown. "
        "Reply with one line per candidate:",
        "",
        "```text",
        "E01: keep or skip, then your reason",
        "```",
        "",
        "What each was picked for is in the appendix at the end. Whether you read it before you label is your call.",
    ]
    for c in candidates:
        if c["listed_on_capture"]:
            status = f"listed in `{inputs['capture']}`"
        else:
            status = (f"not listed in `{inputs['capture']}`. Its own address returned HTTP {c['lookup']['status']} at "
                      f"{c['lookup']['requested_at']} (`{c['lookup']['raw']}`). The fields below are from "
                      f"`{inputs['earlier']}`")
        lines += [
            "",
            f"## {c['eval_id']} · {c['title']}",
            "",
            f"- **Posting:** {c['board']} {c['key']} · {c['url']}",
            f"- **Status:** {status}",
            f"- **Topic wording:** {quoted(c['passages']['topic'])}",
            f"- **Location field:** {c['location'] or '(blank)'}",
            f"- **Location wording:** {quoted(c['passages']['location'])}",
            f"- **Work authorization wording:** {quoted(c['passages']['authorization'])}",
            f"- **Pay:** {quoted(c['passages']['pay'])}",
            f"- **Experience wording:** {quoted(c['passages']['experience'])}",
            f"- **Source:** `{c['source']['path']}`, posting {c['source']['index']} (counting from 0), "
            f"body SHA-256 `{c['source']['sha256']}`",
        ]
    lines += ["", "## Appendix: what each was picked for", "",
              "Selection rules, not labels. Your label is your own reading of the posting.", "",
              "| Candidate | Picked for | Rule |", "|---|---|---|"]
    lines += [f"| {c['eval_id']} | {c['picked_for']} | {RULES[c['picked_for']]} |" for c in candidates]
    lines += ["", "| Group | Wanted | Found | Postings that fit the rule |", "|---|---:|---:|---:|"]
    lines += [f"| {group} | {n['wanted']} | {n['found']} | {n['pool']} |" for group, n in counts.items()]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("--capture", "--lookups", "--earlier", "--out"):
        parser.add_argument(name, required=True)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args(argv)
    inputs = {"capture": args.capture, "lookups": args.lookups, "earlier": args.earlier}
    candidates, counts = select(Path(args.capture), Path(args.lookups), Path(args.earlier), args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    record = {"schema": "js5-eval-candidates/1", "seed": args.seed, "inputs": inputs, "rules": RULES,
              "counts": counts, "candidates": candidates}
    (out / "candidates.json").write_text(json.dumps(record, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                                         encoding="utf-8")
    (out / "CANDIDATES.md").write_text(sheet(candidates, counts, inputs, args.seed), encoding="utf-8")
    print(f"eval candidates: {len(candidates)} picked (seed {args.seed})")
    for group, n in counts.items():
        print(f"  {group}: {n['found']} of {n['wanted']} (postings that fit the rule: {n['pool']})")
    print(f"  written: {(out / 'candidates.json').as_posix()}, {(out / 'CANDIDATES.md').as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
