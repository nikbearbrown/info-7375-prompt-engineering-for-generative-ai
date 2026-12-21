# How the demo video was made (2026-12-20)

**The video:** `Yadav_Shreyash_INFO7375_FinalProject_Demo.mp4`, 3 min 16 s (196.4 s), 1920x1080 at 30 fps,
SHA-256 `58e8488fb6cf04647a46ce318f492316a3137c1753b123a0e9f9ade60be9df19`. It is not in git. It is on YouTube at https://youtu.be/eCmsIbHVLKo, uploaded by Shreyash; the link is also in
[../../packet/artifact.md](../../packet/artifact.md#the-demo-recording).

**What is in it, and whose it is:**
- **The screen recording** is Shreyash's own take of the one-command demo on 2026-12-20 at 18:24 EST, firewall
  v1.2's code, with his own key presses ([../runs/2026-12-20-demo-take/](../runs/2026-12-20-demo-take/README.md)).
  It is shown in three parts, cropped and zoomed to the window that matters, never sped up and never cut
  inside a part. Captions name each key press and are timed to the run's own records.
- **The narration is Shreyash's own voice**, recorded by him in Voice Memos on 2026-12-20 from the scripts in
  [script/](script/B00.txt), which Claude Code drafted for him to change as he liked. Claude Code did not
  transcribe the recordings, so any words he changed were not checked against [FACTCHECK.md](FACTCHECK.md).
  No synthetic voice is used.
- **Four animated scenes** (title, how it works, where the agentic parts live, results and decision) were
  written by Claude Code in [scenes.py](scenes.py) with Manim Community Edition, and timed to his recordings.
- **Assembly:** Claude Code's [tools/build_footage.py](tools/build_footage.py) (crops and captions) and
  [tools/assemble.py](tools/assemble.py) (normalises his recordings, puts them on the parts, renders the scenes,
  writes [beat_sheet.json](beat_sheet.json)); then Brutalist's compiler (`./art final`, from the public
  repository `nikbearbrown/brutalist.art`, local clone at commit `6a8380a`), which the TA allowed.

**Checks:** Brutalist's text check, GATE T: PASS ([TYPECHECK.md](TYPECHECK.md)); its frame check, Gate V:
14 frames, 0 blockers, 0 majors ([QC-REPORT.md](QC-REPORT.md)). Claude Code also checked that every part
has sound and looked at 11 frames across the video.

**What the narration alignment did:** the build tries to start each sentence of the three recording parts at
its moment on screen, using the pauses in his voice. In his recordings it found no pauses that ffmpeg's
silence detector recognises, so each part's narration plays as one block from 0.3 s, and the first part's
last frame is held 4.8 s to fit it.

**Simplified in the video:** the scene on where the agentic parts live says the stop condition is "a check in code, never the model's word". The loop's exits are in code, but six of the nine done-checks look for keywords in the model's answer ([../../packet/evidence.md](../../packet/evidence.md), claim 4).

**Paths:** home paths in these copies are replaced with `<demo>`, `<venv>`, `<brutalist>` and `~`, so they
do not run as they are. The voice recordings and the MP4 are kept out of git.
