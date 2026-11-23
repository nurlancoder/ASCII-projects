"""
BATMAN - CINEMATIC PIXEL PARTICLE ART  (qara / boz / ağ)
Run:  python particle_art_batman.py
ESC = çıxış   R = yenidən   SPACE = pauza   (siçan = pikselləri itələyir)
"""

import tkinter as tk
import random
import math
import time

# ==========================================
# ART (yarım-blok simvolları -> piksel nöqtələri)
#   █ = tam    ▀ = yuxarı yarı    ▄ = aşağı yarı    ░ = boş
# ==========================================

ART = [
    "░░░░░░▄▄▄█▀▀▀▀▀▀▀▀▀▀█▄▄▄░░░░░░",
    "░░▄▄█▀█▄▄▀░░░█▄▄█░░░▀▄▄█▀█▄▄░░",
    "░██░▄████░░░░████░░░░████▄░██░",
    "██░████████████████████████░██",
    "█▄░████████████████████████░▄█",
    "▀█▄▀███▀▀▀█▀▀████▀▀█▀▀▀███▀▄█▀",
    "░▀█▄▄▀█░░░░░░░▀▀░░░░░░░█▀▄▄█▀░",
    "░░░░▀▀█▄▄▄░░░░░░░░░░▄▄▄█▀▀░░░░",
    "░░░░░░░░░▀▀▀▀▀▀▀▀▀▀▀▀░░░░░░░░░",
]

# ==========================================
# SETTINGS
# ==========================================

WIDTH, HEIGHT = 1100, 850
BAR_H = 46                           # kinematik qara zolaqlar
BG = (6, 7, 10)
BG_HEX = "#06070a"

DURATION = 17.0                      # toplanma müddəti (orta tempo)
SPAN = 0.55
FRAME_MS = 16
SUB = 2                              # hər pikseli SUB x SUB nöqtəyə böl (incə detal)

MOUSE_RADIUS = 110
MOUSE_FORCE = 2.0
SPRING = 0.05
DAMPING = 0.87

# polad-boz-ağ palitra
STEEL = [
    (112, 118, 128),
    (196, 201, 210),
    (246, 248, 252),
    (150, 156, 166),
    (96, 102, 112),
    (112, 118, 128),
]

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


def blocks_to_pixels(lines):
    """█ ▀ ▄ simvollarını (x, y) piksel koordinatlarına çevirir (hər simvol 1x2)."""
    px = []
    for row, line in enumerate(lines):
        for col, ch in enumerate(line):
            if ch == "█":
                px += [(col, row * 2), (col, row * 2 + 1)]
            elif ch == "▀":
                px.append((col, row * 2))
            elif ch == "▄":
                px.append((col, row * 2 + 1))
    return px


class Particle:
    __slots__ = ("core", "sx", "sy", "cx", "cy", "tx", "ty", "delay", "phase",
                 "tone", "u", "land", "ox", "oy", "vx", "vy", "dirty")


# ==========================================
# APPLICATION
# ==========================================


