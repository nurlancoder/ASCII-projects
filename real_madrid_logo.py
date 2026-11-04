"""Real Madrid Logo - animated mosaic (words / dots / symbols / pixels).

Powered by Nurlan Mammadli

Loqonun rengleri ve formalari real_madrid.png faylindan goturulur, ona gore
butun detallar (tac, mirvariler, qirmizi papaq, halqalar, M-C-F monoqrami,
diaqonal mavi zolaq) orijinalla eyni cixir.

Istifade:
    pip install pillow
    python real_madrid_logo.py            # dots rejimi (defolt, en deqiq)
    python real_madrid_logo.py words      # dots | words | symbols | pixels
    python real_madrid_logo.py dots my_logo.png

SPACE = novbeti rejim,  R = animasiyani yeniden bashlat
"""

import bisect
import math
import os
import random
import sys
import tkinter.font
import turtle
from collections import deque

from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LOGO = os.path.join(BASE_DIR, "real_madrid.png")
MODES = ("dots", "words", "symbols", "pixels")

BACKGROUND_COLOR = "#05070d"
MONO_FAMILY = "Courier New"
WORDS_FONT_SIZE = 8                 # piksel
WORDS_TEXT = ("HALA MADRID Y NADA MAS   REAL MADRID C.F.   1902   "
              "SIEMPRE REAL   ")
DOT_STEP = 6
PIXEL_STEP = 5
SYMBOL_FONT_SIZE = 11
BACKING_STRENGTH = 0.45             # sozlerin arxasindaki reng zolagi
SYMBOLS = "*+#@&%=oxX"

ANIMATION_DURATION_SECONDS = 4
FRAME_INTERVAL_MS = 16
FLASH_FRAMES = 9
HIGHLIGHT_COLOR = (1.0, 0.97, 0.86)

SHIMMER_WIDTH = 55
SHIMMER_SPEED = 16
SHIMMER_INTERVAL_MS = 24
SHIMMER_PAUSE_TICKS = 70

PALETTE_SIZE = 24
PALETTE_MERGE_DISTANCE = 0.17
PALETTE_MIN_SHARE = 0.004


def to_hex_color(color):
    return "#%02x%02x%02x" % tuple(
        int(max(0, min(1, c)) * 255) for c in color)


def blend_colors(a, b, amount):
    return tuple(x + (y - x) * amount for x, y in zip(a, b))


def display_color(color):
    """Tund rengleri qara fonda gorunsun deye bir az achir."""
    r, g, b = color
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if lum < 0.40:
        return blend_colors(color, (1, 1, 1), (0.40 - lum) * 0.8)
    return color


def remove_white_background(image):
    if image.getchannel("A").getextrema()[0] < 250:
        return image
    w, h = image.size
    marker = (255, 0, 255)
    temp = image.convert("RGB")
    for corner in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if sum(temp.getpixel(corner)) > 720:
            ImageDraw.floodfill(temp, corner, marker, thresh=40)
    src, out_img = temp.load(), image.copy()
    out = out_img.load()
    for y in range(h):
        for x in range(w):
            if src[x, y] == marker:
                out[x, y] = (0, 0, 0, 0)
    return out_img


class Logo:
    def __init__(self, path, target_height):
        image = remove_white_background(Image.open(path).convert("RGBA"))
        box = image.getchannel("A").point(lambda a: 255 if a > 40 else 0)
        image = image.crop(box.getbbox())
        scale = target_height / image.height
        image = image.resize(
            (max(1, round(image.width * scale)), target_height),
            Image.LANCZOS)
        self.width, self.height = image.size
        self.pixels = image.load()
        self._build_palette(image)

    def _build_palette(self, image):
        flat = Image.new("RGB", image.size, (0, 0, 0))
        flat.paste(image, mask=image.getchannel("A"))
        q = flat.quantize(colors=PALETTE_SIZE, method=Image.Quantize.MEDIANCUT,
                          dither=Image.Dither.NONE)
        raw = q.getpalette()
        colors = [tuple(raw[i * 3 + k] / 255 for k in range(3))
                  for i in range(PALETTE_SIZE)]
        clusters, remap, weight = [], {}, []
        for count, index in sorted(q.getcolors(), reverse=True):
            c = colors[index]
            for ci, base in enumerate(clusters):
                if math.dist(c, base) < PALETTE_MERGE_DISTANCE:
                    remap[index] = ci
                    weight[ci] += count
                    break
            else:
                remap[index] = len(clusters)
                clusters.append(c)
                weight.append(count)
        total = sum(w for c, w in zip(clusters, weight) if sum(c) > 0.05)
        # kicik / qara (shaffaf fon) klasterleri at
        self.palette = [c for c, w in zip(clusters, weight)
                        if sum(c) > 0.05 and w / total >= PALETTE_MIN_SHARE]

    def is_solid(self, x, y):
        return (0 <= x < self.width and 0 <= y < self.height
                and self.pixels[x, y][3] >= 200)

    def cell_color(self, x, y, w, h):
        """Xananin orta rengi; xana kifayet qeder dolu deyilse None."""
        found = []
        for oy in (0.2, 0.5, 0.8):
            for ox in (0.2, 0.5, 0.8):
                px, py = int(x + ox * w), int(y + oy * h)
                if self.is_solid(px, py):
                    r, g, b, _ = self.pixels[px, py]
                    found.append((r / 255, g / 255, b / 255))
        if len(found) < 5:
            return None
        return tuple(sum(c[i] for c in found) / len(found) for i in range(3))

    def snap(self, color):
        return min(self.palette, key=lambda p: math.dist(p, color))


