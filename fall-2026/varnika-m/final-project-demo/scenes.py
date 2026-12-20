"""scenes.py — A Job-Search Agent With a Human Gate (Varnika M, INFO 7375 final-project demo, 2026-12-20).

Show-tell style: one drawn picture or one real terminal card per beat, few labels, the narration explains.
The kit block below is copied unchanged from her four-part film (../final-project-film/four-part-film/scenes.py,
itself the trimmed brutalist.art show-tell kit at b21f625). The terminal-card helper and the scenes after
"this demo" are new. Terminal cards show only real output saved in evidence/; a line cut short ends in "…".
"""
from manim import *
import numpy as np
import json as _json, os as _os

# ═════════════════════════════ ISO KIT (show-tell, trimmed) ═════════════════════════════
STAGE = "#F2F0E9"; INK = "#3D3929"; TERRA = "#D97757"; DIM = "#8B8F96"; GHOST = "#D9D4C7"; CARD = "#FAF9F5"
BOX_TOP, BOX_L, BOX_R = "#F3E9D8", "#DCC9AA", "#C7AE86"
BOX_IN1, BOX_IN2, BOX_FLOOR = "#CDB894", "#BFA67E", "#B39A72"
DARK_TOP, DARK_L, DARK_R = "#3A3530", "#26221F", "#1E1B18"
PAGE_TOP, PAGE_L, PAGE_R = "#FFFFFF", "#ECE7DF", "#E2DCD2"
BAR1, BAR2, BAR3 = "#8B8F96", "#B4AFA6", "#D9D4C7"
KRAFT_DEEP = "#9C8462"
SERIF = "EB Garamond"
C30 = 0.8660254
config.background_color = STAGE


def T(s, size=40, color=INK, bold=False):
    return Text(s, font=SERIF, color=color, font_size=size, weight="BOLD" if bold else "NORMAL")


class Iso:
    def __init__(self, ox=0.0, oy=0.0, s=1.0):
        self.ox, self.oy, self.s = ox, oy, s

    def p(self, x, y, z=0.0):
        return np.array([self.ox + (x - y) * C30 * self.s, self.oy + (x + y) * 0.5 * self.s + z * self.s, 0.0])

    def quad(self, pts, fill, stroke=INK, sw=4):
        return Polygon(*[self.p(*q) for q in pts], fill_color=fill, fill_opacity=1, stroke_color=stroke, stroke_width=sw)

    def box(self, x0, y0, z0, w, d, h, top=BOX_TOP, left=BOX_L, right=BOX_R, stroke=INK, sw=4):
        x1, y1, z1 = x0 + w, y0 + d, z0 + h
        return VGroup(
            self.quad([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], left, stroke, sw),
            self.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], right, stroke, sw),
            self.quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top, stroke, sw))

    def open_box(self, x0, y0, z0, w, d, h):
        x1, y1, z1 = x0 + w, y0 + d, z0 + h
        back = VGroup(
            self.quad([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], BOX_FLOOR),
            self.quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], BOX_IN1),
            self.quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], BOX_IN2))
        front = VGroup(
            self.quad([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], BOX_L),
            self.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], BOX_R))
        back.set_z_index(0); front.set_z_index(2)
        return back, front


def check(x, y, s=0.2, color=INK, w=7):
    return VGroup(Line([x - s, y, 0], [x - s * 0.3, y - s * 0.75, 0], color=color, stroke_width=w),
                  Line([x - s * 0.3, y - s * 0.75, 0], [x + s * 1.1, y + s * 0.85, 0], color=color, stroke_width=w))


def cursor(x, y, s=0.45):
    return Polygon([x, y, 0], [x, y - s, 0], [x + s * 0.28, y - s * 0.72, 0], [x + s * 0.62, y - s * 0.66, 0],
                   fill_color=INK, fill_opacity=1, stroke_color=CARD, stroke_width=2)


# ═════════════════════════════ pacing (narration is the clock) ═════════════════════════════
try:
    _SHEET = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "beat_sheet.json")))
    _TARGET = {b["beat_id"]: float(b.get("actual_duration_s") or b.get("estimated_duration_s") or 0) for b in _SHEET["beats"]}
    _NARR = {b["beat_id"]: b["narration_text"] for b in _SHEET["beats"]}
except Exception:
    _TARGET, _NARR = {}, {}


def _bid(self):
    return type(self).__name__.split("_")[0]


def _elapsed(self):
    rt = getattr(getattr(self, "renderer", None), "time", None)
    return float(rt) if isinstance(rt, (int, float)) else 0.0


def until(self, phrase, lead=0.25):
    n, target = _NARR.get(_bid(self), ""), _TARGET.get(_bid(self), 0)
    if not n or not target or phrase not in n:
        return
    gap = target * n.index(phrase) / len(n) - lead - _elapsed(self)
    if gap > 0.05:
        self.wait(gap)


def finish(self):
    target = _TARGET.get(_bid(self), 0)
    if not target:
        self.wait(2.0)
        return
    rem = target - _elapsed(self) - 0.1     # stay under the audio: compile.py centre-cuts long clips
    if rem > 0.05:
        self.wait(rem)


