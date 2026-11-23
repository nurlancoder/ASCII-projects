"""London at night, in pure Python (turtle).

Smooth version: the whole city is drawn ONCE, and only small, cheap layers
(bus, boat, pods, fireworks, birds...) move each frame at a steady 30 FPS.
Close the window to quit.
"""
import math
import random
import time
import turtle
import tkinter as tk

random.seed(21)
sc = turtle.Screen()
sc.setup(1080, 890)
sc.title("London at night")
sc.colormode(255)
sc.bgcolor((4, 6, 20))
sc.tracer(0, 0)

# ------------------------------------------------------------------ palette
GOLD = (255, 200, 110)
WARM = (255, 226, 150)
CREAM = (255, 238, 200)
INK = (12, 15, 36)
FAR = (22, 26, 58)
RED = (196, 30, 42)
HORIZON = -130
TX, EX, EY, ER, SX = -210, 190, 70, 200, 440
FPS = 30
CYC = 560  # length of one animation cycle (frames)


# ------------------------------------------------------------------ helpers
def pen(w=1):
    t = turtle.Turtle()
    t.hideturtle()
    t.penup()
    t.pensize(w)
    return t


def mix(a, b, k):
    return tuple(int(a[j] + (b[j] - a[j]) * k) for j in range(len(a)))


def poly(t, pts, c):
    t.goto(pts[0])
    t.color(c)
    t.begin_fill()
    for p in pts[1:]:
        t.goto(p)
    t.end_fill()


def box(t, x, y, w, h, c):
    poly(t, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], c)


def disc(t, x, y, d, c):
    t.goto(x, y)
    t.dot(max(1, int(round(d))), c)


def line(t, pts, c, w=2):
    t.pensize(w)
    t.color(c)
    t.goto(pts[0])
    t.pendown()
    for p in pts[1:]:
        t.goto(p)
    t.penup()


def skyc(y):
    k = min(max((445 - y) / 575, 0), 1)
    c = mix((4, 6, 20), (34, 30, 88), min(k * 1.6, 1))
    return mix(c, (176, 84, 124), max(0, k - .45) / .55)


def blocked(x, y):
    if abs(x - TX) < 80 and y < 440:
        return True
    if abs(x - SX) < 70 and y < 400:
        return True
    return math.hypot(x - EX, y - EY) < ER + 20


def hexc(c):
    return "#%02x%02x%02x" % tuple(c)


def rect(x, y, w, h):
    return ((x, y), (x + w, y), (x + w, y + h), (x, y + h))


def circ(cx, cy, d, n=16):
    r = d / 2
    return tuple((cx + r * math.cos(math.tau * k / n),
                  cy + r * math.sin(math.tau * k / n)) for k in range(n))


def make_shape(name, parts):
    """Register a compound sprite so it moves with ONE goto() per frame."""
    s = turtle.Shape("compound")
    for pts, c in parts:
        s.addcomponent(pts, hexc(c), hexc(c))
    sc.register_shape(name, s)


def sprite(name):
    t = turtle.Turtle()
    t.penup()
    t.shape(name)
    t.setheading(90)      # heading 90 = shape coords map 1:1 to the screen
    t.goto(3000, 3000)    # parked off-screen
    return t


# dynamic layers (created first, they only hold what is currently moving)
art = pen()
hd = pen()
eye = pen()
lit = pen()
bl = pen()
bc = pen()
tw = pen()
pd = pen()
wv = pen(2)
fw = pen()
bd = pen()
mt = pen()

# ------------------------------------------------------------------ sky
for i in range(96):
    y = 445 - (i + 1) * 6
    box(art, -540, y, 1080, 7, skyc(y + 3))

# stars
STARS = []
while len(STARS) < 70:
    x = random.randint(-530, 530)
    y = random.randint(40, 440)
    if blocked(x, y):
        continue
    s = random.choice([2, 2, 3, 4])
    STARS.append((x, y, s))
    disc(art, x, y, s, mix(skyc(y), CREAM, random.random() * .7 + .3))

# moon with a soft glow
MX, MY = -420, 345
for d, k in ((200, .02), (170, .04), (150, .06), (112, .14)):
    disc(art, MX, MY, d, mix(skyc(MY), CREAM, k))
disc(art, MX, MY, 74, (250, 242, 222))
disc(art, MX + 20, MY + 12, 66, mix(skyc(MY), CREAM, .14))

# ------------------------------------------------------------------ river
for i in range(26):
    c = mix((54, 36, 96), (4, 6, 20), i / 25)
    box(art, -540, HORIZON - 30 - (i + 1) * 12, 1080, 13, c)

