"""Animated build: lines appear as they are spoken (fade in), plus two animated diagrams
(the double-billing bug, and the idempotency-key fix). Frames are piped straight to ffmpeg.
Usage: python3 build2.py [--frames N]   (--frames: write a few test PNGs only, no video)
"""
import math, os, subprocess, sys, textwrap
from PIL import Image, ImageDraw, ImageFont
import script
from build import (fill_riya, W, H, BG, FG, DIM, ACC, F_TAG, F_HEAD, F_BIG, F_BODY, F_CAP, MONO, SANS,
                   VOICE, RATE, dur, OUT)

FPS = 30
GREEN, RED, YEL, GREY = (52, 199, 89), (255, 59, 48), (255, 214, 10), (70, 70, 70)
F_BOX = ImageFont.truetype(SANS, 44, index=1)
F_SM = ImageFont.truetype(MONO, 30)
F_INV = ImageFont.truetype(MONO, 34)
F_BAN = ImageFont.truetype(SANS, 64, index=1)


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def mix(c, a):  # fade colour c from black by a
    return tuple(int(v * a) for v in c)


def frame_base(i, n, tag, head, caption):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 10], fill=ACC)
    d.text((80, 50), f"{i:02d}/{n:02d}  {tag}", font=F_TAG, fill=DIM)
    d.text((80, 100), head, font=F_HEAD, fill=FG)
    d.line([80, 180, W - 80, 180], fill=FG, width=3)
    d.rectangle([0, H - 190, W, H], fill=(20, 20, 20))
    cl = textwrap.wrap(caption, 78)[:3]; cy = H - 170 + (3 - len(cl)) * 25
    for c in cl:
        tw = d.textlength(c, font=F_CAP); d.text(((W - tw) / 2, cy), c, font=F_CAP, fill=FG); cy += 52
    return im, d


def draw_lines(d, tag, lines, shown, new_from, a):
    y = 220
    if tag == "TITLE":
        d.text((80, y), lines[0], font=F_BIG, fill=FG); y += 150; lines = lines[1:]
        shown = len(lines); new_from = shown
    font, step = (F_BODY, 54) if len(lines) <= 10 else (ImageFont.truetype(MONO, 32), 46)
    for k, ln in enumerate(lines[:shown]):
        col = FG if k < new_from else mix(FG, a)
        d.text((80, y + (0 if k < new_from else int(18 * (1 - a)))), ln, font=font, fill=col); y += step


# ---------- diagram ----------
APP = (140, 330, 560, 520); SRV = (1360, 330, 1780, 520)
Y_REQ, Y_REP = 395, 470
IX0 = 1040


def box(d, r, label, col=FG):
    d.rectangle(r, outline=col, width=5)
    tw = d.textlength(label, font=F_BOX); d.text(((r[0] + r[2] - tw) / 2, r[1] + 70), label, font=F_BOX, fill=col)


def arrow(d, x0, x1, y, p, col, label=None, broken=False):
    if p <= 0: return
    xe = x0 + (x1 - x0) * p
    if broken:
        xe = x0 + (x1 - x0) * min(p, 0.5)
    d.line([x0, y, xe, y], fill=col, width=7)
    dirn = 1 if x1 > x0 else -1
    if not broken or p < 0.5:
        d.polygon([(xe, y), (xe - 26 * dirn, y - 16), (xe - 26 * dirn, y + 16)], fill=col)
    if label:
        tw = d.textlength(label, font=F_SM)
        cxl = (x0 + (x1 - x0) * 0.2) if broken else (x0 + x1) / 2
        d.text((cxl - tw / 2, y - 52), label, font=F_SM, fill=col)
    if broken and p >= 0.5:
        cx, cy = xe, y; s = 30
        d.line([cx - s, cy - s, cx + s, cy + s], fill=RED, width=9); d.line([cx - s, cy + s, cx + s, cy - s], fill=RED, width=9)
        d.text((cx - 90, cy + 40), "TIMEOUT", font=F_BOX, fill=RED)


def invoices(d, items):
    d.text((IX0, 560), "INVOICES IN THE SYSTEM", font=F_SM, fill=DIM)
    for k, (txt, col, a) in enumerate(items):
        y = 610 + k * 70
        d.rectangle([IX0, y, SRV[2], y + 56], outline=mix(col, a), width=4)
        d.text((IX0 + 20, y + 10), txt, font=F_INV, fill=mix(col, a))


def banner(d, text, col, a):
    tw = d.textlength(text, font=F_BAN); x = (W - tw) / 2
    d.rectangle([x - 30, 762, x + tw + 30, 878], fill=mix(col, a))
    d.text((x, 782), text, font=F_BAN, fill=mix((0, 0, 0), 1) if a > 0.5 else BG)


