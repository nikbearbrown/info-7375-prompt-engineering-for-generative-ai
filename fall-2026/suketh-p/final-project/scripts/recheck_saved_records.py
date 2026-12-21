"""Recheck a run's saved records with the current record check and decide, offline.

  python3 -B scripts/recheck_saved_records.py runs/ID

No model call and no request. For each posting the run read, it takes the records saved in the
run's results, checks each again with fineprint.checks.check_record against the captured posting,
and decides again with fineprint.decide.decide, as the loop calls it. It prints each posting whose
records' flags changed, with its decision then and now. A posting whose flags did not change must
keep its decision; if one does not, the recheck does not reproduce the run, and it exits 1.

Claude Code wrote it on 2026-12-14 to check the code half of the development run's fixes
(FLAG_UNWORDED_PREFERENCE, the student's "Yes, make both") on the readings of runs/2026-12-14-dev-2,
which prompt fp-1 made. A replay cannot do this: it refuses a saved reply whose prompt hash is not
the current prompt's, and the prompt is now fp-2."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fineprint import checks, decide, loop  # noqa: E402
from fineprint import run as run_module  # noqa: E402


def main(argv):
    if len(argv) != 1:
        print("usage: python3 -B scripts/recheck_saved_records.py runs/ID", file=sys.stderr)
        return 2
    run_dir = ROOT / argv[0]
    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    background = json.loads((ROOT / "persona" / "alex_background.json").read_bytes())["background"]
    field_rules = decide.load_field_rules(ROOT / "contract" / "field-rules.json")
    found, _boards = run_module.corpus.load(ROOT / results["capture"]["folder"])
    by_pair = {}
    for posting in found:
        by_pair.setdefault((posting.board, posting.key), posting)
    read, changed, unfaithful = 0, [], []
    for path in sorted((run_dir / "results").glob("*.json")):
        result = json.loads(path.read_text(encoding="utf-8"))
        if result.get("status") != "read":
            continue
        read += 1
        captured = by_pair[(result["board"], result["key"])]
        posting = {"board": captured.board, "key": captured.key, "title": captured.title,
                   "location": captured.location, "description": captured.description,
                   "captured_at": captured.captured_at}
        if loop.text_sha256(posting) != result["posting"]["text_sha256"]:
            unfaithful.append(f"{result['label_id']}: the captured text is not the text the run read")
            continue
        resolved, notes = {}, []
        for category, item in result["resolved"].items():
            if item.get("kind") != "record":
                resolved[category] = item
                continue
            bare = {key: value for key, value in item.items() if key != "flags"}
            check = checks.check_record(bare, posting)
            if not check["ok"]:
                unfaithful.append(f"{result['label_id']} {category}: the record check now refuses it: {check['reasons']}")
                continue
            resolved[category] = {**bare, "flags": check["flags"]}
            before, after = item.get("flags") or [], check["flags"]
            added = [flag for flag in after if flag not in before]
            dropped = [flag for flag in before if flag not in after]
            if added or dropped:
                notes.append(f"{category} (" + "; ".join([f"+ {flag}" for flag in added] +
                                                        [f"- {flag}" for flag in dropped]) + ")")
        now = decide.decide(resolved, background, unresolved=result["unresolved"], ended_by=result["exit"],
                            field_rules=field_rules,
                            ml_or_data_role=loop.ml_or_data_role(posting["title"]))["outcome"]
        then = result["decision"]["outcome"]
        if notes:
            changed.append(f"{result['label_id']}: {then} -> {now}; flags changed on {', '.join(notes)}")
        elif now != then:
            unfaithful.append(f"{result['label_id']}: {then} -> {now} with no flag changed")
    print(f"recheck {argv[0]} (prompt {results['prompt']['version']}): {read} postings read, "
          f"{len(changed)} with changed flags")
    for line in changed:
        print(f"  {line}")
    if unfaithful:
        print("not reproduced:")
        for line in unfaithful:
            print(f"  {line}")
        return 1
    print("every posting without a changed flag kept its decision")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
