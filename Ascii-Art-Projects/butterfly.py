"""
BUTTERFLY - CUTE PIXEL PARTICLE ART
Run:  python particle_art_butterfly.py
ESC = çıxış   R = yenidən   SPACE = pauza   (siçan = nöqtələri yumşaq itələyir)
"""

import tkinter as tk
import random
import math
import time

# ==========================================
# ART (braille -> incə yuvarlaq nöqtələr)
# ==========================================

ART = [
    "⣠⣤⣤⡤⠤⢤⣤⣀⡀⠀⠐⠒⡄⠀⡠⠒⠀⠀⢀⣀⣤⠤⠤⣤⣤⣤⡄",
    "⠈⠻⣿⡤⠤⡏⠀⠉⠙⠲⣄⠀⢰⢠⠃⢀⡤⠞⠋⠉⠈⢹⠤⢼⣿⠏⠀",
    "⠀⠀⠘⣿⡅⠓⢒⡤⠤⠀⡈⠱⣄⣼⡴⠋⡀⠀⠤⢤⡒⠓⢬⣿⠃⠀⠀",
    "⠀⠀⠀⠹⣿⣯⣐⢷⣀⣀⢤⡥⢾⣿⠷⢥⠤⣀⣀⣞⣢⣽⡿⠃⠀⠀⠀",
    "⠀⠀⠀⠀⠈⢙⣿⠝⠀⢁⠔⡨⡺⡿⡕⢔⠀⡈⠐⠹⣟⠋⠀⠀⠀⠀⠀",
    "⠀⠀⠀⠀⠀⢼⣟⢦⢶⢅⠜⢰⠃⠀⢹⡌⢢⣸⠦⠴⣿⡇⠀⠀⠀⠀⠀",
    "⠀⠀⠀⠀⠀⠘⣿⣇⡬⡌⢀⡟⠀⠀⠀⢷⠀⣧⢧⣵⣿⠂⠀⠀⠀⠀⠀",
    "⠀⠀⠀⠀⠀⠀⠈⢻⠛⠋⠉⠀⠀⠀⠀⠈⠉⠙⢻⡏⠀⠀⠀⠀⠀⠀⠀",
    "⠀⠀⠀⠀⠀⠀⢰⡿⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣿⠄⠀",
]

# ==========================================
# SETTINGS
# ==========================================

WIDTH, HEIGHT = 1100, 850
BG = (9, 7, 22)                      # dərin gecə-bənövşəyi
BG_HEX = "#090716"

DURATION = 17.0                      # toplanma müddəti (orta tempo)
SPAN = 0.55
FRAME_MS = 16

FLUTTER = 0.045                      # qanadların yavaş çırpınması
BOB = 5.0                            # yumşaq yuxarı-aşağı süzülmə

MOUSE_RADIUS = 120
MOUSE_FORCE = 2.2
SPRING = 0.05
DAMPING = 0.87

# cute pastel palitra: pink - lavender - sky - mint - peach
COLORS = [
    (255, 140, 200),
    (190, 150, 255),
    (130, 190, 255),
    (130, 240, 220),
    (255, 205, 160),
    (255, 140, 200),
]

BRAILLE_BITS = {
    0x01: (0, 0), 0x02: (0, 1), 0x04: (0, 2), 0x40: (0, 3),
    0x08: (1, 0), 0x10: (1, 1), 0x20: (1, 2), 0x80: (1, 3),
}

# ==========================================
# HELPERS
# ==========================================


def gradient(t):
    n = len(COLORS) - 1
    t = (t % 1.0) * n
    i = int(t)
    f = t - i
    a, b = COLORS[i], COLORS[i + 1]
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


def braille_to_dots(lines):
    dots = []
    for row, line in enumerate(lines):
        for col, ch in enumerate(line):
            code = ord(ch) - 0x2800
            if code <= 0 or code > 0xFF:
                continue
            for bit, (dx, dy) in BRAILLE_BITS.items():
                if code & bit:
                    dots.append((col * 2 + dx, row * 4 + dy))
    return dots


class Particle:
    __slots__ = ("core", "halo", "sx", "sy", "cx", "cy", "tx", "ty", "delay",
                 "phase", "hue", "land", "ox", "oy", "vx", "vy", "dirty")


# ==========================================
# APPLICATION
# ==========================================


