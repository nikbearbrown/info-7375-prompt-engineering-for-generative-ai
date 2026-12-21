# Demo film — A Job-Search Agent With a Human Gate

The demo recording for Varnika M's INFO 7375 final project (`../final-project/`). It shows the system and where its loop,
tools, memory and human gate are, plus the controlled failure, the evaluation, the review and her decision, in
3 minutes 10 seconds (the brief allows 5 minutes or less).

- **Made with:** Brutalist (an external checkout of brutalist.art at `b21f625`, not copied into this repository), Manim
  0.18.1, ffmpeg 9.0.2. Every picture is drawn from code in `scenes.py`. No image or video generation is used.
- **Voice:** a computer voice, Kokoro `am_onyx` (kokoro-onnx 0.6.1, generated on this machine, $0.00). Varnika chose
  Brutalist on her TA's and classmates' advice, and chose the computer voice ("computer voice"), on 2026-12-20. The film
  says it is a computer voice at the start and at the end.
- **Script:** Claude Code drafted it from the final-project records. Varnika read it and replied "I feel its good". She
  accepted three accuracy changes ("ok") on 2026-12-20, before 17:07 Eastern. After her approval, Claude Code made two
  more changes, listed below. Both need her OK.
- **Real output only:** every terminal card shows text from `evidence/`. These are real outputs, captured on 2026-12-20
  at 16:57 and 17:07 Eastern from final-project at commit `f65a66f9`, plus the 15:15 refusal record. A line cut short ends
  in "…"; a card that re-wraps a line says "wrapped". Drawings are labelled "drawing". The controlled failure is
  labelled SEEDED. No Claude reply is shown. Every claim is checked in `FACTCHECK.md`.

## Changes after Varnika's approval (need her OK)

| Beat | Approved wording | Now | Why |
|---|---|---|---|
| B01 | "INFO 7375" | voiced as "INFO seventy-three seventy-five" (the screen still shows 7375) | The voice read "seven thousand three hundred seventy-five" |
| B04 | "It can only write new files in the jobs folder." | "It can only write inside the jobs folder." | `agent/policy.py` also lets the loop update `jobs/state/` (keeping every seen id) and append to files the same run created; every write stays inside `jobs/` |

## Status

| Step | State |
|---|---|
| Script approved by Varnika | yes, 2026-12-20 (two later changes above need her OK) |
| Brutalist gates and master | all gates passed on the last run (`gate-reports/`); master built 18:00, 189.8 s, SHA-256 `9e7f21bb…6436` (`BUILD.md`) |
| Varnika watched the cut | yes: at 17:56 she asked that "drawing" appear with the picture (done at 18:00); after the rebuilt cut she wrote "looks good" (18:06) |
| Uploaded, link in `../final-project/DEMO.md` | yes, by Varnika, about 18:15: <https://youtu.be/K_7tksBwnZk> |

The MP4 is not in git (`.gitignore`). Its filename, length and SHA-256 are in `../final-project/DEMO.md`.

## Files

| File | What |
|---|---|
| `make_sheet.py` → `beat_sheet.json` | narration per beat, with the measured audio lengths |
| `scenes.py` | the drawings; its kit is copied unchanged from `../final-project-film/four-part-film/scenes.py` |
| `evidence/` | the real outputs on screen, with capture times |
| `FACTCHECK.md`, `SHOTLIST.md`, `PROMPTS.md` | Brutalist's paperwork set (Gate F) |
| `BUILD.md` | the commands that rebuild the film, and what each gate said |
| `gate-reports/` | each gate's result, the three failed runs and their fixes |
| `SOURCES.md` | who did what |
