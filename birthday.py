#!/usr/bin/env python3
"""
Multilingual Birthday Cake
==========================

A generative typographic animation built with nothing but the Python
standard library (Tkinter).  A three-tier cake, its plate, icing drips and
cherries are sculpted entirely out of "Happy Birthday" greetings written in
26 languages.  Candle flames flicker, are blown out one by one (leaving real
smoke trails), the cake is eaten bite by bite, and the show ends with
confetti.

Controls
--------
    SPACE / R   replay with a freshly generated layout
    T           cycle colour themes
    P           pause / resume
    ESC / Q     quit

Usage
-----
    python birthday.py
    python birthday.py --name "Nurlan" --theme royal
    python birthday.py --seed 42 --scale 0.8
"""

from __future__ import annotations

import argparse
import math
import random
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

# ══════════════════════════════════════════════════════════════════════════
#  Configuration
# ══════════════════════════════════════════════════════════════════════════

# Design canvas.  Everything below is expressed in these "design pixels";
# a single scale factor maps them to the real screen (see ``Gfx``).
WIDTH, HEIGHT = 820, 860
ORIGIN_Y = 12                    # vertical shift of the cake inside the canvas
FRAME_MS = 16                    # target frame time (~60 fps)
DEFAULT_SEED = 11

GLYPH_SIZES = (12, 13, 14, 16)   # font pixel sizes used for the greetings
GLYPH_GAP = 7                    # horizontal gap between greetings

# Timeline (in frames)
INTRO_FRAMES = 120               # candles burn before the first one goes out
BLOW_GAP = 40                    # delay between two candles being blown out
BLOW_FRAMES = 26                 # duration of a single blow-out
EAT_PAUSE = 40                   # pause between last candle and first bite
BITE_GAP = 46                    # frames between bites
TITLE_FADE = 70                  # frames for the title to fade in

CANDLE_X = (-100, -50, 0, 50, 100)
CANDLE_Y0, CANDLE_Y1, CANDLE_STEP = 96, 166, 13
FLAME_Y = 170
CHERRY_X = (-75, -25, 25, 75)

SANS_FAMILIES = ("Arial", "Segoe UI", "Helvetica Neue", "Noto Sans",
                 "Liberation Sans", "DejaVu Sans")
SERIF_FAMILIES = ("Georgia", "Palatino Linotype", "Palatino", "Times New Roman",
                  "Noto Serif", "Liberation Serif", "DejaVu Serif")

PHRASES: Tuple[str, ...] = (
    "Happy Birthday",
    "Ad günün mübarək",
    "İyi ki doğdun",
    "Feliz cumpleaños",
    "Joyeux anniversaire",
    "Alles Gute zum Geburtstag",
    "Buon compleanno",
    "Feliz aniversário",
    "С днём рождения",
    "생일 축하해요",
    "お誕生日おめでとう",
    "生日快乐",
    "जन्मदिन मुबारक हो",
    "Χρόνια πολλά",
    "Gefeliciteerd",
    "Grattis på födelsedagen",
    "Wszystkiego najlepszego",
    "สุขสันต์วันเกิด",
    "Chúc mừng sinh nhật",
    "Selamat ulang tahun",
    "З днем народження",
    "عيد ميلاد سعيد",
    "تولدت مبارک",
    "יום הולדת שמח",
    "Tillykke med fødselsdagen",
    "Všechno nejlepší",
)

# ══════════════════════════════════════════════════════════════════════════
#  Colour helpers & themes
# ══════════════════════════════════════════════════════════════════════════

Color = Tuple[float, float, float]
WHITE: Color = (1.0, 1.0, 1.0)


def rgb(hex_color: str) -> Color:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def mix(a: Color, b: Color, k: float) -> Color:
    """Linear blend: k=0 -> a, k=1 -> b."""
    return (a[0] + (b[0] - a[0]) * k,
            a[1] + (b[1] - a[1]) * k,
            a[2] + (b[2] - a[2]) * k)


def hexcol(c: Color) -> str:
    return "#%02x%02x%02x" % tuple(int(round(clamp(v) * 255)) for v in c)


@dataclass(frozen=True)
class Theme:
    name: str
    bg_top: Color
    bg_bottom: Color
    plate: Color
    base: Color
    mid: Color
    top: Color
    cream: Color        # icing
    filling: Color      # cream filling between tiers
    cherry: Color
    candle_a: Color
    candle_b: Color
    title: Color
    confetti: Tuple[Color, ...]

    def tier(self, name: str) -> Color:
        return {"plate": self.plate, "base": self.base,
                "mid": self.mid, "top": self.top}[name]


def _theme(name: str, bg: Tuple[str, str], plate: str, tiers: Tuple[str, str, str],
           cream: str, filling: str, cherry: str, candles: Tuple[str, str],
           title: str, confetti: Sequence[str]) -> Theme:
    return Theme(
        name=name, bg_top=rgb(bg[0]), bg_bottom=rgb(bg[1]), plate=rgb(plate),
        base=rgb(tiers[0]), mid=rgb(tiers[1]), top=rgb(tiers[2]),
        cream=rgb(cream), filling=rgb(filling), cherry=rgb(cherry),
        candle_a=rgb(candles[0]), candle_b=rgb(candles[1]),
        title=rgb(title), confetti=tuple(rgb(c) for c in confetti),
    )


