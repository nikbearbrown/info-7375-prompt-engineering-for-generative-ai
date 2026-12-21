"""The seeded sample and the development / held-out split (DESIGN.md 5.2; plan Task 6).

  python3 -B -m fineprint sample --capture runs/ID --seen eval/seen-keys.json --seed SEED \\
      --fallback role-level|none [--variant variants/v0.2-experience-minimum.json] [--out-dir eval]

Sixty postings, by the student's bar: 30 that pass the filter (v0.2) and 30 that it rejects, none
of them named in earlier work (fineprint/exposure.py).

- Keep pool: unseen postings the filter keeps (fate kept). They pass the full filter.
- Fill pool: unseen postings that pass the filter's role and level rules but not the whole filter:
  sent to review, or rejected for other reasons. The student's approval of C1 (2026-12-13): "If
  fewer than 30 unseen postings pass the full filter, fill the gap with unseen postings that pass
  the engineering title and level rules." So a posting sent to review is never a keep.
- Reject pool: unseen postings the filter rejects whose reasons include neither `role` nor `level`
  (Claude Code's call in the design: an engineering, non-senior title, so a reject is a real question).
- Twins: postings on one board with the same text (the SHA-256 of the description as plain text)
  are one group (the review of 293bfeaa, Important 2). A group with any seen member is left out
  whole, and a group gives the sample at most one posting, so twins never straddle the split.
- "At random with a seed": the postings with the smallest SHA-256 of "<seed>:<board>:<key>" (the
  JS5 method), so anyone can recompute the pick.
- If the keep pool is short and the fallback is `role-level`, the shortfall is filled from the
  fill pool (stratum `fill`) before the rejects are drawn; with `none` it is reported and not
  filled. The student approved `role-level` on 2026-12-13 (approvals/APPROVALS.md).
- Split: within each stratum, in the order of SHA-256 of "<seed>:split:<board>:<key>", the first
  half is held-out. An odd stratum's extra posting goes to held-out for the first odd stratum (in
  the order keep, fill, reject), to development for the next, and so on.
- Label IDs L01, L02, ... follow the order of SHA-256 of "<seed>:label:<board>:<key>", so an ID
  says nothing about stratum or split.

The command writes eval/sample.json (its inputs with their SHA-256, the seed, the counts and the
items) and eval/SAMPLE.md (counts only), and never replaces either. The same inputs give the same
bytes: nothing in them depends on the time or the folder they are written to."""

import hashlib
from collections import defaultdict

from jobwatch.evidence import plain

SCHEMA = "fineprint-sample/1"
STRATA = ("keep", "fill", "reject")
SPLITS = ("held-out", "development")
FALLBACKS = ("role-level", "none")
RULES = {
    "keep_pool": "unseen postings the filter keeps (fate kept): they pass the full filter",
    "fill_pool": ("unseen postings that pass the filter's role and level rules but not the whole filter: sent to "
                  "review, or rejected for reasons other than role and level"),
    "reject_pool": "unseen postings the filter rejects whose reasons include neither role nor level",
    "twins": ("postings on one board with the same text (the SHA-256 of the description as plain text) are one "
              "group; a group with any seen member is left out whole, and a group gives the sample at most one "
              "posting: a kept member if it has one, otherwise a member that passes the role and level rules, "
              "the one with the smallest selection hash"),
    "selection": 'the postings with the smallest SHA-256 of "<seed>:<board>:<key>"',
    "fill": "a keep shortfall is filled from the fill pool before the rejects are drawn (fallback role-level)",
    "split": ('within each stratum, in the order of SHA-256 of "<seed>:split:<board>:<key>", the first half is '
              "held-out; an odd stratum's extra posting goes to held-out, then development, alternating in the "
              "order keep, fill, reject"),
    "label_id": 'L01, L02, ... in the order of SHA-256 of "<seed>:label:<board>:<key>"',
}


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _ordered(pairs, seed, salt=""):
    return sorted(pairs, key=lambda pair: (_sha(f"{seed}:{salt}{pair[0]}:{pair[1]}"), pair))


