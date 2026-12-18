"""The seeded, stratified draw (EVALUATION-DESIGN.md sections 3.2-3.4). Run ONCE, by Yash, before any labeling.

NEW, written by Claude Code on 2026-12-17. Claude Code tested it on SYNTHETIC pools only and did not run the real
draw, so it has not seen which postings were drawn or the sealed key map.

    python3 -B evaluation/draw_sample.py

The seed and sizes are Yash's selected values (section 3.2): seed 20261214; held-out S1/S2/S3 = 8/16/6; 10 new
development postings from S2. They are constants, not arguments, so the draw cannot be repeated with another seed.

What it writes, all create-only. If any of these files exists, it writes nothing:
  evaluation/heldout/blind_cases.json      the 30 held-out cases, blind fields only (committed with the draw)
  evaluation/dev/blind_cases.json          the 10 new development cases, blind fields only (committed)
  <sealed>/heldout-key_map.json            case ID -> posting key, stratum and raw evidence: SEALED
  evaluation/heldout/key_map.sha256        its SHA-256 (committed with the draw)
  <sealed>/dev-key_map.json                the same for the development cases (see "Claude Code's default" below)
  evaluation/dev/key_map.sha256            its SHA-256
<sealed> is ~/info7375-final-sealed/ (section 3.3). The draw refuses a sealed folder inside the git repository.
It prints counts and SHA-256 values only: no key, title or text.

The procedure (section 3.2, "a seeded random sample, using Python's random.Random(seed) over the keys sorted as
text"; the details below are Claude Code's implementation, fixed before the draw):
  1. rng = random.Random(20261214). Each stratum's keys are sorted as text.
  2. S1: all of its keys go to the held-out set (8 of 8).
  3. S2: rng.sample(S2, 26). The first 16 are held-out, the other 10 are development.
  4. S3: rng.sample(S3, 6), all held-out.
  5. The 30 held-out keys are shuffled with rng.shuffle and numbered B-01 to B-30, mixing the strata. The 10
     development keys are shuffled the same way and numbered D-01 to D-10.
Blind fields (section 3.4): case ID, title, company, locations, the URL as text, and the full text from
review_card.to_plain_text() (the review cards' conversion function). Never: the posting key, the stratum, the
JS5 outcome, score, category, reasons or evidence.

Claude Code's default, for Yash to keep or change: section 3.3 seals the held-out key map only. The development
key map is written to the sealed folder too, with its SHA-256 committed, so the development cases are also
labeled blind (step 2). It can be committed openly once the development labels are committed.

What the seal proves, and what it does not (see also section 3.3): the draw is deterministic from public files and
a public seed, and each blind case shows its URL, which contains the posting ID. So the seal proves that the key
map did not change; it does not keep the mapping secret from someone who looks for it. Blind labeling depends on
not looking (section 3.4, "What the tool cannot prevent").
"""
import hashlib
import json
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import build_pool as POOL        # noqa: E402
import review_card as CARD       # noqa: E402

SEED = 20261214
HELDOUT = {"S1": 8, "S2": 16, "S3": 6}
DEV = {"S2": 10}
SEALED_DIR = Path("~/info7375-final-sealed").expanduser()
DATA_LABEL = ("REAL public postings from the Anthropic (Greenhouse) and OpenAI (Ashby) boards, observed by the JS5 "
              "live run on 2026-12-12. Blind fields only. The held-out sample is ENRICHED (EVALUATION-DESIGN.md "
              "section 3.2): it does not represent the natural distribution of jobs.")


class DrawError(Exception):
    pass


