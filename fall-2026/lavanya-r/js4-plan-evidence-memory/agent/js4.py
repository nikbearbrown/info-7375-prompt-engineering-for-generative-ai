"""JS4 run driver: PLAN.md steps S0-S3 (gate, fetch or replay, parse and
recount, memory write).

    python3 -B -m agent.js4 day --replay runs/2026-11-24T220432Z-live --seeded
    python3 -B -m agent.js4 day --live

Writes go through agent/policy.py (runs/, memory/, out/ only).
"""

import argparse
import datetime
import gzip
import hashlib
import json
import pathlib
import re
import subprocess
import sys

from agent import claude_call, corpus, loop, memory, net, providers
from agent.policy import Policy, no_approval

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEM = ROOT / "memory"


def mem_store():
    return memory.Store(MEM / "seen.json", MEM / "versions")


def notes_store():
    return memory.Store(MEM / "notes.json", MEM / "notes-versions",
                        empty=memory.empty_notes)


class GateRefused(Exception):
    pass


# ---------------- S0: the gate ----------------

PLAN_ROWS = [("liveness_gets", r"Per-posting liveness GETs"),
             ("claude_calls", r"Claude calls \(S5 \+ S6 together\)")]


def js4_budget_mismatches(plan_text, limits):
    bad = []
    for key, label in PLAN_ROWS:
        m = re.search(rf"^\| {label}[^|]*\| \*\*(\d+)\*\*", plan_text, re.M)
        if not m:
            bad.append(f"PLAN.md §8 has no '{key}' row")
        elif limits.get(key) != int(m.group(1)):
            bad.append(f"{key}: config {limits.get(key)} != PLAN.md "
                       f"{m.group(1)}")
    return bad


CLEAN_PATHS = ["PLAN.md", "FILTER.md", "agent/", "config/", "score/prompts/"]


def gate(policy, *, live, need_claude=False, git=subprocess.run,
         probe=claude_call.probe):
    """S0 (PLAN v1 §4). Returns (board_limits, js4_limits, info) or raises
    GateRefused. info has git HEAD and the probe's raw reply."""
    problems = []
    limits = {k: v for k, v in json.loads(
        policy.read_bytes("config/budgets.json")).items()
        if not k.startswith("_")}
    problems += loop.budget_mismatches(
        policy.read_bytes("GATE.md").decode(), limits)
    js4 = {k: v for k, v in json.loads(
        policy.read_bytes("config/budgets-js4.json")).items()
        if not k.startswith("_")}
    problems += js4_budget_mismatches(
        policy.read_bytes("PLAN.md").decode(), js4)
    r = git(["git", "status", "--porcelain", "--"] + CLEAN_PATHS, cwd=ROOT,
            capture_output=True, text=True)
    if r.returncode != 0 or r.stdout.strip():
        problems.append("uncommitted changes in " + " ".join(CLEAN_PATHS) +
                        " (or git failed): the plan and code must be "
                        "committed before a run")
    head = git(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
               text=True).stdout.strip()
    has_memory = (MEM / "seen.json").exists()
    if live and not has_memory:
        problems.append("live run with no memory/seen.json: run day 1 "
                        "(the replay) first, or nothing can be new or gone")
    if live is False and has_memory:
        problems.append("replay refused: memory already exists, and a "
                        "replay of older data would be a stale write")
    info = {"git_head": head, "probe": None}
    if need_claude and not problems:
        ok, raw = probe()
        info["probe"] = raw
        if not ok:
            problems.append("Claude probe call did not return PROBE-OK "
                            "(claude --version is not evidence of a login)")
    if problems:
        raise GateRefused("; ".join(problems))
    return limits, js4, info


# ---------------- S1 -> S2 edge, S2 -> S3 edge ----------------

def stamp_to_iso(stamp):
    """'2026-11-24T220432Z' -> '2026-11-24T22:04:32Z'"""
    d = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H%M%SZ")
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def raw_job_ids(ats, body):
    """The third, minimal count (PLAN v1 §4 S2->S3): ids straight from the
    raw JSON, without providers.parse or corpus.load."""
    data = json.loads(body)
    jobs = data if ats == "lever" else data["jobs"]
    return [str(j["id"]) for j in jobs]


