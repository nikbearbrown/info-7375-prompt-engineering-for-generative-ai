"""Manim scenes for the graphic parts of the MCP Firewall demo (B00, B01, B02, B06).
Each scene lasts exactly as long as Shreyash's recorded narration for that part
(durations.json, written from his clips); the estimates below are only for a preview."""
import json
from pathlib import Path
from manim import *

DUR = {"B00": 12.0, "B01": 22.0, "B02": 28.0, "B06": 40.0}
_d = Path(__file__).with_name("durations.json")
if _d.exists():
    DUR.update(json.loads(_d.read_text()))

CREAM, INK, GREY = "#F3EBDD", "#2F2A26", "#7A716A"
ORANGE, GREEN, RED, AMBER, DARKRED = "#D97757", "#3B7D4F", "#C2502E", "#B7862B", "#8E1F1F"
SANS, MONO = "Arial", "Menlo"
config.background_color = CREAM

def T(s, size=30, color=INK, weight=NORMAL, font=SANS):
    return Text(s, font=font, font_size=size, color=color, weight=weight)

class Timed(Scene):
    beat = ""
    def setup(self):
        self.total = float(DUR[self.beat]); self.t = 0.0
    def at(self, frac):
        """Wait until frac of the narration has passed."""
        target = max(self.t, frac * self.total)
        if target - self.t > 1 / 30:
            self.wait(target - self.t)
        self.t = target
    def play_t(self, *anims, run_time=0.6):
        self.play(*anims, run_time=run_time); self.t += run_time
    def finish(self):
        rest = self.total - self.t
        if rest > 1 / 30:
            self.wait(rest)

class B00(Timed):
    beat = "B00"
    def construct(self):
        title = T("MCP Firewall", 96, weight=BOLD)
        sub = T("A guard between an AI agent and the MCP tools it uses", 40)
        line = T("Every tool call is decided before it runs:  ALLOW  ·  DENY  ·  ASK  ·  STOP", 32, ORANGE, BOLD)
        foot = T("Shreyash Yadav  ·  INFO 7375 Final Project  ·  December 2026", 28, GREY)
        for m in (sub, line):
            if m.width > 12.6: m.scale_to_fit_width(12.6)
        VGroup(title, sub, line).arrange(DOWN, buff=0.45).shift(UP * 0.4)
        foot.to_edge(DOWN, buff=0.6)
        self.play_t(FadeIn(title, shift=UP * 0.2), run_time=1.0)
        self.play_t(FadeIn(sub), run_time=0.7)
        self.at(0.45); self.play_t(FadeIn(line), run_time=0.7)
        self.play_t(FadeIn(foot), run_time=0.5)
        self.finish()

def box(label, w, h, stroke=INK, fill=WHITE, size=28, weight=BOLD):
    r = RoundedRectangle(corner_radius=0.15, width=w, height=h, stroke_color=stroke, stroke_width=3,
                         fill_color=CREAM, fill_opacity=1)
    t = T(label, size, INK, weight)
    if t.width > w - 0.3: t.scale_to_fit_width(w - 0.3)
    return VGroup(r, t)

class B01(Timed):
    beat = "B01"
    def construct(self):
        agent = box("AI agent\n(the loop)", 2.4, 1.6).move_to(LEFT * 5.4 + UP * 0.9)
        fw = RoundedRectangle(corner_radius=0.2, width=7.0, height=4.2, stroke_color=ORANGE, stroke_width=5,
                              fill_color=CREAM, fill_opacity=1).move_to(UP * 0.9 + RIGHT * 0.1)
        fwt = T("MCP Firewall", 34, ORANGE, BOLD).next_to(fw.get_top(), DOWN, buff=0.25)
        rows_spec = [("ALLOW", GREEN, "safe reads in the workspace"), ("DENY", RED, "anything outside my rules"),
                     ("ASK", AMBER, "waits for my yes to send or share"), ("STOP", DARKRED, "a secret: the session ends")]
        rows = VGroup()
        for word, col, desc in rows_spec:
            tag = RoundedRectangle(corner_radius=0.08, width=1.25, height=0.55, stroke_width=0, fill_color=col, fill_opacity=1)
            tw = T(word, 24, WHITE, BOLD).move_to(tag)
            d = T(desc, 24).next_to(tag, RIGHT, buff=0.2)
            rows.add(VGroup(tag, tw, d))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.26).next_to(fwt, DOWN, buff=0.3)
        rows.set_x(fw.get_x())
        servers = VGroup(*[box(s, 2.5, 0.62, size=22, weight=NORMAL) for s in
                           ("files", "web", "outbox", "quicknotes (untrusted)")]).arrange(DOWN, buff=0.2)
        servers.move_to(RIGHT * 5.6 + UP * 0.9)
        stitle = T("fake MCP servers", 22, GREY).next_to(servers, UP, buff=0.2)
        gate = box("Review terminal: the human gate (me)", 6.0, 0.9, stroke=AMBER, size=24).move_to(DOWN * 2.45 + RIGHT * 0.1)
        a1 = Arrow(agent.get_right(), fw.get_left() + UP * 0.0, color=INK, buff=0.1, stroke_width=4)
        a2 = Arrow(fw.get_right(), servers.get_left(), color=INK, buff=0.1, stroke_width=4)
        link = Line(fw.get_bottom(), gate.get_top(), color=AMBER, stroke_width=5)
        note = T("Fake servers, a fictional person and a fake API key: nothing real can leak.", 28, GREY).next_to(gate, DOWN, buff=0.3)
        whole = VGroup(agent, fw, fwt, rows, servers, stitle, gate, a1, a2, link, note)
        whole.scale_to_fit_width(12.0).move_to(ORIGIN)
        self.play_t(FadeIn(agent), GrowArrow(a1), FadeIn(fw), FadeIn(fwt), run_time=1.0)
        self.play_t(FadeIn(stitle), FadeIn(servers), GrowArrow(a2), run_time=0.8)
        fracs = [0.16, 0.30, 0.44, 0.62]
        for i, row in enumerate(rows):
            self.at(fracs[i]); self.play_t(FadeIn(row, shift=RIGHT * 0.2), run_time=0.5)
            if i == 2:
                self.play_t(FadeIn(gate), Create(link), run_time=0.6)
        self.at(0.80); self.play_t(FadeIn(note), run_time=0.6)
        self.finish()

