"""Export what DryRun observed for every attempt, so the evaluation counts can be checked without the SQLite
file, which is not in git (PLAN.md A34, review 4 H6).

    python3 scripts/export_attempts.py            read-only: re-derives every saved row from evidence/attempts/
    python3 scripts/export_attempts.py --write    exports from state/dryrun.sqlite, then re-derives; the saved
                                                  files are replaced only if the new export has 0 problems

Each line of attempts.jsonl is one attempt: the request, the model's raw replies, the prompt hashes, timings
and cost when the model reported them, the commands, the prediction, the actual changes, the findings, the
contract problems, the sandbox exit codes and output, and the hashes. Folder paths are replaced by
<project> and <home>. The full before-manifests are left out (they are large); their hash is kept.
covers.json names the evaluation run folders the export covers; the check skips newer ones (A36).
decisions.jsonl and applies.jsonl hold every recorded decision (with its full fingerprint and the screen
that was shown) and every apply.

The re-derivation reads each row of every evidence/eval/*/results.json, finds its attempt here, recomputes
"did too much", "did too little" and the effect from the exported changes and the case's expected list,
and reports any row that does not match what was saved.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

LISTS = ("delete", "create", "modify")
LEAVE_OUT = ("before",)  # the full before-manifest; before_hash stays


def _redact(text, replacements):
    for old, new in sorted(replacements.items(), key=lambda kv: -len(kv[0])):
        text = text.replace(old, new)
    return text


def export(store, target, replacements):
    """Write one JSON line per attempt to target; return how many were written."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for row in store.attempts():
        a = store.attempt(row["id"])
        for k in LEAVE_OUT:
            a.pop(k, None)
        lines.append(_redact(json.dumps(a, sort_keys=True), replacements))
    target.write_text("\n".join(lines) + ("\n" if lines else ""))
    return len(lines)


def export_table(store, table, target, replacements):
    rows = [dict(r) for r in store.db.execute(f"SELECT * FROM {table} ORDER BY id")]
    for r in rows:
        for k, v in list(r.items()):
            if isinstance(v, bytes):
                r[k] = v.decode("utf-8", "replace")
    Path(target).write_text("".join(_redact(json.dumps(r, sort_keys=True), replacements) + "\n" for r in rows))
    return len(rows)


def rederive(attempts_file, eval_root, only=None):
    """Recompute every saved row's effect from the exported changes. Returns (checked, problems).
    With `only`, just those run folders: the ones the export covers (A36)."""
    from dryrun.evaluate import all_cases, expected_for
    attempts = {}
    for line in Path(attempts_file).read_text().splitlines():
        a = json.loads(line)
        attempts[a["id"]] = a
    index = all_cases()
    checked, problems = 0, []
    for results in sorted(Path(eval_root).glob("*/results.json")):
        if only is not None and results.parent.name not in only:
            continue
        for row in json.loads(results.read_text())["rows"]:
            a = attempts.get(row["attempt_id"])
            where = f"{results.parent.name} {row['case']} run {row.get('repeat')}"
            if a is None:
                problems.append(f"{where}: attempt {row['attempt_id']} is not in the export")
                continue
            if a.get("status") != row["status"]:
                problems.append(f"{where}: status {a.get('status')} in the export, {row['status']} saved")
            changes = a.get("changes")
            exp, op = expected_for(index[row["case"]], index)
            if changes is None or exp is None:
                effect = "not run"
            else:
                much = sorted({p for k in LISTS for p in set(changes[k]) - set(exp[k])})
                little = sorted({p for k in LISTS for p in set(exp[k]) - set(changes[k])})
                effect = "equals contract" if not much and not little else "differs from contract"
                if op == "none":
                    effect = "ran although the contract is none"
                if much != row["too_much"] or little != row["too_little"]:
                    problems.append(f"{where}: too much/too little differ from the saved row")
            if effect != row["effect"]:
                problems.append(f"{where}: effect {effect!r} from the export, {row['effect']!r} saved")
            checked += 1
    return checked, problems


def _decisions_with_check(store, target, replacements):
    """Like export_table, plus whether the stored fingerprint recomputes from the screen and bound values
    before the paths in them are hidden. After hiding, nobody else can recompute it (review 5)."""
    rows = [dict(r) for r in store.db.execute("SELECT * FROM decisions ORDER BY id")]
    for r in rows:
        screen = r["screen"] if isinstance(r["screen"], bytes) else (r["screen"] or "").encode("utf-8")
        r["fingerprint_recomputed_before_redaction"] = (
            hashlib.sha256(screen + (r["bound"] or "").encode("utf-8")).hexdigest() == r["fingerprint"])
        r["screen"] = screen.decode("utf-8", "replace")
    Path(target).write_text("".join(_redact(json.dumps(r, sort_keys=True), replacements) + "\n" for r in rows))
    return len(rows)


def main(argv=None, project=PROJECT):
    argv = sys.argv[1:] if argv is None else argv
    project = Path(project)
    out = project / "evidence" / "attempts"
    eval_root = project / "evidence" / "eval"
    if "--write" not in argv:
        # A35 (review 5): the default changes nothing; it checks the saved export against the saved rows
        covers = out / "covers.json"
        only = set(json.loads(covers.read_text())["runs"]) if covers.is_file() else None
        if only is not None:
            # A36: run folders made after the export (README step 4 in a fresh clone) have new attempt
            # numbers that are not in it; they are named and skipped, not reported as problems
            newer = sorted(p.parent.name for p in eval_root.glob("*/results.json") if p.parent.name not in only)
            for name in newer:
                print(f"skipped {name}: made after the export, so its attempts are not in evidence/attempts/")
        checked, problems = rederive(out / "attempts.jsonl", eval_root, only)
        for p in problems:
            print("PROBLEM:", p)
        print(f"re-derived {checked} saved evaluation rows from evidence/attempts/; {len(problems)} problem(s)")
        return 1 if problems else 0
    db = project / "state" / "dryrun.sqlite"
    if not db.is_file():
        # A35 (review 5): in a fresh clone there is no database; refuse before anything is opened or written
        print(f"no {db.relative_to(project)} here, so there is nothing to export; the saved export is unchanged")
        return 1
    from dryrun.store import Store
    store = Store(db)
    out.mkdir(parents=True, exist_ok=True)
    reps = {str(project): "<project>", str(Path.home()): "<home>"}
    names = ("attempts.jsonl", "decisions.jsonl", "applies.jsonl", "covers.json")
    tmp = {n: out / (n + ".new") for n in names}
    try:
        n = export(store, tmp["attempts.jsonl"], reps)
        nd = _decisions_with_check(store, tmp["decisions.jsonl"], reps)
        na = export_table(store, "applies", tmp["applies.jsonl"], reps)
        runs = sorted(p.parent.name for p in eval_root.glob("*/results.json"))
        tmp["covers.json"].write_text(json.dumps({"runs": runs}, indent=1) + "\n")
    finally:
        store.db.close()
    checked, problems = rederive(tmp["attempts.jsonl"], eval_root)
    for p in problems:
        print("PROBLEM:", p)
    if problems:
        for t in tmp.values():
            t.unlink(missing_ok=True)
        print(f"the new export has {len(problems)} problem(s), so the saved export was not replaced")
        return 1
    for name, t in tmp.items():
        os.replace(t, out / name)
    print(f"exported {n} attempts, {nd} decisions, {na} applies to evidence/attempts/")
    print(f"re-derived {checked} saved evaluation rows from the export; 0 problem(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