def corpus_sha_problems(run_dir, sha_file="CORPUS.sha256"):
    """Seeded day: every replayed raw file must equal the committed hash of
    the original live run's file (review W4)."""
    want = {}
    for line in (ROOT / sha_file).read_text().splitlines():
        h, name = line.split(None, 1)
        want[pathlib.Path(name).name] = h
    bad = []
    for f in sorted((ROOT / run_dir / "raw").glob("*.body.gz")):
        got = hashlib.sha256(f.read_bytes()).hexdigest()
        if want.get(f.name) != got:
            bad.append(f"{f.name}: sha256 {got[:12]} != {sha_file} "
                       f"{(want.get(f.name) or 'missing')[:12]}")
    return bad


def edge_checks(run_dir, report, trace, postings):
    """PLAN §4, S1->S2 and S2->S3. Returns a list of failures (empty = ok)
    and the per-board status/sha used for memory."""
    bad, boards = [], {}
    req = {}
    for e in trace:
        if e.get("event") == "request":
            req[(e["ats"], e["board"])] = e     # last attempt wins
    for b in report["boards"]:
        bkey = f"{b['ats']}/{b['board']}"
        e = req.get((b["ats"], b["board"]))
        boards[bkey] = {"status": b["status"], "raw_sha256": None,
                        "postings": []}
        if b["status"] != "ok":
            continue
        if not e or not e.get("raw"):
            bad.append(f"{bkey}: ok but no request event with a raw file")
            continue
        body = gzip.decompress((ROOT / e["raw"]).read_bytes())
        sha = hashlib.sha256(body).hexdigest()
        if sha != e["sha256"]:
            bad.append(f"{bkey}: raw sha256 {sha[:12]} != trace "
                       f"{e['sha256'][:12]}")
        boards[bkey]["raw_sha256"] = sha
        mine = [p for p in postings if f"{p['ats']}/{p['board']}" == bkey]
        if len(mine) != e.get("jobs"):
            bad.append(f"{bkey}: parsed {len(mine)} postings, trace says "
                       f"{e.get('jobs')}")
        try:
            ids = raw_job_ids(b["ats"], body)
        except (ValueError, KeyError, TypeError) as err:
            bad.append(f"{bkey}: raw JSON count failed: {err}")
            ids = None
        if ids is not None and len(ids) != len(mine):
            bad.append(f"{bkey}: raw JSON has {len(ids)} jobs, parsed "
                       f"{len(mine)}")
        boards[bkey]["raw_ids"] = ids
        boards[bkey]["postings"] = [{"key": p["key"], "title": p["title"]}
                                    for p in mine]
    ok_boards = [f"{b['ats']}/{b['board']}" for b in report["boards"]
                 if b["status"] == "ok"]
    if sorted(ok_boards) != sorted(report["boards_counted"]):
        bad.append("ok boards differ from report boards_counted")
    return bad, boards


def lookup_problems(diff, raw_ids, bstat):
    """PLAN v1 §4 S3 edge: every new id is in today's raw job list; every
    gone id is absent from it and its board is ok today."""
    bad = []
    for bkey, d in diff["boards"].items():
        ids = raw_ids.get(bkey, set())
        for k in d["new"]:
            if k.rsplit("/", 1)[1] not in ids:
                bad.append(f"new {k} not in today's raw list")
        for k in d["gone"]:
            if bstat[bkey]["status"] != "ok":
                bad.append(f"gone {k} but board {bkey} not ok")
            elif k.rsplit("/", 1)[1] in ids:
                bad.append(f"gone {k} but present in today's raw list")
    return bad


# ---------------- S1 replay manifest ----------------

def replay_manifest(policy, src_run, boards):
    """A fixture manifest that answers each board's URL with the saved raw
    response of an earlier live run."""
    raw = pathlib.Path(src_run) / "raw"
    resp = {}
    for b in boards:
        f = raw / f"{b['ats']}-{b['board']}-attempt1-http200.body.gz"
        if (ROOT / f).exists():
            resp[providers.url_for(b["ats"], b["board"])] = {
                "file": str(f), "status": 200}
    path = f"runs/replay-manifest-{pathlib.Path(src_run).name}.json"
    policy.write_bytes(path, (json.dumps({"_comment": f"SEEDED: saved "
                       f"responses of the live run {src_run}",
                       "responses": resp}, indent=1) + "\n").encode())
    return path


