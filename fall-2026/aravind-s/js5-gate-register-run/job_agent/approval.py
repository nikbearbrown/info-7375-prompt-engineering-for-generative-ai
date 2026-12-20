"""The approval gate (JS5, APPROVAL.md v1.1).

The shortlist becomes a proposal. Only a recorded, unexpired, unused, unrevoked decision that still matches a fresh
fetch lets the agent write Jane's apply queue. Rule numbers in comments are APPROVAL.md Section 1; section numbers are
APPROVAL.md's. The gate never decides anything itself: it builds the proposal, shows it, records my decision and
refuses every use the rules do not allow. Refusals and "not yet" are recorded outcomes, not errors.

Comments marked "red team" name the hole each check closes, from the recorded attack of 2026-12-07
(js5/attack/2026-12-07T044037Z/REPORT.md).
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import evidence, fetch, filter_run, policy, providers
from . import gate as run_gate
from . import filter as flt
from .errors import BoardNoAnswer, BrokenInput, Redirected, Refused, Unverified

REPO = Path(__file__).resolve().parent.parent
APPROVALS = REPO / "js5" / "approvals"
QUEUE = REPO / "js5" / "queue"
RUNS = REPO / "runs"  # the agent's saved answers, which `propose` reads
USE_RUNS = REPO / "js5" / "runs"  # the fresh fetch at each use, kept apart from runs/ so JS3 and JS4 never read it
BOARDS = REPO / "boards.json"

APPROVER = "aravind"  # rule 2: the only allowed value
AUTHORITY = "I run this agent and answer for what it writes (APPROVAL.md, rule 2)"
BUDGET = 3  # rule 5 (1.3): postings per proposal
BUDGET_BEFORE_1_3 = 5  # rule 5 (1.0 to 1.2): a proposal created before BUDGET_FROM was made under it
BUDGET_FROM = "2026-12-09T12:00:00Z"  # rule 5 (1.3): a proposal created at or after this holds at most BUDGET
WAIT_LIMIT = 15  # rule 5: more than this many waiting pauses intake
LIFETIME = timedelta(hours=24)  # rule 4
OUTCOMES = ("approve", "refuse", "defer", "escalate")
SIX = ("action", "target", "reason", "effects", "evidence", "rollback")
POSTING_KEYS = ("system", "board", "id", "url", "title", "locations", "employment_type", "description",
                "location_facts")
FACT_KEYS = ("addresses", "country", "workplace_type")
ADDRESS_KEYS = ("country", "region", "locality")
PROPOSAL_FORMAT = "job-agent-proposal/1"
DECISION_FORMAT = "job-agent-decision/1"
QUEUE_FORMAT = "job-agent-queue/1"
ACTION = "write-apply-queue"
QUEUE_TARGET = "js5/queue"
EFFECTS = "one new local file. Nothing is sent, no account is touched, no posting link is opened"  # Section 2
ROLLBACK = ("partial. A later queue version replaces this one, and the file can be deleted. Nothing outside the "
            "laptop changes, so nothing outside needs undoing. If a person has already applied by hand from the "
            "queue, the agent cannot undo that")  # APPROVAL.md, Section 2, word for word
DECISION_KEYS = ("format", "decision_id", "proposal_id", "fingerprint", "review_page_sha256", "approver", "authority",
                 "confirmation", "outcomes", "review_started_at", "decided_at", "expires_at")
REVIEW_KEYS = ("proposal_id", "fingerprint", "review_page_sha256", "review_started_at")
QUEUE_KEYS = ("format", "version", "previous", "written_at", "decision_id", "proposal_id", "fingerprint", "added",
              "postings")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
_UTC_TEXT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")  # red team: ASCII digits only
_HEX64 = re.compile(r"[0-9a-f]{64}")
_QUEUE_NAME = re.compile(r"queue\.v([1-9][0-9]*)\.json")
_SURROGATE = re.compile("[\ud800-\udfff]")
_LINE_BREAK = re.compile("\r\n|[\r\n\x0b\x0c\x85  ]")
_HIDDEN = re.compile("[\x00-\x08\x0e-\x1f\x7f-\x84\x86-\x9f‪-‮⁦-⁩]")
_BLOCK_START = re.compile(r"(\s*)([#>+*=|~`_-])")
_ORDERED_START = re.compile(r"(\s*[0-9]+)([.)])")


# ---------------------------------------------------------------- times (Section 3: UTC, written with a Z)

def utc_text(moment: datetime) -> str:
    if not isinstance(moment, datetime) or moment.tzinfo is None:
        raise BrokenInput("a time without a zone is never written (APPROVAL.md, Section 3)")
    return moment.astimezone(timezone.utc).strftime(TIME_FORMAT)


def parse_utc(text) -> datetime:
    if not isinstance(text, str) or not _UTC_TEXT.fullmatch(text):
        raise BrokenInput(f"{text!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")
    try:
        return datetime.strptime(text, TIME_FORMAT).replace(tzinfo=timezone.utc)
    except ValueError:  # red team: 24:00:00, February 30 or a 60th second is not a time, and not a crash
        raise BrokenInput(f"{text!r} is not a real UTC time") from None


def _aware(now) -> datetime:
    """The clock passed in must carry a zone (red team: a clock without one crashed the comparisons)."""
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise BrokenInput("the clock passed to the gate has no zone (APPROVAL.md, Section 3)")
    return now


def _seconds(moment: datetime) -> datetime:
    return moment.astimezone(timezone.utc).replace(microsecond=0)


def expired(decision: dict, now: datetime) -> bool:
    """Rule 4: a yes lasts until expires_at, and at exactly expires_at it has expired (G10). The one place this is decided."""
    return not now < parse_utc(decision["expires_at"])


def filled(value) -> bool:
    """Text holding at least one letter or digit. Red team: a zero-width space is not a reason or a name."""
    return isinstance(value, str) and any(unicodedata.category(char)[0] in "LN" for char in value)


# ---------------------------------------------------------------- canonical form and fingerprint (Section 2)

def _clean(value):
    """Every string NFC with its whitespace runs made one space and trimmed; only JSON's exact types allowed."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        raise BrokenInput("a float is not allowed in a proposal's bound part (APPROVAL.md, Section 2)")
    if isinstance(value, str):
        return " ".join(unicodedata.normalize("NFC", value).split())
    if isinstance(value, list):
        return [_clean(item) for item in value]
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise BrokenInput("an object key that is not text is not allowed in a proposal")
            clean_key = _clean(key)
            if clean_key in out:
                raise BrokenInput(f"two keys become the same after normalizing: {clean_key!r}")
            out[clean_key] = _clean(item)
        return out
    raise BrokenInput(f"a {type(value).__name__} is not allowed in a proposal's bound part")


def _scrub(value):
    """A lone surrogate from a board (an unpaired \\ud800 to \\udfff escape) becomes U+FFFD (red team: it crashed
    propose and left an empty folder)."""
    if isinstance(value, str):
        return _SURROGATE.sub("\ufffd", value)
    if isinstance(value, list):
        return [_scrub(item) for item in value]
    if isinstance(value, dict):
        return {_scrub(key): _scrub(item) for key, item in value.items()}
    return value


