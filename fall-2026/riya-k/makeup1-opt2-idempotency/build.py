"""Build the raw Brutalist video: black cards, white type, synthetic voice, burned-in captions.

Each narration chunk = one segment (card + its caption + its audio), so captions are always in sync.
Usage: python3 build.py [--preview]   (--preview: only writes card PNGs, no audio/video)
"""
import json, os, subprocess, sys, textwrap
from PIL import Image, ImageDraw, ImageFont
import script

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080
BG, FG, DIM, ACC = (0, 0, 0), (255, 255, 255), (150, 150, 150), (255, 59, 48)
SANS = "/System/Library/Fonts/HelveticaNeue.ttc"
MONO = "/System/Library/Fonts/Menlo.ttc"
F_TAG = ImageFont.truetype(MONO, 26)
F_HEAD = ImageFont.truetype(SANS, 54, index=1)   # bold
F_BIG = ImageFont.truetype(SANS, 110, index=1)
F_BODY = ImageFont.truetype(MONO, 38)
F_CAP = ImageFont.truetype(SANS, 40)
VOICE, RATE = "Samantha", 175


def fill_riya(scenes):
    a, b = script.RIYA_A, script.RIYA_B
    out = []
    for tag, head, lines, chunks in scenes:
        if lines == ["[RIYA_A]"]:
            text = a or "[waiting for Riya's comparison judgment]"
            lines = textwrap.wrap(text, 62)
            chunks = split_sentences(text)
        elif lines == ["[RIYA_B]"]:
            if b:
                lines, chunks = ["COMFORTABLE"], ["Bonus. Questions I'm comfortable with."]
                for q, why in b["comfortable"]:
                    lines += textwrap.wrap(f"+ {q}: {why}", 62, subsequent_indent="  ")
                    chunks.append(f"{q}, because {why}")
                lines += ["", "RATHER NOT SEE"]
                chunks.append("And questions I'd rather not see.")
                for q, why in b["rather_not"]:
                    lines += textwrap.wrap(f"- {q}: {why}", 62, subsequent_indent="  ")
                    chunks.append(f"{q}, because {why}")
            else:
                lines, chunks = ["[waiting for Riya's bonus list]"], ["[waiting for Riya's bonus list]"]
        out.append((tag, head, lines, chunks))
    return out


def split_sentences(text):
    import re
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
    return parts or [text]


def card(i, n, tag, head, lines, caption):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 10], fill=ACC)
    d.text((80, 50), f"{i:02d}/{n:02d}  {tag}", font=F_TAG, fill=DIM)
    d.text((80, 100), head, font=F_HEAD, fill=FG)
    d.line([80, 180, W - 80, 180], fill=FG, width=3)
    y = 220
    if tag == "TITLE":
        d.text((80, y), lines[0], font=F_BIG, fill=FG); y += 150
        lines = lines[1:]
    body_font = F_BODY
    step = 54 if len(lines) <= 10 else 46
    if len(lines) > 10:
        body_font = ImageFont.truetype(MONO, 32)
    for ln in lines:
        d.text((80, y), ln, font=body_font, fill=FG); y += step
    # caption band
    d.rectangle([0, H - 190, W, H], fill=(20, 20, 20))
    cl = textwrap.wrap(caption, 78)[:3]
    cy = H - 170 + (3 - len(cl)) * 25
    for c in cl:
        tw = d.textlength(c, font=F_CAP); d.text(((W - tw) / 2, cy), c, font=F_CAP, fill=FG); cy += 52
    return im


def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path]).strip())


def main(preview=False):
    sc = fill_riya(script.scenes()); n = len(sc); segs = []; srt = []; t = 0.0; k = 0
    for i, (tag, head, lines, chunks) in enumerate(sc, 1):
        for j, ch in enumerate(chunks):
            k += 1; base = os.path.join(OUT, f"s{k:03d}")
            card(i, n, tag, head, lines, ch).save(base + ".png")
            if preview:
                continue
            subprocess.run(["say", "-v", VOICE, "-r", str(RATE), "-o", base + ".aiff", ch], check=True)
            a = dur(base + ".aiff"); hold = a + (0.9 if j == len(chunks) - 1 else 0.35)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", base + ".png", "-i", base + ".aiff",
                            "-filter_complex", f"[1:a]apad=whole_dur={hold:.3f}[a]", "-map", "0:v", "-map", "[a]",
                            "-t", f"{hold:.3f}", "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-tune", "stillimage",
                            "-c:a", "aac", "-ar", "48000", "-ac", "2", base + ".mp4"], check=True)
            segs.append(base + ".mp4")
            srt.append((t, t + a, ch)); t += hold
    if preview:
        print("preview cards:", k); return
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        f.writelines(f"file '{p}'\n" for p in segs)
    final = os.path.expanduser("~/Documents/INFO7375/Kapadnis_Riya_INFO7375_Makeup1_Opt2_Idempotency.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", final], check=True)
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    with open(final[:-4] + ".srt", "w") as f:
        for idx, (a, b, c) in enumerate(srt, 1):
            f.write(f"{idx}\n{ts(a)} --> {ts(b)}\n{c}\n\n")
    # sync table: every segment's audio fits inside its video hold
    rows = [(os.path.basename(p), round(dur(p), 2)) for p in segs]
    json.dump(rows, open(os.path.join(OUT, "sync.json"), "w"), indent=1)
    print("final:", final, "duration", round(dur(final), 1), "s, segments", len(segs))


if __name__ == "__main__":
    main(preview="--preview" in sys.argv)
