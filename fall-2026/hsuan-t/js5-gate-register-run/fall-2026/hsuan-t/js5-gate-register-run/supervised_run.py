#!/usr/bin/env python3
"""F7 supervised run: one run on the approved real shortlist, read once into a snapshot.

Usage (from the repository root):
    python fall-2026/hsuan-t/js5-gate-register-run/supervised_run.py [--seeded REASON]

Order, and why: the shortlist file is read exactly once, its raw bytes are written to
runs/supervised-<UTC stamp>/snapshot.json, the gate checks the fingerprint of *those bytes*
against APPROVAL.md `## Approved fingerprint`, and every later step works on the parsed
snapshot. The original file is never opened again, so an edit made after the gate said approve
cannot reach the run (time-of-check equals time-of-use).

The run only checks whether each approved posting is still open on its board with a GET to a
host on the Policy allow-list (job_agent/common/policy.py). It never applies, mails, messages or
logs in. `--seeded REASON` skips the network and says why on run.log's first line.

Exit 0 when the gate approves and the run finishes; 3 when the gate does not approve (the run
stops after writing gate-decision.txt); 2 when the inputs cannot be read.
"""

import argparse
import http.client
import json
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

# Run as a script, Python puts this folder first on sys.path, so gate/ imports directly.
from gate.decide import Approval, Decision, decide
from gate.fingerprint import fingerprint_postings

JS5_DIR = Path(__file__).resolve().parent
ACTION = "fetch"
SCOPE_ACTIONS = frozenset({"fetch", "judge", "write"})
ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io", "api.ashbyhq.com"})
Fetch = Callable[[str], tuple[int, bytes]]


def repo_root(start: Path) -> Path:
    for folder in (start, *start.parents):
        if (folder / ".git").exists():
            return folder
    raise SystemExit("no git repository above " + str(start))


def h2_value(text: str, name: str) -> str:
    """The first non-empty line under `## <name>` in a Markdown file, or ''."""
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                return ""
            inside = line[3:].strip().lower().startswith(name.lower())
        elif inside and line.strip():
            return line.strip().strip("*_`> ").strip()
    return ""


def clearance_time(root: Path, approval_rel: str) -> datetime | None:
    """Committer time of the first commit whose APPROVAL.md names a person under Cleared by:
    the moment the approval was given, which the 72-hour expiry counts from."""
    log = subprocess.run(["git", "log", "--reverse", "--topo-order", "--format=%H %cI", "--", approval_rel],
                         cwd=root, capture_output=True, text=True)
    for line in log.stdout.splitlines():
        sha, stamp = line.split(" ", 1)
        shown = subprocess.run(["git", "show", f"{sha}:{approval_rel}"], cwd=root, capture_output=True, text=True)
        if shown.returncode == 0 and h2_value(shown.stdout, "Cleared by") not in ("", "PENDING"):
            return datetime.fromisoformat(stamp.strip())
    return None


def read_approval(text: str, approved_at: datetime | None, boards: set[str]) -> Approval:
    """Scope says the boards are those of the shortlist the person approved, so the approved
    boards are the snapshot's own boards; the actions are the Scope list."""
    return Approval(cleared_by=h2_value(text, "Cleared by"),
                    approved_fingerprint=h2_value(text, "Approved fingerprint"),
                    approved_at=approved_at, actions=SCOPE_ACTIONS, boards=frozenset(boards))


def status_url(posting: dict) -> str | None:
    """The read-only board API URL that says whether this posting is still open."""
    host = urlparse(str(posting.get("url", ""))).hostname or ""
    board, pid = posting.get("board"), posting.get("posting_id")
    if "greenhouse" in host:
        return f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{pid}"
    if "ashbyhq" in host:
        return f"https://api.ashbyhq.com/posting-api/job-board/{board}"
    return None


