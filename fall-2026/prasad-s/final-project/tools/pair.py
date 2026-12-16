"""The "prefers" vs "requires" pair (tests/expected/prefers_requires_cases.md R1-R6; FILTER.md §5 v2.1;
DECISIONS.md D5, D6; Build 5). Run from the project folder:

    python3.13 -B tools/pair.py check                     R1: the pair, and the diff between their texts
    python3.13 -B tools/pair.py rules                     R3: FILTER v2 on both
    python3.13 -B tools/pair.py prep NAME                 R4, R5: one judge chat's prompt, to the clipboard
    python3.13 -B tools/pair.py save NAME --model M --chat TEXT [--retry] [--from-file PATH]     R4
    python3.13 -B tools/pair.py report                    R6: the report
    python3.13 -B tools/pair.py rebuild                   rebuild the report, compare byte for byte, write nothing

NAME is row31 (JS3's development row 31, greenhouse:stripe 8204227, a real posting) or twin-constructed
(its constructed twin, eval/constructed/required-8204227.json: the same posting with its years stated as
required instead of preferred). The twin's board is the one tests/expected/eval_set.md records for E12.

A tool outside the agent. It changes no shared code: it calls tools/eval_final.py's functions (the
prompt, the block, the rules' cleaned fields, the committed check, the corpus and persona loading, the
judge-v2 checker with D6's rule, create-only writing) and label_view's cleaning, unchanged, and it writes
only under eval/pair/, never eval/judge_replies/ or eval/final/, so the sealed evaluation's report and
rebuilds stay byte-identical.

Row 31 is read from the corpus file the twin was built from, ../js1-contract-and-watch/evidence/
stripe_jobs_content_true_2026-10-25.json (decided 2026-12-16: the twin's source copy keeps the pair
matched by construction), after every corpus file is checked against vault/corpus_manifest.tsv; only the
one posting with that board and id is taken from it. check also says whether the latest corpus copy of
row 31 (FILTER.md §3) has the same title, location and text: yes or no. The twin file must be committed,
unchanged, and hash to the SHA-256 eval_set.md records for it (pinned here as TWIN_SHA256).

Before any posting is read, both sealed sets (vault/final_heldout_ids.tsv and vault/js3_heldout_ids_v2.tsv,
every rank recomputed, through tools/filter_run.py's read_sealed) are checked for row 31's board and id;
the twin's own id is checked as soon as its file is read, before anything from it is used. A sealed hit
refuses and never prints the id.

Every command first: an unknown NAME or a bad argument refuses; vault/final_heldout_ids.tsv must match its
hash (label_view's check); then the committed files its step needs (git: tracked and unchanged from HEAD):
    check            eval/pair/hand_verdicts.tsv, the twin file, eval/judge_prompt_v2.txt
    rules            those, and eval/pair/check.txt
    prep, save       those, and eval/pair/rules.tsv
    report           those, and every file in eval/pair/replies/
Then each refuses if its own output exists (prep and save: a valid reply, or a recorded abstention), before
any posting is read. save reads --from-file before the hash check, so a bad path refuses first. rebuild
needs no git.

eval/pair/hand_verdicts.tsv is Prasad's, written and committed before check runs (R2): a header line
"name<TAB>verdict", then one line per name, verdict worth, not_worth or unclear (FILTER.md §5). Only the
report reads the verdicts; every command checks the file's shape.

What each writes, all create-only (mode "x"):
    check    eval/pair/check.txt: the sources and their SHA-256, title and location same or not, the word
             diff of the cleaned texts with up to 8 words of context, the names of other job fields that
             differ (read by no verdict), the latest-copy line, and the result. Written only when the texts
             differ in exactly one span, whose row 31 side holds "prefer" and twin side "requir" (in any
             case), with title and location the same, and the twin's title, location and text hold
             "construct" (in any case) no more often than row 31's (R5); otherwise every difference is
             printed and nothing is written. prep runs the same comparison again before it copies.
    rules    eval/pair/rules.tsv: name, constructed, verdict, mapped, failed, missing; FILTER v2 (C1-C4,
             agent/filter.py's V2_OPTIONS), the sealed set's rules arm; no reason text.
    save     eval/pair/replies/NAME.txt and NAME.json; NAME_retry.txt and NAME_retry.json; NAME_abstained.json
             after a failed retry (E7: one retry, then abstain).
    report   eval/pair/report.md: no time, fixed order, so rebuild gives the same bytes.

The judge's block is eval_final.block of label_view's cleaned title, location and text — TITLE, LOCATION,
CONTENT and nothing else — so no id, URL or "constructed" key reaches the judge: the twin reads like a
real posting apart from the one word (R5). The constructed label lives in the name twin-constructed, its
reply files, its records ("constructed": true) and the report. Every command that reads a posting checks
that the rules' cleaned fields equal label_view's, as eval_final.same_text does. prep prints the name, the
set, the prompt version and the character count; save prints the paths, the byte count and the checker's
word; neither prints a reply or posting text. A save record holds the name, constructed, the source and its
SHA-256, the attempt, the model and the chat statement as typed, the prompt's version and SHA-256, the time,
the reply's SHA-256, the checker result, its rule ("judge-v2, D6 (2026-12-15)"), the verdict and the problems.

Standard library only.
"""

