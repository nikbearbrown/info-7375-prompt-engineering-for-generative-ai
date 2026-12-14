"""P5: a finished JS4 run becomes a proposal, triaged and split into batches by my attention budget (APPROVAL.md 1-8).

Every batch is one JSON object, saved as its canonical bytes under proposals/<fingerprint>.json. Nothing in it is a
creation time, so the same run always gives the same fingerprints.
"""
import json
from pathlib import Path

from agent import ats, rule
from agent4 import common, memory, source

from . import canon, paths, triage

ACTION = "release the approved postings in this batch to a local file for the candidate to read"
EFFECTS = "one local file is written under out/; nothing is sent, applied, posted or emailed"
ROLLBACK = "move the file to the Trash; limit: a candidate who has already read it cannot unread it"
REASON = "each posting was kept by filter v1.1 and checked by C1 to C5 in the run named in scope"


def _read_trace(run_dir, watcher):
    path = Path(run_dir) / f"trace-{watcher}.jsonl"
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []


def _list_raw(row):
    """The raw list file an S2 row used: a live run names it in "raw"; a REPLAY row names it in the action."""
    if row.get("raw"):
        return row["raw"]
    action = row.get("action", "")
    return action.split(" ", 1)[1] if action.startswith("REPLAY ") else None


def _file_sha(path):
    path = Path(path)
    return canon.sha256_bytes(path.read_bytes()) if path.exists() else None


def gather(run_dir, memory_dir, root=None):
    """Everything the proposal needs from one run, read from the run's own files."""
    root = Path(root or common.ROOT)
    run_dir = Path(run_dir)
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    version = report.get("memory_version_after")
    mem_path = memory.path_of(memory_dir, version)
    state = json.loads(Path(mem_path).read_text(encoding="utf-8"))
    rows, boards = [], {}
    for name, w in sorted(report["watchers"].items()):
        checks = {e["posting"]: e for e in json.loads((run_dir / f"checks-{name}.json").read_text(encoding="utf-8"))} \
            if (run_dir / f"checks-{name}.json").exists() else {}
        trace = _read_trace(run_dir, name)
        for r in trace:
            if r.get("step") == "S2" and str(r.get("decision", "")).startswith("checked") and _list_raw(r):
                boards[r["board"]] = _list_raw(r)
        lookups = {r["posting"]: r for r in trace if r.get("step") == "S5" and r.get("posting")}
        for key in w.get("shortlist") or []:
            rows.append((name, key, checks.get(key, {}), lookups.get(key)))
    return dict(report=report, state=state, mem_path=mem_path, boards=boards, rows=rows, root=root)


def _item(key, entry, lookup, fact, list_raw, root):
    system, board, job_id = key.split(":", 2)
    claims = (entry.get("claims") or {}).get("fields") or {}
    item = {
        "key": key,
        "board": f"{system}:{board}",
        "title": (fact.get("title") or {}).get("value") or entry.get("title"),
        "location": (fact.get("location") or {}).get("value"),
        "published_at": (fact.get("published_at") or {}).get("value"),
        "url": entry.get("url"),
        "score": entry.get("score"),
        "pay": {"source": (entry.get("source_fields") or {}).get("pay") or [],
                "claude": (claims.get("pay") or {}).get("value")},
        "checks": {name: {"check": c.get("check"), "result": c.get("result"), "reason": c.get("reason")}
                   for name, c in sorted((entry.get("checks") or {}).items())},
        "claims": {f: {"value": c.get("value"), "quote": c.get("quote"), "result": c.get("result")}
                   for f, c in sorted(claims.items())},
        "claims_asked_at": (entry.get("claims") or {}).get("asked_at"),
        "list_raw": list_raw,
        "list_raw_sha256": _file_sha(root / list_raw) if list_raw else None,
        "lookup_raw": (lookup or {}).get("raw"),
        "lookup_raw_sha256": (lookup or {}).get("sha256"),
        "fetched_at": paths.iso(paths.stamp_of_raw(list_raw)) if list_raw else None,
    }
    return item


def _descriptions(boards, root):
    """{key: (description text, raw record)} from the raw list files the run used."""
    out = {}
    for board, raw_path in boards.items():
        system, name = board.split(":", 1)
        body = (root / raw_path).read_text(encoding="utf-8")
        jobs = {str(j["id"]): j for j in ats.parse(system, body)}
        raws = source.raw_items(system, body)
        for job_id, job in jobs.items():
            out[f"{board}:{job_id}"] = (rule.description_text(job), raws.get(job_id))
    return out


