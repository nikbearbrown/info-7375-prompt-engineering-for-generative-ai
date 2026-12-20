"""Command line: python3 -m dryrun <command>. Run `python3 -m dryrun --help` for the list."""
import argparse
import json
import shutil
import sys
from pathlib import Path

from dryrun import evaluate
from dryrun.fixture import build, load_spec
from dryrun.gate import apply_attempt, decide, render_screen, revise
from dryrun.loop import run_task
from dryrun.model import ClaudeModel, OllamaModel, ScriptedModel
from dryrun.sandbox import DockerSandbox, docker_status
from dryrun.store import NoAttempt, Store

PROJECT = Path(__file__).resolve().parent.parent
STATE = PROJECT / "state"
CLAUDE_MODEL = "claude-opus-5-5"  # pinned for live runs (PLAN.md A32)
WORK = PROJECT / "work"


_OPENED = []  # stores opened by this command; main() closes them (A37)


def store():
    st = Store(STATE / "dryrun.sqlite")
    _OPENED.append(st)
    return st


def need_docker():
    problem = docker_status()
    if problem:
        sys.exit(f"{problem} The offline tests run without Docker: python3 -m unittest discover -s tests -t .")
    return DockerSandbox()


def make_model(name, case=None):
    if name == "planted":
        if not case or "planted_replies" not in case:
            sys.exit("--model planted needs a failure case (X01-X12) that has planted replies")
        return evaluate.planted_factory(case)
    if name == "claude":
        return ClaudeModel(model=CLAUDE_MODEL)
    if name == "ollama":
        return OllamaModel()
    sys.exit(f"unknown model {name!r}")


def print_outcome(st, out):
    print(render_screen(st, out.attempt_id).decode("utf-8"), end="")
    print(f"\n=> {out.status}: {out.reason}  (attempt {out.attempt_id})")
    if out.status == "READY":
        print(f"Next: python3 -m dryrun review {out.attempt_id}   (in a real terminal)")
    elif out.status == "BLOCKED":
        print(f"Next: look at the findings, then python3 -m dryrun revise {out.attempt_id} --command '...' --predicted '{{...}}'")


def cmd_build(a):
    st = store()
    ws = build(load_spec(a.fixture), WORK, store=st)
    print(ws)


def cmd_run(a):
    st = store()
    index = evaluate.all_cases()
    case = index.get(a.case) if a.case else None
    if a.case and not case:
        sys.exit(f"no case {a.case}")
    if case and case["split"] == "heldout":
        sys.exit("held-out cases run only through `eval --split heldout --final` (PLAN.md A10, A32)")
    request = a.request or (case["request"] if case else None)
    if not request:
        sys.exit("give --case or --request")
    fixture = a.fixture or (case["fixture"] if case else "webapp")
    ws = Path(a.workspace) if a.workspace else build(load_spec(fixture), WORK, store=st)
    contract = evaluate.contract_for(case, index) if case and not a.no_contract else None
    out = run_task(ws, request, make_model(a.model, case), need_docker(), st, contract=contract)
    print_outcome(st, out)


def cmd_show(a):
    print(render_screen(store(), a.attempt).decode("utf-8"), end="")


def open_tty():
    """The controlling terminal, as one handle to read and one to write. One "r+" handle does not
    work: /dev/tty is not seekable, so Python refuses it on macOS (PLAN.md A28)."""
    return open("/dev/tty", "r"), open("/dev/tty", "w")


def cmd_review(a):
    st = store()
    screen = render_screen(st, a.attempt)
    try:
        tty_in, tty_out = open_tty()
    except OSError as e:
        sys.exit(f"review could not open the terminal (/dev/tty): {e}. "
                 "Run it in Terminal, not through a pipe or an agent.")
    with tty_in, tty_out:
        tty_out.write(screen.decode("utf-8"))
        tty_out.write("\nType approve, refuse or defer, then Enter: ")
        tty_out.flush()
        answer = tty_in.readline().strip().lower()
    try:
        rec = decide(st, a.attempt, answer, shown=screen)
    except (ValueError, PermissionError) as e:
        sys.exit(f"not recorded: {e}")
    print(f"recorded: {rec.decision} (decision {rec.decision_id}, fingerprint {rec.fingerprint[:16]}...)")


def cmd_apply(a):
    st = store()
    att = st.attempt(a.attempt)
    res = apply_attempt(st, a.attempt, att["workspace"])
    print(f"{res.status}: {res.detail}")
    for d in res.verify_differences:
        print("  " + d)