THEMES: Dict[str, Theme] = {t.name: t for t in (
    # Azure / teal / mint with champagne gold on deep midnight blue.
    _theme("aurora", ("#050A1C", "#0F1F45"), "#F3CF7A",
           ("#2F8BE6", "#2FC8C2", "#98F2CC"), "#FFF7E6", "#F8C86A", "#F23B55",
           ("#FFF4DE", "#A98BFF"), "#F7DB91",
           ("#2F8BE6", "#2FC8C2", "#98F2CC", "#F8C86A", "#F23B55", "#A98BFF", "#FFF4DE")),
    # Violet / lavender / gold on dark aubergine.
    _theme("royal", ("#09030F", "#241046"), "#F0C987",
           ("#7556EC", "#A07CF8", "#D8C9FF"), "#FFF3E2", "#F7C873", "#F0446B",
           ("#FFF1DA", "#F7C873"), "#F4D690",
           ("#9A72F5", "#D3C2FF", "#F7C873", "#F0446B", "#FFF1DA", "#5CC8FF")),
    # Vermilion / orange / apricot on deep wine.
    _theme("sunset", ("#12050B", "#3A1424"), "#F6D08F",
           ("#E2563F", "#F58A47", "#FFC878"), "#FFF3E4", "#FFD98E", "#FF2D55",
           ("#FFF3E4", "#7FDBFF"), "#FFD995",
           ("#F58A47", "#FFC878", "#FF2D55", "#7FDBFF", "#FFF3E4", "#E2563F")),
)}
THEME_ORDER: List[str] = list(THEMES)

# Colours that do not depend on the theme
FLAME_RED = (0.95, 0.12, 0.05)
FLAME_ORANGE = (1.00, 0.58, 0.08)
FLAME_YELLOW = (1.00, 0.85, 0.35)
FLAME_EMBER = (0.32, 0.05, 0.03)
SMOKE = (0.70, 0.74, 0.84)
SPARKLE = (1.00, 0.97, 0.88)
STAR = (0.80, 0.88, 1.00)

# ══════════════════════════════════════════════════════════════════════════
#  Cake geometry
# ══════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class Tier:
    name: str
    half_width: float
    y_bottom: float
    y_top: float
    r_top: float       # corner radius at the top edge
    r_bottom: float    # corner radius at the bottom edge

    def half_width_at(self, y: float) -> float:
        """Half width of the tier at height ``y`` (rounded corners included)."""
        w = self.half_width
        if self.r_top and y > self.y_top - self.r_top:
            d = y - (self.y_top - self.r_top)
            w = self.half_width - self.r_top + math.sqrt(max(0.0, self.r_top ** 2 - d * d))
        elif self.r_bottom and y < self.y_bottom + self.r_bottom:
            d = (self.y_bottom + self.r_bottom) - y
            w = self.half_width - self.r_bottom + math.sqrt(max(0.0, self.r_bottom ** 2 - d * d))
        return w


TIERS: Tuple[Tier, ...] = (
    Tier("plate", 350, -302, -262, 18, 18),
    Tier("base", 300, -262, -110, 22, 10),
    Tier("mid", 225, -110, -5, 22, 0),
    Tier("top", 150, -5, 85, 20, 0),
)
TIER_BY_NAME: Dict[str, Tier] = {t.name: t for t in TIERS}
Y_MAX = max(t.y_top for t in TIERS)
Y_MIN = min(t.y_bottom for t in TIERS)
DRIP_PHASE = {"base": 0.0, "mid": 1.7, "top": 3.1}

Span = Tuple[float, float]


def spans(y: float) -> List[Span]:
    """Horizontal extent of the cake silhouette at height ``y``."""
    for t in TIERS:
        if t.y_bottom <= y < t.y_top:
            w = t.half_width_at(y)
            return [(-w, w)] if w > 0 else []
    return []


def intersect(a: Sequence[Span], b: Sequence[Span], min_width: float = 14) -> List[Span]:
    out: List[Span] = []
    for lo1, hi1 in a:
        for lo2, hi2 in b:
            lo, hi = max(lo1, lo2), min(hi1, hi2)
            if hi - lo > min_width:
                out.append((lo, hi))
    return out


def part_of(y: float) -> str:
    for t in TIERS:
        if t.y_bottom <= y < t.y_top:
            return t.name
    return "base"


def to_design(x: float, y: float) -> Tuple[float, float]:
    """Model coordinates (origin at cake centre, y up) -> design pixels."""
    return WIDTH / 2 + x, HEIGHT / 2 - (y + ORIGIN_Y)


# ══════════════════════════════════════════════════════════════════════════
#  Fonts & drawing wrapper (handles the screen scale factor)
# ══════════════════════════════════════════════════════════════════════════


