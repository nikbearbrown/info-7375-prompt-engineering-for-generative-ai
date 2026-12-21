# The demo recording

`Produtoor_Suketh_INFO7375_FinalProject_demo.mp4`: 3 minutes 55 seconds (235.06 s), 1920 by 1080 pixels, 30 frames a second, H.264 video with AAC audio, 9,793,365 bytes. The narration is the student's own voice.

- **SHA-256:** `f093b66763ca5e1106a00ad525a2403f698f94d5502b6e5b9800887c7f5a2e90`
- **Link:** <https://drive.google.com/file/d/1JZnR2UCkAk586rGrcJQvDcxWym0T0ue4/view?usp=sharing>. On 2026-12-18 at 15:14 EST, Claude Code downloaded the file from this link: it is identical, byte for byte, to the approved file.
- **Where the file is.** In the Canvas submission zip. It is not in GitHub, as the course asks: the course repository's own `.gitignore`, at its root, keeps `.mp3` and `.mp4` files out of git. The student's recording and the narration's audio files are not here either.
- **Approved.** The student answered "Approve this cut" on 2026-12-18, by 15:10 EST, for the file with this SHA-256.
- **It replaces a first cut.** That morning a first cut, with the same picture and a synthesized voice reading the same text, was approved by 10:38 EST and recorded in commit `cdc24285`. The student then narrated the demo themselves ("The narration", below) and removed the first cut from Google Drive. It is not submitted.

## What it shows

| Beat | Starts | Length | On screen |
|---|---|---|---|
| B0 | 0:00 | 5.0 s | The title card |
| B1 | 0:05 | 25.5 s | A fresh clone from GitHub, made with the clone commands in [README.md](../../README.md); `git log -1` (`5712b86`); the 454 tests, which pass |
| B2 | 0:30 | 34.1 s | The loop in `fineprint/loop.py`: the budget and the six exits, the top of the loop, and the checks that stop it |
| B3 | 1:05 | 23.6 s | The tools and their policy: the five actions in `fineprint/tools.py`, the lines that make an unknown key malformed, and each refusal rule in `fineprint/policy.py` |
| B4 | 1:28 | 28.5 s | A replay of the simulated example from files in the repository, and posting S1's trace: refused at turn 1 ("quote not found"), accepted at turn 2 |
| B5 | 1:57 | 41.0 s | The held-out result, with the evidence bundle extracted: the bundle check (141 of 141), the replay, `score` (FAIL, 17 of 19 agree, 18 needed) and `deliberate` (6 of 6 planted faults caught) |
| B6 | 2:38 | 21.9 s | The controlled failure (PLANTED): a run made for the recording (worth a look, flagged "preferred wording recorded as a requirement"), then the recorded cf-1 (ruled out: a miss and a false exclusion) |
| B7 | 3:00 | 38.6 s | The human gate: the limits in `fineprint/gate.py`, `review`'s SHA-256 for p1, the student's four acceptances in their console log, the decision log, and three of the 19 gate tests |
| B8 | 3:38 | 16.7 s | The end card |

The table rounds each start to the second. [assembly.json](assembly.json) gives each beat's planned start and length, and the finished file's measured length.

## How it was made

- **The commands.** On 2026-12-18, from 10:19:31 to 10:19:41 EST, Claude Code ran the 27 commands in [commands.json](commands.json).
  - The first ones clone the repository from GitHub with the clone commands in README.md; `git log -1` then shows `5712b86`. The evidence bundle was extracted into the clone for beat B5, and the clone was deleted after the recording.
  - Each command ran with bash in a pseudo-terminal of 118 by 29 characters, and every one exited 0 ([record.json](record.json)).
  - The recorder typed each command into the recording at a fixed rate, so the typing is a script's, not a person's. The output is each command's own, with the times it arrived. Every frame's top bar says so: "real output at recorded speed · commands typed by a script · 2026-12-18".
  - There is one recording per beat, in asciicast v2 format: [B1.cast](B1.cast), [B2.cast](B2.cast), [B3.cast](B3.cast), [B4.cast](B4.cast), [B5.cast](B5.cast), [B6.cast](B6.cast) and [B7.cast](B7.cast). A scan of this folder for the home folder's path, the computer's user name, the email address and the organisation of the Claude account found none.
- **The picture.** A renderer drew each recording at 1920 by 1080 in PT Mono, with the output appearing at its recorded times. Where a beat's narration runs longer than its output, the last frame holds. The picture was not sped up or cut. The title and end cards are drawn from [cards.json](cards.json).
- **The gate.** Beat B7 runs `review`, which only prints a proposal's page and its SHA-256 (`_review` in [fineprint/__main__.py](../../fineprint/__main__.py)). `gate-decide` was not run. The acceptances on screen are the student's own, from their console log of 2026-12-17, [evidence/live/2026-12-17-open-2-gate-console.txt](../live/2026-12-17-open-2-gate-console.txt).
- **The narration.** The student's own voice, reading the text they sent on 2026-12-18 ([NARRATION.md](NARRATION.md)).
  - For the first cut, the student asked for the voice of their Final Project Film and chose "Kokoro am_eric", after Claude Code pointed out that the brief says "Narrate as yourself".
  - By 13:57 EST the student reported course staff's reply: "The TA said the professor will evaluate Fine Print and asked me to follow the Canvas instructions and rubric in full, use the Frictional tool, and submit every required file through Canvas." Claude Code raised "Narrate as yourself" again, and the student chose "Yes, re-voice it".
  - The student recorded the whole narration in one recording, 5 minutes 28 seconds long, and sent it by 14:28 EST: an MP3 at 64 kbit/s, 48 kHz, mono, SHA-256 `be7a3cbae598d0f96f26632d1ddce957328eb7511c010797eff7625702f437ac`. It stays with the student's files, outside this folder. They asked Claude Code to "fit it under 4 minutes, no errors, no mistakes".