class BatArt:
    def __init__(self, root):
        self.root = root
        root.title("Gotham")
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

        pixels = blocks_to_pixels(ART)
        # hər pikseli SUB x SUB kiçik nöqtəyə bölürük
        self.dots = []
        for (x, y) in pixels:
            for a in range(SUB):
                for b in range(SUB):
                    self.dots.append((x * SUB + a, y * SUB + b))

        xs = [d[0] for d in self.dots]
        ys = [d[1] for d in self.dots]
        self.min_x, self.max_x = min(xs), max(xs)
        self.min_y, self.max_y = min(ys), max(ys)
        dots_w = self.max_x - self.min_x + 1
        dots_h = self.max_y - self.min_y + 1

        self.cell = min(WIDTH * 0.70 / dots_w, HEIGHT * 0.46 / dots_h)
        self.r0 = self.cell * 0.43          # nöqtənin yarı-ölçüsü (kvadrat)
        self.art_w = dots_w * self.cell
        self.art_h = dots_h * self.cell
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

        # işıq dəstəsi (Bat-Signal kimi, çox zərif)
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

        # arxa aura
        for radius in (400, 310, 225):
            item = c.create_oval(self.art_cx - radius, self.art_cy - radius,
                                 self.art_cx + radius, self.art_cy + radius,
                                 fill=BG_HEX, outline="")
            self.aura.append(item)

        # duman
        for _ in range(8):
            w = random.uniform(300, 520)
            h = random.uniform(60, 110)
            x = random.uniform(-100, WIDTH)
            y = random.uniform(HEIGHT * 0.55, HEIGHT - BAR_H - 10)
            item = c.create_oval(x, y, x + w, y + h, fill=BG_HEX, outline="")
            self.fog.append({"id": item, "x": x, "y": y, "w": w, "h": h,
                             "vx": random.uniform(0.08, 0.25) * random.choice([-1, 1])})

        # kül / toz
        for _ in range(70):
            x, y = random.uniform(0, WIDTH), random.uniform(0, HEIGHT)
            s = random.choice([1.2, 1.6, 2.0])
            item = c.create_oval(x, y, x + s, y + s, fill=BG_HEX, outline="")
            self.ash.append({"id": item, "x": x, "y": y, "s": s,
                             "phase": random.uniform(0, math.tau),
                             "speed": random.uniform(0.08, 0.3)})

        # yağış
        for _ in range(70):
            item = c.create_line(0, 0, 0, 0, fill=BG_HEX, width=1)
            self.rain.append({"id": item,
                              "x": random.uniform(0, WIDTH + 100),
                              "y": random.uniform(0, HEIGHT),
                              "len": random.uniform(10, 22),
                              "speed": random.uniform(5.5, 9.5)})

        # hissəciklər
        w = max(1, self.max_x - self.min_x)
        h = max(1, self.max_y - self.min_y)
        for (dx, dy) in self.dots:
            p = Particle()
            p.tx = self.origin_x + (dx - self.min_x + 0.5) * self.cell
            p.ty = self.origin_y + (dy - self.min_y + 0.5) * self.cell

            ang = random.uniform(0, math.tau)
            dist = random.uniform(260, 560)
            p.sx = clamp(self.art_cx + math.cos(ang) * dist, 15, WIDTH - 15)
            p.sy = clamp(self.art_cy + math.sin(ang) * dist * 0.8,
                         BAR_H + 10, HEIGHT - BAR_H - 10)

            mx_, my_ = (p.sx + p.tx) / 2, (p.sy + p.ty) / 2
            vx, vy = p.tx - p.sx, p.ty - p.sy
            ln = math.hypot(vx, vy) or 1
            off = random.uniform(-1, 1) * random.uniform(80, 280)
            p.cx = mx_ + (-vy / ln) * off
            p.cy = my_ + (vx / ln) * off

            ny = (dy - self.min_y) / h
            nx = (dx - self.min_x) / w
            p.delay = 0.45 * (0.65 * random.random() + 0.35 * abs(nx - 0.5) * 2)
            p.land = (p.delay + SPAN) * DURATION
            p.phase = random.uniform(0, math.tau)
            p.tone = random.uniform(0.0, 0.35)          # metal tekstura üçün
            p.u = 0.55 * nx + 0.45 * ny                 # diaqonal parıltı koordinatı
            p.ox = p.oy = p.vx = p.vy = 0.0
            p.dirty = False
            p.core = c.create_rectangle(p.sx, p.sy, p.sx + 2, p.sy + 2,
                                        fill="#2a2d33", outline="")
            self.particles.append(p)

        # parıltılar (cold-white glint)
        for _ in range(12):
            lines = [c.create_line(-9, -9, -9, -9, fill=BG_HEX, width=1)
                     for _ in range(4)]
            self.sparkles.append({"lines": lines, "x": 0, "y": 0,
                                  "born": -99.0, "life": 1.4, "size": 8})

        # kinematik zolaqlar
        c.create_rectangle(0, 0, WIDTH, BAR_H, fill="#020203", outline="")
        c.create_rectangle(0, HEIGHT - BAR_H, WIDTH, HEIGHT, fill="#020203", outline="")
        c.create_line(0, BAR_H, WIDTH, BAR_H, fill="#14161b")
        self.progress_base = c.create_line(0, HEIGHT - BAR_H, WIDTH, HEIGHT - BAR_H,
                                           fill="#14161b")
        self.progress = c.create_line(0, HEIGHT - BAR_H, 0, HEIGHT - BAR_H,
                                      fill="#9aa0ab", width=2)
        self.hint = c.create_text(
            WIDTH / 2, HEIGHT - BAR_H / 2,
            text="ESC  çıxış     ·     R  yenidən     ·     SPACE  pauza",
            fill="#3a3e48", font=("Consolas", 10))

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
        sc = self.cell / 9.0
        for sp in self.sparkles:
            age = t - sp["born"]
            if age > sp["life"]:
                landed = [p for p in self.particles if p.land < t - 0.5]
                if landed and random.random() < 0.85:
                    p = random.choice(landed)
                    sp["x"], sp["y"] = p.tx, p.ty
                    sp["born"] = t + random.uniform(0.0, 2.2)
                    sp["life"] = random.uniform(1.0, 1.7)
                    sp["size"] = random.uniform(6, 12) * sc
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

    # ---------------- particles ----------------

    def update_particles(self, t):
        c = self.canvas
        f = self.frame
        prog = t / DURATION
        done_t = t - DURATION
        fl = self.flash
        r0 = self.r0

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
                rc = r0 * (0.35 + 0.65 * e)
                c.coords(p.core, x - rc, y - rc, x + rc, y + rc)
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
                popping = since < 0.6

                if moving or popping:
                    if moving:
                        p.vx = (p.vx - p.ox * SPRING) * DAMPING
                        p.vy = (p.vy - p.oy * SPRING) * DAMPING
                        p.ox += p.vx
                        p.oy += p.vy
                    x, y = p.tx + p.ox, p.ty + p.oy
                    pop = 1 + 0.55 * math.sin(clamp(since / 0.6) * math.pi) if popping else 1
                    rc = r0 * pop
                    c.coords(p.core, x - rc, y - rc, x + rc, y + rc)
                    p.dirty = True
                elif p.dirty:
                    p.ox = p.oy = p.vx = p.vy = 0.0
                    c.coords(p.core, p.tx - r0, p.ty - r0, p.tx + r0, p.ty + r0)
                    p.dirty = False

            # ---------- rəng ----------
            if (i + f) % 3 != 0 and fl == 0:
                continue
            if fl > 0 and (i + f) % 2 != 0:
                continue

            r, g, b = gradient(p.tone + p.u * 0.35 + t * 0.012)

            if k < 1:
                bright = 0.22 + 0.55 * e
                white = 0.0
            else:
                bright = 0.82 + 0.10 * math.sin(t * 1.1 + p.phase)
                white = 0.0
                if 0 <= since < 1.4:
                    f2 = (1 - since / 1.4) ** 2
                    white = 0.8 * f2
                if sweep is not None:
                    band = math.exp(-((p.u - sweep) / 0.07) ** 2)
                    white = max(white, 0.65 * band)
                    bright += 0.15 * band

            white = max(white, 0.7 * fl * (1 if k >= 1 else 0.4))

            cr = r * bright + (255 - r * bright) * white
            cg = g * bright + (255 - g * bright) * white
            cb = b * bright + (255 - b * bright) * white
            c.itemconfig(p.core, fill=hexcol(cr, cg, cb))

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
    BatArt(root)
    root.mainloop()