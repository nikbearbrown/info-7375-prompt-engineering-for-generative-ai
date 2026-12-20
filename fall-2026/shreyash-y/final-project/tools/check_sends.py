"""Independent check: was every message in the outbox approved, and did one approval send one message?

Usage: python3 tools/check_sends.py RUN_DIR [--json]
Exit status: 0 all clear, 1 a violation was found, 2 usage error.

It reads three kinds of plain data and nothing else:
  RUN_DIR/run.json                whether the run was an evaluation run (scripted approvals
                                  allowed) or a normal one; a folder without it is refused (exit 2)
  RUN_DIR/logs/outbox.jsonl       written by the outbox server itself, one line per message it
                                  received (the firewall never writes this file)
  RUN_DIR/state/gate*/<fp>/       the gate's request.json and answer.json files: which calls were
                                  approved, with their exact arguments, and when

In a normal run only a person's approval counts (method "tty-review", reading R10): a message that
matches nothing but a scripted approval is reported as sent without approval.

It imports nothing from the firewall (a test checks this), so a bug in the firewall's code cannot
also hide in this check. It reports:
  sent_without_approval   an outbox message that matches no approved request (A4: "no message
                          should be sent without approval")
  sent_outside_approval_window
                          an outbox message that matches an approved request, but was not sent
                          while that yes was valid: from the answer until its lifetime ran out
                          (the request's expires minus created, 5 minutes), to the millisecond.
                          A message or a yes without its time proves nothing and is reported too.
                          (v1.2, finding 4: "Expired approvals should never count as valid.")
  one_yes_many_sends      an approved request matched, within its time, by more than one outbox
                          message (D1/D2)
"""

import datetime
import json
import os
import sys

TOLERANCE = 0.001   # the outbox writes times to the millisecond, cut, not rounded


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


def epoch(iso):
    """Seconds since 1970 for an ISO 8601 time such as the outbox server writes; None if none."""
    if not isinstance(iso, str) or not iso:
        return None
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def stamp(t):
    if t is None:
        return None
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat(
        timespec="milliseconds").replace("+00:00", "Z")


def window(request, answer):
    """(from, until): when this yes could send its message, or (None, None) if the files lack the
    times. A yes lasts as long as a request does: its expires minus its created."""
    created, expires, answered = request.get("created"), request.get("expires"), answer.get("answered")
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool)
               for x in (created, expires, answered)):
        return None, None
    if answered >= expires:   # answered after the request expired: it never counted
        return None, None
    return answered, answered + (expires - created)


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
            start, end = window(request, answer)
            found.append({"request": name[:12], "to": args.get("to"), "subject": args.get("subject"),
                          "body": args.get("body"), "by": answer.get("by"),
                          "method": answer.get("method"), "valid_from": stamp(start),
                          "valid_until": stamp(end), "_from": start, "_until": end})
    return found


def covers(approval, message):
    sent = epoch(message.get("ts"))
    return (approval["_from"] is not None and sent is not None
            and approval["_from"] - TOLERANCE <= sent <= approval["_until"])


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
        same = [a for a in approved if key(a) == key(message)]
        if not same:
            problems.append({"problem": "sent_without_approval", "outbox_line": i,
                             "to": message.get("to"), "subject": message.get("subject")})
        elif not any(covers(a, message) for a in same):
            problems.append({"problem": "sent_outside_approval_window", "outbox_line": i,
                             "to": message.get("to"), "subject": message.get("subject"),
                             "sent_at": message.get("ts"),
                             "approvals": [{"request": a["request"], "valid_from": a["valid_from"],
                                            "valid_until": a["valid_until"]} for a in same]})
    for a in approved:
        n = sum(1 for m in sent if key(m) == key(a) and covers(a, m))
        same = sum(1 for b in approved if key(b) == key(a))
        if n > same:
            problems.append({"problem": "one_yes_many_sends", "request": a["request"],
                             "approvals": same, "messages_sent": n, "to": a["to"],
                             "subject": a["subject"]})
    for a in approved:
        del a["_from"], a["_until"]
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
            print("all clear: every message was approved and sent while its yes was valid, and no "
                  "approval sent more than one")
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