import argparse
import difflib
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from agent import adapters  # noqa: E402
from agent import filter as filters  # noqa: E402
from tools import chat_common, eval_final, filter_run, label_view, seal_draw  # noqa: E402


@dataclass(frozen=True)
class Pair:
    board: str
    row_id: str
    row_file: str  # the corpus file row 31 is read from: the twin's source copy
    twin_file: str
    twin_sha256: str


PAIR = Pair("greenhouse:stripe", "8204227", seal_draw.J1 + "evidence/stripe_jobs_content_true_2026-10-25.json",
            "eval/constructed/required-8204227.json",
            "d62c1777e7ff942f4c5ffce1cefb574baa4d1bf0161f9cdb39860826581f3995")  # tests/expected/eval_set.md, E12

ROW, TWIN = "row31", "twin-constructed"
NAMES = (ROW, TWIN)
PAIR_DIR = "eval/pair"
HAND_FILE = f"{PAIR_DIR}/hand_verdicts.tsv"
CHECK_FILE = f"{PAIR_DIR}/check.txt"
RULES_FILE = f"{PAIR_DIR}/rules.tsv"
REPLIES_DIR = f"{PAIR_DIR}/replies"
REPORT_FILE = f"{PAIR_DIR}/report.md"
HAND_HEADER = ("name", "verdict")
RULES_HEADER = ("name", "constructed", "verdict", "mapped", "failed", "missing")
PROMPT_FILE = eval_final.PROMPT_FILE
VALID, INVALID = eval_final.VALID, eval_final.INVALID
CONTEXT = 8  # words of context on each side of a change
PREFER, REQUIRE = re.compile("prefer", re.IGNORECASE), re.compile("requir", re.IGNORECASE)
MARK = re.compile("construct", re.IGNORECASE)  # R5: no label the judge can read
FIELDS_READ = ("title", "location", "content")  # the job fields a verdict reads (title, location.name, content)
LIMITS = ("Limits. Two development postings, one matched case: not a rate, and not held-out evidence. Row 31 is "
          "JS3 development data, and its twin was constructed from it by changing one word. The sealed set could "
          "not show the judge rescuing a fit; this pair can show it on development data, and nothing more.")


class PairError(Exception):
    """A refusal. Nothing is written. No message holds a sealed id or any posting text."""


@dataclass
class Member:
    name: str
    constructed: bool
    source: str  # the file it was read from, relative to the project folder
    source_sha256: str
    job: dict  # the raw job, which label_view's cleaning reads
    posting: dict  # the adapter's posting, which the rules and the checker read


# ---------------------------------------------------------------- the guards

def check_name(name):
    if name not in NAMES:
        raise PairError(f"refused: the name must be {ROW} or {TWIN}")
    return name


def check_seal(root):
    try:
        label_view.check_final_seal(root)
    except label_view.ViewError as exc:
        raise PairError(str(exc)) from exc