class FontBook:
    """Creates and caches fonts; sizes are given in *design* pixels."""

    def __init__(self, root: tk.Misc, k: float):
        self.root, self.k = root, k
        families = {f.lower(): f for f in tkfont.families(root)}
        self.sans = self._pick(families, SANS_FAMILIES, "Helvetica")
        self.serif = self._pick(families, SERIF_FAMILIES, "Times")
        self._cache: Dict[tuple, tkfont.Font] = {}

    @staticmethod
    def _pick(available: Dict[str, str], candidates: Sequence[str], fallback: str) -> str:
        for name in candidates:
            if name.lower() in available:
                return available[name.lower()]
        return fallback

    def get(self, family: str, px: float, bold: bool = True, italic: bool = False) -> tkfont.Font:
        key = (family, px, bold, italic)
        if key not in self._cache:
            self._cache[key] = tkfont.Font(
                root=self.root, family=family, size=-max(7, round(px * self.k)),
                weight="bold" if bold else "normal",
                slant="italic" if italic else "roman")
        return self._cache[key]

    def body(self, px: int) -> tkfont.Font:
        return self.get(self.sans, px)

    def measure(self, text: str, px: int) -> float:
        return self.body(px).measure(text) / self.k

    def linespace(self, px: int) -> float:
        return self.body(px).metrics("linespace") / self.k


class Gfx:
    """Thin canvas wrapper: callers think in design pixels, we scale."""

    def __init__(self, cv: tk.Canvas, k: float):
        self.cv, self.k = cv, k

    def _p(self, pts: Sequence[float]) -> List[float]:
        return [v * self.k for v in pts]

    def rect(self, x0, y0, x1, y1, color: Color) -> int:
        return self.cv.create_rectangle(*self._p((x0, y0, x1, y1)), fill=hexcol(color), outline="")

    def oval(self, x0, y0, x1, y1, color: Color) -> int:
        return self.cv.create_oval(*self._p((x0, y0, x1, y1)), fill=hexcol(color), outline="")

    def poly(self, flat: Sequence[float], color: Color, smooth: bool = False) -> int:
        return self.cv.create_polygon(*self._p(flat), fill=hexcol(color), outline="", smooth=smooth)

    def line(self, x0, y0, x1, y1, color: Color, width: float = 1) -> int:
        return self.cv.create_line(*self._p((x0, y0, x1, y1)), fill=hexcol(color),
                                   width=max(1, round(width * self.k)))

    def text(self, x, y, text: str, font: tkfont.Font, color: Color) -> int:
        return self.cv.create_text(x * self.k, y * self.k, text=text, font=font,
                                   fill=hexcol(color), anchor="center")

    def coords(self, item: int, *pts: float) -> None:
        self.cv.coords(item, *self._p(pts))

    def fill(self, item: int, color: Color) -> None:
        self.cv.itemconfigure(item, fill=hexcol(color))

    def delete(self, *items: int) -> None:
        for i in items:
            self.cv.delete(i)


# ══════════════════════════════════════════════════════════════════════════
#  Layout: sculpting the cake out of text
# ══════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class Glyph:
    x: float
    y: float
    text: str
    size: int
    kind: str                       # body | plate | cherry | candle
    part: str                       # plate | base | mid | top
    edge: bool = False
    candle: int = -1
    noise: Tuple[float, float, float] = (0.0, 0.0, 0.0)


def _phrase_cycle(rng: random.Random) -> Iterator[str]:
    while True:
        order = list(PHRASES)
        rng.shuffle(order)
        yield from order


def _fill_row(lo: float, hi: float, cycle: Iterator[str], fonts: FontBook,
              rng: random.Random) -> List[list]:
    """Greedily pack greetings into [lo, hi], then justify the line."""
    cur = lo + rng.uniform(0, 8)
    line: List[list] = []
    while True:
        fit = None
        for _ in range(12):
            text = next(cycle)
            size = rng.choice(GLYPH_SIZES)
            w = fonts.measure(text, size)
            if cur + w <= hi:
                fit = (text, size, w)
                break
        if fit is None:
            break
        text, size, w = fit
        line.append([cur + w / 2, text, size, w])
        cur += w + GLYPH_GAP
    if not line:
        return []
    if len(line) > 1:
        extra = hi - (line[-1][0] + line[-1][3] / 2)
        for i, item in enumerate(line):
            item[0] += extra * i / (len(line) - 1)
    else:
        line[0][0] = (lo + hi) / 2
    return line


