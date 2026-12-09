"""Per-posting evidence and checks (APPROVAL.md §2 "What gets checked for each posting").

For one posting the gate reads, read-only:
- the saved board response (raw) that holds its text, with its observation time (from the
  sibling meta.json written by the JS4 transport, or a stated time and basis from config);
- the latest recorded status from the status store (JS4 memory format) and that record's
  evidence file;
and runs: identity, status, eligibility (frozen filter, G1-G4 and score), location-field
conflict, the independent sponsorship check, G5 for comparison only, and dated observation
times. Every result goes into the fingerprinted posting record; failures become reasons.
Clock-dependent checks (future observation time) are in clock_reasons(), not in the record.
"""

import json
import os
import stat
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, urlsplit

from agent import filter as frozen_filter
from agent.postings import normalize_ashby, normalize_greenhouse
from checks import sponsorship_check

from . import canonical
from .clock import parse_utc
from .decision import reason
from .location import location_check

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
NORMALIZERS = {"greenhouse": normalize_greenhouse, "ashby": normalize_ashby}


def posting_key(provider: str, board: str, posting_id) -> str:
    return f"{provider}/{board}/{posting_id}"


class SourceCache:
    """Reads each evidence file once per build, refusing symlinks and absolute paths."""

    def __init__(self, root):
        self.root = Path(root)
        self._bytes, self._json = {}, {}

    def resolve(self, rel) -> Path:
        if not isinstance(rel, str) or not rel or PurePosixPath(rel).is_absolute() or "\\" in rel:
            raise FileNotFoundError(f"evidence path {rel!r} must be a relative POSIX path")
        return self.root / rel

    def read(self, rel) -> bytes:
        if rel not in self._bytes:
            path = self.resolve(rel)
            try:
                st = os.lstat(path)
            except OSError:  # report the relative path only (REGISTER.md: no local paths)
                raise FileNotFoundError(f"{rel} not found") from None
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
                raise FileNotFoundError(f"evidence {rel} is a symlink or not a regular file")
            fd = os.open(path, os.O_RDONLY | _O_NOFOLLOW)
            with os.fdopen(fd, "rb") as handle:
                self._bytes[rel] = handle.read()
        return self._bytes[rel]

    def sha(self, rel) -> str:
        return canonical.sha256_hex(self.read(rel))

    def json(self, rel):
        if rel not in self._json:
            self._json[rel] = json.loads(self.read(rel))
        return self._json[rel]


def _url_identity(provider: str, board: str, posting_id: str, url, hosts) -> tuple[bool, str]:
    if not isinstance(url, str):
        return False, "posting URL missing"
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in hosts:
        return False, f"URL host {parts.hostname!r} is not an allowed host for {provider}/{board} {hosts}"
    if provider == "greenhouse":
        ids = parse_qs(parts.query).get("gh_jid", [])
        ok = ids == [posting_id] or parts.path.rstrip("/").endswith(f"/{posting_id}")
        return ok, "gh_jid matches the posting ID" if ok else f"URL {url!r} does not carry ID {posting_id}"
    segments = [s for s in parts.path.split("/") if s]
    ok = len(segments) >= 2 and segments[0] == board and segments[1] == posting_id
    return ok, "URL path is /<board>/<id>" if ok else f"URL {url!r} is not /{board}/{posting_id}"


def _source_identity(text_src: dict, meta, provider: str, board: str) -> tuple[bool, str]:
    """The saved response must be declared as this provider/board listing."""
    if meta is not None:
        target = meta.get("target")
        ok = target == f"listing {provider}/{board}" and meta.get("status") == 200 and meta.get("kind") == "response"
        return ok, f"meta target {target!r}, HTTP {meta.get('status')}"
    parts = PurePosixPath(text_src["raw"]).parts
    ok = len(parts) >= 3 and parts[-3:-1] == (provider, board)
    return ok, f"raw path folders {parts[-3:-1]!r}"


def _status_record(store: dict, key: str):
    entry = store.get("postings", {}).get(key)
    if not isinstance(entry, dict):
        return None, None
    candidates = []
    if isinstance(entry.get("status"), dict):
        candidates.append(entry["status"])
    for h in entry.get("history") or []:
        if isinstance(h, dict) and h.get("field") == "status":
            candidates.append({k: v for k, v in h.items() if k != "field"})

    def when(rec):
        try:
            return parse_utc(rec.get("observed_at"))
        except ValueError:
            return None

    dated = [c for c in candidates if when(c) is not None]
    latest = max(dated, key=when) if dated else (candidates[0] if candidates else None)
    return entry, latest


