# DEMO — the recording (5 minutes or less, narrated by Varnika)

**Status: not recorded yet.** Claude Code cannot record or narrate it; the brief asks Varnika to narrate as herself.
This page is a plan: commands to run on screen, in order, and points to cover in her own words. Nothing here is a
transcript.

## Recording details (fill in after recording)

| Field | Value |
|---|---|
| Filename | `Mujumdar_Varnika_INFO7375_FinalProject_demo.mp4` (suggested) |
| Length | |
| SHA-256 | |
| Link (OneDrive, YouTube unlisted, or another host) | |
| Recorded on | |

The MP4 stays **out of GitHub** (`.gitignore` has `*.mp4`). Compute the checksum with:

```bash
shasum -a 256 Mujumdar_Varnika_INFO7375_FinalProject_demo.mp4
```

## Plan (about 4½ minutes; any screen recorder; terminal font large)

| Time | On screen (from `final-project/`) | Points to cover in your own words |
|---|---|---|
| 0:00–0:30 | `README.md`, the "agentic" table | what it is (a first filter for one fictional candidate); it never applies or sends; who built what today |
| 0:30–1:15 | commands 1 and 2 below | **the loop**: one GET per board, the budgets (`LIMITS`, line 29), the four exits; "incomplete" today because JS2 keeps one missing board on purpose; the checker recounts from the raw bodies |
| 1:15–1:45 | command 3 below | **the tools and the permission policy**: GET only, three hosts, board paths only; writes only new files in `jobs/`. This covers the loop's tools only; the gate writes its own files outside it |
| 1:45–2:30 | commands 4 and 5 below, **in your own terminal** | **the human gate**: the review sheet is what the fingerprint covers; 7 of 10 are flagged and cannot be approved. Either make your real decision on camera, or press Ctrl+C at the name prompt (Python prints a traceback; nothing is saved) and say you did not decide |
| 2:30–3:30 | command 6 below | **the controlled failure**: JS5's gate wrote a decision nobody typed; the trail audit caught it on T3 (and now T6); the final gate refused it on A1a and A1b; a SEEDED decision made through `decide` still goes through. Then the review's point: the script passed the terminal check itself, so the check is a speed bump, not a wall |
| 3:30–4:15 | `eval/RESULTS.md`, the pass-line table | the held-out set (11 items, H1 not tested, a Claude judge's labels, not yours); the one real error (DevOps Engineer, over-flagged) |
| 4:15–4:40 | `packet/10-transfer-reflection.md` | your ship / narrow / defer / stop decision and one reason, in your words |

```bash
sed -n 383,437p agent/loop.py                                          # 1  the loop
python3 check_run.py jobs/runs/2026-12-20T200432Z.json                 # 2  the independent run check
sed -n 13,20p agent/policy.py                                          # 3  the allow-list
python3 -m final.gate show 2026-12-20T200432Z | head -30               # 4  the review sheet
python3 -m final.gate decide 2026-12-20T200432Z                        # 5  the gate (your terminal only)
python3 -m final.controlled_failure | grep -E "^==|apply:|FAIL|outcome"  # 6  the controlled failure
```

**Do not show:** your real résumé, email, other tabs, or your Claude Code chat. If you decide at the gate on camera, the
decision is real and is recorded in `runs/` and the gate log.