def build_layout(fonts: FontBook, rng: random.Random) -> Tuple[Glyph, ...]:
    cycle = _phrase_cycle(rng)
    row_h = max(fonts.linespace(s) for s in GLYPH_SIZES) + 4
    half = row_h / 2
    glyphs: List[Glyph] = []

    y = Y_MAX - half - 3
    while y > Y_MIN + half:
        for lo, hi in intersect(spans(y + half), spans(y - half)):
            line = _fill_row(lo + 4, hi - 4, cycle, fonts, rng)
            for i, (x, text, size, _w) in enumerate(line):
                part = part_of(y)
                glyphs.append(Glyph(
                    x=x, y=y, text=text, size=size,
                    kind="plate" if part == "plate" else "body", part=part,
                    edge=(i == 0 or i == len(line) - 1),
                    noise=(rng.random(), rng.random(), rng.random())))
        y -= row_h

    for cx in CHERRY_X:
        glyphs.append(Glyph(x=cx, y=TIER_BY_NAME["top"].y_top - 2, text="●", size=17,
                            kind="cherry", part="top"))

    for ci, cx in enumerate(CANDLE_X):
        y_c, k = CANDLE_Y0, 0
        while y_c <= CANDLE_Y1:
            glyphs.append(Glyph(x=cx, y=y_c, text="|", size=16, kind="candle",
                                part="top", candle=ci, edge=bool(k % 2)))
            y_c += CANDLE_STEP
            k += 1
    return tuple(glyphs)


def drip(part: str, x: float) -> float:
    ph = DRIP_PHASE[part]
    a = 0.5 + 0.5 * math.sin(x / 15.0 + ph)
    b = 0.5 + 0.5 * math.sin(x / 38.0 + ph * 2)
    return 22 + 26 * a * b


def glyph_color(g: Glyph, th: Theme) -> Color:
    """Colour of a glyph: tier colour + icing drips + filling + soft lighting."""
    if g.kind == "candle":
        return th.candle_b if g.edge else th.candle_a
    if g.kind == "cherry":
        return th.cherry

    n = g.noise[0]
    tier = TIER_BY_NAME[g.part]
    base = th.tier(g.part)
    icing = False
    if g.part == "plate":
        c = mix(base, WHITE, n * 0.30)
    elif g.y > tier.y_top - drip(g.part, g.x):
        c, icing = mix(th.cream, base, n * 0.16), True
    elif g.part != "base" and g.y < tier.y_bottom + 16:
        c = mix(th.filling, base, n * 0.25)
    else:
        c = mix(base, WHITE, n * 0.16 + (0.14 if g.edge else 0.0))

    # Soft cylindrical shading: light comes from the upper left.
    u = clamp(g.x / tier.half_width, -1.0, 1.0)
    light = clamp(1.06 - 0.22 * (u + 0.35) ** 2, 0.62, 1.08)
    if icing:
        light = 1 - (1 - light) * 0.5
    return tuple(clamp(v * light) for v in c)  # type: ignore[return-value]


# ══════════════════════════════════════════════════════════════════════════
#  Animation objects
# ══════════════════════════════════════════════════════════════════════════


@dataclass
class Item:
    glyph: Glyph
    color: Color
    shadow_color: Color
    px: float
    py: float
    shadow: int
    main: int
    alive: bool = True


GLOW_SCALE = (1.90, 1.65, 1.40, 1.15, 0.90, 0.65)       # outer -> inner ring radius factor
GLOW_ALPHA = (0.015, 0.030, 0.050, 0.075, 0.105, 0.140)  # outer -> inner orange tint


@dataclass
class Flame:
    x: float
    by: float
    glows: List[int]
    body: int
    core: int
    h: float = 25.0
    w: float = 8.0
    sway: float = 0.0
    heat: float = 0.5
    core_heat: float = 0.6
    t_h: float = 25.0
    t_w: float = 8.0
    t_s: float = 0.0
    t_k: float = 0.5
    t_c: float = 0.6


@dataclass
class Puff:
    id: int
    x: float
    y: float
    f: int
    n: int
    ph: float
    drift: float


@dataclass
class Removal:
    item: Item
    f: int
    n: int
    dx: float
    dy: float


@dataclass
class Star:
    id: int
    y: float
    phase: float
    speed: float
    bright: float


@dataclass
class Piece:
    x: float
    f: int
    vy: float
    w: float
    h: float
    sway: float
    sway_speed: float
    phase: float
    spin: float
    color: Color
    y: float = -14.0
    id: Optional[int] = None


def flame_points(cx: float, by: float, h: float, w: float, lean: float) -> List[float]:
    """Teardrop outline for a smoothed polygon (tip point is doubled to stay sharp)."""
    tip = (cx + lean, by - h)
    pts = [
        (cx - w, by - 1),
        (cx - w * 0.92, by - h * 0.38),
        (cx + lean * 0.45 - w * 0.35, by - h * 0.74),
        tip, tip,
        (cx + lean * 0.45 + w * 0.35, by - h * 0.74),
        (cx + w * 0.92, by - h * 0.38),
        (cx + w, by - 1),
        (cx, by + 4),
    ]
    return [v for p in pts for v in p]


def cake_blocks(mx: float, my: float) -> bool:
    """True if (mx, my) in model space lies on or too near the cake / candles."""
    if abs(mx) < 160 and 60 < my < 250:
        return True
    for t in TIERS:
        if t.y_bottom - 14 <= my <= t.y_top + 14 and abs(mx) < t.half_width + 30:
            return True
    return False


