"""Bundle the JS2/JS3/JS4 inputs JS5 needs, so eng_job_5 runs from a clean extraction.

APPROVAL.md section 12. The originals are only read, never written:

  eng_job_3/output/filter_results.json     -> inputs/js3/filter_results_passed.json
  eng_job_3/js3/scorer.py                  -> inputs/js3/scorer.py              (byte copy)
  eng_job_3/output/shortlist_packet.json   -> inputs/js3/claim_labels.json
  eng_job 2/output/raw/<three raw files>   -> inputs/js2_raw/<same names>
  eng_job_4/output/liveness_results.json   -> inputs/js4/liveness_results.json  (byte copy)
  eng_job 2/persona/priya-nair.profile.json -> inputs/candidate_scope.json

Each bundled file is the smallest part of its original that JS5 uses (see DERIVATIONS).
inputs/MANIFEST.json records, per bundled file, the original's path, size and sha256,
how the subset was made, who produced the original, and the bundled file's sha256.

  python3 -m js5.bundle_inputs            build inputs/ from the originals
  python3 -m js5.bundle_inputs --check    re-derive from the originals and compare with
                                          inputs/ byte for byte; writes nothing
  python3 -m js5.bundle_inputs --verify   check inputs/ against MANIFEST.json, the schema
                                          and the privacy rules; needs no sibling folders;
                                          writes nothing
  --source-root PATH                      folder holding eng_job_3, "eng_job 2", eng_job_4
                                          (default: the folder that holds eng_job_5)

Exit codes: 0 ok, 1 mismatch or invalid bundle, 2 missing input.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_ROOT = REPO.parent
SPEC_VERSION = "0.3"

BOARDS = ("databricks", "stripe", "spotify")
BOARD_COUNTS = {"databricks": 14, "stripe": 19, "spotify": 14}
TOTAL_POSTINGS = 47
RAW_FILES = {
    "databricks": ("greenhouse", "20261106T191045895303Z-greenhouse-databricks.json"),
    "stripe": ("greenhouse", "20261106T191046089299Z-greenhouse-stripe.json"),
    "spotify": ("lever", "20261106T191046946413Z-lever-spotify.json"),
}
# The six JS3 claims used by checks E3-E8 (APPROVAL.md 2.2 and 12).
CLAIMS = ("role_type", "us_location", "early_career_level", "regular_role",
          "offers_sponsorship", "no_clearance")
CLAIM_FIELDS = {"proposed", "field", "quote", "note", "my_label"}
LABELS = {"supported", "contradicted", "insufficient"}
POSTING_FIELDS = ("n", "board", "id", "title", "source_url", "filter_reason",
                  "evidence_available", "missing_fields", "claims")
LIVENESS_STATUSES = {"live", "gone", "error", "unchecked"}
CANDIDATE_FIELDS = {"candidate_ref", "fictional", "needs_sponsorship", "visa_status",
                    "excluded_roles", "open_to_remote", "_source"}

# Relative to the source root.
ORIGINALS = {
    "filter": Path("eng_job_3/output/filter_results.json"),
    "scorer": Path("eng_job_3/js3/scorer.py"),
    "packet": Path("eng_job_3/output/shortlist_packet.json"),
    "liveness": Path("eng_job_4/output/liveness_results.json"),
    "profile": Path("eng_job 2/persona/priya-nair.profile.json"),
    **{f"raw_{b}": Path("eng_job 2/output/raw") / name for b, (_, name) in RAW_FILES.items()},
}

PROVENANCE = {
    "filter": "JS3 filter run (js3.run_filter), 2026-11-24; rules in eng_job_3/FILTER.md",
    "scorer": "JS3 scorer; weights 60/20/20 hand-set by the author in JS3",
    "packet": "JS3 shortlist packet; proposed labels by Claude with text rules, my_label "
              "values are the author's final labels (packet status: reviewed 2026-11-24)",
    "liveness": "JS4 live liveness run, started 2026-11-30T16:59:42Z (js4.liveness)",
    "profile": "Fictional persona Priya Nair (JS1 persona/, copied unchanged into JS2 "
               "on 2026-11-06 with a _js2_source field added)",
    **{f"raw_{b}": f"JS2 fetch of the public {ats} board '{b}', 2026-11-06"
       for b, (ats, _) in RAW_FILES.items()},
}

# Never bundled, by decision (APPROVAL.md 12): recorded in the manifest.
EXCLUDED = [
    "persona contact details (name, email, phone, LinkedIn, GitHub, home location)",
    "persona resume (priya-nair.resume.json) and visa dates",
    "JS3 packet 'candidate' block",
    "JS3 claims masters_ok, years_within_reach, asks_python",
    "JS3 packet fields company, company_note, filter_matched_words",
    "any file of the author's: resume, contacts, credentials, conversation transcripts",
]

# Privacy rules for --verify and the tests.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
PHONE = re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")
FORBIDDEN_TEXT = ("linkedin.com/in/", "github.com/", "priyanair-example")
FORBIDDEN_KEYS = re.compile(r"password|passwd|token|secret|api[_-]?key|credential|cookie|"
                            r"session|email|phone|linkedin|github|resume|education|experience",
                            re.IGNORECASE)
ALLOWED_FILES = {
    "inputs/MANIFEST.json",
    "inputs/candidate_scope.json",
    "inputs/js3/filter_results_passed.json",
    "inputs/js3/scorer.py",
    "inputs/js3/claim_labels.json",
    "inputs/js4/liveness_results.json",
    *{f"inputs/js2_raw/{name}" for _, name in RAW_FILES.values()},
}
# Keys in public ATS records that match FORBIDDEN_KEYS but hold no private data.
ALLOWED_ATS_KEYS = {"education"}  # Greenhouse "education": "education_required" (posting field)


class MissingInput(Exception):
    """An original or bundled file needed for the operation does not exist."""


class BundleError(Exception):
    """The derived or bundled data does not satisfy the schema or privacy rules."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _dump(obj) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _read(path: Path) -> bytes:
    if not path.is_file():
        raise MissingInput(f"missing input: {path}")
    return path.read_bytes()