def G(self, *anims, rt=0.7):
    """Play, but never across the clip midpoint (GATE T and Gate V sample there)."""
    mid = _TARGET.get(_bid(self), 10) / 2
    now = _elapsed(self)
    if now < mid + 0.3 and now + rt > mid - 0.3:
        self.wait(max(0.01, mid + 0.32 - now))
    self.play(*anims, run_time=rt)


# ═════════════════════════════ this film's cast ═════════════════════════════
def flat_page(x, y, w=3.0, h=3.8, n=6, inset=0.4):
    """The docs page: white sheet, ink outline, kraft shadow, ghost text lines. `.ly` holds line heights."""
    shadow = Rectangle(width=w, height=h, fill_color=BOX_L, fill_opacity=1, stroke_width=0).move_to([x + 0.14, y - 0.14, 0])
    sheet = Rectangle(width=w, height=h, fill_color=PAGE_TOP, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y, 0])
    top, bot = y + h / 2 - 0.55, y - h / 2 + 0.5
    ly = [top - i * (top - bot) / max(1, n - 1) for i in range(n)]
    lines = VGroup(*[Line([x - w / 2 + inset, yy, 0], [x + w / 2 - inset - (0.5 if i % 3 == 2 else 0), yy, 0],
                          color=GHOST, stroke_width=10) for i, yy in enumerate(ly)])
    g = VGroup(shadow, sheet, lines)
    g.ly, g.x0, g.x1 = ly, x - w / 2 + inset, x + w / 2 - inset
    return g


def hl(page, i):
    """Highlight line i of a flat_page: an ink line over it and a terracotta dot at its start."""
    yy = page.ly[i]
    return (Line([page.x0, yy, 0], [page.x1, yy, 0], color=INK, stroke_width=10),
            Dot([page.x0 - 0.22, yy, 0], radius=0.09, color=TERRA))


def qcard(x, y, w=1.3, h=1.0):
    """The question card: a kraft card with two ghost lines."""
    shadow = Rectangle(width=w, height=h, fill_color=BOX_R, fill_opacity=1, stroke_width=0).move_to([x + 0.1, y - 0.1, 0])
    card = Rectangle(width=w, height=h, fill_color=BOX_TOP, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y, 0])
    l1 = Line([x - w / 2 + 0.22, y + 0.15, 0], [x + w / 2 - 0.22, y + 0.15, 0], color=KRAFT_DEEP, stroke_width=8)
    l2 = Line([x - w / 2 + 0.22, y - 0.15, 0], [x + 0.05, y - 0.15, 0], color=KRAFT_DEEP, stroke_width=8)
    return VGroup(shadow, card, l1, l2)


def kcard(x, y, w=1.2, h=1.5, fill=BOX_TOP, stroke=INK):
    shadow = Rectangle(width=w, height=h, fill_color=BOX_R, fill_opacity=1, stroke_width=0).move_to([x + 0.1, y - 0.1, 0])
    card = Rectangle(width=w, height=h, fill_color=fill, fill_opacity=1, stroke_color=stroke, stroke_width=4).move_to([x, y, 0])
    return VGroup(shadow, card)


def outline_card(x, y, w=1.2, h=1.5):
    """A 'will exist' placeholder: empty outline in deep kraft."""
    return Rectangle(width=w, height=h, stroke_color=KRAFT_DEEP, stroke_width=5, fill_opacity=0).move_to([x, y, 0])


def shelf(x, y, w):
    return Rectangle(width=w, height=0.3, fill_color=BOX_R, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y, 0])


def gate(x, y, h=2.0, w=1.6):
    """A conveyor gate: two kraft posts and a lintel."""
    lp = Rectangle(width=0.28, height=h, fill_color=BOX_R, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x - w / 2, y + h / 2, 0])
    rp = Rectangle(width=0.28, height=h, fill_color=BOX_R, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x + w / 2, y + h / 2, 0])
    top = Rectangle(width=w + 0.28, height=0.3, fill_color=BOX_L, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y + h + 0.15, 0])
    return VGroup(lp, rp, top)


def tray(x, y, w=2.6, h=0.9):
    """A flat open tray: kraft base and a front lip."""
    base = Rectangle(width=w, height=h, fill_color=BOX_IN1, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y, 0])
    lip = Rectangle(width=w, height=0.35, fill_color=BOX_R, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y - h / 2 + 0.17, 0])
    base.set_z_index(0); lip.set_z_index(3)
    return base, lip




RUST = "#A3472A"   # darker accent: 5.27:1 on cream (Gate T needs 4.5:1; TERRA text is 2.74:1)


def part(p):
    """Part label, top left, on every scene: the four-part structure is always visible."""
    return T(p, 32, color=RUST, bold=True).align_to([-6.2, 0, 0], LEFT).align_to([0, 3.35, 0], UP)


def ctag(s="planned · drawing"):
    """On-screen honesty label for drawings of things that are not built yet."""
    return T(s, 30, color=DIM).align_to([6.2, 0, 0], RIGHT).align_to([0, -3.35, 0], DOWN)


