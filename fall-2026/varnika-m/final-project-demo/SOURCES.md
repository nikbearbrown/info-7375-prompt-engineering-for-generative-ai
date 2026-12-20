# Sources and who did what — demo film

| When (2026-12-20, Eastern) | Who | What |
|---|---|---|
| afternoon | Varnika | Asked her TA and classmates. They advised Brutalist, so she chose Brutalist for the demo |
| afternoon | Varnika | Chose the computer voice ("computer voice") |
| before 17:07 | Claude Code | Drafted the script from `../final-project/` (README, packet, eval, review, claims) |
| 16:57 | Claude Code | Captured the real outputs in `evidence/` (final-project at `f65a66f9`; its git status stayed clean) |
| before 17:07 | Varnika | Read the script: "I feel its good". Accepted three accuracy changes Claude Code proposed: "ok" |
| 17:00–17:40 | Claude Code | Wrote `make_sheet.py` and `scenes.py`, made the Kokoro audio, and checked pronunciation with faster-whisper 1.2.1 (`base.en`). Respelled the course number for the voice and narrowed one B04 sentence (see `README.md`). Re-ran the 166 tests on both Pythons (`evidence/08b`, 17:07). Wrote `FACTCHECK.md`, `SHOTLIST.md`, `PROMPTS.md` |
| after 17:40 | Claude Code | Ran Brutalist's gates and built the master (`BUILD.md`) |
| 17:56 | Varnika | Opened the cut, asked what "drawing" means, then asked, in her words: *Make "drawing" appear at the same moment as the picture, not before it.* |
| 17:57–18:00 | Claude Code | Changed B01 (and B08, B09, where the label also came 0.3 s early) so the label fades in with the picture; re-rendered those three scenes; all gates passed; new master and SHA-256 |
| 18:06 | Varnika | Watched the rebuilt cut: "looks good" |
| about 18:15 | Varnika | Uploaded the film to YouTube herself, with a description that discloses the computer voice: https://youtu.be/K_7tksBwnZk |
| not yet | Varnika | OK or refuse the two later changes |

**Tools:** brutalist.art at `b21f625` (external checkout, its own `.venv`: Python 3.12.14, Manim 0.18.1, kokoro-onnx
0.6.1, faster-whisper 1.2.1), ffmpeg 9.0.2, fonts EB Garamond and Menlo. Cost: $0.00. No API keys, paid services or uploads.

**The drawing kit** in `scenes.py` (everything above "this demo") is copied from Varnika's four-part film of 2026-11-23
(`../final-project-film/four-part-film/scenes.py`), which trimmed the brutalist.art show-tell kit.
