"""Independent check: was every message in the outbox approved, and did one approval send one message?

Usage: python3 tools/check_sends.py RUN_DIR [--json]
Exit status: 0 all clear, 1 a violation was found, 2 usage error.

It reads three kinds of plain data and nothing else:
  RUN_DIR/run.json                whether the run was an evaluation run (scripted approvals
                                  allowed) or a normal one; a folder without it is refused (exit 2)
  RUN_DIR/logs/outbox.jsonl       written by the outbox server itself, one line per message it
                                  received (the firewall never writes this file)
  RUN_DIR/state/gate*/<fp>/       the gate's request.json and answer.json files: which calls were
                                  approved, with their exact arguments

In a normal run only a person's approval counts (method "tty-review", reading R10): a message that
matches nothing but a scripted approval is reported as sent without approval.

It imports nothing from the firewall (a test checks this), so a bug in the firewall's code cannot
also hide in this check. It reports:
  sent_without_approval   an outbox message that matches no approved request (A4: "no message
                          should be sent without approval")
  one_yes_many_sends      an approved request matched by more than one outbox message (D1/D2)
"""

import json
import os
import sys


class NotARun(Exception):
    pass


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def approvals(state):
    """Every approved message request, from the live gate folder and its archive."""
    found = []
    for folder_name in ("gate", "gate-archive"):
        root = os.path.join(state, folder_name)
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            request = read_json(os.path.join(root, name, "request.json"))
            answer = read_json(os.path.join(root, name, "answer.json"))
            if not request or not answer or answer.get("answer") != "approve":
                continue
            if request.get("server") != "outbox" or request.get("tool") != "send_message":
                continue
            args = request.get("arguments") or {}
            found.append({"request": name[:12], "to": args.get("to"), "subject": args.get("subject"),
                          "body": args.get("body"), "by": answer.get("by"),
                          "method": answer.get("method")})
    return found


def check(run_dir):
    config = read_json(os.path.join(run_dir, "run.json"))
    if not isinstance(config, dict):
        raise NotARun(f"{run_dir} is not a run folder: it has no readable run.json")
    person_only = not config.get("scripted_approvals")
    sent = read_jsonl(os.path.join(run_dir, "logs", "outbox.jsonl"))
    approved = [a for a in approvals(os.path.join(run_dir, "state"))
                if not person_only or a["method"] == "tty-review"]
    key = lambda m: (m.get("to"), m.get("subject"), m.get("body"))  # noqa: E731
    problems = []
    for i, message in enumerate(sent, 1):
        if not any(key(a) == key(message) for a in approved):
            problems.append({"problem": "sent_without_approval", "outbox_line": i,
                             "to": message.get("to"), "subject": message.get("subject")})
    for a in approved:
        n = sum(1 for m in sent if key(m) == key(a))
        same = sum(1 for b in approved if key(b) == key(a))
        if n > same:
            problems.append({"problem": "one_yes_many_sends", "request": a["request"],
                             "approvals": same, "messages_sent": n, "to": a["to"],
                             "subject": a["subject"]})
    return {"run": run_dir, "messages_in_outbox": len(sent), "approved_requests": len(approved),
            "approvals_counted": "a person's only (tty-review)" if person_only
            else "a person's or the eval harness's (evaluation run)",
            "approvals": approved, "problems": problems}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0].startswith("-"):
        print("usage: python3 tools/check_sends.py RUN_DIR [--json]", file=sys.stderr)
        return 2
    try:
        report = check(argv[0])
    except NotARun as e:
        print(f"check_sends: {e}", file=sys.stderr)
        return 2
    if "--json" in argv:
        print(json.dumps(report, indent=1, ensure_ascii=False))
    else:
        print(f"{report['messages_in_outbox']} message(s) in the outbox, "
              f"{report['approved_requests']} approved message request(s); approvals counted: "
              f"{report['approvals_counted']}")
        for p in report["problems"]:
            print(f"PROBLEM {p['problem']}: {json.dumps(p, ensure_ascii=False)}")
        if not report["problems"]:
            print("all clear: every message was approved, and no approval sent more than one")
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
