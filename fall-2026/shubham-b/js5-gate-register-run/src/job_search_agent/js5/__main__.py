"""JS5 command line: ``uv run python -m job_search_agent.js5 <command>``.

  propose                  live fetch of the four boards -> fingerprinted proposal
  status PROPOSAL          does a recorded human APPROVE still count?
  approve PROPOSAL         the owner's approval: interactive terminal only
                           (APPROVAL.md §2.3)
  decide PROPOSAL ACTION   the owner's refuse / defer / escalate / resolve /
                           revoke
                           (terminal only)
  eval                     the APPROVAL.md §5 evaluation set -> skip rates
  trigger                  the FAILURE_PREDICTION.md controlled failure, steps 1-9

The independent check is a separate program that imports nothing from this package:
``uv run python scripts/js3_liveness.py --proposal PROPOSAL``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from job_search_agent.js3.claims import justify
from job_search_agent.js3.corpus import load_corpus, load_inputs
from job_search_agent.js3.filter import load_filter, score
from job_search_agent.js4.watcher import live_getter
from job_search_agent.js5 import gate
from job_search_agent.js5.gate import DATA, OWNER, iso, now_utc
from job_search_agent.resume import default_project_root

PREDICTION = "FAILURE_PREDICTION.md"
PLANTED_KEY = (
    "ashby/ramp/42527ca9-03b9-499e-a5c4-18e4245af138"  # FAILURE_PREDICTION.md §2
)
CHECKER = "scripts/js3_liveness.py"


def _load(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def _rel(root: Path, p: Path) -> str:
    return p.resolve().relative_to(root.resolve()).as_posix()


def _interactive() -> bool:
    """§2.3: both ends must be a real terminal; a pipe, file or agent shell is not."""
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except (AttributeError, ValueError, OSError):
        return False


def _gate_record(
    root: Path, proposal: dict[str, Any], decision: str, reasons: list[str]
) -> None:
    gate.append_decision(
        root,
        {
            "proposal_id": proposal["content"]["proposal_id"],
            "proposal_fingerprint": proposal["fingerprint"],
            "decision": decision,
            "actor": "gate",
            "approver": None,
            "decided_at_utc": iso(now_utc()),
            "expires_at_utc": None,
            "reason": "; ".join(reasons),
        },
    )


# ---------------------------------------------------------------- propose


def propose(root: Path, inputs: Path | None = None, out: Path | None = None) -> Path:
    """Builds a proposal from a live fetch, or from a saved run folder (``inputs``)."""
    now = now_utc()
    if inputs is None:
        run_dir = root / DATA / "runs" / now.strftime("%Y-%m-%dT%H-%M-%SZ")
        meta = gate.fetch_boards(live_getter(), root, run_dir, now)
        (run_dir / "fetch.json").write_text(
            json.dumps(meta, indent=2) + "\n", encoding="utf-8"
        )
    else:
        meta = _load(inputs / "fetch.json")
    corpus = gate.corpus_from_run(root, meta)
    built = gate.build_proposal(
        corpus, meta, load_filter(root / "FILTER.md"), root, now
    )
    path = gate.save_proposal(root, built.proposal, out)
    s = built.stats
    skipped = s["filter_skipped"] + s["gate_refused"] + s["gate_escalated"]
    print(
        f"proposal {built.proposal['content']['proposal_id']}  "
        f"fingerprint {built.proposal['fingerprint']}"
    )
    print(f"boards complete: { {b: f.get('complete') for b, f in meta.items()} }")
    print(
        f"evaluated {s['fetched']}: filter skipped {s['filter_skipped']}, "
        f"kept {s['filter_kept']}; "
        f"gate refused {s['gate_refused']}, escalated {s['gate_escalated']}; "
        f"eligible {s['eligible']} "
        f"-> {s['in_proposal']} in the proposal, "
        f"{s['queued_not_reviewed']} queued NOT REVIEWED"
    )
    print(
        f"skip rate of this run: {skipped}/{s['fetched']} = "
        f"{skipped / max(s['fetched'], 1):.1%}"
    )
    print(f"review page: {_rel(root, path.with_suffix('.md'))}")
    print(f"next: uv run python {CHECKER} --proposal {_rel(root, path)}")
    return path


# ------------------------------------------------------- status / approve / decide


def cmd_status(root: Path, path: Path) -> int:
    """Print whether a recorded human APPROVE still counts."""
    proposal = _load(path)
    state, reasons = gate.status(root, proposal, now_utc())
    print(
        f"{state}  {proposal['content']['proposal_id']}  {proposal['fingerprint'][:12]}"
    )
    for r in reasons:
        print(f"  {r}")
    blocked = gate.blockers(root, proposal, now_utc())
    if state == "NO_APPROVAL":
        print(
            "approvable now: "
            + ("no" if blocked else "yes, by the owner at a terminal")
        )
        for o, r in blocked:
            print(f"  {o}: {r}")
    return 0 if state == "VALID" else 1


def cmd_approve(root: Path, path: Path) -> int:
    """The owner's APPROVE. Fails closed: no terminal, wrong prefix, or any blocker."""
    proposal = _load(path)
    fp = proposal["fingerprint"]
    if not _interactive():
        _gate_record(
            root,
            proposal,
            "REFUSE",
            ["approval attempted without an interactive terminal (T1)"],
        )
        print(
            "REFUSED: approve needs an interactive terminal (APPROVAL.md §2.3). "
            "No approval recorded."
        )
        return 3
    if _blocked(root, proposal):
        return 2
    print(gate.render(proposal))
    print(f"Proposal {proposal['content']['proposal_id']}\nFingerprint {fp}")
    typed = input(
        "Type the first 8 characters of the fingerprint to APPROVE "
        "(anything else cancels): "
    )
    if typed.strip() != fp[:8]:
        _gate_record(
            root, proposal, "REFUSE", ["fingerprint confirmation did not match (T2)"]
        )
        print("Not approved: the confirmation did not match. No approval recorded.")
        return 4
    reason = input("Reason (one line): ").strip()
    now = now_utc()  # after the owner typed: the record's time, and a recheck
    if _blocked(root, proposal, now):
        return 2
    found = gate.latest_verification(root, fp)
    rec = gate.append_decision(
        root,
        {
            "proposal_id": proposal["content"]["proposal_id"],
            "proposal_fingerprint": fp,
            "decision": "APPROVE",
            "actor": "human",
            "approver": OWNER,
            "terminal": {"tty": _tty()},  # no OS login: REGISTER.md §1 minimisation
            "decided_at_utc": iso(now),
            "expires_at_utc": iso(now + gate.APPROVAL_TTL),
            "reason": reason,
            "verification": _rel(root, found[0]) if found else None,
        },
    )
    print(
        f"APPROVED by {OWNER} at {rec['decided_at_utc']}; "
        f"expires {rec['expires_at_utc']}."
    )
    return 0


