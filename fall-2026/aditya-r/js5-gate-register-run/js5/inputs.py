"""Scoped inputs (APPROVAL.md section 3): captures verified against their capture-time sha256, then parsed
with the inherited JS2/JS3 parsers. Nothing here touches the network.
"""
import gzip
import hashlib
import json
from pathlib import Path

from inherited.board import decode_body
from inherited.providers import PROVIDERS

ROOT = Path(__file__).resolve().parent.parent


class ScopeError(Exception):
    """A scoped input is missing, changed since capture, or outside the allow-list."""


def read_json(root, rel):
    return json.loads((Path(root) / rel).read_text(encoding="utf-8"))


def sha256_file(root, rel):
    return hashlib.sha256((Path(root) / rel).read_bytes()).hexdigest()


def load_scope(root=ROOT):
    return read_json(root, "config/scope.json")


def manifest(root):
    """rel -> sha256 from MANIFEST.sha256 (checkpoint 0, 9396346d: the bytes as copied from JS3/JS4's commits)."""
    m = {}
    f = Path(root) / "MANIFEST.sha256"
    for line in (f.read_text(encoding="utf-8").splitlines() if f.is_file() else []):
        if line.strip():
            m[line.split()[1]] = line.split()[0]
    return m


def _normalized(root, rel):
    """The path as the manifest spells it: resolved, inside the folder, POSIX. './raw/x' and 'raw/../raw/x' -> 'raw/x'."""
    root_r = Path(root).resolve()
    try:
        return (root_r / rel).resolve().relative_to(root_r).as_posix()
    except ValueError:
        raise ScopeError(f"provenance: {rel} resolves outside the JS5 folder") from None


def check_listed(root, rel):
    """The file must be listed in MANIFEST.sha256 (under its normalized path) and equal it byte for byte."""
    norm = _normalized(root, rel)
    m = manifest(root)
    if norm not in m:
        raise ScopeError(f"provenance: {norm} is not listed in MANIFEST.sha256")
    p = Path(root) / norm
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != m[norm]:
        raise ScopeError(f"provenance: {norm} differs from MANIFEST.sha256 (the bytes changed after checkpoint 0)")


def check_provenance(root, rel):
    """PM-2 recovery, revised after the PM-2 technical review (T1): EVERY capture loaded as real scope data, wherever
    its path points, must be listed in MANIFEST.sha256 and match it, and so must its sidecar. There is no path-prefix
    exemption: moving or re-spelling the path no longer escapes the check."""
    check_listed(root, rel)
    check_listed(root, _normalized(root, rel) + ".meta.json")


def read_capture(root, rel, *, provenance_check=True):
    """(meta, body bytes). The body is the decompressed response; its sha256 must equal the sidecar's, and (since PM-2)
    the file and its sidecar must equal MANIFEST.sha256. provenance_check=False exists only so js5.failure2 can
    re-create the pre-fix state in a temporary copy; no CLI option reaches it."""
    p = Path(root) / rel
    meta_p = Path(str(p) + ".meta.json")
    if not p.is_file() or not meta_p.is_file():
        raise ScopeError(f"missing capture or sidecar: {rel}")
    if provenance_check:
        check_provenance(root, rel)
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    raw = p.read_bytes()
    body = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    sha = hashlib.sha256(body).hexdigest()
    if sha != meta.get("body_sha256"):
        raise ScopeError(f"{rel}: body sha256 {sha[:12]}… != recorded {str(meta.get('body_sha256'))[:12]}…")
    return meta, body


def allow_list(root=ROOT):
    cfg = read_json(root, "config/boards.json")
    return {(b["provider"], b["board"]) for ws in cfg["watchers"].values() for b in ws}


