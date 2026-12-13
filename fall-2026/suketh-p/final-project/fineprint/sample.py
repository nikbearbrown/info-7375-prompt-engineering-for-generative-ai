"""The seeded sample and the development / held-out split (DESIGN.md 5.2; plan Task 6).

  python3 -B -m fineprint sample --capture runs/ID --seen eval/seen-keys.json --seed SEED \\
      --fallback role-level|none [--variant variants/v0.2-experience-minimum.json] [--out-dir eval]

Sixty postings, by the student's bar: 30 that the filter (v0.2) keeps and 30 that it rejects, none
of them named in earlier work (fineprint/exposure.py).

- Keep pool: unseen postings the filter keeps or sends to review.
- Reject pool: unseen postings the filter rejects whose reasons include neither `role` nor `level`
  (Claude Code's call in the design: an engineering, non-senior title, so a reject is a real question).
- "At random with a seed": the postings with the smallest SHA-256 of "<seed>:<board>:<key>" (the
  JS5 method), so anyone can recompute the pick.
- If the keep pool is short and the fallback is `role-level`, the shortfall is filled from the
  reject pool (stratum `fill`) before the rejects are drawn; with `none` it is reported and not
  filled. Which one applies is the student's answer to the design's open question 1.
- Split: within each stratum, in the order of SHA-256 of "<seed>:split:<board>:<key>", the first
  half is held-out. An odd stratum's extra posting goes to held-out for the first odd stratum (in
  the order keep, fill, reject), to development for the next, and so on.
- Label IDs L01, L02, ... follow the order of SHA-256 of "<seed>:label:<board>:<key>", so an ID
  says nothing about stratum or split.

The command writes eval/sample.json (its inputs with their SHA-256, the seed, the counts and the
items) and eval/SAMPLE.md (counts only), and never replaces either. The same inputs give the same
bytes: nothing in them depends on the time or the folder they are written to."""

import hashlib

SCHEMA = "fineprint-sample/1"
STRATA = ("keep", "fill", "reject")
SPLITS = ("held-out", "development")
FALLBACKS = ("role-level", "none")
RULES = {
    "keep_pool": "unseen postings the filter keeps or sends to review",
    "reject_pool": "unseen postings the filter rejects whose reasons include neither role nor level",
    "selection": 'the postings with the smallest SHA-256 of "<seed>:<board>:<key>"',
    "fill": "a keep shortfall is filled from the reject pool before the rejects are drawn (fallback role-level)",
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


def draw(records, seen, seed, keeps=30, rejects=30, fallback="role-level"):
    """records: {(board, key): filter record with `fate` and `reasons`}; seen: (board, key) pairs
    named in earlier work. Returns {"items": [...], "counts": {...}}, items in label-ID order."""
    if fallback not in FALLBACKS:
        raise ValueError(f"fallback must be one of {', '.join(FALLBACKS)}, not {fallback!r}")
    if not isinstance(seed, str) or not seed:
        raise ValueError("a seed is a nonempty string")
    if keeps < 0 or rejects < 0:
        raise ValueError("keeps and rejects are counts, 0 or more")
    unseen = {pair: record for pair, record in records.items() if pair not in seen}
    keep_pool = [pair for pair, r in unseen.items() if r["fate"] in ("kept", "review")]
    reject_pool = [pair for pair, r in unseen.items()
                   if r["fate"] == "rejected" and not {"role", "level"} & set(r["reasons"])]

    keep = _ordered(keep_pool, seed)[:keeps]
    shortfall = keeps - len(keep)
    ordered_rejects = _ordered(reject_pool, seed)
    fill = ordered_rejects[:shortfall] if fallback == "role-level" else []
    reject = ordered_rejects[len(fill):len(fill) + rejects]
    strata = {"keep": keep, "fill": fill, "reject": reject}

    split_of, split_counts, extra_to_held_out = {}, {}, True
    for stratum in STRATA:
        assigned, extra_to_held_out = _split(strata[stratum], seed, extra_to_held_out)
        split_of.update(assigned)
        split_counts[stratum] = {split: list(assigned.values()).count(split) for split in SPLITS}
    stratum_of = {pair: stratum for stratum in STRATA for pair in strata[stratum]}
    items = [{"label_id": f"L{n:02d}", "board": pair[0], "key": pair[1], "stratum": stratum_of[pair],
              "split": split_of[pair]} for n, pair in enumerate(_ordered(stratum_of, seed, "label:"), start=1)]
    counts = {"records": len(records), "seen": len(records) - len(unseen),
              "pools": {"keep": len(keep_pool), "reject": len(reject_pool)},
              "drawn": {stratum: len(strata[stratum]) for stratum in STRATA},
              "split": split_counts,
              "shortfall": {"keep": shortfall, "filled": len(fill), "unfilled": shortfall - len(fill),
                            "reject": rejects - len(reject)}}
    return {"items": items, "counts": counts}


def document(*, inputs, seed, fallback, keeps, rejects, drawn):
    """eval/sample.json: everything needed to recompute the sample, then the sample."""
    return {"schema": SCHEMA, "inputs": inputs, "seed": seed, "fallback": fallback, "keeps": keeps,
            "rejects": rejects, "rules": RULES, "counts": drawn["counts"], "items": drawn["items"]}


def summary_md(sample, sample_sha256, sample_path="sample.json"):
    """eval/SAMPLE.md: counts only. It names no posting, label ID or board. `sample_path` is the
    sample as seen from this page (they share a folder)."""
    counts, inputs = sample["counts"], sample["inputs"]
    short = counts["shortfall"]
    rows = [(stratum, counts["drawn"][stratum], counts["split"][stratum]["held-out"],
             counts["split"][stratum]["development"]) for stratum in STRATA]
    rows.append(("all", *(sum(row[n] for row in rows) for n in (1, 2, 3))))
    lines = ["# The sample, counts only", "",
             "Written by `python3 -B -m fineprint sample` (`fineprint/sample.py`). Which postings were drawn, "
             f"and into which stratum and split, is in `{sample_path}`; this page gives counts only.", "",
             f"- `{sample_path}` SHA-256: `{sample_sha256}`",
             f"- Capture: `{inputs['capture']['folder']}`. Filter: `{inputs['variant']['path']}`. "
             f"Seen list: `{inputs['seen']['path']}`.",
             f"- Seed: `{sample['seed']}`. Fallback for a short keep pool: `{sample['fallback']}`.",
             f"- Postings in the capture: {counts['records']}; named in earlier work and left out: {counts['seen']}.",
             f"- Keep pool ({RULES['keep_pool']}): {counts['pools']['keep']}. Reject pool ({RULES['reject_pool']}): "
             f"{counts['pools']['reject']}.", "",
             "| Stratum | Drawn | Held-out | Development |", "|---|---|---|---|"]
    lines += [f"| {name} | {total} | {held} | {development} |" for name, total, held, development in rows]
    lines += ["", f"Keeps wanted: {sample['keeps']}; short by {short['keep']}, of which {short['filled']} filled from "
                  f"the reject pool and {short['unfilled']} not filled. Rejects wanted: {sample['rejects']}; "
                  f"short by {short['reject']}."]
    return "\n".join(lines) + "\n"