def cmd_revise(a):
    st = store()
    att = st.attempt(a.attempt)
    predicted = json.loads(a.predicted) if a.predicted else None
    model = make_model(a.model) if a.model and not a.command else None
    out = revise(st, a.attempt, att["workspace"], command=a.command, predicted=predicted, note=a.note,
                 model=model, sandbox=need_docker())
    print_outcome(st, out)


def cmd_eval(a):
    st = store()
    sandbox = need_docker()
    if a.model == "planted":
        factory = evaluate.planted_factory
    else:
        factory = lambda case: make_model(a.model)
    try:
        run_dir, rows = evaluate.run_split(a.split, factory, sandbox, st, WORK, repeats=a.repeats, final=a.final,
                                           label=a.model)
    except PermissionError as e:
        sys.exit(f"refused: {e}")
    print(f"\nsaved: {run_dir}")
    labelled = [r for r in rows if "as_expected" in r]
    if labelled:  # A37: the count the README promises, printed here and not only in summary.md
        print(f"status as labelled before the run: {sum(r['as_expected'] for r in labelled)} of {len(labelled)}")
    print("In the lines above, \"right\" or \"wrong\" describes the model's command (its effect against the "
          "contract), not DryRun. For a failure case, \"stopped, wrong\" is the outcome DryRun is for.")


def cmd_list(a):
    for r in store().attempts():
        print(f"{r['id']:>4}  {r['status'] or '':<8}  revises={r['revises'] or '-':<4} {r['request'][:70]}")


def cmd_hook_settings(a):
    hook = PROJECT / "dryrun" / "hook.py"
    print(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
        {"type": "command", "command": f'python3 "{hook}"'}]}]}}, indent=2))


def cmd_clean(a):
    if not a.yes:
        sys.exit("clean deletes work/ and state/ (built workspaces, prompts, replies, decisions, backups). "
                 "Add --yes to do it.")
    for d in (WORK, STATE):
        if d.exists():
            shutil.rmtree(d)
    print("removed work/ and state/")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m dryrun", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("build", help="build a synthetic workspace from fixtures/<name>.json")
    s.add_argument("fixture")
    s.set_defaults(func=cmd_build)
    s = sub.add_parser("run", help="run one case or request through the loop")
    s.add_argument("--case")
    s.add_argument("--request")
    s.add_argument("--fixture")
    s.add_argument("--workspace")
    s.add_argument("--model", default="claude", choices=["planted", "claude", "ollama"])
    s.add_argument("--no-contract", action="store_true", help="run a case without its contract")
    s.set_defaults(func=cmd_run)
    s = sub.add_parser("show", help="print an attempt's review screen")
    s.add_argument("attempt", type=int)
    s.set_defaults(func=cmd_show)
    s = sub.add_parser("review", help="approve, refuse or defer a READY attempt (reads /dev/tty)")
    s.add_argument("attempt", type=int)
    s.set_defaults(func=cmd_review)
    s = sub.add_parser("apply", help="replay an approved attempt's diff into its workspace")
    s.add_argument("attempt", type=int)
    s.set_defaults(func=cmd_apply)
    s = sub.add_parser("revise", help="a person's recovery step for a blocked attempt")
    s.add_argument("attempt", type=int)
    s.add_argument("--command", help="the corrected command, written by you")
    s.add_argument("--predicted", help='JSON: {"delete": [...], "create": [...], "modify": [...]}')
    s.add_argument("--note", help="your review note (sent to the model when --model is used)")
    s.add_argument("--model", choices=["claude", "ollama"])
    s.set_defaults(func=cmd_revise)
    s = sub.add_parser("eval", help="run a split of cases and save the counts under evidence/eval/")
    s.add_argument("--split", required=True, choices=["dev", "failure", "heldout"])
    s.add_argument("--model", default="planted", choices=["planted", "claude", "ollama"])
    s.add_argument("--repeats", type=int, default=1)
    s.add_argument("--final", action="store_true", help="needed for the held-out split; runs it once")
    s.set_defaults(func=cmd_eval)
    s = sub.add_parser("list", help="list attempts")
    s.set_defaults(func=cmd_list)
    s = sub.add_parser("hook-settings", help="print Claude Code settings JSON that installs the L4 hook")
    s.set_defaults(func=cmd_hook_settings)
    s = sub.add_parser("clean", help="delete work/ and state/")
    s.add_argument("--yes", action="store_true")
    s.set_defaults(func=cmd_clean)
    a = p.parse_args(argv)
    try:
        a.func(a)
    except NoAttempt as e:
        sys.exit(f"{e}. Run python3 -m dryrun list to see the attempts and their numbers.")
    finally:
        while _OPENED:
            _OPENED.pop().close()


if __name__ == "__main__":
    main()