def canonical(obj):
    return (json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def draw(pool, seed=SEED, heldout=HELDOUT, dev=DEV):
    """Pure: the pool (from build_pool) -> {"heldout": [(case_id, key)], "dev": [(case_id, key)]}."""
    strata = {s: sorted(k for k, v in pool.items() if v["stratum"] == s) for s in ("S1", "S2", "S3")}
    if len(strata["S1"]) != heldout["S1"]:
        raise DrawError(f"S1 has {len(strata['S1'])} postings; the design puts all {heldout['S1']} in the held-out set")
    need2 = heldout["S2"] + dev["S2"]
    if len(strata["S2"]) < need2 or len(strata["S3"]) < heldout["S3"]:
        raise DrawError("a stratum is smaller than its sample")
    rng = random.Random(seed)
    s2 = rng.sample(strata["S2"], need2)
    held = strata["S1"] + s2[:heldout["S2"]] + rng.sample(strata["S3"], heldout["S3"])
    devs = s2[heldout["S2"]:]
    rng.shuffle(held)
    rng.shuffle(devs)
    return {"heldout": [(f"B-{i:02d}", k) for i, k in enumerate(held, 1)],
            "dev": [(f"D-{i:02d}", k) for i, k in enumerate(devs, 1)]}


def blind_case(case_id, entry):
    fields = CARD.posting_fields(entry["job"], entry["board"])
    return {"case_id": case_id, "title": fields["title"], "company": fields["company"],
            "locations": fields["locations"], "url": fields["url"],
            "text": CARD.to_plain_text(entry["job"], entry["board"])}


def documents(pool, drawn, seed=SEED):
    """{set: (blind document, key-map document)}."""
    sources = sorted({(v["evidence"]["raw_file"], v["evidence"]["raw_sha256"]) for v in pool.values()})
    out = {}
    for name, pairs in drawn.items():
        blind = {"record": "blind_cases", "set": name, "count": len(pairs), "data_label": DATA_LABEL,
                 "labels_allowed": ["keep", "drop", "needs_advice"],
                 "sources": [{"raw_file": r, "raw_sha256": s} for r, s in sources],
                 "cases": [blind_case(cid, pool[k]) for cid, k in pairs]}
        keymap = {"record": "key_map", "set": name, "seed": seed, "procedure": "evaluation/draw_sample.py",
                  "cases": [{"case_id": cid, "key": k, "stratum": pool[k]["stratum"], **pool[k]["evidence"]}
                            for cid, k in pairs]}
        out[name] = (blind, keymap)
    return out


def inside_repository(path):
    """True if `path` is inside a git work tree (found by looking for .git in it and its parents)."""
    p = Path(path).resolve()
    return any((q / ".git").exists() for q in [p, *p.parents])


def write_all(docs, evaluation_dir=HERE, sealed_dir=SEALED_DIR):
    """Create-only: checks every target first, then writes. Returns {relative name: SHA-256}."""
    evaluation_dir, sealed_dir = Path(evaluation_dir), Path(sealed_dir)
    if inside_repository(sealed_dir):
        raise DrawError(f"the sealed folder {sealed_dir.name}/ is inside a git repository; it must be outside (3.3)")
    targets = {}
    for name, (blind, keymap) in docs.items():
        km = canonical(keymap)
        targets[evaluation_dir / name / "blind_cases.json"] = canonical(blind)
        targets[sealed_dir / f"{name}-key_map.json"] = km
        targets[evaluation_dir / name / "key_map.sha256"] = \
            f"{hashlib.sha256(km).hexdigest()}  {name}-key_map.json\n".encode("utf-8")
    existing = [p.name for p in targets if p.exists()]
    if existing:
        raise DrawError(f"already drawn: {', '.join(existing)} exist. The draw runs once; nothing was written.")
    sealed_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    report = {}
    for path, data in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "xb") as f:
            f.write(data)
        where = "<sealed>/" if path.parent == sealed_dir else "evaluation/"
        report[where + str(path.relative_to(sealed_dir if where == "<sealed>/" else evaluation_dir))] = \
            hashlib.sha256(data).hexdigest()
    return report


def main():
    print("Before this draw, EVALUATION-DESIGN.md section 2 requires you to confirm that you have not reviewed or "
          "labeled any of the 532 pool postings.")
    try:
        pool, counts = POOL.build()
        if counts != POOL.EXPECTED:
            raise DrawError(f"the pool differs from the design: {counts}")
        drawn = draw(pool)
        report = write_all(documents(pool, drawn))
    except (OSError, ValueError, KeyError, POOL.PoolError, DrawError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    print(f"drawn with seed {SEED}: held-out {len(drawn['heldout'])}, development {len(drawn['dev'])}")
    for name, sha in sorted(report.items()):
        print(f"  {sha}  {name}")
    print("Next: commit evaluation/heldout/ and evaluation/dev/ (blind cases and .sha256 files only). "
          "The key maps stay in the sealed folder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
