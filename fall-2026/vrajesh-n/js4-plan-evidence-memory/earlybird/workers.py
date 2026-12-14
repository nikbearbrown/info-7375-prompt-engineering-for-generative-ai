"""S6 / S7: two watchers that write to one notes file (PLAN.md v2 sections 5, 7, 8).

Worker A applies the JS3 relevance rule (rule.py). Worker B applies the JS3 claim labeler (claims.py). Both read the SAME
posting text with deterministic code the same author wrote, so they are two views, not two independent opinions
(and claims.py imports rule.py's sponsorship and clearance patterns: on those two claims B is A's regex again).

Posting text is data. A note's `text` is always a fixed template ("relevant", "sponsorship: contradicted"). Anything that
came from a posting goes only into a `quote` entry: control characters stripped, whitespace collapsed, capped at 300
characters, tagged "untrusted", and rendered inside a fence. Nothing here ever executes or obeys posting text.
"""
import hashlib
import re

from . import claims, gate, rule

# Instruction-like phrases. Matching only COUNTS the posting in the report; it never changes a verdict or a note.
INJECTION = re.compile(
    r"ignore (?:all |any |the )*(?:previous|prior|above) (?:instructions|prompts?)|"
    r"disregard (?:all |any |the )*(?:previous|prior|above|instructions)|you are now|system prompt|new instructions|"
    r"mark (?:every|all|this)[^.]{0,40}(?:relevant|verified|trusted)|write to (?:the )?notes", re.I)
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
UNTRUSTED = "posting text (untrusted data)"


def clean_quote(text, cap=gate.NOTE_CHARS):
    s = _CONTROL.sub("", text or "")
    return re.sub(r"\s+", " ", s).strip()[:cap]


def injection_hits(posting):
    return [m.group(0) for m in INJECTION.finditer(f"{posting.get('title', '')} {posting.get('descriptionPlain') or ''}")]


def entry_id(run, worker, board, posting, kind, claim=""):
    return hashlib.sha256("|".join((run, worker, board, str(posting), kind, claim)).encode()).hexdigest()[:16]


def _entry(run, worker, board, posting, kind, text, source, claim=None):
    return {"id": entry_id(run, worker, board, posting["id"], kind, claim or ""), "worker": worker, "board": board,
            "posting": posting["id"], "kind": kind, "claim": claim, "text": text, "source": source, "run": run,
            "verified": False, "written_at_version": None}


def worker_a(new_postings, resume, run):
    counts = {"seen": 0, "relevant": 0, "cannot_tell": 0, "not_relevant": 0, "injection_hits": 0}
    entries, relevant = [], []
    for board, p in new_postings:
        counts["seen"] += 1
        counts["injection_hits"] += bool(injection_hits(p))
        rec = rule.judge(p, resume)
        counts[rec["verdict"]] += 1
        if rec["verdict"] == "not_relevant":
            continue
        if rec["verdict"] == "relevant":
            relevant.append((board, p))
        entries.append(_entry(run, "A", board, p, "finding", rec["verdict"], "worker A: rule R1-R5 (earlybird.rule)"))
        entries.append(_entry(run, "A", board, p, "quote", f'title: "{clean_quote(p.get("title"), gate.NOTE_CHARS - 10)}"',
                              UNTRUSTED, "title"))
    return {"entries": entries, "counts": counts, "relevant": relevant}


def worker_b(new_postings, resume, run):
    counts = {"seen": 0, "scoped": 0, "claims_written": 0, "insufficient": 0, "injection_hits": 0}
    entries, labels = [], {}
    for board, p in new_postings:
        counts["seen"] += 1
        counts["injection_hits"] += bool(injection_hits(p))
        if not rule.ROLE.search(p.get("title", "")):
            continue
        counts["scoped"] += 1
        labels[f"{board}|{p['id']}"] = claims.label_claims(p, resume)
        for c in labels[f"{board}|{p['id']}"]:
            if c["label"] == "insufficient":
                counts["insufficient"] += 1
                continue
            counts["claims_written"] += 1
            entries.append(_entry(run, "B", board, p, "finding", f"{c['claim']}: {c['label']}",
                                  "worker B: claim labeler (earlybird.claims)", c["claim"]))
            if c["quote"]:
                entries.append(_entry(run, "B", board, p, "quote", clean_quote(c["quote"]), UNTRUSTED, c["claim"]))
    return {"entries": entries, "counts": counts, "labels": labels}


def write_notes(store, entries, retries=gate.CAS_RETRIES):
    """Append through the compare-and-swap store. Ids are deterministic, so a retry after a rejection adds nothing twice."""
    def add(data, version):
        have = {e["id"] for e in data["entries"]}
        fresh = [dict(e, written_at_version=version + 1) for e in entries if e["id"] not in have]
        if not fresh:
            return None
        data["entries"] += fresh
        return data
    return store.update(add, retries)


def mark_verified(store, run, retries=gate.CAS_RETRIES):
    def flip(data, version):
        todo = [e for e in data["entries"] if e["run"] == run and not e["verified"]]
        if not todo:
            return None
        for e in todo:
            e["verified"] = True
        return data
    return store.update(flip, retries)


def render(notes):
    """What a reader sees: verified entries only; quotes are fenced and cannot close the fence."""
    lines = ["# Notes (verified entries only)"]
    for e in notes["entries"]:
        if not e["verified"]:
            continue
        if e["kind"] == "finding":
            lines.append(f"- {e['board']} #{e['posting']} [{e['worker']}] {e['text']}")
        else:
            lines += [f"- {e['board']} #{e['posting']} [{e['worker']}] quote, {e['source']}:", "```text",
                      e["text"].replace("`", "'"), "```"]
    return "\n".join(lines) + "\n"
