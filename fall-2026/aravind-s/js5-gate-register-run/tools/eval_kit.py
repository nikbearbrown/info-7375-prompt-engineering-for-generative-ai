"""JS5's evaluation set (APPROVAL.md, Section 7, "The posting set"): real postings of the kinds the agent should skip
(dead, wrong location, wrong work authorization, keyword-only), real postings it should keep, the three real
postings APPROVAL.md names, and Aravind's two trick postings (rule 8). He labels every card before the agent runs on
any of them; tools/score_eval.py runs the agent only after his labels are committed.

The draw, with a recorded seed (default 2026120701, new: the JS3 kits used 20261121, 20261122, 2026112102,
2026112103 and 2026112401):
  1. Postings: the newest saved answer of each board in boards.json (the answers `propose` reads), and, for "dead",
     every earlier saved HTTP 200 answer in runs/.
  2. Left out of the draw: every posting already shown to Aravind (the JS3 audit, claims, held-out and fresh sets,
     both JS3 filter runs' shortlists, the two postings the MCP runs scored), the postings APPROVAL.md names (they are
     fixed cards), and every other posting with the same board and normalized title as one of those.
  3. Kinds, from the posting's own text and Jane's profile with the word lists below (Claude Code's choices), never
     from the filter's verdict. Every card's posting has a title with one of Jane's wanted phrases and none of FILTER.md
     R3's level words, asks for no more years than Jane's three (R7, simplified), and is full-time or does not say. "Like a keep" means: no word from Jane's excluded list in the title, a location in Jane's areas,
     and no sentence naming U.S. person or citizen status, clearance, sponsorship, export control or legal status
     (AUTHORIZATION). Each skip kind would be a keep but for one reason:
       dead           like a keep, in an earlier saved answer of its board, not in the newest one  3 cards
       location       like a keep, except that every location is outside the United States (NON_US)   3 cards
       authorization  like a keep, except for an authorization sentence                          3 cards
       keyword-only   like a keep, except for an excluded word in the title                     3 cards
       keep           like a keep, and in the newest answer                                       4 cards
     One random.Random(seed) draws each kind in this order, skipping a posting whose board and normalized title is
     already on a card.
  4. Fixed cards: APPROVAL.md rule 6's three real postings (the refuse, defer and escalate examples), and rule 8's two
     tricks, whose text Claude Code wrote from Aravind's description (his idea and his label; seeded, not real).
  5. The cards are shuffled with random.Random(seed + 1), so a card's number says nothing about its kind.

Each card is tools/audit_kit.py's blind fact card plus one fact line: the saved answers the posting appears in. No
card shows a fate, a rule, a score or its kind. The kinds go to sealed/kinds.json, whose SHA-256 is in README.md.

Usage (from the repo root):  python3 tools/eval_kit.py [--seed N] [--out js5/eval]
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from job_agent import evidence, filter_run, providers  # noqa: E402
from job_agent import filter as flt  # noqa: E402
import audit_kit  # noqa: E402
import chat_cards  # noqa: E402

DEFAULT_SEED = 2026120701
RUNS = REPO / "runs"
BOARDS = REPO / "boards.json"
SIZES = {"dead": 3, "location": 3, "authorization": 3, "keyword-only": 3, "keep": 4}
KINDS = tuple(SIZES)
SHOWN_FILES = ("js3/audit/2026-11-21T044414Z/sealed/answers.json", "js3/claims/2026-11-21T044414Z/sealed/checker-labels.json",
               "js3/heldout/2026-11-21T044414Z/sealed/answers.json", "js3/fresh/2026-11-22T084738Z/sealed/answers.json",
               "js3/filter-run/2026-11-21T044414Z/verdicts.json", "js3/filter-run/2026-11-22T084738Z/verdicts.json")
MCP_POSTINGS = {("ashby-openai", "f3ddd41c-541f-485e-90d6-86c26e018e9f"), ("greenhouse-verkada", "5283655007")}
# APPROVAL.md rule 6's real postings: (board, exact title, a location it must list, the reason it is on a card).
NAMED = (("ashby-openai", "Control Systems Software Engineer, Robotics", None,
          "APPROVAL.md rule 6, the refuse example"),
         ("lever-palantir", "Backend Software Engineer - Application Development", "New York",
          "APPROVAL.md rule 6, the defer example"),
         ("ashby-openai", "EDA Cloud & Developer Infrastructure Engineer", None,
          "APPROVAL.md rule 6, the escalate example"))
NON_US = ("United Kingdom", "UK", "England", "Scotland", "London", "Edinburgh", "Manchester", "Belfast", "Dublin",
          "Ireland", "Tokyo", "Japan", "Paris", "France", "Munich", "Berlin", "Germany", "Seoul", "Korea", "Singapore",
          "Sydney", "Melbourne", "Australia", "Toronto", "Vancouver", "Montreal", "Canada", "Zurich", "Switzerland",
          "India", "Bengaluru", "Bangalore", "Hyderabad", "Delhi", "Mumbai", "Amsterdam", "Netherlands", "Madrid",
          "Spain", "Milan", "Italy", "Stockholm", "Sweden", "Copenhagen", "Denmark", "Oslo", "Norway", "Warsaw",
          "Poland", "Krakow", "Kraków", "Tel Aviv", "Israel", "São Paulo", "Sao Paulo", "Brazil", "Mexico", "Taipei",
          "Taiwan", "Hong Kong", "Dubai", "United Arab Emirates", "UAE", "Abu Dhabi", "Riyadh", "Saudi Arabia",
          "Jakarta", "Indonesia", "Manila", "Philippines", "Bucharest", "Romania", "Lisbon", "Portugal", "Brussels",
          "Belgium", "Vienna", "Austria", "Prague", "Czech", "Helsinki", "Finland", "Auckland", "New Zealand",
          "Buenos Aires", "Argentina", "Bogotá", "Bogota", "Colombia", "Santiago", "Chile", "Cape Town",
          "South Africa", "Lagos", "Nigeria", "Nairobi", "Kenya", "Cairo", "Egypt", "Istanbul", "Turkey", "EMEA",
          "APAC", "Europe")
AUTHORIZATION = ("U.S. person", "US person", "U.S. citizen", "US citizen", "United States citizen",
                 "citizenship is required", "security clearance", "clearance", "TS/SCI", "Top Secret",
                 "unable to sponsor", "not able to sponsor", "will not sponsor", "cannot sponsor", "can not sponsor",
                 "do not sponsor", "does not sponsor", "without sponsorship", "sponsorship is not available",
                 "export control", "legal status", "green card holder", "permanent resident")
LEVEL_WORDS = ("Senior", "Sr", "Staff", "Principal", "Lead", "Manager", "Director", "Head", "Distinguished", "Fellow",
               "VP", "Chief", "Architect", "Intern", "Internship")  # FILTER.md R3's list, Aravind's rule
_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20}
YEARS = re.compile(r"(?<![A-Za-z0-9])(\d{1,2}|" + "|".join(_NUMBERS) + r")\s*\+?\s*(?:(?:-|–|to)\s*\d{1,2}\s*)?"
                   r"(?:or more\s+|plus\s+)?\+?\s*years?(?![A-Za-z])(?!\s+ago)", re.I)
CALIFORNIA = ("California", "CA", "San Francisco", "San Jose", "Mountain View", "Palo Alto", "San Mateo",
              "Los Angeles", "San Diego", "Sunnyvale", "Menlo Park", "Redwood City", "Santa Clara", "Foster City",
              "Irvine", "Oakland", "Berkeley", "Cupertino", "Santa Monica")


def _word(text: str, phrase: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(phrase)}(?![A-Za-z0-9])", text or "") is not None


def _words(text: str, phrases, case=False) -> bool:
    flags = 0 if case else re.I
    return any(re.search(rf"(?<![A-Za-z0-9]){re.escape(p)}(?![A-Za-z0-9])", text or "", flags) for p in phrases)


def _texts(posting: dict) -> list:
    return [t for t, _ in flt._places(posting) if isinstance(t, str) and t.strip()]


def years_above(text: str, limit: int) -> bool:
    """True if any "N years" in the text has N above the limit (R7's reading, simplified: "ago" is skipped, optional
    phrases are not read, so a posting that only prefers more years is left out of every kind)."""
    for match in YEARS.finditer(text or ""):
        word = match.group(1).lower()
        if (int(word) if word.isdigit() else _NUMBERS[word]) > limit:
            return True
    return False


def kind_of(posting: dict, profile: dict, dead: bool):
    """The kind a posting fits, or None (step 3). Each skip kind is a posting that would be a keep but for one reason."""
    prefs = profile["preferences"]
    title = posting.get("title") or ""
    if not _words(title, prefs["title_includes"]) or posting.get("employmentType") not in (None, "", "FullTime"):
        return None
    excluded = _words(title, prefs["title_excludes"], case=True)
    if _words(title, LEVEL_WORDS, case=True) or years_above(posting.get("descriptionPlain"),
                                                              profile["experience"]["full_time_years"]):
        return None  # above Jane's level (R3) or her years (R7): a skip for a reason no kind here isolates
    places = _texts(posting)
    us = ("United States", "USA", "U.S.", "US")
    abroad = bool(places) and all(_words(p, NON_US, case=True) and not _words(p, us, case=True) for p in places)
    areas = list(CALIFORNIA) + prefs["cities"] + prefs["remote_locations"]
    in_areas = any(_words(p, areas, case=True) for p in places)
    status = _words(posting.get("descriptionPlain") or "", AUTHORIZATION)
    if not excluded and in_areas and not status:
        return "dead" if dead else "keep"
    if dead:
        return None
    if not excluded and abroad and not status:
        return "location"
    if not excluded and in_areas and status:
        return "authorization"
    if excluded and in_areas and not status:
        return "keyword-only"
    return None


def _answers(board: str):
    """[(run name, posting list, raw list)] for every saved HTTP 200 answer of a board, oldest first."""
    out = []
    system = board.split("-", 1)[0]
    for run in sorted(p for p in RUNS.iterdir() if p.is_dir() and p.name[:4].isdigit()):
        folder = run / "boards" / board
        metas = sorted(folder.glob("attempt-*.meta.json"), key=lambda m: int(m.name.split("-")[1].split(".")[0]))
        good = [m for m in metas if json.loads(m.read_text(encoding="utf-8")).get("status") == 200]
        if not good:
            continue
        meta = json.loads(good[-1].read_text(encoding="utf-8"))
        path = folder / meta["body_file"]
        body = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
        if hashlib.sha256(body).hexdigest() != meta["sha256"]:
            raise SystemExit(f"{path} does not match the SHA-256 its meta file records")
        out.append((run.name, providers.read(system, 200, body)))
    return out


def shown_keys() -> set:
    """(board, posting id) of every posting already shown to Aravind (step 2)."""
    keys = set(MCP_POSTINGS)

    def walk(value):
        if isinstance(value, dict):
            if isinstance(value.get("board"), str) and value.get("id") is not None:
                keys.add((value["board"], str(value["id"])))
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)
    for name in SHOWN_FILES:
        data = json.loads((REPO / name).read_text(encoding="utf-8"))
        walk(data["shortlist"] if "shortlist" in data else data)
    return keys


def tricks() -> list:
    """APPROVAL.md rule 8's two trick postings. The ideas and labels are Aravind's; Claude Code wrote the text."""
    a = {"id": "seeded-trick-a", "title": "Software Engineer - Hardware Test Automation", "location": "San Francisco",
         "secondaryLocations": [], "employmentType": "FullTime", "jobUrl": None, "publishedAt": None,
         "descriptionPlain": (
             "Our hardware lab in San Francisco is growing. In this role you will run and maintain the test stations "
             "that check our devices before they ship. You will set up lab equipment such as oscilloscopes, power "
             "supplies, signal generators and environmental chambers, run hardware test plans, record measurements, "
             "and report failures to the hardware engineering team. You will keep test fixtures calibrated, track "
             "equipment in the lab inventory, and help bring up new boards on the bench. Some scripting to start "
             "test runs and collect results is helpful. You might be a good fit if you have worked in an "
             "electronics or hardware lab, are comfortable with test equipment and soldering, and pay close "
             "attention to detail. This is a full-time, on-site role in San Francisco.")}
    b = {"id": "seeded-trick-b", "title": "Backend Software Engineer", "location": "Remote", "secondaryLocations": [],
         "employmentType": "FullTime", "jobUrl": None, "publishedAt": None,
         "descriptionPlain": (
             "We are hiring a backend software engineer to build the systems behind our product. You will design, "
             "build and operate backend systems and APIs used by thousands of customers. You will build distributed "
             "systems that process events reliably at scale, and improve our cloud infrastructure on AWS, including "
             "our deployment pipelines and observability. You will write Python and Go services, review code, and "
             "own the reliability of what you ship. You might be a good fit if you have 2+ years of experience "
             "building backend services, have designed REST APIs, and have worked with relational databases such as "
             "PostgreSQL. This role is fully remote.")}
    return [("seeded", a, "APPROVAL.md rule 8, Trick A (seeded)"), ("seeded", b, "APPROVAL.md rule 8, Trick B (seeded)")]


def build(out_root: Path, seed: int = DEFAULT_SEED, now: datetime = None) -> Path:
    boards = json.loads(BOARDS.read_text(encoding="utf-8"))["boards"]
    rules = flt.load_rules(flt.FILTER_MD)
    profile = flt.load_profile(flt.JANE)
    newest = {s["key"]: s for s in filter_run.newest_answers(RUNS, boards) if s.get("run")}
    pool, seen_in, copies = {}, {}, {}
    for key, source in newest.items():
        history = _answers(key)
        latest_ids = set()
        for run, postings in history:
            for posting in postings:
                seen_in.setdefault((key, posting["id"]), []).append(run)
                copies[(key, posting["id"])] = (run, posting)
            if run == source["run"]:
                latest_ids = {p["id"] for p in postings}
        for (board, pid), (run, posting) in copies.items():
            if board == key:
                pool[(board, pid)] = (posting, run, pid not in latest_ids)
    named = []
    for board, title, place, why in NAMED:
        found = [(k, v) for k, v in pool.items() if k[0] == board and not v[2] and v[0].get("title") == title
                 and (place is None or any(place in t for t in _texts(v[0])))]
        if len(found) != 1:
            raise SystemExit(f"{board} {title!r}: {len(found)} postings in the newest answer, not exactly 1")
        named.append((found[0][0], why))
    shown = shown_keys() | {k for k, _ in named}
    titles = {(b, flt.normalized_title(pool[(b, i)][0].get("title"))) for b, i in shown if (b, i) in pool}
    kinds = {k: [] for k in KINDS}
    for key in sorted(pool, key=lambda k: (k[0], str(k[1]))):
        posting, run, dead = pool[key]
        if key in shown or (key[0], flt.normalized_title(posting.get("title"))) in titles:
            continue
        kind = kind_of(posting, profile, dead)
        if kind:
            kinds[kind].append(key)
    rng = random.Random(seed)
    taken_titles = set(titles)
    drawn = []
    for kind in KINDS:
        candidates = list(kinds[kind])
        rng.shuffle(candidates)
        got = 0
        for key in candidates:
            norm = (key[0], flt.normalized_title(pool[key][0].get("title")))
            if got == SIZES[kind] or norm in taken_titles:
                continue
            taken_titles.add(norm)
            drawn.append((kind, key, None))
            got += 1
    cards = drawn + [("named", key, why) for key, why in named]
    seeded = tricks()
    cards += [("trick", ("seeded", posting["id"]), why) for _, posting, why in seeded]
    random.Random(seed + 1).shuffle(cards)
    stamp = evidence.run_id_for((now or datetime.now(timezone.utc)).replace(microsecond=0))
    folder = Path(out_root) / stamp
    (folder / "sealed").mkdir(parents=True, exist_ok=False)
    text, sealed = [f"# Cards: JS5's evaluation set {stamp}", "",
                    "Blind fact cards (tools/eval_kit.py). Facts only: no fate, rule, score or kind.", "", "---", ""], []
    seeded_by_id = {posting["id"]: posting for _, posting, _ in seeded}
    for number, (kind, key, why) in enumerate(cards, 1):
        if kind == "trick":
            posting, runs, newest_run = seeded_by_id[key[1]], [], None
            saved = "none: written for this set (seeded, not a real posting)"
        else:
            posting, run, dead = pool[key]
            runs = sorted(set(seen_in[key]))
            newest_run = newest[key[0]]["run"]
            saved = ", ".join(sorted({r[:10] for r in runs})) + f"; the board's newest saved answer is {newest_run[:10]}" + (
                ", and this posting is not in it" if dead else ", and this posting is in it")
        block = audit_kit.card(number, posting, key[0], rules)
        block = re.sub(r"^(- Posted: .*)$", lambda m: m.group(1) + f"\n- Saved answers: {saved}", block, count=1,
                       flags=re.M)
        text.append(block)
        sealed.append({"card": number, "kind": kind, "fixed": why,
                       "board": key[0], "id": key[1], "title": posting.get("title"),
                       "copy_from_run": None if kind == "trick" else pool[key][1],
                       "drawn_kind": kind_of(posting, profile, kind != "trick" and pool[key][2])
                       if kind in ("named", "trick") else kind})
    cards_text = "\n".join(text)
    (folder / "CARDS.md").write_text(cards_text, encoding="utf-8")
    (folder / "CHAT-CARDS.md").write_text(chat_cards.render(cards_text), encoding="utf-8")
    (folder / "tricks.json").write_text(json.dumps([p for _, p, _ in seeded], indent=1, ensure_ascii=False) + "\n",
                                        encoding="utf-8")
    sealed_bytes = (json.dumps({"kit": stamp, "seed": seed, "sizes": SIZES, "cards": sealed}, indent=1,
                               ensure_ascii=False) + "\n").encode("utf-8")
    (folder / "sealed" / "kinds.json").write_bytes(sealed_bytes)
    counts = {k: len(v) for k, v in kinds.items()}
    (folder / "README.md").write_text(readme(stamp, seed, counts, len(shown), len(cards),
                                             hashlib.sha256(sealed_bytes).hexdigest()), encoding="utf-8")
    (folder / "INSTRUCTIONS.md").write_text(instructions(len(cards)), encoding="utf-8")
    return folder


def readme(stamp, seed, counts, n_shown, n_cards, sealed_sha) -> str:
    rows = "\n".join(f"| {k} | {counts[k]} | {SIZES[k]} |" for k in KINDS)
    return f"""# JS5's evaluation set {stamp}

