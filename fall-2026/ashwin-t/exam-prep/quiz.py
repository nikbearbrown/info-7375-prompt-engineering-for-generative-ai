"""Smart quiz runner for the professor's multiple-answer question bank.

Hides each key until you answer, skips topics the professor ruled off the
exam, groups questions by study phase, remembers what you got wrong, and
brings misses back first.

    python3 quiz.py --stats            how many questions per phase, how you are doing
    python3 quiz.py --phase 3          practise phase 3 (unseen first)
    python3 quiz.py --phase 3 -n 8     8 questions
    python3 quiz.py --topic MCP        questions on one topic, across all chapters
    python3 quiz.py --review           only questions you missed
    python3 quiz.py --mock             10 mixed questions, timed, like Part B
    python3 quiz.py --excluded         list the questions filtered out, and why

Answer by typing the letters you think are TRUE (e.g. BDE). Type - for none,
s to skip, q to quit. Standard library only; works offline from bank/.
Bank snapshot: nikbearbrown/interview-bank, ma-exams/question-bank (2026-11-30).
"""

import argparse
import json
import random
import re
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
BANK = HERE / "bank"
PROGRESS = HERE / "quiz-progress.json"
MISSES = HERE / "QUIZ-MISSES.md"

PHASE_NAMES = {
    1: "How a language model works",
    2: "Prompts, context, CLAUDE.md, skills",
    3: "Agents, the loop, patterns",
    4: "Tools and MCP",
    5: "Checking agent work, AI/Human split",
    6: "Retrieval",
    7: "Delegation and multiple agents",
    8: "Training and fine-tuning",
    9: "Mixed jargon (false friends, compress)",
}

FILE_PHASE = {
    "ch01": 1, "j01": 1,
    "ch02": 2, "j02": 2, "j07": 2,
    "ch03": 3, "ch04": 3, "j03": 3,
    "ch05": 4, "ch08": 4, "j05": 4,
    "ch06": 5, "ch10": 5, "ch11": 5, "ch13": 5, "ch14": 5, "ch15": 5,
    "j06": 5, "k02": 5,
    "ch07": 6, "j04": 6,
    "ch12": 7,
    "ch09": 8,
    "k01": 9, "k03": 9,
}

# Foundations sections -> phase. Section 1 ("history") asks concepts such as
# overfitting and fine-tuning, not dates, so it goes to the training phase.
FOUNDATION_PHASE = {1: 8, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1,
                    9: 5, 10: 5, 11: 3, 12: 1}

# Topics the professor ruled off the exam (WHAT-IS-ON-THE-EXAM.md and the
# "Do not test" list in EXAM-GENERATOR-PROMPT.md, both 2026-11-30), plus
# details the cheat sheet does not cover.
# Each rule: (label, pattern, where). "text" searches the question and its
# statements; "source" searches only the question's topic line, for words
# that also appear in passing in in-scope questions.
OFF_SCOPE = [
    ("path containment / traversal", r"symlink|path travers|startswith\(|containment check|\.\./|canonical path|path confinement|join is not containment|strict vs non-strict", "text"),
    ("path containment / traversal", r"path (scope|traversal|confinement|resolution)|containment|canonical|resolve|TOCTOU|confused deputy|tenant|shell allow|seams|permission scope", "source"),
    ("idempotency / retries", r"idempot|retr(y|ies)", "source"),
    ("concurrency / versions / locks", r"concurren|optimistic|race|atomic|two workers|revision|shared notes", "source"),
    ("approval fingerprints / replay", r"fingerprint|expiry|revocation|replay|time-of-check|digest|mutable reference|integrity vs effect", "source"),
    ("diff-review mechanics", r"diff|whitespace|mutation testing", "source"),
    ("governance records / capstone", r"governance packet|consent record|premortem", "text"),
    ("governance records / capstone", r"register roles|escalation|retention|recourse|capstone|ship, narrow|control plane|truthy|isinstance|test oracle|premortem|triage", "source"),
    ("formal plan structure", r"acyclic|\bDAG\b|dependency graph|topological", "text"),
    ("A2A protocol", r"\bA2A\b|agent-to-agent protocol", "text"),
    ("formulas / RNNs", r"recurrent|\bRNN\b|LSTM|\bformula\b|numerical gradient", "text"),
    ("random seeds", r"\bseed\b", "source"),
    ("top-p / top-k (not on cheat sheet)", r"top-p|top-k|nucleus", "source"),
]

Q_HEAD = re.compile(r"^## (MA-[\w.]+)\s*$", re.M)
STMT = re.compile(r"^- \[ \] ([A-E])\. (.+)$", re.M)
KEY = re.compile(r"^\*\*Key:\*\*\s*(.+)$", re.M)
WHY = re.compile(r"^- ([A-E]): (.+)$", re.M)
SRC = re.compile(r"^\*\*Source:\*\*\s*(.+)$", re.M)
SECTION = re.compile(r"^# (\d+)\. ", re.M)


