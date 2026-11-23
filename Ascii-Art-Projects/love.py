"""
GLYPH DECODE ART  -  qara / boz / ağ kinematik üslub
Run:  python particle_art_glyph.py
ESC = çıxış   R = yenidən   SPACE = pauza   (siçan = simvolları yumşaq itələyir)

Necə işləyir:
  * Braille və ya blok (█▀▄) ASCII-art avtomatik tanınır və nöqtə xəritəsinə çevrilir.
  * Xəritə YUMŞALDILIR: pilləkən kənarlar yuvarlaq xəttə çevrilir.
  * Şəkil kiçik simvollardan qurulur: kənarlar parlaq ağ, içi teksturalı boz.
  * Simvollar uçub gələrkən təsadüfi hərflərə çevrilir ("decode" effekti),
    yerinə çatanda isə doğru simvola kilidlənir.
  * Başqa şəkil istəsəniz, yalnız aşağıdakı ART siyahısını dəyişin.
"""

import tkinter as tk
import tkinter.font as tkfont
import random
import math
import time

# ==========================================
# ART  (braille  və ya  █ ▀ ▄ blokları)
# ==========================================

ART = [
    "⠀⠀ ⢀⣤⣴⣶⣶⣦⣄⠀⠀⠀ ⠀⠀⠀ ⣠⣴⣶⣶⣦⣤⡀",
    "⠀⢀⣾⡿⠿⠿⣿⣿⣿⣿⣷⣄ ⠀⣠⣾⣿⣿⣿⣿⣿⣿⣿⣷⡀",
    "⢠⣿⣿⠃⣴⣶⠈⣿⣿⣿⣿⣿⣶⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡄",
    "⣼⣿⣿⢀⣿⡇⢰⣿⡿⠛⠛⠛⠻⠟⠛⠛⠟⢁⣤⠈⢉⠙⢻⣿⣧",
    "⣿⣿⡇⢸⣿⠁⣼⡿⢁⣾⣷⠿⣶⡀⣿⡇⠀⣾⠇⣼⡟⣿⡄⢿⣿",
    "⢸⣿⠃⣼⣿⠀⣿⠃⣼⣿⠏⠀⣸⡇⣿⡇⢸⡟⣸⡿⢠⣿⠇⣼⡇",
    "⠀⢿⠀⣿⡇⢸⡿⢀⣿⠿⢀⠀⣿⡇⣿⡇⣿⠃⣿⣇⣼⡿⠀⠛",
    "⠀⠀⢰⣿⠇⠸⠧⠘⣿⠀⡎⢰⣿⠁⣿⣿⡿⢸⣿⠉⢋⠁⣸⡆",
    "⠀⠀⣸⣿⣤⣴⣶⣶⣿⣦⣤⣿⠏⠀⣿⣿⡇⠘⣿⡀⠋⣰⣿⠁",
    "⠀⠈⠻⠿⠉⠉⠁⣠⣄⡉⠉⣁⣴⣆⠙⠿⠃⣀⠙⠿⠿⠟⠁",
    "⠀⠀⠀⠀⠀⠀⠀⠈⠻⣿⣿⣿⣿⣿⣿⣶⠞⠁",
    "⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠻⣿⣿⣿⠟⠁",
    "⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠿⠁",
]

# ==========================================
# SETTINGS
# ==========================================

WIDTH, HEIGHT = 1100, 850
BAR_H = 46
BG = (6, 7, 10)
BG_HEX = "#06070a"

DURATION = 17.0                      # toplanma müddəti (orta tempo)
SPAN = 0.55
FRAME_MS = 16

ART_FILL_W = 0.78                    # şəklin pəncərə eninə nisbəti
ART_FILL_H = 0.58                    # şəklin pəncərə hündürlüyünə nisbəti
CELL_W_K = 1.15                      # simvol xanasının eni  (nöqtə ölçüsünə görə)
CELL_H_K = 1.75                      # simvol xanasının hündürlüyü
SMOOTH_SIGMA = 0.75                  # yumşaltma (böyük = daha yuvarlaq, az detal)
MIN_DENSITY = 0.30                   # bundan zəif kənar xanalar atılır

