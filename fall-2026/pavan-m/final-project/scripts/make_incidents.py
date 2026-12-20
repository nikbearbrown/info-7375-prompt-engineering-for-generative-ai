#!/usr/bin/env python3
"""Create incidents by breaking the test service on purpose and capturing its real logs.

  python3 scripts/make_incidents.py dev-02          # one scenario
  python3 scripts/make_incidents.py --all           # all 12 (+5 ablated twins of the held-out ones)

Needs Docker running. Writes only under incidents/. Each held-out incident also gets an ablated twin
(abl-NN) with every cause-carrying line removed; its correct answer is insufficient_evidence."""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from scenarios import SCENARIOS, WARMUP          # noqa: E402
from incident_lib import clean, label, ablate     # noqa: E402

COMPOSE = ["docker", "compose", "-f", str(ROOT / "service" / "docker-compose.yml")]
INCIDENTS = (ROOT / "incidents").resolve()


def sh(args, env=None, check=True, quiet=True):
    e = dict(os.environ, **(env or {}))
    r = subprocess.run(args, env=e, capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"FAILED: {' '.join(args)}\n{r.stdout}\n{r.stderr}")
    if not quiet:
        print(r.stdout.strip())
    return r.stdout


def traffic(t, env):
    args = []
    for k in ("orders", "checkouts", "reports", "concurrency"):
        if k in t:
            args += [f"--{k}", str(t[k])]
    print("  ", sh(COMPOSE + ["run", "--rm", "--no-deps", "loadgen"] + args, env).strip().splitlines()[-1])


def write(path: Path, text: str):
    p = path.resolve()
    if INCIDENTS not in p.parents:
        sys.exit(f"refusing to write outside incidents/: {p}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def save(iid, lines, key, meta, raw=None):
    d = INCIDENTS / iid
    write(d / "log.txt", "\n".join(lines) + "\n")
    write(d / "answer.json", json.dumps(key, indent=2) + "\n")
    write(d / "meta.json", json.dumps(meta, indent=2) + "\n")
    if raw is not None:
        write(d / "raw_compose.log", raw)                                # untouched capture, for audit
    print(f"  wrote incidents/{iid}: {len(lines)} lines, cause={key['cause']}, kind={key['kind']}, "
          f"decisive={len(key['decisive_lines'])}, symptom={len(key['symptom_lines'])}")


def make(s):
    print(f"== {s['id']} ({s['cause']}, {s['split']})")
    env = dict(s["base"])
    sh(COMPOSE + ["down", "-v", "--remove-orphans"], env)
    sh(COMPOSE + ["up", "-d", "--build", "--wait", "db", "payments", "api", "gateway"], env)
    time.sleep(2)
    mark = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    time.sleep(1)
    traffic(dict(WARMUP, concurrency=2), env)                            # quiet, healthy traffic first
    f = s["fault"]
    if f and f["type"] == "db_lock":
        sh(COMPOSE + ["exec", "-d", "db", "psql", "-U", "postgres", "-d", "shop", "-c",
                      f"BEGIN; LOCK TABLE orders IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep({f['seconds']}); COMMIT;"], env)
        time.sleep(0.5)
    elif f and f["type"] == "redeploy":
        env.update(f["env"])
        sh(COMPOSE + ["up", "-d", "--wait", "--no-deps", f["service"]], env)
    traffic(s["traffic"], env)
    time.sleep(4)                                                        # let slow lines land
    raw = sh(COMPOSE + ["logs", "--no-color", "--timestamps", "--since", mark] + s["services"], env)
    sh(COMPOSE + ["down", "-v", "--remove-orphans"], env)
    lines = clean(raw)
    key = label(lines, s["cause"], s["rules"], s["split"])
    commit = sh(["git", "rev-parse", "--short", "HEAD"], check=False).strip()
    meta = {"scenario": s["id"], "captured_at": mark, "base_settings": s["base"], "fault": f, "traffic": s["traffic"],
            "services_captured": s["services"], "rules": s["rules"], "repo_commit": commit}
    save(s["id"], lines, key, meta, raw)
    if s["split"] == "heldout":
        kept, akey = ablate(lines, s["rules"])
        save("abl-" + s["id"].split("-")[1], kept, akey, dict(meta, ablated_from=s["id"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    ids = list(SCENARIOS) if a.all else a.ids
    if not ids:
        ap.error("give scenario ids or --all")
    for i in ids:
        make(SCENARIOS[i])
