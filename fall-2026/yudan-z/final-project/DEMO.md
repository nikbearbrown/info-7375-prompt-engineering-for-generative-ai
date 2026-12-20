# Demo recording

- **File:** `Zhou_Yudan_INFO7375_FinalProject_demo.mp4` (kept out of GitHub; 110,036,691 bytes, 1 min 22 s)
- **SHA-256:** `80e3054cf0e6ae789b0eac4d4eff52a8c4a94e3a862f67ab1b112c5bbd503b40`
- **Link:** https://drive.google.com/file/d/1NDIoNtvbPyuIP9FvjZO2jN5o_ghV3Es1/view?usp=sharing (Google Drive, anyone with the link)
- **Recorded:** 2026-12-20, about 02:25 UTC, by me on my machine, with the Windows Snipping Tool.

## How it was made

- **Narrated in text, not by voice.** I chose captions instead of speaking. They are printed by `demo_walkthrough.py`, which Claude wrote. It runs only commands that are also in the README.
- I pressed Enter between steps and typed my passphrase at step 6. Claude never saw it.
- What it shows: the loop on synthetic boards, with the `smtp` board refused; the step log; the real run's output; my live decision record; my passphrase decision on the demo; the gate's check (REFUSED); and the controlled failure.

## Takes (all three left their records; none are hidden)

| Run | Record in `runs/approvals/` | What went wrong | Change |
|---|---|---|---|
| a trial run before recording (02:09 UTC) | `demo-video-d853a6223617-…T020922Z.json` | — (not recorded on video) | — |
| take 1 (02:13) | `demo-video-3c09a429997c-…T021303Z.json` | the screen showed my Windows user name in the Python path | the helper prints `python` |
| take 2 (02:19) | none | the gate refused `--reject-items 8`: memory had already skipped that posting, so the sheet had only 7 items, and no passphrase was asked | the helper clears the **synthetic** memory first and looks up the item's number |
| take 3, submitted (02:26) | `demo-video-754712266e60-2026-12-20T022602Z.json` | — | — |

Take 2's refusal is itself the gate working: it would not accept an item number that was not on the sheet I saw.
