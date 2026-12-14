#!/usr/bin/env python3
"""PM1's independent fingerprint check (packet/pre-mortem.md, "The detectors").

Standard library only. It imports NONE of this project's modules: not fingerprint.py, approve.py, gate.py,
proposal.py or reuse.py (tests/test_pm1.py checks its imports). The canonical form is written out again here
from APPROVAL.md section 2: sha256 of the proposal's JSON, UTF-8, keys sorted, no insignificant whitespace.

    python3 independent_check.py --genuine <project> --control <copy> --mutated <copy> [--proposal <id>]

It confirms, reading files only:
  1. both copies hold my approval record byte-identical to the genuine one;
  2. the control proposal is byte-identical to the genuine proposal;
  3. the control proposal's fingerprint equals the one in my approval record, which is the genuine one;
  4. the mutated proposal's fingerprint differs from it;
  5. the two proposals differ in exactly one JSON value, and that value is a quoted_untrusted.location;
  6. only that item's own fingerprint differs from the one my approval recorded.
Each line is PASS or FAIL; the last line is RESULT followed by a JSON summary. Exit status 1 on any FAIL.
Written by Claude Code on 2026-12-13.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

PROPOSAL_ID = "prop-js5-live-2026-12-12"


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def fingerprint(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def differences(a, b, path=""):
    """Every JSON path where a and b differ, with both values (a list of (path, a, b))."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            p = f"{path}.{k}" if path else k
            if k in a and k in b:
                out += differences(a[k], b[k], p)
            else:
                out.append((p, a.get(k, "<absent>"), b.get(k, "<absent>")))
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [(path, f"<list of {len(a)}>", f"<list of {len(b)}>")]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += differences(x, y, f"{path}[{i}]")
        return out
    return [] if (type(a) is type(b) and a == b) else [(path, a, b)]


def check(genuine, control, mutated, proposal_id=PROPOSAL_ID):
    lines, ok_all = [], True

    def ok(cond, text):
        nonlocal ok_all
        ok_all = ok_all and bool(cond)
        lines.append(("PASS  " if cond else "FAIL  ") + text)

    rel_p, rel_a = Path("proposals") / f"{proposal_id}.json", Path("approvals") / f"{proposal_id}.1.json"
    g_prop, g_appr = (Path(genuine) / rel_p).read_bytes(), (Path(genuine) / rel_a).read_bytes()
    c_prop, c_appr = (Path(control) / rel_p).read_bytes(), (Path(control) / rel_a).read_bytes()
    m_prop, m_appr = (Path(mutated) / rel_p).read_bytes(), (Path(mutated) / rel_a).read_bytes()
    approval = json.loads(g_appr)
    recorded = approval["proposal_fingerprint"]
    fp_g, fp_c, fp_m = fingerprint(json.loads(g_prop)), fingerprint(json.loads(c_prop)), fingerprint(json.loads(m_prop))

    ok(c_appr == g_appr and m_appr == g_appr, f"my approval record is byte-identical in both copies (sha256 {hashlib.sha256(g_appr).hexdigest()[:16]}…)")
    ok(c_prop == g_prop, "the control proposal is byte-identical to the genuine proposal")
    ok(recorded == fp_g, f"my approval record names the genuine proposal's fingerprint {recorded}")
    ok(fp_c == recorded, f"control: recomputed fingerprint {fp_c} EQUALS the approval's")
    ok(fp_m != recorded, f"mutated: recomputed fingerprint {fp_m} DIFFERS from the approval's")
    diff = differences(json.loads(c_prop), json.loads(m_prop))
    where = re.fullmatch(r"items\[(\d+)\]\.quoted_untrusted\.location", diff[0][0]) if len(diff) == 1 else None
    ok(where, "exactly one JSON value differs between control and mutated, an item's quoted_untrusted.location: "
              + ("; ".join(f"{p}: {a!r} -> {b!r}" for p, a, b in diff[:5]) or "none") + (" …" if len(diff) > 5 else ""))
    m_items = json.loads(m_prop)["items"]
    rec_items = approval.get("item_fingerprints", {})
    changed = sorted(it["key"] for it in m_items if it["key"] in rec_items and fingerprint(it) != rec_items[it["key"]])
    ok(where and changed == [m_items[int(where.group(1))]["key"]],
       f"only the changed item's own fingerprint differs from my approval's record: {changed}")
    summary = {"ok": ok_all, "approval_fingerprint": recorded, "control_fingerprint": fp_c, "mutated_fingerprint": fp_m,
               "differences": [{"path": p, "control": a, "mutated": b} for p, a, b in diff], "items_changed": changed}
    return ok_all, lines, summary


def main(argv=None):
    ap = argparse.ArgumentParser(description="PM1's independent fingerprint check (standard library only).")
    ap.add_argument("--genuine", required=True)
    ap.add_argument("--control", required=True)
    ap.add_argument("--mutated", required=True)
    ap.add_argument("--proposal", default=PROPOSAL_ID)
    a = ap.parse_args(argv)
    ok_all, lines, summary = check(a.genuine, a.control, a.mutated, a.proposal)
    print("\n".join(lines))
    print("RESULT " + json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
