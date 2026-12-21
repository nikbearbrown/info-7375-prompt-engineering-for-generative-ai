#!/usr/bin/env python3
"""Re-check every corpus/<SID>/sources.json (standard library only).

Checks: required fields present, excerpt <= 25 words (whitespace split),
excerpt_words matches, source ids unique across the corpus, and, when
corpus_raw/<SID>/<id>.txt exists, that the whitespace-collapsed excerpt is a
substring of the raw text and page_sha256 matches it.

Added 2026-12-19 after the terms review:
- every source has a licence and a terms verdict (PERMITTED... or public domain); "not checked" fails;
- no source may come from a host whose terms ban automated access or quotation (BLOCKED_HOSTS);
- when corpus/FREEZE.json exists, every frozen file must still match its recorded SHA-256.
Exit code is non-zero on any failure.
"""
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "corpus"
RAW = ROOT / "corpus_raw"
MAX_WORDS = 25
TOP_FIELDS = ["scenario", "name", "feature", "objective", "sources"]
SRC_FIELDS = ["id", "publisher", "title", "url", "accessed", "published", "type",
              "excerpt", "excerpt_words", "page_sha256", "terms_note", "license"]
# Never fetched automatically again and never cited (Aditya, 2026-12-19): their terms ban automated access
# and/or quotation. See evidence/process-mistake-automated-fetching.md.
BLOCKED_HOSTS = {"baymard.com", "iie.org", "opendoorsdata.org"}
TYPES = {"official", "research", "review", "other"}


def collapse(s):
    return " ".join(s.split())


def main():
    failures = []
    seen_ids = {}
    files = sorted(CORPUS.glob("S*/sources.json"))
    if not files:
        print("FAIL: no corpus/S*/sources.json files found")
        return 1
    raw_present = RAW.is_dir()
    total = 0
    for f in files:
        sid = f.parent.name
        errs = []
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            failures.append(f"{sid}: cannot parse JSON: {e}")
            print(f"{sid}: FAIL (bad JSON)")
            continue
        for k in TOP_FIELDS:
            if k not in data:
                errs.append(f"missing top-level field '{k}'")
        if data.get("scenario") != sid:
            errs.append(f"scenario field {data.get('scenario')!r} != folder {sid}")
        sources = data.get("sources") or []
        raw_checked = 0
        for s in sources:
            sid_ = s.get("id", "?")
            for k in SRC_FIELDS:
                if k not in s:
                    errs.append(f"{sid_}: missing field '{k}'")
            if s.get("type") not in TYPES:
                errs.append(f"{sid_}: bad type {s.get('type')!r}")
            if not str(sid_).startswith(sid + "-"):
                errs.append(f"{sid_}: id does not start with {sid}-")
            if sid_ in seen_ids:
                errs.append(f"{sid_}: duplicate id (also in {seen_ids[sid_]})")
            seen_ids[sid_] = sid
            note = str(s.get("terms_note", "")).strip()
            if not (note.upper().startswith("PERMITTED") or "public domain" in note.lower()):
                errs.append(f"{sid_}: terms not verified as permitted ({note[:40]!r})")
            if not str(s.get("license", "")).strip():
                errs.append(f"{sid_}: no licence recorded")
            host = (urlparse(s.get("url", "")).hostname or "").lower()
            if any(host == h or host.endswith("." + h) for h in BLOCKED_HOSTS):
                errs.append(f"{sid_}: blocked host {host}")
            ex = collapse(s.get("excerpt", ""))
            n = len(ex.split())
            if n == 0 or n > MAX_WORDS:
                errs.append(f"{sid_}: excerpt has {n} words (limit {MAX_WORDS})")
            if s.get("excerpt_words") != n:
                errs.append(f"{sid_}: excerpt_words {s.get('excerpt_words')} != {n}")
            if raw_present:
                rp = RAW / sid / f"{sid_}.txt"
                if not rp.exists():
                    errs.append(f"{sid_}: raw file missing ({rp.relative_to(ROOT)})")
                else:
                    raw = rp.read_text(encoding="utf-8")
                    if hashlib.sha256(raw.encode("utf-8")).hexdigest() != s.get("page_sha256"):
                        errs.append(f"{sid_}: page_sha256 mismatch")
                    if ex not in collapse(raw):
                        errs.append(f"{sid_}: excerpt not found in raw text")
                    raw_checked += 1
        total += len(sources)
        status = "OK" if not errs else "FAIL"
        raw_note = f", raw-verified {raw_checked}" if raw_present else ", raw not present (skipped)"
        print(f"{sid}: {status} - {len(sources)} sources{raw_note}")
        for e in errs:
            print(f"    - {e}")
        failures.extend(f"{sid}: {e}" for e in errs)
    freeze = CORPUS / "FREEZE.json"
    if freeze.exists():
        rec = json.loads(freeze.read_text(encoding="utf-8"))
        bad = [rel for rel, h in rec["files"].items()
               if not (ROOT / rel).exists() or hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h]
        print(f"FREEZE ({rec['frozen_at']}): {'all ' + str(len(rec['files'])) + ' frozen files match' if not bad else 'CHANGED: ' + ', '.join(bad)}")
        failures.extend(f"frozen file changed: {b}" for b in bad)
    print(f"TOTAL: {len(files)} scenarios, {total} sources, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
