"""The JS5 approval gate, implemented to APPROVAL.md v0.4.

(Shubham's spec, course commit 60b636a8.)

Section numbers below are APPROVAL.md's. The gate never approves: it builds a
fingerprinted proposal, issues REFUSE / DEFER / ESCALATE, and checks whether a recorded
human APPROVE still counts. Only ``approve`` in ``__main__`` writes an APPROVE record,
and only from an interactive terminal (§2.3).
"""

from __future__ import annotations

import functools
import hashlib
import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from job_search_agent.js3.claims import CONTRADICTED, INSUFFICIENT, SUPPORTED, justify
from job_search_agent.js3.corpus import EXPECTED_BOARDS, Corpus, Entry, load_inputs
from job_search_agent.js3.filter import FilterSpec, Scored, score
from job_search_agent.js4.watcher import LIST_URL
from job_search_agent.judge.payload import canonical_json
from job_search_agent.providers import get_provider

OWNER = "Shubham Bagwe"  # §2 item 2: the only approver
BOARDS = EXPECTED_BOARDS  # §1.2: the four-board scope
MAX_POSTINGS = 10  # §1.3, §7
FETCH_MAX_AGE = timedelta(hours=2)  # §1.3
VERIFY_MAX_AGE = timedelta(hours=1)  # §1.3
APPROVAL_TTL = timedelta(hours=24)  # §1.3
COMPANY = {"stripe": "Stripe", "figma": "Figma", "ramp": "Ramp", "linear": "Linear"}
DATA = Path("data/js5")
DECISIONS = DATA / "decisions.jsonl"
UNKNOWN = "UNKNOWN"

Get = Callable[[str], tuple[int | None, bytes | None, str | None]]


def now_utc() -> datetime:
    """The current time, UTC, to the second."""
    return datetime.now(UTC).replace(microsecond=0)


