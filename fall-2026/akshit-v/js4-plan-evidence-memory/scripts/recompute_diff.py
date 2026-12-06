"""Second method for S2: recompute the four sets from the raw board file and the memory file.

Imports nothing from agent4. Parses ids straight from the raw JSON, reads the given memory version,
and prints {"new", "still_listed", "reappeared", "disappeared"} as JSON.

    python -I -B scripts/recompute_diff.py <board key> <raw board file> <state.json or state.vN.json>
"""
import json
import sys


def ids(board_key: str, raw: bytes) -> set:
    ats = board_key.split(":")[0]
    data = json.loads(raw)
    if ats == "greenhouse":
        return {f"{board_key}:{j['id']}" for j in data["jobs"]}
    if ats == "lever":
        return {f"{board_key}:{j['id']}" for j in data}
    if ats == "ashby":
        return {f"{board_key}:{j['id']}" for j in data["jobs"] if j.get("isListed", True)}
    raise SystemExit(f"unknown system {ats}")


def main() -> int:
    board_key, raw_path, state_path = sys.argv[1:4]
    today = ids(board_key, open(raw_path, "rb").read())
    state = json.load(open(state_path, encoding="utf-8"))
    remembered = {pid: e for pid, e in state["data"]["entries"].items() if pid.startswith(board_key + ":")}
    live = {pid for pid, e in remembered.items() if e["status"] == "live"}
    out = {"memory_version": state["version"],
           "new": sorted(today - set(remembered)), "still_listed": sorted(today & live),
           "reappeared": sorted(today & (set(remembered) - live)), "disappeared": sorted(live - today)}
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