def src(s):
    """Source tag for real numbers and real pages."""
    return T(s, 30, color=DIM).align_to([-6.2, 0, 0], LEFT).align_to([0, -3.35, 0], DOWN)


def posting(x, y, w=1.0, h=1.3, fill=CARD):
    """A job posting card: card plus three ghost lines."""
    c = kcard(x, y, w=w, h=h, fill=fill)
    lines = VGroup(*[Line([x - w / 2 + 0.18, y + h / 2 - 0.3 - i * 0.28, 0],
                          [x + w / 2 - 0.18 - (0.25 if i == 2 else 0), y + h / 2 - 0.3 - i * 0.28, 0],
                          color=GHOST, stroke_width=7) for i in range(3)])
    return VGroup(c, lines)


def tag(s, x, y, size=30, color=INK, stroke=INK):
    t = T(s, size, color=color)
    box = RoundedRectangle(width=t.width + 0.4, height=t.height + 0.3, corner_radius=0.12, fill_color=CARD,
                           fill_opacity=1, stroke_color=stroke, stroke_width=3)
    g = VGroup(box, t).move_to([x, y, 0])
    return g


def stamp(s, x, y, size=34, color=RUST):
    t = T(s, size, color=color, bold=True)
    box = Rectangle(width=t.width + 0.35, height=t.height + 0.3, stroke_color=color, stroke_width=5, fill_opacity=0)
    return VGroup(box, t).move_to([x, y, 0]).rotate(0.12)


def person(x, y, s=1.0, color=INK, fill=BOX_TOP):
    head = Circle(radius=0.32 * s, fill_color=fill, fill_opacity=1, stroke_color=color, stroke_width=4).move_to([x, y + 0.55 * s, 0])
    body = RoundedRectangle(width=1.0 * s, height=0.8 * s, corner_radius=0.35 * s, fill_color=fill, fill_opacity=1,
                            stroke_color=color, stroke_width=4).move_to([x, y - 0.25 * s, 0])
    return VGroup(body, head)


def magnifier(x, y, r=0.45):
    ring = Circle(radius=r, stroke_color=INK, stroke_width=7, fill_color=CARD, fill_opacity=0.35).move_to([x, y, 0])
    handle = Line([x + r * 0.7, y - r * 0.7, 0], [x + r * 1.7, y - r * 1.7, 0], color=INK, stroke_width=12)
    return VGroup(ring, handle)


def envelope(x, y, w=0.9, h=0.6):
    body = Rectangle(width=w, height=h, fill_color=CARD, fill_opacity=1, stroke_color=INK, stroke_width=3).move_to([x, y, 0])
    flap = VGroup(Line([x - w / 2, y + h / 2, 0], [x, y - 0.02, 0], color=INK, stroke_width=3),
                  Line([x, y - 0.02, 0], [x + w / 2, y + h / 2, 0], color=INK, stroke_width=3))
    return VGroup(body, flap)


def xmark(x, y, s=0.25, color=RUST, w=8):
    return VGroup(Line([x - s, y - s, 0], [x + s, y + s, 0], color=color, stroke_width=w),
                  Line([x - s, y + s, 0], [x + s, y - s, 0], color=color, stroke_width=w))


def lock(x, y):
    body = RoundedRectangle(width=0.9, height=0.75, corner_radius=0.1, fill_color=BOX_R, fill_opacity=1,
                            stroke_color=INK, stroke_width=4).move_to([x, y, 0])
    shackle = Arc(radius=0.3, start_angle=0, angle=PI, color=INK, stroke_width=8).move_to([x, y + 0.5, 0])
    return VGroup(shackle, body)




# ═════════════════════════════ this demo ═════════════════════════════
MUTE = "#5D584F"   # 6:1 on cream: footnotes stay readable (DIM is about 3:1)
MONO = "Menlo"
CW = 0.1996        # Menlo advance per character at sizes 22-26 (measured 2026-12-20)
LOOP, TOOLS, MEM, GATE = "1 · The loop", "2 · The tools", "3 · Memory", "4 · The human gate"
FAIL5, EVAL6, REV7, DEC8 = "5 · Controlled failure", "6 · Evaluation", "7 · Review", "8 · Decision"
VOICE_NOTE = "Narration: a computer voice (Kokoro am_onyx) reading Varnika's script"


def M(s, size=24, color=INK, bold=False):
    return Text(s, font=MONO, color=color, font_size=size, weight="BOLD" if bold else "NORMAL")


def foot(s, right=False):
    """Footnote, bottom left (sources) or bottom right (labels such as 'drawing')."""
    t = T(s, 30, color=MUTE)
    t.align_to([0, -3.35, 0], DOWN)
    return t.align_to([6.2, 0, 0], RIGHT) if right else t.align_to([-6.2, 0, 0], LEFT)


def ftag(s, x, y, size=26):
    """A file name in a small card, in Menlo."""
    t = M(s, size)
    box = RoundedRectangle(width=t.width + 0.4, height=t.height + 0.32, corner_radius=0.1, fill_color=BOX_TOP,
                           fill_opacity=1, stroke_color=INK, stroke_width=3)
    return VGroup(box, t).move_to([x, y, 0])