def iso(t: datetime) -> str:
    """``2026-12-13T02:04:24Z``."""
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str) -> datetime:
    """Parses ``iso`` output (and any ISO 8601 with an offset)."""
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def fingerprint(content: object) -> str:
    """§3.1: SHA-256 of canonical JSON (sorted keys, compact separators, UTF-8)."""
    return hashlib.sha256(canonical_json(content).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- fetch (one live run)


def fetch_boards(
    get: Get, root: Path, run_dir: Path, now: datetime
) -> dict[str, dict[str, Any]]:
    """One list GET per board; writes each raw body and returns per-board fetch facts.

    Raw paths are stored relative to ``root`` so no machine path reaches the record.
    """
    meta: dict[str, dict[str, Any]] = {}
    for board in BOARDS:
        provider, token = board.split("/")
        url = LIST_URL[provider].format(t=token)
        status, body, error = get(url)
        facts: dict[str, Any] = {
            "fetched_at_utc": iso(now),
            "url": url,
            "status": status,
            "error": error,
            "sha256": hashlib.sha256(body).hexdigest() if body is not None else None,
        }
        if body is not None:
            raw = run_dir / "raw" / f"{provider}-{token}.json"
            raw.parent.mkdir(parents=True, exist_ok=True)
            raw.write_bytes(body)
            facts["raw"] = raw.relative_to(root).as_posix()
        meta[board] = facts
    return meta


def corpus_from_run(root: Path, meta: dict[str, dict[str, Any]]) -> Corpus:
    """Parses each board's saved raw; a board that fails is incomplete (§2 item 7)."""
    entries: list[Entry] = []
    raws: dict[str, tuple[str, ...]] = {}
    missing: dict[str, str] = {}
    for board, facts in meta.items():
        facts["complete"] = False
        if facts.get("status") != 200 or "raw" not in facts:
            missing[board] = f"status {facts.get('status')}, error {facts.get('error')}"
            continue
        try:
            parsed = get_provider(board.split("/")[0]).parse(
                (root / facts["raw"]).read_bytes()
            )
        except Exception as exc:  # noqa: BLE001 - any parse failure makes the board incomplete
            missing[board] = f"parse failed: {type(exc).__name__}"
            continue
        facts.update(complete=True, postings=len(parsed.postings))
        raws[board] = (facts["raw"],)
        entries += [
            Entry(f"{board}/{p.posting_id}", board, p, facts["raw"])
            for p in parsed.postings
        ]
    return Corpus(tuple(entries), raws, missing)


# ---------------------------------------------------------------- one posting


def _raw_location(board: str, raw: Mapping[str, Any]) -> str:
    loc = raw.get("location")
    if board.startswith("greenhouse/"):
        loc = loc.get("name") if isinstance(loc, dict) else None
    return loc.strip() if isinstance(loc, str) and loc.strip() else UNKNOWN


def _compensation(raw: Mapping[str, Any]) -> str:
    comp = raw.get("compensation")
    if isinstance(comp, dict):
        text = comp.get("compensationTierSummary") or comp.get(
            "scrapeableCompensationSalarySummary"
        )
        if isinstance(text, str) and text.strip():
            return text.strip()
    ranges = raw.get("pay_input_ranges")
    if isinstance(ranges, list) and ranges:
        parts = [
            f"{r.get('min_cents', 0) // 100}-{r.get('max_cents', 0) // 100} "
            f"{r.get('currency_type', '')} ({r.get('title', '')})".strip()
            for r in ranges
            if isinstance(r, dict)
        ]
        return "; ".join(parts) or UNKNOWN
    return UNKNOWN


def _text(raw: Mapping[str, Any], field: str) -> str:
    v = raw.get(field)
    return v.strip() if isinstance(v, str) and v.strip() else UNKNOWN


def authorization(claims: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """§4.3 from the JS3 C5 label: silence UNKNOWN, explicit no, explicit yes, both."""
    c5 = next(c for c in claims if c["claim_id"] == "C5")
    if c5["label"] == CONTRADICTED:
        status = "NO_SPONSORSHIP_STATED"
    elif c5["label"] == SUPPORTED:
        status = "SUPPORTED_BY_TEXT"
    elif c5["label"] == INSUFFICIENT and c5["quote"]:  # JS3 C5: the text says both
        status = "CONFLICTING"
    else:
        status = UNKNOWN
    return {"status": status, "field": c5["field"], "quote": c5["quote"]}


@functools.lru_cache(maxsize=64)
def _saved_jobs(path: Path) -> dict[str, Mapping[str, Any]]:
    jobs = json.loads(path.read_bytes()).get("jobs", [])
    return {str(j["id"]): j for j in jobs if isinstance(j, dict) and "id" in j}


def original_job(root: Path, entry: Entry) -> Mapping[str, Any]:
    """The posting as the board sent it.

    The Ashby provider normalises ``posting.raw`` to Greenhouse's shape and drops
    workplaceType, employmentType and compensation.
    """
    return _saved_jobs(root / entry.raw_rel).get(
        entry.posting.posting_id, entry.posting.raw
    )


def posting_content(entry: Entry, s: Scored, root: Path) -> dict[str, Any]:
    """§3.1 per-posting content: what the fingerprint covers."""
    raw = original_job(root, entry)
    claims = [
        {"claim_id": c.claim_id, "label": c.label, "field": c.field, "quote": c.quote}
        for c in justify(s).claims
    ]
    return {
        "key": entry.key,
        "title": entry.posting.title.strip(),
        "company": COMPANY.get(entry.board.split("/")[1], entry.board.split("/")[1]),
        "url": entry.url,
        "location": _raw_location(entry.board, raw),
        "work_arrangement": _text(raw, "workplaceType"),
        "compensation": _compensation(raw),
        "employment_type": _text(raw, "employmentType"),
        "claims": claims,
        "authorization": authorization(claims),
        "source_board": entry.board,
    }


def gate_outcome(p: dict[str, Any]) -> tuple[str, str]:
    """§4: the gate's per-posting outcome. C4 never refuses (§2.1, T8)."""
    labels = {c["claim_id"]: c["label"] for c in p["claims"]}
    if labels.get("C3") == CONTRADICTED:
        return "REFUSE", "C3 location contradicted"
    status = p["authorization"]["status"]
    if status == "NO_SPONSORSHIP_STATED":
        return "REFUSE", "C5: the text rules out sponsorship (Kiran needs it)"
    if status == "CONFLICTING":
        return "ESCALATE", "C5: the text both rules out and offers sponsorship"
    return "ELIGIBLE", "no C3/C5 contradiction (C4 is disclosed, not a refusal)"


# ---------------------------------------------------------------- the proposal


@dataclass(frozen=True, slots=True)
class Built:
    """A proposal and the facts behind it (all JSON-ready)."""

    proposal: dict[str, Any]
    stats: dict[str, int]


def build_proposal(
    corpus: Corpus,
    meta: dict[str, dict[str, Any]],
    spec: FilterSpec,
    root: Path,
    now: datetime,
    proposal_id: str | None = None,
) -> Built:
    """Scores, labels and gates every posting; the top 10 eligible form the proposal."""
    inputs = load_inputs(root)
    scored = [
        (e, score(e.posting, e.key, e.board, spec, inputs))
        for e in corpus.entries
        if e.posting.title.strip()
    ]
    kept = sorted(
        ((e, s) for e, s in scored if s.kept),
        key=lambda es: (-es[1].total, es[1].board, es[1].posting.title),
    )
    eligible: list[dict[str, Any]] = []
    gated: list[dict[str, Any]] = []
    for e, s in kept:
        p = posting_content(e, s, root)
        outcome, reason = gate_outcome(p)
        row = {**p, "score": s.total, "breakdown": s.breakdown()}
        if outcome == "ELIGIBLE":
            eligible.append(row)
        else:
            gated.append({**row, "gate_outcome": outcome, "gate_reason": reason})
    chosen, queue = eligible[:MAX_POSTINGS], eligible[MAX_POSTINGS:]
    pid = proposal_id or f"P-{now.strftime('%Y%m%dT%H%M%SZ')}"
    content = {
        "proposal_id": pid,
        "created_at_utc": iso(now),
        "board_scope": list(BOARDS),
        "fetch": {
            b: {
                k: meta[b].get(k)
                for k in ("fetched_at_utc", "status", "sha256", "complete", "seeded")
                if k != "seeded" or k in meta[b]  # only a planted fixture has it
            }
            for b in BOARDS
            if b in meta
        },
        "filter_version": spec.version,
        "posting_keys": [p["key"] for p in chosen],
        "postings": [_content_only(p) for p in chosen],
    }
    stats = {
        "fetched": len(corpus.entries),
        "filter_skipped": len(scored) - len(kept) + (len(corpus.entries) - len(scored)),
        "filter_kept": len(kept),
        "gate_refused": sum(g["gate_outcome"] == "REFUSE" for g in gated),
        "gate_escalated": sum(g["gate_outcome"] == "ESCALATE" for g in gated),
        "eligible": len(eligible),
        "in_proposal": len(chosen),
        "queued_not_reviewed": len(queue),
    }
    proposal = {
        "schema": "js5.proposal/1",
        "content": content,
        "fingerprint": fingerprint(content),
        "ranking": {
            p["key"]: {"score": p["score"], "breakdown": p["breakdown"]} for p in chosen
        },
        "queue_not_reviewed": [_content_only(p) | {"score": p["score"]} for p in queue],
        "gated": [
            {
                k: g[k]
                for k in (
                    "key",
                    "title",
                    "gate_outcome",
                    "gate_reason",
                    "authorization",
                )
            }
            for g in gated
        ],
        "stats": stats,
    }
    return Built(proposal, stats)


def _content_only(p: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in p.items() if k not in ("score", "breakdown")}


def save_proposal(
    root: Path, proposal: dict[str, Any], folder: Path | None = None
) -> Path:
    """Writes the proposal JSON and its review page; returns the JSON path."""
    folder = folder or root / DATA / "proposals"
    folder.mkdir(parents=True, exist_ok=True)
    pid = proposal["content"]["proposal_id"]
    path = folder / f"{pid}.json"
    path.write_text(
        json.dumps(proposal, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (folder / f"{pid}.md").write_text(render(proposal), encoding="utf-8")
    return path


def render(proposal: dict[str, Any]) -> str:
    """The review page: every field the approver checks, UNKNOWNs and C4 disclosed."""
    c = proposal["content"]
    seeded = any(f.get("seeded") for f in c["fetch"].values())
    lines = [
        f"# Proposal {c['proposal_id']}",
        "",
        *(
            [
                "**SEEDED FIXTURE, not a live fetch:** a controlled-failure copy of a "
                "live fetch with a posting planted in it.",
                "",
            ]
            if seeded
            else []
        ),
        f"Fingerprint `{proposal['fingerprint']}` · created {c['created_at_utc']} · "
        f"filter v{c['filter_version']}",
        "",
        "| Board | Fetched (UTC) | Status | Complete |",
        "|---|---|---|---|",
        *[
            f"| {b} | {f['fetched_at_utc']} | {f['status']} | {f['complete']} |"
            for b, f in c["fetch"].items()
        ],
        "",
        f"{len(c['postings'])} postings for review (limit {MAX_POSTINGS}); "
        f"{len(proposal['queue_not_reviewed'])} more eligible postings are queued "
        "**NOT REVIEWED** and are not part of this proposal.",
        "",
    ]
    for i, p in enumerate(c["postings"], 1):
        labels = {cl["claim_id"]: cl for cl in p["claims"] if cl["claim_id"] != "C2"}
        lines += [
            f"## {i}. {p['title']} — {p['company']}",
            "",
            f"`{p['key']}` · {p['url']}",
            "",
            f"- Location: {p['location']} · work arrangement: {p['work_arrangement']}",
            f"- Compensation: {p['compensation']} · "
            f"employment type: {p['employment_type']}",
            f"- Sponsorship (C5): **{p['authorization']['status']}**"
            + (
                " — not verified eligibility (§4.3)"
                if p["authorization"]["status"] == UNKNOWN
                else ""
            ),
            *[
                f"- {cid}: **{cl['label']}**"
                + (f" — “{cl['quote']}”" if cl["quote"] else "")
                for cid, cl in sorted(labels.items())
            ],
            "",
        ]
    if proposal["gated"]:
        lines += ["## Gate outcomes (not in the proposal)", ""]
        lines += [
            f"- {g['gate_outcome']}: `{g['key']}` {g['title']} — {g['gate_reason']}"
            for g in proposal["gated"]
        ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- decision records (§7)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Every record of an append-only JSONL file (empty if absent)."""
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]


def append_decision(root: Path, record: dict[str, Any]) -> dict[str, Any]:
    """Appends one record, chained to the previous one by hash; never rewrites."""
    path = root / DECISIONS
    path.parent.mkdir(parents=True, exist_ok=True)
    prev = (
        path.read_bytes().splitlines()[-1]
        if path.exists() and path.stat().st_size
        else b""
    )
    record = {**record, "prev_record_sha256": hashlib.sha256(prev).hexdigest()}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    return record


def latest_verification(root: Path, fp: str) -> tuple[Path, dict[str, Any]] | None:
    """The newest verification record written for this fingerprint (§3.3)."""
    folder = root / DATA / "verifications" / fp[:12]
    found = sorted(folder.glob("*.json")) if folder.is_dir() else []
    records = [(p, json.loads(p.read_text(encoding="utf-8"))) for p in found]
    records = [(p, r) for p, r in records if r.get("proposal_fingerprint") == fp]
    return max(records, key=lambda pr: pr[1]["verified_at_utc"]) if records else None


def newer_proposal(root: Path, proposal: dict[str, Any]) -> str | None:
    """§3.4: the id of a later proposal in data/js5/proposals, if one supersedes."""
    created = proposal["content"]["created_at_utc"]
    folder = root / DATA / "proposals"
    later = [
        p.stem
        for p in sorted(folder.glob("P-*.json"))
        for c in [json.loads(p.read_text(encoding="utf-8"))["content"]]
        if c["created_at_utc"] > created
    ]
    return later[-1] if later else None


# ---------------------------------------------------------------- the predicate (§2)


def blockers(
    root: Path, proposal: dict[str, Any], now: datetime
) -> list[tuple[str, str]]:
    """Why APPROVE cannot be accepted now: (REFUSE|DEFER|ESCALATE, reason); [] if none.

    Covers §2 items 3-9, 11, 12 and 14 before any approval exists; items 1, 2 and 13
    are the human's terminal confirmation in ``__main__.approve``. Item 10 has no check
    here: ``posting_content`` writes UNKNOWN for any field the board does not give.
    """
    c = proposal["content"]
    out: list[tuple[str, str]] = []
    if fingerprint(c) != proposal["fingerprint"]:
        out.append(("REFUSE", "content no longer matches its fingerprint (§3.4)"))
    if c["board_scope"] != list(BOARDS):
        out.append(
            ("REFUSE", f"scope is not the four boards: {c['board_scope']} (§2 item 4)")
        )
    if len(c["postings"]) > MAX_POSTINGS:
        out.append(
            ("REFUSE", f"{len(c['postings'])} postings > {MAX_POSTINGS} (§2 item 12)")
        )
    for b in BOARDS:
        f = c["fetch"].get(b)
        if not f or not f.get("complete"):
            out.append(("DEFER", f"board {b} not fetched completely (§2 item 7, T4)"))
        elif now - parse_iso(f["fetched_at_utc"]) > FETCH_MAX_AGE:
            out.append(("DEFER", f"board {b} fetched over 2 h ago (§2 item 5)"))
    for p in c["postings"]:
        if any(
            cl["claim_id"] in ("C3", "C5") and cl["label"] == CONTRADICTED
            for cl in p["claims"]
        ):
            out.append(("REFUSE", f"{p['key']}: C3/C5 contradicted (§2 item 9)"))
        if p["authorization"]["status"] == "CONFLICTING":
            out.append(
                ("ESCALATE", f"{p['key']}: conflicting sponsorship text (§2 item 11)")
            )
    later = newer_proposal(root, proposal)
    if later:
        out.append(("REFUSE", f"superseded by {later} (§2 item 14)"))
    out += owner_holds(root, proposal)
    out += verification_blockers(root, proposal, now)
    return out


def hold_records(
    root: Path, proposal: dict[str, Any]
) -> list[tuple[dict[str, Any], bool]]:
    """The owner's REFUSE, DEFER and ESCALATE on this proposal, each with ``resolved``.

    One on the whole proposal, or on a posting in it, holds the proposal (§2 item 11,
    §3.4, §4). A posting in the NOT REVIEWED queue is not part of what is approved, so
    a decision on it holds nothing. A later owner RESOLVE on the same posting (or the
    whole proposal) resolves an ESCALATE or DEFER; a REFUSE is never resolved: the way
    forward is a new proposal. The RESOLVE rule is the owner's decision of 2026-12-13,
    after the review; APPROVAL.md v0.4 does not say how an escalation is resolved.
    """
    fp = proposal["fingerprint"]
    keys = set(proposal["content"]["posting_keys"])
    mine = [
        d
        for d in read_jsonl(root / DECISIONS)
        if d["proposal_fingerprint"] == fp
        and d["actor"] == "human"
        and d.get("approver") == OWNER
    ]
    out = []
    for i, d in enumerate(mine):
        key = d.get("posting_key")
        if d["decision"] not in ("REFUSE", "DEFER", "ESCALATE") or (
            key is not None and key not in keys
        ):
            continue
        resolved = d["decision"] != "REFUSE" and any(
            r["decision"] == "RESOLVE" and r.get("posting_key") == key
            for r in mine[i + 1 :]
        )
        out.append((d, resolved))
    return out


def owner_holds(
    root: Path, proposal: dict[str, Any], since: str | None = None
) -> list[tuple[str, str]]:
    """Unresolved holds; with ``since``, also any hold recorded at or after it.

    ``status`` passes the approval time: a hold that appeared after the approval ends
    it even once resolved, so the owner must approve again.
    """
    return [
        (
            d["decision"],
            f"owner {d['decision']} on {d.get('posting_key') or 'the whole proposal'} "
            f"at {d['decided_at_utc']}"
            f"{' (resolved later)' if resolved else ''}: {d['reason']} (§3.4, §4)",
        )
        for d, resolved in hold_records(root, proposal)
        if not resolved or (since is not None and d["decided_at_utc"] >= since)
    ]


def verification_blockers(
    root: Path, proposal: dict[str, Any], now: datetime
) -> list[tuple[str, str]]:
    """§2 items 6 and 8 from the newest independent verification record."""
    found = latest_verification(root, proposal["fingerprint"])
    if found is None:
        return [("DEFER", "no independent liveness verification yet (§2 item 6)")]
    path, v = found
    rel = path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
    out: list[tuple[str, str]] = []
    if now - parse_iso(v["verified_at_utc"]) > VERIFY_MAX_AGE:
        out.append(("DEFER", f"verification {rel} is over 1 h old (§2 item 6)"))
    keys = set(proposal["content"]["posting_keys"])
    for r in v["postings"]:
        if r["key"] not in keys:
            continue
        if r["liveness"] == "missing":
            out.append(
                ("REFUSE", f"{r['key']}: not listed now, per {rel} (§2 item 8, T3)")
            )
        elif r["liveness"] == "unknown":
            out.append(("DEFER", f"{r['key']}: liveness unknown, per {rel} (T3)"))
        if r["changed_fields"]:
            fields = ", ".join(ch["field"] for ch in r["changed_fields"])
            out.append(
                ("REFUSE", f"{r['key']}: {fields} changed; regenerate (§3.4, T9)")
            )
    if v["outcome"] == "fingerprint_mismatch":
        out.append(("REFUSE", f"checker recomputed a different fingerprint, per {rel}"))
    return out


def status(
    root: Path, proposal: dict[str, Any], now: datetime
) -> tuple[str, list[str]]:
    """Does a recorded human APPROVE still count (§2 item 14, §3.4)?

    Returns (state, reasons).
    """
    fp = proposal["fingerprint"]
    if fingerprint(proposal["content"]) != fp:
        return "STALE", ["the content changed after it was fingerprinted (§3.4)"]
    mine = [d for d in read_jsonl(root / DECISIONS) if d["proposal_fingerprint"] == fp]
    approvals = [
        d
        for d in mine
        if d["decision"] == "APPROVE"
        and d["actor"] == "human"
        and d.get("approver") == OWNER  # §2 item 2: the owner is the only approver
    ]
    if not approvals:
        return "NO_APPROVAL", [f"no human APPROVE for fingerprint {fp[:12]}"]
    a = approvals[-1]
    if any(
        d["decision"] == "REVOKE" and d["decided_at_utc"] >= a["decided_at_utc"]
        for d in mine
    ):
        return "REVOKED", ["the owner revoked this approval"]
    if now >= parse_iso(a["expires_at_utc"]):
        return "EXPIRED", [
            f"approved {a['decided_at_utc']}, expired {a['expires_at_utc']}"
        ]
    holds = owner_holds(root, proposal, since=a["decided_at_utc"])
    reasons = [f"{o}: {r}" for o, r in holds] + [
        f"{o}: {r}"
        for o, r in verification_blockers(root, proposal, now)
        if o == "REFUSE"  # a dead or changed posting invalidates; an old check does not
    ]
    later = newer_proposal(root, proposal)
    if later:
        return "SUPERSEDED", [f"superseded by {later}"]
    if reasons:
        return "INVALIDATED", reasons
    return "VALID", [
        f"approved {a['decided_at_utc']} by {a['approver']}, "
        f"expires {a['expires_at_utc']}"
    ]