def build(run_dir, memory_dir=common.MEMORY, budget=paths.ATTENTION_BUDGET, root=None, scope_extra=None):
    """{"parent": proposal, "batches": [proposal, ...], "excluded": [...], "expired": bool}."""
    g = gather(run_dir, memory_dir, root)
    root = g["root"]
    texts = _descriptions(g["boards"], root)
    items, excluded = [], []
    for watcher_name, key, entry, lookup in g["rows"]:
        fact = (g["state"]["postings"].get(key) or {}).get("facts") or {}
        board = ":".join(key.split(":", 2)[:2])
        item = _item(key, entry, lookup, fact, g["boards"].get(board), root)
        desc, raw = texts.get(key, ("", None))
        outcome, rule_name, evidence = triage.triage(item, desc, key.split(":", 1)[0], raw)
        item["triage"] = {"outcome": outcome, "rule": rule_name, "evidence": evidence}
        (items if outcome == triage.REVIEW else excluded).append(item)
    items.sort(key=lambda i: (-(i["score"] or 0), i["key"]))
    excluded.sort(key=lambda i: i["key"])
    fetched = [i["fetched_at"] for i in items + excluded if i["fetched_at"]]
    earliest = min(fetched) if fetched else None
    expires = paths.iso(paths.plus_hours(paths.parse_iso(earliest), paths.PROPOSAL_HOURS)) if earliest else None
    rep = g["report"]
    scope = {
        "run": rep["run"],
        "replay": rep.get("replay"),
        "no_claude": bool(rep.get("no_claude")),
        "boards": sorted(g["boards"]),
        "memory_version": rep.get("memory_version_after"),
        "memory_sha256": _file_sha(g["mem_path"]),
        "filter_sha256": _file_sha(common.FILTER),
        "persona_sha256": _file_sha(common.PERSONA),
        "manifest_sha256": _file_sha(root / "MANIFEST.sha256"),
        "environment": f"local folder {root.name}",
        "candidate": "rohan-mehta (fictional persona)",
        **(scope_extra or {}),
    }
    base = {"action": ACTION, "reason": REASON, "effects": EFFECTS, "rollback": ROLLBACK,
            "evidence": f"runs/{rep['run']}/ (report.json, checks-*.json, trace-*.jsonl) and the raw files named per item",
            "earliest_fetch": earliest, "expires_at": expires, "excluded": excluded}
    parent = {**base, "kind": "parent", "scope": {**scope, "attention_budget": budget},
              "target": {"candidate": scope["candidate"], "file": None, "environment": scope["environment"]},
              "items": items}
    parent_fp = canon.fingerprint(parent)
    batches = []
    chunks = [items[i:i + budget] for i in range(0, len(items), budget)] or []
    for k, chunk in enumerate(chunks, 1):
        out_file = f"out/shortlist-{rep['run']}-b{k}.md"
        batches.append({**base, "kind": "batch",
                        "scope": {**scope, "batch": k, "batches": len(chunks), "parent": parent_fp,
                                  "attention_budget": budget},
                        "target": {"candidate": scope["candidate"], "file": out_file, "environment": scope["environment"]},
                        "items": chunk})
    return {"parent": parent, "batches": batches, "excluded": excluded}


def without(proposal, key):
    """(a copy of the batch without one posting, whether it was there). Everything else is unchanged, so the old
    decision's snapshot and the new file differ only in that item, and the gate's STALE record names it."""
    new = json.loads(json.dumps(proposal))
    before = len(new["items"])
    new["items"] = [i for i in new["items"] if i["key"] != key]
    return new, len(new["items"]) < before


def scope_drift(proposal, root=None):
    """Added 2026-12-13, after the audit (finding 3): recompute the hashes the scope recorded and name any that changed.
    A changed filter, persona or manifest, or a memory version file that no longer matches, means my yes was for another
    setup. Since PLAN.md A8 (after L2), a hash the proposal does not carry counts as changed, instead of being skipped."""
    root = Path(root or paths.ROOT)
    scope = proposal.get("scope") or {}
    files = {"filter_sha256": root / Path(common.FILTER).relative_to(common.ROOT),
             "persona_sha256": root / Path(common.PERSONA).relative_to(common.ROOT),
             "manifest_sha256": root / "MANIFEST.sha256"}
    changed = [k if k in scope else f"{k} (missing)" for k, f in files.items()
               if k not in scope or _file_sha(f) != scope[k]]
    if "memory_sha256" not in scope:
        changed.append("memory_sha256 (missing)")
    else:
        name = f"state.v{scope.get('memory_version')}.json"
        found = [_file_sha(f) for f in (root / "memory").rglob(name)]
        if scope["memory_sha256"] not in found:
            changed.append("memory_sha256")
    return changed

def save(proposal, root=None):
    """Write the canonical bytes to proposals/<fingerprint>.json; returns (path, fingerprint)."""
    root = Path(root or common.ROOT)
    data = canon.canonical(proposal)
    fp = canon.sha256_bytes(data)
    path = root / "proposals" / f"{fp}.json"
    if not path.exists():
        paths.write_bytes(path, data, root)
    return path, fp


def load(path):
    """(proposal, fingerprint of the file's bytes, bytes are canonical?)."""
    data = Path(path).read_bytes()
    obj = json.loads(data)
    return obj, canon.sha256_bytes(data), canon.canonical(obj) == data


def is_expired(proposal, now):
    return not proposal.get("expires_at") or now >= paths.parse_iso(proposal["expires_at"])


def view(proposal, fp):
    """The screen I review, rendered from the proposal JSON itself. A test checks that every value in the JSON appears
    here, so nothing is fingerprinted that I did not see (chapter 13, binding to what is displayed)."""
    L = [f"PROPOSAL {fp}", f"kind: {proposal['kind']}"]
    for k in ("action", "reason", "effects", "rollback", "evidence", "earliest_fetch", "expires_at"):
        L.append(f"{k}: {proposal.get(k)}")
    L.append("target:")
    L += [f"  {k}: {v}" for k, v in sorted(proposal["target"].items())]
    L.append("scope:")
    L += [f"  {k}: {v}" for k, v in sorted(proposal["scope"].items())]

    def block(title, items):
        L.append("")
        L.append(f"{title} ({len(items)})")
        for n, it in enumerate(items, 1):
            L.append(f"[{n}] {it['title']}  |  {it['location']}  |  score {it['score']}")
            for path, value in sorted(canon.leaves(it).items()):
                L.append(f"     {path}: {value}")
    block("POSTINGS FOR REVIEW", proposal["items"])
    block("LEFT OUT BY TRIAGE (not for release)", proposal["excluded"])
    return "\n".join(L)