def parse_bank(bank=BANK):
    questions = []
    for path in sorted(bank.glob("*.md")):
        prefix = path.stem.split("-")[0]
        text = path.read_text(encoding="utf-8")
        sections = [(m.start(), int(m.group(1))) for m in SECTION.finditer(text)]
        heads = list(Q_HEAD.finditer(text))
        for i, h in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            block = text[h.end():end]
            first_stmt = STMT.search(block)
            key_m = KEY.search(block)
            if not first_stmt or not key_m:
                continue
            stem = block[:first_stmt.start()].strip()
            stmts = dict(STMT.findall(block))
            key = dict(re.findall(r"([A-E])=([TF])", key_m.group(1)))
            why_part = block[key_m.end():]
            why = dict(WHY.findall(why_part))
            src = SRC.search(block)
            if prefix == "00":
                sec = max((n for pos, n in sections if pos < h.start()), default=0)
                phase = FOUNDATION_PHASE.get(sec)
            else:
                phase = FILE_PHASE.get(prefix)
            q = {
                "id": h.group(1), "file": path.name, "phase": phase,
                "stem": stem, "stmts": stmts, "key": key, "why": why,
                "source": src.group(1).strip() if src else "",
            }
            q["off"] = off_scope_reason(q) or (None if phase else "foundations: history of AI")
            questions.append(q)
    return questions


def off_scope_reason(q):
    text = " ".join([q["stem"], q["source"], *q["stmts"].values()])
    for label, pattern, where in OFF_SCOPE:
        if re.search(pattern, q["source"] if where == "source" else text, re.I):
            return label
    return None


def load_progress():
    try:
        return json.loads(PROGRESS.read_text())
    except (OSError, ValueError):
        return {}


def save_progress(progress):
    PROGRESS.write_text(json.dumps(progress, indent=1, sort_keys=True))


def parse_answer(raw):
    """'BDE' -> {'B','D','E'}; '-' or 'none' -> set(); None if invalid."""
    raw = raw.strip().upper().replace(",", "").replace(" ", "")
    if raw in ("-", "NONE", "0"):
        return set()
    if raw and all(c in "ABCDE" for c in raw):
        return set(raw)
    return None


def score(checked, key):
    """One point per statement: checked and true, or unchecked and false."""
    return {s: (s in checked) == (key.get(s) == "T") for s in "ABCDE"}


def log_miss(q, checked, conf, marks):
    if not MISSES.exists():
        MISSES.write_text(
            "# Quiz misses (auto-logged by quiz.py)\n\n"
            "Copy the ones worth a rule into ERROR-LOG.md, in your own words.\n\n"
            "| Date | Id | Phase | Topic | My answer | Confidence | Key (true) | Wrong statements |\n"
            "|---|---|---|---|---|---|---|---|\n")
    true_set = "".join(s for s in "ABCDE" if q["key"].get(s) == "T") or "none"
    wrong = "".join(s for s, ok in marks.items() if not ok)
    mine = "".join(sorted(checked)) or "none"
    with MISSES.open("a") as f:
        f.write(f"| {date.today()} | {q['id']} | {q['phase']} | {q['source']} | "
                f"{mine} | {conf or '-'} | {true_set} | {wrong} |\n")


def ask(q, progress, number, total):
    print("\n" + "=" * 72)
    print(f"[{number}/{total}] {q['id']}  ·  Phase {q['phase']}: {PHASE_NAMES[q['phase']]}")
    print("-" * 72)
    print(q["stem"].replace("Check each statement that is true. Each statement is worth 1 point (5 points total).", "").strip())
    print()
    for s in "ABCDE":
        print(f"  {s}. {q['stmts'].get(s, '')}")
    while True:
        raw = input("\nLetters you mark TRUE (e.g. BD, - for none, s skip, q quit): ")
        if raw.strip().lower() in ("q", "s"):
            return raw.strip().lower()
        checked = parse_answer(raw)
        if checked is not None:
            break
        print("  Type only letters A-E, or - for none.")
    conf = input("Confidence? [s]ure / [u]nsure / [g]uess (Enter to skip): ").strip().lower()[:1]
    marks = score(checked, q["key"])
    pts = sum(marks.values())
    print(f"\n  Score: {pts}/5")
    for s in "ABCDE":
        truth = "TRUE " if q["key"].get(s) == "T" else "false"
        tick = "✓" if marks[s] else "✗"
        print(f"  {tick} {s} is {truth} — {q['why'].get(s, '')}")
    if q["source"]:
        print(f"  Topic: {q['source']}")
    rec = progress.setdefault(q["id"], {"attempts": 0})
    rec["attempts"] += 1
    rec["last"] = pts
    rec["date"] = str(date.today())
    if conf:
        rec["confidence"] = conf
    if pts < 5:
        log_miss(q, checked, conf, marks)
        if conf == "s":
            print("  ★ Confident error: retest this one tomorrow (--review).")
    save_progress(progress)
    return pts