# ══════════════════════════════════════════════════════════════════════════
#  The scene
# ══════════════════════════════════════════════════════════════════════════


class Scene:
    """One complete run of the animation (rebuilt on every replay)."""

    def __init__(self, gfx: Gfx, fonts: FontBook, theme: Theme,
                 glyphs: Sequence[Glyph], rng: random.Random, name: str = ""):
        self.g, self.fonts, self.th, self.rng = gfx, fonts, theme, rng
        self.fr = 0
        self.puffs: List[Puff] = []
        self.removals: List[Removal] = []
        self.shimmers: List[Tuple[Item, int]] = []
        self.confetti: List[Piece] = []
        self.fade_items: List[Tuple[int, float, Color]] = []   # (id, y, target colour)
        self.stars: List[Star] = []
        self.eat_done = False
        self.finale = False

        self._paint_background()
        self._make_stars()
        self._make_title(name.strip())
        self._make_hint()
        self.title_floor = self.fade_items[0][0]

        self.items = [self._make_item(gl) for gl in glyphs]
        self.floor = self.items[0].shadow
        self.eatable = [it for it in self.items if it.glyph.kind in ("body", "cherry")]
        self.flames = [self._make_flame(cx) for cx in CANDLE_X]
        self.eat_start = self._blow_start(len(CANDLE_X) - 1) + BLOW_FRAMES + EAT_PAUSE

    # ── construction ──────────────────────────────────────────────────────

    def bg_at(self, y: float) -> Color:
        return mix(self.th.bg_top, self.th.bg_bottom, clamp(y / HEIGHT))

    def _paint_background(self) -> None:
        n = 172
        step = HEIGHT / n
        for i in range(n):
            y0 = i * step
            self.g.rect(0, y0, WIDTH, y0 + step + 1, self.bg_at(y0 + step / 2))

    def _make_stars(self) -> None:
        rng = self.rng
        placed = 0
        while placed < 90:
            x, y = rng.uniform(10, WIDTH - 10), rng.uniform(8, HEIGHT - 8)
            mx, my = x - WIDTH / 2, HEIGHT / 2 - y - ORIGIN_Y
            if cake_blocks(mx, my) or (y < 168 and abs(mx) < 290) or (y > HEIGHT - 52 and abs(mx) < 300):
                continue
            r = rng.choice((0.7, 0.9, 1.1, 1.4, 1.8))
            sid = self.g.oval(x - r, y - r, x + r, y + r, self.bg_at(y))
            self.stars.append(Star(sid, y, rng.uniform(0, 6.28), rng.uniform(0.04, 0.12),
                                   rng.uniform(0.35, 1.0)))
            placed += 1

    def _fade_text(self, x: float, y: float, text: str, font: tkfont.Font, color: Color,
                   shadow: bool = True) -> None:
        bg = self.bg_at(y)
        if shadow:
            sid = self.g.text(x + 2, y + 3, text, font, bg)
            self.fade_items.append((sid, y, mix(bg, color, 0.22)))
        tid = self.g.text(x, y, text, font, bg)
        self.fade_items.append((tid, y, color))

    def _make_title(self, name: str) -> None:
        f, th, cx = self.fonts, self.th, WIDTH / 2
        if name:
            px = 46
            while px > 20 and f.get(f.serif, px, True, True).measure(name) / f.k > WIDTH - 110:
                px -= 2
            tracked = "   ".join("\u2009".join(word) for word in "HAPPY BIRTHDAY".split())
            self._fade_text(cx, 62, tracked, f.get(f.sans, 15), mix(th.title, th.cream, 0.1), shadow=False)
            self._fade_text(cx, 112, name, f.get(f.serif, px, True, True), th.cream)
            rule_y = 150
        else:
            self._fade_text(cx, 92, "Happy Birthday", f.get(f.serif, 50, True, True), th.title)
            rule_y = 134
        # Decorative rule with a small diamond in the middle.
        rule = mix(th.bg_top, th.title, 0.55)
        for x0, x1 in ((cx - 120, cx - 14), (cx + 14, cx + 120)):
            lid = self.g.line(x0, rule_y, x1, rule_y, self.bg_at(rule_y), 1)
            self.fade_items.append((lid, rule_y, rule))
        did = self.g.poly([cx, rule_y - 5, cx + 5, rule_y, cx, rule_y + 5, cx - 5, rule_y],
                          self.bg_at(rule_y))
        self.fade_items.append((did, rule_y, th.title))

    def _make_hint(self) -> None:
        text = f"SPACE  replay    ·    T  theme: {self.th.name}    ·    P  pause    ·    ESC  quit"
        y = HEIGHT - 26
        self._fade_text(WIDTH / 2, y, text, self.fonts.get(self.fonts.sans, 11, False),
                        mix(self.bg_at(y), STAR, 0.42), shadow=False)

    def _make_item(self, glyph: Glyph) -> Item:
        px, py = to_design(glyph.x, glyph.y)
        color = glyph_color(glyph, self.th)
        shadow_color = mix(self.bg_at(py), color, 0.24)
        font = self.fonts.body(glyph.size)
        shadow = self.g.text(px + 1, py + 2, glyph.text, font, shadow_color)
        main = self.g.text(px, py, glyph.text, font, color)
        return Item(glyph, color, shadow_color, px, py, shadow, main)

    def _make_flame(self, mx: float) -> Flame:
        x, by = to_design(mx, FLAME_Y)
        bg = self.bg_at(by)
        glows = [self.g.oval(x - 1, by - 1, x + 1, by + 1, bg) for _ in GLOW_SCALE]
        for gid in glows:                            # keep the glow *behind* the cake text
            self.g.cv.tag_lower(gid, self.floor)
        body = self.g.poly(flame_points(x, by, 25, 8, 0), FLAME_RED, smooth=True)
        core = self.g.poly(flame_points(x, by + 0.5, 14, 3.7, 0), FLAME_YELLOW, smooth=True)
        return Flame(x, by, glows, body, core)

    # ── timeline helpers ──────────────────────────────────────────────────

    @staticmethod
    def _blow_start(i: int) -> int:
        return INTRO_FRAMES + i * BLOW_GAP

    # ── flames ────────────────────────────────────────────────────────────

    def _draw_flame(self, f: Flame, h: float, w: float, lean: float,
                    body: Color, core: Color, glow: float, radius: float) -> None:
        g, x, by = self.g, f.x, f.by
        g.coords(f.body, *flame_points(x, by, h, w, lean))
        g.fill(f.body, body)
        g.coords(f.core, *flame_points(x, by + 0.5, h * 0.55, w * 0.46, lean * 0.6))
        g.fill(f.core, core)
        bg = self.bg_at(by)
        for gid, sc, al in zip(f.glows, GLOW_SCALE, GLOW_ALPHA):
            r = radius * sc
            g.coords(gid, x - r, by - r - 10, x + r, by + r - 14)
            g.fill(gid, mix(bg, FLAME_ORANGE, al * glow))

    def _flicker(self, f: Flame) -> None:
        rng = self.rng
        if self.fr % 5 == 0:
            f.t_h, f.t_w = rng.uniform(21, 30), rng.uniform(7, 10)
            f.t_s, f.t_k, f.t_c = rng.uniform(-2.8, 2.8), rng.random(), rng.uniform(0.3, 1.0)
        e = 0.38
        f.h += (f.t_h - f.h) * e
        f.w += (f.t_w - f.w) * e
        f.sway += (f.t_s - f.sway) * e
        f.heat += (f.t_k - f.heat) * e
        f.core_heat += (f.t_c - f.core_heat) * e
        self._draw_flame(f, f.h, f.w, f.sway,
                         mix(FLAME_RED, FLAME_ORANGE, f.heat),
                         mix(FLAME_ORANGE, FLAME_YELLOW, f.core_heat),
                         glow=0.75 + 0.25 * f.heat, radius=22 + 8 * f.heat)

    def _blow(self, f: Flame, u: float) -> None:
        rng = self.rng
        lean = 14 * (u ** 1.4) + rng.uniform(-1.5, 1.5) * (1 - u)
        h = 24 * ((1 - u) ** 1.2) + 2 + rng.uniform(0, 4) * (1 - u)
        w = 8 * (1 - 0.55 * u)
        self._draw_flame(f, h, w, lean,
                         mix(mix(FLAME_RED, FLAME_ORANGE, 0.4), FLAME_EMBER, u),
                         mix(FLAME_YELLOW, FLAME_RED, clamp(u * 1.6)),
                         glow=(1 - u) ** 1.5, radius=28 * (1 - 0.75 * u))

    def _extinguish(self, f: Flame) -> None:
        self.g.delete(*f.glows, f.body, f.core)
        for _ in range(5):
            oid = self.g.oval(0, 0, 0, 0, self.bg_at(f.by))
            self.puffs.append(Puff(oid, f.x + 8, f.by - 2, -self.rng.randint(0, 14),
                                   self.rng.randint(55, 80), self.rng.uniform(0, 6),
                                   self.rng.uniform(6, 16)))

    def _update_puff(self, p: Puff) -> bool:
        p.f += 1
        if p.f <= 0:
            return True
        u = clamp(p.f / p.n)
        x = p.x + p.drift * u + 5 * math.sin(u * 7 + p.ph)
        y = p.y - 60 * u
        r = 2 + 8 * u
        self.g.coords(p.id, x - r, y - r, x + r, y + r)
        self.g.fill(p.id, mix(self.bg_at(y), SMOKE, 0.70 * ((1 - u) ** 1.3)))
        if u >= 1:
            self.g.delete(p.id)
            return False
        return True

    # ── removals (candles lifting, bites, plate dissolving) ───────────────

    def _schedule_removal(self, it: Item, dx: float, dy: float, n: int, delay: int = 0) -> None:
        it.alive = False
        self.removals.append(Removal(it, -delay, n, dx, dy))

    def _update_removal(self, rm: Removal) -> bool:
        rm.f += 1
        if rm.f <= 0:
            return True
        it = rm.item
        u = clamp(rm.f / rm.n)
        off = rm.dy * u * u if rm.dy > 0 else rm.dy * (1 - (1 - u) ** 2)
        x, y = it.px + rm.dx * u, it.py + off
        bg = self.bg_at(y)
        self.g.coords(it.shadow, x + 1, y + 2)
        self.g.coords(it.main, x, y)
        self.g.fill(it.shadow, mix(bg, it.shadow_color, 1 - u))
        self.g.fill(it.main, mix(it.color, bg, u))
        if u >= 1:
            self.g.delete(it.shadow, it.main)
            return False
        return True

    def _lift_candle(self, ci: int) -> None:
        for it in self.items:
            if it.glyph.kind == "candle" and it.glyph.candle == ci and it.alive:
                self._schedule_removal(it, 0, -36, 24)

    def _bite(self) -> None:
        rng = self.rng
        pool = [it for it in self.eatable if it.alive]
        if len(pool) <= 5:
            for it in pool:
                self._schedule_removal(it, rng.uniform(-8, 8), rng.uniform(16, 42),
                                       rng.randint(18, 26), rng.randint(0, 10))
            self._finish_eating()
            return
        th = rng.uniform(0, 2 * math.pi)
        vx, vy = math.cos(th), math.sin(th)
        ext = max(pool, key=lambda it: it.glyph.x * vx + it.glyph.y * vy)
        bx, by = ext.glyph.x, ext.glyph.y
        radius = rng.uniform(85, 115)
        for it in pool:
            d = math.hypot((it.glyph.x - bx) / 1.6, (it.glyph.y - by) * 1.2) + rng.uniform(-10, 10)
            if d <= radius:
                self._schedule_removal(it, rng.uniform(-8, 8), rng.uniform(16, 42),
                                       rng.randint(18, 26), rng.randint(0, 8))

    def _finish_eating(self) -> None:
        self.eat_done = True
        half = TIER_BY_NAME["plate"].half_width
        for it in self.items:
            if it.glyph.kind == "plate" and it.alive:
                delay = int((it.glyph.x + half) / (2 * half) * 40)
                self._schedule_removal(it, self.rng.uniform(-6, 6), self.rng.uniform(20, 40),
                                       self.rng.randint(20, 28), delay)

    # ── ambience ──────────────────────────────────────────────────────────

    def _fade_in(self) -> None:
        if self.fr > TITLE_FADE + 1:
            return
        a = clamp(self.fr / TITLE_FADE)
        a = a * a * (3 - 2 * a)                         # smoothstep
        for iid, y, target in self.fade_items:
            self.g.fill(iid, mix(self.bg_at(y), target, a))

    def _twinkle(self) -> None:
        for i, s in enumerate(self.stars):
            if (self.fr + i) % 2:
                continue
            tw = 0.5 + 0.5 * math.sin(self.fr * s.speed + s.phase)
            self.g.fill(s.id, mix(self.bg_at(s.y), STAR, 0.10 + 0.90 * tw * s.bright))

    def _shimmer(self) -> None:
        alive = [it for it in self.items if it.alive and it.glyph.kind != "candle"]
        if alive:
            it = self.rng.choice(alive)
            self.g.fill(it.main, mix(it.color, SPARKLE, 0.65))
            self.shimmers.append((it, self.fr + 16))

    def _expire_shimmers(self) -> None:
        keep = []
        for it, until in self.shimmers:
            if self.fr >= until:
                if it.alive:
                    self.g.fill(it.main, it.color)
            else:
                keep.append((it, until))
        self.shimmers = keep

    # ── finale ────────────────────────────────────────────────────────────

    def _start_finale(self) -> None:
        self.finale = True
        rng, colors = self.rng, self.th.confetti
        for _ in range(130):
            self.confetti.append(Piece(
                x=rng.uniform(20, WIDTH - 20), f=-rng.randint(0, 110),
                vy=rng.uniform(2.2, 4.6), w=rng.uniform(2.5, 5.0), h=rng.uniform(6, 11),
                sway=rng.uniform(6, 22), sway_speed=rng.uniform(0.04, 0.10),
                phase=rng.uniform(0, 6.28), spin=rng.uniform(0.08, 0.25),
                color=rng.choice(colors)))

    def _update_confetti(self) -> None:
        keep: List[Piece] = []
        for c in self.confetti:
            c.f += 1
            if c.f <= 0:
                keep.append(c)
                continue
            if c.id is None:
                c.id = self.g.rect(0, 0, 0, 0, c.color)
                self.g.cv.tag_lower(c.id, self.title_floor)
            c.y += c.vy
            x = c.x + math.sin(c.f * c.sway_speed + c.phase) * c.sway
            hw = c.w * abs(math.cos(c.f * c.spin + c.phase)) + 0.8   # fake "flutter"
            self.g.coords(c.id, x - hw, c.y - c.h / 2, x + hw, c.y + c.h / 2)
            if c.y > HEIGHT + 20:
                self.g.delete(c.id)
                continue
            keep.append(c)
        self.confetti = keep

    # ── main step ─────────────────────────────────────────────────────────

    def step(self) -> None:
        self.fr += 1
        fr = self.fr

        self._fade_in()
        self._twinkle()

        for i, f in enumerate(self.flames):
            t0 = self._blow_start(i)
            if fr < t0:
                self._flicker(f)
            elif fr < t0 + BLOW_FRAMES:
                self._blow(f, (fr - t0) / BLOW_FRAMES)
            elif fr == t0 + BLOW_FRAMES:
                self._extinguish(f)
            if fr == t0 + BLOW_FRAMES + 6:
                self._lift_candle(i)

        self.puffs = [p for p in self.puffs if self._update_puff(p)]

        if fr >= self.eat_start and not self.eat_done and (fr - self.eat_start) % BITE_GAP == 0:
            self._bite()

        self.removals = [r for r in self.removals if self._update_removal(r)]

        if fr % 6 == 0 and not self.eat_done:
            self._shimmer()
        self._expire_shimmers()

        if self.eat_done and not self.removals and not self.finale:
            self._start_finale()
        if self.finale:
            self._update_confetti()