- **The edit.** Claude Code made it with `transcribe.py` and `edit_voice.py` (below). [voice.json](voice.json), which `edit_voice.py` wrote, gives each beat's kept stretches of the recording, in seconds, its cuts, the pauses shortened, the level and the speed.
  - **Finding the slips.** Claude Code transcribed the recording on this computer with two speech models that were already there, faster-whisper `small.en` and `base`: nothing was downloaded, and no audio left the computer. It compared both transcripts with the text, word by word. Where they differ from it, it scored the text's wording against the alternatives with both models.
  - **Cuts.** Five slips were cut: two false starts, two words that differ from the text, and a slip with its correction. Where the recording still differs from the text, a cut would have broken the sentence. [NARRATION.md](NARRATION.md) lists both, with their times.
  - **Pauses.** Every pause longer than 0.40 s was shortened to 0.40 s by taking out its middle, so no word was clipped: 76 pauses, 23.7 s in all. Each join has a 10 ms crossfade.
  - **Speed.** After the cuts and pauses the read runs 284.3 s, about 120 words a minute, which would make the demo about 4 minutes 54 seconds. To bring it under four minutes, the narration plays 1.28 times faster, with its pitch kept (FFmpeg's `atempo`): about 154 words a minute, 222 s of narration, and 3 minutes 55 seconds for the demo. The end card says so.
  - **Level.** The recording was quiet, at −37.4 LUFS, so one gain of +15.4 dB went on the whole narration. Nothing else was done to the sound: no change of pitch or tone, and no noise removal. The finished file measures −22.3 LUFS integrated, against −22.5 for the first cut.
  - **Nothing from the original file.** The narration's audio files carry no tags, so the recording's file name and its recorder's identifiers are not in the demo.
- **The checks.** Claude Code transcribed the finished file with both models: the nine beats are in order. Two places that a full transcript missed in part were transcribed again on their own: "This checks replay from the public files" (B4) and "Gate-decide binds the receipt" (B7). Before approving the cut, the student was given the times of four places to hear: "passes", "24 hours", "approval" and "keep" ([NARRATION.md](NARRATION.md)).
- **The sound.** Each beat lasts as long as the longer of its picture and its narration, with 0.35 s before the narration and 0.65 s after; a card lasts at least 5 s.
- **The cards.** Both carry the first sentence of the student's authorship line: "Fine Print by Suketh Reddy Produtoor." Its second sentence named the synthesized voice and was taken out; the student sent no new one. The end card adds Claude Code's line on the edit: "Narration: Suketh Reddy Produtoor's own recording; slips and long pauses cut, played 1.28 times faster" ([cards.json](cards.json)).

## The scripts

Claude Code wrote the scripts that recorded, drew, edited and assembled the demo. They stay with the student's files, outside this folder: `render.py` and `cards.py` import Pillow, `transcribe.py` imports faster-whisper and NumPy, `edit_voice.py` imports NumPy, and this folder's code imports only Python's standard library. Their SHA-256:

| Script | Does | SHA-256 |
|---|---|---|
| `rec.py` | Runs the commands and writes the recordings | `5eb5a8362bd268f0036f332b59cb46993f0fff9486d9a24861be5282c3f3cd98` |
| `render.py` | Draws the recordings as video | `cf7996833dea368570a076cb321a8abe7caeb9b063d504feb6e00a99d1ec4fef` |
| `cards.py` | Draws the two cards. Changed on 2026-12-18 to skip the note at the top of the cards file | `2c001ef6f4988c1c17aebca9014ccacade839f647b5d3e22bc09394ff106bba5` |
| `transcribe.py` | Transcribes the student's recording with word times, on this computer | `78234ea06b96093516abd88dde744b771a00e5f5e8b80b21a069f7b40faf230a` |
| `edit_voice.py` | Cuts the slips, shortens the pauses, sets the level and the speed, and writes each beat's narration | `31fe5f224212701992c00d1b0aac57dbf9bb0f6956c435e748c228c9cdb73644` |
| `assemble.py` | Puts each beat's picture and narration together | `7b8d1580cd3a31e2e3f12fe3d06b3ce07328b1d592b5f6bfb4f84d22ec267804` |

`voice.py`, which voiced the first cut, was not used for this one. The speech models, fonts and encoders, with their licences, are in [SOURCES.md](../../SOURCES.md), section 5.