def anim(d, kind, phase, p):
    """phase = narration chunk index (0..2), p = progress 0..1 inside it. Earlier phases drawn complete."""
    box(d, APP, "YOUR APP"); box(d, SRV, "BILLING SERVICE")
    x0, x1 = APP[2] + 20, SRV[0] - 20
    key = kind == "key"
    req_label = "create invoice  (key: inv-C77-001)" if key else "create invoice  ($120, C-77)"
    q = lambda ph, a=0.0, b=0.6: 1.0 if phase > ph else (ease((p - a) / (b - a)) if phase == ph else 0.0)
    inv = []
    # phase 0: request travels, invoice 101 appears
    arrow(d, x0, x1, Y_REQ, q(0, 0.05, 0.55), FG, req_label)
    a101 = q(0, 0.55, 0.75)
    if a101 > 0:
        inv.append(("#101  $120  C-77" + ("  key inv-C77-001" if key else ""), GREEN, a101))
    # phase 1: reply lost
    arrow(d, x1, x0, Y_REP, q(1, 0.05, 0.7), FG, "reply: #101", broken=True)
    # phase 2: retry
    if phase >= 2:
        arrow(d, x0, x1, Y_REQ, 0.0, FG)  # old request stays drawn above
        retry = q(2, 0.0, 0.35)
        d.rectangle([x0, Y_REQ - 70, x1, Y_REQ + 20], fill=BG)   # clear request lane, redraw as retry
        arrow(d, x0, x1, Y_REQ, retry, YEL, ("RETRY  (same key: inv-C77-001)" if key else "RETRY  create invoice"))
        if key:
            seen = q(2, 0.35, 0.5)
            if seen > 0:
                d.text((SRV[0], SRV[1] - 60), "key seen -> return #101", font=F_SM, fill=mix(GREEN, seen))
            back = q(2, 0.5, 0.75)
            d.rectangle([x0, Y_REP - 60, x1, Y_REP + 110], fill=BG)
            arrow(d, x1, x0, Y_REP, back, GREEN, "reply: #101 (the SAME invoice)")
            invoices(d, inv)
            b = q(2, 0.78, 0.95)
            if b > 0: banner(d, "1 INVOICE  ·  BILLED ONCE", GREEN, b)
            return
        a102 = q(2, 0.35, 0.55)
        if a102 > 0: inv.append(("#102  $120  C-77   DUPLICATE", RED, a102))
        invoices(d, inv)
        b = q(2, 0.7, 0.9)
        if b > 0: banner(d, "2 INVOICES  ·  BILLED TWICE", RED, b)
        return
    invoices(d, inv)


# ---------- render ----------
def segment_frames(i, n, tag, head, lines, chunks, j, caption, nframes):
    animkind = lines[0][6:] if lines and lines[0].startswith("@anim:") else None
    m = len(chunks)
    if not animkind:
        L = len(lines) if tag != "TITLE" else len(lines) - 1
        shown = math.ceil(L * (j + 1) / m); prev = math.ceil(L * j / m)
    last = None
    for f in range(nframes):
        t = f / FPS
        if animkind:
            p = min(1.0, f / max(1, nframes - 1))
            im, d = frame_base(i, n, tag, head, caption); anim(d, animkind, j, p); yield im.tobytes(); continue
        a = ease(t / 0.45)
        if a >= 1.0 and last is not None:
            yield last; continue
        im, d = frame_base(i, n, tag, head, caption); draw_lines(d, tag, lines, shown, prev, a)
        b = im.tobytes()
        if a >= 1.0: last = b
        yield b


def main(test=None):
    sc = fill_riya(script.scenes()); n = len(sc); segs = []; srt = []; T = 0.0; k = 0
    for i, (tag, head, lines, chunks) in enumerate(sc, 1):
        for j, ch in enumerate(chunks):
            k += 1; base = os.path.join(OUT, f"a{k:03d}")
            if test:
                if k in test:
                    gen = list(segment_frames(i, n, tag, head, lines, chunks, j, ch, 60))
                    for fi in (0, 20, 59):
                        Image.frombytes("RGB", (W, H), gen[fi]).save(f"{base}_{fi}.png")
                continue
            subprocess.run(["say", "-v", VOICE, "-r", str(RATE), "-o", base + ".aiff", ch], check=True)
            a = dur(base + ".aiff"); hold = a + (0.9 if j == len(chunks) - 1 else 0.35)
            nf = int(round(hold * FPS))
            proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                     "-r", str(FPS), "-i", "-", "-i", base + ".aiff",
                                     "-filter_complex", f"[1:a]apad=whole_dur={nf / FPS:.3f}[a]", "-map", "0:v", "-map", "[a]",
                                     "-t", f"{nf / FPS:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                                     "-c:a", "aac", "-ar", "48000", "-ac", "2", base + ".mp4"], stdin=subprocess.PIPE)
            for fr in segment_frames(i, n, tag, head, lines, chunks, j, ch, nf):
                proc.stdin.write(fr)
            proc.stdin.close(); assert proc.wait() == 0
            segs.append(base + ".mp4"); srt.append((T, T + a, ch)); T += nf / FPS
            print(f"seg {k} {tag} {nf / FPS:.1f}s", flush=True)
    if test: print("test frames written"); return
    lst = os.path.join(OUT, "list2.txt")
    with open(lst, "w") as f: f.writelines(f"file '{p}'\n" for p in segs)
    final = os.path.join(os.path.dirname(OUT), "Kapadnis_Riya_INFO7375_Makeup1_Opt2_Idempotency.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", final], check=True)
    def ts(x):
        h, r = divmod(x, 3600); mm, s = divmod(r, 60); return f"{int(h):02d}:{int(mm):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    with open(final[:-4] + ".srt", "w") as f:
        for idx, (a, b, c) in enumerate(srt, 1): f.write(f"{idx}\n{ts(a)} --> {ts(b)}\n{c}\n\n")
    print("final:", final, round(dur(final), 1), "s,", len(segs), "segments")


if __name__ == "__main__":
    if "--frames" in sys.argv:
        main(test={int(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")})
    else:
        main()
