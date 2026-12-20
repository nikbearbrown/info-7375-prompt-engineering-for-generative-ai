"""Independent listen-check: transcribe each narration line with Whisper and diff it against the script.

    python qc_transcribe.py      -> qc/TRANSCRIPT-CHECK.md

Whisper is a different model from the voice, so a word it hears differently is a place
to listen. Spelling differences in numbers ("1" vs "one") are normalized away.
"""
import difflib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

HERE = Path(__file__).resolve().parent
NUM = {"1": "one", "8": "eight", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven"}


def words(text):
    text = text.lower().replace("-", " ").replace("'", "")
    toks = re.findall(r"[a-z0-9]+", text)
    return [NUM.get(t, t) for t in toks]


def pcm16k(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ar", "16000", "-ac", "1", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768


def main():
    man = json.loads((HERE / "audio" / "manifest.json").read_text(encoding="utf-8"))
    model = WhisperModel("small", device="cpu", compute_type="int8")
    rows, total_ref, total_err = [], 0, 0
    for lid, m in man.items():
        segs, _ = model.transcribe(pcm16k(HERE / "audio" / f"{lid}.wav"), language="en", beam_size=5)
        heard = " ".join(s.text.strip() for s in segs)
        ref, hyp = words(m["said"]), words(heard)
        sm = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
        diffs = [f"`{' '.join(ref[i1:i2]) or '∅'}` → `{' '.join(hyp[j1:j2]) or '∅'}`"
                 for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
        err = sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal")
        total_ref += len(ref)
        total_err += err
        rows.append((lid, len(ref), err, diffs, heard))
        print(f"{lid} {err:2d}/{len(ref):3d}  {'; '.join(diffs)}")
    md = ["# Transcript check — Whisper (small) vs the script, per line", "",
          f"Word differences: **{total_err} of {total_ref}** script words ({100 * total_err / total_ref:.1f}%).", "",
          "| line | words | diffs | script → heard |", "|---|---|---|---|"]
    for lid, n, err, diffs, _ in rows:
        md.append(f"| {lid} | {n} | {err} | {'; '.join(diffs) if diffs else '—'} |")
    md += ["", "## What Whisper heard", ""] + [f"- **{lid}:** {heard}" for lid, _, _, _, heard in rows]
    (HERE / "qc" / "TRANSCRIPT-CHECK.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