class FontMetrics:
    def __init__(self, canvas):
        self.font = tkinter.font.Font(
            root=canvas, family=MONO_FAMILY, size=-WORDS_FONT_SIZE,
            weight="bold")

    def cell_size(self):
        return self.font.measure("M"), self.font.metrics("linespace")


def layout_words(logo, cell):
    """Her xana bir herf; eyni reng ardicil herfler bir canvas elementine
    birleshir (az element = suretli animasiya)."""
    cw, ch = cell
    items = []
    stream = WORDS_TEXT
    for row, y in enumerate(range(0, logo.height - ch + 1, ch)):
        run_chars, run_color, run_start = [], None, 0
        for col, x in enumerate(range(0, logo.width - cw + 1, cw)):
            color = logo.cell_color(x, y, cw, ch)
            snapped = logo.snap(color) if color else None
            char = stream[(col + row * 7) % len(stream)]
            if snapped != run_color:
                if run_color is not None and run_chars:
                    items.append(dict(kind="text", x=run_start, y=y,
                                      text="".join(run_chars),
                                      color=display_color(run_color)))
                run_chars, run_color, run_start = [], snapped, x
            if snapped is not None:
                run_chars.append(char)
        if run_color is not None and run_chars:
            items.append(dict(kind="text", x=run_start, y=y,
                              text="".join(run_chars),
                              color=display_color(run_color)))
    return items


def layout_grid(logo, mode, rng):
    items = []
    if mode == "dots":
        sx = sy = DOT_STEP
    elif mode == "pixels":
        sx = sy = PIXEL_STEP
    else:
        sx, sy = 9, 12
    for gy in range(0, logo.height, sy):
        for gx in range(0, logo.width, sx):
            color = logo.cell_color(gx, gy, sx, sy)
            if color is None:
                continue
            item = dict(x=gx + sx / 2, y=gy + sy / 2,
                        color=display_color(color))
            if mode == "dots":
                item.update(kind="dot", r=DOT_STEP * 0.44)
            elif mode == "pixels":
                item.update(kind="rect", r=PIXEL_STEP / 2)
            else:
                item.update(kind="symbol", text=rng.choice(SYMBOLS))
            items.append(item)
    return items


def build_items(mode, logo, cell, rng):
    items = (layout_words(logo, cell) if mode == "words"
             else layout_grid(logo, mode, rng))
    cx, cy = logo.width / 2, logo.height * 0.58
    ax, ay = math.cos(math.radians(35)), -math.sin(math.radians(35))
    for it in items:
        mid_x = it["x"] + (len(it["text"]) * cell[0] / 2
                           if it["kind"] == "text" else 0)
        it["order"] = math.hypot(mid_x - cx, it["y"] - cy) + rng.uniform(0, 20)
        it["shine"] = mid_x * ax + it["y"] * ay
    items.sort(key=lambda it: it["order"])
    return items


