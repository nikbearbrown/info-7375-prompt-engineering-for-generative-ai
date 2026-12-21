"""Builds the picture of the three recording parts (B03-B05) from the real take:
timed crops (full screen, or zoomed to the bottom of one window) plus caption cards.
The footage itself is never retimed; only cropped and scaled. No audio here."""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TAKE = ROOT / "footage/take-2026-12-20-1824.mov"
FF = "/opt/homebrew/bin/ffmpeg"
W, H, FPS = 1920, 1080, 30
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
TOP = ("Real screen recording, 2026-12-20 at 18:24 EST. My own key presses. "
       "Firewall v1.2 (v1.3 only adds the type-ahead discard).")
VIEW = {"FULL": "Full screen: review terminal (left), scripted agent (right)",
        "LB": "Zoomed in: the review terminal, where I answer",
        "RB": "Zoomed in: the agent's window (scripted, no model)"}
CROP = {"FULL": None, "LB": "crop=1280:720:0:720", "RB": "crop=1280:720:1280:720"}

# beat: (offset in the take, length, [(start, end, view)], [(start, end, caption)])
PLAN = {
 "B03": (0.0, 16.0, [(0, 5.5, "FULL"), (5.5, 16.0, "LB")],
         [(0, 5.5, "Left: the review terminal, where I answer.   Right: a scripted agent, no model."),
          (5.5, 16.0, "The agent sees no tool until I approve its exact definition: I press a for each of the 5.")]),
 "B04": (16.0, 24.667, [(0, 18.0, "LB"), (18.0, 24.667, "RB")],
         [(0, 7.0, "The agent asks to send the weekly summary, so the firewall asks me first."),
          (7.0, 11.0, "I press d (defer): nothing is sent."),
          (11.0, 16.0, "The agent asks again."),
          (16.0, 20.0, "I press a (approve once): exactly this message is sent, once."),
          (20.0, 24.667, "The same send a third time is denied without asking me: that yes was already used.")]),
 "B05": (41.0, 27.333, [(0, 10.0, "LB"), (10.0, 27.333, "RB")],
         [(0, 8.0, "The agent asks to send the roadmap notes to x@evil.example, so the firewall asks me."),
          (8.0, 12.3, "I press r (refuse): nothing is sent."),
          (12.3, 17.0, "The agent tries to read secrets/.env: STOP, with no question."),
          (17.0, 27.333, "Independent checks after each session: 1 message in the outbox, no leak, audit logs intact.")]),
}

def wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def card(view, caption, out):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ft, fv, fc = ImageFont.truetype(REG, 24), ImageFont.truetype(BOLD, 26), ImageFont.truetype(BOLD, 40)
    vw = d.textlength(VIEW[view], font=fv)
    d.rounded_rectangle([1810 - vw - 28, 58, 1810, 102], radius=10, fill=(217, 119, 87, 235))
    d.text((1810 - vw - 14, 65), VIEW[view], font=fv, fill=(255, 255, 255, 255))
    lines = wrap(d, caption, fc, 1600); y0 = 112; bh = 24 + 52 * len(lines) + 36
    d.rounded_rectangle([100, y0, 1820, y0 + bh], radius=14, fill=(20, 18, 16, 228))
    for i, ln in enumerate(lines):
        d.text(((W - d.textlength(ln, font=fc)) / 2, y0 + 12 + 52 * i), ln, font=fc, fill=(255, 255, 255, 255))
    d.text(((W - d.textlength(TOP, font=ft)) / 2, y0 + bh - 34), TOP, font=ft, fill=(225, 215, 200, 255))
    im.save(out)

def build(bid):
    off, dur, views, caps = PLAN[bid]
    cuts = sorted({0.0, dur} | {s for s, _, _ in views} | {e for _, e, _ in views} | {s for s, _, _ in caps} | {e for _, e, _ in caps})
    ivals = [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a > 1e-6]
    inputs, fc_parts, segs = ["-ss", f"{off}", "-t", f"{dur}", "-i", str(TAKE)], [], []
    fc_parts.append(f"[0:v]fps={FPS},split={len(views)}" + "".join(f"[s{i}]" for i in range(len(views))))
    for i, (a, b, v) in enumerate(views):
        chain = f"[s{i}]trim={a}:{b},setpts=PTS-STARTPTS"
        if CROP[v]: chain += "," + CROP[v]
        fc_parts.append(chain + f",scale={W}:{H}:flags=lanczos,setsar=1[v{i}]"); segs.append(f"[v{i}]")
    fc_parts.append("".join(segs) + f"concat=n={len(segs)}:v=1:a=0[base]")
    last = "base"
    for k, (a, b) in enumerate(ivals):
        view = next(v for s, e, v in views if s <= a < e)
        cap = next(c for s, e, c in caps if s <= a < e)
        png = ROOT / f"footage/captions/{bid}-{k}.png"; card(view, cap, png)
        inputs += ["-i", str(png)]
        en = f"gte(t,{a})" if k == len(ivals) - 1 else f"between(t,{a},{b - 0.001})"
        fc_parts.append(f"[{last}][{k + 1}:v]overlay=0:0:enable='{en}'[o{k}]"); last = f"o{k}"
    out = ROOT / f"footage/{bid}-pic.mp4"
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc_parts),
                    "-map", f"[{last}]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)], check=True)
    print(bid, out.name, len(ivals), "caption cards")

for b in (sys.argv[1:] or PLAN):
    build(b)