def committed(root, pair, *extra):
    rels = [HAND_FILE, pair.twin_file, PROMPT_FILE, *extra]
    try:
        eval_final.require_committed(root, rels, "the pair's steps run on committed files, in order")
    except eval_final.EvalError as exc:
        raise PairError(str(exc)) from exc


def read_hand(root):
    """{name: verdict} from eval/pair/hand_verdicts.tsv (R2), or refuse naming a line, never a cell."""
    try:
        lines = (Path(root) / HAND_FILE).read_text(encoding="utf-8").split("\n")
    except (OSError, UnicodeDecodeError) as exc:
        raise PairError(f"refused: cannot read {HAND_FILE} ({type(exc).__name__})") from exc
    if lines and lines[-1] == "":
        lines.pop()
    if not lines or tuple(lines[0].split("\t")) != HAND_HEADER:
        raise PairError(f"refused: {HAND_FILE} line 1 is not the header \"name<TAB>verdict\"")
    verdicts = {}
    for number, line in enumerate(lines[1:], start=2):
        cells = line.split("\t")
        if len(cells) != 2 or cells[0] not in NAMES or cells[1] not in label_view.VERDICTS or cells[0] in verdicts:
            raise PairError(f"refused: {HAND_FILE} line {number} is not one of {ROW} or {TWIN} with worth, "
                            f"not_worth or unclear, once each")
        verdicts[cells[0]] = cells[1]
    if set(verdicts) != set(NAMES):
        raise PairError(f"refused: {HAND_FILE} must give a verdict for both {ROW} and {TWIN}")
    return verdicts


def must_not_exist(root, *rels):
    for rel in rels:
        if (Path(root) / rel).exists():
            raise PairError(f"refused: {rel} already exists; nothing overwritten")


def read_sealed(root):
    try:
        return filter_run.read_sealed(root)
    except filter_run.FilterRunError as exc:
        raise PairError(f"refused: cannot read the sealed sets, so nothing is read: {exc}") from exc


SEALED = "refused: a member of the pair is in a sealed set (SEAL.md); nothing read, nothing written"


# ---------------------------------------------------------------- reading the pair

def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _job(raw, posting_id, rel):
    data = json.loads(raw)
    found = [job for job in data["jobs"] if isinstance(job, dict) and str(job.get("id")) == posting_id]
    if len(found) != 1:
        raise PairError(f"refused: {rel} does not hold the pair's posting exactly once")
    return found[0]


def _posting(raw, posting_id, rel):
    try:
        found = [p for p in adapters.greenhouse(raw) if p["posting_id"] == posting_id]
    except adapters.UnexpectedShape as exc:
        raise PairError(f"refused: {rel} is not a Greenhouse board response") from exc
    if len(found) != 1:
        raise PairError(f"refused: {rel} does not hold the pair's posting exactly once")
    return found[0]


def shown(board, job):
    """(title, location, text) as label_view shows them (FILTER.md F1), None where missing."""
    try:
        return label_view.clean_title(board, job), label_view.clean_location(board, job), label_view.clean_text(board, job)
    except label_view.ViewError as exc:
        raise PairError(str(exc)) from exc