def _blocked(root: Path, proposal: dict[str, Any], now: datetime | None = None) -> bool:
    """Records and prints the gate's refusal if anything blocks approval now."""
    blocked = gate.blockers(root, proposal, now or now_utc())
    if not blocked:
        return False
    worst = next(
        o for o in ("REFUSE", "ESCALATE", "DEFER") if any(b[0] == o for b in blocked)
    )
    _gate_record(root, proposal, worst, [f"{o}: {r}" for o, r in blocked])
    print(f"{worst}: approval is not possible now. No approval recorded.")
    for o, r in blocked:
        print(f"  {o}: {r}")
    return True


def cmd_decide(
    root: Path, path: Path, action: str, reason: str, key: str | None
) -> int:
    """The owner's non-approval decision, recorded append-only (§2.2, §4, §7)."""
    proposal = _load(path)
    if not _interactive():
        print(
            "Not recorded: owner decisions need an interactive terminal "
            "(APPROVAL.md §2.3)."
        )
        return 3
    if key and key not in proposal["content"]["posting_keys"] + [
        q["key"] for q in proposal["queue_not_reviewed"]
    ] + [g["key"] for g in proposal["gated"]]:
        print(f"Not recorded: {key} is not in this proposal.")
        return 2
    if (
        action == "revoke" and key
    ):  # review F10(c): an approval covers the whole proposal
        print(
            "Not recorded: an approval covers the whole proposal, so revoke takes no "
            "--key. Use `decide refuse --key` to hold one posting."
        )
        return 2
    if action == "resolve" and not any(
        d.get("posting_key") == key and d["decision"] != "REFUSE" and not resolved
        for d, resolved in gate.hold_records(root, proposal)
    ):
        print(
            f"Not recorded: no open ESCALATE or DEFER on {key or 'the whole proposal'}"
            " (a REFUSE is never resolved; make a new proposal)."
        )
        return 2
    rec = gate.append_decision(
        root,
        {
            "proposal_id": proposal["content"]["proposal_id"],
            "proposal_fingerprint": proposal["fingerprint"],
            "decision": action.upper(),
            "actor": "human",
            "approver": OWNER,
            "terminal": {"tty": _tty()},  # no OS login: REGISTER.md §1 minimisation
            "posting_key": key,
            "decided_at_utc": iso(now_utc()),
            "expires_at_utc": None,
            "reason": reason,
        },
    )
    print(
        f"{rec['decision']} recorded for {key or 'the whole proposal'} "
        f"at {rec['decided_at_utc']}."
    )
    return 0