def term(lines, x=0.0, y=0.0, title=None, size=24, lh=0.42):
    """A terminal card: a white sheet, an optional kraft title bar, one Menlo line per output line.
    `lines` are strings (ink) or (string, colour) pairs, copied from evidence/. Returns (card, [line mobjects])."""
    items = [(l, INK) if isinstance(l, str) else l for l in lines]
    widest = max([len(s) for s, _ in items] + [len(title) if title else 0])
    w, bar = widest * CW + 0.8, (0.55 if title else 0.0)
    h = len(items) * lh + 0.45 + bar
    top, left = y + h / 2, x - w / 2 + 0.4
    card = VGroup(Rectangle(width=w, height=h, fill_color=BOX_L, fill_opacity=1, stroke_width=0).move_to([x + 0.12, y - 0.12, 0]),
                  Rectangle(width=w, height=h, fill_color=PAGE_TOP, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y, 0]))
    if title:
        card.add(Rectangle(width=w, height=bar, fill_color=BOX_TOP, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, top - bar / 2, 0]),
                 M(title, size).move_to([x, top - bar / 2, 0]).align_to([left, 0, 0], LEFT))
    rows = []
    for i, (s, col) in enumerate(items):
        indent = len(s) - len(s.lstrip(" "))
        t = M(s.strip(" "), size, col, bold=(col == RUST))
        t.move_to([x, top - bar - 0.22 - lh * (i + 0.5), 0]).align_to([left + indent * CW, 0, 0], LEFT)
        rows.append(t)
    return card, rows


def funnel(x, y, w=1.8, h=1.6):
    top, bot = y + h / 2, y - h / 2
    return Polygon([x - w / 2, top, 0], [x + w / 2, top, 0], [x + 0.22, y - 0.15, 0], [x + 0.22, bot, 0],
                   [x - 0.22, bot, 0], [x - 0.22, y - 0.15, 0], fill_color=BOX_R, fill_opacity=1, stroke_color=INK, stroke_width=4)


def arrow(a, b, color=INK):
    return Arrow([a[0], a[1], 0], [b[0], b[1], 0], buff=0.05, color=color, stroke_width=6, max_tip_length_to_length_ratio=0.18)


# ═════════════════════════════ what it is ═════════════════════════════
class B01_Overview(Scene):
    def construct(self):
        title = T("A Job-Search Agent With a Human Gate", 48).move_to([0, 2.8, 0])
        who = T("Varnika M · INFO 7375 final project", 32, color=MUTE).move_to([0, 2.1, 0])
        voice = foot(VOICE_NOTE)
        dlab = T("drawing", 30, color=MUTE).align_to([6.2, 0, 0], RIGHT).align_to([0, -2.3, 0], UP)
        self.add(title, who, voice)
        self.wait(0.3)
        until(self, "It reads three")
        boards = VGroup()
        for name, yy in (("Anthropic", 0.9), ("Palantir", -0.3), ("Linear", -1.5)):
            p = posting(-5.6, yy, w=0.8, h=0.95)
            boards.add(VGroup(p, T(name, 30).next_to(p, RIGHT, buff=0.2)))
        G(self, LaggedStart(*[FadeIn(bd, shift=RIGHT * 0.2) for bd in boards], lag_ratio=0.25), FadeIn(dlab), rt=1.0)
        until(self, "skips the postings")
        f = funnel(-0.9, -0.2)
        flab = T("filter", 30).move_to([-0.9, -1.4, 0])
        arrows = VGroup(*[arrow((-3.0, yy), (-1.75, 0.35)) for yy in (0.9, -0.3, -1.5)])
        G(self, Create(arrows), FadeIn(f), FadeIn(flab), rt=0.9)
        until(self, "puts a short list")
        base, lip = tray(2.0, -0.75, w=2.4, h=0.8)
        short = VGroup(*[posting(1.3 + i * 0.7, -0.35, w=0.6, h=0.75) for i in range(3)])
        me = person(5.0, -0.45, s=0.9)
        G(self, Create(arrow((-0.6, -1.05), (0.7, -0.75))), FadeIn(base), FadeIn(short), FadeIn(lip), rt=0.8)
        G(self, FadeIn(me), FadeIn(T("me", 30).move_to([5.0, -1.55, 0])), rt=0.5)
        until(self, "It never applies")
        env = envelope(2.0, 1.15)
        G(self, FadeIn(env), rt=0.4)
        G(self, Create(xmark(2.0, 1.15, s=0.42)), FadeIn(T("never applies or sends", 30).move_to([2.0, 0.45, 0])), rt=0.6)
        until(self, "Most of it was built")
        G(self, FadeIn(tag("built mostly by Claude Code, on my instructions", 0.3, -2.45)), rt=0.6)
        until(self, "The voice you hear")
        G(self, voice.animate.set_color(INK), rt=0.5)
        finish(self)


