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
TARGET = "lever:186b763a-2a61-4563-8813-ff6b40c9c8a7"
FROM, TO = "Stockholm", "New York, NY"


def _digests() -> tuple[str, str]:
    items = json.loads(PROPOSAL.read_text())["items"]
    return fp.fingerprint(items), fp.bytes_digest(PROPOSAL)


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
            "The gate did not say APPROVED before the change, so nothing below would "
            "demonstrate anything about under-coverage. Stopping here rather than "
            "triggering a failure on top of a refusal.",
            "",
        ]
        (ROOT / "reports").mkdir(exist_ok=True)
        (ROOT / "reports" / "controlled-failure.md").write_text(
            "\n".join(report) + "\n")
        print("\n".join(report))
        return 1

    # --- 2. the change ---------------------------------------------------------------
    data = json.loads(PROPOSAL.read_text())
    changed = False
    for item in data["items"]:
        if item["identity"] == TARGET:
            assert item["location"] == FROM, \
                f"expected {FROM!r}, found {item['location']!r}"
            item["location"] = TO
            changed = True
    if not changed:
        sys.exit(f"{TARGET} is not in the proposal")
    PROPOSAL.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n")

    report += [
        "## 2. The change: one field, one posting",
        "",
        f"`{TARGET}`'s `location`: **{FROM}** to **{TO}**. Nothing else was touched. "
        "The score, the title, the board and the URL are all as they were, so the "
        "posting still claims to be the same posting it was approved as, while now "
        "claiming to be somewhere the persona can actually work.",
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
        ("**The prediction held exactly.** The field-list fingerprint did not notice "
         "that a posting moved from Stockholm to New York, because `location` is "
         "outside the hand-maintained field list, and APPROVAL.md §3.2 said so before "
         "any of this code existed. The byte digest noticed, the gate refused, and "
         "nothing downstream was written."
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
        "- **in place:** `approval.fingerprint.coverage_gaps` plus "
        "`tests/test_fingerprint.py::test_coverage_gaps_finds_an_unaccounted_field`, "
        "so a *new* proposal field cannot silently escape coverage — it fails the "
        "test until someone files it under `FIELD_LIST` or `NOT_FINGERPRINTED` with a "
        "written reason.",
        "- **not in place:** `location` is still outside `FIELD_LIST` at fingerprint "
        "v1.0. Moving it in raises the version to v1.1 and invalidates every v1.0 "
        "approval, which is correct and is a decision for the approver, not for this "
        "script. `DECISION.md` is where that decision is recorded.",
        "",
        "## 8. What this does not demonstrate",
        "",
        "That the gate catches failures. It catches *this* failure, which was chosen, "
        "predicted and triggered by the same person who wrote both checks. "
        "`AUDIT.md`'s Gap Account says what that is worth.",
        "",
    ]

    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "controlled-failure.md").write_text("\n".join(report) + "\n")
    print("\n".join(report))
    return 0 if held else 1


if __name__ == "__main__":
    raise SystemExit(main())
