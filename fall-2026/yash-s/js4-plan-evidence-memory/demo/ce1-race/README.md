# CE1 race: the premortem's deliberate failure (evidence)

**Label: TEST.** Every memory file here is **constructed** by `tests/test_ce1_race.py` in a temporary folder and copied here when the test ends. Nothing here came from a job board. Nothing touched `memory/` or `runs/`, and nothing used the network.

**When:** 2026-12-05, 22:25–22:29 ET (2026-12-06, 03:25–03:29 UTC). HEAD was `eac5d175`, the PREMORTEM.md commit. The race test was committed in `6051f268`, the commit before it.

**Who ran it:** Claude Code, at Yash's request, after he committed PREMORTEM.md.

| File | What it shows | Command (run from the JS4 folder) |
|---|---|---|
| `run-header.txt` | HEAD and start time | — |
| `full-suite-contention-py3.9.txt`, `-py3.13.txt` | All 44 tests, including the 2 race tests: **OK, 0 skipped**, on both Pythons | `JS4_CONTENTION=1 PYTHONDONTWRITEBYTECODE=1 <python> -m unittest discover -s tests -v` |
| `capture-py3.9.txt`, `-py3.13.txt` and the folders `py3.9/`, `py3.13/` | The two race tests, run unchanged, with each test's memory folder kept: `postings.json`, snapshots, `postings.lock` and `write-log.jsonl`. `evidence.json` is recomputed from those copied files | `JS4_CONTENTION=1 PYTHONDONTWRITEBYTECODE=1 <python> ce1_evidence.py --out demo/ce1-race/py<version>` |
| `repeat-20-py3.9.txt`, `-py3.13.txt` | Both race tests, 20 runs on each Python: **20 of 20** passed | `JS4_CONTENTION=1 PYTHONDONTWRITEBYTECODE=1 <python> -m unittest discover -s tests -p test_ce1_race.py` (×20) |
| `wrong-versions-as-committed.txt` | `wrong_versions.py` as committed: 6 of 6 caught, but **the race tests were skipped in every copy** (the flag was not passed on) | `JS4_CONTENTION=1 PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 wrong_versions.py` |
| `wrong-versions-contention-py3.9.txt`, `-py3.13.txt` | After the fix (IMPLEMENTATION-NOTES, note 10): **8 of 8 caught, 0 skipped**, including WV7 and WV8, v1.0's lock design planted into `shared_memory.py` | `JS4_CONTENTION=1 PYTHONDONTWRITEBYTECODE=1 <python> wrong_versions.py` |
| `wrong-versions-default-py3.13.txt` | Without the flag: 6 of 6 caught, 2 skipped, WV7 and WV8 reported as held | `PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 wrong_versions.py` |
| `wv7-detail.txt` | WV7 alone, with its traceback. B's stale write passes the version check, then fails to create `postings.v2.json`, which A had already created (`FileExistsError`) | see the file's first lines |

`<python>` is `/usr/bin/python3` (3.9.6) or `/opt/anaconda3/bin/python3` (3.13.5).

**Scenario A, `scenario-A-v1.0-lock/`:** v1.0's design. The lock is on `postings.json` itself, the version is read through that handle, and there are no snapshots. Both writes are accepted as "version 2". The final `postings.json` holds only B's fact, and A's accepted write has no copy left on disk. Only its sha256 remains, in the write log.

**Scenario B, `scenario-B-v1.1-stable-lock/`:** v1.1's design. B's write is rejected as stale (expected 1, found 2). Its rebuild is accepted as version 3, with both facts. Snapshots v1, v2 and v3 all match the log's sha256s.