class ButterflyArt:
    def __init__(self, root):
        self.root = root
        root.title("Butterfly")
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

        self.dots = braille_to_dots(ART)
        xs = [d[0] for d in self.dots]
        ys = [d[1] for d in self.dots]
        self.min_x, self.max_x = min(xs), max(xs)
        self.min_y, self.max_y = min(ys), max(ys)
        dots_w = max(1, self.max_x - self.min_x)
        dots_h = max(1, self.max_y - self.min_y)

        # şəkil pəncərəyə avtomatik uyğunlaşır
        self.step = min(WIDTH * 0.66 / dots_w, HEIGHT * 0.55 / dots_h)
        self.rc0 = self.step * 0.26
        self.rh0 = self.step * 0.75

        art_w = dots_w * self.step
        self.art_h = dots_h * self.step
        self.origin_x = (WIDTH - art_w) / 2
        self.origin_y = (HEIGHT - self.art_h) / 2 - 10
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

    # ---------------- scene ----------------

    def build_scene(self):
        c = self.canvas
        c.delete("all")
        self.aura, self.stars, self.bokeh = [], [], []
        self.particles, self.sparkles = [], []

        for radius in (360, 275, 195):
            item = c.create_oval(self.art_cx - radius, self.art_cy - radius,
                                 self.art_cx + radius, self.art_cy + radius,
                                 fill=BG_HEX, outline="")
            self.aura.append(item)

        for _ in range(13):
            r = random.uniform(22, 70)
            x = random.uniform(0, WIDTH)
            y = random.uniform(0, HEIGHT)
            tint = random.choice(COLORS)
            k = random.uniform(0.045, 0.085)
            col = hexcol(BG[0] + tint[0] * k, BG[1] + tint[1] * k,
                         BG[2] + tint[2] * k)
            item = c.create_oval(x - r, y - r, x + r, y + r,
                                 fill=col, outline="")
            self.bokeh.append({"id": item, "x": x, "y": y, "r": r,
                               "vx": random.uniform(-0.12, 0.12),
                               "vy": random.uniform(-0.18, -0.05)})

        for _ in range(90):
            x, y = random.uniform(0, WIDTH), random.uniform(0, HEIGHT)
            s = random.choice([1.2, 1.6, 2.0, 2.4])
            item = c.create_oval(x, y, x + s, y + s, fill=BG_HEX, outline="")
            self.stars.append({"id": item, "x": x, "y": y, "s": s,
                               "phase": random.uniform(0, math.tau),
                               "speed": random.uniform(0.05, 0.22)})

        w = max(1, self.max_x - self.min_x)
        h = max(1, self.max_y - self.min_y)
        mid_x = (self.max_x + self.min_x) / 2
        for (dx, dy) in self.dots:
            p = Particle()
            p.tx = self.origin_x + (dx - self.min_x) * self.step
            p.ty = self.origin_y + (dy - self.min_y) * self.step

            ang = random.uniform(0, math.tau)
            dist = random.uniform(260, 560)
            p.sx = clamp(self.art_cx + math.cos(ang) * dist, 15, WIDTH - 15)
            p.sy = clamp(self.art_cy + math.sin(ang) * dist * 0.85, 15, HEIGHT - 15)

            mx_, my_ = (p.sx + p.tx) / 2, (p.sy + p.ty) / 2
            vx, vy = p.tx - p.sx, p.ty - p.sy
            ln = math.hypot(vx, vy) or 1
            off = random.uniform(-1, 1) * random.uniform(80, 280)
            p.cx = mx_ + (-vy / ln) * off
            p.cy = my_ + (vx / ln) * off

            ny = (dy - self.min_y) / h
            p.delay = 0.45 * (0.65 * random.random() + 0.35 * ny)
            p.land = (p.delay + SPAN) * DURATION
            p.phase = random.uniform(0, math.tau)
            # simmetrik rəng: mərkəzdən qanad uclarına doğru
            p.hue = 0.62 * abs(dx - mid_x) / (w / 2) + 0.38 * ny
            p.ox = p.oy = p.vx = p.vy = 0.0
            p.dirty = False
            p.halo = c.create_oval(p.sx, p.sy, p.sx + 2, p.sy + 2,
                                   fill=BG_HEX, outline="")
            self.particles.append(p)

        for p in self.particles:
            p.core = c.create_oval(p.sx, p.sy, p.sx + 2, p.sy + 2,
                                   fill="#ffd6f0", outline="")

        for _ in range(18):
            lines = [c.create_line(-9, -9, -9, -9, fill=BG_HEX, width=1)
                     for _ in range(4)]
            self.sparkles.append({"lines": lines, "x": 0, "y": 0,
                                  "born": -99.0, "life": 1.4, "size": 8})

        self.progress = c.create_line(0, HEIGHT - 2, 0, HEIGHT - 2,
                                      fill="#ff8cc8", width=2)
        self.hint = c.create_text(
            WIDTH / 2, HEIGHT - 24,
            text="ESC  çıxış     ·     R  yenidən     ·     SPACE  pauza",
            fill="#2a2540", font=("Consolas", 10))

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

    # ---------------- background ----------------

    def update_background(self, t):
        c = self.canvas
        f = self.frame
        ramp = clamp(t / DURATION)

        if f % 3 == 0:
            r, g, b = gradient(t * 0.02)
            for item, k in zip(self.aura, (0.10, 0.075, 0.055)):
                k *= (0.3 + 0.7 * ramp) * (0.88 + 0.12 * math.sin(t * 0.8))
                c.itemconfig(item, fill=hexcol(BG[0] + r * k, BG[1] + g * k,
                                               BG[2] + b * k))

        for o in self.bokeh:
            o["x"] += o["vx"]
            o["y"] += o["vy"]
            if o["y"] < -o["r"]:
                o["y"] = HEIGHT + o["r"]
                o["x"] = random.uniform(0, WIDTH)
            c.coords(o["id"], o["x"] - o["r"], o["y"] - o["r"],
                     o["x"] + o["r"], o["y"] + o["r"])

        for s in self.stars:
            s["y"] -= s["speed"]
            if s["y"] < 0:
                s["y"], s["x"] = HEIGHT, random.uniform(0, WIDTH)
            c.coords(s["id"], s["x"], s["y"], s["x"] + s["s"], s["y"] + s["s"])
            if f % 3 == 0:
                tw = (math.sin(t * 1.2 + s["phase"]) + 1) / 2
                r, g, b = gradient(tw * 0.8)
                k = 0.10 + 0.32 * tw
                c.itemconfig(s["id"], fill=hexcol(BG[0] + r * k, BG[1] + g * k,
                                                  BG[2] + b * k))

        c.coords(self.progress, 0, HEIGHT - 2, WIDTH * ramp, HEIGHT - 2)
        if f % 4 == 0:
            r, g, b = gradient(ramp * 0.8)
            c.itemconfig(self.progress, fill=hexcol(r * 0.75, g * 0.75, b * 0.75))

    # ---------------- sparkles ----------------

    def update_sparkles(self, t):
        c = self.canvas
        sc = self.step / 9.0
        for sp in self.sparkles:
            age = t - sp["born"]
            if age > sp["life"]:
                landed = [p for p in self.particles if p.land < t - 0.5]
                if landed and random.random() < 0.9:
                    p = random.choice(landed)
                    sp["x"] = p.tx + random.uniform(-4, 4)
                    sp["y"] = p.ty + random.uniform(-4, 4)
                    sp["born"] = t + random.uniform(0.0, 1.6)
                    sp["life"] = random.uniform(1.0, 1.8)
                    sp["size"] = random.uniform(5, 10) * sc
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
            d = s * 0.55
            # sparkle də qanad hərəkətini izləsin
            amt = clamp((t - DURATION) / 3.0)
            fx = 1 + FLUTTER * amt * math.sin(t * 1.5)
            x = self.art_cx + (sp["x"] - self.art_cx) * fx
            y = sp["y"] + BOB * amt * math.sin(t * 0.9)
            a, b, c1, c2 = sp["lines"]
            c.coords(a, x - s, y, x + s, y)
            c.coords(b, x, y - s, x, y + s)
            c.coords(c1, x - d, y - d, x + d, y + d)
            c.coords(c2, x - d, y + d, x + d, y - d)
            col = hexcol(BG[0] + (255 - BG[0]) * k, BG[1] + (235 - BG[1]) * k,
                         BG[2] + (250 - BG[2]) * k)
            for ln in sp["lines"]:
                c.itemconfig(ln, fill=col)

    # ---------------- particles ----------------

    def update_particles(self, t):
        c = self.canvas
        f = self.frame
        prog = t / DURATION
        done_t = t - DURATION
        flutter_on = done_t > 0
        amt = clamp(done_t / 3.0) if flutter_on else 0.0
        fx = 1 + FLUTTER * amt * math.sin(t * 1.5)
        by = BOB * amt * math.sin(t * 0.9)
        cx0 = self.art_cx

        scan_y = None
        if done_t > 1.0:
            cyc = ((done_t - 1.0) % 8.0) / 8.0
            scan_y = self.origin_y - 70 + cyc * (self.art_h + 140)
        band_w = 40.0 * self.step / 9.0

        rc0, rh0 = self.rc0, self.rh0

        for i, p in enumerate(self.particles):
            k = clamp((prog - p.delay) / SPAN)
            e = smoother(k)
            since = t - p.land

            if k < 1:
                E = e + 0.07 * math.sin(clamp((k - 0.72) / 0.28) * math.pi)
                inv = 1 - E
                x = inv * inv * p.sx + 2 * inv * E * p.cx + E * E * p.tx
                y = inv * inv * p.sy + 2 * inv * E * p.cy + E * E * p.ty
                amp = 8 * (1 - e)
                x += math.sin(t * 1.4 + p.phase) * amp
                y += math.cos(t * 1.2 + p.phase) * amp
                rc = rc0 * (0.4 + 0.6 * e)
                rh = rh0 * (0.3 + 0.7 * e)
                c.coords(p.core, x - rc, y - rc, x + rc, y + rc)
                c.coords(p.halo, x - rh, y - rh, x + rh, y + rh)
            else:
                bx = cx0 + (p.tx - cx0) * fx
                byy = p.ty + by

                if self.mouse_on:
                    dx = bx + p.ox - self.mx
                    dy = byy + p.oy - self.my
                    d2 = dx * dx + dy * dy
                    if 1 < d2 < MOUSE_RADIUS * MOUSE_RADIUS:
                        d = math.sqrt(d2)
                        fo = (1 - d / MOUSE_RADIUS) * MOUSE_FORCE
                        p.vx += dx / d * fo
                        p.vy += dy / d * fo

                moving = (abs(p.ox) + abs(p.oy) + abs(p.vx) + abs(p.vy)) > 0.03
                popping = since < 0.6

                if moving or popping or flutter_on:
                    if moving:
                        p.vx = (p.vx - p.ox * SPRING) * DAMPING
                        p.vy = (p.vy - p.oy * SPRING) * DAMPING
                        p.ox += p.vx
                        p.oy += p.vy
                    elif p.ox or p.oy:
                        p.ox = p.oy = p.vx = p.vy = 0.0
                    x, y = bx + p.ox, byy + p.oy
                    pop = 1 + 0.6 * math.sin(clamp(since / 0.6) * math.pi) if popping else 1
                    rc, rh = rc0 * pop, rh0 * (1 + (pop - 1) * 0.8)
                    c.coords(p.core, x - rc, y - rc, x + rc, y + rc)
                    c.coords(p.halo, x - rh, y - rh, x + rh, y + rh)
                    p.dirty = True
                elif p.dirty:
                    p.ox = p.oy = p.vx = p.vy = 0.0
                    c.coords(p.core, p.tx - rc0, p.ty - rc0, p.tx + rc0, p.ty + rc0)
                    c.coords(p.halo, p.tx - rh0, p.ty - rh0, p.tx + rh0, p.ty + rh0)
                    p.dirty = False

            # ---------- rəng ----------
            if (i + f) % 3 != 0:
                continue

            r, g, b = gradient(p.hue + t * 0.04)
            r += (255 - r) * 0.28
            g += (255 - g) * 0.28
            b += (255 - b) * 0.28

            if k < 1:
                bright = 0.38 + 0.55 * e
                hk = 0.05 + 0.10 * e
                white = 0.0
            else:
                pulse = math.sin(t * 1.3 + p.phase)
                bright = 0.90 + 0.09 * pulse
                hk = 0.18 + 0.06 * math.sin(t * 1.3 + p.phase + 1.2)
                white = 0.0
                if 0 <= since < 1.4:
                    fl = (1 - since / 1.4) ** 2
                    white = 0.75 * fl
                    hk += 0.28 * fl
                if scan_y is not None:
                    band = math.exp(-((p.ty - scan_y) / band_w) ** 2)
                    white = max(white, 0.55 * band)
                    hk += 0.22 * band

            cr = r * bright + (255 - r * bright) * white
            cg = g * bright + (255 - g * bright) * white
            cb = b * bright + (255 - b * bright) * white
            c.itemconfig(p.core, fill=hexcol(cr, cg, cb))
            c.itemconfig(p.halo, fill=hexcol(BG[0] + (r - BG[0]) * hk,
                                             BG[1] + (g - BG[1]) * hk,
                                             BG[2] + (b - BG[2]) * hk))

    # ---------------- main loop ----------------

    def tick(self):
        now = time.perf_counter()
        dt = min(0.05, now - self.last)
        self.last = now

        if not self.paused:
            self.clock += dt
            self.frame += 1
            self.update_background(self.clock)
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
    ButterflyArt(root)
    root.mainloop()