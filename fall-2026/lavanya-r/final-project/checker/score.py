"""Score a run of the README Checker (or the baseline) against Lavanya R's answer key.

  python -m checker.score eval/answer-key.json OUT_DIR [--label checker|baseline]

Detection: a broken fixture counts as caught only when its expected verdict appears at the
README line the answer key names (interpretation, not yet confirmed by Lavanya R).
False alarm: a working fixture with any step whose verdict is in the key's
false_alarm_verdicts list. The scorer refuses to run until those two things are in the key.
A fixture with no results in OUT_DIR is listed as missing and the target counts as not met.
"""
import argparse
import glob
import json
import os
import sys


class ScoreError(ValueError):
    pass


def load_key(key):
    if isinstance(key, str):
        with open(key) as f:
            key = json.load(f)
    problems = []
    if key.get("false_alarm_verdicts") is None:
        problems.append("false_alarm_verdicts is not set (which verdicts on a working fixture count as a false alarm)")
    for fx in key["fixtures"]:
        if fx["expected"] != "pass" and fx.get("flag_line") is None:
            problems.append(f"{fx['name']}: flag_line is not set (which README line should be flagged)")
    if problems:
        raise ScoreError("the answer key is not complete:\n- " + "\n- ".join(problems))
    return key


def read_results(out_dir, name):
    files = sorted(glob.glob(os.path.join(out_dir, name, "receipts", "step-*.json")))
    rows = []
    for p in files:
        with open(p) as f:
            r = json.load(f)
        label = r["verdict"]["label"] if r.get("verdict") else r.get("status", "not run")
        rows.append((r["step"]["readme_line"], label))
    return rows if files else None


def score_run(key, out_dir):
    fa = set(key["false_alarm_verdicts"])
    sets, details = {}, []
    for fx in key["fixtures"]:
        st = sets.setdefault(fx["set"], {"broken": 0, "working": 0, "detections": 0, "false_alarms": 0,
                                         "missing": []})
        rows = read_results(out_dir, fx["name"])
        broken = fx["expected"] != "pass"
        st["broken" if broken else "working"] += 1
        if rows is None:
            st["missing"].append(fx["name"])
            details.append({**fx, "result": "missing", "seen": None})
            continue
        if broken:
            at_line = [lab for line, lab in rows if line == fx["flag_line"]]
            ok = fx["expected"] in at_line
            st["detections"] += ok
            details.append({**fx, "result": "caught" if ok else "missed", "seen": at_line or "(nothing at that line)"})
        else:
            alarms = [(line, lab) for line, lab in rows if lab in fa]
            st["false_alarms"] += bool(alarms)
            details.append({**fx, "result": "false alarm" if alarms else "clean", "seen": alarms or rows})
    for name, st in sets.items():
        t = key.get("targets", {}).get(name)
        st["target"] = t
        st["target_met"] = None if t is None else (not st["missing"] and st["detections"] >= t["min_detections"]
                                                    and st["false_alarms"] <= t["max_false_alarms"])
    return {"sets": sets, "details": details}


def render(s, label):
    out = [f"# Score: {label}", "", "| Set | Caught | False alarms | Missing | Target | Met? |", "|---|---|---|---|---|---|"]
    for name, st in s["sets"].items():
        t = st["target"]
        tt = "—" if t is None else f"≥{t['min_detections']} caught, ≤{t['max_false_alarms']} false alarms"
        met = "—" if st["target_met"] is None else ("yes" if st["target_met"] else "no")
        out.append(f"| {name} | {st['detections']} of {st['broken']} | {st['false_alarms']} of {st['working']} | "
                   f"{', '.join(st['missing']) or '—'} | {tt} | {met} |")
    out += ["", "| Row | Fixture | Set | Expected | Flag line | Result | Seen |", "|---|---|---|---|---|---|---|"]
    for d in s["details"]:
        out.append(f"| {d['row']} | {d['name']} | {d['set']} | {d['expected']} | {d.get('flag_line') or '—'} | "
                   f"**{d['result']}** | {d['seen']} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m checker.score")
    ap.add_argument("key")
    ap.add_argument("out")
    ap.add_argument("--label", default="checker")
    a = ap.parse_args(argv)
    try:
        key = load_key(a.key)
    except ScoreError as e:
        print(f"Not scored: {e}")
        return 2
    text = render(score_run(key, a.out), f"{a.label} on {a.out}")
    with open(os.path.join(a.out, f"score-{a.label}.md"), "w") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