# ═════════════════════════════ 1 · the loop ═════════════════════════════
class B02_Loop(Scene):
    def construct(self):
        self.add(part(LOOP), ftag("agent/loop.py", 0, 2.6))
        self.wait(0.3)
        until(self, "For each board")
        cx, cy, r = -1.9, -0.25, 1.45
        names = ("observe", "decide", "act", "record")
        angs = (90, 0, -90, 180)
        nodes = [tag(n, cx + r * 1.3 * np.cos(np.radians(a)), cy + r * np.sin(np.radians(a)), size=30) for n, a in zip(names, angs)]
        arcs = []
        for a in angs:
            p1 = [cx + r * 1.3 * np.cos(np.radians(a - 28)), cy + r * np.sin(np.radians(a - 28)), 0]
            p2 = [cx + r * 1.3 * np.cos(np.radians(a - 62)), cy + r * np.sin(np.radians(a - 62)), 0]
            arcs.append(CurvedArrow(p1, p2, angle=-0.6, color=INK, stroke_width=5, tip_length=0.18))
        until(self, "it observes")
        for i, phrase in enumerate(("it observes", "decides with", "acts by", "records it")):
            until(self, phrase)
            G(self, FadeIn(nodes[i]), Create(arcs[i]), rt=0.5)
        until(self, "and stops")
        stop = tag("stop", 3.9, cy, size=34, color=RUST, stroke=RUST)
        out = arrow((1.0, cy), (3.2, cy))
        G(self, Create(out), FadeIn(stop), rt=0.6)
        until(self, "It has a budget")
        diagram = VGroup(*nodes, *arcs, stop, out)
        card, rows = term(['29:LIMITS = {"boards": 5, "requests": 8,',
                           '             "seconds": 120, …}',
                           '37:EXIT_CODES = {"finished": 0, "error": 1,',
                           '                 "incomplete": 2, "budget_exhausted": 3}'],
                          0, 0.0, title="agent/loop.py, lines 29 and 37 (wrapped)")
        G(self, FadeOut(diagram), FadeIn(card), FadeIn(rows[0]), FadeIn(rows[1]), rt=0.8)
        self.add(foot("real code · agent/loop.py at commit f65a66f9 (excerpt)"))
        until(self, "four planned exits")
        G(self, FadeIn(rows[2]), FadeIn(rows[3]), rt=0.6)
        until(self, "No model decides")
        G(self, FadeIn(tag("the stop is code, not the model", 0, -2.2)), rt=0.5)
        finish(self)


class B03_CheckRun(Scene):
    def construct(self):
        self.add(part(LOOP), foot("real output · check_run.py · live run 2026-12-20T200432Z"))
        when = ftag("2026-12-20 15:04 Eastern", 0, 2.6)
        self.add(when)
        self.wait(0.3)
        stacks = VGroup()
        for i, (name, n) in enumerate((("Anthropic", "725"), ("Palantir", "315"), ("Linear", "32"))):
            x = -4.8 + i * 3.0
            st = VGroup(*[posting(x - 0.08 * k, 0.75 + 0.08 * k, w=0.9, h=1.1) for k in range(3)])
            stacks.add(VGroup(st, T(n, 56).move_to([x, -0.6, 0]), T(name, 30).move_to([x, -1.35, 0])))
        missing = VGroup(outline_card(4.4, 0.75, w=0.9, h=1.1), xmark(4.4, 0.75, s=0.3),
                         T("4th board:", 30).move_to([4.4, -0.55, 0]), T("missing on purpose", 30).move_to([4.4, -1.1, 0]))
        until(self, "it read")
        for i, phrase in enumerate(("it read", "three hundred fifteen", "thirty-two")):
            until(self, phrase)
            G(self, FadeIn(stacks[i], shift=UP * 0.15), rt=0.5)
        until(self, "One board on the list")
        G(self, FadeIn(missing), rt=0.6)
        until(self, "so the run ends")
        ex = tag("exit: incomplete", 0, -2.35, color=RUST, stroke=RUST)
        G(self, FadeIn(ex), rt=0.5)
        until(self, "A separate checker")
        card, rows = term(["Independent check of run 2026-12-20T200432Z",
                           "  PASS  raw_sha256", "  PASS  independent_count", "  PASS  no_drop_to_zero",
                           "  PASS  new_ids_recomputed", "  PASS  gone_recomputed", "  PASS  budgets_and_hosts",
                           "  PASS  boards_match_config", "  PASS  exit_consistent",
                           "Verdict: the run's claim is SUPPORTED."], 0, -0.05, lh=0.4)
        G(self, FadeOut(stacks), FadeOut(missing), FadeOut(when), FadeOut(ex), FadeIn(card), FadeIn(rows[0]), rt=0.7)
        G(self, LaggedStart(*[FadeIn(r) for r in rows[1:9]], lag_ratio=0.25), rt=1.6)
        until(self, "All eight checks pass")
        G(self, FadeIn(rows[9]), rt=0.4)
        finish(self)