MOUSE_RADIUS = 110
MOUSE_FORCE = 2.0
SPRING = 0.05
DAMPING = 0.87

SCRAMBLE = "01<>/\\|=+-*#%&@$?:;~^"
DENSE = "#%@&"
FONT_CANDIDATES = ["Cascadia Mono", "Consolas", "DejaVu Sans Mono",
                   "Menlo", "Courier New"]

STEEL = [
    (112, 118, 128),
    (196, 201, 210),
    (246, 248, 252),
    (150, 156, 166),
    (96, 102, 112),
    (112, 118, 128),
]

BRAILLE_BITS = {
    0x01: (0, 0), 0x02: (0, 1), 0x04: (0, 2), 0x40: (0, 3),
    0x08: (1, 0), 0x10: (1, 1), 0x20: (1, 2), 0x80: (1, 3),
}

# ==========================================
# HELPERS
# ==========================================


def gradient(t):
    n = len(STEEL) - 1
    t = (t % 1.0) * n
    i = int(t)
    f = t - i
    a, b = STEEL[i], STEEL[i + 1]
    return (a[0] + (b[0] - a[0]) * f,
            a[1] + (b[1] - a[1]) * f,
            a[2] + (b[2] - a[2]) * f)


def hexcol(r, g, b):
    r = 0 if r < 0 else 255 if r > 255 else int(r)
    g = 0 if g < 0 else 255 if g > 255 else int(g)
    b = 0 if b < 0 else 255 if b > 255 else int(b)
    return f"#{r:02x}{g:02x}{b:02x}"


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def art_to_mask(lines):
    """Braille (2x4) və ya blok (1x2) artı kvadrat nöqtələrdən ibarət xəritəyə çevirir,
    sonra boş kənarları kəsir. Qaytarır: (mask, cols, rows)."""
    is_braille = any(0x2801 <= ord(ch) <= 0x28FF for line in lines for ch in line)
    cw, ch_h = (2, 4) if is_braille else (1, 2)
    ncols = max(len(l) for l in lines) * cw
    nrows = len(lines) * ch_h
    mask = [[0] * ncols for _ in range(nrows)]

    for r, line in enumerate(lines):
        for c, ch in enumerate(line):
            if is_braille:
                code = ord(ch) - 0x2800
                if 0 < code <= 0xFF:
                    for bit, (dx, dy) in BRAILLE_BITS.items():
                        if code & bit:
                            mask[r * 4 + dy][c * 2 + dx] = 1
            else:
                if ch in "█▀":
                    mask[r * 2][c] = 1
                if ch in "█▄":
                    mask[r * 2 + 1][c] = 1

    # boş kənarları kəs, 2 nöqtə boşluq saxla
    ys = [y for y in range(nrows) if any(mask[y])]
    xs = [x for x in range(ncols) if any(mask[y][x] for y in range(nrows))]
    pad = 2
    y0, y1 = max(0, min(ys) - pad), min(nrows, max(ys) + 1 + pad)
    x0, x1 = max(0, min(xs) - pad), min(ncols, max(xs) + 1 + pad)
    cropped = [row[x0:x1] for row in mask[y0:y1]]
    return cropped, x1 - x0, y1 - y0


def smooth_field(mask, cols, rows, u, v, sigma):
    """(u, v) nöqtəsində yumşaldılmış sıxlıq (0..1). u, v nöqtə vahidindədir."""
    iu, iv = int(math.floor(u)), int(math.floor(v))
    num = den = 0.0
    inv = 1.0 / (2 * sigma * sigma)
    for j in range(iv - 2, iv + 4):
        for i in range(iu - 2, iu + 4):
            w = math.exp(-(((i + 0.5 - u) ** 2) + ((j + 0.5 - v) ** 2)) * inv)
            den += w
            if 0 <= i < cols and 0 <= j < rows and mask[j][i]:
                num += w
    return num / den if den else 0.0