# warm reflections of the landmarks in the water
for rx in (TX, EX, SX):
    for i in range(12):
        yy = HORIZON - 36 - i * 14
        half = 26 - i * 1.5 + random.randint(-3, 3)
        line(art, [(rx - half, yy), (rx + half, yy)],
             mix((40, 30, 90), WARM, .55 * (1 - i / 12)), 3)

# ------------------------------------------------------------------ old city
LIGHTS = []
x = -560
while x < 560:
    w = random.randint(34, 70)
    h = random.randint(60, 190)
    box(art, x, HORIZON, w, h, FAR)
    for r in range(h // 24):
        for c in range(w // 16):
            wx = x + 6 + c * 16
            wy = HORIZON + 10 + r * 24
            box(art, wx, wy, 5, 7, (38, 44, 90))
            LIGHTS.append((wx, wy, 5, 7, random.randint(10, 130),
                           random.random() > .5))
    x += w - 4

# parliament
P0, P1 = -540, TX - 62
box(art, P0, HORIZON, P1 - P0, 96, (16, 20, 46))
box(art, P0, HORIZON + 96, P1 - P0, 8, (26, 32, 66))
for x in range(P0 + 14, P1 - 24, 34):
    poly(art, [(x, HORIZON + 104), (x + 22, HORIZON + 104),
               (x + 11, HORIZON + 152)], (16, 20, 46))
    box(art, x + 6, HORIZON + 24, 9, 34, (40, 46, 96))
    on = random.randint(4, 40)
    LIGHTS.append((x + 6, HORIZON + 24, 9, 34, on, True))


# big ben
def clock(t, n):
    cx, cy = TX, 173
    disc(t, cx, cy, 120, GOLD)
    disc(t, cx, cy, 110, (20, 24, 50))
    disc(t, cx, cy, 102, CREAM)
    for k in range(12):
        a = math.tau * k / 12
        mx, my = cx + 41 * math.sin(a), cy + 41 * math.cos(a)
        disc(t, mx, my, 6, (40, 36, 60))
    m = 50 + 10 * min(n / 240, 1)
    am = math.tau * m / 60
    ah = math.tau * (11 + m / 60) / 12
    hx, hy = cx + 28 * math.sin(ah), cy + 28 * math.cos(ah)
    line(t, [(cx, cy), (hx, hy)], (20, 20, 40), 7)
    mx, my = cx + 44 * math.sin(am), cy + 44 * math.cos(am)
    line(t, [(cx, cy), (mx, my)], (20, 20, 40), 4)
    disc(t, cx, cy, 10, (20, 20, 40))


def tower(cx):
    box(art, cx - 62, HORIZON, 124, 22, (20, 25, 54))
    box(art, cx - 52, HORIZON + 22, 104, 190, INK)
    box(art, cx + 40, HORIZON + 22, 12, 190, (24, 30, 64))
    for r in range(3):
        for c in (-30, 16):
            wy = HORIZON + 42 + r * 62
            box(art, cx + c, wy, 14, 38, (40, 46, 96))
            on = random.randint(4, 40)
            LIGHTS.append((cx + c, wy, 14, 38, on, True))
    box(art, cx - 62, 82, 124, 14, (24, 30, 64))
    box(art, cx - 70, 96, 140, 154, INK)
    box(art, cx + 58, 96, 12, 154, (24, 30, 64))
    box(art, cx - 75, 250, 150, 12, (24, 30, 64))
    clock(hd, 0)
    box(art, cx - 54, 262, 108, 56, INK)
    for i in range(3):
        box(art, cx - 40 + i * 30, 270, 20, 40, (40, 46, 96))
        LIGHTS.append((cx - 40 + i * 30, 270, 20, 40, 30 + i * 6, True))
    for s in (-1, 1):
        poly(art, [(cx + s * 70, 250), (cx + s * 56, 250),
                   (cx + s * 63, 290)], INK)
    poly(art, [(cx - 62, 318), (cx + 62, 318), (cx + 16, 404),
               (cx - 16, 404)], (16, 20, 44))
    poly(art, [(cx - 16, 404), (cx + 16, 404), (cx, 432)], INK)
    line(art, [(cx - 62, 318), (cx - 16, 404)], (150, 100, 120), 2)
    line(art, [(cx, 432), (cx, 442)], GOLD, 3)


tower(TX)

# the shard
poly(art, [(SX - 58, HORIZON), (SX + 58, HORIZON), (SX, 390)], (28, 38, 82))
poly(art, [(SX, HORIZON), (SX + 58, HORIZON), (SX, 390)], (16, 22, 52))
for r in range(1, 14):
    y = HORIZON + r * 36
    half = 58 * (1 - (y - HORIZON) / (390 - HORIZON))
    line(art, [(SX - half, y), (SX + half, y)], (60, 80, 140), 2)
box(art, SX - 2, 390, 4, 48, (90, 110, 170))

# london eye (frame is static; only the pods move)
PODS = [CREAM, (120, 230, 255), GOLD, (255, 150, 210), (170, 150, 255)]


def wheel_static(t, on):
    steel = mix((70, 82, 130), (210, 222, 255), on)
    for s in (-1, 1):
        poly(t, [(EX - 5, EY), (EX + 5, EY), (EX + s * 78, HORIZON),
                 (EX + s * 52, HORIZON)], (96, 108, 160))
    rim = [(EX + ER * math.cos(k * math.tau / 60),
            EY + ER * math.sin(k * math.tau / 60)) for k in range(61)]
    line(t, rim, steel, 5)
    inner = [(EX + (ER - 16) * math.cos(k * math.tau / 60),
              EY + (ER - 16) * math.sin(k * math.tau / 60))
             for k in range(61)]
    line(t, inner, steel, 2)
    c = mix((60, 70, 120), (150, 170, 220), on)
    for j in range(32):
        a = math.tau * j / 32
        end = (EX + ER * math.cos(a), EY + ER * math.sin(a))
        line(t, [(EX, EY), end], c, 1)
    disc(t, EX, EY, 24, steel)


wheel_static(eye, 0)

# embankment
box(art, -540, HORIZON - 30, 1080, 30, (10, 13, 32))
box(art, -540, HORIZON - 4, 1080, 4, (70, 76, 130))
LAMPS = [-520 + k * 40 for k in range(27)]
for x in LAMPS:
    line(art, [(x, HORIZON - 4), (x, HORIZON + 24)], (40, 46, 90), 2)
    disc(art, x, HORIZON + 28, 9, (60, 66, 110))

# ------------------------------------------------------------------ lighting
# windows switch on one by one (drawn once, never redrawn = no lag).
# a few low windows keep twinkling afterwards.
cand = [i for i, w in enumerate(LIGHTS) if w[5] and w[1] >= HORIZON + 100]
BLINK_IDX = set(cand[::6])
BLINK = [LIGHTS[i] for i in sorted(BLINK_IDX)]
SCHED = {}
for i, (wx, wy, ww, wh, on, live) in enumerate(LIGHTS):
    if live and i not in BLINK_IDX:
        SCHED.setdefault(on + 1, []).append((wx, wy, ww, wh))


def intro(n):
    for wx, wy, ww, wh in SCHED.get(n, ()):
        box(lit, wx, wy, ww, wh, WARM)
    if n == 12:
        for x in LAMPS:
            disc(lit, x, HORIZON + 28, 11, WARM)
    for r in range(1, 14):
        if n == 20 + r * 5:
            y = HORIZON + r * 36 + 14
            half = 58 * (1 - (y - HORIZON) / (390 - HORIZON))
            line(lit, [(SX - half + 8, y), (SX + half - 8, y)],
                 (170, 200, 255), 3)
    if n == 40:
        eye.clear()
        wheel_static(eye, 1)


def blink(n):
    if n > 140 and n % 20 == 0:
        bl.clear()
        for i, (wx, wy, ww, wh, on, live) in enumerate(BLINK):
            if (n // 20 + i) % 3:
                box(bl, wx, wy, ww, wh, WARM)


def beacon(n):
    if n % 25 == 0:
        bc.clear()
        if (n // 25) % 2 == 0:
            disc(bc, SX, 440, 9, (255, 120, 110))


def twinkle(n):
    tw.clear()
    for k, (x, y, s) in enumerate(STARS[:34]):
        a = (math.sin(n / 7 + k * 1.7) + 1) / 2
        disc(tw, x, y, s + 1, mix(skyc(y), CREAM, a))


def pods(n, bx):
    pd.clear()
    a0 = math.radians(n * .35)
    on = min(n / 40, 1)
    for j in range(32):
        a = a0 + math.tau * j / 32
        px = EX + ER * math.cos(a)
        py = EY + ER * math.sin(a)
        # the bus drives in front of the wheel
        if bx is not None and bx <= px <= bx + 190 and py < HORIZON + 86:
            continue
        c = mix((60, 70, 120), PODS[j % 5], on)
        disc(pd, px, py, 15, c)


def water(n, bx, by):
    wv.clear()
    for r in range(8):
        y = HORIZON - 50 - r * 34
        c = mix((150, 110, 170), (40, 44, 100), r / 7)
        ln = 26 + r * 4
        for i in range(8):
            x0 = (i * 150 + r * 57 + n * (.4 + r * .08)) % 1250 - 620
            if abs(x0 + ln / 2 - bx) < 60 and abs(y - by) < 40:
                continue
            yy = y + 3 * math.sin((x0 + n * 2) / 30)
            line(wv, [(x0, yy), (x0 + ln, yy)], c, 2)


def birds(n):
    bd.clear()
    for k in range(3):
        x = 640 - ((n * 1.8 + k * 70) % 1400)
        y = 330 + k * 28 + 14 * math.sin(n / 25 + k)
        f = 6 * math.sin(n / 2.2 + k)
        line(bd, [(x - 9, y + f), (x, y), (x + 9, y + f)],
             (190, 170, 225), 2)


def meteor(m):
    mt.clear()
    if 100 <= m < 124:
        t = (m - 100) / 24
        hx, hy = 120 - 230 * t, 440 - 110 * t
        u = max(t - .3, 0)
        tx, ty = 120 - 230 * u, 440 - 110 * u
        line(mt, [(tx, ty), (hx, hy)], CREAM, 2)
        disc(mt, hx, hy, 5, (255, 255, 255))


SHOWS = [(240, 40, 250, GOLD), (256, -90, 330, (120, 230, 255)),
         (272, 330, 290, (255, 140, 210)), (288, -300, 250, GOLD),
         (304, 120, 340, CREAM)]


def fireworks(m):
    fw.clear()
    for n0, x, y, c in SHOWS:
        t = m - n0
        if -18 < t <= 0:
            ry = HORIZON + (y - HORIZON) * (t + 18) / 18
            disc(fw, x, ry, 7, CREAM)
        if t <= 0 or t > 64:
            continue
        fade = 1 - t / 64
        for k in range(26):
            a = math.tau * k / 26 + (k % 2) * .08
            v = (3.6 + (k % 3)) * 1.15
            for lag in (0, 5):
                u = max(t - lag, 0)
                px = x + math.cos(a) * v * u
                py = y + math.sin(a) * v * u - .035 * u * u
                f = fade * (1 - lag / 14)
                disc(fw, px, py, 5 * f + 2, mix((60, 40, 90), c, f))


# ------------------------------------------------------------------ sprites
# double-decker bus (one compound shape, origin = bottom-left like before)
bus_parts = [
    (rect(0, 12, 190, 44), RED),
    (rect(8, 56, 174, 38), RED),
    (rect(4, 94, 182, 6), (130, 18, 28)),
]
bus_parts += [(rect(14 + i * 24, 62, 18, 22), WARM) for i in range(7)]
bus_parts += [(rect(12 + i * 24, 22, 18, 20), WARM) for i in range(6)]
bus_parts += [(rect(150, 22, 30, 28), CREAM)]
for wx in (40, 150):
    bus_parts += [(circ(wx, 10, 28), (14, 14, 22)),
                  (circ(wx, 10, 12), (120, 120, 140))]
bus_parts += [(circ(190, 28, 10), CREAM)]
make_shape("bus", bus_parts)

# little lantern boat
boat_parts = [
    (((-26, 0), (26, 0), (18, -10), (-18, -10)), (92, 50, 100)),
    (rect(-10, 0, 20, 12), WARM),
    (((-14, 12), (14, 12), (0, 24)), RED),
    (circ(0, 30, 6), CREAM),
    (rect(-0.5, 24, 1, 6), (92, 50, 100)),
]
make_shape("boat", boat_parts)

bus_t = sprite("bus")
boat_t = sprite("boat")
BOAT_Y = HORIZON - 64

sc.update()

# ------------------------------------------------------------------ main loop
n = 0
t_next = time.perf_counter()
try:
    while True:
        m = n % CYC

        intro(n)
        blink(n)
        beacon(n)

        # bus: starts after the windows have lit up
        bx = None
        bt = n - 140
        if bt >= 0:
            bx = -760 + (bt % CYC) * 3.8
            bus_t.goto(bx, HORIZON - 18)

        # boat drifting upstream with a gentle bob
        boat_x = 600 - (n * .7) % 1300
        boat_t.goto(boat_x, BOAT_Y + 2 * math.sin(n / 10))

        fireworks(m)
        meteor(m)
        if n % 2 == 0:
            pods(n, bx)
            birds(n)
        if n % 3 == 0:
            twinkle(n)
        if n % 4 == 0:
            water(n, boat_x, BOAT_Y)
        if n % 10 == 0:
            hd.clear()
            clock(hd, m)

        sc.update()
        n += 1

        # steady frame pacing
        t_next += 1 / FPS
        delay = t_next - time.perf_counter()
        if delay > 0:
            time.sleep(delay)
        else:
            t_next = time.perf_counter()
except (turtle.Terminator, tk.TclError):
    pass