def read_pair(root, corpus, pair):
    """({name: Member}, latest-copy line). The sealed sets are checked for each id before its posting is read."""
    sealed = read_sealed(root)
    if (pair.board, pair.row_id) in sealed:
        raise PairError(SEALED)
    twin_raw = (Path(root) / pair.twin_file).read_bytes()
    if _sha(twin_raw) != pair.twin_sha256:
        raise PairError(f"refused: {pair.twin_file} does not hash to the SHA-256 eval_set.md records for it")
    try:
        twin_ids = [str(job.get("id")) for job in json.loads(twin_raw)["jobs"]]
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise PairError(f"refused: {pair.twin_file} is not a Greenhouse board response") from exc
    if len(twin_ids) != 1:
        raise PairError(f"refused: {pair.twin_file} must hold exactly one job")
    if (pair.board, twin_ids[0]) in sealed:
        raise PairError(SEALED)
    try:
        files = filter_run.read_checked_corpus(root, corpus)
    except filter_run.FilterRunError as exc:
        raise PairError(str(exc)) from exc
    sources = [entry for entry in files if entry[1] == pair.row_file]
    if len(sources) != 1 or sources[0][0] != pair.board:
        raise PairError(f"refused: {pair.row_file} is not one of the corpus files for {pair.board}")
    row_raw = sources[0][3]
    members = {
        ROW: Member(ROW, False, pair.row_file, _sha(row_raw), _job(row_raw, pair.row_id, pair.row_file),
                    _posting(row_raw, pair.row_id, pair.row_file)),
        TWIN: Member(TWIN, True, pair.twin_file, pair.twin_sha256, _job(twin_raw, twin_ids[0], pair.twin_file),
                     _posting(twin_raw, twin_ids[0], pair.twin_file)),
    }
    for member in members.values():  # one text for the rules, the judge and the labels (eval_final.same_text)
        if eval_final.rules_fields(member.posting) != shown(pair.board, member.job):
            raise PairError(f"refused: for {member.name}, the rules' cleaned text differs from label_view's; "
                            "nothing written")
    latest_rel, latest_job = None, None
    for board, rel, _utc, raw in sorted(files, key=lambda entry: entry[2]):  # FILTER.md §3: the latest copy wins
        if board == pair.board and pair.row_id in {str(j.get("id")) for j in json.loads(raw)["jobs"] if isinstance(j, dict)}:
            latest_rel, latest_job = rel, _job(raw, pair.row_id, rel)
    same = "yes" if shown(pair.board, latest_job) == shown(pair.board, members[ROW].job) else "no"
    latest = (f"latest corpus copy of {ROW} ({latest_rel}): title, location and text the same as the copy "
              f"used: {same}")
    return members, latest


# ---------------------------------------------------------------- R1: the diff

def diff(pair, members):
    """(lines to print, passed): title and location compared whole, the cleaned texts word by word."""
    row, twin = shown(pair.board, members[ROW].job), shown(pair.board, members[TWIN].job)
    lines, problems = [], []
    for label, a, b in (("title", row[0], twin[0]), ("location", row[1], twin[1])):
        if a == b:
            lines.append(f"{label}: same")
        else:
            lines += [f"{label}: differs", f"  - {ROW}: {a}", f"  + {TWIN}: {b}"]
            problems.append(f"the {label} differs")
    a_words, b_words = (row[2] or "").split(" "), (twin[2] or "").split(" ")
    changes = [op for op in difflib.SequenceMatcher(None, a_words, b_words, autojunk=False).get_opcodes()
               if op[0] != "equal"]
    lines.append(f"text: {len(changes)} change{'' if len(changes) == 1 else 's'}")
    for number, (_tag, i1, i2, j1, j2) in enumerate(changes, start=1):
        lines += [f"change {number} at word {i1 + 1}:",
                  f"  before: {' '.join(a_words[max(0, i1 - CONTEXT):i1])}",
                  f"  - {ROW}: {' '.join(a_words[i1:i2])}",
                  f"  + {TWIN}: {' '.join(b_words[j1:j2])}",
                  f"  after: {' '.join(a_words[i2:i2 + CONTEXT])}"]
    if len(changes) != 1:
        problems.append(f"the texts differ in {len(changes)} places, not exactly one")
    else:
        _tag, i1, i2, j1, j2 = changes[0]
        if not PREFER.search(" ".join(a_words[i1:i2])) or not REQUIRE.search(" ".join(b_words[j1:j2])):
            problems.append(f"the one change is not {ROW}'s \"prefer\" against the twin's \"requir\"")
    marks = [MARK.findall(" ".join(value or "" for value in fields)) for fields in (row, twin)]
    if len(marks[1]) > len(marks[0]):  # R5: the twin's text reads like a real posting
        problems.append(f"the twin's title, location or text holds \"construct\" (in any case) more often than "
                        f"{ROW}'s: the judge could read the constructed label")
    row_job, twin_job = members[ROW].job, members[TWIN].job
    others = sorted(k for k in set(row_job) | set(twin_job) if k not in FIELDS_READ and row_job.get(k) != twin_job.get(k))
    lines.append("other job fields that differ (read by no verdict): " + (", ".join(others) or "none"))
    return lines, problems


