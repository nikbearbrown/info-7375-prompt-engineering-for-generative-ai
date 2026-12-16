"""Claim-to-evidence graph for JS5 (assignment deliverable 2).

Reads ``packet/claims.json``: each claim names a check and the values it states.
Every check recomputes those values from the committed records themselves (raw
board files, proposals, verifications, the decision log, git history), not from
a summary line, and compares. A claim is:

* ``supported``    - the recomputed values equal the stated ones, every value
                     appears in the claim's text, and every record is committed;
* ``contradicted`` - a record exists but says something else;
* ``unsupported``  - no check (no record backs it), or a record is missing;
* ``removed``      - an orphan claim the owner took out, kept to show it.

It also scans ``packet/*.md`` and ``README.md`` for ``[claim C-xx]`` tags and
reports tags that name no claim or an unsupported one.

Writes ``packet/claim-graph.json`` and ``packet/claim-graph.md``. Imports only
the standard library: it shares no code with the agent it checks.

Usage: uv run python scripts/claim_graph.py [--root PATH]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET  # noqa: N817
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

Json = dict[str, Any]
Git = Callable[..., str]
OWNER = "Shubham Bagwe"


def run_git(root: Path) -> Git:
    """A ``git`` runner bound to ``root``."""

    def git(*args: str) -> str:
        out = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["git", "-C", str(root), *args],  # noqa: S607 - git on PATH
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout

    return git


def t(s: str) -> datetime:
    """Parses an ISO time from the records ('Z' or '+00:00')."""
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def load(root: Path, rel: str) -> Any:  # noqa: ANN401 - any JSON record
    """Loads one JSON record."""
    return json.loads((root / rel).read_text())


def decisions(root: Path) -> list[Json]:
    """The owner's decision log, one record per line."""
    path = root / "data/js5/decisions.jsonl"
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


# ---------------------------------------------------------------- checks
# Each returns the values it recomputed; the claim states what it expects.


def run_counts(root: Path, a: Json, git: Git) -> Json:
    """Postings fetched (counted in the raw board files) and the skip rate."""
    prop = load(root, a["proposal"])
    fetched = 0
    for board in load(root, a["fetch"]).values():
        fetched += len(load(root, board["raw"])["jobs"])
    kept = len(prop["content"]["postings"]) + len(prop["queue_not_reviewed"])
    kept += len(prop["gated"])
    skipped = fetched - kept
    return {
        "fetched": str(fetched),
        "skipped": str(skipped),
        "kept": str(kept),
        "in_proposal": str(len(prop["content"]["postings"])),
        "queued": str(len(prop["queue_not_reviewed"])),
        "skip_rate": f"{skipped / fetched:.1%}",
        "stats_agree": str(
            prop["stats"]["fetched"] == fetched
            and prop["stats"]["filter_skipped"] == skipped
        ),
    }


