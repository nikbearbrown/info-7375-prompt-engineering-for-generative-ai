#!/usr/bin/env python3
"""WCAG contrast check for the dashboard's theme tokens (Claude, Opus 5.5, 2026-12-18).

    python3 web/scripts/check_contrast.py

Parses the :root (light) and .dark blocks of web/src/index.css, converts oklch()/hex values to
sRGB, composites translucent surfaces over the surface they sit on, and checks each text/surface
pair the UI actually uses: 4.5:1 for text (AA, normal size) and 3:1 for non-text UI parts and
chart marks (WCAG 1.4.11). Exit code 1 if any pair fails. Standard library only.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

CSS = Path(__file__).resolve().parents[1] / "src" / "index.css"

# (foreground token, surface token, base surface under a translucent surface, minimum ratio, use)
TEXT, UI = 4.5, 3.0
PAIRS = [
    ("foreground", "background", None, TEXT, "body text on page"),
    ("foreground", "card", None, TEXT, "body text on card"),
    ("muted-foreground", "card", None, TEXT, "secondary text on card"),
    ("muted-foreground", "background", None, TEXT, "secondary text on page"),
    ("popover-foreground", "popover", None, TEXT, "tooltip text"),
    ("primary-foreground", "primary", None, TEXT, "primary button"),
    ("sidebar-foreground", "sidebar", None, TEXT, "navigation link"),
    ("sidebar-primary-foreground", "sidebar-primary", None, TEXT, "active navigation link"),
    ("sidebar-accent-foreground", "sidebar-accent", "sidebar", TEXT, "hovered navigation link"),
    ("destructive", "card", None, TEXT, "destructive alert text"),
    ("success", "success-surface", "card", TEXT, "success badge / message"),
    ("warning", "warning-surface", "card", TEXT, "warning badge (concern)"),
    ("danger", "danger-surface", "card", TEXT, "danger badge / refusal"),
    ("info", "info-surface", "card", TEXT, "info badge (pending)"),
    ("review", "review-surface", "card", TEXT, "needs-review badge"),
    ("inert", "inert-surface", "card", TEXT, "neutral badge"),
    ("foreground", "danger-surface", "card", TEXT, "text in a refused audit row"),
    ("foreground", "review-surface", "card", TEXT, "text in a loop-notice row"),
    ("highlight-foreground", "highlight", "card", TEXT, "highlighted evidence (concern)"),
    ("foreground", "mark-review", "card", TEXT, "highlighted sentence (needs review)"),
    ("foreground", "mark-inert", "card", TEXT, "highlighted sentence (no concern)"),
    ("code-foreground", "code", None, TEXT, "code / JSON block"),
    ("chart-ink", "card", None, TEXT, "chart labels and legend"),
    ("chart-ink-2", "card", None, TEXT, "chart axis ticks"),
    ("ring", "card", None, UI, "focus ring"),
    ("ring", "background", None, UI, "focus ring on page"),
    ("input", "card", None, UI, "form control border"),
    ("success-border", "card", None, UI, "success badge border"),
    ("warning-border", "card", None, UI, "warning badge border"),
    ("danger-border", "card", None, UI, "danger badge border"),
    ("info-border", "card", None, UI, "info badge border"),
    ("review-border", "card", None, UI, "review badge border"),
    ("inert-border", "card", None, UI, "neutral badge border"),
    ("highlight-decoration", "highlight", "card", UI, "concern underline"),
    ("series-keyword", "card", None, UI, "chart series: keyword"),
    ("series-untrained", "card", None, UI, "chart series: untrained"),
    ("series-finetuned", "card", None, UI, "chart series: fine-tuned"),
]
# The light-mode orange and aqua series sit below 3:1 on white by design (dataviz reference
# palette, "relief rule"): every chart carries direct value labels and a full table view.
RELIEF = {("light", "series-untrained"), ("light", "series-finetuned")}


def block(css: str, selector: str) -> dict[str, str]:
    m = re.search(re.escape(selector) + r"\s*\{(.*?)\n\}", css, re.S)
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", m.group(1))) if m else {}


def oklch_to_srgb(L: float, C: float, H: float) -> tuple[float, float, float]:
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
           -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)
    def enc(x: float) -> float:
        x = min(max(x, 0.0), 1.0)
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return tuple(enc(x) for x in lin)  # type: ignore[return-value]


def parse(value: str) -> tuple[tuple[float, float, float], float]:
    v = value.strip()
    if v.startswith("#"):
        h = v[1:]
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)), 1.0  # type: ignore[return-value]
    m = re.fullmatch(r"oklch\(\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*(?:/\s*([\d.]+)(%?))?\s*\)", v)
    if not m:
        raise ValueError(f"unsupported colour {value!r}")
    alpha = 1.0 if m.group(4) is None else float(m.group(4)) / (100 if m.group(5) else 1)
    return oklch_to_srgb(float(m.group(1)), float(m.group(2)), float(m.group(3))), alpha


def over(fg, alpha, bg):
    return tuple(alpha * f + (1 - alpha) * b for f, b in zip(fg, bg))


def lum(c) -> float:
    def ch(x: float) -> float:
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def main() -> int:
    css = CSS.read_text(encoding="utf-8")
    light = block(css, ":root")
    themes = {"light": light, "dark": {**light, **block(css, ".dark")}}
    failed = 0
    for name, tok in themes.items():
        print(f"== {name}")
        for fg, bg, base, need, use in PAIRS:
            base_rgb = parse(tok[base or "card"])[0]
            bg_rgb, bg_a = parse(tok[bg])
            surface = over(bg_rgb, bg_a, base_rgb) if base else (bg_rgb if bg_a == 1 else over(bg_rgb, bg_a, parse(tok["background"])[0]))
            fg_rgb, fg_a = parse(tok[fg])
            r = ratio(over(fg_rgb, fg_a, surface), surface)
            ok = r >= need
            note = ""
            if not ok and (name, fg) in RELIEF:
                ok, note = True, "  (relief rule: direct labels + table)"
            failed += not ok
            print(f"  {'PASS' if ok else 'FAIL'} {r:5.2f} >= {need:.1f}  {fg} on {bg}: {use}{note}")
    print("all pairs pass" if not failed else f"{failed} pair(s) fail")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