class Animator:
    def __init__(self, screen, canvas, logo, cell, start_mode):
        self.screen, self.canvas, self.logo, self.cell = (
            screen, canvas, logo, cell)
        self.mode_index = MODES.index(start_mode)
        self.generation = 0
        self.bg = tuple(int(BACKGROUND_COLOR[i:i + 2], 16) / 255
                        for i in (1, 3, 5))
        self.start()

    def next_mode(self):
        self.mode_index = (self.mode_index + 1) % len(MODES)
        self.start()

    def restart(self):
        self.start()

    def start(self):
        self.generation += 1
        gen = self.generation
        self.canvas.delete("logo")
        mode = MODES[self.mode_index]
        self.screen.title(f"Real Madrid | {mode} | Powered by Nurlan Mammadli")
        self.items = build_items(mode, self.logo, self.cell, random.Random(7))
        self.ox, self.oy = -self.logo.width / 2, -self.logo.height / 2
        self.total = len(self.items)
        self.rate = self.total / (ANIMATION_DURATION_SECONDS * 1000
                                  / FRAME_INTERVAL_MS)
        self.acc, self.spawned, self.frame = 0.0, 0, 0
        self.flashing = deque()
        self.hot = to_hex_color(HIGHLIGHT_COLOR)
        self.canvas.after(100, lambda: self.tick(gen))

    def spawn(self, it):
        x, y = it["x"] + self.ox, it["y"] + self.oy
        k = it["kind"]
        if k == "text":
            back = blend_colors(self.bg, it["color"], BACKING_STRENGTH)
            self.canvas.create_rectangle(
                x, y, x + len(it["text"]) * self.cell[0], y + self.cell[1],
                fill=to_hex_color(back), outline="", tags="logo")
            it["id"] = self.canvas.create_text(
                x, y, text=it["text"], anchor="nw", fill=self.hot,
                font=(MONO_FAMILY, -WORDS_FONT_SIZE, "bold"), tags="logo")
        elif k == "symbol":
            it["id"] = self.canvas.create_text(
                x, y, text=it["text"], fill=self.hot,
                font=(MONO_FAMILY, -SYMBOL_FONT_SIZE, "bold"), tags="logo")
        elif k == "dot":
            r = it["r"]
            it["id"] = self.canvas.create_oval(
                x - r, y - r, x + r, y + r, fill=self.hot, outline="",
                tags="logo")
        else:
            r = it["r"]
            it["id"] = self.canvas.create_rectangle(
                x - r, y - r, x + r, y + r, fill=self.hot, outline="",
                tags="logo")
        self.flashing.append((self.frame + FLASH_FRAMES, it))

    def tick(self, gen):
        if gen != self.generation:
            return
        self.frame += 1
        if self.spawned < self.total:
            self.acc += self.rate
            while self.acc >= 1 and self.spawned < self.total:
                self.acc -= 1
                self.spawn(self.items[self.spawned])
                self.spawned += 1
        while self.flashing and self.flashing[0][0] <= self.frame:
            _, it = self.flashing.popleft()
            self.canvas.itemconfig(it["id"], fill=to_hex_color(it["color"]))
        if self.spawned >= self.total and not self.flashing:
            self.begin_shimmer(gen)
            return
        self.canvas.after(FRAME_INTERVAL_MS, lambda: self.tick(gen))

    def begin_shimmer(self, gen):
        self.by_shine = sorted(self.items, key=lambda i: i["shine"])
        self.keys = [i["shine"] for i in self.by_shine]
        self.lit = {}
        self.pos = self.keys[0] - SHIMMER_WIDTH
        self.pause = 0
        self.shimmer_tick(gen)

    def shimmer_tick(self, gen):
        if gen != self.generation:
            return
        if self.pause > 0:
            self.pause -= 1
        else:
            self.pos += SHIMMER_SPEED
            lo = bisect.bisect_left(self.keys, self.pos - SHIMMER_WIDTH)
            hi = bisect.bisect_right(self.keys, self.pos + SHIMMER_WIDTH)
            now = {}
            for it in self.by_shine[lo:hi]:
                d = abs(it["shine"] - self.pos) / SHIMMER_WIDTH
                s = 0.75 * (0.5 + 0.5 * math.cos(math.pi * d))
                now[it["id"]] = it
                self.canvas.itemconfig(it["id"], fill=to_hex_color(
                    blend_colors(it["color"], HIGHLIGHT_COLOR, s)))
            for i, it in self.lit.items():
                if i not in now:
                    self.canvas.itemconfig(i, fill=to_hex_color(it["color"]))
            self.lit = now
            if self.pos > self.keys[-1] + SHIMMER_WIDTH:
                self.pos = self.keys[0] - SHIMMER_WIDTH
                self.pause = SHIMMER_PAUSE_TICKS
        self.canvas.after(SHIMMER_INTERVAL_MS, lambda: self.shimmer_tick(gen))


def main():
    mode, logo_path = "dots", DEFAULT_LOGO
    for arg in sys.argv[1:]:
        if arg in MODES:
            mode = arg
        else:
            logo_path = arg
    if not os.path.exists(logo_path):
        sys.exit(f"Loqo faylı tapılmadı: {logo_path}\n"
                 "real_madrid.png faylini skriptle eyni qovluga qoy.")
    screen = turtle.Screen()
    screen.bgcolor(BACKGROUND_COLOR)
    screen.tracer(0)
    canvas = screen.getcanvas()
    height = min(880, canvas.winfo_toplevel().winfo_screenheight() - 140)
    screen.setup(int(height * 0.95), height + 60)
    logo = Logo(logo_path, height)
    cell = FontMetrics(canvas).cell_size()
    animator = Animator(screen, canvas, logo, cell, mode)
    screen.onkey(animator.next_mode, "space")
    screen.onkey(animator.restart, "r")
    screen.listen()
    try:
        turtle.done()
    except (turtle.Terminator, Exception):
        pass


if __name__ == "__main__":
    main()