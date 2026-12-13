"""Which captured postings have been seen before (DESIGN.md 5.2, 'Exposure rule'; plan Task 5).

A posting counts as seen if its key appears in a document meant to be read (a .md, .html or .tsv
file) in the JS3 (ae850602), JS4 (75a49e4a) or JS5 (41098bdf) folders. Machine records that list
every captured posting (.json, .jsonl, traces) do not count, or every posting would be seen. Seen
postings are left out of the sample (fineprint/sample.py).

  python3 -B -m fineprint exposure --capture runs/ID \\
      --folder js3=PATH --commit js3=ae850602 --folder js4=PATH --commit js4=75a49e4a \\
      --folder js5=PATH --commit js5=41098bdf --out eval/seen-keys.json

Each PATH is a `git archive` extraction of that folder at its pinned commit. The output records
each folder's label, commit and number of documents, never its local path.

How a key is found in a document:
- A Greenhouse key is a number and counts only as a whole number, (?<![0-9])KEY(?![0-9]): 123456789
  is not seen in 91234567890.
- An Ashby key is the posting's URL. It counts as the whole URL or as its trailing UUID (in either
  letter case, as UUIDs are).
- Claude Code's call: a Greenhouse number in a document cannot say which board it meant, so it
  marks every board's posting with that key, each listed as its own (board, key)."""

import os
import re
from pathlib import Path

SCHEMA = "fineprint-seen-keys/1"
DOCUMENT_SUFFIXES = (".md", ".html", ".tsv")
RULE = ("a posting is seen when its key appears in a .md, .html or .tsv file of a listed folder: a Greenhouse "
        "key only as a whole number, an Ashby key as its whole URL or its trailing UUID")
_NUMBER = re.compile(r"[0-9]+")
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_EVERY_UUID = re.compile(r"(?=([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}))")


def document_paths(folder):
    """[(name inside the folder, path)] for each .md, .html or .tsv file under it, in name order.
    Symbolic links are not followed."""
    folder = Path(folder)
    found = []
    for directory, _subfolders, names in os.walk(folder):
        for name in names:
            path = Path(directory) / name
            if path.suffix.lower() in DOCUMENT_SUFFIXES and not path.is_symlink():
                found.append((path.relative_to(folder).as_posix(), path))
    return sorted(found)


def _lookups(keys):
    """Greenhouse keys by number, Ashby keys by trailing UUID, and Ashby keys with no UUID tail."""
    numbers, uuids, urls = {}, {}, []
    for board, key in keys:
        ats = board.split("/", 1)[0]
        if ats == "greenhouse":
            if not _NUMBER.fullmatch(key):
                raise ValueError(f"{board} {key!r}: a Greenhouse key is a number")
            numbers.setdefault(key, []).append((board, key))
        elif ats == "ashby":
            tail = key.rstrip("/").rsplit("/", 1)[-1].lower()
            if _UUID.fullmatch(tail):
                uuids.setdefault(tail, []).append((board, key))
            else:
                urls.append((board, key))
        else:
            raise ValueError(f"{board}: there is no rule for finding its keys in documents")
    return numbers, uuids, urls


def seen(folders, keys):
    """{(board, key): ["<label>/<name>", ...]} for each of `keys` named in a document of `folders`
    ({label: folder}). Keys never named are left out."""
    numbers, uuids, urls = _lookups(keys)
    found = {}
    for label in sorted(folders):
        for name, path in document_paths(folders[label]):
            text = path.read_text(encoding="utf-8", errors="replace")
            hits = set()
            for number in set(_NUMBER.findall(text)):            # every whole number in the document
                hits.update(numbers.get(number, ()))
            if uuids:
                for uuid in set(_EVERY_UUID.findall(text.lower())):
                    hits.update(uuids.get(uuid, ()))
            hits.update(pair for pair in urls if pair[1] in text)
            for pair in hits:
                found.setdefault(pair, []).append(f"{label}/{name}")
    return {pair: sorted(found[pair]) for pair in sorted(found)}


def seen_list(capture, keys, folders, commits):
    """The document written to eval/seen-keys.json. `capture` is the capture's folder as given
    (runs/ID); `commits` maps each folder's label to the commit it was extracted from."""
    found = seen(folders, keys)
    return {"schema": SCHEMA, "rule": RULE, "capture": capture, "postings_in_capture": len(keys),
            "folders": [{"label": label, "commit": commits[label], "documents": len(document_paths(folders[label]))}
                        for label in sorted(folders)],
            "seen_count": len(found),
            "seen": [{"board": board, "key": key, "documents": names} for (board, key), names in found.items()]}


def seen_pairs(document):
    """The (board, key) pairs a seen list names."""
    return {(entry["board"], entry["key"]) for entry in document["seen"]}