def _json(data: bytes, where: str):
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BundleError(f"{where}: not valid UTF-8 JSON ({exc})") from None


def _key(board, pid) -> tuple[str, str]:
    return (str(board), str(pid))


# ---------------------------------------------------------------- derivation

def derive(source_root: Path = DEFAULT_SOURCE_ROOT) -> list[dict]:
    """Build every bundled file in memory from the originals. Reads only."""
    src = {k: Path(source_root) / p for k, p in ORIGINALS.items()}
    raw_bytes = {k: _read(p) for k, p in src.items()}  # every original must exist first
    entries = []

    def add(key, bundled, data, records, derivation):
        entries.append({"key": key, "bundled": bundled, "original": ORIGINALS[key],
                        "original_bytes": len(raw_bytes[key]),
                        "original_sha256": sha256(raw_bytes[key]),
                        "provenance": PROVENANCE[key], "derivation": derivation,
                        "records": records, "data": data})

    filter_results = _json(raw_bytes["filter"], str(ORIGINALS["filter"]))
    subset = {b: [r for r in filter_results.get(b, []) if r.get("passed") is True] for b in BOARDS}
    passed = {b: {str(r["id"]) for r in rows} for b, rows in subset.items()}
    add("filter", "inputs/js3/filter_results_passed.json", _dump(subset),
        sum(len(v) for v in subset.values()),
        "rows with passed = true, unchanged and in original order")

    add("scorer", "inputs/js3/scorer.py", raw_bytes["scorer"], None, "byte-for-byte copy")

    packet = _json(raw_bytes["packet"], str(ORIGINALS["packet"]))
    labels = {
        "source": {"file": str(ORIGINALS["packet"]), "status": packet.get("status")},
        "claims_included": list(CLAIMS),
        "postings": [
            {**{f: p.get(f) for f in POSTING_FIELDS if f != "claims"},
             "claims": {c: p["claims"][c] for c in CLAIMS}}
            for p in packet["postings"]
        ],
    }
    add("packet", "inputs/js3/claim_labels.json", _dump(labels), len(labels["postings"]),
        "per posting: n, board, id, title, source_url, filter_reason, evidence_available, "
        "missing_fields, and the six claims " + ", ".join(CLAIMS) + " with every claim field "
        "(proposed, field, quote, note, my_label) unchanged; packet status kept for attribution; "
        "candidate block and the other three claims left out")

    for board, (ats, name) in RAW_FILES.items():
        key = f"raw_{board}"
        raw = _json(raw_bytes[key], str(ORIGINALS[key]))
        keep = passed[board]
        if ats == "greenhouse":
            out = {"jobs": [j for j in raw["jobs"] if str(j["id"]) in keep], "meta": raw.get("meta")}
            n = len(out["jobs"])
        else:
            out = [j for j in raw if str(j["id"]) in keep]
            n = len(out)
        add(key, f"inputs/js2_raw/{name}", _dump(out), n,
            f"records whose id is one of the passed {board} postings, unchanged and in "
            "original order" + ("; original meta kept" if ats == "greenhouse" else ""))

    add("liveness", "inputs/js4/liveness_results.json", raw_bytes["liveness"],
        len(_json(raw_bytes["liveness"], str(ORIGINALS["liveness"])).get("results", [])),
        "byte-for-byte copy")

    profile = _json(raw_bytes["profile"], str(ORIGINALS["profile"]))
    scope = {
        "_source": "fields copied from the fictional persona profile; contact details, "
                   "visa dates and location left out",
        "candidate_ref": "priya-nair-fictional",
        "fictional": True,
        "needs_sponsorship": profile["needs_sponsorship"],
        "visa_status": profile["visa"]["current_status"],
        "excluded_roles": profile["target_role"]["excluded"],
        "open_to_remote": profile["geography"]["open_to_remote"],
    }
    add("profile", "inputs/candidate_scope.json", _dump(scope), None,
        "needs_sponsorship, visa.current_status, target_role.excluded and "
        "geography.open_to_remote only, under a fictional candidate_ref")

    for e in entries:
        e["bundled_sha256"] = sha256(e["data"])
        e["bundled_bytes"] = len(e["data"])
    validate({e["bundled"]: e["data"] for e in entries})
    return entries


