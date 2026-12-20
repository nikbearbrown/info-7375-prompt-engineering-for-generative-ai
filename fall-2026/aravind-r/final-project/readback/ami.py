"""Convert the read-only AMI case study snapshot (_source/) into Readback's generic input format.

Copied files are byte-identical to their source. Derived files (items.jsonl, policy.json,
split.json, PROVENANCE.json) are generated deterministically: running this twice gives the
same bytes. Nothing under the source folder is ever written. An existing output file whose
bytes differ from what would be written is refused, never overwritten.

Output layout (relative to --out):
  rubric-v0.md                      copy of constructed/rubric-v0.md
  constructed/recap-prd.md          copy
  constructed/recap-system-prompt.md copy
  meetings/README.md                copy of data/sample/README.md (AMI licence + attribution)
  meetings/selection.csv            copy
  meetings/<id>/transcript.txt      copy
  meetings/<id>/summary.txt         copy
  recaps/<id>.json                  copy of outputs/feature-run/<id>.json
  items.jsonl                       derived: one item per recap
  policy.json                       derived: which clause's judge may read which context
  split.json                        derived: dev / held-out split, as fixed in CLAUDE.md
  PROVENANCE.json                   derived: source path + SHA-256 of every file above
"""
import hashlib
import json
from pathlib import Path

DEV = ["ES2010b", "ES2007a", "IS1003c", "IS1005c"]
HELDOUT = ["ES2006d", "ES2008c", "ES2011b", "ES2013d", "IS1004d", "IS1009d"]

# Only the C1 judge may see summary.txt (the AMI human DECISIONS list).
POLICY = {
    "contexts": {
        "output": "the item's output (the recap)",
        "transcript": "the meeting transcript",
        "summary": "the AMI human summary (DECISIONS reference)",
    },
    "default": ["output"],
    "clauses": {
        "C1": ["output", "summary"],
        "C2": ["output", "transcript"],
        "C3": ["output", "transcript"],
        "C4": ["output", "transcript"],
        "C5": ["output"],
    },
}


class ConvertError(Exception):
    pass


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def dump_json(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _plan(src):
    """Return (copies, meetings): copies is a list of (dest_rel, source_rel)."""
    meetings = sorted(DEV + HELDOUT)
    if len(set(meetings)) != len(meetings):
        raise ConvertError("a meeting appears in both dev and held-out")
    copies = [
        ("rubric-v0.md", "constructed/rubric-v0.md"),
        ("constructed/recap-prd.md", "constructed/recap-prd.md"),
        ("constructed/recap-system-prompt.md", "constructed/recap-system-prompt.md"),
        ("meetings/README.md", "data/sample/README.md"),
        ("meetings/selection.csv", "data/sample/selection.csv"),
    ]
    for m in meetings:
        copies.append((f"meetings/{m}/transcript.txt", f"data/sample/{m}/transcript.txt"))
        copies.append((f"meetings/{m}/summary.txt", f"data/sample/{m}/summary.txt"))
        copies.append((f"recaps/{m}.json", f"outputs/feature-run/{m}.json"))
    found = sorted(p.stem for p in (src / "outputs" / "feature-run").glob("*.json"))
    if found != meetings:
        raise ConvertError(f"recaps in source {found} do not match the split {meetings}")
    return copies, meetings


def _items(src, meetings):
    lines = []
    for m in meetings:
        raw = (src / "outputs" / "feature-run" / f"{m}.json").read_bytes()
        rec = json.loads(raw)
        if rec.get("meeting") != m:
            raise ConvertError(f"recaps/{m}.json says meeting={rec.get('meeting')!r}")
        if rec.get("is_error") or not rec.get("recap"):
            raise ConvertError(f"recaps/{m}.json has no usable recap")
        item = {
            "id": m,
            "output": rec["recap"],
            "context": {
                "transcript": f"meetings/{m}/transcript.txt",
                "summary": f"meetings/{m}/summary.txt",
            },
            "provenance": {
                "source": f"recaps/{m}.json",
                "source_sha256": sha256_bytes(raw),
                "field": "recap",
                "models_reported": rec.get("models_reported"),
                "run_started_utc": rec.get("run_started_utc"),
            },
        }
        lines.append(json.dumps(item, ensure_ascii=False, sort_keys=True))
    return ("\n".join(lines) + "\n").encode("utf-8")


def convert(source, out):
    src = Path(source).resolve()
    dst = Path(out).resolve()
    if not src.is_dir():
        raise ConvertError(f"source {src} is not a folder")
    if dst == src or src in dst.parents or dst in src.parents:
        raise ConvertError("output folder must not overlap the read-only source folder")

    copies, meetings = _plan(src)
    files = {}  # dest_rel -> (bytes, provenance entry)
    for dest_rel, src_rel in copies:
        data = (src / src_rel).read_bytes()
        files[dest_rel] = (data, {
            "kind": "copy",
            "source": f"_source/{src_rel}",
            "source_sha256": sha256_bytes(data),
        })

    derived = {
        "items.jsonl": (_items(src, meetings), [f"recaps/{m}.json" for m in meetings]),
        "policy.json": (dump_json(POLICY), ["CLAUDE.md (AMI rule: only the C1 judge sees summary.txt)"]),
        "split.json": (dump_json({"dev": DEV, "heldout": HELDOUT}), ["CLAUDE.md (Split)"]),
    }
    for rel, (data, from_) in derived.items():
        files[rel] = (data, {"kind": "derived", "derived_from": from_})

    prov = {
        "generated_by": "python3 -m readback convert-ami",
        "source_root": "_source (read-only snapshot)",
        "licence_note": "AMI Meeting Corpus, CC BY 4.0; see meetings/README.md",
        "files": {},
    }
    for rel in sorted(files):
        data, entry = files[rel]
        entry = dict(entry)
        entry["sha256"] = sha256_bytes(data)
        entry["bytes"] = len(data)
        prov["files"][rel] = entry
    files["PROVENANCE.json"] = (dump_json(prov), None)

    # Refuse before writing anything if an existing file would change.
    for rel, (data, _) in files.items():
        p = dst / rel
        if p.exists() and p.read_bytes() != data:
            raise ConvertError(f"{p} exists with different content; not overwriting")

    written = []
    for rel in sorted(files):
        data = files[rel][0]
        p = dst / rel
        if p.exists():
            written.append((rel, "unchanged"))
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        written.append((rel, "wrote"))
    return written
