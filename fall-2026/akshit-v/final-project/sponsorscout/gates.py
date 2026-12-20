"""CONTRACT §5: the human gates. G0 (persona) and G1 (board belongs to company, stage 2).

A decision can only be made by a person typing in an interactive terminal (stdin AND stdout are TTYs). A script,
a pipe or Claude cannot record one (TC-39). Code cannot check WHO is typing; that rests on my word (§5).
"""
import sys
from pathlib import Path

from sponsorscout import persona as persona_mod, policy, util
from sponsorscout.budget import StopRun

APPROVER = "Akshit Verma"
PREFIX_LEN = 12


class TerminalIO:
    """The real terminal. Tests use a fake with the same methods."""
    def input(self, prompt):
        return input(prompt)

    def print(self, s=""):
        print(s)

    def stdin_tty(self):
        return sys.stdin.isatty()

    def stdout_tty(self):
        return sys.stdout.isatty()


def _tty(io) -> dict:
    return {"stdin": bool(io.stdin_tty()), "stdout": bool(io.stdout_tty())}


# ── G0 ──────────────────────────────────────────────────────────────────────
def g0(run, persona_path, io, today) -> str:
    """Returns "done" on approval; otherwise records g0-stopped and raises StopRun."""
    policy.check_gate("g0", "G0")
    p, digest, problems = persona_mod.load(persona_path)
    if not problems:
        problems = persona_mod.g0_problems(p, today)
    if problems:
        run.log("g0", "g0-check-failed", problems=problems)
        run.stop("g0", "g0-stopped", "; ".join(problems))
        raise StopRun("g0-stopped", "; ".join(problems))
    io.print(f"G0 persona: {persona_path}\nSHA-256: {digest}")
    for k, v in persona_mod.timeline(p).items():
        io.print(f"  {k}: {v}")
    tty = _tty(io)
    if not (tty["stdin"] and tty["stdout"]):
        io.print("refused: a gate decision must be typed in an interactive terminal")
        run.stop("g0", "g0-stopped", "not an interactive terminal")
        raise StopRun("g0-stopped", "not an interactive terminal")
    choice = io.input("approve / refuse / defer: ").strip().lower()
    if choice != "approve":
        run.write_json("g0.json", {"decision": choice or "defer", "persona_sha256": digest, "by": APPROVER,
                                    "at": util.iso(run.clock.now()), "tty": tty})
        run.stop("g0", "g0-stopped", f"G0 {choice or 'defer'}")
        raise StopRun("g0-stopped", f"G0 {choice or 'defer'}")
    typed = io.input(f"Type the first {PREFIX_LEN} characters of the persona SHA-256: ").strip().lower()
    if not typed_matches(typed, digest):
        run.stop("g0", "g0-stopped", "typed SHA-256 does not match")
        raise StopRun("g0-stopped", "typed SHA-256 does not match")
    raw = Path(persona_path).read_bytes()
    run.write_bytes("persona.json", raw)
    src = Path(persona_path).resolve()
    try:
        src_rel = src.relative_to(util.ROOT).as_posix()
    except ValueError:
        src_rel = str(src)
    run.write_json("g0.json", {"decision": "approve", "persona_source": src_rel, "persona_sha256": digest,
                                "typed": typed, "by": APPROVER, "at": util.iso(run.clock.now()), "tty": tty})
    run.stop("g0", "done", "G0 approved")
    return "done"


def g0_approved(run):
    """(ok, why). Stage 1 requires an approved G0 for this exact persona file."""
    if not run.exists("g0.json") or not run.exists("persona.json"):
        return False, "G0 has not been approved for this run"
    g = run.read_json("g0.json")
    if g.get("decision") != "approve":
        return False, f"G0 decision is {g.get('decision')!r}"
    if util.sha256_bytes(run.read_bytes("persona.json")) != g["persona_sha256"]:
        return False, "the run's persona copy changed after G0"
    src = g.get("persona_source")
    if src:
        sp = Path(src) if Path(src).is_absolute() else util.ROOT / src
        if sp.exists() and util.sha256_file(sp) != g["persona_sha256"]:
            return False, f"the persona file {src} changed after G0 was approved"
    return True, ""


# ── G1 ──────────────────────────────────────────────────────────────────────
def board_key(p) -> str:
    return f"{p['company']}|{p['ats']}|{p['slug']}"


def decisions_path(out_root) -> Path:
    return Path(out_root) / "state" / "g1_decisions.jsonl"


def evidence_now(run, proposal) -> str:
    """Re-hash the saved files: the evidence SHA-256 covers the board URL together with each saved response
    (TC-41: two empty boards at different URLs get different hashes)."""
    from sponsorscout.stages import evidence_sha
    return evidence_sha(run, proposal["evidence_files"])


def typed_matches(typed, sha) -> bool:
    """§5: the person typed at least the first 12 characters of the SHA-256 shown on screen."""
    typed = (typed or "").strip().lower()
    return len(typed) >= PREFIX_LEN and sha.startswith(typed)