def _split(members, seed, extra_to_held_out):
    """({pair: split} for one stratum, whether the next odd stratum's extra goes to held-out)."""
    ordered = _ordered(members, seed, "split:")
    held = len(ordered) // 2
    if len(ordered) % 2:
        held += 1 if extra_to_held_out else 0
        extra_to_held_out = not extra_to_held_out
    return {pair: SPLITS[0] if n < held else SPLITS[1] for n, pair in enumerate(ordered)}, extra_to_held_out


def twin_groups(items):
    """{(board, key): group} for each posting whose text is the same as another posting's on the same
    board; `items` are the capture's postings (jobwatch.corpus). A posting with no text, or with text
    of its own, is left out: it is a group by itself."""
    by_text = defaultdict(list)
    for item in items:
        text = " ".join(plain(item.description).split())
        if text:
            by_text[(item.board, _sha(text))].append((item.board, item.key))
    return {pair: f"{board}:{digest}" for (board, digest), members in by_text.items() if len(members) > 1
            for pair in members}


def _passes_role_and_level(record):
    return record["fate"] == "review" or (record["fate"] == "rejected"
                                          and not {"role", "level"} & set(record["reasons"]))


def draw(records, seen, seed, keeps=30, rejects=30, fallback="role-level", groups=None):
    """records: {(board, key): filter record with `fate` and `reasons`}; seen: (board, key) pairs
    named in earlier work; groups: {(board, key): group} from twin_groups(), where a posting not in
    `groups` is a group by itself. Returns {"items": [...], "counts": {...}}, items in label-ID order."""
    if fallback not in FALLBACKS:
        raise ValueError(f"fallback must be one of {', '.join(FALLBACKS)}, not {fallback!r}")
    if not isinstance(seed, str) or not seed:
        raise ValueError("a seed is a nonempty string")
    if keeps < 0 or rejects < 0:
        raise ValueError("keeps and rejects are counts, 0 or more")
    groups = groups or {}

    def group_of(pair):
        return ("twins", groups[pair]) if pair in groups else ("posting", *pair)

    members = defaultdict(list)
    for pair in records:
        members[group_of(pair)].append(pair)
    seen_groups = {group_of(pair) for pair in records if pair in seen}
    left_out = sum(len(m) for group, m in members.items() if group in seen_groups)
    named = sum(1 for pair in records if pair in seen)

    keep_pool, fill_pool, reject_pool = [], [], []
    for group, group_members in members.items():
        if group in seen_groups:
            continue
        kept = [pair for pair in group_members if records[pair]["fate"] == "kept"]
        if kept:
            keep_pool.append(_ordered(kept, seed)[0])
            continue
        eligible = [pair for pair in group_members if _passes_role_and_level(records[pair])]
        if eligible:
            chosen = _ordered(eligible, seed)[0]
            fill_pool.append(chosen)
            if records[chosen]["fate"] == "rejected":
                reject_pool.append(chosen)

    keep = _ordered(keep_pool, seed)[:keeps]
    shortfall = keeps - len(keep)
    fill = _ordered(fill_pool, seed)[:shortfall] if fallback == "role-level" else []
    filled = set(fill)
    reject = [pair for pair in _ordered(reject_pool, seed) if pair not in filled][:rejects]
    strata = {"keep": keep, "fill": fill, "reject": reject}

    split_of, split_counts, extra_to_held_out = {}, {}, True
    for stratum in STRATA:
        assigned, extra_to_held_out = _split(strata[stratum], seed, extra_to_held_out)
        split_of.update(assigned)
        split_counts[stratum] = {split: list(assigned.values()).count(split) for split in SPLITS}
    stratum_of = {pair: stratum for stratum in STRATA for pair in strata[stratum]}
    items = [{"label_id": f"L{n:02d}", "board": pair[0], "key": pair[1], "stratum": stratum_of[pair],
              "split": split_of[pair]} for n, pair in enumerate(_ordered(stratum_of, seed, "label:"), start=1)]
    twin_sets = [m for group, m in members.items() if group[0] == "twins"]
    counts = {"records": len(records), "seen": left_out, "seen_by_twin": left_out - named,
              "twins": {"groups": len(twin_sets), "postings": sum(len(m) for m in twin_sets)},
              "pools": {"keep": len(keep_pool), "fill": len(fill_pool), "reject": len(reject_pool)},
              "drawn": {stratum: len(strata[stratum]) for stratum in STRATA},
              "fill_from_review": sum(1 for pair in fill if records[pair]["fate"] == "review"),
              "split": split_counts,
              "shortfall": {"keep": shortfall, "filled": len(fill), "unfilled": shortfall - len(fill),
                            "reject": rejects - len(reject)}}
    return {"items": items, "counts": counts}