def check_posting(cache: SourceCache, spec: dict, persona: dict, config: dict) -> tuple[dict, list[dict], dict | None]:
    """(posting record for the fingerprint, reasons, normalized posting or None).
    Never raises for missing evidence."""
    provider, board = spec.get("provider"), spec.get("board")
    posting_id = str(spec.get("id"))
    key = posting_key(provider, board, posting_id)
    reasons = []
    record = {"provider": provider, "board": board, "id": posting_id, "key": key}
    board_label = f"{provider}/{board}"
    if board_label not in config["allowed_boards"]:
        reasons.append(reason("board_out_of_scope", f"{board_label} is not an allowed board", posting=key))
        return record, reasons, None

    # ---- text source ----
    text_src = spec.get("text") or {}
    raw_rel = text_src.get("raw")
    source = {"path": raw_rel}
    try:
        raw_bytes = cache.read(raw_rel)
        source["sha256"] = canonical.sha256_hex(raw_bytes)
    except (FileNotFoundError, OSError) as err:
        reasons.append(reason("source_unavailable", f"saved response unavailable: {err}", posting=key))
        record["text_source"] = source
        return record, reasons, None
    meta = None
    if text_src.get("meta"):
        try:
            meta = cache.json(text_src["meta"])
            source["meta_path"] = text_src["meta"]
            source["meta_sha256"] = cache.sha(text_src["meta"])
            source["observed_at"] = meta.get("observed_at")
            source["observed_at_basis"] = "observed_at in the transport meta.json written at fetch time"
        except (FileNotFoundError, OSError, ValueError) as err:
            reasons.append(reason("source_unavailable", f"meta.json unavailable: {err}", posting=key))
    else:
        source["observed_at"] = text_src.get("observed_at")
        source["observed_at_basis"] = text_src.get("observed_at_basis")
    try:
        parse_utc(source.get("observed_at"))
    except ValueError:
        reasons.append(reason("observation_time_invalid",
                              f"text observation time {source.get('observed_at')!r} is missing or not UTC", posting=key))
    record["text_source"] = source

    try:
        data = cache.json(raw_rel)
        jobs = [j for j in data.get("jobs", []) if str(j.get("id")) == posting_id]
    except ValueError as err:
        reasons.append(reason("source_unavailable", f"saved response is not JSON: {err}", posting=key))
        return record, reasons, None
    if len(jobs) != 1:
        reasons.append(reason("identity_mismatch", f"{len(jobs)} jobs with ID {posting_id} in {raw_rel}", posting=key))
        return record, reasons, None
    job = jobs[0]
    posting = NORMALIZERS[provider](board_label, job, with_blocks=True)
    record.update({"title": posting["title"], "locations": posting["locations"], "date": posting["date"],
                   "url": posting["url"]})

    # ---- identity ----
    src_ok, src_why = _source_identity(text_src, meta, provider, board)
    url_ok, url_why = _url_identity(provider, board, posting_id, posting["url"],
                                    config["allowed_url_hosts"].get(board_label, []))
    record["identity"] = {"source": {"ok": src_ok, "detail": src_why}, "url": {"ok": url_ok, "detail": url_why}}
    if not src_ok:
        reasons.append(reason("identity_mismatch", f"saved response is not declared as {board_label}: {src_why}", posting=key))
    if not url_ok:
        code = "url_out_of_scope" if "host" in url_why else "identity_mismatch"
        reasons.append(reason(code, url_why, posting=key))

    # ---- status (latest relevant recorded evidence) ----
    store_spec = spec.get("status_store") or {}
    status = {"store_path": store_spec.get("path")}
    try:
        store = cache.json(store_spec.get("path"))
        entry, latest = _status_record(store, key)
    except (FileNotFoundError, OSError, ValueError) as err:
        store, entry, latest = None, None, None
        reasons.append(reason("source_unavailable", f"status store unavailable: {err}", posting=key))
    if store is not None and latest is None:
        reasons.append(reason("status_missing", f"no recorded status for {key}", posting=key))
    if latest is not None:
        status.update({"value": latest.get("value"), "observed_at": latest.get("observed_at"),
                       "source": latest.get("source"), "note": latest.get("note"),
                       "evidence_path": latest.get("evidence"), "record_sha256": canonical.fingerprint(entry)})
        found = None
        ev_path = latest.get("evidence") or ""
        for rule in store_spec.get("evidence_bases") or []:
            if not ev_path.startswith(rule["prefix"]):
                continue
            candidate = rule["base"] + ev_path[len(rule["prefix"]):]
            try:
                status["evidence_sha256"] = cache.sha(candidate)
                found = candidate
                break
            except (FileNotFoundError, OSError):
                continue
        status["evidence_resolved"] = found
        if found is None:
            reasons.append(reason("source_unavailable", f"status evidence {latest.get('evidence')!r} not found", posting=key))
        try:
            parse_utc(latest.get("observed_at"))
        except ValueError:
            reasons.append(reason("observation_time_invalid",
                                  f"status observation time {latest.get('observed_at')!r} is missing or not UTC", posting=key))
        value = latest.get("value")
        board_listing = (store.get("boards", {}).get(board_label, {}).get("last_listing", {}) or {}).get("value")
        status["board_listing"] = board_listing
        if value == "gone":
            reasons.append(reason("status_gone", f"confirmed gone: {latest.get('note')} ({latest.get('source')}, "
                                  f"{latest.get('observed_at')})", posting=key,
                                  evidence={"path": found, "sha256": status.get("evidence_sha256")}))
        elif value == "unknown":
            reasons.append(reason("status_unknown", f"status unknown: {latest.get('note')} ({latest.get('source')}, "
                                  f"{latest.get('observed_at')})", posting=key,
                                  evidence={"path": found, "sha256": status.get("evidence_sha256")}))
        elif value == "live":
            src = str(latest.get("source") or "")
            if src.startswith("listing:") and board_listing != "accepted":
                reasons.append(reason("status_unknown", f"live only by a listing whose acceptance is {board_listing!r}", posting=key))
            elif not (src.startswith("listing:") or src.startswith("lookup:")):
                reasons.append(reason("status_unknown", f"live by an unrecognized source {src!r}", posting=key))
        else:
            reasons.append(reason("status_missing", f"status value {value!r} is not live/unknown/gone", posting=key))
    record["status"] = status

    # ---- eligibility: the frozen filter ----
    result = frozen_filter.evaluate(posting, persona, frozen_filter.RULE_MODES[config["filter_mode"]])
    gates = {g: {"result": result["gates"][g]["result"], "detail": result["gates"][g]["detail"],
                 "matched": result["gates"][g]["matched"]} for g in frozen_filter.GATES}
    record["filter"] = {"mode": config["filter_mode"], "overall_verdict": result["verdict"], "gates": gates,
                        "score": None if result["score"] is None else result["score"]["total"],
                        "text_status": result["text_status"]}

    # ---- location fields ----
    loc = location_check(provider, job, gates["G3"]["result"])
    record["location_check"] = loc
    if loc["outcome"] in ("DISAGREE", "UNRESOLVED-CONFLICT"):
        reasons.append(reason("location_conflict", f"location fields disagree: G3 {gates['G3']['result']} on "
                              f"{posting['locations']!r} but {loc['field']} = {loc['value']!r}", posting=key,
                              evidence=loc))
    for g in ("G1", "G2", "G3", "G4"):
        r = gates[g]["result"]
        if g == "G3" and loc["outcome"] in ("DISAGREE", "UNRESOLVED-CONFLICT"):
            continue  # Choice: a contested G3 result is escalated, not treated as a settled fail/pass
        if r == "fail":
            reasons.append(reason("eligibility_fail", f"{g} fail: {gates[g]['detail']}", posting=key))
        elif r == "unknown":
            reasons.append(reason("eligibility_unknown", f"{g} unknown: {gates[g]['detail']}", posting=key))
    if all(gates[g]["result"] == "pass" for g in ("G1", "G2", "G3", "G4")) and result["text_status"] == "ok":
        total = frozen_filter.score(posting["text"], persona["skills"], frozen_filter.RULE_MODES[config["filter_mode"]])["total"]
        record["filter"]["score"] = total
        if total < frozen_filter.KEEP_THRESHOLD:
            reasons.append(reason("eligibility_fail", f"score {total} below keep threshold {frozen_filter.KEEP_THRESHOLD}", posting=key))

    # ---- sponsorship: independent check, G5 only compared ----
    check = sponsorship_check.assess_text(posting["text"], posting.get("blocks"))
    g5 = gates["G5"]["result"]
    comparison = sponsorship_check.compare_with_g5(check["assessment"], g5)
    record["sponsorship"] = {"assessment": check["assessment"], "quote": check["quote"], "offset": check["offset"],
                             "label": check["label"], "why": check["why"],
                             "sentences": check["sentences"], "check_version": check["check_version"],
                             "g5": {"result": g5, "matched": gates["G5"]["matched"]}, "g5_comparison": comparison}
    a = check["assessment"]
    quote_ev = {"quote": check["quote"], "offset": check["offset"], "source": raw_rel}
    if a == sponsorship_check.INCOMPATIBLE:
        reasons.append(reason("sponsorship_incompatible", "mandatory no-sponsorship wording conflicts with the "
                              "persona's need for sponsorship", posting=key, evidence=quote_ev))
    elif a == sponsorship_check.AMBIGUOUS:
        reasons.append(reason("sponsorship_ambiguous", f"unclear sponsorship wording: {check['why']}", posting=key,
                              evidence=quote_ev))
    elif a == sponsorship_check.UNREADABLE:
        reasons.append(reason("sponsorship_unreadable", "posting text missing or unreadable", posting=key))
    if comparison["agree"] is False:
        reasons.append(reason("sponsorship_g5_disagreement", comparison["note"], posting=key,
                              evidence={**quote_ev, "g5": g5, "check": a}))

    # The text itself stays out of the record; it is bound through the raw file's sha256.
    return record, reasons, posting


def clock_reasons(record: dict, now) -> list[dict]:
    """Future observation times defer (APPROVAL.md §1). Depends on the clock, so not fingerprinted."""
    out = []
    for label, value in (("text", (record.get("text_source") or {}).get("observed_at")),
                         ("status", (record.get("status") or {}).get("observed_at"))):
        try:
            when = parse_utc(value)
        except ValueError:
            continue
        if when > now:
            out.append(reason("observation_time_future", f"{label} observation time {value} is after now",
                              posting=record.get("key")))
    return out
