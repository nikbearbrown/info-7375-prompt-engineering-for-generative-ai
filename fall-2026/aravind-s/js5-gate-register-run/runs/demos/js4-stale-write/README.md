# Staged: a stale write of a board's memory, refused

Made by `python3 tools/js4_demos.py stale-write` on 2026-11-25T10:49:16Z, in this folder only: `state/` started as byte-for-byte copies of the live memory, and `runs/` holds the saved run `2026-11-20T114036Z` and the runs below. The live `state/` was not read for writing and is unchanged.

Two real processes of watcher W2 replay the same saved answers against the same copied memory (version 0 of each board). Run A builds Verkada's version 1 and waits 30 seconds before creating it. As soon as A's version is built, run B starts, runs to the end and creates version 1 of both boards. Then A resumes.

| Run | Folder | Exit | Memory written |
|---|---|---|---|
| A (paused) | `runs/demos/js4-stale-write/runs/2026-11-25T104844.526954Z-W2` | refused-stale (code 6) | none |
| B | `runs/demos/js4-stale-write/runs/2026-11-25T104846.367297Z-W2` | incomplete (code 1) | {'greenhouse-verkada': 1, 'lever-palantir': 1} |

Run A's reasons: greenhouse-verkada: greenhouse-verkada.v1.json already exists: another run created version 1 after this run read version 0; greenhouse-no-such-board-js2-test unverified: the board answered HTTP 404, not 200

Memory versions in this sandbox afterwards: greenhouse-verkada.v1.json, lever-palantir.v1.json, notes.v0.json

Version 1 of each board is run B's: run A's version was built from version 0 too, and creating it failed because B had created version 1 first. A wrote nothing, and no temporary file was left.