class Glyph:
    __slots__ = ("id", "ch", "cur", "sx", "sy", "cx", "cy", "tx", "ty", "delay",
                 "phase", "tone", "u", "land", "rim", "state", "ox", "oy",
                 "vx", "vy", "dirty")


# ==========================================
# APPLICATION
# ==========================================


class GlyphArt:
    def __init__(self, root):
        self.root = root
        root.title("Glyph Art")
        root.configure(bg=BG_HEX)
        root.resizable(False, False)

        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{WIDTH}x{HEIGHT}+{max(0, (sw - WIDTH) // 2)}+"
                      f"{max(0, (sh - HEIGHT) // 2 - 20)}")

        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT,
                                bg=BG_HEX, highlightthickness=0)
        self.canvas.pack()

        root.bind("<Escape>", lambda e: root.destroy())
        root.bind("<r>", lambda e: self.restart())
        root.bind("<R>", lambda e: self.restart())
        root.bind("<space>", lambda e: self.toggle_pause())
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", lambda e: setattr(self, "mouse_on", False))

        # şrift seçimi (mövcud olan ilk mono şrift)
        families = set(tkfont.families(root))
        family = next((f for f in FONT_CANDIDATES if f in families), "Courier")

        self.mask, self.mcols, self.mrows = art_to_mask(ART)
        self.ps = min(WIDTH * ART_FILL_W / self.mcols,
                      HEIGHT * ART_FILL_H / self.mrows)
        self.cell_w = self.ps * CELL_W_K
        self.cell_h = self.ps * CELL_H_K
        px = int(max(8, min(self.cell_w / 0.58, self.cell_h * 1.0)))
        self.font = (family, -px)

        self.art_w = self.ps * self.mcols
        self.art_h = self.ps * self.mrows
        self.origin_x = (WIDTH - self.art_w) / 2
        self.origin_y = (HEIGHT - self.art_h) / 2 - 8
        self.art_cx = WIDTH / 2
        self.art_cy = self.origin_y + self.art_h / 2

        self.mx = self.my = -9999
        self.mouse_on = False
        self.paused = False
        self.frame = 0
        self.clock = 0.0
        self.last = time.perf_counter()

        self.build_scene()

        root.lift()
        root.attributes("-topmost", True)
        root.after(400, lambda: root.attributes("-topmost", False))
        root.focus_force()

        self.tick()

    # ---------------- glyph layout ----------------

    def layout_glyphs(self):
        """Yumşaldılmış sıxlığa görə hər xana üçün simvol seçir."""
        cells = []
        ncols = int(self.art_w // self.cell_w) + 1
        nrows = int(self.art_h // self.cell_h) + 1
        gx0 = self.art_cx - ncols * self.cell_w / 2
        gy0 = self.art_cy - nrows * self.cell_h / 2

        for gy in range(nrows):
            for gx in range(ncols):
                x = gx0 + (gx + 0.5) * self.cell_w
                y = gy0 + (gy + 0.5) * self.cell_h
                u = (x - self.origin_x) / self.ps
                v = (y - self.origin_y) / self.ps
                d = smooth_field(self.mask, self.mcols, self.mrows, u, v,
                                 SMOOTH_SIGMA)
                if d < MIN_DENSITY:
                    continue

                if d < 0.40:
                    ch = "·"
                elif d < 0.52:
                    ch = ":"
                elif d < 0.66:
                    ch = "+"
                elif d < 0.82:
                    ch = "*"
                else:
                    ch = random.choice(DENSE)

                rim = 1 - clamp((d - 0.30) / 0.5)   # kənarda 1, içəridə 0
                cells.append((x, y, ch, rim,
                              clamp(u / self.mcols), clamp(v / self.mrows)))
        return cells

    # ---------------- scene ----------------

    def build_scene(self):
        c = self.canvas
        c.delete("all")
        c.configure(bg=BG_HEX)
        self.beam, self.aura, self.fog = [], [], []
        self.ash, self.rain = [], []
        self.particles, self.sparkles = [], []

        self.flash = 0.0
        self.next_flash = DURATION * 0.8 + random.uniform(1, 4)
        self.flash_queue = []

        top = BAR_H + 10
        bot = HEIGHT - BAR_H
        for scale in (1.0, 0.72, 0.46):
            half_top = 330 * scale
            half_bot = 46 * scale
            item = c.create_polygon(
                self.art_cx - half_bot, bot, self.art_cx + half_bot, bot,
                self.art_cx + half_top, top, self.art_cx - half_top, top,
                fill=BG_HEX, outline="")
            self.beam.append(item)

        for radius in (400, 310, 225):
            item = c.create_oval(self.art_cx - radius, self.art_cy - radius,
                                 self.art_cx + radius, self.art_cy + radius,
                                 fill=BG_HEX, outline="")
            self.aura.append(item)

        for _ in range(8):
            w = random.uniform(300, 520)
            h = random.uniform(60, 110)
            x = random.uniform(-100, WIDTH)
            y = random.uniform(HEIGHT * 0.55, HEIGHT - BAR_H - 10)
            item = c.create_oval(x, y, x + w, y + h, fill=BG_HEX, outline="")
            self.fog.append({"id": item, "x": x, "y": y, "w": w, "h": h,
                             "vx": random.uniform(0.08, 0.25) * random.choice([-1, 1])})

        for _ in range(70):
            x, y = random.uniform(0, WIDTH), random.uniform(0, HEIGHT)
            s = random.choice([1.2, 1.6, 2.0])
            item = c.create_oval(x, y, x + s, y + s, fill=BG_HEX, outline="")
            self.ash.append({"id": item, "x": x, "y": y, "s": s,
                             "phase": random.uniform(0, math.tau),
                             "speed": random.uniform(0.08, 0.3)})

        for _ in range(70):
            item = c.create_line(0, 0, 0, 0, fill=BG_HEX, width=1)
            self.rain.append({"id": item,
                              "x": random.uniform(0, WIDTH + 100),
                              "y": random.uniform(0, HEIGHT),
                              "len": random.uniform(10, 22),
                              "speed": random.uniform(5.5, 9.5)})

        # simvol hissəcikləri
        for (tx, ty, ch, rim, nx, ny) in self.layout_glyphs():
            p = Glyph()
            p.tx, p.ty, p.ch, p.rim = tx, ty, ch, rim

            ang = random.uniform(0, math.tau)
            dist = random.uniform(260, 560)
            p.sx = clamp(self.art_cx + math.cos(ang) * dist, 15, WIDTH - 15)
            p.sy = clamp(self.art_cy + math.sin(ang) * dist * 0.8,
                         BAR_H + 10, HEIGHT - BAR_H - 10)

            mx_, my_ = (p.sx + tx) / 2, (p.sy + ty) / 2
            vx, vy = tx - p.sx, ty - p.sy
            ln = math.hypot(vx, vy) or 1
            off = random.uniform(-1, 1) * random.uniform(80, 280)
            p.cx = mx_ + (-vy / ln) * off
            p.cy = my_ + (vx / ln) * off

            p.delay = 0.45 * (0.65 * random.random() + 0.35 * abs(nx - 0.5) * 2)
            p.land = (p.delay + SPAN) * DURATION
            p.phase = random.uniform(0, math.tau)
            p.tone = random.uniform(0.0, 0.3)
            p.u = 0.55 * nx + 0.45 * ny
            p.state = 0
            p.ox = p.oy = p.vx = p.vy = 0.0
            p.dirty = False
            p.cur = random.choice(SCRAMBLE)
            p.id = c.create_text(p.sx, p.sy, text=p.cur, font=self.font,
                                 fill="#23262c", anchor="center")
            self.particles.append(p)

        for _ in range(12):
            lines = [c.create_line(-9, -9, -9, -9, fill=BG_HEX, width=1)
                     for _ in range(4)]
            self.sparkles.append({"lines": lines, "x": 0, "y": 0,
                                  "born": -99.0, "life": 1.4, "size": 8})

        c.create_rectangle(0, 0, WIDTH, BAR_H, fill="#020203", outline="")
        c.create_rectangle(0, HEIGHT - BAR_H, WIDTH, HEIGHT, fill="#020203", outline="")
        c.create_line(0, BAR_H, WIDTH, BAR_H, fill="#14161b")
        c.create_line(0, HEIGHT - BAR_H, WIDTH, HEIGHT - BAR_H, fill="#14161b")
        self.progress = c.create_line(0, HEIGHT - BAR_H, 0, HEIGHT - BAR_H,
                                      fill="#9aa0ab", width=2)
        c.create_text(
            WIDTH / 2, HEIGHT - BAR_H / 2,
            text="ESC  çıxış     ·     R  yenidən     ·     SPACE  pauza",
            fill="#3a3e48", font=(self.font[0], 10))

    # ---------------- input ----------------

    def on_motion(self, e):
        self.mx, self.my = e.x, e.y
        self.mouse_on = True

    def toggle_pause(self):
        self.paused = not self.paused

    def restart(self):
        self.clock = 0.0
        self.frame = 0
        self.build_scene()

    # ---------------- lightning ----------------

    def update_flash(self, t, dt):
        if t >= self.next_flash:
            self.flash = 1.0
            self.flash_queue = [(t + random.uniform(0.15, 0.28), 0.7)]
            self.next_flash = t + random.uniform(9.0, 15.0)
        for item in list(self.flash_queue):
            if t >= item[0]:
                self.flash = max(self.flash, item[1])
                self.flash_queue.remove(item)
        self.flash *= math.exp(-dt * 6.5)
        if self.flash < 0.01:
            self.flash = 0.0

    # ---------------- background ----------------

    def update_background(self, t, dt):
        c = self.canvas
        f = self.frame
        ramp = clamp(t / DURATION)
        fl = self.flash
        k60 = dt * 60

        if f % 2 == 0 or fl > 0:
            c.configure(bg=hexcol(BG[0] + 20 * fl, BG[1] + 22 * fl, BG[2] + 28 * fl))

        if f % 3 == 0 or fl > 0:
            for item, k in zip(self.beam, (10, 15, 22)):
                kk = k * (0.25 + 0.75 * ramp) + 34 * fl
                c.itemconfig(item, fill=hexcol(BG[0] + kk * 0.92, BG[1] + kk,
                                               BG[2] + kk * 1.15))
            for item, k in zip(self.aura, (0.06, 0.09, 0.13)):
                k = k * (0.2 + 0.8 * ramp) * (0.9 + 0.1 * math.sin(t * 0.8)) + 0.12 * fl
                c.itemconfig(item, fill=hexcol(BG[0] + 118 * k, BG[1] + 128 * k,
                                               BG[2] + 146 * k))
            for fg in self.fog:
                k = 0.045 + 0.1 * fl
                c.itemconfig(fg["id"], fill=hexcol(BG[0] + 120 * k, BG[1] + 128 * k,
                                                   BG[2] + 142 * k))

        for fg in self.fog:
            fg["x"] += fg["vx"] * k60
            if fg["x"] > WIDTH:
                fg["x"] = -fg["w"]
            elif fg["x"] < -fg["w"]:
                fg["x"] = WIDTH
            c.coords(fg["id"], fg["x"], fg["y"], fg["x"] + fg["w"], fg["y"] + fg["h"])

        for a in self.ash:
            a["y"] -= a["speed"] * k60
            a["x"] += math.sin(t * 0.7 + a["phase"]) * 0.25
            if a["y"] < BAR_H:
                a["y"], a["x"] = HEIGHT - BAR_H, random.uniform(0, WIDTH)
            c.coords(a["id"], a["x"], a["y"], a["x"] + a["s"], a["y"] + a["s"])
            if f % 3 == 0:
                tw = (math.sin(t * 1.1 + a["phase"]) + 1) / 2
                k = (0.10 + 0.30 * tw) * (0.4 + 0.6 * ramp) + 0.4 * fl
                c.itemconfig(a["id"], fill=hexcol(BG[0] + 150 * k, BG[1] + 156 * k,
                                                  BG[2] + 168 * k))

        rain_k = clamp(t / 4.0)
        for r in self.rain:
            r["y"] += r["speed"] * k60
            r["x"] -= r["speed"] * 0.22 * k60
            if r["y"] > HEIGHT - BAR_H:
                r["y"] = BAR_H - r["len"]
                r["x"] = random.uniform(0, WIDTH + 100)
            c.coords(r["id"], r["x"], r["y"], r["x"] - r["len"] * 0.22, r["y"] + r["len"])
            if f % 3 == 0:
                k = 0.14 * rain_k + 0.55 * fl
                c.itemconfig(r["id"], fill=hexcol(BG[0] + 150 * k, BG[1] + 158 * k,
                                                  BG[2] + 175 * k))

        c.coords(self.progress, 0, HEIGHT - BAR_H, WIDTH * ramp, HEIGHT - BAR_H)

    # ---------------- glints ----------------

    def update_sparkles(self, t):
        c = self.canvas
        for sp in self.sparkles:
            age = t - sp["born"]
            if age > sp["life"]:
                landed = [p for p in self.particles
                          if p.land < t - 0.8 and p.rim > 0.4]
                if landed and random.random() < 0.85:
                    p = random.choice(landed)
                    sp["x"], sp["y"] = p.tx, p.ty
                    sp["born"] = t + random.uniform(0.0, 2.2)
                    sp["life"] = random.uniform(1.0, 1.7)
                    sp["size"] = random.uniform(7, 13)
                else:
                    sp["born"] = t + 0.6
                    sp["life"] = 0.01
                for ln in sp["lines"]:
                    c.coords(ln, -9, -9, -9, -9)
                continue
            if age < 0:
                continue
            ph = age / sp["life"]
            k = math.sin(ph * math.pi)
            s = sp["size"] * k
            d = s * 0.5
            x, y = sp["x"], sp["y"]
            a, b, c1, c2 = sp["lines"]
            c.coords(a, x - s, y, x + s, y)
            c.coords(b, x, y - s, x, y + s)
            c.coords(c1, x - d, y - d, x + d, y + d)
            c.coords(c2, x - d, y + d, x + d, y - d)
            col = hexcol(BG[0] + (236 - BG[0]) * k, BG[1] + (241 - BG[1]) * k,
                         BG[2] + (255 - BG[2]) * k)
            for ln in sp["lines"]:
                c.itemconfig(ln, fill=col)

    # ---------------- glyph particles ----------------

    def update_particles(self, t):
        c = self.canvas
        f = self.frame
        prog = t / DURATION
        done_t = t - DURATION
        fl = self.flash

        sweep = None
        if done_t > 1.0:
            sweep = ((done_t - 1.0) % 9.0) / 9.0 * 1.6 - 0.3

        for i, p in enumerate(self.particles):
            k = clamp((prog - p.delay) / SPAN)
            e = smoother(k)
            since = t - p.land

            if k < 1:
                E = e + 0.06 * math.sin(clamp((k - 0.72) / 0.28) * math.pi)
                inv = 1 - E
                x = inv * inv * p.sx + 2 * inv * E * p.cx + E * E * p.tx
                y = inv * inv * p.sy + 2 * inv * E * p.cy + E * E * p.ty
                amp = 8 * (1 - e)
                x += math.sin(t * 1.4 + p.phase) * amp
                y += math.cos(t * 1.2 + p.phase) * amp
                c.coords(p.id, x, y)
                if (i + f) % 9 == 0:                 # uçuşda simvol dəyişir
                    p.cur = random.choice(SCRAMBLE)
                    c.itemconfig(p.id, text=p.cur)
            else:
                if self.mouse_on:
                    dx = p.tx + p.ox - self.mx
                    dy = p.ty + p.oy - self.my
                    d2 = dx * dx + dy * dy
                    if 1 < d2 < MOUSE_RADIUS * MOUSE_RADIUS:
                        d = math.sqrt(d2)
                        fo = (1 - d / MOUSE_RADIUS) * MOUSE_FORCE
                        p.vx += dx / d * fo
                        p.vy += dy / d * fo

                moving = (abs(p.ox) + abs(p.oy) + abs(p.vx) + abs(p.vy)) > 0.03
                if moving:
                    p.vx = (p.vx - p.ox * SPRING) * DAMPING
                    p.vy = (p.vy - p.oy * SPRING) * DAMPING
                    p.ox += p.vx
                    p.oy += p.vy
                    c.coords(p.id, p.tx + p.ox, p.ty + p.oy)
                    p.dirty = True
                elif p.dirty:
                    p.ox = p.oy = p.vx = p.vy = 0.0
                    c.coords(p.id, p.tx, p.ty)
                    p.dirty = False
                elif p.state == 0:
                    c.coords(p.id, p.tx, p.ty)

                # kilidlənmə: qısa titrəmədən sonra doğru simvol
                if since < 0.5:
                    p.state = 1
                    if (i + f) % 3 == 0:
                        p.cur = random.choice(SCRAMBLE)
                        c.itemconfig(p.id, text=p.cur)
                elif p.state != 2:
                    p.state = 2
                    p.cur = p.ch
                    c.itemconfig(p.id, text=p.ch)

            # ---------- rəng ----------
            if (i + f) % 4 != 0 and fl == 0:
                continue
            if fl > 0 and (i + f) % 2 != 0:
                continue

            r, g, b = gradient(p.tone + p.u * 0.3 + t * 0.012)

            if k < 1:
                bright = 0.22 + 0.5 * e
                white = 0.0
            else:
                bright = 0.60 + 0.40 * p.rim + 0.08 * math.sin(t * 1.1 + p.phase)
                white = 0.55 * p.rim
                if 0 <= since < 1.4:
                    white = max(white, 0.85 * (1 - since / 1.4) ** 2)
                if sweep is not None:
                    band = math.exp(-((p.u - sweep) / 0.07) ** 2)
                    white = max(white, 0.7 * band)
                    bright += 0.2 * band

            white = max(white, 0.7 * fl * (1 if k >= 1 else 0.4))

            cr = r * bright + (255 - r * bright) * white
            cg = g * bright + (255 - g * bright) * white
            cb = b * bright + (255 - b * bright) * white
            c.itemconfig(p.id, fill=hexcol(cr, cg, cb))

    # ---------------- main loop ----------------

    def tick(self):
        now = time.perf_counter()
        dt = min(0.05, now - self.last)
        self.last = now

        if not self.paused:
            self.clock += dt
            self.frame += 1
            self.update_flash(self.clock, dt)
            self.update_background(self.clock, dt)
            self.update_particles(self.clock)
            self.update_sparkles(self.clock)

        self.root.after(FRAME_MS, self.tick)


# ==========================================
# LAUNCH
# ==========================================

if __name__ == "__main__":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    GlyphArt(root)
    root.mainloop()