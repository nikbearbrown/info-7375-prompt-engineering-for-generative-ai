"""The planted error: the trace says 132 (Figma, saved live listing of 2026-12-05), the claim says 99.

    python scripts/planted_error_demo.py results/planted-error-demo.txt

REPLAY, NOT A LIVE FETCH: the real agent code runs in a temporary folder, with an opener that serves the listing files saved on
2026-12-05 from disk. Every other URL (the liveness lookups) is answered 404 by this script, which is a stand-in, not a live answer.
Memory starts at version 1 (the seeded 2026-11-01 baseline). Nothing here touches the network or the real data/state.
"""
import hashlib
import io
import json
import shutil
import sys
import tempfile
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from earlybird import agent, boards as boardmod  # noqa: E402

KEY = "greenhouse:figma"
SAVED = ROOT / "data/raw/2026-12-05"
OUT = []


def say(s=""):
    OUT.append(s)
    print(s)


class Resp:
    def __init__(self, b):
        self.b = b

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def disk_opener():
    board = next(b for b in boardmod.load((ROOT / "config/boards.json").read_text(encoding="utf-8")) if b["key"] == KEY)
    table = {boardmod.url(board): (SAVED / boardmod.raw_name(board)).read_bytes()}

    def opener(req, timeout=30):
        if req.full_url in table:
            return Resp(table[req.full_url])
        raise urllib.error.HTTPError(req.full_url, 404, "stand-in 404 (this demo, not the live site)", {}, io.BytesIO(b""))
    return opener


def fresh_root():
    tmp = Path(tempfile.mkdtemp(prefix="js4-plant-"))
    for rel in ("config", "data/resume", "PLAN.md"):
        src = ROOT / rel
        (shutil.copytree if src.is_dir() else shutil.copy)(src, tmp / rel)
    (tmp / "data/state").mkdir(parents=True)
    shutil.copy(ROOT / "results/memory-v1-after-seeded.json", tmp / "data/state/memory.json")
    return tmp


def plant(summary):
    c = next(c for c in summary["claims"] if c["kind"] == "board_count" and c["board"] == KEY)
    old, c["value"] = c["value"], 99
    for t in summary["text"]:
        if t["claim"] == c["id"]:
            t["sentence"] = t["sentence"].replace(str(old), "99")
    return summary


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def show(res):
    say(f"  exit={res['exit']}  first verdict={res['first_verdict']['result']}  summary retries={res['summary_retries']}  "
        f"final verdict={res['verdict']['result']}  memory version written={res['memory_version']}")
    for d in res["first_verdict"]["discrepancies"][:4]:
        say(f"  first-verdict discrepancy: {d}")


def main(out):
    trace_count = len(json.loads((SAVED / "greenhouse_figma.json").read_bytes())["jobs"])
    say("REPLAY of saved 2026-12-05 listing files, served from disk by this script (liveness lookups: stand-in 404s). Not a live run.")
    say(f"Raw file greenhouse_figma.json holds {trace_count} postings. The plant puts 99 in the claim and in its sentence.")
    say("")
    say("Case 1: the plant is made once. Expect: FAIL, the summary is rebuilt from the trace, PASS, memory version 2.")
    r1 = fresh_root()
    res = agent.run(r1, "live", "2026-12-05", "plant-once", opener=disk_opener(), tamper=plant, only=KEY)
    show(res)
    say(f"  final summary board_count claim = {next(c['value'] for c in res['summary']['claims'] if c['kind'] == 'board_count')}")
    ok1 = res["first_verdict"]["result"] == "FAIL" and res["verdict"]["result"] == "PASS" and res["memory_version"] == 2
    say("")
    say("Case 2: the plant survives the rebuild (it is re-applied). Expect: FAIL twice, exit verify-failed, memory file unchanged.")
    r2 = fresh_root()
    before = digest(r2 / "data/state/memory.json")
    res = agent.run(r2, "live", "2026-12-05", "plant-persistent", opener=disk_opener(), tamper=plant, tamper_retry=True, only=KEY)
    show(res)
    after = digest(r2 / "data/state/memory.json")
    say(f"  memory.json sha256 prefix before={before} after={after} ({'unchanged' if before == after else 'CHANGED'})")
    ok2 = res["exit"] == "verify-failed" and before == after and res["memory_version"] is None
    say("")
    say(f"Result: case 1 {'as expected' if ok1 else 'NOT as expected'}; case 2 {'as expected' if ok2 else 'NOT as expected'}.")
    Path(out).write_text("\n".join(OUT) + "\n", encoding="utf-8")
    shutil.rmtree(r1, ignore_errors=True)
    shutil.rmtree(r2, ignore_errors=True)
    return 0 if ok1 and ok2 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
