"""The sealed-set evaluation (FINAL_CONTRACT.md §5, §6; tests/expected/eval_final_cases.md E1-E11 and
its 2026-12-14 amendment). Run from the project folder:

    python3.13 -B tools/eval_final.py rules                     E2: the rules arm
    python3.13 -B tools/eval_final.py draw                      E3: the judge set
    python3.13 -B tools/prep_chat.py N --set final              E4: one judge chat (this module's prepare)
    python3.13 -B tools/save_reply.py N --set final --model M --chat TEXT [--retry]     E5, E7
    python3.13 -B tools/eval_final.py recheck                   D6: the one-time re-check of the first replies
    python3.13 -B tools/eval_final.py reveal LABELS             E9: the reveal, then the report (E10)
    python3.13 -B tools/eval_final.py rebuild [--from-corpus]   E11: recompute the report

E1, every command first: vault/final_heldout_ids.tsv must match vault/final_heldout_ids.sha256
(label_view's check), and vault/final_labels.sha256 must be one line "<sha256>  final_labels.tsv",
the name shasum -c checks inside vault/.

What each writes, all create-only (mode "x"; nothing is ever overwritten or appended to):
    rules    eval/final/rules.tsv         position, verdict, mapped, failed, missing; no reason text
    draw     eval/final/judge_set.tsv     position, group (kept, cannot_tell, risky, random)
    save     eval/judge_replies/position_NN.txt and .json; position_NN_retry.txt and .json;
             position_NN_abstained.json after a failed retry
    recheck  eval/judge_replies/position_NN_recheck.json, one per judged position (D6)
    reveal   vault/final_labels.tsv (the labels, byte for byte), then eval/final/report.md
    rebuild  nothing

The rules arm (E2) is FILTER v2 as agent/filter.py's V2_OPTIONS runs it: C1 title, C2 location, C3
skills at threshold 0, C4 level. FILTER v2 has no liveness check. Verdicts map relevant to worth,
not_relevant to not_worth, cannot_tell to unclear. It never reads the labels.

One text for all three (rules, judge, labels): the judge's posting block is built from
label_view.find_job and label_view's F1 cleanup, the text Prasad labeled. The rules judge the
same corpus copy through agent/adapters.py and agent/filter.py. Every command that reads a posting
checks that the two cleaned versions agree (the rules' text is not trimmed at its ends; nothing else
differs) and refuses, naming only the position, if they do not.

The judge set (E3): every posting the rules kept, every posting the rules could not decide (a
missing field: not a rejection), up to 5 risky cases (rejected on exactly one failed condition; a
missing field is not a failure), then up to 15 of the remaining rejected postings. Risky and random
picks are the lowest by sha256("35c8b2b0:<board key>:<id>"): the seed is the first 8 characters of
FINAL-CP12. The draw refuses once any reply exists.

Committed (E4, E9) means tracked by git and unchanged from HEAD, checked with git ls-files and git
diff. No git, or no repository, refuses.

The report (E10) is a function of the committed files only and holds no time, so rebuild (E11)
gives the same bytes. Plain rebuild reads only files inside this folder and trusts the checker
results saved with each reply; --from-corpus also recomputes the rules from the corpus and re-checks
every reply against its posting.

The re-check (DECISIONS.md D6; the E6 amendment of 2026-12-15). The checker now accepts, under
judge-v2, a résumé citation of entries joined by " | " (agent/replies.py). The 17 first replies were
saved and checked before that fix, so recheck runs once, after the build is committed: it re-checks
every judged position's first reply, byte for byte, with the current checker, and writes a new
record beside the original, which it never touches. Refusals, in order: E1; the reveal has already
happened; no rules output or judge set; the checker code (agent/replies.py, agent/rule.py), the
evaluation code (this file, label_view, filter_run, seal_draw, agent/filter.py, agent/adapters.py),
rules.tsv, judge_set.tsv, the prompt or any reply file not committed and unchanged; a re-check record
already exists; a retry or abstention exists; a judged position has no first reply; a first record
that does not match its reply or the committed prompt; a first record saved after the fix (it carries
checker_rule). It prints counts only, never a verdict, and when any reply is still invalid it prints
D6's switch condition: no retry and no reveal until Prasad decides.

A re-check record stands in for its original record as attempt 1 everywhere: judge_result, prep_chat
and save_reply --retry (a first reply saved before the fix, with no re-check, gets no retry chat
until it is re-checked), the reveal (its committed-file check includes the records), the report
(verdicts from a re-check are marked "(re-check)"; the records are listed as inputs), plain rebuild,
and rebuild --from-corpus, which compares the current checker with the re-check record where one
exists.

No message names a posting id, a title or posting text: positions only. The report, written at the
reveal, shows ids (E10), never titles.

Standard library only.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from agent import filter as filters  # noqa: E402
from agent import replies  # noqa: E402
from tools import filter_run, label_view, seal_draw  # noqa: E402

FINAL_DIR = "eval/final"
RULES_FILE = f"{FINAL_DIR}/rules.tsv"
JUDGE_SET_FILE = f"{FINAL_DIR}/judge_set.tsv"
REPORT_FILE = f"{FINAL_DIR}/report.md"
REPLIES_DIR = "eval/judge_replies"
PROMPT_FILE = "eval/judge_prompt_v2.txt"
PROMPT_VERSION = replies.JUDGE_V2
LABELS_HASH_FILE = f"{seal_draw.VAULT}/final_labels.sha256"
LABELS_NAME = "final_labels.tsv"
REVEALED_FILE = f"{seal_draw.VAULT}/{LABELS_NAME}"
FINAL_IDS_FILE = f"{seal_draw.VAULT}/{seal_draw.FINAL_FILE}"

SEED = "35c8b2b0"  # FINAL-CP12's first 8 characters (E3)
RISKY_MAX, RANDOM_MAX = 5, 15
SIZE = label_view.FINAL_SIZE
MAPPED = {filters.RELEVANT: "worth", filters.NOT_RELEVANT: "not_worth", filters.CANNOT_TELL: "unclear"}
CONDITIONS = ("C1", "C2", "C3", "C4")
RULES_HEADER = ("position", "verdict", "mapped", "failed", "missing")
JUDGE_SET_HEADER = ("position", "group")
GROUPS = ("kept", "cannot_tell", "risky", "random")
NONE = "-"
VALID, INVALID = "valid", "invalid"
NOT_JUDGED = "not judged"

# D6: the checker rule every new record names; a first record without it was saved before the fix.
CHECKER_RULE = "judge-v2, D6 (2026-12-15)"
CHECKER_CODE = ("agent/replies.py", "agent/rule.py")
EVAL_CODE = ("tools/eval_final.py", "tools/label_view.py", "tools/filter_run.py", "tools/seal_draw.py",
             "agent/filter.py", "agent/adapters.py")
SWITCH_LINE = ("stop: D6's switch condition is met: a reply is still invalid after the re-check, so the checker "
               "fix is not the whole cause; no retry and no reveal until Prasad decides (DECISIONS.md D6)")
PROBLEM_KINDS = ("format", "RESUME_FIELD", "POSTING_FIELD")

_HASH_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")
_POSITION = re.compile(r"[0-9]{1,2}")


class EvalError(Exception):
    """A refusal. Nothing is written. The message never names a posting: positions only."""


# ---------------------------------------------------------------- E1: the seal checks

def check_seals(root):
    """E1: the sealed ids match their hash, and the labels' hash file exists. Returns the labels' SHA-256."""
    try:
        label_view.check_final_seal(root)
    except label_view.ViewError as exc:
        raise EvalError(str(exc)) from exc
    path = Path(root) / LABELS_HASH_FILE
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError as exc:
        raise EvalError(f"refused: {LABELS_HASH_FILE} does not exist; the labels' hash comes first "
                        f"(FINAL_CONTRACT.md §6)") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise EvalError(f"refused: cannot read {LABELS_HASH_FILE} ({type(exc).__name__})") from exc
    match = _HASH_LINE.fullmatch(lines[0]) if len(lines) == 1 else None
    if match is None or match.group(2) != LABELS_NAME:
        raise EvalError(f"refused: {LABELS_HASH_FILE} is not one line \"<sha256>  {LABELS_NAME}\"")
    return match.group(1)


def final_set(root):
    """The final's set as [(board, id)] in position order (label_view's order and guards)."""
    try:
        final, _js3, _exposed = label_view.load_final_sets(root)
    except label_view.ViewError as exc:
        raise EvalError(str(exc)) from exc
    return final


# ---------------------------------------------------------------- committed (git)

def run_git(root, *args):
    """(return code, stdout). No git refuses."""
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    except OSError as exc:
        raise EvalError(f"refused: git cannot run ({type(exc).__name__}); committed files cannot be checked") from exc
    return result.returncode, result.stdout


def require_committed(root, rels, why):
    """Each path is tracked by git and unchanged from HEAD (staged or not); else refuse, naming the file."""
    for rel in rels:
        code, _ = run_git(root, "ls-files", "--error-unmatch", "--", rel)
        if code == 0:
            code, _ = run_git(root, "diff", "--quiet", "HEAD", "--", rel)
        if code != 0:
            raise EvalError(f"refused: {rel} is not committed, or differs from its commit (git); {why}")


# ---------------------------------------------------------------- reading the corpus

def corpus_postings(root, corpus):
    """{(board, id): posting} from the corpus, every file checked against vault/corpus_manifest.tsv first."""
    try:
        return filter_run.latest_postings(filter_run.read_checked_corpus(root, corpus))
    except filter_run.FilterRunError as exc:
        raise EvalError(str(exc)) from exc


def persona(root):
    try:
        return filter_run.load_checked_persona(root)
    except filter_run.FilterRunError as exc:
        raise EvalError(str(exc)) from exc


def shown_fields(root, corpus, board, posting_id):
    """(title, location, text) as label_view shows them (F1), None where missing."""
    try:
        job = label_view.find_job(root, corpus, board, posting_id, set_name="the final's set")
        return (label_view.clean_title(board, job), label_view.clean_location(board, job),
                label_view.clean_text(board, job))
    except label_view.ViewError as exc:
        raise EvalError(str(exc)) from exc


def rules_fields(posting):
    """(title, location, text) as the rules read them, trimmed at the ends, None where F7 calls it missing."""
    fields = filters.cleaned_fields(posting)
    return tuple(None if fields[name] is None else fields[name].strip() for name in ("title", "location", "text"))


def same_text(root, corpus, latest, position, key):
    """The posting the rules judge, after checking label_view shows the same three fields."""
    posting = latest.get(key)
    if posting is None:
        raise EvalError(f"refused: position {position} of the final's set is not in the corpus")
    if rules_fields(posting) != shown_fields(root, corpus, *key):
        raise EvalError(f"refused: at position {position}, the rules' cleaned text differs from label_view's; "
                        f"nothing written")
    return posting


def block(fields):
    """The judge's posting block: label_view's fields, (missing) where label_view shows it (amendment, E4)."""
    title, location, text = (value if value is not None else label_view.MISSING for value in fields)
    return f"TITLE: {title}\nLOCATION: {location}\nCONTENT: {text}"


# ---------------------------------------------------------------- E2: the rules arm

def rules_rows(root, corpus):
    """[(position, record)] for the 20 sealed postings, judged with FILTER v2."""
    final = final_set(root)
    people = persona(root)
    latest = corpus_postings(root, corpus)
    rows = []
    for position, key in enumerate(final, start=1):
        posting = same_text(root, corpus, latest, position, key)
        rows.append((position, filters.judge(posting, people, filters.V2_OPTIONS)))
    return rows


def rules_text(rows):
    lines = ["\t".join(RULES_HEADER)]
    for position, record in rows:
        failed = [c for c in CONDITIONS if record.get(c) == filters.FAIL]
        missing = [c for c in CONDITIONS if record.get(c) == filters.MISSING]
        lines.append("\t".join([str(position), record["verdict"], MAPPED[record["verdict"]],
                                "; ".join(failed) or NONE, "; ".join(missing) or NONE]))
    return "\n".join(lines) + "\n"


def read_rules(root):
    """{position: {"verdict", "mapped", "failed": [..], "missing": [..]}} from eval/final/rules.tsv."""
    path = Path(root) / RULES_FILE
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except FileNotFoundError as exc:
        raise EvalError(f"refused: {RULES_FILE} does not exist; run tools/eval_final.py rules first") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise EvalError(f"refused: cannot read {RULES_FILE} ({type(exc).__name__})") from exc
    if lines[0] != "\t".join(RULES_HEADER) or lines[-1] != "":
        raise EvalError(f"refused: {RULES_FILE} is not the rules arm's output")
    rows = {}
    for number, line in enumerate(lines[1:-1], start=2):
        cells = line.split("\t")
        ok = len(cells) == len(RULES_HEADER) and cells[1] in MAPPED and cells[2] == MAPPED.get(cells[1])
        if ok:
            failed, missing = (([] if cell == NONE else cell.split("; ")) for cell in cells[3:5])
            ok = (cells[0] == str(len(rows) + 1) and set(failed + missing) <= set(CONDITIONS)
                  and (bool(failed) == (cells[1] == filters.NOT_RELEVANT))
                  and (cells[1] != filters.CANNOT_TELL or bool(missing))
                  and (cells[1] != filters.RELEVANT or not missing))
        if not ok:
            raise EvalError(f"refused: {RULES_FILE} line {number} is not a rules row")
        rows[int(cells[0])] = {"verdict": cells[1], "mapped": cells[2], "failed": failed, "missing": missing}
    if len(rows) != SIZE:
        raise EvalError(f"refused: {RULES_FILE} holds {len(rows)} rows, not {SIZE}")
    return rows


# ---------------------------------------------------------------- E3: the judge set

def seeded_rank(board, posting_id):
    return hashlib.sha256(f"{SEED}:{board}:{posting_id}".encode("utf-8")).hexdigest()


def draw(rules, final):
    """{position: group}. Kept and cannot_tell all; then risky, then random, each by the seeded rank."""
    def by_rank(positions):
        return sorted(positions, key=lambda p: (seeded_rank(*final[p - 1]), p))

    groups = {p: "kept" for p, row in rules.items() if row["mapped"] == "worth"}
    groups.update({p: "cannot_tell" for p, row in rules.items() if row["mapped"] == "unclear"})
    rejected = [p for p, row in rules.items() if row["mapped"] == "not_worth"]
    risky = by_rank([p for p in rejected if len(rules[p]["failed"]) == 1])[:RISKY_MAX]
    groups.update({p: "risky" for p in risky})
    groups.update({p: "random" for p in by_rank([p for p in rejected if p not in groups])[:RANDOM_MAX]})
    return dict(sorted(groups.items()))


def judge_set_text(groups):
    return "\n".join(["\t".join(JUDGE_SET_HEADER)] + [f"{p}\t{g}" for p, g in groups.items()]) + "\n"


def read_judge_set(root):
    """{position: group} from eval/final/judge_set.tsv."""
    path = Path(root) / JUDGE_SET_FILE
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except FileNotFoundError as exc:
        raise EvalError(f"refused: {JUDGE_SET_FILE} does not exist; no judge set has been drawn "
                        f"(tools/eval_final.py draw)") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise EvalError(f"refused: cannot read {JUDGE_SET_FILE} ({type(exc).__name__})") from exc
    if lines[0] != "\t".join(JUDGE_SET_HEADER) or lines[-1] != "":
        raise EvalError(f"refused: {JUDGE_SET_FILE} is not the draw's output")
    groups = {}
    for number, line in enumerate(lines[1:-1], start=2):
        cells = line.split("\t")
        if (len(cells) != 2 or not _POSITION.fullmatch(cells[0]) or not 1 <= int(cells[0]) <= SIZE
                or int(cells[0]) in groups or cells[1] not in GROUPS):
            raise EvalError(f"refused: {JUDGE_SET_FILE} line {number} is not a judge-set row")
        groups[int(cells[0])] = cells[1]
    return groups


# ---------------------------------------------------------------- E5, E7: the replies

def reply_name(position, attempt):
    return f"position_{position:02d}" + ("" if attempt == 1 else "_retry")


def abstained_name(position):
    return f"position_{position:02d}_abstained.json"


def read_sidecar(root, position, attempt):
    """The saved record of one attempt, or None when the attempt was not saved."""
    folder = Path(root) / REPLIES_DIR
    stem = reply_name(position, attempt)
    if not (folder / f"{stem}.json").exists() and not (folder / f"{stem}.txt").exists():
        return None
    try:
        record = json.loads((folder / f"{stem}.json").read_text(encoding="utf-8"))
        data = (folder / f"{stem}.txt").read_bytes()
    except (OSError, ValueError) as exc:
        raise EvalError(f"refused: {REPLIES_DIR}/{stem}: the reply or its record cannot be read "
                        f"({type(exc).__name__})") from exc
    if (not isinstance(record, dict) or record.get("position") != position or record.get("attempt") != attempt
            or record.get("checker") not in (VALID, INVALID)
            or record.get("reply_sha256") != hashlib.sha256(data).hexdigest()):
        raise EvalError(f"refused: {REPLIES_DIR}/{stem}.json does not describe {stem}.txt")
    if record["checker"] == VALID and record.get("verdict") not in MAPPED:
        raise EvalError(f"refused: {REPLIES_DIR}/{stem}.json records a valid reply with no verdict")
    return record


def recheck_name(position):
    return f"position_{position:02d}_recheck.json"


def read_recheck(root, position):
    """The re-check record of a position's first reply, or None. It must name that reply and its original record
    by their current SHA-256."""
    folder = Path(root) / REPLIES_DIR
    path = folder / recheck_name(position)
    if not path.exists():
        return None
    stem = reply_name(position, 1)
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        reply_sha = hashlib.sha256((folder / f"{stem}.txt").read_bytes()).hexdigest()
        original_sha = hashlib.sha256((folder / f"{stem}.json").read_bytes()).hexdigest()
    except (OSError, ValueError) as exc:
        raise EvalError(f"refused: {REPLIES_DIR}/{recheck_name(position)}: the record, or the reply it re-checks, "
                        f"cannot be read ({type(exc).__name__})") from exc
    if (not isinstance(record, dict) or record.get("position") != position or record.get("attempt") != 1
            or record.get("rechecks") != f"{stem}.txt" or record.get("reply_sha256") != reply_sha
            or record.get("original_record_sha256") != original_sha or record.get("checker_rule") != CHECKER_RULE
            or record.get("checker") not in (VALID, INVALID)
            or (record["checker"] == VALID and record.get("verdict") not in MAPPED)):
        raise EvalError(f"refused: {REPLIES_DIR}/{recheck_name(position)} does not describe {stem}.txt and "
                        f"{stem}.json as they are")
    return record


def first_record(root, position):
    """(attempt 1's record, rechecked): the re-check record where one exists, else the original; (None, False)."""
    first = read_sidecar(root, position, 1)
    if first is None:
        return None, False
    recheck = read_recheck(root, position)
    return (recheck, True) if recheck is not None else (first, False)


def needs_recheck(root, position):
    """A first reply saved before D6's fix (its record has no checker_rule) that has not been re-checked."""
    first = read_sidecar(root, position, 1)
    return first is not None and "checker_rule" not in first and read_recheck(root, position) is None


def judge_result(root, position):
    """("valid", verdict, attempt) / ("invalid", None, 2) after an abstention / ("pending", None, n) / None.
    Attempt 1 is the re-check record where one exists (D6)."""
    first, _ = first_record(root, position)
    if first is None:
        return None
    if first["checker"] == VALID:
        return VALID, first["verdict"], 1
    second = read_sidecar(root, position, 2)
    if second is None:
        return "pending", None, 1
    if second["checker"] == VALID:
        return VALID, second["verdict"], 2
    if not (Path(root) / REPLIES_DIR / abstained_name(position)).is_file():
        raise EvalError(f"refused: position {position} failed both attempts but has no recorded abstention")
    return INVALID, None, 2


def reply_files(root):
    """Every file in eval/judge_replies/, as paths relative to the project folder. Hidden files such as
    Finder's .DS_Store are not replies and are left out."""
    folder = Path(root) / REPLIES_DIR
    if not folder.is_dir():
        return []
    return sorted(f"{REPLIES_DIR}/{p.name}" for p in folder.iterdir() if not p.name.startswith("."))


def check_reply_text(data, people, posting):
    """(checker, verdict or None, reasons): the judge-v2 validator on the saved bytes, never repaired."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return INVALID, None, ["the reply is not UTF-8"]
    result = replies.validate_reply(text, people, posting, version=PROMPT_VERSION)
    return (VALID, result.parsed["verdict"], []) if result.ok else (INVALID, None, result.reasons)


# ---------------------------------------------------------------- E10: the report

def read_revealed_labels(root, final):
    """{position: verdict} from vault/final_labels.tsv, after label_view's final check."""
    try:
        text = (Path(root) / REVEALED_FILE).read_text(encoding="utf-8-sig")
        _, js3, exposed = label_view.load_final_sets(root)
    except (OSError, UnicodeDecodeError) as exc:
        raise EvalError(f"refused: cannot read {REVEALED_FILE} ({type(exc).__name__})") from exc
    except label_view.ViewError as exc:
        raise EvalError(str(exc)) from exc
    problems = label_view.check_final_labels(text, final, js3, exposed)
    if problems:
        raise EvalError(f"refused: {REVEALED_FILE} fails label_view's final check ({len(problems)} problems)")
    labels = {}
    for line in text.split("\n")[1:]:
        cells = line.rstrip("\r").split("\t")
        if len(cells) == len(label_view.LABEL_HEADER):
            labels[int(cells[0])] = cells[3]
    return labels


def _sha(root, rel):
    return hashlib.sha256((Path(root) / rel).read_bytes()).hexdigest()


def arm_lines(name, verdicts, labels):
    """E10 for one arm: fits missed of fits, fits marked unclear, non-fits kept of non-fits; denominators shown."""
    fits = [p for p, label in labels.items() if label == "worth"]
    non_fits = [p for p, label in labels.items() if label == "not_worth"]
    unclear = len(labels) - len(fits) - len(non_fits)
    missed = sum(verdicts[p] != "worth" for p in fits)
    lines = [f"### {name}", ""]
    if fits:
        lines.append(f"- fits missed: {missed} of {len(fits)} fits")
    else:
        lines.append("- fits missed: the pool shows none (0 fits)")
    lines.append(f"- fits marked unclear: {sum(verdicts[p] == 'unclear' for p in fits)}")
    lines.append(f"- non-fits kept: {sum(verdicts[p] == 'worth' for p in non_fits)} of {len(non_fits)} non-fits")
    lines.append(f"- postings: {len(labels)} of {SIZE}; labels unclear: {unclear} (in the {SIZE}, never a fit "
                 f"or a miss)")
    return lines + [""]


def report_text(root):
    """eval/final/report.md, from committed files only. No time, fixed order, so a rebuild is byte-identical."""
    final = final_set(root)
    rules = read_rules(root)
    groups = read_judge_set(root)
    labels = read_revealed_labels(root, final)
    judged = {p: judge_result(root, p) for p in groups}
    rechecked = {p for p in groups if first_record(root, p)[1]}
    rows, rules_v, full_v = [], {}, {}
    for p in range(1, SIZE + 1):
        rules_v[p] = rules[p]["mapped"]
        result = judged.get(p)
        if p not in groups:
            judge_cell, full_v[p] = NOT_JUDGED, rules_v[p]
        elif result is None or result[0] == "pending":
            raise EvalError(f"refused: position {p} is in the judge set but has no reply or recorded abstention")
        elif result[0] == VALID:
            judge_cell = MAPPED[result[1]] + (" (retry)" if result[2] == 2 else
                                              " (re-check)" if p in rechecked else "")
            full_v[p] = MAPPED[result[1]]
        else:
            judge_cell, full_v[p] = INVALID, rules_v[p]
        failed = "; ".join(rules[p]["failed"]) or NONE
        rows.append(f"| {p} | {final[p - 1][1]} | {labels[p]} | {rules_v[p]} | {failed} | {judge_cell} "
                    f"| {full_v[p]} |")
    count = {k: sum(1 for r in judged.values() if r and r[0] == k) for k in (VALID, INVALID)}
    retries = sum(1 for r in judged.values() if r and r[2] == 2)
    inputs = [FINAL_IDS_FILE, LABELS_HASH_FILE, REVEALED_FILE, RULES_FILE, JUDGE_SET_FILE, PROMPT_FILE]
    inputs += reply_files(root)
    lines = [
        "# The final's sealed-set evaluation: report",
        "",
        f"Built by tools/eval_final.py from committed files only; `python3.13 -B tools/eval_final.py rebuild` "
        f"rebuilds it byte for byte. Ids only, no titles. Verdicts map relevant to worth, not_relevant to "
        f"not_worth, cannot_tell to unclear; only worth is kept.",
        "",
        "## Numbers",
        "",
        *arm_lines("Rules arm (FILTER v2, C1-C4, no liveness check)", rules_v, labels),
        *arm_lines("Full system (the judge where it gave a valid reply, else the rules)", full_v, labels),
        "### The judge",
        "",
        f"- judge set: {len(groups)} of {SIZE} (" + ", ".join(
            f"{g} {sum(1 for x in groups.values() if x == g)}" for g in GROUPS) + f"); seed {SEED}",
        f"- valid replies: {count[VALID]}; invalid after a retry (abstained): {count[INVALID]}; "
        f"retries: {retries}",
        f"- valid on re-check: {sum(1 for p, r in judged.items() if r and r[0] == VALID and r[2] == 1 and p in rechecked)}"
        f" of {len(rechecked)} re-checked (D6)",
        "",
        "## Postings",
        "",
        "| position | id | label | rules | failed | judge | full |",
        "|---|---|---|---|---|---|---|",
        *rows,
        "",
        "## Inputs (SHA-256)",
        "",
        *[f"- `{rel}` {_sha(root, rel)}" for rel in inputs],
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- commands

def write_new(root, rel, data):
    """Create-only: refuse if the file exists, never overwrite."""
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(path, "xb") as handle:
            handle.write(data.encode("utf-8") if isinstance(data, str) else data)
    except FileExistsError as exc:
        raise EvalError(f"refused: {rel} already exists; nothing overwritten") from exc


def cmd_rules(root, corpus, out):
    check_seals(root)
    if (Path(root) / RULES_FILE).exists():
        raise EvalError(f"refused: {RULES_FILE} already exists; nothing overwritten")
    rows = rules_rows(root, corpus)
    write_new(root, RULES_FILE, rules_text(rows))
    mapped = [MAPPED[record["verdict"]] for _, record in rows]
    out.write(f"rules arm (FILTER v2: C1-C4, no liveness check): {len(rows)} postings; "
              + ", ".join(f"{v} {mapped.count(v)}" for v in ("worth", "not_worth", "unclear"))
              + f"\nwritten: {RULES_FILE}\n")


def cmd_draw(root, out):
    check_seals(root)
    rules = read_rules(root)
    if (Path(root) / JUDGE_SET_FILE).exists():
        raise EvalError(f"refused: {JUDGE_SET_FILE} already exists; nothing overwritten")
    if reply_files(root):
        raise EvalError(f"refused: {REPLIES_DIR}/ already holds a reply; the judge set is drawn before any chat")
    groups = draw(rules, final_set(root))
    write_new(root, JUDGE_SET_FILE, judge_set_text(groups))
    out.write(f"judge set (seed {SEED}): {len(groups)} of {SIZE}; "
              + ", ".join(f"{g} {list(groups.values()).count(g)}" for g in GROUPS) + f"\nwritten: {JUDGE_SET_FILE}\n")


def reveal_ready(root):
    """E9's second refusal: the rules' output, the judge set, and a reply or abstention for every judged posting,
    all committed."""
    groups = read_judge_set(root)
    read_rules(root)
    for p in groups:
        result = judge_result(root, p)
        if result is None:
            raise EvalError(f"refused: position {p} is in the judge set but has no reply yet; nothing revealed")
        if result[0] == "pending":
            raise EvalError(f"refused: position {p}'s reply failed the checker and has no retry yet; "
                            f"nothing revealed")
    for rel in reply_files(root):
        match = re.fullmatch(rf"{REPLIES_DIR}/position_(\d\d)(_retry\.txt|_retry\.json|\.txt|\.json|_abstained\.json|_recheck\.json)",
                             rel)
        if match is None or int(match.group(1)) not in groups:
            raise EvalError(f"refused: {rel} is not a reply for a position in the judge set; nothing revealed")
    require_committed(root, [LABELS_HASH_FILE, RULES_FILE, JUDGE_SET_FILE, PROMPT_FILE] + reply_files(root),
                      "everything the labels are compared against is committed before the reveal (E9)")


def cmd_reveal(root, labels_path, out):
    expected = check_seals(root)
    try:
        data = Path(labels_path).read_bytes()
    except OSError as exc:  # the path is not repeated
        raise EvalError(f"refused: cannot read the labels file ({type(exc).__name__}); nothing revealed") from exc
    if hashlib.sha256(data).hexdigest() != expected:
        raise EvalError(f"refused: the labels file does not match {LABELS_HASH_FILE}; nothing revealed")
    reveal_ready(root)
    for rel in (REVEALED_FILE, REPORT_FILE):
        if (Path(root) / rel).exists():
            raise EvalError(f"refused: {rel} already exists; nothing overwritten")
    final = final_set(root)
    try:
        _, js3, exposed = label_view.load_final_sets(root)
        problems = label_view.check_final_labels(data.decode("utf-8-sig"), final, js3, exposed)
    except UnicodeDecodeError as exc:
        raise EvalError("refused: the labels file is not UTF-8; nothing revealed") from exc
    except label_view.ViewError as exc:
        raise EvalError(str(exc)) from exc
    if problems:
        raise EvalError(f"refused: the labels file fails label_view's final check ({len(problems)} problems); "
                        f"nothing revealed")
    write_new(root, REVEALED_FILE, data)
    if _sha(root, REVEALED_FILE) != expected:
        raise EvalError(f"refused: {REVEALED_FILE} does not match {LABELS_HASH_FILE} after copying")
    write_new(root, REPORT_FILE, report_text(root))
    out.write(f"revealed: {REVEALED_FILE} (matches {LABELS_HASH_FILE})\nwritten: {REPORT_FILE}\n")


def cmd_rebuild(root, corpus, from_corpus, out):
    if from_corpus:
        out.write("rebuild mode: from corpus (recomputes the rules from the corpus and re-checks every reply "
                  "against its posting, then the report)\n")
    else:
        out.write("rebuild mode: plain (committed files in this folder only; trusts the checker results saved "
                  "with each reply)\n")
    expected = check_seals(root)
    if not (Path(root) / REVEALED_FILE).is_file() or _sha(root, REVEALED_FILE) != expected:
        raise EvalError(f"refused: {REVEALED_FILE} is missing or does not match {LABELS_HASH_FILE}")
    final = final_set(root)
    differs = []
    if from_corpus:
        if rules_text(rules_rows(root, corpus)).encode("utf-8") != (Path(root) / RULES_FILE).read_bytes():
            differs.append(RULES_FILE)
        latest, people = corpus_postings(root, corpus), persona(root)
        for p in read_judge_set(root):
            for attempt in (1, 2):
                record = read_sidecar(root, p, attempt)
                if record is None:
                    continue
                stem = reply_name(p, attempt)
                compared = f"{REPLIES_DIR}/{stem}.json"
                if attempt == 1:
                    recheck = read_recheck(root, p)  # D6: the current checker is compared with the re-check
                    if recheck is not None:
                        record, compared = recheck, f"{REPLIES_DIR}/{recheck_name(p)}"
                posting = same_text(root, corpus, latest, p, final[p - 1])
                checker, verdict, _ = check_reply_text((Path(root) / REPLIES_DIR / f"{stem}.txt").read_bytes(),
                                                       people, posting)
                if (checker, verdict) != (record["checker"], record.get("verdict")):
                    differs.append(compared)
    if judge_set_text(draw(read_rules(root), final)).encode("utf-8") != (Path(root) / JUDGE_SET_FILE).read_bytes():
        differs.append(JUDGE_SET_FILE)
    try:
        committed_report = (Path(root) / REPORT_FILE).read_bytes()
    except OSError as exc:
        raise EvalError(f"refused: cannot read {REPORT_FILE} ({type(exc).__name__})") from exc
    if report_text(root).encode("utf-8") != committed_report:
        differs.append(REPORT_FILE)
    if differs:
        out.write("".join(f"differs: {rel}\n" for rel in differs))
        return 1
    out.write(f"identical: {REPORT_FILE}" + (f", {RULES_FILE}, every reply's checker result" if from_corpus else "")
              + f", {JUDGE_SET_FILE}\n")
    return 0


# ---------------------------------------------------------------- D6: the one-time re-check

def problem_kinds(reasons):
    """The kinds of a reply's checker problems (SEAL.md's 2026-12-15 clarification): never their text."""
    kinds = set()
    for reason in reasons:
        if reason.startswith("RESUME_FIELD"):
            kinds.add("RESUME_FIELD")
        elif reason.startswith("POSTING_FIELD"):
            kinds.add("POSTING_FIELD")
        else:
            kinds.add("format")
    return kinds


def cmd_recheck(root, corpus, out, now=None):
    check_seals(root)
    for rel in (REVEALED_FILE, REPORT_FILE):
        if (Path(root) / rel).exists():
            raise EvalError(f"refused: the reveal has already happened ({rel} exists); the re-check comes before it")
    read_rules(root)
    groups = read_judge_set(root)
    require_committed(root, list(CHECKER_CODE + EVAL_CODE) + [RULES_FILE, JUDGE_SET_FILE, PROMPT_FILE]
                      + reply_files(root), "the re-check runs once, on committed code and committed replies (D6)")
    files = reply_files(root)
    done = [rel for rel in files if rel.endswith("_recheck.json")]
    if done:
        raise EvalError(f"refused: {done[0]} already exists; the re-check runs once")
    later = [rel for rel in files if "_retry." in rel or rel.endswith("_abstained.json")]
    if later:
        raise EvalError(f"refused: {later[0]} exists; the re-check comes before any retry or abstention")
    prompt_text, _ = read_prompt(root)
    prompt_sha = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()
    for p in groups:
        first = read_sidecar(root, p, 1)
        if first is None:
            raise EvalError(f"refused: position {p} is in the judge set but has no first reply; nothing re-checked")
        if first.get("prompt_version") != PROMPT_VERSION or first.get("prompt_sha256") != prompt_sha:
            raise EvalError(f"refused: position {p}'s first reply was not saved with the committed judge-v2 prompt; "
                            f"nothing re-checked")
        if "checker_rule" in first:
            raise EvalError(f"refused: position {p}'s first reply was saved under the current checker rule; the "
                            f"re-check is only for replies saved before D6's fix")
    final = final_set(root)
    latest, people = corpus_postings(root, corpus), persona(root)
    code, head = run_git(root, "rev-parse", "HEAD")
    if code != 0:
        raise EvalError("refused: git cannot name the commit the re-check runs at")
    code_sha = {rel: _sha(root, rel) for rel in CHECKER_CODE + EVAL_CODE}
    when = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    records = {}
    for p in groups:  # every reply is checked before any record is written
        stem = reply_name(p, 1)
        data = (Path(root) / REPLIES_DIR / f"{stem}.txt").read_bytes()
        posting = same_text(root, corpus, latest, p, final[p - 1])
        checker, verdict, reasons = check_reply_text(data, people, posting)
        records[p] = {
            "position": p,
            "attempt": 1,
            "rechecks": f"{stem}.txt",
            "reply_sha256": hashlib.sha256(data).hexdigest(),
            "original_record_sha256": _sha(root, f"{REPLIES_DIR}/{stem}.json"),
            "checker": checker,
            "checker_rule": CHECKER_RULE,
            "verdict": verdict,
            "problems": reasons,
            "commit": head.strip(),
            "code_sha256": code_sha,
            "rechecked": when,
            "why": "DECISIONS.md D6; tests/expected/eval_final_cases.md, amendment of 2026-12-15",
        }
    for p, record in records.items():
        write_new(root, f"{REPLIES_DIR}/{recheck_name(p)}", json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    invalid = [r for r in records.values() if r["checker"] == INVALID]
    out.write(f"re-checked {len(records)} first replies ({CHECKER_RULE}): valid {len(records) - len(invalid)}, "
              f"invalid {len(invalid)}\n")
    if invalid:
        kinds = [problem_kinds(r["problems"]) for r in invalid]
        out.write("still invalid, by problem kind (a reply can count in more than one): "
                  + ", ".join(f"{kind} {sum(kind in k for k in kinds)}" for kind in PROBLEM_KINDS) + "\n")
    out.write(f"written: {len(records)} records, {REPLIES_DIR}/position_NN_recheck.json\n")
    if invalid:
        out.write(SWITCH_LINE + "\n")
    else:
        out.write(f"next: commit {REPLIES_DIR}/; every judged position has a valid reply, so no retry; then the "
                  f"reveal\n")


# ---------------------------------------------------------------- E4: one judge chat (prep_chat --set final)

def parse_position(arg):
    """A position 1-20, else refuse without repeating the argument."""
    if _POSITION.fullmatch(arg) and 1 <= int(arg) <= SIZE:
        return int(arg)
    raise EvalError(f"refused: --set final takes a position 1-{SIZE}, not an id or anything else")


def prepare(root, corpus, arg):
    """(the chat prompt, its version) for one position in the judge set. Every refusal comes before any
    posting is read."""
    check_seals(root)
    position = parse_position(arg)
    for rel in (RULES_FILE, JUDGE_SET_FILE):
        if not (Path(root) / rel).exists():
            raise EvalError(f"refused: {rel} does not exist; no judge chat before the rules arm and the draw")
    require_committed(root, [LABELS_HASH_FILE, RULES_FILE, JUDGE_SET_FILE, PROMPT_FILE],
                      "the labels' hash, the judge set and the prompt are committed before any chat (E4)")
    groups = read_judge_set(root)
    if position not in groups:
        raise EvalError(f"refused: position {position} is not in the judge set; no chat for it")
    result = judge_result(root, position)
    if result is not None and result[0] == VALID:
        raise EvalError(f"refused: position {position} already has a valid reply; no further chat")
    if result is not None and result[0] == INVALID:
        raise EvalError(f"refused: position {position} has failed its retry and is recorded as abstained; "
                        f"no third attempt (E7)")
    if needs_recheck(root, position):
        raise EvalError(f"refused: position {position}'s first reply was saved before D6's checker fix; run "
                        f"tools/eval_final.py recheck before any retry chat")
    prompt_text, version = read_prompt(root)
    key = final_set(root)[position - 1]
    latest = corpus_postings(root, corpus)
    same_text(root, corpus, latest, position, key)
    return build_prompt(prompt_text, block(shown_fields(root, corpus, *key))), version


def read_prompt(root):
    """eval/judge_prompt_v2.txt: (text, version); the version must be judge-v2."""
    path = Path(root) / PROMPT_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise EvalError(f"refused: cannot read {PROMPT_FILE} ({type(exc).__name__})") from exc
    first = text.split("\n", 1)[0].rstrip("\r")
    if first != f"PROMPT_VERSION: {PROMPT_VERSION}":
        raise EvalError(f"refused: {PROMPT_FILE}'s first line is not 'PROMPT_VERSION: {PROMPT_VERSION}'")
    return text, PROMPT_VERSION


PLACEHOLDER = "(paste the --for-claude block from the viewer here)"


def build_prompt(prompt_text, posting_block):
    """The one placeholder line replaced by the posting block (prep_chat.build_prompt's rule)."""
    lines = prompt_text.splitlines(keepends=True)
    hits = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == PLACEHOLDER]
    if len(hits) != 1:
        raise EvalError(f"refused: {PROMPT_FILE} must hold the placeholder line exactly once (found {len(hits)})")
    line = lines[hits[0]]
    lines[hits[0]] = posting_block + line[len(line.rstrip("\r\n")):]
    return "".join(lines)


# ---------------------------------------------------------------- E5, E7: one reply (save_reply --set final)

def save(root, corpus, arg, model, chat, retry, data, collected):
    """Save one reply byte for byte with its record; after a failed retry, record the abstention.
    Returns (written paths, checker, problem count, abstained)."""
    check_seals(root)
    position = parse_position(arg)
    if not model.strip():
        raise EvalError("refused: --model must not be empty")
    if not chat.strip():
        raise EvalError("refused: --chat must say how the chat was run, in your words")
    if position not in read_judge_set(root):
        raise EvalError(f"refused: position {position} is not in the judge set; no reply is saved for it")
    if not data.strip():
        raise EvalError("refused: the reply is empty")
    if data.decode("utf-8", errors="replace").lstrip().startswith("PROMPT_VERSION:"):
        raise EvalError("refused: this is the prompt (it starts with PROMPT_VERSION:), not the judge's reply")
    attempt = 2 if retry else 1
    first, _ = first_record(root, position)
    if retry:
        if first is not None and needs_recheck(root, position):
            raise EvalError(f"refused: position {position}'s first reply was saved before D6's checker fix; run "
                            f"tools/eval_final.py recheck before any retry")
        if first is None:
            raise EvalError(f"refused: position {position} has no first reply; --retry follows a failed one")
        if first["checker"] == VALID:
            raise EvalError(f"refused: position {position}'s first reply is valid; there is no retry")
        if read_sidecar(root, position, 2) is not None:
            raise EvalError(f"refused: position {position} already has its retry; no third attempt (E7)")
    elif first is not None:
        raise EvalError(f"refused: position {position} already has a reply; nothing overwritten "
                        f"(a failed reply's second chat is saved with --retry)")
    stem = reply_name(position, attempt)
    targets = [f"{REPLIES_DIR}/{stem}.txt", f"{REPLIES_DIR}/{stem}.json"]
    for rel in targets + [f"{REPLIES_DIR}/{abstained_name(position)}"]:
        if (Path(root) / rel).exists():
            raise EvalError(f"refused: {rel} already exists; nothing overwritten")
    prompt_text, _ = read_prompt(root)
    key = final_set(root)[position - 1]
    posting = same_text(root, corpus, corpus_postings(root, corpus), position, key)
    checker, verdict, reasons = check_reply_text(data, persona(root), posting)
    record = {
        "position": position,
        "attempt": attempt,
        "file": f"{stem}.txt",
        "model": model,
        "prompt_version": PROMPT_VERSION,
        "prompt_sha256": hashlib.sha256(prompt_text.encode("utf-8")).hexdigest(),
        "chat": chat,
        "collected": collected,
        "reply_sha256": hashlib.sha256(data).hexdigest(),
        "checker": checker,
        "checker_rule": CHECKER_RULE,
        "verdict": verdict,
        "problems": reasons,
    }
    write_new(root, targets[0], data)
    write_new(root, targets[1], json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    abstained = retry and checker == INVALID
    if abstained:
        rel = f"{REPLIES_DIR}/{abstained_name(position)}"
        write_new(root, rel, json.dumps({
            "position": position,
            "abstained": True,
            "attempts": [f"{reply_name(position, 1)}.txt", f"{stem}.txt"],
            "why": "both attempts failed the judge-v2 checker; the full verdict falls back to the rules' (E7, E8)",
        }, indent=2) + "\n")
        targets.append(rel)
    return targets, checker, len(reasons), abstained


# ---------------------------------------------------------------- command line

def main(argv=None, root=_ROOT, corpus=seal_draw.CORPUS, out=None, err=None):
    out = out or sys.stdout
    err = err or sys.stderr
    parser = argparse.ArgumentParser(prog="eval_final.py", description="The final's sealed-set evaluation.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("rules", help="E2: the rules arm over the 20 sealed postings")
    commands.add_parser("draw", help="E3: the judge set, seed 35c8b2b0")
    commands.add_parser("recheck", help="D6: re-check the first replies once with the current checker")
    reveal = commands.add_parser("reveal", help="E9: check and copy the labels, then write the report")
    reveal.add_argument("labels")
    rebuild = commands.add_parser("rebuild", help="E11: rebuild the report and compare it byte for byte")
    rebuild.add_argument("--from-corpus", action="store_true",
                         help="also recompute the rules and re-check every reply (needs the corpus)")
    args = parser.parse_args(argv)
    try:
        if args.command == "rules":
            cmd_rules(root, corpus, out)
        elif args.command == "draw":
            cmd_draw(root, out)
        elif args.command == "recheck":
            cmd_recheck(root, corpus, out)
        elif args.command == "reveal":
            cmd_reveal(root, args.labels, out)
        else:
            return cmd_rebuild(root, corpus, args.from_corpus, out)
    except EvalError as exc:
        err.write(f"{exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
