"""Proposal builder, output bytes, destination check and packet (APPROVAL.md §1, §3).

A request names the postings and where their evidence is. build() reads the evidence, runs
every check, makes the exact output bytes, and returns the fingerprinted body plus the
reasons. The same request rebuilt later must give the same body, or the approval is void.
Nothing in the body depends on the clock.
"""

import json
import os
import re
import stat
import subprocess
from pathlib import Path, PurePosixPath

from agent import filter as frozen_filter

from . import (ACTION, APPROVAL_LIFETIME_SECONDS, DATED_SNAPSHOT_RULE, LIVE, MAX_POSTINGS_PER_PACKET, MODES,
               SCHEMA_OUTPUT, SCHEMA_PACKET, SCHEMA_PROPOSAL, SCHEMA_REQUEST, SILENCE_LABEL,
               SYNTHETIC_OUTPUT_LABEL, approved_dir, buildhash, canonical, register)
from .decision import decide, reason
from .evidence import SourceCache, check_posting, clock_reasons

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
_FILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,150}\.json")
OUTPUT_POSTING_KEYS = ("provider", "board", "id", "title", "url", "locations_as_listed", "text_observed_at",
                       "text_source_sha256", "status", "sponsorship")


def load_config(root) -> dict:
    return canonical.loads((Path(root) / "config" / "gate.json").read_bytes())


# ---------- destination ----------

def check_destination(root, dest, mode: str, *, check_exists: bool = True) -> list[dict]:
    """Reasons if dest is not one new file directly inside the mode's approved folder,
    reached without '..' or a symlink. Whether the file already exists is state, not proposal
    content, so build() leaves it out of the fingerprinted body (check_exists=False) and
    all_reasons() adds it."""
    root = Path(root)
    expected = approved_dir(mode) if mode in MODES else None
    if not isinstance(dest, str) or not dest or "\\" in dest or expected is None:
        return [reason("prohibited_destination", f"destination {dest!r} is not a POSIX path string")]
    p = PurePosixPath(dest)
    if p.is_absolute() or ".." in p.parts or "." in p.parts or str(p) != dest:
        return [reason("prohibited_destination", f"destination {dest!r} uses an absolute path, '.' or '..'")]
    if str(p.parent) != expected or not _FILE.fullmatch(p.name):
        return [reason("prohibited_destination", f"destination {dest!r} is not a .json file directly in {expected}/")]
    current = root
    for part in p.parts:
        current = current / part
        try:
            st = os.lstat(current)
        except FileNotFoundError:
            break
        if stat.S_ISLNK(st.st_mode):
            return [reason("prohibited_destination", f"{current.relative_to(root)} is a symlink")]
        if current != root / dest and not stat.S_ISDIR(st.st_mode):
            return [reason("prohibited_destination", f"{current.relative_to(root)} is not a directory")]
    parent = root / expected
    if parent.exists() and os.path.realpath(parent) != os.path.join(os.path.realpath(root), *PurePosixPath(expected).parts):
        return [reason("prohibited_destination", f"{expected} resolves outside the project")]
    if check_exists and os.path.lexists(root / dest):
        return [reason("destination_exists", f"{dest} already exists; overwriting is never allowed")]
    return []


# ---------- output bytes ----------

