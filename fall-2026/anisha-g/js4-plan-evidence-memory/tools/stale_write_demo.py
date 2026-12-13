"""Show the revision rule rejecting a stale write on the REAL memory file. A writer that still holds version 1 (the day-1
snapshot) tries to write after the day-2 run made version 2. Expected: StaleWrite, and seen.json unchanged (same sha256).
Usage: python3 tools/stale_write_demo.py"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, ".")
from js4.memory import Store, StaleWrite
st = Store("state/seen.json")
before = hashlib.sha256(Path("state/seen.json").read_bytes()).hexdigest()
cur = st.read()
v1 = json.loads(Path("state/versions/seen.v0001.json").read_text())
print(f"current memory: version {cur.version}, written by {cur.writer!r} at {cur.written_at}, sha256 {before[:16]}")
print(f"stale writer holds: version {v1['version']} (written by {v1['writer']!r} at {v1['written_at']}) and tries to write it back")
try:
    st.write(v1["data"], expected_version=v1["version"], writer="tools/stale_write_demo.py (stale on purpose)")
    print("WRITTEN (this would be a bug)")
except StaleWrite as e:
    print(f"REJECTED: StaleWrite: {e}")
after = hashlib.sha256(Path("state/seen.json").read_bytes()).hexdigest()
print(f"seen.json sha256 after: {after[:16]}  unchanged: {before == after}; version still {st.read().version}")