# ---------------- a day ----------------

def day(*, live, replay=None, policy=None, get=None, stamp=None,
        store=None, out=print):
    policy = policy or Policy(ROOT)
    store = store or mem_store()
    limits, _, info = gate(policy, live=live)
    boards = json.loads(policy.read_bytes("config/boards.json"))["boards"]
    if live:
        get, kind, source = get or net.make_get(policy), "live", None
    else:
        man = replay_manifest(policy, replay, boards)
        get = get or loop.fixture_get(policy, man)
        kind = "seeded"
        source = f"replay of saved responses from {replay}"
    report, trace = loop.run(boards, policy=policy, get=get, limits=limits,
                             kind=kind, approver=no_approval, source=source,
                             stamp=stamp, update_state=False)
    run_dir = report["run_dir"]
    postings = corpus.load(ROOT / run_dir)
    bad, bstat = edge_checks(run_dir, report, trace, postings)
    if bad:
        out("STOP before memory (PLAN §5): edge check failed:\n  " +
            "\n  ".join(bad))
        return 1, report, None
    # When was the board observed? Live: now (this run's stamp). Replay:
    # when the saved response was captured, not when it was replayed.
    observed = stamp_to_iso(report["stamp"] if live
                            else pathlib.Path(replay).name.split("-live")[0])
    obs = {"run": run_dir, "kind": kind, "observed_at": observed,
           "boards": bstat}
    policy.write_bytes(f"{run_dir}/gate.json", (json.dumps(
        {"git_head": info["git_head"], "kind": kind, "observed_at": observed,
         "source": source}, indent=1) + "\n").encode())
    if not live:
        bad = corpus_sha_problems(run_dir)
        if bad:
            out("STOP before memory (PLAN §4 S1->S2, seeded): " +
                "; ".join(bad))
            return 1, report, None
    raw_ids = {b: set(v.pop("raw_ids") or []) for b, v in bstat.items()
               if "raw_ids" in v}
    cur = store.read()
    new_state, diff = memory.apply_observation(cur, obs)
    bad = memory.equation_problems(diff) + lookup_problems(diff, raw_ids,
                                                           bstat)
    if bad:
        out("STOP: memory edge check failed, nothing written (PLAN §4 "
            "S3): " + "; ".join(bad))
        return 1, report, None
    v = store.write(new_state, base_version=cur["version"])
    diff["new_version"] = v
    dpath = f"memory/diffs/v{cur['version']}-to-v{v}.json"
    policy.write_bytes(dpath, (json.dumps(diff, indent=1) + "\n").encode())
    out(f"{kind.upper()} day: run {run_dir}, exit {report['exit']}; "
        f"memory v{cur['version']} -> v{v}; diff {dpath}")
    for b, d in diff["boards"].items():
        out(f"  {b:24} {d['status']:8} live {d['live_before']:4} -> "
            f"{d['live_after']:4}  new {len(d['new']):3}  gone "
            f"{len(d['gone']):3}  unknown {len(d['unknown']):3}")
    return 0, report, diff


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("day")
    d.add_argument("--live", action="store_true")
    d.add_argument("--replay", help="an earlier live run folder to replay")
    d.add_argument("--seeded", action="store_true",
                   help="required with --replay: labels the day seeded")
    a = ap.parse_args(argv)
    if a.cmd == "day":
        if bool(a.live) == bool(a.replay):
            ap.error("give exactly one of --live or --replay")
        if a.replay and not a.seeded:
            ap.error("--replay needs --seeded: a replayed day is labeled "
                     "seeded")
        try:
            code, _, _ = day(live=a.live, replay=a.replay)
        except GateRefused as e:
            print(f"REFUSING TO RUN (S0 gate): {e}")
            return 1
        except memory.StaleWrite as e:
            print(f"REJECTED (stale write, PLAN §5): {e}")
            return 1
        return code


if __name__ == "__main__":
    sys.exit(main())