# ══════════════════════════════════════════════════════════════════════════
#  Application shell
# ══════════════════════════════════════════════════════════════════════════


class App:
    def __init__(self, name: str = "", theme: str = "aurora",
                 seed: int = DEFAULT_SEED, scale: Optional[float] = None):
        self.name = name
        self.theme_idx = THEME_ORDER.index(theme)
        self.seed = seed
        self.paused = False
        self._job: Optional[str] = None
        self._layout: Optional[Tuple[Glyph, ...]] = None
        self._layout_seed: Optional[int] = None
        self.scene: Optional[Scene] = None

        self.root = tk.Tk()
        self.root.title("Happy Birthday")
        self.root.resizable(False, False)

        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        if scale is None:
            scale = min(1.0, (sh - 110) / HEIGHT, (sw - 40) / WIDTH)
        self.k = round(clamp(scale, 0.5, 2.0), 3)
        self.w, self.h = round(WIDTH * self.k), round(HEIGHT * self.k)

        self.canvas = tk.Canvas(self.root, width=self.w, height=self.h,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.gfx = Gfx(self.canvas, self.k)
        self.fonts = FontBook(self.root, self.k)

        x, y = max(0, (sw - self.w) // 2), max(0, (sh - self.h) // 2 - 20)
        self.root.geometry(f"{self.w}x{self.h}+{x}+{y}")

        self.root.bind("<KeyPress>", self._on_key)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.restart()

    # ── lifecycle ─────────────────────────────────────────────────────────

    @property
    def theme(self) -> Theme:
        return THEMES[THEME_ORDER[self.theme_idx]]

    def _glyphs(self) -> Tuple[Glyph, ...]:
        if self._layout is None or self._layout_seed != self.seed:
            self._layout = build_layout(self.fonts, random.Random(self.seed))
            self._layout_seed = self.seed
        return self._layout

    def restart(self) -> None:
        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None
        self.canvas.delete("all")
        self.canvas.configure(bg=hexcol(self.theme.bg_bottom))
        self.paused = False
        self.root.title("Happy Birthday")
        self.scene = Scene(self.gfx, self.fonts, self.theme, self._glyphs(),
                           random.Random(self.seed * 1009 + 7), self.name)
        self._job = self.root.after(300, self._tick)

    def _tick(self) -> None:
        t0 = time.perf_counter()
        if not self.paused and self.scene is not None:
            self.scene.step()
        spent = (time.perf_counter() - t0) * 1000
        self._job = self.root.after(max(1, int(FRAME_MS - spent)), self._tick)

    def quit(self) -> None:
        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None
        self.root.destroy()

    # ── input ─────────────────────────────────────────────────────────────

    def _on_key(self, event: tk.Event) -> None:
        key = event.keysym.lower()
        if key in ("space", "r", "return"):
            self.seed += 1                       # a fresh arrangement each replay
            self.restart()
        elif key == "t":
            self.theme_idx = (self.theme_idx + 1) % len(THEME_ORDER)
            self.restart()
        elif key == "p":
            self.paused = not self.paused
            self.root.title("Happy Birthday — paused" if self.paused else "Happy Birthday")
        elif key in ("escape", "q"):
            self.quit()

    def run(self) -> None:
        self.root.mainloop()


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Multilingual typographic birthday cake.")
    p.add_argument("--name", default="", help="name shown in the title (optional)")
    p.add_argument("--theme", choices=THEME_ORDER, default=THEME_ORDER[0],
                   help="colour theme (default: %(default)s)")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED,
                   help="layout seed (default: %(default)s)")
    p.add_argument("--scale", type=float, default=None,
                   help="window scale 0.5-2.0 (default: auto-fit to the screen)")
    return p.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        App(args.name, args.theme, args.seed, args.scale).run()
    except tk.TclError as exc:
        print(f"Cannot open a window: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
