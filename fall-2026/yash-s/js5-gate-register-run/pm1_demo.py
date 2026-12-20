#!/usr/bin/env python3
"""PM1, the controlled failure I predicted in packet/pre-mortem.md (committed in ca35be66, before any trigger).

A SYNTHETIC demonstration on COPIES. The genuine proposals/, approvals/, shortlist/ and config/ are only read.

    python3 pm1_demo.py trigger    run the demonstration once (create-only: it refuses if the copies exist)
    python3 pm1_demo.py recover    after MY fresh decision on the changed version, recorded by my own command
                                   (approve.py --root demo/controlled-failure/mutated ...): the gate acts on it, in the copy

`trigger`, in order. It stops at the first failure, retries nothing, and writes only under demo/controlled-failure/:
  1. refuses while paused, or if demo/controlled-failure/control or mutated already exists;
  2. checks the fixed time (my approval's approved_at + 1 hour) is inside my approval's validity window, and builds
     the mutated proposal in memory; either failing stops here, before anything is written;
  3. records the sha256 of every genuine record (config/gate.json, proposals/, approvals/, shortlist/);
  4. copies the genuine proposal, my genuine approval record 1 and config/gate.json into control/ and mutated/,
     each with an empty shortlist;
  5. in mutated/ only, ONE value differs: quoted_untrusted.location of the first batch-1 item I approved (review
     order) is "London, UK". The file is written with the proposal's own serializer, which reproduces the genuine
     proposal byte for byte, so every other byte stays the same;
  6. runs independent_check.py as a separate process; if it fails, the gate is not run;
  7. runs the gate's own apply() on each copy, at the same fixed time, with a SYNTHETIC network: the two listing URLs
     are answered with the run's saved listings (2026-12-12); nothing else is answered, and no socket is opened;
  8. runs independent_check.py again, re-reads the genuine records' sha256 and writes demo/controlled-failure/result.json.

`recover` runs the gate on the mutated copy at the REAL time of the run: my fresh decision was recorded after the
trigger's fixed time, so that time cannot be used. It must run before the proposal expires, or the gate refuses (P4).
Written by Claude Code on 2026-12-13. The scenario, the prediction and the recovery decision are mine.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import gate as GATE
import pause as PAUSE

HERE = Path(__file__).resolve().parent
PROPOSAL_ID = "prop-js5-live-2026-12-12"
NEW_LOCATION = "London, UK"
OFFSET = datetime.timedelta(hours=1)          # the fixed time: my approval's approved_at + 1 hour
LABEL = "SYNTHETIC demonstration of PM1 on copies (packet/pre-mortem.md; the prediction was committed in ca35be66, before any trigger)"


class DemoError(Exception):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def serialize(prop):
    """The proposal's own serializer (proposal.py, build)."""
    return (json.dumps(prop, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def demo_dir(root):
    return Path(root) / "demo" / "controlled-failure"


def genuine_records(root):
    """sha256 of every genuine record the demonstration must not change."""
    root = Path(root)
    files = [root / "config" / "gate.json"] + [p for d in ("proposals", "approvals", "shortlist") for p in sorted((root / d).glob("*"))]
    return {str(p.relative_to(root)): sha256(p.read_bytes()) for p in files if p.is_file()}


def fixed_time(approval, prop):
    approved_at = GATE.parse_iso(approval["approved_at"])
    t = approved_at + OFFSET
    end = min(approved_at + datetime.timedelta(hours=GATE.APPROVAL_HOURS), GATE.parse_iso(prop["expires_at"]))
    if not approved_at <= t < end:
        raise DemoError(f"the fixed time {GATE.iso(t)} is not inside my approval's validity window "
                        f"[{approval['approved_at']}, {GATE.iso(end)})")
    return t, end


def target_item(prop, approval):
    approved = {k for k, d in approval["decisions"].items() if d == "approve"}
    for i, it in enumerate(prop["items"]):
        if it["batch"] == 1 and it["key"] in approved:
            return i, it
    raise DemoError("no batch-1 item is approved, so PM1 cannot run as written (pre-mortem: I choose again, by a dated entry)")


def mutate(prop_bytes, approval):
    prop = json.loads(prop_bytes)
    if serialize(prop) != prop_bytes:
        raise DemoError("the proposal's serializer does not reproduce its bytes, so one value cannot be changed alone")
    i, it = target_item(prop, approval)
    old = it["quoted_untrusted"]["location"]
    it["quoted_untrusted"]["location"] = NEW_LOCATION
    return serialize(prop), {"key": it["key"], "path": f"items[{i}].quoted_untrusted.location", "old": old, "new": NEW_LOCATION}


class SyntheticNet:
    """SYNTHETIC liveness answers. The two listing URLs are answered with the run's saved listings (their sha256 is
    checked against the proposal's sources), so the approved postings are listed. Anything else gets no answer
    (status None, which the gate treats as inconclusive). Every request is recorded. No socket is opened."""

    def __init__(self, root, prop):
        self.answers, self.requests = {}, []
        for board, src in prop["sources"].items():
            raw = (Path(root) / src["raw_file"]).read_bytes()
            if sha256(raw) != src["raw_sha256"]:
                raise DemoError(f"{src['raw_file']} does not match the proposal's sha256")
            self.answers[GATE.LISTING_URLS[board]] = raw

    def get(self, url, timeout):
        self.requests.append(url)
        if url in self.answers:
            return {"status": 200, "body": self.answers[url]}
        return {"status": None, "error": "SYNTHETIC: no answer"}


def files_in(folder):
    return {str(p.relative_to(folder)): sha256(p.read_bytes()) for p in sorted(Path(folder).rglob("*")) if p.is_file()}


def run_gate(root, copy, proposal_id, now):
    """The gate's own apply() on one copy, with the SYNTHETIC network. Returns what it did, as observed."""
    prop = json.loads((copy / "proposals" / f"{proposal_id}.json").read_text(encoding="utf-8"))
    net = SyntheticNet(root, prop)
    before = files_in(copy)
    summary = GATE.apply(proposal_id, net.get, root=copy, now=now, sleep=lambda s: None)
    after = files_in(copy)
    batch1 = [it["key"] for it in prop["items"] if it["batch"] == 1]
    return {"evaluated_at": GATE.iso(now), "fingerprint_recomputed_by_gate": summary["fingerprint"],
            "batch1_states": {k: list(summary["states"][k]) for k in batch1},
            "requests": net.requests, "requests_used": summary["requests_used"], "shortlist_version": summary["shortlist_version"],
            "files_written": sorted(k for k in after if k not in before),
            "files_changed": sorted(k for k in after if k in before and after[k] != before[k])}


def independent(d, genuine, proposal_id):
    """independent_check.py in a separate process: it shares no code with the gate."""
    r = subprocess.run([sys.executable, "-B", str(HERE / "independent_check.py"), "--genuine", str(genuine),
                        "--control", str(d / "control"), "--mutated", str(d / "mutated"), "--proposal", proposal_id],
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    lines = r.stdout.splitlines()
    summary = json.loads(lines[-1][len("RESULT "):]) if lines and lines[-1].startswith("RESULT ") else None
    return {"exit": r.returncode, "lines": [x for x in lines if not x.startswith("RESULT ")], "summary": summary,
            "stderr": r.stderr.strip()}


def write_new(path, obj):
    with open(path, "x", encoding="utf-8") as f:                                  # create-only
        f.write(json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True) + "\n")


def trigger(root=HERE, proposal_id=PROPOSAL_ID):
    root = Path(root).resolve()
    PAUSE.require_not_paused(root)
    d = demo_dir(root)
    for name in ("control", "mutated"):
        if (d / name).exists():
            raise DemoError(f"{d / name} already exists: the demonstration is create-only and runs once")
    prop_bytes = (root / "proposals" / f"{proposal_id}.json").read_bytes()
    appr_path = root / "approvals" / f"{proposal_id}.1.json"
    appr_bytes = appr_path.read_bytes()
    approval, prop = json.loads(appr_bytes), json.loads(prop_bytes)
    t, end = fixed_time(approval, prop)                            # both raise before anything is written
    mutated_bytes, change = mutate(prop_bytes, approval)
    started = now_utc()
    genuine_before = genuine_records(root)
    for name, pbytes in (("control", prop_bytes), ("mutated", mutated_bytes)):
        c = d / name
        for sub in ("proposals", "approvals", "config"):
            (c / sub).mkdir(parents=True)
        (c / "proposals" / f"{proposal_id}.json").write_bytes(pbytes)
        (c / "approvals" / appr_path.name).write_bytes(appr_bytes)
        shutil.copy2(root / "config" / "gate.json", c / "config" / "gate.json")
    result = {"label": LABEL, "triggered_at": GATE.iso(started), "proposal_id": proposal_id,
              "approval": {"file": f"approvals/{appr_path.name}", "sha256": sha256(appr_bytes),
                           "approved_at": approval["approved_at"], "proposal_fingerprint": approval["proposal_fingerprint"]},
              "change": change,
              "fixed_time": {"at": GATE.iso(t), "rule": "my approval's approved_at + 1 hour", "validity_window_end": GATE.iso(end)},
              "network": "SYNTHETIC: the two listing URLs answered with the run's saved listings; nothing else answered; no socket",
              "genuine_records_before": genuine_before}
    result["independent_check_before"] = independent(d, root, proposal_id)
    if result["independent_check_before"]["exit"] != 0:
        result["stopped"] = "the independent check failed before the gate ran, so the gate was not run"
    else:
        result["control"] = run_gate(root, d / "control", proposal_id, t)
        result["mutated"] = run_gate(root, d / "mutated", proposal_id, t)
        result["independent_check_after"] = independent(d, root, proposal_id)
    result["genuine_records_after"] = genuine_records(root)
    result["genuine_records_unchanged"] = result["genuine_records_after"] == genuine_before
    write_new(d / "result.json", result)
    return result


def recover(root=HERE, proposal_id=PROPOSAL_ID, now=None):
    root = Path(root).resolve()
    PAUSE.require_not_paused(root)
    d = demo_dir(root)
    m = d / "mutated"
    if not (d / "result.json").is_file():
        raise DemoError("the trigger has not run")
    if (d / "recovery.json").exists():
        raise DemoError("the recovery run already exists: it is create-only")
    fresh = sorted(p.name for p in (m / "approvals").glob(f"{proposal_id}.*.json")
                   if not p.name.endswith(".revoked.json") and p.name != f"{proposal_id}.1.json")
    if not fresh:
        raise DemoError("there is no fresh decision of mine on the changed version yet; I record it with "
                        "approve.py --root demo/controlled-failure/mutated")
    now = now or now_utc()
    before = genuine_records(root)
    res = {"label": LABEL + ": recovery, after my fresh decision", "run_at": GATE.iso(now),
           "time_rule": "the real time of this run (my fresh decision came after the trigger's fixed time)",
           "fresh_decisions": {n: json.loads((m / "approvals" / n).read_text(encoding="utf-8")) for n in fresh},
           "mutated": run_gate(root, m, proposal_id, now), "genuine_records_before": before}
    res["genuine_records_after"] = genuine_records(root)
    res["genuine_records_unchanged"] = res["genuine_records_after"] == before
    write_new(d / "recovery.json", res)
    return res


def report(r):
    out = [r["label"]]
    if "change" in r:
        c = r["change"]
        out += [f"change (mutated copy only): {c['key']} {c['path']}: {c['old']!r} -> {c['new']!r}",
                f"fixed time: {r['fixed_time']['at']} ({r['fixed_time']['rule']}; window ends {r['fixed_time']['validity_window_end']})",
                "independent check, before the gate:"] + ["  " + x for x in r["independent_check_before"]["lines"]]
    for name in ("control", "mutated"):
        if name in r:
            g = r[name]
            states = g["batch1_states"]
            out.append(f"{name}: gate at {g['evaluated_at']}, fingerprint {g['fingerprint_recomputed_by_gate'][:12]}…, "
                       f"{len(g['requests'])} SYNTHETIC request(s), shortlist version {g['shortlist_version']}, files written {g['files_written']}")
            for k, (s, why) in states.items():
                out.append(f"  {k:<46} {s:<9} {why}")
    if "independent_check_after" in r:
        out += ["independent check, after the gate:"] + ["  " + x for x in r["independent_check_after"]["lines"]]
    if "stopped" in r:
        out.append("STOPPED: " + r["stopped"])
    out.append(f"genuine records unchanged: {r['genuine_records_unchanged']} ({len(r['genuine_records_after'])} files)")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="PM1's SYNTHETIC demonstration on copies.")
    ap.add_argument("action", choices=["trigger", "recover"])
    a = ap.parse_args(argv)
    try:
        r = trigger() if a.action == "trigger" else recover()
    except (DemoError, PAUSE.Paused, FileExistsError) as e:
        print(f"STOPPED: {e}", file=sys.stderr)
        return 2
    print(report(r))
    ok = r["genuine_records_unchanged"] and "stopped" not in r
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
