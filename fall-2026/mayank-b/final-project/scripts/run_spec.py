"""Run every command in frictional-run.json in order and print each exit code. Used inside an offline container
(docker run --network none) when Frictional's own runner cannot confirm the network is off on Docker Desktop."""
import json
import subprocess

spec = json.load(open("frictional-run.json"))
bad = 0
for phase in ("setup", "run", "test"):
    for c in spec[phase]:
        r = subprocess.run(c["cmd"], shell=True, capture_output=True, text=True)
        bad += r.returncode != 0
        print(f"\n## [{phase}] {c['cmd']}   ({c['source']})  exit {r.returncode}")
        print("\n".join((r.stdout + r.stderr).strip().splitlines()[-14:]))
print("\nALL COMMANDS EXIT 0" if not bad else f"\n{bad} COMMAND(S) FAILED")
raise SystemExit(1 if bad else 0)
