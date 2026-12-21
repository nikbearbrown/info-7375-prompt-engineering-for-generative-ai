"""Join Hemanth's two recordings: cut the desktop moment, fast-forward silent pauses, keep speech at 1x."""
import json, re, subprocess, sys
from pathlib import Path

D = Path.home() / "Desktop"
FILES = [D / "Fair_rate_1.mov", D / "fair_rate_2.mov"]
CUTS = {0: [(224.0, 240.0)]}          # part 1: the desktop (wallpaper, folder names) shows 228.0-239.75; all silent
PAD, MIN_SIL = 0.25, 0.8                # keep 0.3 s of each pause at normal speed on both sides
OUT = D / "fair_rate_demo.mp4"

def duration(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True).stdout)

def silences(f):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-vn", "-af",
                          f"silencedetect=noise=-35dB:d={MIN_SIL}", "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(st, en + [duration(f)] * (len(st) - len(en))))

def plan(i, f, speed):
    dur, segs, t = duration(f), [], 0.0
    fast = [(max(0.0, s + PAD), min(dur, e - PAD)) for s, e in silences(f) if e - s >= MIN_SIL + 2 * PAD]
    marks = sorted([(a, b, "fast") for a, b in fast] + [(a, b, "cut") for a, b in CUTS.get(i, [])])
    for a, b, kind in marks:                        # cut wins over fast where they overlap
        a = max(a, t)
        if b <= a:
            continue
        if a > t:
            segs.append((t, a, 1.0))
        segs.append((a, b, speed if kind == "fast" else 0.0))
        t = b
    if t < dur:
        segs.append((t, dur, 1.0))
    # merge overlaps created by a cut inside a fast range
    clean = []
    for a, b, s in segs:
        if clean and a < clean[-1][1]:
            a = clean[-1][1]
        if b > a:
            clean.append((a, b, s))
    return clean

def out_len(speed):
    return sum((b - a) / s for i, f in enumerate(FILES) for a, b, s in plan(i, f, speed) if s > 0)

speed = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
print(f"speed {speed}: output {out_len(speed):.1f} s")
if "--dry" in sys.argv:
    sys.exit()

parts, n = [], 0
for i, f in enumerate(FILES):
    for a, b, s in plan(i, f, speed):
        if s == 0:
            continue
        parts.append(f"[{i}:v]trim={a:.3f}:{b:.3f},setpts=(PTS-STARTPTS)/{s}[v{n}];"
                     f"[{i}:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS" + (f",atempo={s}" if s != 1 else "") + f"[a{n}];")
        n += 1
graph = "".join(parts) + "".join(f"[v{k}][a{k}]" for k in range(n)) + \
        f"concat=n={n}:v=1:a=1[vc][ac];[vc]fps=30,scale=1920:-2[vo]"
Path(sys.argv[0]).with_name("graph.txt").write_text(graph)
cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(FILES[0]), "-i", str(FILES[1]),
       "-/filter_complex", str(Path(sys.argv[0]).with_name("graph.txt")), "-map", "[vo]", "-map", "[ac]",
       "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT)]
subprocess.run(cmd, check=True)
print("segments", n, "->", OUT)
