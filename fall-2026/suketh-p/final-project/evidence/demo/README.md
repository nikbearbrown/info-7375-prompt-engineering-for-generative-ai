# The demo recording

`Produtoor_Suketh_INFO7375_FinalProject_demo.mp4`: 3 minutes 19 seconds (199.33 s), 1920 by 1080 pixels, 30 frames a second, H.264 video with AAC audio, 8,053,663 bytes.

- **SHA-256:** `7fd2e807a6b52e9bf777fc83655ee6f30b674a2907efc18d57278a39e29f4d1e`
- **Link:** <https://drive.google.com/file/d/1qx8PKV6XkuAFI_9OhZdrdP7RsEhInv5t/view?usp=sharing>
- **Where the file is.** In the Canvas submission zip. It is not in GitHub, as the course asks: the course repository's own `.gitignore`, at its root, keeps `.mp3` and `.mp4` files out of git. The narration's audio files are not here either.
- **Approved.** The student answered "Approve this cut" on 2026-12-18, by 10:38 EST, for the file with this SHA-256.

## What it shows

| Beat | Starts | Length | On screen |
|---|---|---|---|
| B0 | 0:00 | 5.0 s | The title card |
| B1 | 0:05 | 25.5 s | A fresh clone from GitHub, made with the clone commands in [README.md](../../README.md); `git log -1` (`5712b86`); the 454 tests, which pass |
| B2 | 0:30 | 28.5 s | The loop in `fineprint/loop.py`: the budget and the six exits, the top of the loop, and the checks that stop it |
| B3 | 0:59 | 20.0 s | The tools and their policy: the five actions in `fineprint/tools.py`, the lines that make an unknown key malformed, and each refusal rule in `fineprint/policy.py` |
| B4 | 1:19 | 21.5 s | A replay of the simulated example from files in the repository, and posting S1's trace: refused at turn 1 ("quote not found"), accepted at turn 2 |
| B5 | 1:40 | 35.3 s | The held-out result, with the evidence bundle extracted: the bundle check (141 of 141), the replay, `score` (FAIL, 17 of 19 agree, 18 needed) and `deliberate` (6 of 6 planted faults caught) |
| B6 | 2:16 | 16.1 s | The controlled failure (PLANTED): a run made for the recording (worth a look, flagged "preferred wording recorded as a requirement"), then the recorded cf-1 (ruled out: a miss and a false exclusion) |
| B7 | 2:32 | 33.2 s | The human gate: the limits in `fineprint/gate.py`, `review`'s SHA-256 for p1, the student's four acceptances in their console log, the decision log, and three of the 19 gate tests |
| B8 | 3:05 | 14.1 s | The end card |

The table rounds to the second. [assembly.json](assembly.json) gives each beat's planned start and length, and the finished file's measured length.

## How it was made

- **The commands.** On 2026-12-18, from 10:19:31 to 10:19:41 EST, Claude Code ran the 27 commands in [commands.json](commands.json).
  - The first ones clone the repository from GitHub with the clone commands in README.md; `git log -1` then shows `5712b86`. The evidence bundle was extracted into the clone for beat B5, and the clone was deleted after the recording.
  - Each command ran with bash in a pseudo-terminal of 118 by 29 characters, and every one exited 0 ([record.json](record.json)).
  - The recorder typed each command into the recording at a fixed rate, so the typing is a script's, not a person's. The output is each command's own, with the times it arrived. Every frame's top bar says so: "real output at recorded speed · commands typed by a script · 2026-12-18".
  - There is one recording per beat, in asciicast v2 format: [B1.cast](B1.cast), [B2.cast](B2.cast), [B3.cast](B3.cast), [B4.cast](B4.cast), [B5.cast](B5.cast), [B6.cast](B6.cast) and [B7.cast](B7.cast). A scan of this folder for the home folder's path, the computer's user name, the email address and the organisation of the Claude account found none.
- **The picture.** A renderer drew each recording at 1920 by 1080 in PT Mono, with the output appearing at its recorded times. Where a beat's narration runs longer than its output, the last frame holds. Nothing was sped up or cut. The title and end cards are drawn from [cards.json](cards.json).
- **The gate.** Beat B7 runs `review`, which only prints a proposal's page and its SHA-256 (`_review` in [fineprint/__main__.py](../../fineprint/__main__.py)). `gate-decide` was not run. The acceptances on screen are the student's own, from their console log of 2026-12-17, [evidence/live/2026-12-17-open-2-gate-console.txt](../live/2026-12-17-open-2-gate-console.txt).
- **The narration.** It is the text the student sent on 2026-12-18, read unedited: [NARRATION.md](NARRATION.md).
  - The student asked: "Record it now, For the Demo put the same voice sound that you have kept for the Final Project Film". Claude Code pointed out that the brief says "Narrate as yourself", and the student answered "Kokoro am_eric".
  - So a synthesized voice reads the text: Kokoro-82M v1.0 through kokoro-onnx 0.6.1, voice `am_eric`, at speed 1.0, as in the student's Final Project Film.
  - The student's name is voiced from that film's pronunciation guide, which the student approved by ear on 2026-10-14.
  - Four terms were respelled for the voice only (NARRATION.md). Both cards carry the student's line: "Fine Print by Suketh Reddy Produtoor. Narration read by a synthesised voice (Kokoro am_eric)."
- **The voice check.** Re-voicing the film's last line, "Fine Print. Suketh Reddy Produtoor.", with these settings gave a file identical, byte for byte, to the film's.
- **The sound.** Each beat lasts as long as the longer of its picture and its narration, with 0.35 s before the narration and 0.65 s after; a card lasts at least 5 s. The loudness is as the voice gives it: −22.5 LUFS integrated, against −22.05 for the film. [voice.json](voice.json) gives each beat's narration length and its respellings.

## The scripts

Claude Code wrote the scripts that recorded, drew, voiced and assembled the demo. They stay with the student's files, outside this folder: the drawing and voicing scripts import Pillow and kokoro-onnx, and this folder's code imports only Python's standard library. Their SHA-256:

| Script | Does | SHA-256 |
|---|---|---|
| `rec.py` | Runs the commands and writes the recordings | `5eb5a8362bd268f0036f332b59cb46993f0fff9486d9a24861be5282c3f3cd98` |
| `render.py` | Draws the recordings as video | `cf7996833dea368570a076cb321a8abe7caeb9b063d504feb6e00a99d1ec4fef` |
| `cards.py` | Draws the two cards | `ca653f8d742bc365db20bb4b5792b95c0ce34ff25ea689356134037bfdaa8d01` |
| `voice.py` | Voices the narration | `6849ddbc2166d45f4f0ffd32eaaccc2ff89c137e1d721a9fd5dfd262cf68a6b6` |
| `assemble.py` | Puts each beat's picture and narration together | `7b8d1580cd3a31e2e3f12fe3d06b3ce07328b1d592b5f6bfb4f84d22ec267804` |

The voice model, fonts and encoders, with their licences, are in [SOURCES.md](../../SOURCES.md), section 5.