def pick(pool, progress, n, rng):
    unseen = [q for q in pool if q["id"] not in progress]
    missed = [q for q in pool if q["id"] in progress and progress[q["id"]].get("last", 5) < 5]
    rng.shuffle(unseen)
    rng.shuffle(missed)
    # Misses come back first, then new questions.
    return (missed + unseen)[:n]


def run(selected, progress, timed=False):
    if not selected:
        print("Nothing to ask here. Try another phase, or --stats.")
        return
    start = time.time()
    got = asked = 0
    for i, q in enumerate(selected, 1):
        r = ask(q, progress, i, len(selected))
        if r == "q":
            break
        if r == "s":
            continue
        got += r
        asked += 1
    if asked:
        print(f"\nSession: {got}/{asked * 5} points ({100 * got / (asked * 5):.0f}%).")
    if timed:
        mins = (time.time() - start) / 60
        print(f"Time: {mins:.1f} min for {asked} questions ({mins / max(asked, 1):.1f} min each).")
    print(f"Misses are in {MISSES.name}. Write a one-line rule for each in ERROR-LOG.md.")


def stats(questions, progress):
    print(f"{'Phase':<46} {'in scope':>8} {'seen':>5} {'perfect':>8} {'avg':>5}")
    for p, name in PHASE_NAMES.items():
        pool = [q for q in questions if q["phase"] == p and not q["off"]]
        seen = [progress[q["id"]] for q in pool if q["id"] in progress]
        perfect = sum(1 for r in seen if r.get("last") == 5)
        avg = sum(r.get("last", 0) for r in seen) / len(seen) if seen else 0
        print(f"{p}. {name:<43} {len(pool):>8} {len(seen):>5} {perfect:>8} {avg:>5.1f}")
    off = sum(1 for q in questions if q["off"])
    print(f"\nFiltered out as off the exam: {off} of {len(questions)} (see --excluded).")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phase", type=int, choices=sorted(PHASE_NAMES))
    ap.add_argument("-n", type=int, default=10, help="number of questions (default 10)")
    ap.add_argument("--topic", help="word or regex across all chapters, e.g. MCP, 'CLAUDE.md', 'workflow'")
    ap.add_argument("--review", action="store_true", help="only questions you missed")
    ap.add_argument("--mock", action="store_true", help="10 mixed questions, timed")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--excluded", action="store_true")
    ap.add_argument("--seed", type=int, help="fix the shuffle (for repeatable sessions)")
    args = ap.parse_args(argv)

    questions = parse_bank()
    progress = load_progress()
    rng = random.Random(args.seed)
    in_scope = [q for q in questions if not q["off"]]

    if args.excluded:
        for q in questions:
            if q["off"]:
                print(f"{q['id']:<16} {q['off']:<36} {q['source']}")
        return
    if args.topic:
        pat = re.compile(args.topic, re.I)
        pool = [q for q in in_scope
                if pat.search(" ".join([q["stem"], q["source"], *q["stmts"].values()]))]
        print(f"{len(pool)} in-scope questions match '{args.topic}'.")
        run(pick(pool, progress, args.n, rng), progress)
        return
    if args.stats or not (args.phase or args.review or args.mock):
        stats(questions, progress)
        if not args.stats:
            print("\nStart with: python3 quiz.py --phase 1")
        return
    if args.review:
        pool = [q for q in in_scope if progress.get(q["id"], {}).get("last", 5) < 5]
        if args.phase:
            pool = [q for q in pool if q["phase"] == args.phase]
        # Confident errors first.
        pool.sort(key=lambda q: progress[q["id"]].get("confidence") != "s")
        run(pool[:args.n], progress)
    elif args.mock:
        # One per phase 1-8, plus two more from the guaranteed-heavy phases.
        chosen = []
        for p in list(range(1, 9)) + [4, 5]:
            pool = [q for q in in_scope if q["phase"] == p and q not in chosen]
            fresh = [q for q in pool if q["id"] not in progress] or pool
            if fresh:
                chosen.append(rng.choice(fresh))
        rng.shuffle(chosen)
        print("Mock Part B: 10 questions, 50 points. Clock starts now.")
        run(chosen, progress, timed=True)
    else:
        pool = [q for q in in_scope if q["phase"] == args.phase]
        run(pick(pool, progress, args.n, rng), progress)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Progress saved.")
        sys.exit(0)