def http_get(url: str) -> tuple[int, bytes]:
    if urlparse(url).scheme != "https" or urlparse(url).hostname not in ALLOWED_HOSTS:
        raise ValueError("refused: host not on the Policy allow-list: " + url)
    request = urllib.request.Request(url, method="GET", headers={"User-Agent": "js5-supervised-run"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as err:
        return err.code, b""


def posting_state(posting: dict, url: str, code: int, body: bytes) -> str:
    if code == 404:
        return "closed"
    if code != 200:
        return f"unknown (HTTP {code})"
    if "ashbyhq" in url:
        jobs = json.loads(body or b"{}").get("jobs", [])
        return "open" if any(str(j.get("id")) == str(posting.get("posting_id")) for j in jobs) else "closed"
    return "open"


def check_postings(postings: list[dict], fetch: Fetch | None, log: list[str]) -> list[str]:
    """Process the snapshot's postings, in snapshot order; return the ids processed."""
    cache: dict[str, tuple[int, bytes]] = {}
    done = []
    for posting in postings:
        pid = str(posting.get("posting_id"))
        url = status_url(posting)
        if fetch is None or url is None:
            log.append(f"posting {posting.get('board')} {pid}: not fetched ({'seeded' if fetch is None else 'no board API'})")
        else:
            if url not in cache:
                log.append(f"GET {url}")
                try:
                    cache[url] = fetch(url)
                except (OSError, ValueError, http.client.HTTPException) as err:
                    cache[url] = (0, str(err).encode())
            code, body = cache[url]
            state = posting_state(posting, url, code, body) if code else f"error ({body.decode()[:80]})"
            log.append(f"posting {posting.get('board')} {pid}: {state}")
        done.append(pid)
    return done


def run(root: Path, out_root: Path, now: datetime, fetch: Fetch | None, seeded_reason: str = "",
        shortlist_rel: str = "shortlist/shortlist.json",
        after_gate: Callable[[], None] | None = None) -> tuple[Decision, list[str], Path]:
    js5_rel = JS5_DIR.relative_to(root).as_posix() if JS5_DIR.is_relative_to(root) else ""
    approval_path = root / js5_rel / "APPROVAL.md" if js5_rel else JS5_DIR / "APPROVAL.md"
    raw = (root / shortlist_rel).read_bytes()          # the one and only read of the shortlist
    stamp = now.strftime("%Y-%m-%dT%H%M%SZ")
    out = out_root / f"supervised-{stamp}"
    out.mkdir(parents=True, exist_ok=False)
    (out / "snapshot.json").write_bytes(raw)
    snapshot = json.loads(raw.decode("utf-8"))
    postings = snapshot["postings"]
    fingerprint = fingerprint_postings(postings)
    approval_text = approval_path.read_text(encoding="utf-8")
    approval = read_approval(approval_text, clearance_time(root, f"{js5_rel}/APPROVAL.md"),
                             {str(p.get("board")) for p in postings})
    decision = decide(approval, fingerprint, now, ACTION, {str(p.get("board")) for p in postings})
    (out / "gate-decision.txt").write_text(
        f"decision: {decision.outcome}\nreason: {decision.reason}\n"
        f"snapshot fingerprint: {fingerprint}\n"
        f"approved fingerprint: {approval.approved_fingerprint.lower()}\n"
        f"cleared by: {approval.cleared_by}\napproved at: {approval.approved_at}\n"
        f"checked at: {now.isoformat()}\nsource: {shortlist_rel} read once into snapshot.json\n",
        encoding="utf-8")
    head = "LIVE" if fetch is not None else "SEEDED"
    log = [f"{head} {now.isoformat()} supervised run on snapshot.json ({len(postings)} postings)"]
    if fetch is None:
        log.append(f"reason: {seeded_reason or 'no network requested'}")
    log.append(f"gate: {decision.outcome} - {decision.reason}")
    done: list[str] = []
    if decision.outcome == "approve":
        if after_gate is not None:
            after_gate()
        done = check_postings(postings, fetch, log)
        log.append(f"done: {len(done)} postings checked; no apply, mail, message or login was attempted")
    else:
        log.append("stopped: the gate did not approve; no posting was processed")
    (out / "run.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    return decision, done, out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeded", metavar="REASON", default="", help="skip the network and say why")
    args = parser.parse_args(argv)
    root = repo_root(JS5_DIR)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    try:
        decision, done, out = run(root, JS5_DIR / "runs", now, None if args.seeded else http_get, args.seeded)
    except (OSError, ValueError, KeyError) as err:
        print(f"cannot start the supervised run: {err}", file=sys.stderr)
        return 2
    print(f"{decision.outcome}: {decision.reason}")
    print(f"processed {len(done)} postings; record in {out.relative_to(root)}")
    return 0 if decision.outcome == "approve" else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
