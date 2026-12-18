#!/usr/bin/env python3
"""Generate DayThread training and development data deterministically from data/templates.py.

Usage (from final-project/):  python3 -B -m data.generate
Writes data/train.jsonl, data/dev.jsonl, data/challenges.jsonl, data/dev_review.jsonl and
data/MANIFEST.json. Same seed and templates -> byte-identical files.

Split protocol (worksheet D5, before paraphrasing): scenario families AND templates are split
first, so development rows use families and templates that never appear in training. Rows that
match an exclusion corpus exactly (after normalization) or contain an excluded phrase are skipped
here; data/check_leakage.py re-checks and lists near-duplicates for Aditya.

Standard library only. Written by Claude (Opus 5.5), 2026-12-17.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import random
import re
import string
from pathlib import Path

from data import templates as TP
from data.exclusions import excluded_phrase, load_exclusion_corpora
from data.textutil import normalize

SEED = 7375
CONCERNS = ["fall", "medication", "confusion", "not_eating"]
CASES = ["true_concern", "unfamiliar_wording", "negation", "other_person", "near_match", "hard_negative"]
POSITIVE = {"true_concern", "unfamiliar_wording"}
PER_FAMILY = {"true_concern": 12, "unfamiliar_wording": 8, "negation": 5, "other_person": 5,
              "near_match": 5, "hard_negative": 5}          # 40 rows, the held-out proportions
DEV_FAMILIES = 2                                             # of 10 per concern
DEV_TEMPLATES = 2                                            # per concern x case cell
HERE = Path(__file__).resolve().parent
GENERATED_BY = "data/generate.py (seed 7375) from data/templates.py, authored by Claude (Opus 5.5)"


def slots_of(template: str) -> list[str]:
    return [f for _, f, _, _ in string.Formatter().parse(template) if f]


def finish(sentence: str) -> str:
    s = re.sub(r"\s+", " ", sentence).strip()
    s = s.replace(" ,", ",").replace(" ;", ";").replace(" .", ".")
    s = s[0].upper() + s[1:]
    return s if s[-1] in ".!?" else s + "."


def expand(template: str, family: dict) -> list[str]:
    choices = {"open": TP.OPENERS, "t": TP.RECENT, "tp": TP.RECENT_POSS, "s": TP.SPANS, "mt": TP.MEAL_TIMES,
               "h": TP.REMOTE}
    used = slots_of(template)
    axes, names = [], []
    if any(u in used for u in ("o", "op", "oo", "os")):
        axes.append(TP.OTHERS)
        names.append("other")
    for u in dict.fromkeys(used):
        if u in choices:
            axes.append(choices[u])
            names.append(u)
    out = []
    for combo in itertools.product(*axes) if axes else [()]:
        values = dict(family)
        for name, value in zip(names, combo):
            if name == "other":
                values.update(o=value[0], op=value[1], oo=value[2], os=value[3])
            else:
                values[name] = value
        out.append(finish(template.format(**values)))
    return out


def family_id(concern: str, family: dict) -> str:
    key = family.get("p") or family.get("m") or family.get("loc") or f"{family['meal']}_{family['food']}"
    return "tr_" + concern + "_" + re.sub(r"[^a-z0-9]+", "_", key.lower()).strip("_")


def main() -> int:
    rng = random.Random(SEED)
    exclusion = load_exclusion_corpora()
    excluded_norm = {normalize(t) for corpus in exclusion.values() for _, t in corpus}
    seen: set[str] = set()
    rows = {"train": [], "dev": []}
    split_of_family, split_of_template, shortfalls, skipped = {}, {}, [], 0
    for concern in CONCERNS:
        fam_order = list(range(len(TP.FAMILIES[concern])))
        rng.shuffle(fam_order)
        dev_fams = set(fam_order[:DEV_FAMILIES])
        tmpl_split = {}
        for case in CASES:
            order = list(range(len(TP.T[concern][case])))
            rng.shuffle(order)
            tmpl_split[case] = {"dev": sorted(order[:DEV_TEMPLATES]), "train": sorted(order[DEV_TEMPLATES:])}
            for split in ("train", "dev"):
                for i in tmpl_split[case][split]:
                    split_of_template[f"{concern}.{case}.{i:02d}"] = split
        for fi, family in enumerate(TP.FAMILIES[concern]):
            split = "dev" if fi in dev_fams else "train"
            fid = family_id(concern, family)
            split_of_family[fid] = split
            for case in CASES:
                pools = []
                for i in tmpl_split[case][split]:
                    cands = expand(TP.T[concern][case][i], family)
                    rng.shuffle(cands)
                    pools.append((f"{concern}.{case}.{i:02d}", cands))
                need, picked = PER_FAMILY[case], 0
                while picked < need and any(c for _, c in pools):
                    for tid, cands in pools:
                        while cands and picked < need:
                            text = cands.pop()
                            norm = normalize(text)
                            if norm in seen:
                                continue
                            if norm in excluded_norm or excluded_phrase(text):
                                skipped += 1
                                continue
                            seen.add(norm)
                            positive = case in POSITIVE
                            rows[split].append({
                                "text": text, "speaker": "client", "label": 1 if positive else 0,
                                "concern_type": concern if positive else "none",
                                "topic": concern, "case_type": case, "family": fid,
                                "template": tid, "split": split})
                            picked += 1
                            break
                if picked < need:
                    shortfalls.append(f"{fid}/{case}: {picked}/{need}")
    for split, prefix in (("train", "TR"), ("dev", "DV")):
        for n, row in enumerate(rows[split], 1):
            row["id"] = f"{prefix}-{n:04d}"
    challenges = [{"id": cid, "text": text, "speaker": "client", "label": label, "concern_type": ct,
                   "case_type": case, "challenge": phrase}
                  for cid, text, label, ct, case, phrase in TP.CHALLENGES]
    review = [{"id": f"RV-{n:02d}", "text": text, "speaker": "client", "label": None,
               "topic": topic, "review_reason": reason}
              for n, (topic, reason, text) in enumerate(TP.HEDGES, 1)]
    files = {"train.jsonl": rows["train"], "dev.jsonl": rows["dev"],
             "challenges.jsonl": challenges, "dev_review.jsonl": review}
    order = ["id", "text", "speaker", "label", "concern_type", "topic", "case_type", "family",
             "template", "split", "challenge", "review_reason"]
    manifest = {"generated_by": GENERATED_BY, "seed": SEED, "command": "python3 -B -m data.generate",
                "per_family": PER_FAMILY, "families": split_of_family, "templates": split_of_template,
                "skipped_by_exclusion": skipped, "shortfalls": shortfalls, "files": {}}
    for name, data in files.items():
        text = "".join(json.dumps({k: r[k] for k in order if k in r}, ensure_ascii=False) + "\n"
                       for r in data)
        (HERE / name).write_text(text, encoding="utf-8")
        manifest["files"][name] = {"rows": len(data),
                                   "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}
    (HERE / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                        encoding="utf-8")
    print(json.dumps({k: v["rows"] for k, v in manifest["files"].items()}),
          f"skipped={skipped} shortfalls={len(shortfalls)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