def output_bytes(request: dict, postings: list[dict]) -> bytes:
    entries = []
    for rec in postings:
        sp = rec.get("sponsorship") or {}
        st = rec.get("status") or {}
        entry = {
            "provider": rec["provider"], "board": rec["board"], "id": rec["id"],
            "title": rec.get("title"), "url": rec.get("url"),
            "locations_as_listed": rec.get("locations"),
            "text_observed_at": (rec.get("text_source") or {}).get("observed_at"),
            "text_source_sha256": (rec.get("text_source") or {}).get("sha256"),
            "status": {"value": st.get("value"), "observed_at": st.get("observed_at"), "source": st.get("source")},
            "sponsorship": {"assessment": sp.get("assessment"), "quote": sp.get("quote"), "offset": sp.get("offset")},
        }
        if sp.get("assessment") == "unknown/silent":
            entry["sponsorship"]["label"] = SILENCE_LABEL
        entries.append(entry)
    doc = {"schema": SCHEMA_OUTPUT, "proposal_id": request["proposal_id"], "revision": request["revision"],
           "run_id": request["run_id"], "mode": request["mode"], "dated_snapshot": DATED_SNAPSHOT_RULE,
           "postings": entries}
    if request["mode"] != LIVE:
        doc["synthetic"] = SYNTHETIC_OUTPUT_LABEL
    return (json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def claims_check(data: bytes, postings: list[dict], texts: dict) -> list[dict]:
    """Each statement in the output must come from that posting's evidence (APPROVAL.md §2 "Claims").
    No pay or remote-work claim is produced: the output has only the keys below, copied from
    the evidence; locations are labeled 'as listed', not as a remote/eligibility claim."""
    out = []
    doc = json.loads(data)
    by_key = {(r["provider"], r["board"], r["id"]): r for r in postings}
    for entry in doc.get("postings", []):
        key = (entry.get("provider"), entry.get("board"), entry.get("id"))
        rec = by_key.get(key)
        name = "/".join(map(str, key))
        if rec is None or set(entry) != set(OUTPUT_POSTING_KEYS):
            out.append(reason("claim_unsupported", f"output entry {name} has no evidence or unexpected keys", posting=name))
            continue
        for field, value in (("title", rec.get("title")), ("url", rec.get("url")),
                             ("locations_as_listed", rec.get("locations"))):
            if entry[field] != value:
                out.append(reason("claim_unsupported", f"{field} differs from the evidence", posting=name))
        sp, text = entry["sponsorship"], texts.get(rec["key"])
        if sp.get("quote") is not None:
            off = sp.get("offset")
            if not isinstance(off, int) or text is None or text[off:off + len(sp["quote"])] != sp["quote"]:
                out.append(reason("claim_unsupported", "sponsorship quote is not at its stated offset in the saved text",
                                  posting=name))
    return out


# ---------- build ----------

def _request_problems(request) -> list[dict]:
    problems = []
    if not isinstance(request, dict) or request.get("schema") != SCHEMA_REQUEST:
        return [reason("proposal_incomplete", f"request schema must be {SCHEMA_REQUEST!r}")]
    for key in ("proposal_id", "run_id"):
        if not isinstance(request.get(key), str) or not _ID.fullmatch(request[key]):
            problems.append(reason("proposal_incomplete", f"{key} missing or not a plain identifier"))
    rev = request.get("revision")
    if not isinstance(rev, int) or isinstance(rev, bool) or rev < 1:
        problems.append(reason("proposal_incomplete", "revision must be an integer >= 1"))
    if request.get("mode") not in MODES:
        problems.append(reason("mode_invalid", f"mode {request.get('mode')!r} must be live or synthetic-test"))
    postings = request.get("postings")
    if not isinstance(postings, list) or not postings:
        problems.append(reason("proposal_incomplete", "no postings"))
    return problems


def build(root, request: dict) -> dict:
    """{"body", "fingerprint", "output", "reasons", "build_files", "texts"}. Raises only for
    an unreadable config; missing evidence becomes reasons."""
    root = Path(root)
    config = load_config(root)
    reasons = _request_problems(request)
    if reasons:
        return {"body": None, "fingerprint": None, "output": None, "reasons": reasons, "build_files": None, "texts": {}}
    mode = request["mode"]
    # scope: action, destination, persona
    why = register.check_action(request.get("action"))
    if why:
        reasons.append(reason("prohibited_action", why))
    reasons += check_destination(root, request.get("destination"), mode, check_exists=False)
    cache = SourceCache(root)
    persona_rel = request.get("persona")
    persona_sha = None
    persona = None
    try:
        persona_sha = cache.sha(persona_rel)
        persona = frozen_filter.load_persona(cache.resolve(persona_rel))
    except (FileNotFoundError, OSError, frozen_filter.PersonaError) as err:
        reasons.append(reason("source_unavailable", f"persona unavailable: {register.redact_local_paths(str(err))}"))
    if persona_rel != config["persona"]["path"] or (persona_sha and persona_sha != config["persona"]["sha256"]):
        reasons.append(reason("persona_out_of_scope", f"persona {persona_rel!r} sha256 {persona_sha} is not the "
                              f"frozen Cole Palmer persona {config['persona']['sha256']}"))
    # build and component hashes
    try:
        build = buildhash.compute(root)
        build_hash, build_files = build["hash"], build["files"]
    except (buildhash.BuildInputsError, buildhash.BuildChangedError) as err:
        reasons.append(reason("build_inputs_invalid", str(err)))
        build_hash, build_files = None, None
    hashes = {"build": build_hash,
              "filter": buildhash.component_hash(root, buildhash.FILTER_FILES),
              "normalizer": buildhash.component_hash(root, buildhash.NORMALIZER_FILES),
              "gate": buildhash.component_hash(root, buildhash.gate_files(root)),
              "persona": persona_sha}
    # postings
    specs = request["postings"]
    if len(specs) > MAX_POSTINGS_PER_PACKET:
        reasons.append(reason("packet_too_large", f"{len(specs)} postings; the limit is {MAX_POSTINGS_PER_PACKET} per packet"))
    seen, records, texts = set(), [], {}
    for spec in specs:
        k = (spec.get("provider"), spec.get("board"), str(spec.get("id")))
        if k in seen:
            reasons.append(reason("duplicate_posting", f"{'/'.join(k)} appears twice"))
            continue
        seen.add(k)
        if persona is None:
            continue
        record, posting_reasons, normalized = check_posting(cache, spec, persona, config)
        records.append(record)
        reasons += posting_reasons
        if normalized is not None:
            texts[record["key"]] = normalized["text"]
    records.sort(key=lambda r: (r["provider"], r["board"], r["id"]))
    out = output_bytes(request, records)
    found = register.personal_data_findings(out)
    if found:
        reasons.append(reason("personal_data_in_output", "; ".join(found)))
    reasons += claims_check(out, records, texts)
    body = {
        "schema": SCHEMA_PROPOSAL,
        "proposal_id": request["proposal_id"], "revision": request["revision"], "run_id": request["run_id"],
        "mode": request["mode"], "action": request.get("action"), "destination": request.get("destination"),
        "persona": {"path": persona_rel, "sha256": persona_sha},
        "hashes": hashes,
        "output_sha256": canonical.sha256_hex(out),
        "postings": records,
        "scope": {"boards": list(config["allowed_boards"]), "action": ACTION,
                  "destination_dir": approved_dir(mode), "filter_mode": config["filter_mode"]},
        "rules": {"dated_snapshot": DATED_SNAPSHOT_RULE, "approval_lifetime_seconds": APPROVAL_LIFETIME_SECONDS,
                  "max_postings_per_packet": MAX_POSTINGS_PER_PACKET},
        "proposal_reasons": [r for r in reasons if "posting" not in r],
        "posting_reasons": [r for r in reasons if "posting" in r],
    }
    try:
        fp = canonical.fingerprint(body)
    except canonical.CanonicalError as err:
        reasons.append(reason("proposal_incomplete", f"body is not canonical JSON: {err}"))
        fp = None
    return {"body": body, "fingerprint": fp, "output": out, "reasons": reasons, "build_files": build_files,
            "texts": texts}


def all_reasons(root, built: dict, now) -> list[dict]:
    """Fingerprinted reasons plus clock- and state-dependent ones (future observation times,
    an existing destination file)."""
    extra = []
    body = built["body"] or {}
    for rec in body.get("postings", []):
        extra += clock_reasons(rec, now)
    if body.get("destination") and not any(r["code"] == "prohibited_destination" for r in built["reasons"]):
        extra += [r for r in check_destination(root, body["destination"], body["mode"]) if r["code"] == "destination_exists"]
    return built["reasons"] + extra


def git_state(root) -> dict:
    """Recorded separately from the fingerprint (APPROVAL.md §3). Local git only."""
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True,
                                timeout=10).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "."], cwd=root, capture_output=True,
                               text=True, timeout=10).stdout
        return {"commit": commit or None, "working_tree_clean_in_project": dirty.strip() == ""}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "working_tree_clean_in_project": None}