def load_board(root, provider, board, rel, parser=None, provenance_check=True):
    """All postings of one capture, in the response's order, with the raw fields the screen needs."""
    meta, body = read_capture(root, rel, provenance_check=provenance_check)
    if meta.get("status") != 200:
        raise ScopeError(f"{rel}: status {meta.get('status')}, not a board listing")
    data = decode_body(body)
    parsed = PROVIDERS[parser or provider].parse(body)
    raw_jobs = data["jobs"]
    if len(parsed) != len(raw_jobs):
        raise ScopeError(f"{rel}: parser returned {len(parsed)} of {len(raw_jobs)} jobs")
    if (parser or provider) == "greenhouse":
        total = (data.get("meta") or {}).get("total")
        completeness = "verified" if total == len(raw_jobs) else "unverified"
    else:
        completeness = "unverifiable"
    out = []
    for i, ((jid, job), raw) in enumerate(zip(parsed, raw_jobs)):
        if str(raw.get("id")) != jid:
            raise ScopeError(f"{rel}: order mismatch at /jobs/{i}")
        addr = ((raw.get("address") or {}).get("postalAddress") or {}) if isinstance(raw.get("address"), dict) else {}
        out.append({
            "key": f"{provider}:{board}:{jid}", "provider": provider, "board": board, "id": jid, "index": i,
            "title": " ".join((job.get("title") or "").split()),
            "text": job.get("content") or "",
            "location": (job.get("location") or {}).get("name") or "",
            "secondary": [s.get("location") for s in raw.get("secondaryLocations") or [] if isinstance(s, dict)],
            "country": addr.get("addressCountry"),
            "isRemote": raw.get("isRemote"), "workplaceType": raw.get("workplaceType"),
            "url": job.get("absolute_url") or "",
            "file": rel, "body_sha256": meta["body_sha256"], "observed_utc": meta["observed_utc"],
            "completeness": completeness, "planted": "_planted" in raw,
        })
    return {"provider": provider, "board": board, "file": rel, "body_sha256": meta["body_sha256"],
            "observed_utc": meta["observed_utc"], "status": meta["status"], "completeness": completeness,
            "jobs": len(out)}, out


def load_per_job(root, rels, provenance_check=True):
    """key -> per-job endpoint record (status and time), from JS4's sidecars."""
    out = {}
    for rel in rels:
        meta, _ = read_capture(root, rel, provenance_check=provenance_check)
        out[meta["posting"]] = {"file": rel, "status": meta["status"], "observed_utc": meta["observed_utc"],
                                "body_sha256": meta["body_sha256"]}
    return out


def load_all(root=ROOT, extra_boards=(), *, provenance_check=True):
    """Everything a run needs. extra_boards = [(provider, board, file, parser)] (the planted board in eval)."""
    scope = load_scope(root)
    boards, postings = [], []
    for b in scope["boards"]:
        info, jobs = load_board(root, b["provider"], b["board"], b["file"], provenance_check=provenance_check)
        boards.append(info)
        postings += jobs
    for provider, board, rel, parser in extra_boards:
        # extra boards are the SYNTHETIC planted board of the eval harness only: not provenance-bound, and a proposal
        # that contains one can never pass G3 (its provider is not on the allow-list)
        info, jobs = load_board(root, provider, board, rel, parser=parser, provenance_check=False)
        boards.append(info)
        postings += jobs
    if provenance_check:
        # T2 (PM-2 technical review): the inherited scope inputs are enforced too. The persona supplement is JS5-written,
        # not inherited, so it is not in the manifest; its sha256 is bound into every proposal instead.
        for name in ("persona", "filter", "boilerplate", "carried_forward"):
            check_listed(root, scope[name])
    inputs = {name: {"file": scope[name], "sha256": sha256_file(root, scope[name])}
              for name in ("persona", "supplement", "filter", "boilerplate")}
    return {
        "scope": scope, "boards": boards, "postings": postings,
        "per_job": load_per_job(root, scope["per_job"], provenance_check=provenance_check),
        "carried_forward": read_json(root, scope["carried_forward"])["postings"],
        "supplement": read_json(root, scope["supplement"]),
        "persona": read_json(root, scope["persona"]),
        "inputs": inputs, "allow_list": allow_list(root),
    }