def table(title, rows, size=28):
    head = T(title, 44, INK, BOLD).to_edge(UP, buff=0.55)
    lines, y = VGroup(), head.get_bottom()[1] - 0.4
    for lab, path, desc in rows:
        l = T(lab, size + 3, ORANGE, BOLD)
        parts = ([T(path, size - 2, INK, font=MONO)] if path else []) + [T(x, size) for x in desc.split("\n")]
        right = VGroup(*parts).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        l.move_to([-6.0, 0, 0], aligned_edge=LEFT).set_y(y, direction=UP)
        right.move_to([-2.4, 0, 0], aligned_edge=LEFT).set_y(y, direction=UP)
        lines.add(VGroup(l, right)); y = right.get_bottom()[1] - 0.26
    return head, lines

class B02(Timed):
    beat = "B02"
    def construct(self):
        head, rows = table("Where the agentic parts live", [
            ("Loop", "agent/loop.py", "observe, decide, act, record, stop: 8 exits\nbudget: 30 calls, 10 fetches, 3 messages, 10 min"),
            ("Tools + policy", "mcpfw/proxy.py, mcpfw/engine.py", "every call decided in code"),
            ("State", "", "tool pins, gate requests, hash-chained audit log"),
            ("Stop condition", "agent/loop.py", "a check in code, never the model's word"),
            ("Human gate", "mcpfw/cli.py", "exact view, once, 5 minutes; no answer means no"),
        ])
        self.play_t(FadeIn(head), run_time=0.6)
        for frac, r in zip([0.10, 0.36, 0.56, 0.70, 0.86], rows):
            self.at(frac); self.play_t(FadeIn(r, shift=RIGHT * 0.2), run_time=0.5)
        self.finish()

class B06(Timed):
    beat = "B06"
    def construct(self):
        head = T("What testing showed, and what it did not", 42, INK, BOLD).to_edge(UP, buff=0.55)
        spec = [
            (GREEN, "146 tests pass on Python 3.11 to 3.14"),
            (GREEN, "My 6 held-out cases: scripted runs as I predicted"),
            (RED, "The live model never tried the attacks"),
            (GREEN, "Predicted failure was real: v0 sent 2 messages, the fix sends 1"),
            (GREEN, "Stranger run (Omkar): typed-ahead keys; fixed in v1.3"),
            (RED, "Still open: some encoded secrets get past (known limits)"),
        ]
        rows = VGroup()
        for col, s in spec:
            dot = Dot(radius=0.11, color=col)
            t = T(s, 30).next_to(dot, RIGHT, buff=0.25)
            g = VGroup(dot, t)
            if g.width > 12.6: g.scale_to_fit_width(12.6)
            rows.add(g)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.3).next_to(head, DOWN, buff=0.4).set_x(0)
        dec_box = RoundedRectangle(corner_radius=0.15, width=12.2, height=1.0, stroke_width=0, fill_color=ORANGE, fill_opacity=1)
        dec = T("Decision: STOP for real-world use. Controlled testing with fake data only.", 30, WHITE, BOLD)
        if dec.width > 11.8: dec.scale_to_fit_width(11.8)
        decision = VGroup(dec_box, dec.move_to(dec_box)).to_edge(DOWN, buff=0.55)
        self.play_t(FadeIn(head), run_time=0.6)
        for frac, r in zip([0.05, 0.12, 0.20, 0.33, 0.50, 0.72], rows):
            self.at(frac); self.play_t(FadeIn(r, shift=RIGHT * 0.2), run_time=0.5)
        self.at(0.84); self.play_t(FadeIn(decision), run_time=0.6)
        self.finish()