def _sort_key(value) -> str:
    """The canonical JSON text of one value (step 5's serialization), used to sort what is not text."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _text_order(value) -> tuple:
    """Text sorts by code point after normalizing (the independent checker's reading); anything else by its JSON."""
    return (0, value) if isinstance(value, str) else (1, _sort_key(value))


def _sort_posting(posting) -> None:
    """Sort one cleaned posting's locations and addresses in place: their order is not content (rule 3)."""
    if not isinstance(posting, dict):
        return
    if isinstance(posting.get("locations"), list):
        posting["locations"] = sorted(posting["locations"], key=_text_order)
    facts = posting.get("location_facts")
    if isinstance(facts, dict) and isinstance(facts.get("addresses"), list):
        facts["addresses"] = sorted(facts["addresses"], key=_sort_key)


def _shape(bound: dict) -> dict:
    """The cleaned bound part with each posting's locations, the postings and the scope's boards sorted."""
    value = _clean(bound)
    target = value.get("target") if isinstance(value, dict) else None
    if isinstance(target, dict) and isinstance(target.get("postings"), list):
        for posting in target["postings"]:
            _sort_posting(posting)
        target["postings"] = sorted(target["postings"], key=_posting_order)
    scope = value.get("scope") if isinstance(value, dict) else None
    if isinstance(scope, dict) and isinstance(scope.get("boards"), list):
        scope["boards"] = sorted(scope["boards"], key=_text_order)
    return value


def _posting_order(posting) -> tuple:
    if not isinstance(posting, dict):
        return ("", "", _sort_key(posting))
    return tuple(str(posting.get(k)) for k in ("system", "board", "id"))


def canonical(bound: dict) -> bytes:
    shaped = _shape(bound)
    return json.dumps(shaped, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def fingerprint(bound: dict) -> str:
    """SHA-256 of the whole bound part: every key in it counts, named here or not (chapter 13's first wrong version)."""
    return hashlib.sha256(canonical(bound)).hexdigest()


def posting_hash(posting: dict) -> str:
    one = _clean(posting)
    _sort_posting(one)
    return hashlib.sha256(_sort_key(one).encode("utf-8")).hexdigest()


def posting_key(posting: dict) -> str:
    """system:board:id, each part normalized as in Section 2: an id that only changes to NFC is the same posting."""
    parts = [posting.get(name) for name in ("system", "board", "id")]
    return ":".join(_clean(part) if isinstance(part, str) else str(part) for part in parts)


def _approved_keys(decision: dict) -> set:
    return {posting_key(o) for o in decision["outcomes"] if o["outcome"] == "approve"}


def location_facts(system: str, posting: dict) -> dict:
    """Rule 3's locations beyond the location text: the structured fields FILTER.md's R2 reads or the board states
    about place. Ashby: each postal address (main, then secondary) and workplaceType; Lever: country and
    workplaceType; Greenhouse: none. Red team: a posting could move country with the same location text."""
    def maybe(value):
        return _scrub(value.strip()) if isinstance(value, str) and value.strip() else None
    addresses = []
    if system == "ashby":
        places = [posting.get("address")] + [s.get("address") for s in posting.get("secondaryLocations") or []
                                             if isinstance(s, dict)]
        for place in places:
            postal = place.get("postalAddress") if isinstance(place, dict) else None
            if isinstance(postal, dict):
                addresses.append({"country": maybe(postal.get("addressCountry")),
                                  "region": maybe(postal.get("addressRegion")),
                                  "locality": maybe(postal.get("addressLocality"))})
    return {"addresses": addresses, "country": maybe(posting.get("_country")) if system == "lever" else None,
            "workplace_type": maybe(posting.get("workplaceType")) if system in ("ashby", "lever") else None}


def bound_posting(system: str, board: str, posting: dict) -> dict:
    """One posting in the bound fields, from the board adapter's output (Section 2's table and missing values)."""
    def text(value):
        return _scrub(value.strip()) if isinstance(value, str) else ""

    def maybe(value):
        return _scrub(value.strip()) if isinstance(value, str) and value.strip() else None
    return {"system": system, "board": board, "id": text(posting.get("id")), "url": maybe(posting.get("jobUrl")),
            "title": text(posting.get("title")),
            "locations": [_scrub(t.strip()) for t in flt._location_texts(posting)],
            "employment_type": maybe(posting.get("employmentType")),
            "description": text(posting.get("descriptionPlain")),
            "location_facts": location_facts(system, posting)}


# ---------------------------------------------------------------- files

def _no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise BrokenInput(f"the file has the key {key!r} twice (APPROVAL.md, Section 2)")
        seen[key] = value
    return seen


def read_json(path: Path):
    """A JSON file with no duplicate key. Anything unreadable is broken input, never a crash (red team)."""
    try:
        return json.loads(Path(path).read_bytes().decode("utf-8"), object_pairs_hook=_no_duplicates)
    except UnicodeDecodeError:
        raise BrokenInput(f"{Path(path).name} is not UTF-8") from None
    except ValueError as exc:  # not JSON, or an integer too long to read
        raise BrokenInput(f"{Path(path).name} is not readable JSON ({exc})") from None


def _encode(data) -> bytes:
    try:
        return (json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    except UnicodeEncodeError:
        raise BrokenInput("text holding an unpaired surrogate cannot be saved") from None


def _create_exclusive(path: Path, data) -> None:
    """Write a new file, or raise FileExistsError: an existing file is never replaced."""
    payload = data if isinstance(data, bytes) else _encode(data)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise


def gate_files(repo: Path = REPO) -> policy.Files:
    """APPROVAL.md, Commands: the gate writes only its approvals, the queue and the use-time fetch in js5/runs/."""
    return policy.Files(repo, write_roots=["js5/approvals", "js5/queue", "js5/runs"],
                        read_roots=["js5", "runs", "persona", "boards.json", "FILTER.md"])


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- the proposal (Section 2)

def budget_at(moment) -> int:
    """Rule 5's budget in force at this moment: 3 from BUDGET_FROM (1.3), 5 before (1.0 to 1.2). An unreadable
    time gets the smaller budget."""
    try:
        when = parse_utc(moment) if isinstance(moment, str) else _seconds(_aware(moment))
    except Exception:  # BrokenInput, Refused or a wrong type: the smaller budget
        return BUDGET
    return BUDGET_BEFORE_1_3 if when < parse_utc(BUDGET_FROM) else BUDGET


def new_proposal(postings: list, *, filter_version: str, profile_sha256: str, answers_from: dict, now: datetime,
                 display: dict = None, budget: int = None) -> dict:
    """A proposal from already-built bound postings. Refused if it breaks the shape or the budget (G14, G15)."""
    budget = budget_at(now) if budget is None else budget
    postings = _scrub(copy.deepcopy(postings))
    boards = sorted({f"{p.get('system')}:{p.get('board')}" for p in postings if isinstance(p, dict)})
    bound = {
        "action": ACTION,
        "target": {"queue": QUEUE_TARGET, "postings": postings},
        "reason": f"kept by FILTER.md {filter_version} for Jane Doe (fictional), and within the top {budget} "
                  "postings not yet decided",
        "effects": EFFECTS,
        "evidence": {"filter_version": filter_version, "profile_sha256": profile_sha256},
        "rollback": ROLLBACK,
        "scope": {"boards": boards, "answers_from": dict(answers_from)},
    }
    started = _seconds(_aware(now))
    proposal = {"format": PROPOSAL_FORMAT, "proposal_id": "p-" + evidence.run_id_for(started),
                "created_at": utc_text(started), "bound": bound, "display": _scrub(display or {}),
                "fingerprint": fingerprint(bound),
                "posting_hashes": {posting_key(p): posting_hash(p) for p in postings if isinstance(p, dict)}}
    problems = proposal_problems(proposal, budget=budget)
    if problems:
        raise Refused("refused: the proposal breaks APPROVAL.md: " + "; ".join(problems))
    return proposal


def _meaningful(value) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (dict, list)):
        return bool(value)
    return value is not None and value is not False


def proposal_problems(proposal, budget: int = None) -> list:
    """Why a proposal cannot be reviewed: a missing or empty field, a broken posting, the budget, a bad fingerprint."""
    budget = budget_at(proposal.get("created_at") if isinstance(proposal, dict) else None) if budget is None else budget
    if not isinstance(proposal, dict) or not isinstance(proposal.get("bound"), dict):
        return ["the proposal has no bound part"]
    bound, problems = proposal["bound"], []
    if proposal.get("format") != PROPOSAL_FORMAT:
        problems.append(f"the format is not {PROPOSAL_FORMAT}")
    try:
        created = parse_utc(proposal.get("created_at"))
        if proposal.get("proposal_id") != "p-" + evidence.run_id_for(created):
            problems.append("the proposal id is not p- followed by its created_at time")
    except BrokenInput as exc:
        problems.append(f"created_at: {exc}")
    if not isinstance(proposal.get("display", {}), dict):
        problems.append("the display part is not an object")
    for field in SIX:
        if not _meaningful(bound.get(field)):
            problems.append(f"the {field} field is missing or empty")
    for field, value in (("action", ACTION), ("effects", EFFECTS), ("rollback", ROLLBACK)):
        if _meaningful(bound.get(field)) and bound[field] != value:  # red team: another action is not this gate's
            problems.append(f"the {field} is not this agent's: {value!r}")
    target = bound.get("target") if isinstance(bound.get("target"), dict) else {}
    if target and target.get("queue") != QUEUE_TARGET:
        problems.append(f"the target's queue is not {QUEUE_TARGET}")
    postings = target.get("postings")
    if not isinstance(postings, list) or not postings:
        problems.append("the target names no postings")
        postings = []
    elif len(postings) > budget:
        problems.append(f"{len(postings)} postings is over the attention budget of {budget} (rule 5)")
    keys = []
    for index, posting in enumerate(postings):
        if not isinstance(posting, dict) or set(posting) - set(POSTING_KEYS) or not all(
                k in posting for k in POSTING_KEYS):
            problems.append(f"posting {index + 1} does not have exactly the fields {', '.join(POSTING_KEYS)}")
            continue
        problems += [f"posting {index + 1}: {why}" for why in _posting_problems(posting)]
        keys.append(posting_key(posting))
    if len(keys) != len(set(keys)):
        problems.append("the same posting is named twice")
    problems += _scope_problems(bound.get("scope"), postings)
    try:
        computed = fingerprint(bound)
        hashes = {posting_key(p): posting_hash(p) for p in postings if isinstance(p, dict)}
    except BrokenInput as exc:
        problems.append(str(exc))
        computed = hashes = None
    if computed is not None and proposal.get("fingerprint") != computed:
        problems.append("the stored fingerprint does not match the bound part")
    if hashes is not None and proposal.get("posting_hashes") != hashes:
        problems.append("the stored posting hashes do not match the postings")
    return problems


def _posting_problems(posting: dict) -> list:
    """Each bound field has its type (Section 2). Red team: a list where text belongs crashed the review page."""
    problems = []
    if not all(isinstance(posting[k], str) and posting[k].strip() for k in ("system", "board", "id")):
        problems.append("it has no system, board or id")
    for key in ("title", "description"):
        if not isinstance(posting[key], str):
            problems.append(f"its {key} is not text")
    for key in ("url", "employment_type"):
        if posting[key] is not None and not (isinstance(posting[key], str) and posting[key].strip()):
            problems.append(f"its {key} is neither text nor null")
    if not isinstance(posting["locations"], list) or not all(isinstance(t, str) for t in posting["locations"]):
        problems.append("its locations are not a list of text")
    facts = posting["location_facts"]
    if not isinstance(facts, dict) or set(facts) != set(FACT_KEYS):
        problems.append(f"its location facts do not have exactly the keys {', '.join(FACT_KEYS)}")
    else:
        if not isinstance(facts["addresses"], list) or not all(
                isinstance(a, dict) and set(a) == set(ADDRESS_KEYS) and all(v is None or isinstance(v, str)
                                                                          for v in a.values())
                for a in facts["addresses"]):
            problems.append("its addresses are not a list of country, region and locality")
        if not all(facts[k] is None or isinstance(facts[k], str) for k in ("country", "workplace_type")):
            problems.append("its country or workplace type is neither text nor null")
    return problems


def _scope_problems(scope, postings: list) -> list:
    """The scope is exactly the postings' boards, each one GATE.md allows (red team: a bad board crashed use)."""
    if not isinstance(scope, dict) or not isinstance(scope.get("boards"), list) or not scope["boards"]:
        return ["the scope names no boards"]
    problems = []
    for board in scope["boards"]:
        system, _, name = board.partition(":") if isinstance(board, str) else ("", "", "")
        try:
            providers.board_url(system, name)
        except BrokenInput:
            problems.append(f"the scope's board {board!r} is not an allowed system:name")
    wanted = sorted({f"{p.get('system')}:{p.get('board')}" for p in postings if isinstance(p, dict)})
    if sorted(str(b) for b in scope["boards"]) != wanted:
        problems.append("the scope's boards are not exactly the postings' boards")
    answers = scope.get("answers_from")
    if not isinstance(answers, dict) or not all(k in wanted and isinstance(v, str) for k, v in answers.items()):
        problems.append("answers_from does not give a run for the scope's boards only")
    return problems


def save_proposal(proposal: dict, approvals_root: Path = APPROVALS) -> Path:
    payload = _encode(proposal)  # red team: anything that cannot be saved shows before a folder exists
    folder = Path(approvals_root) / proposal["proposal_id"]
    try:
        folder.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise Refused(f"refused: {folder} already exists, and a proposal is never overwritten") from None
    _create_exclusive(folder / "proposal.json", payload)
    return folder


def load_proposal(folder: Path) -> dict:
    proposal = read_json(Path(folder) / "proposal.json")
    problems = proposal_problems(proposal)
    if not problems and Path(folder).name != proposal.get("proposal_id"):
        problems = ["its folder is not named after its id (a copied folder is not a proposal)"]
    if problems:
        raise Refused(f"refused: {Path(folder).name} is not a valid proposal: " + "; ".join(problems))
    return proposal


# ---------------------------------------------------------------- what the filter offers today

def current_shortlist(runs_root: Path = RUNS, boards_path: Path = BOARDS, rules_path: Path = flt.FILTER_MD,
                      profile_path: Path = flt.JANE) -> dict:
    """FILTER.md's shortlist on the newest saved answers, with each posting in the bound fields."""
    rules = flt.load_rules(rules_path)
    profile = flt.load_profile(profile_path)
    flt.check_profile(profile)
    boards = json.loads(Path(boards_path).read_text(encoding="utf-8"))["boards"]
    sources = filter_run.newest_answers(runs_root, boards)
    records, postings = [], {}
    for source in sources:
        if source["run"] is None:
            continue
        for raw in providers.read(source["system"], 200, source.pop("body")):
            record = flt.judge(raw, profile, rules, board=source["key"])
            built = bound_posting(source["system"], source["name"], raw)
            record["_key"] = posting_key(built)
            records.append(record)
            postings[record["_key"]] = built
    return {"rules": rules, "filter_version": rules["version"], "profile_sha256": sha256_file(profile_path),
            "sources": [{k: v for k, v in s.items() if k != "body"} for s in sources], "records": records,
            "chosen": flt.shortlist(records, rules), "postings": postings}


# ---------------------------------------------------------------- history, the waiting list (Section 6)

def history(approvals_root: Path = APPROVALS) -> list:
    """Every saved proposal folder with its records, oldest first. A file that cannot be read is noted in "broken",
    never a crash (red team: one bad record crashed propose and gate-status for every proposal)."""
    entries = []
    root = Path(approvals_root)
    for folder in sorted(p for p in root.iterdir() if p.is_dir()) if root.exists() else []:
        if not (folder / "proposal.json").exists():
            continue
        entry = {"folder": folder, "broken": {}}
        for name in ("proposal", "review", "decision", "closed", "queue-written"):
            path = folder / f"{name}.json"
            try:
                entry[name] = read_json(path) if path.exists() else None
            except (BrokenInput, OSError) as exc:
                entry[name], entry["broken"][name] = None, str(exc)
        entries.append(entry)
    return entries


def usable(entries: list) -> list:
    """The entries whose proposal is valid and sits in the folder named after it (red team: a copied folder)."""
    return [e for e in entries if isinstance(e.get("proposal"), dict) and not proposal_problems(e["proposal"])
            and Path(e["folder"]).name == e["proposal"].get("proposal_id")]


def record_problems(folder: Path, proposal: dict, decision: dict, review_record, now: datetime) -> list:
    """Section 4, step 6: the records belong together. Red team: a decision never reviewed, dated in the future or
    copied into another folder passed every other check."""
    problems = []
    if Path(folder).name != proposal.get("proposal_id"):
        problems.append("the folder is not named after the proposal id (a copied folder is not a decision)")
    if not isinstance(review_record, dict) or set(review_record) != set(REVIEW_KEYS):
        problems.append("review.json is missing or does not have exactly its four keys")
    else:
        problems += [f"review.json's {key} is not the decision's" for key in REVIEW_KEYS
                     if review_record[key] != decision.get(key)]
    page = Path(folder) / "REVIEW.md"
    if not page.is_file() or sha256_file(page) != decision.get("review_page_sha256"):
        problems.append("REVIEW.md is missing or is not the page the decision was made on")
    try:
        created = parse_utc(proposal.get("created_at"))
        started = parse_utc(decision.get("review_started_at"))
        decided = parse_utc(decision.get("decided_at"))
    except BrokenInput as exc:
        return problems + [str(exc)]
    if started < created:
        problems.append("the review started before the proposal existed")
    if decided > now:
        problems.append("the decision is dated after now")
    return problems


def decision_trouble(entry: dict, now: datetime) -> list:
    """Why an entry's decision is not a valid decision; empty when it is one. An unreadable file, Section 3's record
    problems, records that do not belong together, or a closed.json the gate did not write all count."""
    if entry.get("broken"):
        return [f"{name}.json: {why}" for name, why in entry["broken"].items()]
    decision = entry.get("decision")
    problems = decision_problems(decision, entry["proposal"])
    if not problems:
        problems = record_problems(entry["folder"], entry["proposal"], decision, entry.get("review"), now)
    closed = entry.get("closed")
    if closed is not None and not (isinstance(closed, dict) and closed.get("by") in ("use", "cancel", "revoke")
                                   and closed.get("decision_id") == (decision or {}).get("decision_id")):
        problems.append("closed.json is not one the gate writes for this decision")
    return problems


WAITS_AGAIN = ("deferred", "expired", "revoked", "returned", "unwritten")  # statuses whose postings wait again


def statuses(entries: list, now: datetime) -> dict:
    """The latest status of each posting key from the valid recorded decisions (Section 3, what happens after each).
    An invalid record is not a decision, so its postings count as undecided."""
    _aware(now)
    found = {}
    decided = [e for e in usable(entries) if e.get("decision") is not None and not decision_trouble(e, now)]
    for entry in sorted(decided, key=lambda e: parse_utc(e["decision"]["decided_at"])):
        decision, closed = entry["decision"], entry.get("closed") or {}
        hashes = entry["proposal"].get("posting_hashes", {})
        ended = expired(decision, now)
        for outcome in decision["outcomes"]:
            key = posting_key(outcome)
            kind = outcome["outcome"]
            if closed.get("by") == "cancel":
                status = "returned"  # rule 3: a change cancelled the yes, and the whole decision comes back
            elif closed.get("by") == "revoke":
                status = "revoked"  # the decision was taken back unused: every posting in it comes back
            elif kind == "approve" and closed.get("by") == "use":
                status = "queued" if entry.get("queue-written") else "unwritten"  # red team: closed, never written
            elif kind == "approve":
                status = "expired" if ended else "pending"
            else:
                status = {"refuse": "refused", "defer": "deferred", "escalate": "held"}[kind]
            found[key] = {"status": status, "content": hashes.get(key), "decision_id": decision["decision_id"],
                          "escalated_to": outcome.get("escalated_to")}
    return found


def waiting_pool(current: dict, entries: list, now: datetime) -> tuple:
    """The postings waiting for a decision, in FILTER.md's rank order, and whether intake is paused (rule 5).

    The waiting list is what earlier proposals put on it (proposed or listed as waiting), for as long as FILTER.md
    still keeps the posting. If more than 15 postings are on it, intake pauses: postings the gate has never shown wait
    outside the list until it shrinks."""
    known = statuses(entries, now)
    seen_before = set()
    for entry in usable(entries):
        seen_before.update(posting_key(p) for p in entry["proposal"]["bound"]["target"]["postings"])
        listed = entry["proposal"].get("display", {}).get("waiting", [])
        if isinstance(listed, list):
            seen_before.update(k for k in listed if isinstance(k, str))
    by_key = {r["_key"]: r for r in current["records"]}
    pool = {}
    for record in current["chosen"]["top"]:
        pool[record["_key"]] = record
    for key in sorted(seen_before):  # red team: a listed posting stays listed after leaving today's top 10
        record = by_key.get(key)
        if key not in pool and record and record["fate"] == "kept":
            pool[key] = record
    waiting = []
    for key, record in pool.items():
        status = known.get(key)
        if status and status["status"] in ("queued", "held", "pending"):
            continue
        if status and status["status"] == "refused" and status["content"] == posting_hash(current["postings"][key]):
            continue  # refused, and its content has not changed since
        waiting.append(record)
    waiting.sort(key=flt._order)
    listed = [r for r in waiting if r["_key"] in seen_before]  # already on the waiting list from earlier proposals
    paused = len(listed) > WAIT_LIMIT
    if paused:  # intake paused: no new posting joins the waiting list (Section 6)
        waiting = listed
    return waiting, paused


def propose(now: datetime, *, current: dict = None, approvals_root: Path = APPROVALS, budget: int = None) -> dict:
    """Build and save the next proposal: at most rule 5's budget (3 from 1.3), in rank order; the rest wait (Section 6)."""
    _aware(now)
    budget = budget_at(now) if budget is None else budget
    current = current or current_shortlist()
    entries = history(approvals_root)
    waiting, paused = waiting_pool(current, entries, now)
    chosen, rest = waiting[:budget], waiting[budget:]
    if not chosen:  # nothing waits: no proposal is made, and that is not an error
        return {"folder": None, "proposal": None, "waiting": 0, "intake_paused": paused}
    previous = _previous_postings(entries)
    display = {
        "budget": budget, "budget_note": "rule 5; review time is recorded, never proof that every posting was read",
        "intake_paused": paused, "waiting": [r["_key"] for r in rest],
        "waiting_titles": [{"key": r["_key"], "title": r["title"], "score": r["score"]} for r in rest],
        "postings": [{"key": r["_key"], "rank": i + 1, "score": r["score"], "score_terms": r.get("score_terms"),
                      "cautions": r.get("cautions"), "flags": r.get("flags"), "publishedAt": r.get("publishedAt"),
                      "since_last_review": _since(current["postings"][r["_key"]], previous)}
                     for i, r in enumerate(chosen)],
        "sources": [{"board": f"{s['system']}:{s['name']}", "run": s.get("run"), "file": s.get("file"),
                     "sha256": s.get("sha256")} for s in current["sources"] if s.get("run")],
        "likely_reposts": _reposts([current["postings"][r["_key"]] for r in chosen], previous),
    }
    postings = [current["postings"][r["_key"]] for r in chosen]
    answers_from = {f"{s['system']}:{s['name']}": s["run"] for s in current["sources"] if s.get("run")
                    and any(p["system"] == s["system"] and p["board"] == s["name"] for p in postings)}
    proposal = new_proposal(postings, filter_version=current["filter_version"],
                            profile_sha256=current["profile_sha256"], answers_from=answers_from, now=now,
                            display=display, budget=budget)
    folder = save_proposal(proposal, approvals_root)
    return {"folder": folder, "proposal": proposal, "waiting": len(rest), "intake_paused": paused}


def _previous_postings(entries: list) -> dict:
    found = {}
    for entry in usable(entries):
        if entry.get("review"):  # only what I was actually shown counts as reviewed
            for posting in entry["proposal"]["bound"]["target"]["postings"]:
                found[posting_key(posting)] = posting
    return found


def _since(posting: dict, previous: dict) -> dict:
    old = previous.get(posting_key(posting))
    if old is None:
        return {"status": "new"}
    changed = changed_fields(old, posting)
    return {"status": "changed", "fields": changed} if changed else {"status": "unchanged"}


def changed_fields(old: dict, new: dict) -> list:
    a, b = _clean(old), _clean(new)
    for one in (a, b):
        _sort_posting(one)
    return [k for k in POSTING_KEYS if a.get(k) != b.get(k)]


def _reposts(postings: list, previous: dict) -> list:
    found = []
    for posting in postings:
        for key, old in previous.items():
            if key != posting_key(posting) and old["board"] == posting["board"] and \
                    _clean(old["title"]) == _clean(posting["title"]) and \
                    _clean(old["description"]) == _clean(posting["description"]):
                found.append({"posting": posting_key(posting), "likely_repost_of": key})
    return found


# ---------------------------------------------------------------- the review page (Section 3)

def _visible(text) -> str:
    """Board text with hidden characters shown: control and direction-override characters become U+FFFD."""
    return _HIDDEN.sub("\ufffd", str(text))


def _page_line(text) -> str:
    """Board text for one line of the page: whitespace runs made one space and HTML escaped, so a posting cannot hide
    words in a comment or start new page structure (red team: board text could hide or forge parts of REVIEW.md)."""
    flat = " ".join(_visible(text).split())
    return flat.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _page_cell(text) -> str:
    return _page_line(text).replace("|", "\\|")


def _code(text) -> str:
    """Board text as inline code: shown literally, never a link, with a fence longer than any backtick run in it."""
    flat = " ".join(_visible(text).split())
    fence = "`" * (max((len(run) for run in re.findall(r"`+", flat)), default=0) + 1)
    pad = " " if flat.startswith("`") or flat.endswith("`") else ""
    return f"{fence}{pad}{flat}{pad}{fence}"


def _quoted(text: str) -> list:
    """The full posting text as quoted lines: every kind of line break starts a new quoted line, HTML is escaped and
    a line that would start page structure (a heading, a list, a fence, a table) is escaped too."""
    lines = []
    for line in _LINE_BREAK.split(_visible(text)):
        line = line.rstrip().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        start = _ORDERED_START.match(line) or _BLOCK_START.match(line)
        if start:  # "1." becomes "1\.", "#" becomes "\#": shown as text, never as a heading, list or fence
            line = start.group(1) + "\\" + line[start.end(1):]
        lines.append(("> " + line) if line.strip() else ">")
    return lines


def _facts_text(facts: dict) -> str:
    parts = [", ".join(v for v in (a.get("locality"), a.get("region"), a.get("country")) if v) or "(empty address)"
             for a in facts.get("addresses", [])]
    if facts.get("country"):
        parts.append(f"country {facts['country']}")
    if facts.get("workplace_type"):
        parts.append(f"workplace type {facts['workplace_type']}")
    return "; ".join(parts) if parts else "none beyond the location text"


def review_page(proposal: dict, folder: Path = None) -> str:
    bound, display = proposal["bound"], proposal.get("display", {})
    sources = display.get("sources", [])
    evidence = [f"- **Evidence:** {_link('FILTER.md', folder)} version {bound['evidence']['filter_version']}; "
                f"{_link(str(flt.JANE.relative_to(REPO)), folder)} (Jane Doe, fictional), SHA-256 "
                f"`{bound['evidence']['profile_sha256']}`; the saved answers the postings come from:"]
    evidence += [f"  - `{s['board']}`, run `{s['run']}`: {_link(s.get('file'), folder)}, SHA-256 `{s.get('sha256')}`"
                 for s in sources] or ["  - " + ", ".join(f"`{b}` (run `{r}`)" for b, r in
                                                          sorted(bound["scope"]["answers_from"].items()))]
    shown = {d["key"]: d for d in display.get("postings", [])}
    lines = [f"# Review: proposal {proposal['proposal_id']}", "",
             f"- **Action:** `{bound['action']}`: write one new version of Jane's apply queue holding the postings "
             "you approve. Nothing else happens.",
             f"- **Target:** `{bound['target']['queue']}/` and the {len(bound['target']['postings'])} postings below.",
             f"- **Effects:** {bound['effects']}.",
             f"- **Rollback limit:** {bound['rollback']}.",
             f"- **Confirmation code:** `{proposal['fingerprint'][:8]}` (the first 8 characters of the fingerprint "
             f"`{proposal['fingerprint']}`).",
             "- **Decide each posting:** approve, refuse, defer or escalate. Nothing is selected for you, and a "
             "posting you do not decide is not approved.",
             "- **Board text below is shown literally:** line breaks are kept, hidden characters show as �, and "
             "nothing in it can add a heading or a list to this page.",
             *evidence,
             f"- **Waiting after this review:** {len(display.get('waiting', []))} postings (listed at the end). Intake "
             + ("is PAUSED: more than 15 postings are waiting (rule 5)." if display.get("intake_paused")
                else "is open."), ""]
    for repost in display.get("likely_reposts", []):
        lines.append(f"- **Likely repost:** {_code(repost['posting'])} has the same title and description as "
                     f"{_code(repost['likely_repost_of'])}. It still needs its own decision (rule 3).")
    for number, posting in enumerate(sorted(bound["target"]["postings"],
                                            key=lambda p: shown.get(posting_key(p), {}).get("rank", 99)), 1):
        info = shown.get(posting_key(posting), {})
        since = info.get("since_last_review", {})
        status = since.get("status", "new")
        if status == "changed":
            status += ": " + ", ".join(since.get("fields", []))
        cautions = info.get("cautions") or []
        flags = info.get("flags") or []
        lines += ["", "---", "", f"## {number}. {_page_line(posting['title']) or '(no title)'}", "",
                  f"- **Posting:** {_code(posting_key(posting))}",
                  f"- **Since your last review:** {status}",
                  f"- **Rank and score:** rank {info.get('rank', '?')}; score {info.get('score', '?')}",
                  "- **Cautions:** " + ("; ".join(_page_line(c) for c in cautions) if cautions else "none"),
                  "- **Flags:** " + ("; ".join(_page_line(f"{f.get('rule')}: {f.get('why')}") for f in flags)
                                     if flags else "none"),
                  "- **Locations:** " + ("; ".join(_page_line(t) for t in posting["locations"])
                                         if posting["locations"] else "(none given)"),
                  f"- **Location facts:** {_page_line(_facts_text(posting['location_facts']))}",
                  f"- **Employment type:** {_page_line(posting['employment_type'] or '(not stated)')}",
                  "- **Link (the agent never opens it):** " + (_code(posting["url"]) if posting["url"] else "(none)"),
                  "", "Full posting text, exactly as bound:", ""]
        lines += _quoted(posting["description"] or "(empty)")
    if display.get("waiting_titles"):
        lines += ["", "---", "", "## Waiting (not in this review), in rank order", "", "| Rank | Posting | Score |",
                  "|---|---|---|"]
        offset = len(bound["target"]["postings"])
        lines += [f"| {offset + i + 1} | {_page_cell(w['title'])} ({_code(w['key'])}) | {_page_cell(w['score'])} |"
                  for i, w in enumerate(display["waiting_titles"])]
    return "\n".join(lines) + "\n"


def _link(target, folder) -> str:
    """A Markdown link from the review page's folder to a file named relative to the repo (Section 3: evidence links)."""
    if not target:
        return "(no file)"
    if folder is None:
        return f"`{target}`"
    path = Path(target) if Path(target).is_absolute() else REPO / target
    return f"[{target}]({os.path.relpath(path, Path(folder).resolve())})"


def review(folder: Path, now: datetime) -> dict:
    """Write REVIEW.md once and record when it was shown; the decision is tied to this page (Section 3)."""
    _aware(now)
    folder = Path(folder)
    proposal = load_proposal(folder)
    page = review_page(proposal, folder).encode("utf-8")
    try:
        _create_exclusive(folder / "REVIEW.md", page)
    except FileExistsError:
        raise Refused(f"refused: {folder.name} was already reviewed; open its REVIEW.md") from None
    record = {"proposal_id": proposal["proposal_id"], "fingerprint": proposal["fingerprint"],
              "review_page_sha256": hashlib.sha256(page).hexdigest(), "review_started_at": utc_text(_seconds(now))}
    _create_exclusive(folder / "review.json", record)
    return {"page": folder / "REVIEW.md", "code": proposal["fingerprint"][:8], "record": record}


# ---------------------------------------------------------------- the decision record (Section 3)

def decision_problems(decision, proposal: dict) -> list:
    """Every way a decision record breaks Section 3. An outcome is never read as truthy (G7)."""
    if not isinstance(decision, dict):
        return ["the decision record is not an object"]
    problems = []
    if set(decision) != set(DECISION_KEYS):
        missing = [k for k in DECISION_KEYS if k not in decision]
        extra = sorted(set(decision) - set(DECISION_KEYS))
        problems.append("the record's keys are wrong" + (f"; missing {missing}" if missing else "")
                        + (f"; extra {extra}" if extra else ""))
    if decision.get("format") != DECISION_FORMAT:
        problems.append(f"the format is not {DECISION_FORMAT}")
    if decision.get("proposal_id") != proposal.get("proposal_id") or \
            decision.get("decision_id") != "d-" + str(proposal.get("proposal_id")):
        problems.append("the decision does not name this proposal")
    recorded = decision.get("fingerprint")
    if not isinstance(recorded, str) or recorded != proposal.get("fingerprint"):
        problems.append("the decision's fingerprint is not the proposal's")
    if not isinstance(decision.get("review_page_sha256"), str) or not _HEX64.fullmatch(decision["review_page_sha256"]):
        problems.append("the review page's SHA-256 is missing")
    if not (isinstance(decision.get("approver"), str) and decision["approver"] == APPROVER):
        problems.append(f"the approver is not {APPROVER!r} (rule 2)")
    if not filled(decision.get("authority")):
        problems.append("the authority is missing")
    if not (isinstance(decision.get("confirmation"), str) and isinstance(proposal.get("fingerprint"), str)
            and decision["confirmation"] == proposal["fingerprint"][:8]):
        problems.append("the confirmation code is not the first 8 characters of the fingerprint")
    problems += _outcome_problems(decision.get("outcomes"), proposal)
    times = {}
    for name in ("review_started_at", "decided_at", "expires_at"):
        try:
            times[name] = parse_utc(decision.get(name))
        except BrokenInput as exc:
            problems.append(f"{name}: {exc}")
    if len(times) == 3:
        if times["expires_at"] != times["decided_at"] + LIFETIME:
            problems.append("expires_at is not exactly 24 hours after decided_at (rule 4)")
        if times["review_started_at"] > times["decided_at"]:
            problems.append("the decision is dated before the review started")
    return problems


def _outcome_problems(outcomes, proposal: dict) -> list:
    if not isinstance(outcomes, list):
        return ["the outcomes are not a list"]
    problems, seen = [], []
    for index, outcome in enumerate(outcomes):
        where = f"outcome {index + 1}"
        if not isinstance(outcome, dict):
            problems.append(f"{where} is not an object")
            continue
        kind = outcome.get("outcome")
        if not (isinstance(kind, str) and kind in OUTCOMES):
            problems.append(f"{where}: {kind!r} is not one of {', '.join(OUTCOMES)}")
        allowed = {"system", "board", "id", "outcome", "reason"} | ({"escalated_to"} if kind == "escalate" else set())
        if set(outcome) != allowed:
            problems.append(f"{where} does not have exactly the keys {', '.join(sorted(allowed))}")
        if not filled(outcome.get("reason")):
            problems.append(f"{where} has no reason")
        if kind == "escalate" and not filled(outcome.get("escalated_to")):
            problems.append(f"{where} escalates to no one")
        if not all(isinstance(outcome.get(k), str) for k in ("system", "board", "id")):
            problems.append(f"{where} does not name a posting in text")
        seen.append(posting_key(outcome))
    expected = [posting_key(p) for p in proposal["bound"]["target"]["postings"]]
    if sorted(seen) != sorted(expected) or len(seen) != len(set(seen)):
        problems.append("the outcomes do not name every posting in the proposal exactly once")
    return problems


def decide(folder: Path, outcomes: list, *, confirmation: str, approver: str, now: datetime) -> dict:
    """Record my decision once. Refused if the record would break Section 3 or the page changed since review."""
    _aware(now)
    folder = Path(folder)
    proposal = load_proposal(folder)
    review_path = folder / "review.json"
    if not review_path.exists() or not (folder / "REVIEW.md").is_file():
        raise Refused("refused: review the proposal first (`review`); a decision is tied to the page I saw")
    shown = read_json(review_path)
    if not isinstance(shown, dict) or set(shown) != set(REVIEW_KEYS):
        raise Refused("refused: review.json is not the record `review` writes")
    if sha256_file(folder / "REVIEW.md") != shown["review_page_sha256"]:
        raise Refused("refused: REVIEW.md changed after it was shown; the decision must match the page I read")
    decided = _seconds(now)
    decision = {"format": DECISION_FORMAT, "decision_id": "d-" + proposal["proposal_id"],
                "proposal_id": proposal["proposal_id"], "fingerprint": proposal["fingerprint"],
                "review_page_sha256": shown["review_page_sha256"], "approver": approver, "authority": AUTHORITY,
                "confirmation": confirmation, "outcomes": outcomes, "review_started_at": shown["review_started_at"],
                "decided_at": utc_text(decided), "expires_at": utc_text(decided + LIFETIME)}
    problems = decision_problems(decision, proposal)
    if problems:
        raise Refused("refused: the decision was not recorded: " + "; ".join(problems))
    try:
        _create_exclusive(folder / "decision.json", decision)
    except FileExistsError:
        raise Refused(f"refused: {folder.name} already has a decision; a new review means a new proposal") from None
    started = parse_utc(decision["review_started_at"])
    return {"decision": decision, "review_seconds": int((decided - started).total_seconds())}


# ---------------------------------------------------------------- the check at the moment of use (Section 4)

def fetch_fresh(boards: list, now: datetime, *, runs_root: Path = USE_RUNS, get=fetch.get_board, files=None,
                rules_path: Path = flt.FILTER_MD, profile_path: Path = flt.JANE) -> dict:
    """Fetch the scope's boards again now, under GATE.md's permission gate, and rebuild their postings."""
    _aware(now)
    files = files or gate_files()
    limits = run_gate.Budgets()  # GATE.md's budgets hold here too: one request per board, at most one run's worth
    if len(boards) > min(limits.boards, limits.requests):
        raise Refused(f"refused: {len(boards)} boards is over GATE.md's budget for one run")
    for entry in boards:  # red team: a board GATE.md refuses is refused before any folder is made
        system, _, name = str(entry).partition(":")
        providers.board_url(system, name)
    base = evidence.run_id_for(_seconds(now)) + "-gate-use"
    for number in range(1, 100):  # red team: two uses in the same second each get their own folder
        run_dir = files.check_write(Path(runs_root) / (base if number == 1 else f"{base}-{number}"))
        try:
            run_dir.mkdir(parents=True, exist_ok=False)
            break
        except FileExistsError:
            continue
    else:
        raise Refused(f"refused: 99 run folders named {base} already exist")
    from .loop import _save_answer  # the same layout as every other run: attempt-1.json.gz with its meta file
    fresh = {"postings": {}, "duplicates": {}, "unverified": [], "sources": [], "run_dir": files.shown(run_dir),
             "filter_version": flt.load_rules(rules_path)["version"], "profile_sha256": sha256_file(profile_path)}
    for entry in boards:
        system, name = entry.split(":", 1)
        folder = files.check_write(run_dir / "boards" / f"{system}-{name}")
        folder.mkdir(parents=True, exist_ok=False)
        try:
            response = get(providers.board_url(system, name))
        except (BoardNoAnswer, Redirected) as exc:
            fresh["unverified"].append({"board": entry, "why": str(exc)})
            continue
        saved = _save_answer(files, folder, 1, False, response, "live: the approval gate's fresh fetch at use")
        fresh["sources"].append({"board": entry, "status": response.status, "sha256": saved["sha256"],
                                 "file": files.shown(folder / saved["file"])})
        try:
            postings = providers.read(system, response.status, response.body)
        except Unverified as exc:
            fresh["unverified"].append({"board": entry, "why": str(exc)})
            continue
        for raw in postings:
            built = bound_posting(system, name, raw)
            key = posting_key(built)
            if key not in fresh["postings"]:
                fresh["postings"][key] = built
            elif posting_hash(fresh["postings"][key]) != posting_hash(built):  # red team: the last copy won
                fresh["duplicates"][key] = "listed more than once in the board's answer, with different content"
    return fresh


def rebuild_bound(bound: dict, fresh: dict) -> dict:
    """The proposal's bound part with every posting, FILTER.md's version and the profile hash taken fresh."""
    rebuilt = copy.deepcopy(bound)
    postings = []
    for posting in bound["target"]["postings"]:
        key = posting_key(posting)
        now_posting = fresh["postings"].get(key)
        if key in fresh.get("duplicates", {}):
            postings.append({"system": posting["system"], "board": posting["board"], "id": posting["id"],
                             "listed_twice": True})
        elif now_posting is not None:
            postings.append(copy.deepcopy(now_posting))
        else:
            postings.append({"system": posting["system"], "board": posting["board"], "id": posting["id"],
                             "gone": True})
    rebuilt["target"]["postings"] = postings
    rebuilt["evidence"]["filter_version"] = fresh["filter_version"]
    rebuilt["evidence"]["profile_sha256"] = fresh["profile_sha256"]
    return rebuilt


def differences(bound: dict, rebuilt: dict) -> list:
    """What changed between the decided bound part and the fresh one, posting by posting and field by field."""
    found = []
    old = {posting_key(p): p for p in bound["target"]["postings"]}
    for posting in rebuilt["target"]["postings"]:
        key, board = posting_key(posting), f"{posting['system']}:{posting['board']}"
        if posting.get("listed_twice"):
            found.append({"posting": key, "board": board,
                          "change": "listed more than once in the board's answer, with different content"})
        elif posting.get("gone"):
            found.append({"posting": key, "board": board,
                          "change": "gone from the board's answer (or reposted under a new id)"})
        else:
            fields = changed_fields(old[key], posting)
            if fields:
                found.append({"posting": key, "board": board, "change": "changed", "fields": fields})
    for name, label in (("filter_version", "FILTER.md's version"), ("profile_sha256", "Jane's profile")):
        if _clean(bound["evidence"].get(name)) != _clean(rebuilt["evidence"].get(name)):
            found.append({"posting": None, "board": None, "change": f"{label} changed",
                          "from": bound["evidence"].get(name), "to": rebuilt["evidence"].get(name)})
    return found


def check(proposal: dict, decision, fresh: dict, now: datetime) -> dict:
    """Section 4's predicate on the records and the fresh answers, with the clock passed in. The records' own checks
    (step 6) and closing (step 9) happen in `use`."""
    reasons = proposal_problems(proposal) + decision_problems(decision, proposal)
    if reasons:
        return {"status": "refused", "why": "the records break APPROVAL.md", "reasons": reasons, "changes": []}
    if expired(decision, now):
        return {"status": "refused", "why": "the yes has expired (rule 4)",
                "reasons": [f"now {utc_text(_seconds(now))} is not before {decision['expires_at']}"], "changes": []}
    unverified = {u["board"] for u in fresh["unverified"]}
    rebuilt = rebuild_bound(proposal["bound"], fresh)
    changes = [c for c in differences(proposal["bound"], rebuilt) if c["board"] not in unverified]
    if changes:  # red team: a change on a board that answered cancels, even while another board did not answer
        return {"status": "refused", "why": "the proposal changed after the decision (rule 3)",
                "reasons": ["the fresh answers do not match the decided postings"], "changes": changes,
                "cancels": True}
    if unverified:
        return {"status": "not_yet", "why": "a board could not be verified now, so the check cannot pass",
                "reasons": [f"{u['board']}: {u['why']}" for u in fresh["unverified"]], "changes": []}
    if fingerprint(rebuilt) != decision["fingerprint"]:
        return {"status": "refused", "why": "the proposal changed after the decision (rule 3)",
                "reasons": ["the fresh fingerprint does not match the decided one"], "changes": [], "cancels": True}
    return {"status": "pass", "why": "every check in Section 4 holds", "reasons": [], "changes": []}


def later_decisions(folder: Path, decision: dict, now: datetime) -> list:
    """Red team: an older yes must not beat a newer no. A valid decision in another folder, made at the same time or
    later and not revoked, that gives one of this decision's approved postings another outcome blocks the use."""
    mine, approved = parse_utc(decision["decided_at"]), _approved_keys(decision)
    found = []
    for entry in usable(history(Path(folder).parent)):
        other = entry.get("decision")
        if Path(entry["folder"]).name == Path(folder).name or other is None or decision_trouble(entry, now):
            continue
        if (entry.get("closed") or {}).get("by") == "revoke" or parse_utc(other["decided_at"]) < mine:
            continue
        found += [f"{posting_key(o)}: {other['decision_id']} says {o['outcome']} at {other['decided_at']}"
                  for o in other["outcomes"] if posting_key(o) in approved and o["outcome"] != "approve"]
    return found


def _queue_version_problem(data, number: int, previous: list, approvals_root: Path) -> str:
    """Why one queue version cannot be traced to a used decision (red team: a planted version was carried forward)."""
    if not isinstance(data, dict) or set(data) != set(QUEUE_KEYS) or data.get("format") != QUEUE_FORMAT:
        return "it is not a queue file the gate writes"
    if data["version"] != number or data["previous"] != (f"queue.v{number - 1}.json" if number > 1 else None):
        return "its version or previous file is not its place in the chain"
    added = data["postings"][len(previous):] if isinstance(data["postings"], list) else None
    if added is None or data["postings"][:len(previous)] != previous or \
            data["added"] != [posting_key(p) for p in added if isinstance(p, dict)] or not added:
        return "it does not hold the previous version's postings followed by the postings it added"
    folder = Path(approvals_root) / str(data["proposal_id"])
    try:
        proposal, decision = read_json(folder / "proposal.json"), read_json(folder / "decision.json")
        closed = read_json(folder / "closed.json")
    except (BrokenInput, OSError):
        return f"its decision folder {folder.name} cannot be read"
    if proposal_problems(proposal) or decision_problems(decision, proposal) or folder.name != proposal["proposal_id"]:
        return f"its decision in {folder.name} is not a valid decision"
    if decision["decision_id"] != data["decision_id"] or decision["fingerprint"] != data["fingerprint"] or \
            not isinstance(closed, dict) or closed.get("by") != "use" or closed.get("decision_id") != data["decision_id"]:
        return f"{data['decision_id']} was not used by the gate"
    approved = {posting_key(p): posting_hash(p) for p in proposal["bound"]["target"]["postings"]
                if posting_key(p) in _approved_keys(decision)}
    if any(approved.get(posting_key(p)) != posting_hash(p) for p in added):
        return f"it adds postings {data['decision_id']} did not approve, or not as approved"
    return ""


def queue_problems(queue_root: Path, approvals_root: Path, decision: dict, proposal: dict) -> list:
    """Before closing (Section 4, step 8): the queue folder holds only queue.v1 to vN, each traced to a used decision,
    none from this decision, and no approved posting already queued with other content. Red team: odd files crashed
    the write after closing, a planted version was carried forward, and a copied decision wrote twice."""
    root = Path(queue_root)
    if not root.exists():
        return []
    versions, problems = {}, []
    for path in sorted(root.iterdir()):
        match = _QUEUE_NAME.fullmatch(path.name)
        if not match or not path.is_file():
            problems.append(f"{path.name} is not a file the gate writes")
        else:
            versions[int(match.group(1))] = path
    if problems:
        return problems
    if sorted(versions) != list(range(1, len(versions) + 1)):
        return ["the queue versions are not numbered 1 to N without a gap"]
    previous = []
    for number in range(1, len(versions) + 1):
        try:
            data = read_json(versions[number])
        except BrokenInput as exc:
            return [f"queue.v{number}.json: {exc}"]
        why = _queue_version_problem(data, number, previous, approvals_root)
        if why:
            return [f"queue.v{number}.json: {why}"]
        if data["decision_id"] == decision["decision_id"]:
            return [f"queue.v{number}.json already holds this decision's postings (a decision is used once)"]
        previous = data["postings"]
    queued = {posting_key(p): posting_hash(p) for p in previous}
    return [f"{posting_key(p)} is already in the queue with other content"
            for p in proposal["bound"]["target"]["postings"] if posting_key(p) in _approved_keys(decision)
            and posting_key(p) in queued and queued[posting_key(p)] != posting_hash(p)]


def _close(path: Path, record: dict, pause=None) -> None:
    """Create the decision's closed.json, or raise FileExistsError: checking and closing are one step (Section 4)."""
    if pause is not None:
        pause()
    _create_exclusive(path, record)


def _closed_by(folder: Path) -> str:
    try:
        closed = read_json(Path(folder) / "closed.json")
    except BrokenInput:
        return "an unreadable record"
    return str(closed.get("by")) if isinstance(closed, dict) else "an unreadable record"


def _refused(folder: Path, now: datetime, why: str, reasons: list = ()) -> dict:
    return _record_attempt(folder, now, {"status": "refused", "why": why, "reasons": list(reasons), "changes": []})


def use(folder: Path, now: datetime, *, fetch_boards=None, queue_root: Path = QUEUE, pause_before_close=None) -> dict:
    """Write the approved postings to the queue only if every check holds; otherwise record why not."""
    _aware(now)
    folder = Path(folder)
    if not (folder / "proposal.json").is_file():
        raise Refused(f"refused: {folder.name} holds no proposal")
    if not (folder / "decision.json").exists():
        return _refused(folder, now, "there is no decision to use")
    if (folder / "closed.json").exists():  # the atomic create below is what decides; this only explains early
        return _refused(folder, now, f"the decision is already closed by {_closed_by(folder)}")
    try:
        proposal, decision = read_json(folder / "proposal.json"), read_json(folder / "decision.json")
        review_record = read_json(folder / "review.json") if (folder / "review.json").exists() else None
    except BrokenInput as exc:
        return _refused(folder, now, "a record cannot be read", [str(exc)])
    pre = proposal_problems(proposal) + decision_problems(decision, proposal)  # before any request is sent
    if not pre:
        pre = record_problems(folder, proposal, decision, review_record, now)
    if pre:
        return _refused(folder, now, "the records break APPROVAL.md", pre)
    if expired(decision, now):
        return _refused(folder, now, "the yes has expired (rule 4)",
                        [f"now {utc_text(_seconds(now))} is not before {decision['expires_at']}"])
    later = later_decisions(folder, decision, now)
    if later:
        return _refused(folder, now, "a later decision gives an approved posting another outcome", later)
    trouble = queue_problems(Path(queue_root), folder.parent, decision, proposal)
    if trouble:
        return _refused(folder, now, "the queue folder holds something the gate cannot trace", trouble)
    try:
        fresh = (fetch_boards or fetch_fresh)(proposal["bound"]["scope"]["boards"], now)
    except (Refused, BrokenInput) as exc:
        return _refused(folder, now, "the fresh fetch could not run", [str(exc)])
    verdict = check(proposal, decision, fresh, now)
    verdict["fresh"] = {k: fresh.get(k) for k in ("run_dir", "sources", "unverified", "filter_version",
                                                  "profile_sha256")}
    if verdict["status"] != "pass":
        if verdict.get("cancels"):  # rule 3: the yes stops counting, even if the text changes back later
            try:
                _close(folder / "closed.json", {"by": "cancel", "decision_id": decision["decision_id"],
                                                "proposal_id": proposal["proposal_id"],
                                                "cancelled_at": utc_text(_seconds(now)),
                                                "changes": verdict["changes"], "fresh_run": fresh.get("run_dir")})
            except FileExistsError:
                pass  # already closed by a use or a revocation at the same moment; nothing is written either way
        return _record_attempt(folder, now, verdict)
    record = {"by": "use", "decision_id": decision["decision_id"], "proposal_id": proposal["proposal_id"],
              "used_at": utc_text(_seconds(now)), "fingerprint": decision["fingerprint"],
              "fresh_run": fresh.get("run_dir"), "fresh_sources": fresh.get("sources"),
              "fresh_filter_version": fresh.get("filter_version"), "fresh_profile_sha256": fresh.get("profile_sha256")}
    try:
        _close(folder / "closed.json", record, pause_before_close)
    except FileExistsError:
        return _refused(folder, now, "the decision was closed by another use or a revocation at the same moment")
    approved_keys = _approved_keys(decision)
    approved = [p for p in proposal["bound"]["target"]["postings"] if posting_key(p) in approved_keys]
    if not approved:
        return {"status": "used", "queue_file": None, "approved": 0, "why": "no posting was approved; nothing written"}
    try:
        queue_file = write_queue(Path(queue_root), decision, proposal, approved, now, approvals_root=folder.parent)
    except (BrokenInput, Refused, OSError) as exc:  # closed, not written: the gate fails closed (Section 4)
        return _refused(folder, now, "the decision is closed but the queue was not written; a new decision is "
                                     "needed", [str(exc)])
    _create_exclusive(folder / "queue-written.json", {"decision_id": decision["decision_id"],
                                                      "queue_file": queue_file.name,
                                                      "written_at": utc_text(_seconds(now))})
    return {"status": "used", "queue_file": queue_file, "approved": len(approved), "why": "every check held"}


def _record_attempt(folder: Path, now: datetime, verdict: dict) -> dict:
    """A refused or not-yet use is a recorded outcome, never only an error message (Section 4)."""
    attempts = Path(folder) / "attempts"
    attempts.mkdir(exist_ok=True)
    stamp = evidence.run_id_for(_seconds(now))
    for n in range(1, 1000):
        try:
            _create_exclusive(attempts / f"{stamp}-{n}-{verdict['status']}.json",
                              {**verdict, "at": utc_text(_seconds(now))})
            break
        except FileExistsError:
            continue
    return verdict


def write_queue(queue_root: Path, decision: dict, proposal: dict, approved: list, now: datetime,
                approvals_root: Path = None) -> Path:
    """Jane's apply queue: a new version holding the previous postings plus the newly approved ones. With the
    approvals folder given, every existing version is traced to a used decision first (Section 4)."""
    queue_root.mkdir(parents=True, exist_ok=True)
    for _ in range(20):  # red team: never a loop without an end
        if approvals_root is not None:
            trouble = queue_problems(queue_root, approvals_root, decision, proposal)
            if trouble:
                raise Refused("refused: the queue folder holds something the gate cannot trace: " + "; ".join(trouble))
        versions = sorted(int(m.group(1)) for m in (_QUEUE_NAME.fullmatch(p.name) for p in queue_root.iterdir()) if m)
        previous = read_json(queue_root / f"queue.v{versions[-1]}.json") if versions else None
        keys = {posting_key(p) for p in previous["postings"]} if previous else set()
        number = (versions[-1] + 1) if versions else 1
        data = {"format": QUEUE_FORMAT, "version": number,
                "previous": f"queue.v{versions[-1]}.json" if versions else None,
                "written_at": utc_text(_seconds(now)), "decision_id": decision["decision_id"],
                "proposal_id": proposal["proposal_id"], "fingerprint": decision["fingerprint"],
                "added": [posting_key(p) for p in approved if posting_key(p) not in keys],
                "postings": (previous["postings"] if previous else []) +
                [p for p in approved if posting_key(p) not in keys]}
        path = queue_root / f"queue.v{number}.json"
        try:
            _create_exclusive(path, data)
            return path
        except FileExistsError:
            continue  # another decision wrote this version first; build on it
    raise Refused("refused: the queue kept changing while this decision tried to write it")


# ---------------------------------------------------------------- revocation (Section 5)

def revoke(folder: Path, *, reason: str, approver: str, now: datetime) -> dict:
    _aware(now)
    folder = Path(folder)
    proposal = load_proposal(folder)
    if not (folder / "decision.json").exists():
        raise Refused("refused: there is no decision to revoke")
    if approver != APPROVER:
        raise Refused(f"refused: only {APPROVER} may revoke (rule 2)")
    if not filled(reason):
        raise Refused("refused: a revocation needs a reason (rule 2)")
    entry = {"folder": folder, "proposal": proposal, "broken": {}}
    for name in ("review", "decision"):
        try:
            entry[name] = read_json(folder / f"{name}.json") if (folder / f"{name}.json").exists() else None
        except BrokenInput as exc:
            entry[name], entry["broken"][name] = None, str(exc)
    trouble = decision_trouble(entry, now)
    if trouble:  # red team: a record without a decision_id crashed revoke
        raise Refused("refused: nothing to revoke: the decision record is not a valid decision: " + "; ".join(trouble))
    decision = entry["decision"]
    record = {"by": "revoke", "decision_id": decision["decision_id"], "proposal_id": proposal["proposal_id"],
              "revoked_by": approver, "authority": AUTHORITY, "reason": reason.strip(),
              "revoked_at": utc_text(_seconds(now)),
              "started_work": "none: a revocation wins only if the decision has not been used"}
    try:
        _close(folder / "closed.json", record)
    except FileExistsError:
        closed_by = _closed_by(folder)
        raise Refused(f"refused: the decision is already closed by {closed_by}"
                      + ("; the queue version it wrote stays, remove it by hand if needed" if closed_by == "use"
                         else "")) from None
    return record


# ---------------------------------------------------------------- the status report (Section 6)

def open_decisions(entries: list, now: datetime) -> list:
    """Valid decisions not yet closed or expired: each can be used once before its expires_at."""
    return [e["decision"] for e in usable(entries) if e.get("decision") is not None and e.get("closed") is None
            and not decision_trouble(e, now) and not expired(e["decision"], now)]


def status_report(entries: list, now: datetime) -> dict:
    _aware(now)
    known = statuses(entries, now)
    counts = {k: 0 for k in OUTCOMES}
    minutes, invalid = [], []
    valid_folders = {Path(e["folder"]).name for e in usable(entries)}
    for entry in entries:
        name = Path(entry["folder"]).name
        if name not in valid_folders:
            invalid.append(name)
            continue
        if entry.get("decision") is None and not entry.get("broken"):
            continue
        if decision_trouble(entry, now):
            invalid.append(name)
            continue
        decision = entry["decision"]
        for outcome in decision["outcomes"]:
            counts[outcome["outcome"]] += 1
        minutes.append(round((parse_utc(decision["decided_at"]) - parse_utc(decision["review_started_at"]))
                             .total_seconds() / 60, 1))
    by_status = {}
    for key, value in known.items():
        by_status.setdefault(value["status"], []).append(key)
    return {"proposals": len(entries), "budget": BUDGET, "budget_note": "rule 5 (1.3); review time is recorded, never proof that every posting was read",
            "review_minutes": minutes, "outcomes": counts, "postings_by_status": by_status,
            "held_escalations": [{"posting": k, "waits_for": v["escalated_to"]} for k, v in known.items()
                                 if v["status"] == "held"], "invalid_decisions": invalid}
