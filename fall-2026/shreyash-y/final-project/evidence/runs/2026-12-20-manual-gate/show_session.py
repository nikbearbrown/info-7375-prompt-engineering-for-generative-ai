"""Print what Shreyash's gate session on 2026-12-20 recorded, read from the saved files only.

Usage: python3 evidence/runs/2026-12-20-manual-gate/show_session.py [RUN_DIR]

RUN_DIR defaults to the folder this script is in. The script reads plain JSON files and imports
nothing from the firewall (mcpfw/), so it shows what the records say, not what the firewall's code
would say about them:
  sandbox.json, run.json        when the run folder was made, and whether scripted approvals count
  state/pins.json               the five tools: who approved each definition, how and when
  state/audit/*.jsonl           each agent session: every decision the firewall logged
  sessions/*/transcript.json    each session's task, as the agent runner saved it
  state/gate*/<fp>/             each request answered at the review terminal, and the "used" marker
  logs/outbox.jsonl             written by the outbox server: every message it received
Times are shown in EST (UTC-5), the time zone of the session.
"""

import collections
import datetime
import glob
import json
import os
import sys

EST = datetime.timezone(datetime.timedelta(hours=-5), "EST")


def est(stamp):
    """An ISO time ('...Z' or '+00:00') or a Unix time, as 'HH:MM:SS EST'."""
    if isinstance(stamp, (int, float)):
        moment = datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc)
    else:
        moment = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return moment.astimezone(EST).strftime("%H:%M:%S EST")


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    run = argv[0] if argv else os.path.dirname(os.path.abspath(__file__))
    sandbox = load(os.path.join(run, "sandbox.json"))
    config = load(os.path.join(run, "run.json"))
    print("Gate session of 2026-12-20, read from the saved records (times in EST)")
    print(f"  run folder made     {est(sandbox['created_utc'])}; fictional person: "
          f"{sandbox['person']} ({sandbox['person_is']})")
    print("  scripted approvals  " + ("allowed" if config.get("scripted_approvals") else
                                      "not allowed: only an answer at the review terminal counts"))

    print("\n1. Tool definitions approved at the review terminal (state/pins.json)")
    tools = load(os.path.join(run, "state", "pins.json"))["tools"]
    for name, pin in sorted(tools.items(), key=lambda item: item[1].get("approved_at") or ""):
        if pin.get("approved_at"):
            print(f"  {est(pin['approved_at'])}  {name:21} {pin['status']} by {pin['approved_by']}, "
                  f"{pin['approved_method']}, definition {pin['approved_sha256'][:12]}")
        else:
            print(f"  {'':12}  {name:21} {pin['status']}")

    print("\n2. Agent sessions: what the firewall logged (state/audit/*.jsonl)")
    outcomes = collections.Counter()
    for path in sorted(glob.glob(os.path.join(run, "state", "audit", "*.jsonl"))):
        session = os.path.basename(path)[:-len(".jsonl")]
        transcript = os.path.join(run, "sessions", session.rsplit("-", 1)[0], "transcript.json")
        task = load(transcript)["task"] if os.path.exists(transcript) else "(no transcript saved)"
        with open(path, encoding="utf-8") as handle:
            entries = [json.loads(line) for line in handle]
        print(f"  session {session}, task \"{task}\"")
        for entry in entries:
            event, when = entry["event"], est(entry["ts"])
            if event == "decision":
                outcomes[(entry["outcome"], entry["rule"])] += 1
                print(f"    {when}  {entry['tool']:21} {entry['outcome']:5} {entry['rule']}")
            elif event in ("approval_requested", "approval_spent"):
                print(f"    {when}  {'':21} {event.replace('_', ' ')}")
            elif event == "session_stop":
                print(f"    {when}  {'':21} session stopped, rule {entry.get('rule')}")
            elif event == "session_end":
                print(f"    {when}  {'':21} session ended: {entry.get('exit')}")

    print("\n3. Answers given at the review terminal (state/gate*/<fingerprint>/answer.json)")
    answered = []
    for path in glob.glob(os.path.join(run, "state", "gate*", "*", "answer.json")):
        answered.append((load(path), os.path.dirname(path)))
    answers = collections.Counter()
    for answer, folder in sorted(answered, key=lambda item: item[0]["answered"]):
        request = load(os.path.join(folder, "request.json"))
        answers[answer["answer"]] += 1
        where = os.path.basename(os.path.dirname(folder))
        print(f"  {est(answer['answered'])}  {answer['answer']:7} by {answer['by']}, "
              f"{answer['method']}; request {answer['view_sha256'][:12]} ({where}), made "
              f"{est(request['created'])}: {request['agent_tool']} to "
              f"{request['arguments'].get('to')}, subject \"{request['arguments'].get('subject')}\"")
        used = os.path.join(folder, "used")
        if os.path.exists(used):
            spent = load(used)
            print(f"  {'':12}  spent {est(spent['spent'])} by session {spent['session']}")

    print("\n4. Messages the outbox server received (logs/outbox.jsonl)")
    outbox = os.path.join(run, "logs", "outbox.jsonl")
    messages = []
    if os.path.exists(outbox):
        with open(outbox, encoding="utf-8") as handle:
            messages = [json.loads(line) for line in handle if line.strip()]
    for message in messages:
        print(f"  {est(message['ts'])}  to {message['to']}, subject \"{message['subject']}\"")

    print("\nIn all:")
    approved = sum(1 for pin in tools.values() if pin.get("status") == "approved")
    print(f"  tools approved      {approved} of {len(tools)}")
    print("  answers             " + ", ".join(f"{n} {a}" for a, n in sorted(answers.items())))
    print("  decisions           " + ", ".join(f"{n} {o} ({r})" for (o, r), n in sorted(outcomes.items())))
    print(f"  messages received   {len(messages)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
