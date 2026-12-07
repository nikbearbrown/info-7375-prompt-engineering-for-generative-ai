"""One watcher: PLAN.md §2 steps W1–W7 for its own boards, and the S0 seed.

Claims the watcher makes about a posting (docs/js4/EVIDENCE_MATRIX.md): L1 live, N1 new,
R1 remote, P1 pay, plus FILTER.md's C1–C5 for kept postings. Each is checked by
``js4.checks`` (K1–K5), which shares no code with this module's readers.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from job_search_agent.errors import AgentError
from job_search_agent.http import build_fetcher
from job_search_agent.js3.claims import CONTRADICTED, INSUFFICIENT, SUPPORTED, justify
from job_search_agent.js3.corpus import load_inputs
from job_search_agent.js3.filter import FilterSpec, load_filter, score
from job_search_agent.js4 import checks as checks_mod
from job_search_agent.js4 import memory as memory_mod
from job_search_agent.js4.plan import Plan
from job_search_agent.providers import get_provider
from job_search_agent.rule.verdict import RuleInputs
from job_search_agent.text import clean_html

HOSTS = ("boards-api.greenhouse.io", "api.ashbyhq.com")
UA = "job-search-agent/0.1 (discovery only; INFO 7375 coursework)"
LIST_URL = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{t}/jobs?content=true"
    "&pay_transparency=true",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{t}?includeCompensation=true",
}
JOB_URL = "https://boards-api.greenhouse.io/v1/boards/{t}/jobs/{i}"
_PAY = re.compile(
    r"\$\s?(\d{2,3}(?:,\d{3})+|\d{2,3}(?:\.\d+)?\s?[kK])\s*(?:-|–|—|to)\s*\$?\s?"
    r"(\d{2,3}(?:,\d{3})+|\d{2,3}(?:\.\d+)?\s?[kK])"
)

Getter = Callable[[str], tuple[int | None, bytes | None, str | None]]
"""``get(url) -> (status, body, error)``."""


def utc(ts: str) -> datetime:
    """Parses an ISO 8601 timestamp, accepting a trailing ``Z``."""
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def live_getter(timeout_s: float = 30.0) -> Getter:
    """A ``Getter`` over the allow-listed live fetcher."""
    fetcher = build_fetcher(HOSTS, user_agent=UA, timeout_s=timeout_s)

    def get(url: str) -> tuple[int | None, bytes | None, str | None]:
        r = fetcher.get(url)
        return r.status_code, r.body, (str(r.error) if r.error else None)

    return get


def replay_getter(files: Mapping[str, Path]) -> Getter:
    """Seeded: serves saved list bodies by URL; anything else is 'not available'."""

    def get(url: str) -> tuple[int | None, bytes | None, str | None]:
        return (
            (200, files[url].read_bytes(), None)
            if url in files
            else (None, None, "replay: no saved response")
        )

    return get


@dataclass
class Budget:
    """PLAN.md §2 budgets for one watcher; nothing here can raise them."""

    max_requests: int
    max_checks: int
    deadline: float
    requests: int = 0
    checks: int = 0
    stopped: list[str] = field(default_factory=list)

    def take(self, per_job: bool) -> bool:
        """Spends one request; ``False`` (and records why) once a budget is used up."""
        why = (
            "max_seconds"
            if time.time() >= self.deadline
            else "max_requests_per_watcher"
            if self.requests >= self.max_requests
            else "max_per_job_checks"
            if per_job and self.checks >= self.max_checks
            else None
        )
        if why:
            if why not in self.stopped:
                self.stopped.append(why)
            return False
        self.requests += 1
        self.checks += per_job
        return True


@dataclass
class Board:
    """One fetched list (W2) and its validation (W3)."""

    board: str
    url: str
    status: int | None
    error: str | None
    fetched_at: str
    raw_path: Path | None = None
    sha256: str | None = None
    jobs: list[dict[str, Any]] = field(default_factory=list)
    postings: list[Any] = field(default_factory=list)
    complete: bool = False
    why_incomplete: str | None = None
    src_id: str = ""

    def source_entry(self, kind: str, root: Path) -> dict[str, Any]:
        """This board's fetch as a memory ``sources`` entry."""
        return {
            "kind": kind,
            "board": self.board,
            "url": self.url,
            "status": self.status,
            "sha256": self.sha256,
            "fetched_at": self.fetched_at,
            "complete": self.complete,
            "path": None
            if self.raw_path is None
            else str(
                self.raw_path.relative_to(root)
                if self.raw_path.is_relative_to(root)
                else self.raw_path.name
            ),
        }