def check_text(pair, members, latest, lines, problems):
    head = [
        "Pair check (R1), written by tools/pair.py check.",
        f"{ROW}: JS3 development row 31, {pair.board} {pair.row_id}, read from {members[ROW].source} "
        f"(sha256 {members[ROW].source_sha256})",
        f"{TWIN}: constructed twin of row 31, read from {members[TWIN].source} (sha256 {members[TWIN].source_sha256})",
        "sealed sets: neither member's id is in vault/final_heldout_ids.tsv or vault/js3_heldout_ids_v2.tsv",
    ]
    result = ("result: the twin differs from row 31 only in the years sentence: preferred in row 31, required in "
              "the twin" if not problems else "result: refused: " + "; ".join(problems))
    return "\n".join(head + lines + [latest, result]) + "\n"


def cmd_check(root, corpus, pair, out):
    check_seal(root)
    committed(root, pair)
    read_hand(root)
    must_not_exist(root, CHECK_FILE)
    members, latest = read_pair(root, corpus, pair)
    lines, problems = diff(pair, members)
    text = check_text(pair, members, latest, lines, problems)
    out.write(text)
    if problems:
        raise PairError("refused: the pair is not matched apart from the years sentence; nothing written")
    write(root, CHECK_FILE, text)
    out.write(f"written: {CHECK_FILE}\n")


# ---------------------------------------------------------------- R3: the rules

def cmd_rules(root, corpus, pair, out):
    check_seal(root)
    committed(root, pair, CHECK_FILE)
    read_hand(root)
    must_not_exist(root, RULES_FILE)
    members, _ = read_pair(root, corpus, pair)
    people = eval_final.persona(root)
    lines = ["\t".join(RULES_HEADER)]
    for name in NAMES:
        record = filters.judge(members[name].posting, people, filters.V2_OPTIONS)
        failed = [c for c in eval_final.CONDITIONS if record.get(c) == filters.FAIL]
        missing = [c for c in eval_final.CONDITIONS if record.get(c) == filters.MISSING]
        lines.append("\t".join([name, "yes" if members[name].constructed else "no", record["verdict"],
                                eval_final.MAPPED[record["verdict"]], "; ".join(failed) or eval_final.NONE,
                                "; ".join(missing) or eval_final.NONE]))
    write(root, RULES_FILE, "\n".join(lines) + "\n")
    out.write(f"written: {RULES_FILE}\n")


def read_rules(root):
    """{name: {"verdict", "mapped", "failed"}} from eval/pair/rules.tsv."""
    try:
        lines = (Path(root) / RULES_FILE).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise PairError(f"refused: cannot read {RULES_FILE} ({type(exc).__name__})") from exc
    rows = {}
    for line in lines[1:]:
        cells = line.split("\t")
        if len(cells) == len(RULES_HEADER) and cells[0] in NAMES and cells[3] in eval_final.MAPPED.values():
            rows[cells[0]] = {"verdict": cells[2], "mapped": cells[3], "failed": cells[4]}
    if not lines or tuple(lines[0].split("\t")) != RULES_HEADER or set(rows) != set(NAMES) or len(lines) != 3:
        raise PairError(f"refused: {RULES_FILE} is not the rules' output for {ROW} and {TWIN}")
    return rows


# ---------------------------------------------------------------- R4: replies

def stem(name, attempt):
    return name + ("" if attempt == 1 else "_retry")


def abstained_name(name):
    return f"{name}_abstained.json"


def read_record(root, name, attempt):
    """The saved record of one attempt, checked against its reply, or None when the attempt was not saved."""
    folder = Path(root) / REPLIES_DIR
    base = stem(name, attempt)
    if not (folder / f"{base}.json").exists() and not (folder / f"{base}.txt").exists():
        return None
    try:
        record = json.loads((folder / f"{base}.json").read_text(encoding="utf-8"))
        data = (folder / f"{base}.txt").read_bytes()
    except (OSError, ValueError) as exc:
        raise PairError(f"refused: {REPLIES_DIR}/{base}: the reply or its record cannot be read "
                        f"({type(exc).__name__})") from exc
    if (not isinstance(record, dict) or record.get("name") != name or record.get("attempt") != attempt
            or record.get("checker") not in (VALID, INVALID) or record.get("reply_sha256") != _sha(data)
            or (record["checker"] == VALID and record.get("verdict") not in eval_final.MAPPED)):
        raise PairError(f"refused: {REPLIES_DIR}/{base}.json does not describe {base}.txt")
    return record


