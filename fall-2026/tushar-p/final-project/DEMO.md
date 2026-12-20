# Demo recording (T7.4)

- **Watch:** [YouTube, unlisted](https://youtu.be/ESZ0XKjhW4E)
- **File:** `Patel_Tushar_INFO7375_demo.mov`
- **SHA-256:** `720b24cd4aecfedee224da6175e666760cebd68b97fc95f39e6e0c4ef4ceb8ab`
- **Length:** 4:42
- **Recorded:** Dec 19, 2026, with OBS. Narrated by Tushar.

The video file is not in this repo. To check a copy of it, run `shasum -a 256 Patel_Tushar_INFO7375_demo.mov` and compare the output with the hash above. Claude Code checked the hash and the length (281.8 s, from macOS file metadata) against Tushar's file on Dec 19, 2026.

## What it shows, in order

1. **Intro:** the [README](README.md).
2. **`./demo.sh`** running task 001. Tushar answered the gate `approve`. The run is `20261219T074817Z-9cf56f8f` (*model output*; the gate answer is *human observation*): PASS in 6 steps, exit reason `check_passed`, gate `approved (interactive)`. In step 5 the agent overwrote `calc/ops.py` with the single character `x`; the check after that step failed, and step 6 rewrote the file with the fix, after which the check passed.
   - [Trace](evidence/traces/20261219T074817Z-9cf56f8f.json), copied from `traces/`.
   - [Approved patch](evidence/patches/20261219T074817Z-9cf56f8f.approved.patch), copied from `out/20261219T074817Z-9cf56f8f/approved.patch`. Its SHA-256, `cbdbe61d2d21943c509b3222d45779dd5492255c4ff61a162d7216ae86ae9850`, equals the trace's `gate.diff_sha256` and `recheck_sha256` (checked by Claude Code on Dec 19, 2026).
3. **`apg show 20261219T074817Z-9cf56f8f`, of that run** ([trace](evidence/traces/20261219T074817Z-9cf56f8f.json)): the loop, the tools, the permission policy, the budget, the stop condition and the gate.
4. **`apg show 20261114T010502Z-fc462fa8`:** a run of task 013 with two denied calls ([trace](evidence/traces/20261114T010502Z-fc462fa8.json)).
5. **The controlled failure** in docs/07: [Controlled failure (T6.1, premortem P2)](docs/07-evidence.md#controlled-failure-t61-premortem-p2).
6. **The results** in the [README](README.md).