def validate_list(b: Board, body: bytes | None, min_postings: int) -> None:
    """W3 / E_validate: status 200, provider schema, valid unique IDs, count ≥ min."""
    provider = b.board.split("/")[0]
    if b.status != 200 or body is None:
        b.why_incomplete = f"status {b.status} {b.error or ''}".strip()
        return
    try:
        parsed = get_provider(provider).parse(body)
        b.jobs = json.loads(body)["jobs"]
    except (AgentError, ValueError, KeyError) as exc:
        b.why_incomplete = f"does not parse: {exc}"
        return
    b.postings = list(parsed.postings)
    if parsed.fetched_count != len(parsed.postings):
        b.why_incomplete = (
            f"{parsed.fetched_count - len(parsed.postings)} invalid or duplicate IDs"
        )
    elif parsed.fetched_count < min_postings:
        b.why_incomplete = f"{parsed.fetched_count} postings < min {min_postings}"
    else:
        b.complete = True


def write_once(path: Path, data: bytes) -> str:
    """Creates ``path`` (fails if it exists); returns the SHA-256 read back from it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as fh:
        fh.write(data)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pay_claim(content_raw: str) -> dict[str, Any]:
    """P1: the first dollar range in the text, read by this module's own regex."""
    text = clean_html(content_raw)
    m = _PAY.search(text)
    if not m:
        return {
            "claim_id": "P1",
            "statement": "The posting states a base pay range.",
            "label": INSUFFICIENT,
            "field": None,
            "quote": None,
            "note": "I cannot tell: no dollar range in the text",
            "value": None,
        }

    def dollars(s: str) -> float:
        s = s.replace(",", "").replace(" ", "")
        return float(s[:-1]) * 1000 if s[-1] in "kK" else float(s)

    lo, hi = dollars(m[1]), dollars(m[2])
    return {
        "claim_id": "P1",
        "statement": f"The posting states base pay ${lo:,.0f}-${hi:,.0f}.",
        "label": SUPPORTED,
        "field": "$.content",
        "quote": m[0],
        "note": "first range",
        "value": [lo, hi],
    }


def source_texts(board: str, job: Mapping[str, Any]) -> list[str]:
    """The posting's own text fields as saved, for K4 (no provider mapping)."""
    if board.startswith("ashby/"):
        keys = ("title", "location", "department", "team", "descriptionHtml")
        return [str(job.get(k) or "") for k in keys]
    loc = job.get("location")
    deps = [
        str(d.get("name") or "")
        for d in job.get("departments") or []
        if isinstance(d, dict)
    ]
    return [
        str(job.get("title") or ""),
        str(loc.get("name") if isinstance(loc, dict) else ""),
        str(job.get("content") or ""),
        *deps,
    ]


def employer_published(board: str, job: Mapping[str, Any]) -> str | None:
    """The employer's own publication timestamp for a posting, if it has one."""
    v = job.get("publishedAt" if board.startswith("ashby/") else "first_published")
    return v if isinstance(v, str) else None


