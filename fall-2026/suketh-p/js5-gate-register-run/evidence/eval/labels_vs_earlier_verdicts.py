"""Set the student's 12 eval labels beside what was on record about the same postings before them.

Claude Code wrote this check on 2026-12-11 after the read-only review's finding 2. Run it from the
JS5 folder with `python3 -I`. It reads, and never writes:

- eval/labels.json: the student's labels (committed in cc489cd7);
- eval/candidates.json: the group each candidate was picked for, as the candidate sheet's appendix shows it;
- audit/v0.1/audit.jsonl: JS3's audit, the v0.1 filter's verdicts on the Nov 24 capture (inherited in 54df5207);
- labels/v0.1-sample.json and labels/hand-labels.json: the student's JS3 labels.

It prints one line per candidate, then the counts. It does not say whether the student read the audit or
the appendix before labelling: no file records that.
"""
import json
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    labels = load("eval/labels.json")["labels"]
    picked = {c["eval_id"]: c["picked_for"] for c in load("eval/candidates.json")["candidates"]}
    audit = {}
    for line in Path("audit/v0.1/audit.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            audit[(row["board"], row["key"])] = row
    sample = {(m["board"], m["key"]): m["label_id"] for m in load("labels/v0.1-sample.json")["members"]}
    hand = load("labels/hand-labels.json")["labels"]
    hand = {entry["label_id"]: entry for entry in hand} if isinstance(hand, list) else hand

    with_verdict, fates, agree, js3 = 0, {}, 0, []
    for label in labels:
        where = (label["board"], label["key"])
        group = picked[label["eval_id"]]
        expected = "keep" if group == "keep" else "skip"
        agree += label["label"] == expected
        row = audit.get(where)
        if row:
            with_verdict += 1
            fates[row["fate"]] = fates.get(row["fate"], 0) + 1
            earlier = f"v0.1 {row['fate']}" + (f", rank {row['rank']}" if row.get("rank") else "") \
                + f" (captured {row['captured_at']})"
        else:
            earlier = "no v0.1 verdict"
        line = f"{label['eval_id']} {label['board']} {label['key']}: picked for {group}; " \
            f"the student's label {label['label']}; {earlier}"
        if where in sample:
            entry = hand.get(sample[where], {})
            verdict = entry.get("label", "?") if isinstance(entry, dict) else entry
            js3.append(f"{label['eval_id']} = {sample[where]}")
            line += f"; JS3 hand label {sample[where]}: {verdict}"
        print(line)
    print()
    print(f"candidates with a v0.1 verdict in audit/v0.1/audit.jsonl: {with_verdict} of {len(labels)} "
          f"({', '.join(f'{n} {fate}' for fate, n in sorted(fates.items()))})")
    print(f"labels that match the group each was picked for (keep -> keep, any other group -> skip): "
          f"{agree} of {len(labels)}")
    print(f"candidates the student also labelled in JS3: {len(js3)} ({', '.join(js3) or 'none'})")


if __name__ == "__main__":
    main()
