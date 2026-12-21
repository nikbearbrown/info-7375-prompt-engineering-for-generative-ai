# DEMO: the recording

**File:** `OPT_Countdown_Demo.mp4` · **length:** 4:31.37 (≤ 5:00) · **size:** 47 MB (48,870,683 bytes) ·
**SHA-256:** `dc0ff01359129404f3786a3f1eeecbac2a11f69e5855adccf65f8e0d4933cc77` · **link:** [Google Drive](https://drive.google.com/file/d/1b5u8fjXbz6qyzgZB1doVi0wjVA0XU4ph/view?usp=sharing) ·
**recorded:** 2026-12-20 (file last modified 20:20 EST). The MP4 is not in GitHub (`*.mp4` is in `.gitignore`).

Check a copy against this record:

```bash
shasum -a 256 OPT_Countdown_Demo.mp4
```

The SHA-256 and byte size were re-computed from the file by Claude on 2026-12-20 and match the values I gave.
The length, 4:31.37, was read by Claude from the duration in the MP4's own header (`mvhd`) and matches the 4:31 I gave.

## Shot list (what the recording shows, ≤ 5 minutes, narrated by me)

| time | show on screen | say (in your own words) |
|---|---|---|
| 0:00–0:30 | README top | what it is, who it is for, that the persona is fictional, and that it never applies |
| 0:30–1:15 | `python3 -m optc.loop --snapshot … --set dev` then `out/runs/<id>/trace.jsonl` | **the loop**: observe → decide → act → record; the stop reason; the budget in `config/budgets.json` |
| 1:15–1:45 | `config/policy.json`, then `python3 -m optc.evaluate --set failures` (F10–F12 refused) | **the tools and the permission policy**, enforced in code |
| 1:45–2:45 | `python3 -m optc.gate show …`, then `decide` with a wrong/old fingerprint (A2 refused), then the real decision | **the human gate**, bound to what I saw |
| 2:45–3:45 | `python3 scripts/controlled_failure.py trigger` → gate approve refused A5 → `recover` | **the controlled failure**: predicted, triggered, caught, recovered |
| 3:45–4:30 | held-out result in `packet/evidence.md` §4, and F13/F14 | the evaluation can say no, and what it cannot show |
| 4:30–5:00 | `packet/transfer-reflection.md` | my ship / narrow / defer / stop decision |

The recording shows real runs from 2026-12-20. Nothing in it is a mock-up, except the synthetic
failure cases, which I say are synthetic on screen.