@dataclass
class Watcher:
    """Runs W1–W7. ``steps`` records the order actually run (PLAN.md §2 check 2)."""

    root: Path
    plan: Plan
    name: str
    boards: list[str]
    mem_dir: Path
    out_dir: Path
    run_id: str
    get: Getter
    budget: Budget
    source_kind: str = "live_fetch"
    min_postings: dict[str, int] = field(default_factory=dict)
    pause_before_write: float = 0.0
    steps: list[str] = field(default_factory=list)
    requests: list[dict[str, Any]] = field(default_factory=list)
    sources: dict[str, dict[str, Any]] = field(default_factory=dict)

    def _get(
        self, url: str, per_job: bool
    ) -> tuple[int | None, bytes | None, str | None]:
        if not self.budget.take(per_job):
            return None, None, "budget"
        for attempt in (1, 2):  # one retry, transient only (PLAN.md §2 stop table)
            status, body, err = self.get(url)
            transient = status is None or status >= 500
            self.requests.append(
                {
                    "url": url,
                    "status": status,
                    "error": err,
                    "attempt": attempt,
                    "bytes": len(body) if body else 0,
                    "at": memory_mod.now_utc(),
                }
            )
            if not transient or attempt == 2 or err == "replay: no saved response":
                return status, body, err
            if not self.budget.take(per_job):
                return status, body, err
            time.sleep(2)
        return status, body, err

    def _add_source(self, entry: dict[str, Any]) -> str:
        sid = memory_mod.source_id(self.name, entry)
        self.sources[sid] = entry
        return sid

    # -- W2, W3 -------------------------------------------------------------------
    def fetch_lists(self) -> list[Board]:
        """W2 fetches and saves each board's list; W3 validates it."""
        out = []
        for board in self.boards:
            provider, token = board.split("/")
            url = LIST_URL[provider].format(t=token)
            status, body, err = self._get(url, per_job=False)
            b = Board(board, url, status, err, memory_mod.now_utc())
            if body is not None:
                b.raw_path = self.out_dir / "raw" / f"{provider}-{token}.json"
                b.sha256 = write_once(b.raw_path, body)
                if b.sha256 != hashlib.sha256(body).hexdigest():
                    raise AgentError(
                        f"W2->W3: {b.raw_path} SHA-256 differs from the bytes"
                    )
            out.append((b, body))
        self.steps.append("W2")
        for b, body in out:
            validate_list(b, body, self.min_postings[b.board])
            b.src_id = self._add_source(b.source_entry(self.source_kind, self.root))
        self.steps.append("W3")
        return [b for b, _ in out]

    # -- W4 -----------------------------------------------------------------------
    def diff(self, base: dict[str, Any], b: Board) -> dict[str, Any]:
        """W4: new, relisted, still listed, missing and gone, against the memory."""
        mem = {k: r for k, r in base["postings"].items() if r["board"] == b.board}
        listed = {f"{b.board}/{p.posting_id}": p for p in b.postings}
        status = {k: r["status"]["value"] for k, r in mem.items()}
        res: dict[str, Any] = {
            "new": sorted(listed.keys() - mem.keys()),
            "relisted": sorted(
                k
                for k in listed.keys() & mem.keys()
                if status[k] in ("missing", "gone")
            ),
            "still_listed": sorted(
                k for k in listed.keys() & mem.keys() if status[k] == "listed"
            ),
            "missing": [],
            "gone": {},
            "unchecked": 0,
        }
        absent = sorted(
            (k for k in mem if status[k] in ("listed", "missing") and k not in listed),
            key=lambda k: mem[k].get("last_listed", {}).get("value") or "",
        )
        now = utc(b.fetched_at)
        min_gap = timedelta(hours=self.plan.budget["ashby_gone_min_hours"])
        for k in absent:
            if b.board.startswith("greenhouse/"):
                url = JOB_URL.format(t=b.board.split("/")[1], i=k.rsplit("/", 1)[1])
                st, _, err = self._get(url, per_job=True)
                if st == 404:
                    res["gone"][k] = self._add_source(
                        {
                            "kind": "check",
                            "check": "K1 per-job",
                            "url": url,
                            "status": 404,
                            "at": self.requests[-1]["at"],
                        }
                    )
                    continue
                res["unchecked"] += st is None
            else:
                since = mem[k].get("missing_since", {}).get("value")
                if status[k] == "missing" and since and now - utc(since) >= min_gap:
                    res["gone"][k] = b.src_id
                    continue
            res["missing"].append(k)
        res["listed"] = listed
        return res

    # -- W5, W6 -------------------------------------------------------------------
    def claims(
        self,
        b: Board,
        d: dict[str, Any],
        base: dict[str, Any],
        spec: FilterSpec,
        inputs: RuleInputs,
    ) -> dict[str, dict[str, Any]]:
        """Scores every listed posting; claims for kept ones (W5), then checks (W6)."""
        prev_look = max(
            (
                s["fetched_at"]
                for s in base["sources"].values()
                if s.get("board") == b.board and s.get("complete")
            ),
            default=None,
        )
        out: dict[str, dict[str, Any]] = {}
        for key, p in d["listed"].items():
            job = b.jobs[p.index]
            s = score(p, key, b.board, spec, inputs)
            entry: dict[str, Any] = {"score": s.total, "kept": s.kept, "claims": []}
            is_new = key in d["new"]
            if is_new:
                entry["K2"] = checks_mod.k2_new_vs_employer_date(
                    employer_published(b.board, job), prev_look
                )
            if s.kept:
                claims = list(justify(s).to_dict()["claims"])
                loc = p.location_name or ""
                claims += [
                    {
                        "claim_id": "L1",
                        "statement": f"Listed on {b.board} at {b.fetched_at}.",
                        "label": SUPPORTED,
                        "field": "$list",
                        "quote": None,
                        "note": b.src_id,
                    },
                    {
                        "claim_id": "R1",
                        "statement": "The job is listed as remote.",
                        "label": SUPPORTED if "remote" in loc.lower() else CONTRADICTED,
                        "field": "$.location.name",
                        "quote": loc or None,
                        "note": "",
                    },
                    pay_claim(p.content_raw),
                ]
                if is_new:
                    claims.append(
                        {
                            "claim_id": "N1",
                            "statement": "New since our last look.",
                            "label": SUPPORTED,
                            "field": "$memory",
                            "quote": None,
                            "note": f"previous complete look {prev_look}",
                        }
                    )
                entry["claims"] = [self._check(c, b, job, entry) for c in claims]
            out[key] = entry
        return out

    def _check(
        self,
        c: dict[str, Any],
        b: Board,
        job: Mapping[str, Any],
        entry: Mapping[str, Any],
    ) -> dict[str, Any]:
        cid = c["claim_id"]
        if cid == "L1" and b.board.startswith("greenhouse/"):
            url = JOB_URL.format(t=b.board.split("/")[1], i=job["id"])
            st, _, err = self._get(url, per_job=True)
            res = (
                (checks_mod.PASS, "per-job 200")
                if st == 200
                else (checks_mod.CANNOT, f"not checked: {err}")
                if st is None
                else (checks_mod.FAIL, f"per-job {st} while on the list")
            )
            name = "K1"
        elif cid == "L1":
            name, res = (
                "K1",
                (
                    checks_mod.CANNOT,
                    "Ashby has no per-job endpoint on the allowed host",
                ),
            )
        elif cid == "N1":
            name, res = "K2", entry["K2"]
        elif cid == "R1":
            name, res = "K3", checks_mod.k3_remote(c["label"] == SUPPORTED, job)
        elif cid == "P1":
            name = "K5"
            res = checks_mod.k5_pay(tuple(c["value"]) if c["value"] else None, job)
            if res[0] != checks_mod.FAIL and c["quote"]:
                q = checks_mod.k4_quote_in_source(
                    c["quote"], source_texts(b.board, job)
                )
                res = q if q[0] == checks_mod.FAIL else res
        else:
            name, res = (
                "K4",
                checks_mod.k4_quote_in_source(
                    c.get("quote"), source_texts(b.board, job)
                ),
            )
        out = {**c, "check": {"name": name, "result": res[0], "detail": res[1]}}
        if res[0] == checks_mod.FAIL:
            out["label"], out["original_label"] = "failed_check", c["label"]
        return out

    # -- W7 -----------------------------------------------------------------------
    def records(
        self,
        base: dict[str, Any],
        b: Board,
        d: dict[str, Any],
        scored: dict[str, dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        """W7: the memory records this board's postings get, with their sources."""
        t, src = b.fetched_at, b.src_id
        derived = self._add_source(
            {"kind": "derived", "rule": "FILTER.md v0.3 + JS4 claims", "from": src}
        )
        out: dict[str, dict[str, Any]] = {}
        for key, p in d["listed"].items():
            old = base["postings"].get(key, {})
            job = b.jobs[p.index]
            rec = {
                "board": b.board,
                "title": memory_mod.fact(p.title.strip(), src, t),
                "status": memory_mod.fact("listed", src, t),
                "first_seen": old.get("first_seen") or memory_mod.fact(t, src, t),
                "last_listed": memory_mod.fact(t, src, t),
                "employer_published": memory_mod.fact(
                    employer_published(b.board, job), src, t
                ),
                "filter": memory_mod.fact(
                    {"score": scored[key]["score"], "kept": scored[key]["kept"]},
                    derived,
                    t,
                ),
            }
            if scored[key]["claims"]:
                rec["claims"] = memory_mod.fact(scored[key]["claims"], derived, t)
            out[key] = rec
        for key in d["missing"]:
            old = base["postings"][key]
            out[key] = {
                **old,
                "status": memory_mod.fact("missing", src, t),
                "missing_since": old.get("missing_since") or memory_mod.fact(t, src, t),
            }
        for key, gsrc in d["gone"].items():
            single = b.board.startswith("ashby/")
            out[key] = {
                **base["postings"][key],
                "status": memory_mod.fact("gone", gsrc, t),
                "gone_signals": memory_mod.fact(
                    "single_source" if single else "list+per-job", gsrc, t
                ),
            }
        return out

    def run(self) -> dict[str, Any]:
        """Runs W1-W7 once and returns the watcher's trace."""
        spec = load_filter(self.root / "FILTER.md")
        inputs = load_inputs(self.root)
        base = memory_mod.read_newest(self.mem_dir)
        self.steps.append("W1")
        boards = self.fetch_lists()
        diffs = {b.board: self.diff(base.doc, b) for b in boards if b.complete}
        self.steps.append("W4")
        scored = {
            b.board: self.claims(b, diffs[b.board], base.doc, spec, inputs)
            for b in boards
            if b.complete
        }
        self.steps += ["W5", "W6"]
        postings: dict[str, dict[str, Any]] = {}
        for b in boards:
            if b.complete:
                postings.update(
                    self.records(base.doc, b, diffs[b.board], scored[b.board])
                )
        if self.pause_before_write:
            time.sleep(self.pause_before_write)  # premortem trigger only
        owned = tuple(f"{b}/" for b in self.boards)
        result: dict[str, Any] = {"watcher": self.name, "base_version": base.version}
        try:
            snap, stale = memory_mod.write_with_rebase(
                self.mem_dir,
                base,
                postings,
                self.sources,
                writer=self.name,
                owned_prefixes=owned,
                run_id=self.run_id,
                max_attempts=self.plan.budget["max_write_attempts"],
            )
            result |= {
                "result": "accepted",
                "version": snap.version,
                "sha256": snap.sha256,
                "stale_writes_rejected": stale,
            }
        except (memory_mod.StaleWrite, memory_mod.ScopeViolation) as exc:
            result |= {
                "result": "memory_conflict"
                if isinstance(exc, memory_mod.StaleWrite)
                else exc.code,
                "detail": str(exc),
                "stale_writes_rejected": sum(
                    1
                    for e in _log_lines(self.mem_dir)
                    if e.get("run_id") == self.run_id
                    and e.get("writer") == self.name
                    and e["result"] == "stale_write_rejected"
                ),
            }
        self.steps.append("W7")
        accepted = result["result"] == "accepted"
        all_scored = [e for s in scored.values() for e in s.values()]
        claims = [c for e in all_scored for c in e["claims"]]
        new_keys = [k for d in diffs.values() for k in d["new"]]
        counts = {
            "fetched_total": sum(len(b.jobs) for b in boards),
            "boards_complete": sum(b.complete for b in boards),
            "boards_incomplete": sum(not b.complete for b in boards),
            "new": len(new_keys) if accepted else 0,
            "relisted": sum(len(d["relisted"]) for d in diffs.values())
            if accepted
            else 0,
            "still_listed": sum(len(d["still_listed"]) for d in diffs.values())
            if accepted
            else 0,
            "gone_confirmed": sum(len(d["gone"]) for d in diffs.values())
            if accepted
            else 0,
            "kept_new": sum(
                1
                for b in scored.values()
                for k, e in b.items()
                if e["kept"] and k in new_keys
            )
            if accepted
            else 0,
            "checks_failed": sum(
                c["check"]["result"] == checks_mod.FAIL for c in claims
            ),
            "stale_writes_rejected": result["stale_writes_rejected"],
        }
        trace = {
            "watcher": self.name,
            "run_id": self.run_id,
            "steps": self.steps,
            "source_kind": self.source_kind,
            "result": result,
            "counts": counts,
            "budget": {
                "requests": self.budget.requests,
                "per_job_checks": self.budget.checks,
                "stopped": self.budget.stopped,
                "unchecked_missing": sum(d["unchecked"] for d in diffs.values()),
            },
            "boards": [
                {k: v for k, v in b.source_entry(self.source_kind, self.root).items()}
                | {"jobs": len(b.jobs), "why_incomplete": b.why_incomplete}
                for b in boards
            ],
            "requests": self.requests,
            "k2_new": {
                k: e["K2"] for s in scored.values() for k, e in s.items() if "K2" in e
            },
            "claims": {
                k: e["claims"]
                for s in scored.values()
                for k, e in s.items()
                if e["claims"]
            },
        }
        (self.out_dir / "trace.json").write_text(
            json.dumps(trace, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (self.out_dir / "result.json").write_text(json.dumps(result, indent=1) + "\n")
        return trace


def _log_lines(folder: Path) -> list[dict[str, Any]]:
    path = folder / "writes.jsonl"
    return (
        [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    )


def seed(root: Path, plan: Plan, mem_dir: Path) -> memory_mod.Snapshot:
    """S0: memory v1 from the four named saved responses, labelled seeded."""
    postings: dict[str, dict[str, Any]] = {}
    sources: dict[str, dict[str, Any]] = {}
    for rel in plan.seed_files:
        path = root / rel
        body = path.read_bytes()
        meta = json.loads(
            path.with_name(path.name.replace(".json", ".meta.json")).read_text()
        )
        sha = hashlib.sha256(body).hexdigest()
        if sha != meta["sha256"]:
            raise AgentError(f"S0: {rel} SHA-256 differs from its meta file")
        board = f"{meta['provider']}/{meta['board']}"
        b = Board(
            board,
            meta["url"],
            meta["http_status"],
            None,
            meta["fetched_at_utc"],
            raw_path=path,
            sha256=sha,
        )
        validate_list(b, body, plan.min_postings[board])
        if not b.complete:
            raise AgentError(f"S0: {rel} fails E_validate: {b.why_incomplete}")
        entry = b.source_entry("seeded_from_saved", root)
        sid = memory_mod.source_id("seed", entry)
        sources[sid] = entry
        t = b.fetched_at
        for p in b.postings:
            job = b.jobs[p.index]
            postings[f"{board}/{p.posting_id}"] = {
                "board": board,
                "title": memory_mod.fact(p.title.strip(), sid, t),
                "status": memory_mod.fact("listed", sid, t),
                "first_seen": memory_mod.fact(t, sid, t),
                "last_listed": memory_mod.fact(t, sid, t),
                "employer_published": memory_mod.fact(
                    employer_published(board, job), sid, t
                ),
            }
    base = memory_mod.read_newest(mem_dir)
    if base.version != 0:
        raise AgentError(
            f"S0: memory already has v{base.version:04d}; seeding runs once"
        )
    doc = memory_mod.apply(base.doc, postings, sources)
    return memory_mod.write(
        mem_dir,
        base,
        doc,
        writer="seed",
        owned_prefixes=tuple(f"{b}/" for b in plan.min_postings),
        run_id="S0",
    )
