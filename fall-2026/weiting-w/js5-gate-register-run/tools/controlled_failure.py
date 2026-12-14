"""Trigger the failure predicted in failure/PREDICTION.md, and record what happened.

Order, enforced by this script:

1. the gate is asked about the untouched proposal, and must say APPROVED;
2. one posting's `location` is changed and nothing else;
3. the gate is asked again, and both digests are recorded whatever it says;
4. the independent check is run on its own;
5. the proposal is restored and the gate is asked a third time.

Step 5 matters: a demonstration that leaves the repository in the failed state has not
shown recovery, it has shown breakage. The restore is byte-for-byte from a copy taken
in step 1, and step 5 proves it by the digests matching again.

Described-only earns nothing, so every line in the report below is this script's own
captured output and the report says which function produced it.

Run:  python3 -m tools.controlled_failure
Writes: reports/controlled-failure.md
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from approval import fingerprint as fp  # noqa: E402
from approval import gate  # noqa: E402
from approval import rehash  # noqa: E402

PROPOSAL = ROOT / "proposal" / "proposal.json"

#: The change is always to `location`, because that is the field APPROVAL.md §3.2 left
#: outside the fingerprint. Which posting and which direction depends on what is
#: actually in the proposal at the time, so that this runs against whatever the
#: approver approved rather than against a proposal chosen to suit the demonstration.
#: A posting inside the persona's locations is moved outside them, which is the
#: direction that matters: it is the change a narrowing is supposed to prevent.
ELSEWHERE = "Stockholm"
HOME = "New York, NY"


def _pick_target(items: list[dict]) -> tuple[str, str, str]:
    """Return (identity, from, to) for the first item, by identity order."""
    item = sorted(items, key=lambda i: i["identity"])[0]
    current = item["location"]
    target_to = HOME if ELSEWHERE.casefold() in (current or "").casefold() \
        else ELSEWHERE
    return item["identity"], current, target_to


def _digests() -> tuple[str, str]:
    proposal = json.loads(PROPOSAL.read_text())
    return (fp.fingerprint(proposal["items"], proposal),
            fp.bytes_digest(PROPOSAL))


def _gate_lines(result: dict) -> list[str]:
    lines = [f"outcome: {result['outcome']}"
             + (f"   code: {result['code']}" if result.get("code") else "")]
    lines.append(f"detail : {result['detail']}")
    for c in result.get("checks", []):
        lines.append(f"  {c['id']}  {'pass' if c['passed'] else 'FAIL'}  "
                     f"{c['code']:<14} {c['detail']}")
    if result.get("disagreement"):
        lines.append("")
        lines.append(result["disagreement"])
    return lines


def main() -> int:
    if not (ROOT / "approval" / "approval.json").exists():
        sys.exit("no approval on disk. Run tools/review_sheet.py, read it, then "
                 "tools/approve.py, before triggering a failure against an approval "
                 "that does not exist.")

    report: list[str] = [
        "# The controlled failure, triggered and caught",
        "",
        "Produced by `python3 -m tools.controlled_failure`. Every block below is that "
        "script's captured output, not a description of it.",
        "",
        "Predicted in `failure/PREDICTION.md`, which was committed before "
        "`approval/` contained any code. The prediction: changing a posting's "
        "`location` leaves the field-list fingerprint (P4) unchanged, changes the byte "
        "digest (P5), and the gate refuses with `R-BYTES` having failed closed on the "
        "disagreement.",
        "",
    ]

    # --- 1. the untouched proposal -------------------------------------------------
    original = PROPOSAL.read_bytes()
    fp_before, bytes_before = _digests()
    before = gate.evaluate()

    report += [
        "## 1. Before: the proposal as it was approved",
        "",
        "```",
        *_gate_lines(before),
        "```",
        "",
        f"- field-list fingerprint: `{fp_before}`",
        f"- byte digest:            `{bytes_before}`",
        "",
    ]

    if before["outcome"] != gate.Outcome.APPROVED:
        report += [
            "**The gate did not say APPROVED before the change, so nothing below "
            "would demonstrate anything about under-coverage. Stopped here rather "
            "than triggering a failure on top of a refusal.**",
            "",
        ]
        if before.get("code") == "R-REPLAY":
            report += [
                "The reason is `R-REPLAY`: the approval has already been spent by "
                "`approval.gate --run`. An approval authorises one run, and this "
                "demonstration needs a live one.",
                "",
                "Run this script **before** `approval.gate --run`, not after. "
                "`approval.gate --check` evaluates the predicates without consuming "
                "anything, so the order that works is: approve, `--check`, this "
                "script, then `--run`. This script restores the proposal "
                "byte-for-byte, so the approval it leaves behind is still good for "
                "`--run` afterwards.",
                "",
                "Found by rehearsing the published command sequence rather than "
                "trusting it; FRICTIONAL.md records it.",
                "",
            ]
        (ROOT / "reports").mkdir(exist_ok=True)
        (ROOT / "reports" / "controlled-failure.md").write_text(
            "\n".join(report) + "\n")
        print("\n".join(report))
        return 1

    # --- 2. the change ---------------------------------------------------------------
    data = json.loads(PROPOSAL.read_text())
    target, loc_from, loc_to = _pick_target(data["items"])
    changed = False
    for item in data["items"]:
        if item["identity"] == target:
            item["location"] = loc_to
            changed = True
    if not changed:                                          # pragma: no cover
        sys.exit(f"{target} is not in the proposal")
    PROPOSAL.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n")

    report += [
        "## 2. The change: one field, one posting",
        "",
        f"`{target}`'s `location`: **{loc_from}** to **{loc_to}**. Nothing else was "
        "touched. The score, the title, the board and the URL are all as they were, "
        "so the posting still claims to be the same posting it was approved as while "
        "claiming to be somewhere else entirely.",
        "",
        ("This is the narrowed proposal, which is the whole point: narrowing dropped "
         "the postings outside the persona's locations, and a fingerprint that does "
         "not cover `location` cannot tell that one of the survivors has since been "
         "moved back out of them."
         if data.get("narrowed") else
         "This is the un-narrowed proposal, so the change moves a posting the persona "
         "could work in to somewhere it could not. The narrowed proposal is the "
         "sharper version of the same demonstration."),
        "",
    ]

    # --- 3. the gate, again -----------------------------------------------------------
    fp_after, bytes_after = _digests()
    after = gate.evaluate()

    report += [
        "## 3. After: what the gate says",
        "",
        "```",
        *_gate_lines(after),
        "```",
        "",
        "| | before | after | moved? |",
        "|---|---|---|---|",
        f"| field-list fingerprint (P4) | `{fp.short(fp_before)}` | "
        f"`{fp.short(fp_after)}` | "
        f"**{'yes' if fp_before != fp_after else 'no'}** |",
        f"| byte digest (P5) | `{fp.short(bytes_before)}` | `{fp.short(bytes_after)}` | "
        f"**{'yes' if bytes_before != bytes_after else 'no'}** |",
        "",
    ]

    p4 = next(c for c in after["checks"] if c["id"] == "P4")
    p5 = next(c for c in after["checks"] if c["id"] == "P5")
    held = (p4["passed"] and not p5["passed"]
            and after["code"] == "R-BYTES"
            and after.get("fail_closed_on_disagreement") is True)

    report += [
        "## 4. Did the prediction hold?",
        "",
        f"- P4 passed: **{p4['passed']}** (predicted: pass)",
        f"- P5 passed: **{p5['passed']}** (predicted: fail)",
        f"- refusal code: **{after['code']}** (predicted: `R-BYTES`)",
        f"- failed closed on the disagreement: "
        f"**{after.get('fail_closed_on_disagreement')}**",
        "",
        (f"**The prediction held exactly.** The field-list fingerprint did not notice "
         f"that `{target}` moved from **{loc_from}** to **{loc_to}**, because "
         f"`location` is outside the hand-maintained field list, and APPROVAL.md §3.2 "
         f"said so before any of this code existed. The byte digest noticed, the gate "
         f"refused, and nothing downstream was written."
         if held else
         "**The prediction did not hold.** What actually happened is in the block "
         "above, and `FRICTIONAL.md` records the difference. A prediction that misses "
         "is a result; editing the prediction to match would not be."),
        "",
    ]

    # --- 5. the independent check on its own --------------------------------------
    report += ["## 5. The independent check, run by itself", "",
               "`python3 -m approval.rehash`:", "", "```"]
    import io
    import contextlib
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        rehash_code = rehash.main()
    report += buffer.getvalue().rstrip("\n").split("\n")
    report += ["```", "",
               f"exit status {rehash_code}.",
               "",
               "It reports a mismatch without being able to say which field moved. "
               "That is the property, not a shortcoming: not reading fields is exactly "
               "why it cannot inherit the field list's blind spot.",
               ""]

    # --- 6. restore and re-check -----------------------------------------------------
    PROPOSAL.write_bytes(original)
    fp_restored, bytes_restored = _digests()
    restored = gate.evaluate()

    report += [
        "## 6. Recovery: the proposal restored, the gate asked a third time",
        "",
        "```",
        *_gate_lines(restored),
        "```",
        "",
        f"- field-list fingerprint back to `{fp.short(fp_restored)}`: "
        f"**{fp_restored == fp_before}**",
        f"- byte digest back to `{fp.short(bytes_restored)}`: "
        f"**{bytes_restored == bytes_before}**",
        "",
        "The restore is byte-for-byte from the copy taken in step 1. A demonstration "
        "that ends in the failed state has shown breakage, not recovery.",
        "",
        "## 7. What was actually fixed, and what was not",
        "",
        "The gate behaved correctly throughout. What was wrong was the **coverage of "
        "the field list**, and restoring a file does not fix that. The fix decided in "
        "`failure/PREDICTION.md` §6 before this was triggered has two parts, and only "
        "one of them is in place at this commit:",
        "",
        "- **in place:** `approval.fingerprint.coverage_gaps`, over proposal items "
        "**and** the proposal's own top-level keys, pinned by "
        "`test_coverage_gaps_finds_an_unaccounted_field` and "
        "`test_coverage_gaps_finds_a_top_level_field_in_no_list`. A new field cannot "
        "silently escape coverage — it fails those tests until someone files it with "
        "a written reason. The top-level half exists because it did escape once: "
        "`\"narrowed\"` was added in a later commit and the fingerprint did not "
        "notice, which is amendment A1.",
        f"- **not in place:** `location` is still outside `FIELD_LIST` at "
        f"fingerprint {fp.FINGERPRINT_VERSION}. Moving it in raises the version "
        f"again and invalidates every approval issued under "
        f"{fp.FINGERPRINT_VERSION}, which is correct and is a decision for the "
        f"approver, not for this script. `DECISION.md` is where that decision is "
        f"recorded.",
        "",
        "## 8. What this does not demonstrate",
        "",
        "That the gate catches failures. It catches *this* failure, which was chosen, "
        "predicted and triggered by the same person who wrote both checks. "
        "`packet/09-audit-note.md`'s Gap Account says what that is worth.",
        "",
    ]

    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "controlled-failure.md").write_text("\n".join(report) + "\n")
    print("\n".join(report))
    return 0 if held else 1


if __name__ == "__main__":
    raise SystemExit(main())
