"""Controlled failure, SEEDED: replay a real saved receipt with a stand-in Claude reply.

Lavanya R's choice (notes/2026-12-19-recovery-and-d04-decisions.md, item 1A). The receipt is
real (from an approved run); the Claude reply is NOT a Claude response: it is a stand-in
written to force the premortem ("Claude labels a registry outage as fail"). Nothing runs in
Docker and Claude is not called. The output says SEEDED on every line that matters.

    python3 -m checker.replay RECEIPT_JSON --quote-contains TEXT --out FILE
"""
import argparse
import datetime
import json
import sys

from . import signals
from .receipt import Receipt
from .steps import Step
from .verdicts import decide

STAND_IN_REASON = ("SEEDED stand-in reply, not written by Claude: it labels the outage as a "
                   "README defect to trigger the premortem on purpose.")


def replay(receipt_path, quote_contains):
    saved = json.load(open(receipt_path))
    step = Step(**saved["step"])
    r = saved["receipt"]
    receipt = Receipt(**r)
    quote = next(l for l in receipt.output.splitlines() if quote_contains in l)
    stand_in = {"verdict": "fail", "readme_line": step.readme_line, "quote": quote,
                "reason": STAND_IN_REASON}
    v = decide(step, receipt, stand_in)
    return {
        "label": "SEEDED replay (real receipt, stand-in Claude reply)",
        "ran_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "receipt_file": receipt_path,
        "network_signals_in_use": signals.network_signals(),
        "warning_signals_in_use": signals.warning_signals(),
        "stand_in_reply": stand_in,
        "network_signal_found": signals.find_network_signal(receipt.output),
        "final_verdict": v.label,
        "final_reason": v.reason,
        "claude_original": v.claude_original,
        "override_signal": v.override_signal,
    }


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m checker.replay")
    p.add_argument("receipt")
    p.add_argument("--quote-contains", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    res = replay(a.receipt, a.quote_contains)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=2)
    print(f"{res['label']}: network signal found = {res['network_signal_found']!r}; "
          f"final verdict = {res['final_verdict']} ({res['final_reason']})")


if __name__ == "__main__":
    sys.exit(main())