def valid_decisions(run, proposals) -> dict:
    """board key -> {"decision", "valid", "why", "record"} for this run's proposals (latest record per board).
    Invalid records count as no decision (§5)."""
    recs = [r for r in util.read_jsonl(decisions_path(run.out_root)) if r.get("run_id") == run.run_id]
    latest = {}
    for r in recs:
        latest[r["board_key"]] = r
    out = {}
    for p in proposals:
        k = board_key(p)
        r = latest.get(k)
        if r is None:
            out[k] = {"decision": "pending", "valid": False, "why": "not decided", "record": None}
            continue
        why = None
        try:
            now = evidence_now(run, p)
        except FileNotFoundError as e:
            now = None
            why = f"a saved evidence file is missing: {Path(e.filename).name if e.filename else e}"
        if why is not None:
            pass                                    # missing evidence: nothing else to check
        elif not (r.get("tty", {}).get("stdin") and r.get("tty", {}).get("stdout")):
            why = "not made in an interactive terminal"
        elif r.get("evidence_sha256") != now:
            why = (f"the evidence changed after the decision: SHA-256 now {now[:16]}…, "
                   f"decided on {r.get('evidence_sha256', '')[:16]}…")
        elif not typed_matches(r.get("typed"), now):
            why = "the SHA-256 typed with the decision does not match the evidence"
        elif r.get("decision") not in ("approve", "refuse", "defer"):
            why = f"unknown decision {r.get('decision')!r}"
        out[k] = {"decision": r["decision"] if why is None else "pending", "valid": why is None,
                  "why": why or "", "record": r}
    return out


def approvals_report(run) -> list:
    """Every proposed board in the run with its G1 status: valid (approve/refuse/defer), INVALID (a decision exists
    but no longer counts, with the reason) or pending (never decided). Read-only."""
    proposals = run.read_json("proposals.json")["proposals"]
    decisions = valid_decisions(run, proposals)
    rows = []
    for p in proposals:
        d = decisions[board_key(p)]
        status = "valid" if d["valid"] else ("INVALID" if d["record"] else "pending")
        rows.append({"company": p["company"], "board_url": p["board_url"], "status": status,
                     "decision": d["record"]["decision"] if d["record"] else None, "why": d["why"],
                     "decided_at": d["record"]["at"] if d["record"] else None})
    return rows


def show_board(io, p, company_row):
    io.print("")
    io.print(f"Company:        {p['company']}")
    io.print(f"80 Days website: {company_row.get('website') or '(none)'}")
    io.print(f"Proposed board: {p['board_url']}  [{p['ats']}]  slug {p['slug']}  (rule: {p['rule']})")
    name = p.get("api_company_name")
    io.print(f"Company name in API response: {name}" if name else "company name: not given by API")
    n = p.get("posting_count")
    io.print("Postings: empty board" if n == 0 else f"Postings: {n if n is not None else 'unknown (fetch failed)'}")
    for t in p.get("sample_titles") or []:
        io.print(f"   - {t}")
    if p.get("from_llm_alias"):
        io.print("Source: from LLM alias (a proposal only; you decide)")
    io.print(f"Evidence SHA-256: {p['evidence_sha256']}")


def decide(run, io, out_root=None) -> str:
    """Stage 2 (G1). Shows only stage-1 responses; no network, no LLM. Returns the stop reason."""
    policy.check_gate("decide", "G1")
    out_root = out_root or run.out_root
    tty = _tty(io)
    if not (tty["stdin"] and tty["stdout"]):
        io.print("refused: G1 decisions must be typed in an interactive terminal; nothing was recorded")
        return run.stop("decide", "permission-denied", "not an interactive terminal")
    proposals = run.read_json("proposals.json")["proposals"]
    companies = {c["company_name"]: c for c in run.read_json("companies.json")["companies"]}
    current = valid_decisions(run, proposals)
    todo = [p for p in proposals if not current[board_key(p)]["valid"]]
    io.print(f"G1: {len(todo)} board(s) to decide in run {run.run_id} ({len(proposals) - len(todo)} already decided)")
    for p in todo:
        show_board(io, p, companies.get(p["company"], {}))
        choice = io.input("approve (a) / refuse (r) / defer (d) / quit (q): ").strip().lower()
        if choice in ("q", "quit"):
            return run.stop("decide", "stopped-by-me", "undecided boards stay pending")
        decision = {"a": "approve", "approve": "approve", "r": "refuse", "refuse": "refuse",
                    "d": "defer", "defer": "defer"}.get(choice)
        if decision is None:
            io.print("not a choice; left pending")
            continue
        typed = ""
        if decision in ("approve", "refuse"):
            typed = io.input(f"Type the first {PREFIX_LEN} characters of the evidence SHA-256: ").strip().lower()
            if not typed_matches(typed, p["evidence_sha256"]):
                io.print("does not match the evidence: recorded as typed, and it will not count")
        else:
            typed = p["evidence_sha256"][:PREFIX_LEN]
        util.append_jsonl(decisions_path(out_root), {
            "run_id": run.run_id, "board_key": board_key(p), "company": p["company"], "ats": p["ats"],
            "slug": p["slug"], "board_url": p["board_url"], "evidence_sha256": p["evidence_sha256"],
            "typed": typed, "decision": decision, "by": APPROVER, "at": util.iso(run.clock.now()), "tty": tty},
            out_root)
    return run.stop("decide", "done", "every proposed board was decided")