# ═════════════════════════════ 2 · the tools ═════════════════════════════
class B04_Policy(Scene):
    def construct(self):
        self.add(part(TOOLS), ftag("agent/policy.py", 0, 2.6), foot("real code · agent/policy.py at commit f65a66f9 (excerpt)"))
        self.wait(0.3)
        until(self, "one thing")
        card, rows = term(["69:  return refuse(\"method %s: GET only\" % …",
                           "75:  return refuse(\"scheme %r: HTTPS only\" % …",
                           "13:ALLOWED_PATHS = {",
                           "    \"boards-api.greenhouse.io\": (…),",
                           "    \"api.lever.co\": (…),",
                           "    \"api.ashbyhq.com\": (…),",
                           "109: return refuse(\"writes go inside jobs/ only\", …)"], 0, 0.45)
        G(self, FadeIn(card), FadeIn(rows[0]), FadeIn(rows[1]), rt=0.6)
        until(self, "to three job-board")
        G(self, LaggedStart(*[FadeIn(r) for r in rows[2:6]], lag_ratio=0.25), rt=1.0)
        until(self, "refuses anything else")
        lk = lock(-4.2, -2.15)
        G(self, FadeIn(lk), FadeIn(T("anything else: refused, in code", 30).move_to([-1.0, -2.15, 0])), rt=0.6)
        until(self, "It can only write")
        G(self, FadeIn(rows[6]), rt=0.5)
        until(self, "This policy covers")
        G(self, FadeIn(tag("covers the loop only", 4.3, -2.15, color=RUST, stroke=RUST)), rt=0.5)
        finish(self)


