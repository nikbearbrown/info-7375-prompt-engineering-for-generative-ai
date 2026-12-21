"""After Shreyash records voice/B00.wav ... voice/B06.wav: clean each clip lightly,
time the scenes to his clips, put his narration on the three recording parts,
render the Manim scenes and write beat_sheet.json for Brutalist's compiler."""
import json, subprocess, sys, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FF, FP = "/opt/homebrew/bin/ffmpeg", "/opt/homebrew/bin/ffprobe"
MANIM = "<venv>/bin/manim"
GRAPHIC, FOOTAGE = ["B00", "B01", "B02", "B06"], ["B03", "B04", "B05"]
ORDER = ["B00", "B01", "B02", "B03", "B04", "B05", "B06"]
ACT = {"B00": "TITLE", "B01": "HOW_IT_WORKS", "B02": "WHERE_THE_PARTS_LIVE", "B03": "RECORDING_TOOLS",
       "B04": "RECORDING_DEFER_APPROVE", "B05": "RECORDING_REFUSE_STOP", "B06": "RESULTS_AND_DECISION"}
LEAD, TAIL = 0.3, 0.6
SPARSE = {"B00": "Title card: a title, a subtitle, one line and a byline, by design.",
          "B02": "Rows appear one at a time as Shreyash names each part; a mid-beat sample shows the list half revealed.",
          "B06": "Rows appear one at a time as Shreyash names each result; a mid-beat sample shows the list half revealed."}

def dur(p):
    return float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout.strip())

def run(cmd):
    subprocess.run(cmd, check=True)

def source(bid):
    found = sorted(p for p in (ROOT / "voice").glob(f"{bid}.*") if p.suffix.lower() in
                   (".wav", ".m4a", ".mp3", ".aiff", ".aif", ".caf", ".mp4", ".mov", ".aac", ".ogg", ".flac", ".webm", ".qta"))
    return found[0] if found else None