def manifest_for(entries: list[dict], built_at: str) -> dict:
    return {
        "built_at": built_at,
        "built_by": "python3 -m js5.bundle_inputs",
        "spec_version": SPEC_VERSION,
        "note": "Subsets of JS2/JS3/JS4 files, read from the originals, which were not "
                "modified. Original paths are relative to the folder that holds eng_job_5 "
                "on the author's machine.",
        "excluded": EXCLUDED,
        "files": [{k: (str(e[k]) if k == "original" else e[k])
                   for k in ("bundled", "original", "original_bytes", "original_sha256",
                             "provenance", "derivation", "records", "bundled_bytes",
                             "bundled_sha256")}
                  for e in entries],
    }


# ---------------------------------------------------------------- validation

def _walk_keys(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f"{path}.{k}", k
            yield from _walk_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_keys(v, f"{path}[{i}]")


def privacy_problems(files: dict[str, bytes]) -> list[str]:
    """Return every privacy-rule violation in the given bundled files (path -> bytes)."""
    problems = []
    for path, data in sorted(files.items()):
        if path not in ALLOWED_FILES:
            problems.append(f"{path}: not an allowed bundled file")
        text = data.decode("utf-8", errors="replace")
        for m in EMAIL.finditer(text):
            problems.append(f"{path}: email address {m.group(0)!r}")
        for m in PHONE.finditer(text):
            problems.append(f"{path}: phone number {m.group(0)!r}")
        for s in FORBIDDEN_TEXT:
            if s in text.lower():
                problems.append(f"{path}: forbidden text {s!r}")
        if path.endswith(".json"):
            try:
                obj = json.loads(text)
            except json.JSONDecodeError:
                continue
            for where, key in _walk_keys(obj):
                if FORBIDDEN_KEYS.search(key) and not (path.startswith("inputs/js2_raw/")
                                                       and key in ALLOWED_ATS_KEYS):
                    problems.append(f"{path}: forbidden key {where}")
    return problems


def schema_problems(files: dict[str, bytes]) -> list[str]:
    """Return every schema or join violation in the bundled files (path -> bytes)."""
    p = []

    def load(path):
        if path not in files:
            p.append(f"{path}: missing")
            return None
        try:
            return json.loads(files[path].decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            p.append(f"{path}: not valid JSON ({exc})")
            return None

    fr = load("inputs/js3/filter_results_passed.json")
    keys = set()
    if fr is not None:
        if not isinstance(fr, dict) or set(fr) != set(BOARDS):
            p.append("filter_results_passed: boards are not exactly " + ", ".join(BOARDS))
        else:
            for b in BOARDS:
                rows = fr[b]
                if len(rows) != BOARD_COUNTS[b]:
                    p.append(f"filter_results_passed: {b} has {len(rows)} rows, expected {BOARD_COUNTS[b]}")
                for r in rows:
                    if r.get("passed") is not True:
                        p.append(f"filter_results_passed: {b} {r.get('id')} is not passed")
                    keys.add(_key(b, r.get("id")))
            if len(keys) != TOTAL_POSTINGS:
                p.append(f"filter_results_passed: {len(keys)} unique postings, expected {TOTAL_POSTINGS}")

    cl = load("inputs/js3/claim_labels.json")
    if cl is not None:
        if cl.get("claims_included") != list(CLAIMS):
            p.append("claim_labels: claims_included is not the six claims")
        src = cl.get("source") or {}
        if not src.get("file") or not src.get("status"):
            p.append("claim_labels: source attribution missing")
        posts = cl.get("postings") or []
        ck = set()
        for q in posts:
            k = _key(q.get("board"), q.get("id"))
            if k in ck:
                p.append(f"claim_labels: duplicate posting {k}")
            ck.add(k)
            if list(q) != list(POSTING_FIELDS):
                p.append(f"claim_labels: {k} fields are {list(q)}")
            if not str(q.get("source_url", "")).startswith("https://"):
                p.append(f"claim_labels: {k} source_url is not https")
            claims = q.get("claims") or {}
            if set(claims) != set(CLAIMS):
                p.append(f"claim_labels: {k} claims are {sorted(claims)}")
            for c, v in claims.items():
                if not isinstance(v, dict) or set(v) != CLAIM_FIELDS:
                    p.append(f"claim_labels: {k} {c} fields are {sorted(v) if isinstance(v, dict) else v}")
                elif v["my_label"] not in LABELS or v["proposed"] not in LABELS:
                    p.append(f"claim_labels: {k} {c} label {v['my_label']!r}")
        if keys and ck != keys:
            p.append(f"claim_labels: postings differ from filter_results_passed ({len(ck)} vs {len(keys)})")

    for board, (ats, name) in RAW_FILES.items():
        raw = load(f"inputs/js2_raw/{name}")
        if raw is None:
            continue
        recs = raw.get("jobs") if ats == "greenhouse" and isinstance(raw, dict) else raw
        if not isinstance(recs, list):
            p.append(f"js2_raw/{name}: no record list")
            continue
        rk = {_key(board, r.get("id")) for r in recs}
        want = {k for k in keys if k[0] == board}
        if keys and rk != want:
            p.append(f"js2_raw/{name}: ids differ from filter_results_passed ({len(rk)} vs {len(want)})")

    lv = load("inputs/js4/liveness_results.json")
    if lv is not None:
        res = lv.get("results") or []
        if not (lv.get("run") or {}).get("started_at"):
            p.append("liveness_results: run.started_at missing")
        lk = {_key(r.get("board"), r.get("id")) for r in res}
        if len(res) != TOTAL_POSTINGS or (keys and lk != keys):
            p.append(f"liveness_results: {len(res)} results do not match the {TOTAL_POSTINGS} postings")
        bad = [r.get("id") for r in res if r.get("status") not in LIVENESS_STATUSES]
        if bad:
            p.append(f"liveness_results: unknown status for {bad}")

    cs = load("inputs/candidate_scope.json")
    if cs is not None:
        if set(cs) != CANDIDATE_FIELDS:
            p.append(f"candidate_scope: fields are {sorted(cs)}")
        if cs.get("fictional") is not True or cs.get("candidate_ref") != "priya-nair-fictional":
            p.append("candidate_scope: not marked as the fictional candidate")
    return p


def validate(files: dict[str, bytes]) -> None:
    problems = schema_problems(files) + privacy_problems(files)
    if problems:
        raise BundleError("; ".join(problems))


# ---------------------------------------------------------------- commands

def _bundled_files(repo: Path) -> dict[str, bytes]:
    inputs = repo / "inputs"
    return {p.relative_to(repo).as_posix(): p.read_bytes()
            for p in sorted(inputs.rglob("*")) if p.is_file()}


def build(source_root: Path = DEFAULT_SOURCE_ROOT, repo: Path = REPO, *, now=None) -> list[dict]:
    """Derive from the originals, then write inputs/ and the manifest. Writes only in repo/inputs."""
    entries = derive(source_root)
    for e in entries:
        path = repo / e["bundled"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(e["data"])
    built_at = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (repo / "inputs" / "MANIFEST.json").write_bytes(_dump(manifest_for(entries, built_at)))
    return entries


def _read_manifest(repo: Path) -> dict:
    return _json(_read(repo / "inputs" / "MANIFEST.json"), "inputs/MANIFEST.json")


def check(source_root: Path = DEFAULT_SOURCE_ROOT, repo: Path = REPO) -> list[str]:
    """Re-derive from the originals and compare with inputs/ and the manifest. Reads only.

    Returns a list of problems; empty means everything matches.
    """
    entries = derive(source_root)
    listed = {f["bundled"]: f for f in _read_manifest(repo).get("files", [])}
    problems = []
    for e in entries:
        path = repo / e["bundled"]
        if not path.is_file():
            problems.append(f"{e['bundled']}: missing from inputs/")
        elif path.read_bytes() != e["data"]:
            problems.append(f"{e['bundled']}: differs from the re-derived original")
        m = listed.get(e["bundled"], {})
        for k in ("original_sha256", "bundled_sha256", "original_bytes", "bundled_bytes"):
            if m.get(k) != e[k]:
                problems.append(f"{e['bundled']}: manifest {k} differs")
    extra = set(listed) - {e["bundled"] for e in entries}
    problems += [f"{x}: listed in manifest but not derived" for x in sorted(extra)]
    return problems


def verify(repo: Path = REPO) -> list[str]:
    """Check inputs/ against MANIFEST.json, the schema and privacy rules. No sibling folders. Reads only."""
    manifest = _read_manifest(repo)
    files = _bundled_files(repo)
    listed = {f["bundled"]: f for f in manifest.get("files", [])}
    problems = []
    for path, f in listed.items():
        data = files.get(path)
        if data is None:
            problems.append(f"{path}: listed in manifest but missing")
        elif sha256(data) != f.get("bundled_sha256") or len(data) != f.get("bundled_bytes"):
            problems.append(f"{path}: sha256 or size differs from the manifest")
        for k in ("original", "original_sha256", "provenance", "derivation"):
            if not f.get(k):
                problems.append(f"{path}: manifest {k} missing")
    unlisted = set(files) - set(listed) - {"inputs/MANIFEST.json"}
    problems += [f"{x}: in inputs/ but not in the manifest" for x in sorted(unlisted)]
    content = {k: v for k, v in files.items()}
    problems += schema_problems(content) + privacy_problems(content)
    return problems


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    source_root = DEFAULT_SOURCE_ROOT
    if "--source-root" in args:
        i = args.index("--source-root")
        if i + 1 >= len(args):
            print("--source-root needs a path", file=sys.stderr)
            return 2
        source_root = Path(args[i + 1])
        del args[i:i + 2]
    unknown = [a for a in args if a not in ("--check", "--verify")]
    if unknown or len(args) > 1:
        print(f"usage: python3 -m js5.bundle_inputs [--check | --verify] [--source-root PATH]",
              file=sys.stderr)
        return 2
    try:
        if "--verify" in args:
            problems = verify()
            label = "bundle matches its manifest, schema and privacy rules"
        elif "--check" in args:
            problems = check(source_root)
            label = "all bundled inputs match their originals"
        else:
            for e in build(source_root):
                print(f"{e['bundled']}: {e['bundled_bytes']} bytes from {e['original_bytes']} "
                      f"({e['records'] if e['records'] is not None else '-'} records)")
            return 0
    except MissingInput as exc:
        print(f"MISSING {exc}", file=sys.stderr)
        return 2
    except BundleError as exc:
        print(f"INVALID {exc}", file=sys.stderr)
        return 1
    for x in problems:
        print(f"FAIL {x}")
    print(label if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