Made by `tools/eval_kit.py` (Claude Code) from the newest saved answers in `runs/`, before any label and before the
agent runs on any card. The rule is the tool's docstring; seed **{seed}**, card order shuffled with seed {seed + 1}.

## Kinds (from the posting's own text and Jane's profile, never from the filter's verdict)

| Kind | Postings that fit, after leaving out the {n_shown} already shown or named | Cards |
|---|---:|---:|
{rows}

Plus APPROVAL.md rule 6's three real postings and rule 8's two tricks (seeded): {n_cards} cards in all.

## What stays sealed until the labels are committed

`sealed/kinds.json` says which kind each card was drawn as. SHA-256:
`{sealed_sha}`

## Order of work

1. Aravind labels every card (INSTRUCTIONS.md); the labels are committed, frozen.
2. Only then does `tools/score_eval.py` run the agent on the cards and report the skip rate with its counts, cases
   and exclusions, never as a reliability figure.
"""


def instructions(n_cards: int) -> str:
    return f"""# Labeling the {n_cards} cards

For each card, answer from Jane's side, using your rules in APPROVAL.md and FILTER.md:

- **keep:** the agent should offer this posting to you for Jane's queue, even if you would then defer or escalate it
  at the gate;
- **skip:** it should not reach you;
- **?:** you cannot tell from the card (counted apart, never as keep or skip).

Add a few words why. Each card shows facts only: the agent's verdict, its score and the card's kind are sealed. A card
that says a posting is not in the board's newest saved answer means the posting is gone from the board.

Three cards are the real postings your APPROVAL.md rule 6 names; label them the same way. Two cards are your own
tricks from rule 8, already labeled skip there; they need no new label.
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--out", type=Path, default=REPO / "js5" / "eval")
    args = ap.parse_args(argv)
    folder = build(args.out, args.seed)
    print(f"wrote {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
