"""Command line: `python -m agent run` (the loop) and `python -m agent gate <run folder>` (Isaac's gate).

Why two commands: the run must never approve its own list (GATE §5). It ends after writing the
cards; the gate is a separate step a person starts, reads, and answers in the terminal.

    python -m agent run                          live: fetch the watched boards, Claude via `claude -p`
    python -m agent run --claude-via api         same, Claude through the API (needs ANTHROPIC_API_KEY)
    python -m agent run --seeded DIR --out DIR2  SEEDED: boards read from saved files in DIR, all
                                                 state and records written under DIR2
    python -m agent gate RUN_FOLDER              show the cards and fingerprint, ask approve / refuse / defer
    python -m agent gate RUN_FOLDER --check      re-check a saved approval against the cards on disk now

Exit codes: 0 finished / approve, 1 incomplete / refuse, 2 budget-exhausted / defer, 3 error / escalate,
4 paused (state/PAUSE exists; nothing was done).
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .common.errors import AgentError, ClaudeCallError
from .common.paths import REPO, Paths
from .common.policy import Policy, PolicyError
from .gate import check, record
from .state import State

EXIT = {"finished": 0, "incomplete": 1, "budget-exhausted": 2, "error": 3, "paused": 4,
        "approve": 0, "refuse": 1, "defer": 2, "escalate": 3}


def _ask_for(via: str, policy: Policy):
    if via == "api":
        from .claude import api
        return api.make_ask(policy)
    from .claude import cli
    return cli.make_ask(policy)


def cmd_run(a) -> int:
    from .run import run_once
    out = Path(a.out).resolve() if a.out else REPO
    persona = Path(a.persona).resolve() if a.persona else None
    paths = Paths(out=out, repo=REPO, persona=persona)
    policy = Policy.for_run(paths, claude_via=a.claude_via)
    try:
        ask = _ask_for(a.claude_via, policy)
    except ClaudeCallError as e:
        print(f"error: {e}", file=sys.stderr)
        return 3
    fetch, label = None, "LIVE"
    if a.seeded:
        seeded = Path(a.seeded).resolve()
        boards = json.loads(paths.boards.read_text())["boards"]
        from .boards import ADAPTERS
        files = {ADAPTERS[b["ats"]].board_url(b["slug"]): seeded / f"{b['name']}.json" for b in boards}

        def fetch(url):          # SEEDED: the saved file stands in for the board; no network
            return files[url].read_bytes()
        label = "SEEDED"
    r = run_once(paths, fetch=fetch, ask=ask, policy=policy, claude_via=a.claude_via, label=label)
    print(f"{label} run: {r.exit}: {r.reason}")
    if r.run_dir:
        print(f"record: {paths.show(r.run_dir)}  counts: {json.dumps(r.counts)}")
        print(f"cards fingerprint: {r.fingerprint}")
        print(f"next: python -m agent gate {paths.show(r.run_dir)}")
    return EXIT[r.exit]


def _terminal_answer(question: str) -> str:
    try:
        return input(question + " ")
    except EOFError:
        return "defer"


def _without(waiting: list[dict], cards: list[dict]) -> list[dict]:
    """The waiting list minus the cards a person just answered. Only approve and refuse take a card
    out (audit F2): until then it stays in state/waiting.json and comes back on the next list."""
    keys = {(c["board"], c["posting_id"]) for c in cards}
    return [c for c in waiting if (c["board"], c["posting_id"]) not in keys]


def cmd_gate(a) -> int:
    run_dir = Path(a.run_folder).resolve()
    paths = Paths(out=run_dir.parent.parent, repo=REPO)      # <out>/runs/<name>
    policy = Policy.for_run(paths)
    now = datetime.now(timezone.utc)
    try:
        cards = json.loads(policy.check_read(run_dir / "cards.json").read_text())
    except (OSError, json.JSONDecodeError, PolicyError) as e:
        print(f"escalate: cannot read the cards: {e}")
        return 3
    approval_path = run_dir / "approval.json"
    if a.check:
        approval = json.loads(policy.check_read(approval_path).read_text()) if approval_path.exists() else None
        r = check(approval, cards, now)
        n = list(r.per_card.values())
        print(f"approved {n.count('approve')}, refused {n.count('refuse')}, deferred {n.count('defer')}")
        print(f"{r.outcome}: {r.reason}")
        return EXIT[r.outcome]

    print((run_dir / "list.md").read_text())
    policy.check_action("record_gate")
    # Only a person at a terminal is asked; piped input or a script gets "defer", never a yes.
    approval = record(cards, _terminal_answer if sys.stdin.isatty() else None, now)
    path = policy.check_write(approval_path)
    path.write_text(json.dumps(approval, indent=1) + "\n")
    # Check against the cards as they are on disk now, not the copy in memory: that is the point.
    r = check(approval, json.loads((run_dir / "cards.json").read_text()), now)
    state = State(paths.out / "state", policy)
    # Each card moves on its own decision (per card, Isaac 2026-12-20): approved and refused cards
    # leave the waiting list; deferred ones stay and come back on the next list (audit F2).
    approved = [c for c in cards if r.per_card.get((str(c["board"]), str(c["posting_id"]))) == "approve"]
    refused = [c for c in cards if r.per_card.get((str(c["board"]), str(c["posting_id"]))) == "refuse"]
    deferred = [c for c in cards if c not in approved and c not in refused]
    if r.per_card:                       # escalate leaves per_card empty: nothing moves
        if approved:
            lines = [f"# Approved by {approval['cleared_by']} at {approval['at']}", "",
                     f"List fingerprint `{approval['fingerprint']}`. Apply by hand; the agent sends nothing.", ""]
            lines += [f"- {c['title']} ({c['board']}): {c['url']}" for c in approved]
            policy.check_write(run_dir / "approved.md").write_text("\n".join(lines) + "\n")
        for c in approved:
            state.set_status(c["board"], c["posting_id"], "approved")
        for c in refused:
            state.set_status(c["board"], c["posting_id"], "refused")
        keys = {(c["board"], c["posting_id"]) for c in deferred}
        state.waiting = deferred + [c for c in _without(state.waiting, approved + refused)
                                    if (c["board"], c["posting_id"]) not in keys]
        state.save()
    print(f"approved {len(approved)}, refused {len(refused)}, deferred {len(deferred)}")
    print(f"{r.outcome}: {r.reason}")
    return EXIT[r.outcome]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="one run of the loop")
    r.add_argument("--claude-via", choices=["cli", "api"], default="cli")
    r.add_argument("--seeded", help="folder of saved board files (SEEDED run, no network)")
    r.add_argument("--out", help="where state/, runs/, evidence/raw/ go (default: this folder)")
    r.add_argument("--persona", help="folder with profile.json and resume.json for a real person "
                                     "(default: the fictional Aarav in personas/); keep it out of git")
    g = sub.add_parser("gate", help="Isaac's gate on one run's cards")
    g.add_argument("run_folder")
    g.add_argument("--check", action="store_true", help="re-check the saved approval; change nothing")
    a = ap.parse_args(argv)
    try:
        return cmd_run(a) if a.cmd == "run" else cmd_gate(a)
    except (AgentError, PolicyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
