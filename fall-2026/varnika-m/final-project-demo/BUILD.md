# Build — how this film was made, and how to rebuild it

Run on 2026-12-20 on macOS 26.6 (Apple Silicon) with the brutalist.art checkout at `b21f625` and its own virtual
environment (Python 3.12.14, Manim 0.18.1, kokoro-onnx 0.6.1). Cost: $0.00. No API keys, paid services or uploads.

## 1. Evidence (the real text on screen)

From `../final-project/` at commit `f65a66f9`; capture times are inside each file in `evidence/`.

```bash
cd ../final-project
grep -n "^LIMITS\|^    def run\|^def decide_exit\|^EXIT_CODES" agent/loop.py           # 01-loop-where.txt
sed -n 29,36p agent/loop.py                                                           # 01b-limits.txt
python3 check_run.py jobs/runs/2026-12-20T200432Z.json                                # 02-check-run.txt
sed -n 13,20p agent/policy.py                                                         # 03-policy.txt
grep -n 'def check_fetch\|GET only\|HTTPS only\|def check_write\|jobs/ only' agent/policy.py   # 03b-policy-rules.txt
python3 -m final.gate show 2026-12-20T200432Z                                         # 04-review-sheet.txt
python3 -m final.gate status 2026-12-20T200432Z                                       # 05-gate-status.txt
python3 -m final.controlled_failure                                                   # 07-controlled-failure.txt (SEEDED temp sandboxes)
python3 -m unittest discover -s tests -t .                                            # 08-tests.txt; 08b on 3.9.6 and 3.12.14
python3 -m final.claims                                                               # 09-claims.txt
```

`06-shell-refused-15-15.txt` is a copy of `../final-project/evidence/claude-shell-cli-decide-apply-refused.txt`.

## 2. Voice

```bash
cd ~/Desktop/infobrutalist/brutalist.art && source .venv/bin/activate
cd -                                  # back to this folder
python3 make_sheet.py                 # drops measured lengths: run it only before voicing
python3 ~/Desktop/infobrutalist/brutalist.art/runtime/scripts/generate_audio_kokoro.py "$PWD"
ffmpeg -y -i mp3/beat-BOUT.mp3 -af "apad=pad_dur=1.0" -c:a libmp3lame -q:a 2 /tmp/pad.mp3 && mv /tmp/pad.mp3 mp3/beat-BOUT.mp3
python3 - <<'EOF'
import json, subprocess
d = json.load(open("beat_sheet.json"))
for b in d["beats"]:
    b["actual_duration_s"] = round(float(subprocess.check_output(["ffprobe", "-v", "error",
        "-show_entries", "format=duration", "-of", "csv=p=0", b["audio_file"]]).decode()), 3)
json.dump(d, open("beat_sheet.json", "w"), indent=2, ensure_ascii=False)
EOF
```

Pronunciation was checked by transcribing every MP3 with faster-whisper `base.en`. The course number was respelled
for the voice (see `README.md`). "Claude" transcribes as "clawed" or "claud", which is a homophone, so no change
was made.

## 3. Render, gates, master

```bash
cd ~/Desktop/infobrutalist/brutalist.art
./art run   <this folder> --height 1080                            # Gates F, L, A, W, B, V + review cut
./art final <this folder> --height 1080 --out <this folder>/final   # Gate T + master
```

`art run` renders only scenes whose `manim/<BID>.mp4` is missing. To re-render a scene, move its clip aside first.

## 4. What the gates said

All gates passed on the last run: F, L, A, W and V in `art run`, then T in `art final`. On the way, three runs failed:
Gate F (paperwork missing), Gate V (B09 contrast) and Gate T (B11 outline colour). The full story and the logs are in
`gate-reports/`.

## 5. The master

| Field | Value |
|---|---|
| File | `final/varnika-final-project-demo.mp4`, copied byte for byte to `final/Mujumdar_Varnika_INFO7375_FinalProject_demo.mp4` |
| Length | 189.8 s (3:10) |
| Format | H.264 1920×1080, 24 fps; AAC 48 kHz stereo; 9,621,096 bytes; integrated loudness −24.5 LUFS |
| SHA-256 | `9e7f21bb3e15f1c61ff69c833b7ef150fe2c8962a84a6d2c372a3e555e3b6436` |
| Built | 2026-12-20 18:00 Eastern (first master 17:25, SHA-256 `7269bb87…7e48`, replaced: see `gate-reports/`) |

```bash
shasum -a 256 final/Mujumdar_Varnika_INFO7375_FinalProject_demo.mp4
```

The MP4 stays out of git (`.gitignore`).