def document(*, inputs, seed, fallback, keeps, rejects, drawn, seen_folders=()):
    """eval/sample.json: everything needed to recompute the sample, then the sample. `seen_folders`
    are the seen list's folders: label, commit and number of documents."""
    return {"schema": SCHEMA, "inputs": inputs, "seen_folders": list(seen_folders), "seed": seed,
            "fallback": fallback, "keeps": keeps, "rejects": rejects, "rules": RULES, "counts": drawn["counts"],
            "items": drawn["items"]}


def summary_md(sample, sample_sha256, sample_path="sample.json"):
    """eval/SAMPLE.md: counts only. It names no posting, label ID or board. `sample_path` is the
    sample as seen from this page (they share a folder)."""
    counts, inputs = sample["counts"], sample["inputs"]
    short = counts["shortfall"]
    rows = [(stratum, counts["drawn"][stratum], counts["split"][stratum]["held-out"],
             counts["split"][stratum]["development"]) for stratum in STRATA]
    rows.append(("all", *(sum(row[n] for row in rows) for n in (1, 2, 3))))
    made_from = ", ".join(f"{folder['label']} {folder['commit']}" for folder in sample["seen_folders"]) or "none"
    lines = ["# The sample, counts only", "",
             "Written by `python3 -B -m fineprint sample` (`fineprint/sample.py`). Which postings were drawn, "
             f"and into which stratum and split, is in `{sample_path}`; this page gives counts only.", "",
             f"- `{sample_path}` SHA-256: `{sample_sha256}`",
             f"- Capture: `{inputs['capture']['folder']}`. Filter: `{inputs['variant']['path']}`. "
             f"Seen list: `{inputs['seen']['path']}`.",
             f"- Seed: `{sample['seed']}`. Fallback for a short keep pool: `{sample['fallback']}`.",
             f"- Seen list made from: {made_from}.",
             f"- Postings in the capture: {counts['records']}; left out as named in earlier work, "
             f"or as a twin of one: {counts['seen']} (of which twins: {counts['seen_by_twin']}).",
             f"- Twins (the same text on one board), each group counted once: {counts['twins']['groups']} groups "
             f"of {counts['twins']['postings']} postings.",
             f"- Passed the full filter (kept), unseen: {counts['pools']['keep']}; "
             f"drawn as keeps: {counts['drawn']['keep']}.",
             f"- Came through the fallback: {counts['drawn']['fill']}, of which {counts['fill_from_review']} the filter "
             f"had sent to review.",
             f"- Pools: keep {counts['pools']['keep']} ({RULES['keep_pool']}); fill {counts['pools']['fill']} "
             f"({RULES['fill_pool']}); reject {counts['pools']['reject']} ({RULES['reject_pool']}).", "",
             "| Stratum | Drawn | Held-out | Development |", "|---|---|---|---|"]
    lines += [f"| {name} | {total} | {held} | {development} |" for name, total, held, development in rows]
    lines += ["", f"Keeps wanted: {sample['keeps']}; short by {short['keep']}, of which {short['filled']} filled from "
                  f"the fill pool and {short['unfilled']} not filled. Rejects wanted: {sample['rejects']}; "
                  f"short by {short['reject']}."]
    return "\n".join(lines) + "\n"