def speech_segments(wav, noise="-38dB", gap=0.45):
    """Speech runs between silences of at least `gap` seconds; runs under 0.2 s (clicks) are dropped."""
    err = subprocess.run([FF, "-hide_banner", "-nostats", "-i", str(wav), "-af", f"silencedetect=noise={noise}:d={gap}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    total, cuts, start = dur(wav), [], None
    for line in err.splitlines():
        if "silence_start:" in line:
            start = float(line.split("silence_start:")[1].split()[0])
        elif "silence_end:" in line:
            end = float(line.split("silence_end:")[1].split("|")[0])
            cuts.append((max(0.0, start if start is not None else 0.0), end)); start = None
    if start is not None:
        cuts.append((start, total))
    segs, pos = [], 0.0
    for a, b in cuts:
        if a - pos > 0.2: segs.append((pos, a))
        pos = b
    if total - pos > 0.2: segs.append((pos, total))
    return segs

def clean(bid):
    """Normalise his clip; return (path, speech segments inside it)."""
    src, norm = source(bid), ROOT / f"voice/clean/{bid}-norm.wav"
    norm.parent.mkdir(exist_ok=True)
    run([FF, "-v", "error", "-y", "-i", str(src), "-af", "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11",
         "-ar", "48000", "-ac", "1", str(norm)])
    segs = speech_segments(norm)
    if not segs:
        sys.exit(f"{bid}: no speech found in {src.name}")
    return norm, segs

def cut(norm, a, b, out):
    a, b = max(0.0, a - 0.08), b + 0.15
    run([FF, "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(norm), "-ar", "48000", "-ac", "1", str(out)])
    return out

def place(pieces, starts, out):
    """Lay the speech pieces on a silent track, each at its start time (never overlapping)."""
    inputs, chain, t, labels = [], [], 0.0, []
    for i, (piece, want) in enumerate(zip(pieces, starts)):
        at = max(want, t + (0.25 if i else 0.0))
        gap = at - t
        if gap > 0.001:
            chain.append(f"anullsrc=r=48000:cl=mono,atrim=duration={gap:.3f}[g{i}]"); labels.append(f"[g{i}]")
        inputs += ["-i", str(piece)]; labels.append(f"[{len(inputs) // 2 - 1}:a]")
        t = at + dur(piece)
    chain.append("".join(labels) + f"concat=n={len(labels)}:v=0:a=1[out]")
    run([FF, "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(chain), "-map", "[out]", "-ar", "48000", "-ac", "1", str(out)])
    return out, t

# When each sentence should start in its recording part (seconds; None = right after the one before).
CUES = {"B03": [0.3, None, None, 5.5], "B04": [0.3, 6.8, 11.0, 15.8, 20.0], "B05": [0.3, 7.8, 11.6, None, 17.0]}

def main():
    missing = [b for b in ORDER if source(b) is None]
    if missing:
        sys.exit(f"missing voice clips: {missing}")
    for d in ("mp3", "media", "manim"):
        (ROOT / d).mkdir(exist_ok=True)
    durations, beats = {}, []
    script = {b: (ROOT / f"script/{b}.txt").read_text().split("\n\n", 1)[1].strip() for b in ORDER}
    for b in ORDER:
        norm, segs = clean(b)
        if b in GRAPHIC:
            v = cut(norm, segs[0][0], segs[-1][1], ROOT / f"voice/clean/{b}.wav")
            mp3 = ROOT / f"mp3/beat-{b}.mp3"
            run([FF, "-v", "error", "-y", "-i", str(v), "-af", f"adelay={int(LEAD * 1000)}:all=1,apad=pad_dur={TAIL}",
                 "-ar", "48000", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k", str(mp3)])
            durations[b] = round(dur(mp3), 3)
            beats.append({"beat_id": b, "act": ACT[b], "narration_text": script[b],
                          "shot": {"type": "GRAPHIC", "source": "manim", "manim": {"scene_class": b}},
                          "engine": "human", "audio_file": f"mp3/beat-{b}.mp3", "actual_duration_s": durations[b]})
            if b in SPARSE:
                beats[-1]["qc"] = {"sparse_by_design": True, "sparse_reason": SPARSE[b]}
        else:
            pic = ROOT / f"footage/{b}-pic.mp4"
            cues = CUES[b]
            if len(segs) == len(cues):
                pieces = [cut(norm, x, y, ROOT / f"voice/clean/{b}-s{i}.wav") for i, (x, y) in enumerate(segs)]
                how = f"{len(segs)} sentences lined up with the footage"
            else:
                pieces = [cut(norm, segs[0][0], segs[-1][1], ROOT / f"voice/clean/{b}-s0.wav")]
                cues = [LEAD]; how = f"one block from {LEAD}s ({len(segs)} speech runs found, {len(CUES[b])} sentences expected)"
            v, end = place(pieces, [c if c is not None else 0.0 for c in cues], ROOT / f"voice/clean/{b}.wav")
            P = dur(pic)
            total = max(P, end + TAIL)
            hold = max(0.0, total - P)
            run([FF, "-v", "error", "-y", "-i", str(pic), "-i", str(v), "-filter_complex",
                 f"[0:v]tpad=stop_mode=clone:stop_duration={hold + 0.1:.3f}[vv];"
                 f"[1:a]apad[aa]",
                 "-map", "[vv]", "-map", "[aa]", "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                 str(ROOT / f"media/{b}.mp4")])
            print(f"{b}: footage {P:.1f}s, narration ends {end:.1f}s, last frame held {hold:.1f}s; {how}")
            beats.append({"beat_id": b, "act": ACT[b], "kind": "source_report", "clock": "source", "audio_policy": "preserve",
                          "narration_text": script[b], "shot": {"type": "SOURCE_REPORT", "source": "own"}, "engine": "human"})
    (ROOT / "durations.json").write_text(json.dumps(durations, indent=1))
    for b in GRAPHIC:
        run([MANIM, "render", "--resolution", "1920,1080", "--frame_rate", "30", "--disable_caching", "--progress_bar", "none",
             "--media_dir", str(ROOT / "_manim"), "-o", b, str(ROOT / "scenes.py"), b])
        out = next((ROOT / "_manim").rglob(f"1080p30/{b}.mp4"))
        shutil.copyfile(out, ROOT / f"manim/{b}.mp4")
        print(f"{b}: narration {durations[b]:.1f}s, scene {dur(ROOT / f'manim/{b}.mp4'):.1f}s")
    sheet = {"metadata": {
        "title": "MCP Firewall: demo", "slug": "mcp-firewall-demo", "aspect_ratio": "16:9", "persona": "Shreyash Yadav",
        "engine": "human",
        "note": ("Coursework demo for INFO 7375. Narration: Shreyash Yadav's own voice, recorded 2026-12-20, one clip per beat; "
                 "no synthetic voice. B03-B05: his own screen recording of 2026-12-20 18:24 EST (firewall v1.2), cropped "
                 "and captioned, never retimed; the last frame holds when his narration runs longer. Scenes and captions "
                 "drafted by Claude Code (Opus 5.5) at his request; narration text drafted by Claude Code and read, and "
                 "edited where he chose, by him.")},
        "beats": beats}
    (ROOT / "beat_sheet.json").write_text(json.dumps(sheet, indent=1, ensure_ascii=False))
    total = sum(durations.values()) + sum(dur(ROOT / f"media/{b}.mp4") for b in FOOTAGE)
    print(f"beat_sheet.json written; expected length {total:.1f}s ({total / 60:.1f} min)")

main()