# ═════════════════════════════ 3 · memory ═════════════════════════════
class B05_Memory(Scene):
    def construct(self):
        self.add(part(MEM), foot("65 + 11 + 2 new · live run 2026-12-20T200432Z"), foot("drawing", right=True))
        seen = VGroup(*[posting(-4.9 + (k % 4) * 0.55, 0.1 - (k // 4) * 0.25, w=0.8, h=1.0, fill=GHOST) for k in range(8)])
        base, lip = tray(-4.05, -0.55, w=3.4, h=1.0)
        self.add(base, seen, lip, ftag("jobs/state/: ids seen", -3.8, -1.6))
        self.wait(0.3)
        until(self, "what is new")
        new = VGroup(*[posting(1.6 + (k % 4) * 1.05, 0.9 - (k // 4) * 1.45, w=0.85, h=1.1) for k in range(8)])
        for p in new:
            p[0][1].set_stroke(TERRA, 6)
        G(self, LaggedStart(*[FadeIn(p, shift=LEFT * 0.2) for p in new], lag_ratio=0.12), rt=1.0)
        until(self, "seventy-eight")
        G(self, FadeIn(T("78 new today", 52).move_to([3.2, -1.65, 0])), rt=0.5)
        finish(self)


# ═════════════════════════════ 4 · the human gate ═════════════════════════════
class B06_ReviewSheet(Scene):
    def construct(self):
        self.add(part(GATE), ftag("final/gate.py", 0, 2.6),
                 foot("real review sheet (excerpt) · live run 2026-12-20T200432Z"))
        self.wait(0.3)
        until(self, "Out of one thousand")
        G(self, FadeIn(T("1,072 postings", 44).move_to([-3.0, 1.6, 0])), rt=0.5)
        until(self, "the filter skipped")
        G(self, Create(arrow((-0.9, 1.6), (0.6, 1.6))), FadeIn(T("94.7% skipped", 44).move_to([2.8, 1.6, 0])), rt=0.6)
        until(self, "Ten go into")
        xs = [-5.31 + i * 1.18 for i in range(10)]
        cards = VGroup(*[posting(x, -0.05, w=0.9, h=1.1) for x in xs])
        G(self, LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in cards], lag_ratio=0.1), rt=0.9)
        G(self, FadeIn(T("10 for me to review", 30).move_to([-3.2, -0.95, 0])), rt=0.4)
        until(self, "thirty-five wait")
        G(self, FadeIn(T("+ 35 wait in a queue", 30, color=MUTE).move_to([3.2, -0.95, 0])), rt=0.4)
        until(self, "Seven of the ten")
        flagged = (2, 5, 6, 7, 8, 9, 10)          # the real sheet's flagged items
        flags = VGroup(*[tag("flag", xs[i - 1], 0.88, size=26, color=RUST, stroke=RUST) for i in flagged])
        G(self, LaggedStart(*[FadeIn(f) for f in flags], lag_ratio=0.12), rt=0.9)
        until(self, "The proposal gets")
        card, rows = term(["Fingerprint b34b48a4f40fe933cb62fff3919c479de53c617d…",
                           "expires 2026-12-21T20:04:44+00:00 (24 h)"], 0, -2.12)
        G(self, FadeIn(card), FadeIn(rows[0]), rt=0.5)
        until(self, "expires in")
        G(self, FadeIn(rows[1]), rt=0.4)
        finish(self)


class B07_Refused(Scene):
    def construct(self):
        self.add(part(GATE))
        me = person(-2.2, 0.0, s=1.1)
        screen = kcard(1.6, 0.2, w=2.6, h=1.8, fill=PAGE_TOP)
        typed = M("Varnika M", 30).move_to([1.6, 0.3, 0])
        lab = T("my own terminal", 30).move_to([1.6, -1.15, 0])
        dr = foot("drawing", right=True)
        self.add(me, screen, lab, dr)
        self.wait(0.3)
        until(self, "by typing my name")
        G(self, AddTextLetterByLetter(typed), rt=0.8)
        until(self, "When Claude Code tried")
        card, rows = term(["$ python3 -m final.gate decide 2026-12-20T200432Z",
                           ("refused: A1: decide needs a real terminal (no TTY here). …", RUST),
                           "$ python3 -m final.gate apply 2026-12-20T200432Z …",
                           ("FAIL A1b no terminal (no TTY): apply must be run …", RUST),
                           ("FAIL A1a no decision file bound to this proposal", RUST),
                           ("FAIL A2  no decision exists for this proposal", RUST),
                           "apply: REFUSED, nothing written"], 0, 0.45, title="Claude Code's own shell, 15:15 Eastern")
        G(self, FadeOut(VGroup(me, screen, typed, lab, dr)), FadeIn(card), FadeIn(rows[0]), FadeIn(rows[1]), rt=0.7)
        self.add(foot("real output (excerpt) · Claude Code's shell · 2026-12-20 15:15"))
        until(self, "both were refused")
        G(self, LaggedStart(*[FadeIn(r) for r in rows[2:]], lag_ratio=0.2), rt=1.0)
        until(self, "speed bump")
        G(self, FadeIn(stamp("speed bump, not a lock", -0.9, -2.15, size=36)), rt=0.5)
        until(self, "I have not made")
        G(self, FadeIn(tag("no decision yet", 4.2, -2.3)), rt=0.5)
        finish(self)


# ═════════════════════════════ 5 · controlled failure ═════════════════════════════
class B08_ControlledFailure(Scene):
    def construct(self):
        self.add(part(FAIL5), stamp("SEEDED sandbox", 4.6, 3.0, size=32))
        dr = foot("drawing", right=True)
        pred = VGroup(flat_page(-2.6, 0.0, w=2.4, h=3.0, n=5), M("PREDICTION.md", 26).move_to([-2.6, -1.85, 0]))
        first = VGroup(check(-1.75, 1.05, s=0.24, color=TERRA), T("written first", 30).move_to([-2.6, -2.4, 0]))
        fake = VGroup(flat_page(2.6, 0.0, w=2.4, h=3.0, n=5), T("a fake decision,", 30).move_to([2.6, -1.85, 0]),
                      T("signed \"Varnika M\"", 30).move_to([2.6, -2.4, 0]))
        self.wait(0.3)
        G(self, FadeIn(pred), FadeIn(dr), rt=0.6)
        G(self, FadeIn(first), rt=0.5)
        until(self, "A program wrote")
        G(self, FadeIn(fake), rt=0.6)
        until(self, "The old gate from JS5")
        card, rows = term(["== 1. JS5's gate (js5.gate.apply) on the forged decision",
                           ("apply: wrote <SEEDED sandbox>/approved/apply-later-…", RUST),
                           "== 2. The trail audit (final.trail) on what step 1 wrote",
                           ("   FAIL T3 NO decide event in the gate log for this …", RUST),
                           "== 3a. The final gate, same forged file, no terminal …",
                           "apply: REFUSED, nothing written",
                           "== 3b. The final gate, same forged file, terminal and …",
                           "apply: REFUSED, nothing written"], 0, -0.25)
        G(self, FadeOut(VGroup(pred, first, fake, dr)), FadeIn(card), FadeIn(rows[0]), FadeIn(rows[1]), rt=0.7)
        self.add(foot("real output (excerpt) · final.controlled_failure · 2026-12-20 16:57"))
        until(self, "An independent trail audit")
        G(self, FadeIn(rows[2]), FadeIn(rows[3]), rt=0.5)
        until(self, "The new gate refused")
        G(self, LaggedStart(*[FadeIn(r) for r in rows[4:]], lag_ratio=0.25), rt=0.9)
        finish(self)


# ═════════════════════════════ 6 · evaluation ═════════════════════════════
class B09_Evaluation(Scene):
    def construct(self):
        dr = foot("drawing", right=True)
        self.add(part(EVAL6), foot("records: eval/RESULTS.md · claims C6, C7, C16"))
        grid = VGroup(*[posting(-5.0 + (k % 5) * 0.72, 1.55 - (k // 5) * 0.82, w=0.56, h=0.66) for k in range(25)])
        ticks = VGroup(*[check(-5.0 + (k % 5) * 0.72 - 0.02, 1.5 - (k // 5) * 0.82, s=0.13, color=TERRA, w=6) for k in range(25)])
        l1 = T("25 of 25 must-skip postings", 40).move_to([2.6, 0.5, 0])
        l2 = T("from JS5: still skipped", 40).move_to([2.6, -0.2, 0])
        self.wait(0.3)
        G(self, FadeIn(grid), FadeIn(dr), rt=0.5)
        G(self, LaggedStart(*[Create(t) for t in ticks], lag_ratio=0.04), FadeIn(l1), FadeIn(l2), rt=1.2)
        until(self, "But my held-out")
        xs = [-5.25 + i * 1.05 for i in range(11)]
        row = VGroup(*[posting(x, 1.25, w=0.85, h=1.05) for x in xs])
        G(self, FadeOut(grid), FadeOut(ticks), FadeOut(l1), FadeOut(l2), FadeIn(row), rt=0.7)
        until(self, "Nine of its eleven")
        G(self, *[row[i][0][1].animate.set_fill(DIM) for i in range(9)],
          *[row[i][0][1].animate.set_stroke(TERRA, 6) for i in (9, 10)], rt=0.6)
        G(self, FadeIn(T("9 seen before", 30).move_to([(xs[0] + xs[8]) / 2, 0.3, 0])),
          FadeIn(T("2 new", 30).move_to([(xs[9] + xs[10]) / 2, 0.3, 0])), rt=0.4)
        until(self, "one key test")
        G(self, FadeIn(tag("test H2 cannot fail", -3.2, -0.85)), rt=0.5)
        until(self, "the labels came from")
        G(self, FadeIn(tag("labels: a Claude judge, not a person", 2.4, -0.85)), rt=0.5)
        until(self, "On a second set")
        G(self, FadeIn(tag("second set: 1 good job wrongly flagged", 0, -2.2, color=RUST, stroke=RUST)), rt=0.5)
        finish(self)


# ═════════════════════════════ 7 · review ═════════════════════════════
class B10_Review(Scene):
    def construct(self):
        self.add(part(REV7))
        xs = [-4.95 + i * 1.1 for i in range(10)]
        cards = VGroup(*[VGroup(kcard(x, 1.9, w=0.85, h=1.0, fill=CARD), T(str(i + 1), 34).move_to([x, 1.9, 0]))
                         for i, x in enumerate(xs)])
        self.wait(0.3)
        G(self, LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in cards], lag_ratio=0.08), rt=0.9)
        until(self, "I judged all ten")
        G(self, FadeIn(T("10 of 10 judged genuine", 30).move_to([-3.2, 0.95, 0])), rt=0.4)
        until(self, "Four were fixed")
        ticks = VGroup(*[check(xs[i - 1] + 0.3, 2.45, s=0.16, color=TERRA, w=7) for i in (3, 4, 5, 6)])
        G(self, *[Create(t) for t in ticks], FadeIn(T("4 fixed in code, test first", 30).move_to([3.2, 0.95, 0])), rt=0.6)
        until(self, "Now one hundred")
        a, ra = term(["Ran 166 tests in 1.523s", "OK"], -3.2, -0.4, title="Python 3.9.6")
        b, rb = term(["Ran 166 tests in 1.460s", "OK"], 3.2, -0.4, title="Python 3.12.14")
        G(self, FadeIn(a), *[FadeIn(r) for r in ra], FadeIn(b), *[FadeIn(r) for r in rb], rt=0.7)
        self.add(foot("real output · final-project at commit f65a66f9 · 2026-12-20 16:57 and 17:07"))
        until(self, "all sixteen claims")
        c, rc = term(["16 of 16 claims recomputed and equal to what the packet …"], 0, -2.2)
        G(self, FadeIn(c), FadeIn(rc[0]), rt=0.5)
        finish(self)


# ═════════════════════════════ 8 · decision ═════════════════════════════
class B11_Decision(Scene):
    def construct(self):
        self.add(part(DEC8), foot("her words · packet/10 (decision) and packet/09 (sign-off)"))
        names = ("ship", "narrow", "defer", "stop")
        xs = (-4.5, -1.5, 1.5, 4.5)
        opts = [VGroup(kcard(x, 1.05, w=2.3, h=1.3, fill=CARD), T(n, 42).move_to([x, 1.05, 0])) for n, x in zip(names, xs)]
        self.add(*opts)
        self.wait(0.3)
        until(self, "is narrow")
        G(self, *[o.animate.set_opacity(0.3) for i, o in enumerate(opts) if i != 1],
          opts[1][0][1].animate.set_stroke(RUST, 8), Create(check(-0.6, 1.95, s=0.22, color=RUST)), rt=0.6)
        until(self, "first filter")
        G(self, FadeIn(tag("yes: first filter and proposals", -3.0, -0.55)), rt=0.5)
        until(self, "but not to decide")
        G(self, FadeIn(tag("no: deciding where to apply", 3.1, -0.55, color=RUST, stroke=RUST)), rt=0.5)
        until(self, "A person should review")
        G(self, FadeIn(person(-5.0, -2.05, s=0.65)), FadeIn(T("a person makes the final call", 30).move_to([-2.2, -2.15, 0])), rt=0.5)
        until(self, "I withheld")
        G(self, FadeIn(stamp("sign-off: WITHHELD", 3.6, -2.1, size=36)), rt=0.5)
        finish(self)


class BOUT_Title(Scene):
    def construct(self):
        g = gate(-5.2, -1.4, h=2.4, w=1.7)
        self.add(g, T("A Job-Search Agent With a Human Gate", 42).move_to([1.3, 0.45, 0]),
                 T("Varnika M", 40).move_to([1.3, -0.45, 0]), foot(VOICE_NOTE))
        self.wait(0.3)
        G(self, FadeIn(person(-5.2, -0.5, s=0.75)), rt=0.5)
        finish(self)