def make_packet(root, request: dict, built: dict, now) -> dict:
    from .clock import format_utc
    machine = decide(all_reasons(root, built, now))
    return {"schema": SCHEMA_PACKET, "fingerprint": built["fingerprint"], "body": built["body"],
            "request": request, "output_text": built["output"].decode("utf-8") if built["output"] else None,
            "machine_decision": machine, "prepared_at": format_utc(now),
            "build_files": built["build_files"], "git": git_state(root)}


def new_request(*, proposal_id, revision, run_id, mode, destination, persona, postings, action=ACTION) -> dict:
    return {"schema": SCHEMA_REQUEST, "proposal_id": proposal_id, "revision": revision, "run_id": run_id,
            "mode": mode, "action": action, "destination": destination, "persona": persona, "postings": postings}


def resolve_postings(root, keys: list[str]) -> list[dict]:
    """Posting specs from config: the newest configured text source that lists the posting."""
    root = Path(root)
    config = load_config(root)
    cache = SourceCache(root)
    specs = []
    for key in keys:
        provider, board, posting_id = key.split("/", 2)
        label = f"{provider}/{board}"
        chosen = None
        for src in config["text_sources"]:
            raw = src["raw"].get(label)
            if raw is None:
                continue
            try:
                jobs = cache.json(raw).get("jobs", [])
            except (FileNotFoundError, OSError, ValueError):
                continue
            if any(str(j.get("id")) == posting_id for j in jobs):
                text = {"raw": raw}
                if src["observed_at"] == "meta":
                    text["meta"] = str(PurePosixPath(raw).with_name(PurePosixPath(raw).stem + ".meta.json"))
                else:
                    text["observed_at"] = src["observed_at"]
                    text["observed_at_basis"] = src["observed_at_basis"]
                chosen = text
                break
        specs.append({"provider": provider, "board": board, "id": posting_id, "text": chosen or {"raw": None},
                      "status_store": {"path": config["status_store"]["path"],
                                       "evidence_bases": config["status_store"]["evidence_bases"]}})
    return specs