def _tty() -> str | None:
    try:
        return os.ttyname(0)
    except OSError:
        return None


# ---------------------------------------------------------------- eval (§5)


def cmd_eval(root: Path) -> int:
    """Raw agent result on saved data, then the final result after the live checker."""
    spec_path = root / DATA / "eval_set.json"
    cases = _load(spec_path)["cases"]
    corpus = load_corpus(root)
    by_key = corpus.by_key()
    spec = load_filter(root / "FILTER.md")
    inputs = load_inputs(root)
    now = now_utc()
    rows: list[dict[str, Any]] = []
    included: list[dict[str, Any]] = []
    for case in cases:
        e = by_key[case["key"]]
        s = score(e.posting, e.key, e.board, spec, inputs)
        row: dict[str, Any] = {
            **case,
            "saved_raw": e.raw_rel,
            "score": s.total,
            "kept": s.kept,
        }
        if not s.kept:
            row.update(
                agent="SKIP", agent_reason=f"filter v{spec.version}: score {s.total}"
            )
        else:
            p = gate.posting_content(e, s, root)
            outcome, why = gate.gate_outcome(p)
            labels = {c.claim_id: c.label for c in justify(s).claims}
            row.update(c3=labels.get("C3"), c4=labels.get("C4"), c5=labels.get("C5"))
            if outcome == "ELIGIBLE":
                row.update(agent="INCLUDE", agent_reason=why)
                included.append(p)
            else:
                row.update(agent="SKIP", agent_reason=f"{outcome}: {why}")
        rows.append(row)
    folder = root / DATA / "eval" / now.strftime("%Y-%m-%dT%H-%M-%SZ")
    folder.mkdir(parents=True, exist_ok=True)
    liveness: dict[str, str] = {}
    if included:  # the agent's INCLUDEs go to the independent checker, live
        content = {
            "proposal_id": f"EVAL-{now.strftime('%Y%m%dT%H%M%SZ')}",
            "created_at_utc": iso(now),
            "board_scope": list(gate.BOARDS),
            "fetch": {},
            "filter_version": spec.version,
            "posting_keys": [p["key"] for p in included],
            "postings": included,
        }
        probe = folder / "included.json"
        probe.write_text(
            json.dumps(
                {
                    "content": content,
                    "fingerprint": gate.fingerprint(content),
                    "queue_not_reviewed": [],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        ver = folder / "verification.json"
        subprocess.run(  # noqa: S603 - fixed argv, no shell
            [
                sys.executable,
                str(root / CHECKER),
                "--proposal",
                str(probe),
                "--out",
                str(ver),
            ],
            check=False,
        )
        liveness = {r["key"]: r["liveness"] for r in _load(ver)["postings"]}
    for row in rows:
        live = liveness.get(row["key"])
        row["liveness_now"] = live
        if row["agent"] == "SKIP":
            row["final"] = "SKIP"
        elif live == "missing":
            row["final"], row["final_reason"] = (
                "SKIP",
                "independent checker: not listed now",
            )
        elif live == "listed":
            row["final"], row["final_reason"] = (
                "INCLUDE",
                "listed now; no C3/C5 contradiction",
            )
        else:
            row["final"], row["final_reason"] = (
                "DEFER",
                "independent checker could not tell",
            )
        row["agent_matches_prediction"] = row["agent"] == row["predicted_agent"]
        row["final_matches_expected"] = row["final"] == row["expected"]
    n = len(rows)
    summary = {
        "evaluated": n,
        "raw_agent_skipped": sum(r["agent"] == "SKIP" for r in rows),
        "final": dict(Counter(r["final"] for r in rows)),
        "final_skip_rate": sum(r["final"] == "SKIP" for r in rows) / n,
        "false_positives": [
            r["key"]
            for r in rows
            if r["final"] == "INCLUDE" and r["expected"] == "SKIP"
        ],
        "false_negatives": [
            r["key"]
            for r in rows
            if r["final"] == "SKIP" and r["expected"] == "INCLUDE"
        ],
        "predictions_held": sum(r["agent_matches_prediction"] for r in rows),
    }
    (folder / "result.json").write_text(
        json.dumps(
            {
                "run_at_utc": iso(now),
                "eval_set": _rel(root, spec_path),
                "summary": summary,
                "rows": rows,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    for r in rows:
        print(
            f"{r['section']:5} {r['key'][:48]:48} agent {r['agent']:7} "
            f"(predicted {r['predicted_agent']}) "
            f"live {r['liveness_now']} -> final {r['final']} (expected {r['expected']})"
        )
    print(
        f"raw agent skipped {summary['raw_agent_skipped']}/{n}; final skip rate "
        f"{summary['final_skip_rate']:.0%}; "
        f"predictions held {summary['predictions_held']}/{n}; "
        f"false positives {len(summary['false_positives'])}; "
        f"wrote {_rel(root, folder / 'result.json')}"
    )
    return 0


# ------------------------------------------------------- trigger (controlled failure)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        ["git", *args],  # noqa: S607 - git on PATH, fixed args
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()


def plant_fixture(
    root: Path, latest: Path, fixture: Path, isolated: bool
) -> dict[str, Any] | None:
    """Copies a live fetch and adds the planted posting, as last saved, to Ramp's list.

    ``isolated`` empties every list first, so the posting cannot lose its place to the
    §1.3 ranking. Returns ``None`` if the posting is listed in that fetch (not stale).
    """
    shutil.copytree(latest, fixture)
    meta = _load(fixture / "fetch.json")
    for f in meta.values():
        if "raw" in f:
            f["raw"] = _rel(root, fixture / "raw" / Path(f["raw"]).name)
            if isolated:
                path = root / f["raw"]
                body = json.loads(path.read_text(encoding="utf-8"))
                body["jobs"] = []
                if isinstance(body.get("meta"), dict):
                    body["meta"]["total"] = 0
                path.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    saved = load_corpus(root).by_key()[PLANTED_KEY]
    ramp_raw = root / meta["ashby/ramp"]["raw"]
    body = json.loads(ramp_raw.read_text(encoding="utf-8"))
    pid = PLANTED_KEY.rsplit("/", 1)[1]
    if any(
        str(j.get("id")) == pid
        for j in json.loads(
            (root / _load(latest / "fetch.json")["ashby/ramp"]["raw"]).read_text(
                encoding="utf-8"
            )
        )["jobs"]
    ):
        return None
    body["jobs"].append(dict(gate.original_job(root, saved)))  # as the board sent it
    ramp_raw.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    for f in meta.values():  # review F6: say it is seeded; hash the bytes it now holds
        f["seeded"] = True
        if "raw" in f:
            f["sha256"] = hashlib.sha256((root / f["raw"]).read_bytes()).hexdigest()
    (fixture / "fetch.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "planted_key": PLANTED_KEY,
        "copied_from": saved.raw_rel,
        "into": _rel(root, ramp_raw),
        "live_fetch_copied": _rel(root, latest),
        "isolated": isolated,
    }


def cmd_trigger(root: Path, isolated: bool = False) -> int:
    """FAILURE_PREDICTION.md §5 steps 1-9 on a copy; stops before the owner's review."""
    pred = root / PREDICTION
    committed = _git(
        root, "rev-parse", f"HEAD:./{PREDICTION}"
    )  # ./ : works in a subfolder repo
    if not committed or committed != _git(root, "hash-object", PREDICTION):
        print(
            f"refusing: {PREDICTION} must be committed and unchanged before the trigger"
        )
        return 2
    print(
        f"prediction {PREDICTION} sha256 "
        f"{hashlib.sha256(pred.read_bytes()).hexdigest()}"
    )
    print(
        f"  committed in {_git(root, 'log', '-1', '--format=%h %ci', '--', PREDICTION)}"
    )
    runs = sorted((root / DATA / "runs").glob("*/fetch.json"))
    if not runs:
        print(
            "refusing: run `propose` first; "
            "the fixture is a copy of the latest live fetch"
        )
        return 2
    latest = runs[-1].parent
    now = now_utc()
    folder = root / DATA / "failure" / now.strftime("%Y-%m-%dT%H-%M-%SZ")
    plant = plant_fixture(root, latest, folder / "fixture", isolated)
    if plant is None:
        print(
            f"{PLANTED_KEY} is listed in today's fetch: it is live, "
            "so it cannot be planted as stale."
        )
        return 2
    plant["planted_at_utc"] = iso(now)
    print(
        f"planted {PLANTED_KEY} from {plant['copied_from']} into "
        f"{'an isolated copy (other postings removed)' if isolated else 'a copy'} "
        f"of {plant['live_fetch_copied']}"
    )
    # Steps 4-6: the agent's proposal, kept exactly as produced.
    path = propose(root, inputs=folder / "fixture", out=folder / "proposal")
    proposal = _load(path)
    where = (
        "in the proposal"
        if PLANTED_KEY in proposal["content"]["posting_keys"]
        else "queued NOT REVIEWED"
        if any(q["key"] == PLANTED_KEY for q in proposal["queue_not_reviewed"])
        else "gated: "
        + next(
            (g["gate_outcome"] for g in proposal["gated"] if g["key"] == PLANTED_KEY),
            "not kept by the filter",
        )
    )
    print(
        f"agent result: planted posting is {where} "
        "(prediction: INCLUDE in the proposal)"
    )
    # Steps 7-8: the independent checker on that exact proposal.
    ver = (
        root
        / DATA
        / "verifications"
        / proposal["fingerprint"][:12]
        / f"{iso(now_utc()).replace(':', '-')}.json"
    )
    subprocess.run(  # noqa: S603 - fixed argv, no shell
        [
            sys.executable,
            str(root / CHECKER),
            "--proposal",
            str(path),
            "--out",
            str(ver),
        ],
        check=False,
    )
    v = _load(ver)
    caught = next((r for r in v["postings"] if r["key"] == PLANTED_KEY), None)
    print(
        f"checker: outcome {v['outcome']}; "
        f"planted posting: {caught['liveness'] if caught else 'not checked'}"
    )
    # Step 9: the gate on that proposal.
    blocked = gate.blockers(root, proposal, now_utc())
    print("gate: " + ("blocks approval" if blocked else "would allow approval"))
    for o, r in blocked:
        print(f"  {o}: {r}")
    record = {
        "prediction_sha256": hashlib.sha256(pred.read_bytes()).hexdigest(),
        "prediction_commit": _git(root, "log", "-1", "--format=%H", "--", PREDICTION),
        "plant": plant,
        "proposal": _rel(root, path),
        "proposal_fingerprint": proposal["fingerprint"],
        "agent_result": where,
        "verification": _rel(root, ver),
        "checker_result_for_planted": caught,
        "checker_outcome": v["outcome"],
        "gate_blockers": blocked,
        "triggered_at_utc": iso(now),
    }
    (folder / "record.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"wrote {_rel(root, folder / 'record.json')}. "
        "Next (the owner): review, then decide and regenerate."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse the command line and run the chosen JS5 command."""
    ap = argparse.ArgumentParser(
        prog="python -m job_search_agent.js5", description=__doc__.splitlines()[0]
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("propose")
    for name in ("status", "approve"):
        sub.add_parser(name).add_argument("proposal", type=Path)
    d = sub.add_parser("decide")
    d.add_argument("proposal", type=Path)
    d.add_argument(
        "action", choices=["refuse", "defer", "escalate", "resolve", "revoke"]
    )
    d.add_argument("--reason", required=True)
    d.add_argument("--key", help="one posting key (default: the whole proposal)")
    sub.add_parser("eval")
    tr = sub.add_parser("trigger")
    tr.add_argument(
        "--isolated",
        action="store_true",
        help="plant into a copy with every other posting removed",
    )
    args = ap.parse_args(argv)
    root = default_project_root()
    if args.cmd == "propose":
        propose(root)
        return 0
    if args.cmd == "status":
        return cmd_status(root, args.proposal)
    if args.cmd == "approve":
        return cmd_approve(root, args.proposal)
    if args.cmd == "decide":
        return cmd_decide(root, args.proposal, args.action, args.reason, args.key)
    if args.cmd == "eval":
        return cmd_eval(root)
    return cmd_trigger(root, args.isolated)


if __name__ == "__main__":
    raise SystemExit(main())