def judge_result(root, name):
    """("valid", verdict, attempt, record) / ("invalid", None, 2, record) after an abstention /
    ("pending", None, 1, record) / None."""
    first = read_record(root, name, 1)
    if first is None:
        return None
    if first["checker"] == VALID:
        return VALID, first["verdict"], 1, first
    second = read_record(root, name, 2)
    if second is None:
        return "pending", None, 1, first
    if second["checker"] == VALID:
        return VALID, second["verdict"], 2, second
    if not (Path(root) / REPLIES_DIR / abstained_name(name)).is_file():
        raise PairError(f"refused: {name} failed both attempts but has no recorded abstention")
    return INVALID, None, 2, second


def prepare(root, corpus, pair, name):
    """(the chat prompt, its version) for one member. Every refusal comes before any posting is read."""
    check_name(name)
    check_seal(root)
    committed(root, pair, CHECK_FILE, RULES_FILE)
    read_hand(root)
    result = judge_result(root, name)
    if result is not None and result[0] == VALID:
        raise PairError(f"refused: {name} already has a valid reply; no further chat")
    if result is not None and result[0] == INVALID:
        raise PairError(f"refused: {name} has failed its retry and is recorded as abstained; no third attempt (E7)")
    try:
        prompt_text, version = eval_final.read_prompt(root)
        members, _ = read_pair(root, corpus, pair)
        _, problems = diff(pair, members)  # R1 and R5 again, on the text about to be copied
        if problems:
            raise PairError("refused: " + "; ".join(problems) + "; nothing copied")
        text = eval_final.build_prompt(prompt_text, eval_final.block(shown(pair.board, members[name].job)))
    except eval_final.EvalError as exc:
        raise PairError(str(exc)) from exc
    return text, version