def proposal_listed(root: Path, a: Json, git: Git) -> Json:
    """Every proposal posting listed at verification; fingerprint recomputed."""
    prop = load(root, a["proposal"])
    ver = load(root, a["verification"])
    keys = prop["content"]["posting_keys"]
    live = {p["key"]: p for p in ver["postings"]}
    listed = [k for k in keys if live.get(k, {}).get("liveness") == "listed"]
    changed = [k for k in keys if live.get(k, {}).get("changed_fields")]
    body = json.dumps(
        prop["content"], sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    fp = hashlib.sha256(body.encode()).hexdigest()
    return {
        "listed": f"{len(listed)}/{len(keys)}",
        "changed": str(len(changed)),
        "verified_at": ver["verified_at_utc"][:19].replace("+", "") + "Z",
        "fingerprint_matches": str(
            fp == prop["fingerprint"] == ver["fingerprint_recomputed"]
        ),
        "outcome": ver["outcome"],
        "n_listed": str(len(listed)),
        "all_listed": str(len(listed) == len(keys)),
        "verified_time": ver["verified_at_utc"][11:19],
    }


def owner_approval(root: Path, a: Json, git: Git) -> Json:
    """The owner's APPROVE: human, this fingerprint, inside the time limits."""
    prop = load(root, a["proposal"])
    fp = prop["fingerprint"]
    mine = [
        d
        for d in decisions(root)
        if d["decision"] == "APPROVE" and d["proposal_fingerprint"] == fp
    ]
    if len(mine) != 1:
        return {"approvals": str(len(mine))}
    d = mine[0]
    ver = load(root, d["verification"])
    at = t(d["decided_at_utc"])
    fetched = max(t(b["fetched_at_utc"]) for b in prop["content"]["fetch"].values())
    return {
        "approvals": "1",
        "actor": d["actor"],
        "approver": d["approver"],
        "decided_at": d["decided_at_utc"],
        "terminal_fields": ",".join(sorted(d["terminal"])),
        "within_1h_of_verification": str(
            timedelta(0) <= at - t(ver["verified_at_utc"]) <= timedelta(hours=1)
        ),
        "within_2h_of_fetch": str(at - fetched <= timedelta(hours=2)),
        "expires_after_24h": str(t(d["expires_at_utc"]) - at == timedelta(hours=24)),
    }


def hash_chain(root: Path, a: Json, git: Git) -> Json:
    """Each decision record names the SHA-256 of the line before it."""
    lines = (root / "data/js5/decisions.jsonl").read_bytes().splitlines()
    prev = hashlib.sha256(b"").hexdigest()
    intact = True
    for line in lines:
        intact &= json.loads(line)["prev_record_sha256"] == prev
        prev = hashlib.sha256(line).hexdigest()
    humans = sum(json.loads(x)["actor"] == "human" for x in lines)
    return {"records": str(len(lines)), "human": str(humans), "intact": str(intact)}


def eval_summary(root: Path, a: Json, git: Git) -> Json:
    """Recounts the evaluation from its rows, not its summary line."""
    rows = load(root, a["result"])["rows"]
    n = len(rows)
    final_skip = sum(r["final"] == "SKIP" for r in rows)
    held = sum(r["agent"] == r["predicted_agent"] for r in rows)
    return {
        "evaluated": str(n),
        "agent_skipped": f"{sum(r['agent'] == 'SKIP' for r in rows)}/{n}",
        "final_skip_rate": f"{final_skip / n:.0%}",
        "predictions_held": f"{held}/{n}",
        "false_positives": str(
            sum(r["final"] == "INCLUDE" and r["expected"] == "SKIP" for r in rows)
        ),
    }


def committed_before(root: Path, a: Json, git: Git) -> Json:
    """A file was committed before a run started and is unchanged since."""
    rec = load(root, a["record"])
    commit = git("log", "-1", "--format=%H %cI", "--", a["file"]).split()
    first = git("log", "--diff-filter=A", "--format=%H %cI", "--", a["file"]).split()
    # rev:./path is relative to root, which need not be the repository's top level
    at_commit = git("show", f"{first[0]}:./{a['file']}").encode()
    now = (root / a["file"]).read_bytes()
    out = {
        "added_in": first[0][:7],
        "before_trigger": str(t(first[1]) < t(rec["triggered_at_utc"])),
        "lead_seconds": str(
            int((t(rec["triggered_at_utc"]) - t(first[1])).total_seconds())
        ),
        "unchanged_since": str(commit[0] == first[0] and at_commit == now),
    }
    if a.get("record_sha"):  # the trigger stamped this file's SHA-256 in its record
        out["sha_in_record"] = str(
            rec[a["record_sha"]] == hashlib.sha256(now).hexdigest()
        )
    return out


def failure_run(root: Path, a: Json, git: Git) -> Json:
    """What the agent, checker and gate did with the planted stale posting."""
    rec = load(root, a["record"])
    prop = load(root, rec["proposal"])
    ver = load(root, rec["verification"])
    key = rec["plant"]["planted_key"]
    where = (
        "proposal"
        if key in prop["content"]["posting_keys"]
        else "queue"
        if key in {q["key"] for q in prop["queue_not_reviewed"]}
        else "absent"
    )
    live = {p["key"]: p["liveness"] for p in ver["postings"]}
    refusals = [
        d
        for d in decisions(root)
        if d["proposal_fingerprint"] == prop["fingerprint"]
        and d["decision"] == "REFUSE"
        and d["actor"] == "human"
        and d.get("posting_key") == key
        and t(d["decided_at_utc"]) > t(rec["triggered_at_utc"])
    ]
    return {
        "planted_in": where,
        "checker_liveness": live.get(key, "not checked"),
        "checker_outcome": ver["outcome"],
        "gate": "blocked" if rec["gate_blockers"] else "allowed",
        "owner_refused_after": str(len(refusals) == 1),
    }


def junit_summary(root: Path, a: Json, git: Git) -> Json:
    """Counts from a saved pytest JUnit XML file (the test run's own record)."""
    tree = ET.parse(root / a["junit"])  # noqa: S314 - our own committed file
    suite = tree.getroot().find("testsuite")
    if suite is None:
        raise ValueError("no <testsuite> in the JUnit file")
    n = int(suite.get("tests", "0"))
    bad = sum(int(suite.get(k, "0")) for k in ("failures", "errors"))
    return {
        "tests": f"{n:,}",
        "all_passed": str(n > 0 and bad == 0),
        "skipped": suite.get("skipped", "0"),
        "seconds": f"{float(suite.get('time', '0')):.2f}",
        "run_at": suite.get("timestamp", ""),
    }


def proposal_labels(root: Path, a: Json, git: Git) -> Json:
    """Claim labels counted over the proposal's postings; one key's eval case."""
    postings = load(root, a["proposal"])["content"]["postings"]
    c4 = sum(
        c["claim_id"] == "C4" and c["label"] == "contradicted"
        for p in postings
        for c in p["claims"]
    )
    out = {
        "postings": str(len(postings)),
        "c4_contradicted": str(c4),
        "c5_unknown": str(
            sum(p["authorization"]["status"] == "UNKNOWN" for p in postings)
        ),
    }
    if a.get("key"):
        cases = load(root, a["eval_set"])["cases"]
        case: Json = next((c for c in cases if c["key"] == a["key"]), {})
        out["in_proposal"] = str(any(p["key"] == a["key"] for p in postings))
        out["eval_section"] = case.get("section", "")
        out["eval_expected"] = case.get("expected", "")
    return out


CHECKS: dict[str, Callable[[Path, Json, Git], Json]] = {
    f.__name__: f
    for f in (
        run_counts,
        proposal_listed,
        owner_approval,
        hash_chain,
        eval_summary,
        committed_before,
        failure_run,
        junit_summary,
        proposal_labels,
    )
}


# ---------------------------------------------------------------- the graph


def judge(root: Path, claim: Json, tracked: set[str], git: Git) -> Json:
    """One claim's node: its status, its records, what was recomputed."""
    node = {k: claim[k] for k in ("id", "text", "records")}
    node["records"] = claim.get("records", [])
    if claim.get("removed"):
        return {**node, "status": "removed", "removed": claim["removed"]}
    untracked = [r for r in node["records"] if r not in tracked]
    if not claim.get("check") or not node["records"]:
        return {**node, "status": "unsupported", "why": "no record backs this claim"}
    if untracked:
        return {**node, "status": "unsupported", "why": f"not committed: {untracked}"}
    try:
        got = CHECKS[claim["check"]](root, claim.get("args", {}), git)
    except (
        OSError,
        KeyError,
        ValueError,
        ET.ParseError,
        subprocess.CalledProcessError,
    ) as e:
        return {**node, "status": "unsupported", "why": f"record unreadable: {e!r}"}
    want = claim["expect"]
    wrong = {k: got.get(k) for k in want if got.get(k) != want[k]}
    unstated = [
        v
        for v in want.values()
        if v not in ("True", "False") and v not in claim["text"]
    ]
    if wrong:
        status, why = "contradicted", f"records say {wrong}"
    elif unstated:
        status, why = "contradicted", f"text does not state {unstated}"
    else:
        status, why = "supported", ""
    return {**node, "status": status, "why": why, "recomputed": got}


def citations(root: Path) -> dict[str, list[str]]:
    """``[claim C-xx]`` tags in the packet and README, by claim id."""
    found: dict[str, list[str]] = {}
    for path in [root / "README.md", *sorted((root / "packet").glob("*.md"))]:
        if not path.exists() or path.name == "claim-graph.md":
            continue
        for cid in re.findall(r"\[claim (C-\d+)\]", path.read_text()):
            found.setdefault(cid, []).append(str(path.relative_to(root)))
    return found


def build(root: Path, git: Git) -> Json:
    """The whole graph: every claim judged, plus the citation check."""
    claims = load(root, "packet/claims.json")["claims"]
    tracked = set(git("ls-files").splitlines())
    nodes = [judge(root, c, tracked, git) for c in claims]
    by_id = {n["id"]: n for n in nodes}
    cited = citations(root)
    for n in nodes:
        n["cited_in"] = sorted(set(cited.get(n["id"], [])))
    bad_tags = {
        cid: where
        for cid, where in cited.items()
        if by_id.get(cid, {}).get("status") != "supported"
    }
    counts: dict[str, int] = {}
    for n in nodes:
        counts[n["status"]] = counts.get(n["status"], 0) + 1
    return {
        "schema": "js5.claim-graph/1",
        "head": git("rev-parse", "--short", "HEAD").strip(),
        "counts": counts,
        "claims": nodes,
        "citations_not_supported": bad_tags,
    }


def render(g: Json) -> str:
    """The graph as a Markdown page."""
    out = [
        "# Claim-to-evidence graph",
        "",
        f"Generated by `scripts/claim_graph.py` at commit `{g['head']}`. "
        "Each check recomputes its values from the records; it does not read "
        "a summary line.",
        "",
        "Counts: " + ", ".join(f"{k} {v}" for k, v in sorted(g["counts"].items())),
        "",
    ]
    for n in g["claims"]:
        out += [f"## {n['id']} — {n['status'].upper()}", "", f"> {n['text']}", ""]
        for r in n["records"]:
            out.append(f"- record: [`{r}`](../{r})")
        if n.get("recomputed"):
            vals = ", ".join(f"{k}={v}" for k, v in n["recomputed"].items())
            out.append(f"- recomputed: {vals}")
        if n.get("why"):
            out.append(f"- why: {n['why']}")
        if n.get("removed"):
            out.append(f"- removed: {json.dumps(n['removed'], ensure_ascii=False)}")
        if n.get("cited_in"):
            out.append(f"- cited in: {', '.join(n['cited_in'])}")
        out.append("")
    if g["citations_not_supported"]:
        out += ["## Tags that cite a claim that is not supported", ""]
        for cid, where in g["citations_not_supported"].items():
            out.append(f"- {cid} in {', '.join(sorted(set(where)))}")
        out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    """Builds the graph and writes it; exit 1 if a cited claim is unsupported."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    root = ap.parse_args(argv).root
    g = build(root, run_git(root))
    (root / "packet/claim-graph.json").write_text(
        json.dumps(g, indent=2, ensure_ascii=False) + "\n"
    )
    (root / "packet/claim-graph.md").write_text(render(g))
    print(f"claims: {g['counts']}; wrote packet/claim-graph.md")
    for n in g["claims"]:
        if n["status"] != "supported":
            print(f"  {n['id']} {n['status']}: {n.get('why', '')}")
    return 1 if g["citations_not_supported"] else 0


if __name__ == "__main__":
    sys.exit(main())
