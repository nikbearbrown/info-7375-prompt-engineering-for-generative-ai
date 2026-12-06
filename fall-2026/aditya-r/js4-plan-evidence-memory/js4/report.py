"""The downstream gate: a digest is published only if the independent verifier passes it (PLAN E15, §7)."""
import json
from pathlib import Path

from js4 import verify


def publish(root, digest_path, out_dir):
    digest_path, out_dir = Path(digest_path), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = verify.verify_text(root, digest_path.read_text(encoding="utf-8"))
    (out_dir / "digest_check.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [f"# Report for `{digest_path.name}`", ""]
    if res["verdict"] == "PASS":
        lines += [f"**Digest PUBLISHED.** {res['n_facts']} facts checked by `js4/verify.py`, 0 failed.", ""]
    else:
        lines += [f"**Digest WITHHELD.** {res['n_fail']} of {res['n_facts']} facts failed independent verification. "
                  "No part of this digest is published. Exit 3 (PLAN §7: a failed check is not retried).", "",
                  "| fact | subject · predicate | claimed | verifier found | evidence |", "|---|---|---|---|---|"]
        for f in res["facts"]:
            if f["result"] == "FAIL":
                ev = json.dumps(f.get("evidence", {}), ensure_ascii=False)[:300].replace("|", "\\|")
                lines.append(f"| {f['id']} | `{f.get('subject')}` · {f.get('pred')} | {f['claimed']} | {f['expected']} | {ev} |")
        lines.append("")
    hr = [f for f in res["facts"] if f["result"] == "NEEDS_HUMAN_READ"]
    if hr:
        lines += [f"**Needs a human read ({len(hr)}).** The generator found no work-authorization statement, but the "
                  "verifier's broader scan found candidate sentences. The digest's claim stands only as \"not found by "
                  "this scan\", and the sentences below need reading:", ""]
        for f in hr:
            for s in f["evidence"].get("broader_scan_sentences", []):
                lines.append(f"- {f['id']} `{f['subject']}`: “{s}”")
        lines.append("")
    text = "\n".join(lines)
    (out_dir / "REPORT.md").write_text(text, encoding="utf-8")
    return res["verdict"], text