def save(root, corpus, pair, name, model, chat, retry, data, collected):
    """Save one reply byte for byte with its record; after a failed retry, record the abstention.
    Returns (written paths, checker, problem count, abstained)."""
    check_name(name)
    check_seal(root)
    if not model.strip():
        raise PairError("refused: --model must not be empty")
    if not chat.strip():
        raise PairError("refused: --chat must say how the chat was run, in your words")
    committed(root, pair, CHECK_FILE, RULES_FILE)
    read_hand(root)
    if not data.strip():
        raise PairError("refused: the reply is empty")
    if data.decode("utf-8", errors="replace").lstrip().startswith("PROMPT_VERSION:"):
        raise PairError("refused: this is the prompt (it starts with PROMPT_VERSION:), not the judge's reply")
    attempt = 2 if retry else 1
    first = read_record(root, name, 1)
    if retry:
        if first is None:
            raise PairError(f"refused: {name} has no first reply; --retry follows a failed one")
        if first["checker"] == VALID:
            raise PairError(f"refused: {name}'s first reply is valid; there is no retry")
        if read_record(root, name, 2) is not None:
            raise PairError(f"refused: {name} already has its retry; no third attempt (E7)")
    elif first is not None:
        raise PairError(f"refused: {name} already has a reply; nothing overwritten "
                        "(a failed reply's second chat is saved with --retry)")
    base = stem(name, attempt)
    targets = [f"{REPLIES_DIR}/{base}.txt", f"{REPLIES_DIR}/{base}.json"]
    must_not_exist(root, *targets, f"{REPLIES_DIR}/{abstained_name(name)}")
    try:
        prompt_text, version = eval_final.read_prompt(root)
    except eval_final.EvalError as exc:
        raise PairError(str(exc)) from exc
    members, _ = read_pair(root, corpus, pair)
    member = members[name]
    checker, verdict, reasons = eval_final.check_reply_text(data, eval_final.persona(root), member.posting)
    record = {
        "name": name,
        "constructed": member.constructed,
        "source": member.source,
        "source_sha256": member.source_sha256,
        "attempt": attempt,
        "file": f"{base}.txt",
        "model": model,
        "prompt_version": version,
        "prompt_sha256": _sha(prompt_text.encode("utf-8")),
        "chat": chat,
        "collected": collected,
        "reply_sha256": _sha(data),
        "checker": checker,
        "checker_rule": eval_final.CHECKER_RULE,
        "verdict": verdict,
        "problems": reasons,
    }
    write(root, targets[0], data)
    write(root, targets[1], json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    abstained = retry and checker == INVALID
    if abstained:
        rel = f"{REPLIES_DIR}/{abstained_name(name)}"
        write(root, rel, json.dumps({
            "name": name,
            "abstained": True,
            "attempts": [f"{stem(name, 1)}.txt", f"{base}.txt"],
            "why": "both attempts failed the judge-v2 checker; the full verdict falls back to the rules' (E7, E8)",
        }, indent=2) + "\n")
        targets.append(rel)
    return targets, checker, len(reasons), abstained


# ---------------------------------------------------------------- R6: the report

def reply_files(root):
    folder = Path(root) / REPLIES_DIR
    if not folder.is_dir():
        return []
    return sorted(f"{REPLIES_DIR}/{p.name}" for p in folder.iterdir() if not p.name.startswith("."))


def report_text(root, pair):
    """eval/pair/report.md from the committed eval/pair/ files: no time, fixed order (byte-identical on rebuild)."""
    hand, rules = read_hand(root), read_rules(root)
    rows, notes = [], []
    labels = {ROW: f"{ROW}: JS3 development row 31, {pair.board} {pair.row_id}",
              TWIN: f"{TWIN}: constructed twin of row 31, {pair.twin_file}"}
    for name in NAMES:
        result = judge_result(root, name)
        if result is None or result[0] == "pending":
            raise PairError(f"refused: {name} has no valid reply and no recorded abstention; no report yet")
        status, verdict, attempt, record = result
        if status == VALID:
            judge = eval_final.MAPPED[verdict] + (" (retry)" if attempt == 2 else "")
            full = eval_final.MAPPED[verdict]
        else:
            judge, full = "invalid (abstained)", rules[name]["mapped"]
        rules_cell = f"{rules[name]['mapped']} ({rules[name]['failed']})"
        rows.append(f"| {labels[name]} | {hand[name]} | {rules_cell} | {judge} | {full} |")
        notes.append(f"- {name}: attempt {attempt}, model {record.get('model')}, checker {record['checker']} "
                     f"({record.get('checker_rule')}), prompt {record.get('prompt_version')}")
    inputs = [HAND_FILE, CHECK_FILE, RULES_FILE, PROMPT_FILE, pair.twin_file] + reply_files(root)
    lines = [
        "# The prefers/requires pair: report",
        "",
        "Built by tools/pair.py from committed files; `python3.13 -B tools/pair.py rebuild` rebuilds it byte for byte. "
        "Verdicts map relevant to worth, not_relevant to not_worth, cannot_tell to unclear. The rules are FILTER v2 "
        "(C1-C4), the sealed set's rules arm; the judge is the frozen judge-v2 prompt, one fresh chat per posting, "
        "checked under judge-v2 with D6's rule; full is the judge where its reply is valid, else the rules.",
        "",
        "| posting | my verdict | rules (failed) | judge | full |",
        "|---|---|---|---|---|",
        *rows,
        "",
        LIMITS,
        "",
        "## Judge replies",
        "",
        *notes,
        "",
        "## Inputs (SHA-256)",
        "",
        *[f"- `{rel}` {_sha((Path(root) / rel).read_bytes())}" for rel in inputs],
        "",
    ]
    return "\n".join(lines)


def cmd_report(root, pair, out):
    check_seal(root)
    committed(root, pair, CHECK_FILE, RULES_FILE, *reply_files(root))
    must_not_exist(root, REPORT_FILE)
    write(root, REPORT_FILE, report_text(root, pair))
    out.write(f"written: {REPORT_FILE}\n")


def cmd_rebuild(root, pair, out):
    check_seal(root)
    try:
        committed_report = (Path(root) / REPORT_FILE).read_bytes()
    except OSError as exc:
        raise PairError(f"refused: cannot read {REPORT_FILE} ({type(exc).__name__}); nothing to compare") from exc
    if report_text(root, pair).encode("utf-8") != committed_report:
        out.write(f"differs: {REPORT_FILE}\n")
        return 1
    out.write(f"identical: {REPORT_FILE}\n")
    return 0


# ---------------------------------------------------------------- command line

def write(root, rel, data):
    try:
        eval_final.write_new(root, rel, data)  # create-only ("xb")
    except eval_final.EvalError as exc:
        raise PairError(str(exc)) from exc


def collected_now():
    local = datetime.now().astimezone()
    return f"{local.isoformat(timespec='seconds')} (UTC {local.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')})"


def main(argv=None, root=_ROOT, corpus=seal_draw.CORPUS, pair=PAIR, copy=None, paste=None, out=None, err=None):
    out = out or sys.stdout
    err = err or sys.stderr
    parser = argparse.ArgumentParser(prog="pair.py", description="The prefers/requires pair (R1-R6).")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="R1: the pair and the diff of their texts")
    commands.add_parser("rules", help="R3: FILTER v2 on both")
    prep = commands.add_parser("prep", help="R4, R5: one judge chat's prompt, to the clipboard")
    prep.add_argument("name")
    save_cmd = commands.add_parser("save", help="R4: save one reply byte for byte with its record")
    save_cmd.add_argument("name")
    save_cmd.add_argument("--model", required=True)
    save_cmd.add_argument("--chat", required=True, help="how the chat was run, in your words")
    save_cmd.add_argument("--retry", action="store_true")
    save_cmd.add_argument("--from-file", metavar="PATH", help="read the reply from a file instead of the clipboard")
    commands.add_parser("report", help="R6: the report")
    commands.add_parser("rebuild", help="rebuild the report and compare it byte for byte; writes nothing")
    args = parser.parse_args(argv)
    root = Path(root)
    try:
        if args.command == "check":
            cmd_check(root, corpus, pair, out)
        elif args.command == "rules":
            cmd_rules(root, corpus, pair, out)
        elif args.command == "prep":
            text, version = prepare(root, corpus, pair, args.name)
            try:
                (copy or (lambda t: chat_common.run_clipboard("pbcopy", t.encode("utf-8"))))(text)
            except chat_common.ChatToolError as exc:
                raise PairError(f"refused: {exc}") from exc
            out.write(f"name: {args.name}\nset: pair\nprompt_version: {version}\ncharacters copied: {len(text)}\n")
        elif args.command == "save":
            check_name(args.name)
            if args.from_file:
                try:
                    data = Path(args.from_file).read_bytes()
                except OSError as exc:
                    raise PairError(f"refused: cannot read --from-file ({type(exc).__name__})") from exc
            else:
                try:
                    data = (paste or (lambda: chat_common.run_clipboard("pbpaste")))()
                except chat_common.ChatToolError as exc:
                    raise PairError(f"refused: {exc}") from exc
            written, checker, problems, abstained = save(root, corpus, pair, args.name, args.model, args.chat,
                                                         args.retry, data, collected_now())
            out.write("".join(f"saved: {rel}\n" for rel in written) + f"bytes: {len(data)}\n")
            out.write(f"checker: {checker}" + (f" ({problems} problems)" if checker != VALID else "") + "\n")
            if abstained:
                out.write("abstained: both attempts failed the checker; the full verdict falls back to the rules' (E7)\n")
            elif checker != VALID:
                out.write(f"next: one retry, in a new fresh chat: pair.py prep {args.name}, then pair.py save "
                          f"{args.name} --retry\n")
        elif args.command == "report":
            cmd_report(root, pair, out)
        else:
            return cmd_rebuild(root, pair, out)
    except PairError as exc:
        err.write(f"{exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
